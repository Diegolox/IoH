"""Pruebas de la ventana con cámara y sensor simulados, sin pantalla real."""
import csv
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

import app
import camara
import grabacion
import protocolo
import sensor

qt = QApplication.instance() or QApplication([])


class Ventana(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        raiz = Path(temporal.name)
        self.pendientes, self.destino = raiz / "pendientes", raiz / "destino"
        self.destino.mkdir()
        self.elegida = ""
        for parche in (mock.patch.object(grabacion, "PENDIENTES", self.pendientes),
                       mock.patch.object(app, "AJUSTES", raiz / "ajustes.json"),
                       mock.patch.object(app.QFileDialog, "getExistingDirectory",
                                         lambda *_: self.elegida)):
            parche.start()
            self.addCleanup(parche.stop)
        self.v = self.abrir()

    def abrir(self):
        v = app.Pantalla()
        v.resize(1280, 720)
        v.show()
        self.addCleanup(self.cerrar, v)
        return v

    def cerrar(self, v):
        v.close()
        self.esperar(lambda: not v.isVisible())
        v.reloj.stop()

    def esperar(self, condicion, limite=10):
        fin = time.monotonic() + limite
        while not condicion():
            self.assertLess(time.monotonic(), fin, "tiempo agotado")
            QTest.qWait(10)

    def preparar(self):
        self.v.elegir_camara(camara.SIMULADA)
        self.v.elegir_sensor(sensor.SensorSimulado)
        self.esperar(self.v.camara_lista)

    def filas(self, carpeta, nombre):
        with (carpeta / f"{nombre}_simulado.csv").open(newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f, delimiter=";"))

    def test_sin_camara_no_se_graba(self):
        QTest.qWait(50)
        self.assertFalse(self.v.b_iniciar.isEnabled())
        QTest.keyClick(self.v, Qt.Key.Key_Space)
        self.assertEqual(self.v.modo, "inicio")

    def test_grabar_etiquetar_cancelar_y_guardar_despues(self):
        self.preparar()
        QTest.qWait(50)
        QTest.mouseClick(self.v.b_iniciar, Qt.MouseButton.LeftButton)
        self.assertEqual(self.v.modo, "grabando")
        QTest.keyPress(self.v, Qt.Key.Key_P)
        QTest.qWait(300)
        QTest.keyPress(self.v, Qt.Key.Key_T)   # Dos teclas: sin etiqueta.
        QTest.qWait(200)
        QTest.keyRelease(self.v, Qt.Key.Key_P)
        QTest.qWait(1000)
        QTest.keyRelease(self.v, Qt.Key.Key_T)
        QTest.keyClick(self.v, Qt.Key.Key_Space)
        self.esperar(lambda: self.v.modo == "inicio" and self.v.pendientes == 1)
        self.elegida = str(self.destino)
        self.v.guardar_pendientes()
        self.esperar(lambda: self.v.guardada and self.v.modo == "inicio")
        QTest.qWait(50)
        self.assertEqual(self.v.pendientes, 0)
        carpeta, = self.destino.iterdir()
        self.assertEqual([f["etiqueta"] for f in self.filas(carpeta, "etiquetas")],
                         ["pase", "tiro"])
        self.assertGreater(len(self.filas(carpeta, "gestos")), 1)
        self.assertGreater(len(self.filas(carpeta, "fotogramas")), 35)

    def test_cerrar_la_ventana_grabando_no_pierde_nada(self):
        self.preparar()
        self.v.iniciar()
        QTest.qWait(400)
        self.v.close()
        self.assertTrue(self.v.isVisible())  # Espera a cerrar los archivos.
        self.esperar(lambda: not self.v.isVisible())
        self.assertEqual(self.abrir().pendientes, 1)  # Al volver, sigue ahí.

    def test_indicadores_de_sensor_y_gesto(self):
        self.preparar()
        self.v.elegir_sensor(None)
        self.assertEqual(self.v.estado_sensor[0], "sin")
        t = time.perf_counter()
        self.v.al_cambiar(sensor.OK, "conectado")
        self.v.al_recibir(protocolo.escribir(protocolo.Mensaje("tiro", 80, 1, 0)), t)
        self.v.latido()
        self.assertEqual(self.v.gesto, ("tiro", t))
        # Sin mensajes sigue en verde: no se conoce la cadencia de la placa.
        self.assertEqual(self.v.estado_sensor[0], sensor.OK)
        self.v.al_cambiar(sensor.MAL, "desconectado")
        self.v.latido()
        self.assertIsNotNone(self.v.red.tramos[-1][2])
        self.v.grab()

    def test_perder_el_foco_suelta_las_teclas(self):
        self.preparar()
        self.v.iniciar()
        QTest.keyPress(self.v, Qt.Key.Key_M)
        self.assertEqual(self.v.etiqueta(), "manejo")
        with mock.patch.object(self.v, "isActiveWindow", return_value=False):
            self.v.changeEvent(app.QEvent(app.QEvent.Type.ActivationChange))
        self.assertIsNone(self.v.etiqueta())
        self.assertIsNone(self.v.grabador.etiqueta)


if __name__ == "__main__":
    unittest.main()
