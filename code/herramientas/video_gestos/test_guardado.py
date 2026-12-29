"""Pruebas del guardado y del formato de mensaje. No necesitan webcam ni placa."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

import av
import numpy as np

import camara
import grabacion
import protocolo
import sensor
from protocolo import Mensaje


def leer_csv(ruta):
    with ruta.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


def imagen(n=0, alto=240, ancho=320):
    return np.full((alto, ancho, 3), (n * 5) % 255, np.uint8)


def esperar(condicion, limite=10):
    fin = time.monotonic() + limite
    while not condicion():
        if time.monotonic() > fin:
            raise AssertionError("tiempo agotado")
        time.sleep(0.01)


class Protocolo(unittest.TestCase):
    def test_ida_y_vuelta(self):
        m = Mensaje("tiro", 87, 65535, 123456)
        self.assertEqual(protocolo.leer(protocolo.escribir(m)), m)
        self.assertEqual(protocolo.escribir(m).hex(), "40e20100ffff0357")

    def test_rechaza_lo_que_no_encaja(self):
        for datos in (b"", bytes(18), bytes([0, 0, 0, 0, 0, 0, 9, 50]), bytes([0] * 7 + [101])):
            with self.assertRaises(ValueError):
                protocolo.leer(datos)


class Guardado(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name) / "pendientes"
        self.destino = Path(temporal.name) / "destino ñ"
        self.destino.mkdir()

    def grabar(self, simulado=False, tiempos=None):
        """Sesión con reloj controlado: devuelve el grabador abierto y su t0."""
        g = grabacion.Grabador(simulado, raiz=self.raiz)
        t0 = time.perf_counter()
        g.preparar(imagen())
        g.comenzar(imagen(), t0)
        for n, t in enumerate(tiempos or [k / 30 for k in range(1, 60)], 1):
            esperar(lambda: not g.cola.full())
            g.fotograma(imagen(n), t0 + t)
        return g, t0

    def test_sesion_completa_con_el_mismo_reloj(self):
        # Fotogramas irregulares, con un hueco de 1 s, como en una webcam real.
        tiempos = [0.033, 0.070, 0.101, 1.1, 1.133, 1.2]
        g, t0 = self.grabar(tiempos=tiempos)
        g.gesto(protocolo.escribir(Mensaje("pase", 90, 65535, 1000)), t0 + 0.5)
        g.etiquetar("pase", t0 + 0.6)
        g.gesto(protocolo.escribir(Mensaje("tiro", 80, 2, 1500)), t0 + 0.75)
        g.gesto(b"\x01\x02", t0 + 0.8)
        g.etiquetar("tiro", t0 + 0.9)  # Cambio directo de tecla.
        carpeta = g.cerrar(t0 + 1.25)
        self.assertEqual(g.error, "")

        gestos = leer_csv(carpeta / "gestos.csv")
        self.assertEqual([f["t_ms"] for f in gestos], ["500.0", "750.0", "800.0"])
        self.assertEqual([f["gesto"] for f in gestos], ["pase", "tiro", ""])
        self.assertEqual([f["mensajes_perdidos"] for f in gestos], ["", "2", ""])
        self.assertEqual([f["etiqueta_usuario"] for f in gestos], ["undefined", "pase", "pase"])
        self.assertEqual((gestos[2]["valido"], gestos[2]["crudo_hex"]), ("0", "0102"))

        etiquetas = leer_csv(carpeta / "etiquetas.csv")
        self.assertEqual([(f["inicio_ms"], f["fin_ms"], f["etiqueta"]) for f in etiquetas],
                         [("600.0", "900.0", "pase"), ("900.0", "1250.0", "tiro")])

        fotogramas = leer_csv(carpeta / "fotogramas.csv")
        self.assertEqual([f["fotograma_video"] for f in fotogramas], list("0123456"))
        with av.open(str(carpeta / "video.mp4")) as video:
            self.assertEqual(len(video.streams), 1)  # Sin audio.
            instantes = [f.time * 1000 for f in video.decode(video=0)]
        self.assertEqual(len(instantes), 7)
        for real, anotado in zip(instantes, fotogramas):
            self.assertAlmostEqual(real, float(anotado["t_ms"]), delta=0.1)

        sesion = json.loads((carpeta / "sesion.json").read_text("utf-8"))
        self.assertTrue(sesion["terminada"])
        self.assertEqual((sesion["gestos"], sesion["mensajes_perdidos"],
                          sesion["mensajes_no_validos"]), (2, 2, 1))

    def test_reconectar_no_cuenta_mensajes_perdidos(self):
        g, t0 = self.grabar()
        g.gesto(protocolo.escribir(Mensaje("pase", 90, 500, 0)), t0 + 0.1)
        g.evento("sensor", "desconectado")
        g.gesto(protocolo.escribir(Mensaje("pase", 90, 3, 0)), t0 + 0.2)
        g.cerrar(t0 + 2)
        self.assertEqual(g.perdidos, 0)

    def test_guardar_en_destino_y_no_pisar(self):
        carpeta = self.grabar(simulado=True)[0]
        carpeta = carpeta.cerrar(time.perf_counter() + 2)
        self.assertTrue(all("simulado" in p.name for p in carpeta.iterdir()))
        (self.destino / carpeta.name).mkdir()
        final = grabacion.guardar_en(carpeta, self.destino)
        self.assertEqual(final.name, carpeta.name + "_2")
        self.assertEqual({p.stem.split("_")[0] for p in final.iterdir()},
                         {"video", "gestos", "etiquetas", "fotogramas", "eventos", "sesion"})
        self.assertEqual(grabacion.pendientes(self.raiz), [])
        self.assertEqual(list(self.raiz.iterdir()), [])

    def test_si_falla_la_copia_sigue_pendiente(self):
        g, t0 = self.grabar()
        carpeta = g.cerrar(t0 + 2)
        with mock.patch("grabacion.shutil.copytree", side_effect=OSError("USB retirado")):
            with self.assertRaises(OSError):
                grabacion.guardar_en(carpeta, self.destino)
        self.assertEqual(grabacion.pendientes(self.raiz), [carpeta])
        self.assertGreater((carpeta / "video.mp4").stat().st_size, 1000)

    def test_si_falla_el_video_los_csv_siguen(self):
        g, t0 = self.grabar(tiempos=[0.03])
        g.video = mock.Mock(encode=mock.Mock(side_effect=OSError("disco")))
        esperar(g.cola.empty)
        for n in range(2, 6):
            g.fotograma(imagen(n), t0 + n / 30)
        esperar(lambda: g.error)
        g.gesto(protocolo.escribir(Mensaje("pase", 90, 1, 0)), t0 + 0.5)
        carpeta = g.cerrar(t0 + 1)
        self.assertIn("disco", g.error)
        self.assertEqual(len(leer_csv(carpeta / "gestos.csv")), 1)
        self.assertEqual(len(leer_csv(carpeta / "fotogramas.csv")), 6)

    def test_si_el_pc_no_da_abasto_queda_anotado(self):
        g, t0 = self.grabar(tiempos=[0.03])
        esperar(g.cola.empty)
        with mock.patch.object(g.cola, "put_nowait", side_effect=grabacion.queue.Full):
            g.fotograma(imagen(), t0 + 0.06)
        g.fotograma(imagen(), t0 + 0.09)
        carpeta = g.cerrar(t0 + 0.1)
        filas = leer_csv(carpeta / "fotogramas.csv")
        self.assertEqual(sorted(f["fotograma_video"] for f in filas), ["", "0", "1", "2"])
        self.assertEqual(g.sin_video, 1)

    def test_cierre_de_golpe(self):
        """Se mata el proceso con una tecla pulsada, sin dejarle cerrar nada."""
        codigo = (
            "import sys, time, camara, grabacion, sensor\n"
            "c = camara.Camara(camara.SIMULADA); c.start()\n"
            "while c.ultimo is None: time.sleep(.01)\n"
            "g = grabacion.Grabador(True, raiz=sys.argv[1]); c.empezar(g)\n"
            "s = sensor.SensorSimulado(g.gesto, lambda *_: None, 1); s.start()\n"
            "time.sleep(2); g.etiquetar('manejo', time.perf_counter())\n"
            "time.sleep(2.5); print('listo', flush=True); time.sleep(60)\n")
        proceso = subprocess.Popen([sys.executable, "-c", codigo, str(self.raiz)],
                                   stdout=subprocess.PIPE, cwd=Path(__file__).parent)
        self.assertEqual(proceso.stdout.readline().strip(), b"listo")
        proceso.kill()
        proceso.wait()
        proceso.stdout.close()

        carpeta, = grabacion.pendientes(self.raiz)
        grabacion.recuperar(carpeta)
        with av.open(str(carpeta / "video_simulado.mp4")) as video:
            fotogramas = sum(1 for _ in video.decode(video=0))
        anotados = leer_csv(carpeta / "fotogramas_simulado.csv")
        self.assertGreater(fotogramas, 90)
        self.assertLess(len(anotados) - fotogramas, 45)
        self.assertGreater(len(leer_csv(carpeta / "gestos_simulado.csv")), 4)
        etiqueta, = leer_csv(carpeta / "etiquetas_simulado.csv")
        self.assertEqual((etiqueta["etiqueta"], etiqueta["cierre"]), ("manejo", "recuperada"))
        self.assertGreater(float(etiqueta["duracion_ms"]), 2000)
        grabacion.recuperar(carpeta)  # Repetirlo no duplica nada.
        self.assertEqual(len(leer_csv(carpeta / "etiquetas_simulado.csv")), 1)


class SensorBLE(unittest.TestCase):
    """Recorrido completo de la conexión con una placa imitada."""
    def test_conecta_recibe_se_corta_y_reconecta(self):
        entorno = {"conexiones": 0, "gestos": True}

        class Cliente:
            def __init__(self, _, disconnected_callback, **__):
                self.al_cortar = disconnected_callback
                self.services = self

            def get_characteristic(self, uuid):
                return uuid if entorno["gestos"] else None

            async def __aenter__(self):
                entorno["conexiones"] += 1
                return self

            async def __aexit__(self, *_):
                pass

            async def start_notify(self, _, al_recibir):
                entorno["cliente"] = self
                al_recibir(None, bytearray(protocolo.escribir(Mensaje("pase", 90, 1, 5))))

        async def buscar(*_, **__):
            return "placa"

        recibidos, estados = [], []
        with mock.patch("bleak.BleakClient", Cliente), \
                mock.patch("bleak.BleakScanner.find_device_by_filter", buscar), \
                mock.patch("sensor.REINTENTO_S", 0.05):
            s = sensor.SensorBLE(lambda d, t: recibidos.append(d),
                                 lambda e, d: estados.append((e, d)))
            s.start()
            esperar(lambda: (sensor.OK, "conectado") in estados)
            cliente = entorno["cliente"]
            entorno["gestos"] = False  # Al volver, la placa tiene el firmware 03.
            s.bucle.call_soon_threadsafe(cliente.al_cortar, cliente)
            esperar(lambda: (sensor.MAL, "firmware sin gestos") in estados)
            s.detener()
            s.join(3)
        self.assertFalse(s.is_alive())
        self.assertEqual(protocolo.leer(recibidos[0]).gesto, "pase")
        self.assertEqual(estados[:3], [(sensor.BUSCANDO, "buscando…"), (sensor.OK, "conectado"),
                                       (sensor.MAL, "desconectado")])


class CapturaFalsa:
    """Webcam que se desenchufa tras 5 fotogramas y vuelve al reabrirla."""
    def __init__(self):
        self.quedan = 5

    def isOpened(self):
        return True

    def grab(self):
        time.sleep(0.005)
        self.quedan -= 1
        return self.quedan >= 0

    def retrieve(self):
        return True, imagen()

    def release(self):
        pass


class Camara(unittest.TestCase):
    def test_no_abre_otra_camara_si_falta_la_elegida(self):
        otra = camara.Fuente("Integrada", 0, 700)
        with mock.patch("camara.buscar_camaras", return_value=[otra]):
            with self.assertRaises(OSError):
                camara._abrir(camara.Fuente("UGREEN", 0, 700))

    def test_reabre_si_se_desconecta(self):
        aperturas = []

        def abrir(_):
            aperturas.append(1)
            return CapturaFalsa()

        with mock.patch("camara.REINTENTO_S", 0.05):
            c = camara.Camara(camara.Fuente("falsa"), abrir)
            self.assertEqual(c.estado(c.creada + 1), "abriendo")
            self.assertEqual(c.estado(c.creada + 60), "mal")
            c.start()
            esperar(lambda: len(aperturas) >= 3)
            c.detener()
            c.join(2)
        t = c.ultimo[1]
        self.assertEqual((c.estado(t + 0.5), c.estado(t + 1.5)), ("ok", "mal"))


if __name__ == "__main__":
    unittest.main()
