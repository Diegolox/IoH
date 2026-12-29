"""IoH / Vídeo y gestos: vídeo en directo con los gestos que envía la placa."""
from collections import deque
import faulthandler
import json
import sys
import threading
import time
import traceback

import cv2
from PySide6.QtCore import QEvent, QLockFile, QPointF, QRectF, Qt, QTimer, QUrl
from PySide6.QtGui import (QAction, QColor, QDesktopServices, QFont, QFontMetricsF, QImage,
                           QPainter, QPen)
from PySide6.QtWidgets import QApplication, QFileDialog, QMenu, QMessageBox, QPushButton, QWidget

import camara
import grabacion
import protocolo
import sensor

HISTORICO_S = 30
ATENUAR_S = 2.0      # Un gesto sin mensajes nuevos se atenúa; solo afecta al dibujo.
DESTELLO_S = 0.15

# Mismos colores y teclas que el re-etiquetador y el prototipo 04.
GESTOS = {
    "pase": ("Pase", "#80cbd6"), "recepcion": ("Recepción", "#86cda8"),
    "tiro": ("Tiro", "#f4c484"), "manejo": ("Manejo", "#d9a4d4"),
    "reposo": ("Reposo", "#a5baf2"), "undefined": ("Sin gesto", "#aab2bd"),
}
TECLAS = {Qt.Key.Key_P: "pase", Qt.Key.Key_R: "recepcion", Qt.Key.Key_T: "tiro",
          Qt.Key.Key_M: "manejo", Qt.Key.Key_Q: "reposo"}
LETRAS = {gesto: chr(tecla) for tecla, gesto in TECLAS.items()}

VERDE, ROJO, AMARILLO = "#3ecf73", "#ff5a52", "#ffc53d"
GRIS, AZUL_CLARO = "#7b8592", "#7fdcff"
TEXTO, TENUE, FONDO = "#f3f6f9", "#b4bdc8", QColor(14, 18, 24, 185)

AJUSTES = grabacion.DATOS / "ajustes.json"


def leer_ajustes():
    try:
        return json.loads(AJUSTES.read_text("utf-8"))
    except (OSError, ValueError):
        return {}


class Historico:
    """Tramos de gesto para dibujar las franjas. No interviene en el guardado."""
    def __init__(self):
        self.tramos = deque()  # [inicio, último mensaje, fin o None, gesto]

    def mensaje(self, gesto, t):
        ultimo = self.tramos[-1] if self.tramos else None
        if ultimo and ultimo[2] is None:
            if ultimo[3] == gesto and t - ultimo[1] <= ATENUAR_S:
                ultimo[1] = t
                return
            ultimo[2] = t
        self.tramos.append([t, t, None, gesto])
        while self.tramos[0][2] is not None and self.tramos[0][2] < t - 2 * HISTORICO_S:
            self.tramos.popleft()

    def cortar(self, t):
        if self.tramos and self.tramos[-1][2] is None:
            self.tramos[-1][2] = t


class Pantalla(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("IoH · Vídeo y gestos")
        self.setMinimumSize(800, 480)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.ajustes = leer_ajustes()
        self.modo = "inicio"              # inicio, grabando u ocupado
        self.camara = self.sensor = self.grabador = None
        self.estado_sensor = ("sin", "sin configurar")
        self.mensajes = deque(maxlen=20000)  # (gesto, t), pendientes de dibujar
        self.recibido = 0.0               # Llegada del último mensaje, válido o no.
        self.gesto = None                 # (gesto, t) del último mensaje válido
        self.red, self.usuario = Historico(), Historico()
        self.pulsadas = set()
        self.aviso, self.aviso_mal = "", False
        self.guardada = None
        self.trabajo = None
        self.fotograma_dibujado = (None, None)
        self.lienzo = None
        self.panel = QRectF()

        self.b_iniciar = self._boton("Iniciar grabación", self.iniciar, "principal")
        self.b_camara = self._boton("", self.menu_camara)
        self.b_sensor = self._boton("", self.menu_sensor)
        self.b_pendientes = self._boton("", self.guardar_pendientes, "aviso")
        self.b_abrir = self._boton("Abrir carpeta", self.abrir_guardada)
        self.b_detener = self._boton("■  Detener", self.detener)
        self.contar_pendientes()

        if self.ajustes.get("camara"):
            for fuente in self.buscar_camaras():
                if fuente.nombre == self.ajustes["camara"]:
                    self.elegir_camara(fuente)
                    break
        if self.ajustes.get("sensor") == "ble":
            self.elegir_sensor(sensor.SensorBLE)
        self.reloj = QTimer(self, interval=16, timerType=Qt.TimerType.PreciseTimer)
        self.reloj.timeout.connect(self.latido)
        self.reloj.start()

    def _boton(self, texto, accion, clase=""):
        boton = QPushButton(texto, self)
        boton.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # Las teclas son para etiquetar.
        boton.setCursor(Qt.CursorShape.PointingHandCursor)
        boton.setProperty("clase", clase)
        boton.clicked.connect(lambda: accion())
        return boton

    # --- Cámara y sensor ---
    def buscar_camaras(self):
        try:
            return camara.buscar_camaras()
        except Exception as error:
            print(f"No se han podido listar las cámaras: {error!r}", file=sys.stderr)
            return []

    def _menu(self, boton, opciones):
        menu = QMenu(self)
        for texto, activa, accion in opciones:
            opcion = QAction(texto, menu, checkable=True, checked=activa)
            opcion.triggered.connect(lambda _=False, a=accion: a())
            menu.addAction(opcion)
        menu.exec(boton.mapToGlobal(boton.rect().bottomLeft()))
        menu.deleteLater()

    def menu_camara(self):
        actual = self.camara.fuente if self.camara else None
        fuentes = [*self.buscar_camaras(), camara.SIMULADA]
        opciones = [("Cámara simulada" if f.simulada else f.nombre, f == actual, lambda f=f: self.elegir_camara(f)) for f in fuentes]
        if len(fuentes) == 1:
            opciones.insert(0, ("No se ha encontrado ninguna webcam. Volver a buscar", False,
                                self.menu_camara))
        self._menu(self.b_camara, opciones)

    def menu_sensor(self):
        actual = type(self.sensor) if self.sensor else None
        self._menu(self.b_sensor, [
            (f"{protocolo.NOMBRE_BLE} por Bluetooth", actual is sensor.SensorBLE,
             lambda: self.elegir_sensor(sensor.SensorBLE)),
            ("Modo simulado (gestos inventados)", actual is sensor.SensorSimulado,
             lambda: self.elegir_sensor(sensor.SensorSimulado)),
            ("Sin sensor", actual is None, lambda: self.elegir_sensor(None)),
        ])

    def elegir_camara(self, fuente):
        if self.modo != "inicio":
            return
        if self.camara:
            self.camara.detener()
            self.camara.join(3)
        self.fotograma_dibujado, self.lienzo = (None, None), None
        self.camara = camara.Camara(fuente)
        self.camara.start()
        if not fuente.simulada:
            self.guardar_ajustes(camara=fuente.nombre)

    def elegir_sensor(self, clase):
        if self.modo != "inicio":
            return
        if self.sensor:
            self.sensor.detener()
        self.sensor, self.gesto, self.recibido = None, None, 0.0
        self.mensajes.clear()
        self.estado_sensor = ("sin", "sin configurar")
        if clase:
            # Un sensor anterior que aún se esté cerrando ya no puede escribir nada.
            nuevo = clase(lambda datos, t: self.sensor is nuevo and self.al_recibir(datos, t),
                          lambda *estado: self.sensor is nuevo and self.al_cambiar(*estado))
            self.sensor = nuevo
            nuevo.start()
        if clase is not sensor.SensorSimulado:
            self.guardar_ajustes(sensor="ble" if clase else "")

    def guardar_ajustes(self, **cambios):
        self.ajustes.update(cambios)
        try:
            AJUSTES.parent.mkdir(parents=True, exist_ok=True)
            AJUSTES.write_text(json.dumps(self.ajustes, ensure_ascii=False), "utf-8")
        except OSError as error:
            print(f"Ajustes: {error}", file=sys.stderr)

    # Estas dos se ejecutan en el hilo del sensor: primero se guarda, luego se dibuja.
    def al_recibir(self, datos, t):
        grabador = self.grabador
        if grabador:
            grabador.gesto(datos, t)
        self.recibido = t
        try:
            self.mensajes.append((protocolo.leer(datos).gesto, t))
        except ValueError:
            pass

    def al_cambiar(self, estado, detalle):
        if (estado, detalle) == self.estado_sensor:
            return
        self.estado_sensor = (estado, detalle)
        if estado != sensor.OK:
            self.mensajes.append((None, time.perf_counter()))
        grabador = self.grabador
        if grabador:
            grabador.evento("sensor", detalle)

    @property
    def simulado(self):
        return bool((self.camara and self.camara.fuente.simulada)
                    or (self.sensor and self.sensor.simulado))

    # --- Grabar ---
    def camara_lista(self):
        return bool(self.camara and self.camara.estado(time.perf_counter()) == "ok")

    def iniciar(self):
        if self.modo != "inicio" or not self.camara_lista():
            return
        metadatos = {
            "camara": self.camara.fuente.nombre,
            "sensor": self.sensor.nombre if self.sensor else "sin sensor",
            "estado_sensor_al_iniciar": self.estado_sensor[1],
        }
        grabador = grabacion.Grabador(self.simulado, metadatos)
        try:
            self.camara.empezar(grabador)
        except Exception as error:
            traceback.print_exc()
            self.avisar(f"No se puede grabar: {error}", mal=True)
            return
        grabador.evento("sensor", self.estado_sensor[1])
        self.camara_iba_bien = True
        self.grabador = grabador
        self.guardada, self.aviso = None, ""
        self.red, self.usuario = Historico(), Historico()
        self.pulsadas.clear()
        self.modo = "grabando"
        self.showFullScreen()
        self.setFocus()

    def detener(self, despues=None):
        if self.modo != "grabando":
            return
        t = time.perf_counter()
        self.camara.dejar_de_grabar()
        grabador, self.grabador = self.grabador, None
        self.pulsadas.clear()

        def al_terminar(carpeta, error):
            self.showMaximized()
            if error or grabador.error:
                QMessageBox.warning(self, "Error de guardado",
                                    f"Ha fallado una parte del guardado:\n{error or grabador.error}\n\n"
                                    f"Lo grabado está en:\n{grabador.carpeta}")
            self.pedir_destino([grabador.carpeta], despues)

        self.trabajar("Cerrando la grabación…", lambda: grabador.cerrar(t), al_terminar)

    def pedir_destino(self, carpetas, despues=None):
        """Si se cancela, las grabaciones siguen en pendientes."""
        anterior = self.ajustes.get("destino", "")
        destino = QFileDialog.getExistingDirectory(
            self, "Elige dónde guardar la grabación", anterior)
        if not destino:
            self.contar_pendientes()
            self.avisar("No has elegido carpeta. La grabación está a salvo en «sin guardar».")
            if despues:
                despues()
            return
        self.guardar_ajustes(destino=destino)

        def mover():
            for carpeta in carpetas:
                grabacion.recuperar(carpeta)
                self.guardada = grabacion.guardar_en(carpeta, destino)

        def al_terminar(_, error):
            self.contar_pendientes()
            if error:
                self.avisar(f"No se ha podido copiar: {error}. Sigue en «sin guardar».", mal=True)
                if despues:
                    QMessageBox.warning(self, "No se ha podido copiar", self.aviso)
            else:
                self.avisar(f"Guardada en {self.guardada}")
            if despues:
                despues()

        self.guardada = None
        self.trabajar("Guardando en la carpeta…", mover, al_terminar)

    def guardar_pendientes(self):
        if self.modo == "inicio":
            carpetas = grabacion.pendientes()
            if carpetas:
                self.pedir_destino(carpetas)

    def contar_pendientes(self):
        self.pendientes = len(grabacion.pendientes())

    def abrir_guardada(self):
        if self.guardada:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.guardada)))

    def avisar(self, texto, mal=False):
        self.aviso, self.aviso_mal = texto, mal

    def trabajar(self, texto, funcion, al_terminar):
        """Ejecuta algo lento sin congelar la ventana."""
        self.modo, self.avance = "ocupado", texto
        resultado = {}

        def hilo():
            try:
                resultado["valor"] = funcion()
            except Exception as error:
                traceback.print_exc()
                resultado["error"] = error

        tarea = threading.Thread(target=hilo, name="guardado")
        self.trabajo = (tarea, resultado, al_terminar)
        tarea.start()

    # --- Teclado y ventana ---
    def etiqueta(self):
        return next(iter(self.pulsadas)) if len(self.pulsadas) == 1 else None

    def _etiquetar(self):
        if self.modo == "grabando":
            t, nombre = time.perf_counter(), self.etiqueta()
            self.grabador.etiquetar(nombre, t)
            tramo = self.usuario.tramos[-1] if self.usuario.tramos else None
            if tramo and tramo[2] is None and tramo[3] != nombre:
                self.usuario.cortar(t)
                tramo = None
            if nombre and not (tramo and tramo[2] is None):
                self.usuario.tramos.append([t, t, None, nombre])

    def keyPressEvent(self, evento):
        tecla = evento.key()
        if tecla in TECLAS and self.modo == "grabando":
            if TECLAS[tecla] not in self.pulsadas:
                self.pulsadas.add(TECLAS[tecla])
                self._etiquetar()
        elif evento.isAutoRepeat():
            pass
        elif tecla == Qt.Key.Key_Space:
            self.detener() if self.modo == "grabando" else self.iniciar()
        elif tecla == Qt.Key.Key_F11:
            self.showMaximized() if self.isFullScreen() else self.showFullScreen()
        elif tecla == Qt.Key.Key_Escape and self.isFullScreen():
            self.showMaximized()

    def keyReleaseEvent(self, evento):
        if evento.key() in TECLAS and not evento.isAutoRepeat():
            self.pulsadas.discard(TECLAS[evento.key()])
            self._etiquetar()

    def changeEvent(self, evento):
        # Sin foco no llega la suelta de la tecla: se da por soltada.
        if evento.type() == QEvent.Type.ActivationChange and not self.isActiveWindow():
            self.pulsadas.clear()
            self._etiquetar()
        super().changeEvent(evento)

    def mousePressEvent(self, evento):
        if self.modo == "inicio" and self.panel.contains(evento.position()):
            fila = int((evento.position().y() - self.panel.top()) / self.panel.height() * 3)
            self.menu_camara() if fila == 2 else self.menu_sensor()

    def closeEvent(self, evento):
        if self.modo == "grabando":
            evento.ignore()
            self.detener(despues=self.close)
        elif self.modo == "ocupado":
            evento.ignore()
        else:
            for fuente in (self.sensor, self.camara):
                if fuente:
                    fuente.detener()
            if self.sensor:
                self.sensor.join(3)  # Suelta la placa para el siguiente uso.
            if self.camara:
                self.camara.join(2)
            evento.accept()

    # --- Refresco ---
    def latido(self):
        ahora = time.perf_counter()
        while self.mensajes:
            gesto, t = self.mensajes.popleft()
            if gesto is None:
                self.red.cortar(t)
            else:
                self.red.mensaje(gesto, t)
                self.gesto = (gesto, t)
        if self.modo == "grabando":
            bien = self.camara.estado(ahora) == "ok"
            if bien != self.camara_iba_bien:
                self.camara_iba_bien = bien
                self.grabador.evento("camara", "recuperada" if bien else "sin fotogramas")
        if self.trabajo and not self.trabajo[0].is_alive():
            _, resultado, al_terminar = self.trabajo
            self.trabajo, self.modo = None, "inicio"
            QTimer.singleShot(0, lambda: al_terminar(resultado.get("valor"), resultado.get("error")))
        self.colocar()
        self.update()

    def colocar(self):
        """Posición y visibilidad de los botones."""
        w, h, e = self.width(), self.height(), self.escala()
        if getattr(self, "_estilo", None) != e:
            self._estilo = e
            self.setStyleSheet(f"""
                QPushButton {{ color: {TEXTO}; background: rgba(14,18,24,185); border: none;
                    border-radius: {int(8 * e)}px; font: {int(15 * e)}px "Segoe UI";
                    padding: 0 {int(14 * e)}px; }}
                QPushButton:hover {{ background: rgba(50,60,74,220); }}
                QPushButton[clase="principal"] {{ background: #d92d2a; color: white;
                    font: 600 {int(22 * e)}px "Segoe UI"; }}
                QPushButton[clase="principal"]:hover {{ background: #ef403c; }}
                QPushButton[clase="principal"]:disabled {{ background: rgba(60,66,76,220);
                    color: #98a1ad; }}
                QPushButton[clase="aviso"] {{ background: {AMARILLO}; color: #20180a; }}
                QMenu {{ background: #1a2029; color: {TEXTO}; font: {int(15 * e)}px "Segoe UI";
                    padding: 6px; }}
                QMenu::item {{ padding: 7px 22px 7px 28px; border-radius: 5px; }}
                QMenu::item:selected {{ background: #35404e; }}""")
        inicio = self.modo == "inicio"

        def poner(boton, visible, *geometria):
            if visible:
                boton.setGeometry(*(int(v) for v in geometria))
            if boton.isVisibleTo(self) != visible:
                boton.setVisible(visible)

        def texto(boton, valor):
            if boton.text() != valor:
                boton.setText(valor)

        texto(self.b_camara, f"Cámara: {self.camara.fuente.nombre if self.camara else 'elegir'}  ▾")
        nombre = self.sensor.nombre if self.sensor else "elegir"
        texto(self.b_sensor, f"Sensor: {nombre}  ▾")
        plural = "grabaciones" if self.pendientes > 1 else "grabación"
        texto(self.b_pendientes, f"{self.pendientes} {plural} sin guardar · Elegir carpeta")
        lista = inicio and self.camara_lista()
        if self.b_iniciar.isEnabled() != lista:
            self.b_iniciar.setEnabled(lista)

        ancho = 460 * e
        x, y = (w - ancho) / 2, h * 0.40
        poner(self.b_iniciar, inicio, x, y, ancho, 64 * e)
        poner(self.b_camara, inicio, x, y + 76 * e, ancho, 40 * e)
        poner(self.b_sensor, inicio, x, y + 124 * e, ancho, 40 * e)
        poner(self.b_pendientes, inicio and self.pendientes > 0, 24 * e, 24 * e, 360 * e, 40 * e)
        poner(self.b_abrir, inicio and self.guardada is not None,
              (w - 150 * e) / 2, h - 66 * e, 150 * e, 38 * e)
        poner(self.b_detener, self.modo == "grabando", 168 * e, h - 58 * e, 118 * e, 34 * e)

    def escala(self):
        return round(max(0.8, min(self.width() / 1280, self.height() / 720)), 2)

    # --- Dibujo ---
    def preparar_video(self):
        """Escala el fotograma una sola vez, al llegar, al tamaño real en pantalla."""
        dpr = self.devicePixelRatioF()
        numero = self.camara.numero if self.camara else None
        clave = (numero, self.width(), self.height(), dpr, self.modo == "grabando")
        if clave == self.fotograma_dibujado or not self.camara or self.camara.ultimo is None:
            return
        imagen = self.camara.ultimo[0]
        alto, ancho = imagen.shape[:2]
        factor = min(self.width() * dpr / ancho, self.height() * dpr / alto)
        tamano = max(1, round(ancho * factor)), max(1, round(alto * factor))
        if self.modo != "grabando":  # Difuminada mientras no se graba.
            imagen = cv2.resize(imagen, (320, max(1, 320 * alto // ancho)),
                                interpolation=cv2.INTER_AREA)
            imagen = cv2.GaussianBlur(imagen, (0, 0), 2.2)
        interpolacion = cv2.INTER_AREA if factor < 0.8 else cv2.INTER_LINEAR
        imagen = cv2.resize(imagen, tamano, interpolation=interpolacion)
        imagen = cv2.cvtColor(imagen, cv2.COLOR_BGR2BGRA)
        self.lienzo = QImage(imagen.data, *tamano, imagen.strides[0],
                             QImage.Format.Format_RGB32).copy()
        self.lienzo.setDevicePixelRatio(dpr)
        self.fotograma_dibujado = clave

    def paintEvent(self, _):
        self.preparar_video()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor("#0b0e12"))
        w, h, e, ahora = self.width(), self.height(), self.escala(), time.perf_counter()
        if self.lienzo:
            tamano = self.lienzo.deviceIndependentSize()
            p.drawImage(QPointF((w - tamano.width()) / 2, (h - tamano.height()) / 2), self.lienzo)
        if self.modo != "grabando":
            p.fillRect(self.rect(), QColor(8, 11, 15, 90))
        self.dibujar_indicadores(p, w, e, ahora)
        if self.modo == "grabando":
            self.dibujar_reloj(p, h, e, ahora)
            self.dibujar_etiqueta(p, w, h, e)
            self.dibujar_historico(p, w, h, e, ahora)
        elif self.modo == "ocupado":
            self.texto(p, QRectF(0, 0, w, h), self.avance, 24 * e, TEXTO, negrita=True)
        else:
            self.dibujar_inicio(p, w, h, e)
        self.dibujar_avisos(p, w, e)

    @staticmethod
    def texto(p, zona, texto, tamano, color, alineado=Qt.AlignmentFlag.AlignCenter,
              negrita=False, fijo=False):
        fuente = QFont("Segoe UI")
        fuente.setPixelSize(max(8, round(tamano)))
        fuente.setWeight(QFont.Weight.DemiBold if negrita else QFont.Weight.Normal)
        if fijo:  # Cifras del mismo ancho para que el reloj no baile.
            fuente.setFeature(QFont.Tag("tnum"), 1)
        p.setFont(fuente)
        p.setPen(QColor(color))
        p.drawText(zona, alineado | Qt.AlignmentFlag.AlignVCenter, texto)
        return QFontMetricsF(fuente)

    @staticmethod
    def caja(p, zona, e, color=FONDO):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(color))
        p.drawRoundedRect(zona, 8 * e, 8 * e)

    def dibujar_indicadores(self, p, w, e, ahora):
        ancho, x = 250 * e, w - 274 * e
        # Último gesto recibido. Se atenúa si no llega nada nuevo.
        zona = QRectF(x, 24 * e, ancho, 40 * e)
        if self.gesto:
            nombre, color = GESTOS[self.gesto[0]]
            hace = ahora - self.gesto[1]
            cuanto = f"{hace:.1f}".replace(".", ",") + " s" if hace < 60 else f"{hace / 60:.0f} min"
            p.setOpacity(1 if hace <= ATENUAR_S else 0.55)
            self.caja(p, zona, e, color)
            self.texto(p, zona, f"{nombre.upper()} : hace {cuanto}", 18 * e, "#10151b",
                       negrita=True, fijo=True)
            p.setOpacity(1)
        else:
            self.caja(p, zona, e)
            self.texto(p, zona, "Sin gestos todavía", 15 * e, TENUE)

        self.panel = QRectF(x, 72 * e, ancho, 90 * e)
        self.caja(p, self.panel, e)
        estado, detalle = self.estado_sensor
        color_sensor = {sensor.OK: VERDE, sensor.MAL: ROJO}.get(estado, AMARILLO)
        color_datos = AZUL_CLARO if ahora - self.recibido < DESTELLO_S else GRIS
        color_camara, detalle_camara = AMARILLO, "sin configurar"
        if self.camara:
            estado = self.camara.estado(ahora)
            color_camara = {"ok": VERDE, "mal": ROJO}.get(estado, AMARILLO)
            fps = self.camara.fps(ahora)
            detalle_camara = {"mal": "sin imagen", "abriendo": "abriendo…"}.get(
                estado, f"{fps:.1f} fps".replace(".", ",") if fps else "midiendo…")
        filas = [("Sensor", detalle, color_sensor), ("Recibiendo datos", "", color_datos),
                 ("Cámara", detalle_camara, color_camara)]
        for n, (nombre, detalle, color) in enumerate(filas):
            y = self.panel.top() + (9 + 24 * n) * e
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(color))
            p.drawEllipse(QPointF(x + 17 * e, y + 12 * e), 5.5 * e, 5.5 * e)
            zona = QRectF(x + 32 * e, y, ancho - 44 * e, 24 * e)
            self.texto(p, zona, nombre, 14 * e, TEXTO, Qt.AlignmentFlag.AlignLeft)
            medida = QFontMetricsF(p.font())
            libre = zona.width() - medida.horizontalAdvance(nombre) - 10 * e
            detalle = medida.elidedText(detalle, Qt.TextElideMode.ElideRight, libre)
            self.texto(p, zona, detalle, 13 * e, TENUE, Qt.AlignmentFlag.AlignRight, fijo=True)

    def dibujar_reloj(self, p, h, e, ahora):
        ms = int((ahora - self.grabador.t0) * 1000)
        zona = QRectF(24 * e, h - 58 * e, 136 * e, 34 * e)
        self.caja(p, zona, e)
        p.setBrush(QColor(ROJO))
        p.drawEllipse(QPointF(zona.left() + 16 * e, zona.center().y()), 4.5 * e, 4.5 * e)
        self.texto(p, zona.adjusted(28 * e, 0, -8 * e, 0),
                   f"{ms // 60000:02}:{ms // 1000 % 60:02}.{ms % 1000:03}", 17 * e, TEXTO,
                   Qt.AlignmentFlag.AlignLeft, negrita=True, fijo=True)

    def dibujar_etiqueta(self, p, w, h, e):
        if not self.pulsadas:
            return
        nombre = self.etiqueta()
        texto = f"Etiquetando: {GESTOS[nombre][0]}" if nombre else "Varias teclas: sin etiqueta"
        # Entre el botón de detener y el histórico, sin taparlos.
        izquierda, derecha = 294 * e, w - 392 * e
        ancho = min(210 * e, derecha - izquierda)
        centro = min(max(w / 2, izquierda + ancho / 2), derecha - ancho / 2)
        zona = QRectF(centro - ancho / 2, h - 56 * e, ancho, 30 * e)
        p.setBrush(QColor(GESTOS[nombre][1] if nombre else "#aab2bd"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(zona, 15 * e, 15 * e)
        self.texto(p, zona, texto, 14 * e, "#10151b")

    def dibujar_historico(self, p, w, h, e, ahora):
        panel = QRectF(w - 384 * e, h - 110 * e, 360 * e, 86 * e)
        self.caja(p, panel, e)
        x0, ancho = panel.left() + 44 * e, panel.width() - 56 * e
        inicio = max(ahora - HISTORICO_S, self.grabador.t0)

        def x(t):
            return x0 + ancho * (1 - (ahora - t) / HISTORICO_S)

        for n, (nombre, historico) in enumerate((("Red", self.red), ("Tú", self.usuario))):
            y = panel.top() + (9 + 29 * n) * e
            self.texto(p, QRectF(panel.left() + 12 * e, y, 32 * e, 24 * e), nombre, 13 * e,
                       TEXTO, Qt.AlignmentFlag.AlignLeft)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 22))
            p.drawRect(QRectF(x0, y, ancho, 24 * e))
            for desde, ultimo, hasta, gesto in historico.tramos:
                hasta = hasta if hasta is not None else ahora
                desde = max(desde, inicio)
                if hasta <= inicio:
                    continue
                texto, color = GESTOS[gesto]
                zona = QRectF(x(desde), y, max(1.0, x(hasta) - x(desde)), 24 * e)
                # Pasado un rato sin mensajes, el gesto se supone, no se sabe.
                seguro = hasta if historico is self.usuario else min(hasta, ultimo + ATENUAR_S)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(color))
                p.setOpacity(0.35)
                p.drawRect(zona)
                p.setOpacity(1)
                if seguro > desde:
                    p.drawRect(QRectF(zona.left(), y, max(1.0, x(seguro) - x(desde)), 24 * e))
                p.setPen(QPen(QColor(14, 18, 24), 1))
                p.drawLine(QPointF(zona.left(), y), QPointF(zona.left(), y + 24 * e))
                fuente = QFont("Segoe UI")
                fuente.setPixelSize(max(8, round(12 * e)))
                medida, hueco = QFontMetricsF(fuente), x(max(seguro, desde)) - x(desde)
                # El nombre si cabe y, si no, su tecla.
                for rotulo in (texto, LETRAS.get(gesto, "")):
                    if rotulo and medida.horizontalAdvance(rotulo) + 6 * e < hueco:
                        self.texto(p, QRectF(zona.left(), y, hueco, 24 * e), rotulo,
                                   12 * e, "#10151b")
                        break
        pie = QRectF(x0, panel.top() + 65 * e, ancho, 16 * e)
        self.texto(p, pie, f"−{HISTORICO_S} s", 10.5 * e, "#8d97a4", Qt.AlignmentFlag.AlignLeft)
        self.texto(p, pie, "ahora", 10.5 * e, "#8d97a4", Qt.AlignmentFlag.AlignRight)

    def dibujar_inicio(self, p, w, h, e):
        y = h * 0.40
        self.texto(p, QRectF(0, y - 74 * e, w, 44 * e), "IoH · Vídeo y gestos", 28 * e, TEXTO,
                   negrita=True)
        if not self.camara:
            nota = "Elige la cámara para poder grabar."
        elif not self.camara_lista():
            nota = "Esperando imagen de la cámara…"
        elif self.estado_sensor[0] != sensor.OK:
            nota = "Sin sensor: se guardarán el vídeo y tus etiquetas, pero no los gestos de la red."
        else:
            nota = "Todo listo."
        self.texto(p, QRectF(0, y + 176 * e, w, 26 * e), nota, 15 * e, TEXTO)
        self.texto(p, QRectF(0, y + 212 * e, w, 24 * e),
                   "Mientras grabas, mantén pulsada:  P pase  ·  R recepción  ·  T tiro  ·  "
                   "M manejo  ·  Q reposo", 14 * e, TENUE)
        self.texto(p, QRectF(0, y + 236 * e, w, 24 * e), "Espacio inicia y detiene", 14 * e, TENUE)
        if self.aviso:
            zona = QRectF(40 * e, h - 104 * e, w - 80 * e, 26 * e)
            self.texto(p, zona, self.aviso, 15 * e, ROJO if self.aviso_mal else TEXTO)

    def dibujar_avisos(self, p, w, e):
        y = 24 * e
        if self.simulado and not (self.modo == "inicio" and self.pendientes):
            zona = QRectF(24 * e, y, 180 * e, 34 * e)
            self.caja(p, zona, e, AMARILLO)
            self.texto(p, zona, "MODO SIMULADO", 15 * e, "#20180a", negrita=True)
        elif self.simulado:
            zona = QRectF(24 * e, 72 * e, 180 * e, 34 * e)
            self.caja(p, zona, e, AMARILLO)
            self.texto(p, zona, "MODO SIMULADO", 15 * e, "#20180a", negrita=True)
        g = self.grabador
        if g and (g.error or g.sin_video):
            texto = (f"ERROR DE GUARDADO · {g.error}" if g.error
                     else f"El PC no da abasto: {g.sin_video} fotogramas fuera del vídeo")
            zona = QRectF(220 * e, y, w - 510 * e, 34 * e)
            self.caja(p, zona, e, "#d92d2a" if g.error else AMARILLO)
            self.texto(p, zona, texto, 14 * e, "white" if g.error else "#20180a", negrita=True)


def principal():
    grabacion.DATOS.mkdir(parents=True, exist_ok=True)
    if sys.stderr is None or getattr(sys, "frozen", False):  # Abierta sin consola.
        registro = open(grabacion.DATOS / "app.log", "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stderr = registro
    faulthandler.enable(sys.stderr)
    app = QApplication(sys.argv)
    bloqueo = QLockFile(str(grabacion.DATOS / "app.lock"))
    bloqueo.setStaleLockTime(0)
    if not bloqueo.tryLock(200):
        QMessageBox.information(None, "IoH · Vídeo y gestos", "La aplicación ya está abierta.")
        return 1
    ventana = Pantalla()
    ventana.showMaximized()
    return app.exec()


if __name__ == "__main__":
    sys.exit(principal())
