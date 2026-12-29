"""Captura de la webcam en un hilo propio, con la hora de cada fotograma."""
from collections import deque
from dataclasses import dataclass
import os
import sys
import threading
import time

os.environ.setdefault("OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS", "0")  # Abre antes.
import cv2
import numpy as np

ANCHO, ALTO, FPS = 1920, 1080, 30
SIN_FOTOGRAMAS_S = 1.0   # Pasado este tiempo, la cámara se pone en rojo.
ESPERA_APERTURA_S = 8.0  # Margen al abrirla antes de darla por perdida.
REINTENTO_S = 2.0


@dataclass(frozen=True)
class Fuente:
    nombre: str
    indice: int = -1
    backend: int = 0
    simulada: bool = False


SIMULADA = Fuente("simulada", simulada=True)


def buscar_camaras():
    """Cámaras conectadas, con su nombre."""
    from cv2_enumerate_cameras import enumerate_cameras
    backend = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_V4L2
    vistas, resultado = set(), []
    for info in enumerate_cameras(backend):
        if info.index not in vistas:
            vistas.add(info.index)
            resultado.append(Fuente(info.name or f"Cámara {info.index}",
                                    info.index % 100, backend))
    return resultado


class _CapturaSimulada:
    """Imagen de prueba a 30 fps con el mismo uso que cv2.VideoCapture."""
    def __init__(self):
        x = np.linspace(40, 90, 1280, dtype=np.uint8)
        self.fondo = np.dstack([np.tile(x + c, (720, 1)) for c in (40, 25, 15)])
        cv2.ellipse(self.fondo, (640, 420), (420, 200), 0, 0, 360, (190, 190, 190), 3)
        self.n, self.proximo = 0, time.perf_counter()

    def grab(self):
        self.proximo = max(self.proximo + 1 / FPS, time.perf_counter() - 0.1)
        time.sleep(max(0, self.proximo - time.perf_counter()))
        self.n += 1
        return True

    def retrieve(self):
        imagen = self.fondo.copy()
        angulo = self.n / 25
        centro = (int(640 + 380 * np.cos(angulo)), int(420 + 170 * np.sin(angulo)))
        cv2.circle(imagen, centro, 22, (40, 90, 235), -1)
        cv2.putText(imagen, f"SIMULADA  {self.n}", (460, 440), 0, 1.4, (230, 230, 230), 3)
        return True, imagen

    def isOpened(self):
        return True

    def release(self):
        pass


def _abrir(fuente):
    if fuente.simulada:
        return _CapturaSimulada()
    # Al desenchufar una cámara, su número puede pasar a otra: se busca por nombre.
    iguales = [f for f in buscar_camaras() if f.nombre == fuente.nombre]
    if not iguales:
        raise OSError(f"{fuente.nombre} no está conectada")
    fuente = fuente if fuente in iguales else iguales[0]
    captura = cv2.VideoCapture(fuente.indice, fuente.backend)
    if captura.isOpened():
        mjpg = cv2.VideoWriter_fourcc(*"MJPG")
        # Por USB 2.0, 1080p a 30 fps solo cabe comprimido (MJPG).
        captura.set(cv2.CAP_PROP_FOURCC, mjpg)
        captura.set(cv2.CAP_PROP_FRAME_WIDTH, ANCHO)
        captura.set(cv2.CAP_PROP_FRAME_HEIGHT, ALTO)
        captura.set(cv2.CAP_PROP_FPS, FPS)
        if int(captura.get(cv2.CAP_PROP_FOURCC)) != mjpg:
            captura.set(cv2.CAP_PROP_FOURCC, mjpg)  # Cambiar el tamaño puede perderlo.
    return captura


class Camara(threading.Thread):
    def __init__(self, fuente, abrir=_abrir):
        super().__init__(daemon=True, name="camara")
        self.fuente, self._abrir = fuente, abrir
        self.cerrojo = threading.Lock()
        self.ultimo = None       # (imagen BGR, instante)
        self.numero = 0          # Fotogramas recibidos desde que se eligió.
        self.tiempos = deque(maxlen=90)
        self.grabador = None
        self.parar = threading.Event()
        self.creada = time.perf_counter()

    def run(self):
        while not self.parar.is_set():
            captura = None
            try:
                captura = self._abrir(self.fuente)
                fallos = 0
                while captura.isOpened() and fallos < 10 and not self.parar.is_set():
                    correcto = captura.grab()
                    t = time.perf_counter()  # Antes de descomprimir la imagen.
                    imagen = None
                    if correcto:
                        correcto, imagen = captura.retrieve()
                    if not correcto or imagen is None:
                        fallos += 1
                        self.parar.wait(0.02)
                        continue
                    fallos = 0
                    with self.cerrojo:
                        self.ultimo = (imagen, t)
                        self.numero += 1
                        self.tiempos.append(t)
                        grabador = self.grabador
                        if grabador:
                            grabador.fotograma(imagen, t)
            except Exception as error:  # Un fallo aquí no debe cerrar la app.
                print(f"Cámara: {error!r}", file=sys.stderr)
            finally:
                if captura is not None:
                    captura.release()
            self.parar.wait(REINTENTO_S)  # Desconectada: se vuelve a intentar.

    def fps(self, ahora):
        """Fotogramas por segundo medidos en los últimos 2 s."""
        with self.cerrojo:
            t = [x for x in self.tiempos if x > ahora - 2]
        return (len(t) - 1) / (t[-1] - t[0]) if len(t) > 5 and t[-1] > t[0] else None

    def estado(self, ahora):
        """'ok', 'mal' o 'abriendo'."""
        ultimo = self.ultimo
        if ultimo is None:
            return "abriendo" if ahora - self.creada < ESPERA_APERTURA_S else "mal"
        return "ok" if ahora - ultimo[1] <= SIN_FOTOGRAMAS_S else "mal"

    def empezar(self, grabador):
        """El último fotograma recibido es el primero del vídeo y marca el 00:00.000."""
        grabador.preparar(self.ultimo[0])  # Lo lento, sin detener la captura.
        with self.cerrojo:
            grabador.comenzar(*self.ultimo)
            self.grabador = grabador

    def dejar_de_grabar(self):
        with self.cerrojo:
            self.grabador = None

    def detener(self):
        self.parar.set()
