"""Guardado de una sesión: vídeo y CSV con el mismo reloj.

Todo se escribe durante la grabación en una carpeta de pendientes del PC. Al
detener se copia a la carpeta elegida; hasta entonces no se borra nada.
El instante 0 del reloj es el primer fotograma del vídeo.
"""
import csv
from datetime import datetime, timedelta
from fractions import Fraction
import json
import os
from pathlib import Path
import queue
import shutil
import sys
import threading
import time

import av
import cv2

import protocolo

if sys.platform == "win32":
    DATOS = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "IoH" / "video_gestos"
else:
    DATOS = Path.home() / ".ioh_video_gestos"
PENDIENTES = DATOS / "grabaciones_pendientes"

BASE_TIEMPO = Fraction(1, 90000)
COLA_MAXIMA = 60          # Unos 2 s de vídeo si el PC no da abasto.
SINCRONIZAR_S = 2         # Cada cuánto se fuerzan los CSV al disco.
ESPACIO_MINIMO = 2 * 1024**3
EN_CURSO = "etiqueta_en_curso.json"

COLUMNAS = {
    "gestos": ["t_ms", "pc_time_iso", "gesto", "confianza_pct", "contador",
               "mensajes_perdidos", "placa_ms", "etiqueta_usuario", "valido", "crudo_hex"],
    "etiquetas": ["inicio_ms", "fin_ms", "duracion_ms", "inicio_iso", "fin_iso",
                  "etiqueta", "cierre"],
    "fotogramas": ["t_ms", "pc_time_iso", "fotograma_video"],
    "eventos": ["t_ms", "pc_time_iso", "evento", "detalle"],
}


class _CSV:
    """CSV como los del resto del proyecto: punto y coma, UTF-8 con BOM."""
    def __init__(self, ruta, columnas):
        # 'x' impide sobrescribir; buffering=1 entrega cada fila al sistema.
        self.archivo = ruta.open("x", newline="", encoding="utf-8-sig", buffering=1)
        self.escritor = csv.writer(self.archivo, delimiter=";")
        self.escritor.writerow(columnas)
        self.filas = 0

    def fila(self, *valores):
        self.escritor.writerow(valores)
        self.filas += 1


class Grabador:
    def __init__(self, simulado, metadatos=None, raiz=None):
        self.simulado = simulado
        self.metadatos = metadatos or {}
        self.raiz = Path(raiz or PENDIENTES)
        self.cerrojo = threading.RLock()
        self.csv = {}
        self.error = ""
        self.t0 = None
        self.activo = False
        self.etiqueta = None       # (nombre, instante de inicio)
        self.contador = None       # Último contador recibido en esta conexión.
        self.perdidos = self.invalidos = 0
        self.recibidos = self.codificados = self.sin_video = 0
        self.cola = queue.Queue(COLA_MAXIMA)

    # --- Reloj ---
    def ms(self, t):
        return (t - self.t0) * 1000

    def _marcas(self, t):
        momento = self.inicio + timedelta(seconds=t - self.t0)
        return f"{self.ms(t):.1f}", momento.isoformat(timespec="milliseconds")

    # --- Inicio ---
    def preparar(self, imagen):
        """Crea los archivos. Lanza una excepción si no se puede grabar."""
        self.raiz.mkdir(parents=True, exist_ok=True)
        libre = shutil.disk_usage(self.raiz).free
        if libre < ESPACIO_MINIMO:
            raise OSError(f"Quedan {libre / 1024**3:.1f} GB libres y hacen falta 2 GB.")
        self.inicio = datetime.now().astimezone()
        sufijo = "_simulado" if self.simulado else ""
        base = f"IoH_{self.inicio:%Y%m%d_%H%M%S}{sufijo}"
        self.carpeta = _ruta_libre(self.raiz / base)
        self.carpeta.mkdir()
        self.sufijo = sufijo
        self.contenedor = None
        try:
            for nombre, columnas in COLUMNAS.items():
                self.csv[nombre] = _CSV(self.ruta(nombre, "csv"), columnas)
            alto, ancho = (n - n % 2 for n in imagen.shape[:2])
            self.tamano = ancho, alto
            # MP4 fragmentado: si la app o el PC se apagan, se abre igualmente.
            self.contenedor = av.open(
                str(self.ruta("video", "mp4")), "w", format="mp4",
                options={"movflags": "frag_keyframe+empty_moov+default_base_moof",
                         "flush_packets": "1"})
            video = self.contenedor.add_stream("libx264", rate=30)
            video.width, video.height, video.pix_fmt = ancho, alto, "yuv420p"
            video.time_base = video.codec_context.time_base = BASE_TIEMPO
            video.codec_context.gop_size = 30  # Un fotograma clave por segundo.
            video.codec_context.max_b_frames = 0
            # La conversión de OpenCV usa BT.601; sin indicarlo cambian los colores.
            video.codec_context.colorspace = av.video.reformatter.Colorspace.ITU601
            video.codec_context.color_range = av.video.reformatter.ColorRange.MPEG
            video.options = {"preset": "veryfast", "tune": "zerolatency", "crf": "21"}
            self.video = video
            video.codec_context.open()
            self._guardar_resumen(terminada=False)
        except Exception:
            for tabla in self.csv.values():
                tabla.archivo.close()
            if self.contenedor:
                self.contenedor.close()
            shutil.rmtree(self.carpeta, ignore_errors=True)  # Aún no hay datos.
            raise

    def comenzar(self, imagen, t):
        """Pone el reloj a cero en el instante t, el de este fotograma."""
        self.t0 = t
        self.inicio = datetime.now().astimezone() - timedelta(seconds=time.perf_counter() - t)
        self.activo = True
        self.hilo = threading.Thread(target=self._codificar, name="video", daemon=True)
        self.hilo.start()
        self.evento("inicio", "", t)
        self.fotograma(imagen, t)

    def ruta(self, nombre, extension):
        return self.carpeta / f"{nombre}{self.sufijo}.{extension}"

    # --- Entradas (cada una llega desde su hilo) ---
    def _escribir(self, tabla, *valores):
        """Un fallo se muestra en pantalla y no detiene el resto de archivos."""
        try:
            self.csv[tabla].fila(*valores)
        except (OSError, ValueError) as error:
            self._fallo(f"{tabla}.csv: {error}")

    def _fallo(self, texto):
        if not self.error:
            self.error = texto
        print(f"Error de guardado: {texto}", file=sys.stderr)

    def fotograma(self, imagen, t):
        """Lo llama la cámara. No espera nunca al disco ni al codificador."""
        if not self.activo:
            return
        self.recibidos += 1
        ancho, alto = self.tamano
        if imagen.shape[1::-1] not in ((ancho, alto), (ancho + 1, alto),
                                       (ancho, alto + 1), (ancho + 1, alto + 1)):
            imagen = cv2.resize(imagen, self.tamano)  # Cambió al reconectar.
        yuv = cv2.cvtColor(imagen[:alto, :ancho], cv2.COLOR_BGR2YUV_I420)
        try:
            self.cola.put_nowait((yuv, t))
        except queue.Full:
            with self.cerrojo:
                self.sin_video += 1
                self._escribir("fotogramas", *self._marcas(t), "")

    def gesto(self, datos, t):
        """Guarda un mensaje de la placa tal como ha llegado."""
        with self.cerrojo:
            if not self.activo:
                return
            etiqueta = self.etiqueta[0] if self.etiqueta else "undefined"
            try:
                m = protocolo.leer(datos)
            except ValueError:
                self.invalidos += 1
                self._escribir("gestos", *self._marcas(t), "", "", "", "", "",
                               etiqueta, 0, datos.hex())
                return
            perdidos = ""
            if self.contador is not None:
                perdidos = (m.contador - self.contador - 1) % protocolo.MODULO_CONTADOR
                self.perdidos += perdidos
            self.contador = m.contador
            self._escribir("gestos", *self._marcas(t), m.gesto, m.confianza, m.contador,
                           perdidos, m.placa_ms, etiqueta, 1, datos.hex())

    def evento(self, nombre, detalle="", t=None):
        t = time.perf_counter() if t is None else t
        with self.cerrojo:
            if not self.activo:
                return
            if nombre == "sensor":
                self.contador = None  # Tras reconectar no se sabe cuántos faltan.
            self._escribir("eventos", *self._marcas(t), nombre, detalle)

    def etiquetar(self, nombre, t):
        """nombre = etiqueta mantenida ahora mismo, o None si no hay una sola tecla."""
        with self.cerrojo:
            if not self.activo or nombre == (self.etiqueta and self.etiqueta[0]):
                return
            self._cerrar_etiqueta(t, "tecla")
            if nombre:
                self.etiqueta = (nombre, t)
                inicio, iso = self._marcas(t)
                # Por si la app se cierra con la tecla pulsada.
                try:
                    (self.carpeta / EN_CURSO).write_text(json.dumps(
                        {"etiqueta": nombre, "inicio_ms": inicio, "inicio_iso": iso}), "utf-8")
                except OSError as error:
                    self._fallo(f"etiqueta en curso: {error}")

    def _cerrar_etiqueta(self, t, cierre):
        if self.etiqueta:
            nombre, desde = self.etiqueta
            (a, a_iso), (b, b_iso) = self._marcas(desde), self._marcas(t)
            self._escribir("etiquetas", a, b, f"{(t - desde) * 1000:.1f}", a_iso, b_iso,
                           nombre, cierre)
            self.etiqueta = None
            try:
                (self.carpeta / EN_CURSO).unlink(missing_ok=True)
            except OSError:
                pass

    # --- Vídeo ---
    def _codificar(self):
        ultimo_pts, sincronizado = -1, time.monotonic()
        roto = False
        while (elemento := self.cola.get()) is not None:
            yuv, t = elemento
            numero = ""
            if not roto:
                try:
                    cuadro = av.VideoFrame.from_ndarray(yuv, format="yuv420p")
                    cuadro.pts = max(round((t - self.t0) / BASE_TIEMPO), ultimo_pts + 1)
                    cuadro.time_base = BASE_TIEMPO
                    for paquete in self.video.encode(cuadro):
                        self.contenedor.mux(paquete)
                    ultimo_pts = cuadro.pts
                    numero = self.codificados
                    self.codificados += 1
                except Exception as error:
                    roto = True  # Los CSV siguen.
                    self._fallo(f"vídeo: {error}")
            with self.cerrojo:
                self._escribir("fotogramas", *self._marcas(t), numero)
            if time.monotonic() - sincronizado > SINCRONIZAR_S:
                self._sincronizar()
                sincronizado = time.monotonic()
        try:
            if not roto:
                for paquete in self.video.encode(None):
                    self.contenedor.mux(paquete)
        except Exception as error:
            self._fallo(f"vídeo: {error}")
        finally:
            try:
                self.contenedor.close()
            except Exception as error:
                self._fallo(f"vídeo: {error}")

    def _sincronizar(self):
        for nombre, tabla in self.csv.items():
            try:
                os.fsync(tabla.archivo.fileno())
            except (OSError, ValueError) as error:
                self._fallo(f"{nombre}.csv: {error}")

    # --- Fin ---
    def cerrar(self, t):
        """Deja la sesión completa en pendientes. Puede tardar unos segundos."""
        with self.cerrojo:
            if not self.activo:
                return self.carpeta
            self._cerrar_etiqueta(t, "fin de grabación")
            self.evento("fin", "", t)
            self.activo = False
        self.fin = t
        self.cola.put(None)
        self.hilo.join()
        with self.cerrojo:
            self._sincronizar()
            for nombre, tabla in self.csv.items():
                try:
                    tabla.archivo.close()
                except OSError as error:
                    self._fallo(f"{nombre}.csv: {error}")
        try:
            _compactar(self.ruta("video", "mp4"))
            self._guardar_resumen(terminada=True)
        except Exception as error:
            self._fallo(f"cierre: {error}")
        return self.carpeta

    def _guardar_resumen(self, terminada):
        datos = {"terminada": terminada, "simulado": self.simulado,
                 "inicio": self.inicio.isoformat(timespec="milliseconds"),
                 "reloj": "t_ms cuenta desde el primer fotograma; es también el tiempo del vídeo",
                 "resolucion": list(self.tamano), **self.metadatos}
        if terminada:
            duracion = self.fin - self.t0
            datos.update(
                duracion_s=round(duracion, 3),
                fps_medios=round(self.recibidos / duracion, 2) if duracion > 0 else None,
                fotogramas_recibidos=self.recibidos, fotogramas_en_video=self.codificados,
                gestos=self.csv["gestos"].filas - self.invalidos,
                mensajes_perdidos=self.perdidos, mensajes_no_validos=self.invalidos,
                etiquetas=self.csv["etiquetas"].filas, error=self.error)
        _escribir_json(self.ruta("sesion", "json"), datos)


def _escribir_json(ruta, datos):
    temporal = ruta.with_suffix(".tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=2), "utf-8")
    os.replace(temporal, ruta)


def _compactar(ruta):
    """Pasa el MP4 fragmentado a uno normal, sin recodificar.

    Los MP4 normales se abren en más programas. Si algo falla, se queda el
    fragmentado, que también es válido. Devuelve los fotogramas copiados.
    """
    salida = ruta.with_name("compactando.mp4")
    try:
        leidos = 0
        with av.open(str(ruta)) as origen, \
                av.open(str(salida), "w", options={"movflags": "faststart"}) as destino:
            entrada = origen.streams.video[0]
            pista = destino.add_stream_from_template(entrada)
            for paquete in origen.demux(entrada):
                if paquete.dts is None:
                    continue
                paquete.stream = pista
                destino.mux(paquete)
                leidos += 1
        with av.open(str(salida)) as prueba:
            if not leidos or prueba.streams.video[0].frames != leidos:
                raise ValueError("la copia del vídeo no está completa")
        os.replace(salida, ruta)
        return leidos
    finally:
        salida.unlink(missing_ok=True)


# --- Pendientes ---
def pendientes(raiz=None):
    raiz = Path(raiz or PENDIENTES)
    return sorted(p for p in raiz.glob("IoH_*") if p.is_dir()) if raiz.is_dir() else []


def recuperar(carpeta):
    """Completa una sesión interrumpida. No hace nada si se cerró bien."""
    archivos = list(carpeta.glob("sesion*.json"))
    if not archivos:
        return
    datos = json.loads(archivos[0].read_text("utf-8"))
    if datos.get("terminada"):
        return
    sufijo = "_simulado" if datos["simulado"] else ""
    datos.update(terminada=True, recuperada=True)
    try:
        # Se perdió como mucho el último fragmento, de alrededor de 1 s.
        datos["fotogramas_en_video"] = _compactar(carpeta / f"video{sufijo}.mp4")
    except Exception as error:
        datos["error"] = f"vídeo sin compactar: {error}"
    en_curso = carpeta / EN_CURSO
    if en_curso.exists():
        try:
            abierta = json.loads(en_curso.read_text("utf-8"))
            fin, fin_iso = _ultima_marca(carpeta, sufijo) or (abierta["inicio_ms"], abierta["inicio_iso"])
            duracion = max(0, float(fin) - float(abierta["inicio_ms"]))
            with (carpeta / f"etiquetas{sufijo}.csv").open("a", newline="", encoding="utf-8") as f:
                csv.writer(f, delimiter=";").writerow(
                    [abierta["inicio_ms"], fin, f"{duracion:.1f}", abierta["inicio_iso"],
                     fin_iso, abierta["etiqueta"], "recuperada"])
            en_curso.unlink()
        except (ValueError, KeyError) as error:
            datos["error_etiqueta"] = str(error)  # Se conserva el archivo en curso.
    _escribir_json(archivos[0], datos)


def _ultima_marca(carpeta, sufijo):
    with (carpeta / f"fotogramas{sufijo}.csv").open(newline="", encoding="utf-8-sig") as f:
        filas = [fila for fila in csv.reader(f, delimiter=";") if len(fila) == 3][1:]
    return filas[-1][:2] if filas else None


def _ruta_libre(ruta):
    candidata, n = ruta, 2
    while candidata.exists():
        candidata = ruta.with_name(f"{ruta.name}_{n}")
        n += 1
    return candidata


def guardar_en(carpeta, destino):
    """Mueve una sesión a la carpeta elegida. Solo borra el original tras comprobar la copia."""
    destino = Path(destino)
    final = _ruta_libre(destino / carpeta.name)
    parcial = _ruta_libre(destino / f"{carpeta.name}.copiando")
    try:
        shutil.copytree(carpeta, parcial)
        for origen in carpeta.rglob("*"):
            if origen.is_file():
                copia = parcial / origen.relative_to(carpeta)
                if copia.stat().st_size != origen.stat().st_size:
                    raise OSError(f"{origen.name} no se ha copiado entero")
        parcial.rename(final)
    except Exception:
        shutil.rmtree(parcial, ignore_errors=True)  # Solo la copia a medias.
        raise
    # Se renombra antes de borrar para que nunca quede a medias en pendientes.
    papelera = _ruta_libre(carpeta.with_name(f"borrando_{carpeta.name}"))
    try:
        carpeta.rename(papelera)
        shutil.rmtree(papelera, ignore_errors=True)
    except OSError:
        pass  # Queda duplicada, no perdida.
    return final
