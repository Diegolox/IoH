import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
import unittest
from unittest.mock import patch

import matplotlib
matplotlib.use("Agg")

import ventana
from ventana import COMPARACION, Ventana, carpetas_de_salida


def crear_csv(path, etiqueta="tiro"):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["pc_time_iso", "xiao_time_us", "sequence", "ax_g", "ay_g", "az_g",
                         "gx_dps", "gy_dps", "gz_dps", "label"])
        for i in range(80):
            writer.writerow([f"2026-12-11T12:00:{i // 20:02d}.{i % 20 * 50000:06d}", i * 50000, i,
                             1, 0, 0, i, 0, 0, etiqueta if 10 <= i < 25 else "undefined"])
    return path


class VentanaTests(unittest.TestCase):
    def setUp(self):
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.base = Path(temporal.name).resolve()
        self.datos, self.salida = self.base / "datos", self.base / "salida"
        self.a = crear_csv(self.datos / "A.csv")
        self.b = crear_csv(self.datos / "B.csv")
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.app = Ventana(self.root, carpeta=self.datos)

    def fila(self, path):
        return next(f for f, p in self.app.csv.items() if p == path)

    def elegir(self, *claves):
        for clave, variable in self.app.elegidas.items():
            variable.set(clave in claves)
        self.app.refrescar()

    def guardar(self, sobrescribir=True):
        self.app.destino = self.salida
        with patch.object(ventana.messagebox, "askyesno", return_value=sobrescribir) as pregunta, \
                patch.object(ventana.messagebox, "showwarning") as aviso:
            self.app.guardar()
            while self.app.trabajo:
                self.root.update()
        return pregunta, aviso

    def archivos(self):
        return {p.relative_to(self.salida).as_posix() for p in self.salida.rglob("*") if p.is_file()}

    def test_abre_sin_marcar_y_ver_no_guarda(self):
        self.assertEqual(self.app.rutas(), [])
        antes = set(self.base.rglob("*"))
        self.app.alternar([self.fila(self.a)])
        self.elegir(*self.app.elegidas)
        for indice in range(len(self.app.vistas)):
            self.app.ir(indice)
            self.root.update()
            self.app.dibujar()
            self.assertIsNotNone(self.app.lienzo)
        self.assertEqual(set(self.base.rglob("*")), antes)

    def test_guarda_solo_lo_marcado_y_conserva_el_csv(self):
        original = self.a.read_bytes()
        self.app.alternar([self.fila(self.a)])
        self.elegir("ejes")
        self.guardar()
        self.assertEqual(self.archivos(), {"A/ejes.png"})
        self.assertEqual(self.a.read_bytes(), original)

    def test_varios_con_comparacion_y_resumen(self):
        self.app.marcar_todos(True)
        self.elegir("movimiento", COMPARACION)
        self.app.con_resumen.set(True)
        self.guardar()
        self.assertEqual(self.archivos(), {
            "A/movimiento.png", "A/resumen.md", "B/movimiento.png", "B/resumen.md",
            "comparacion_gestos.png", "resumen_pruebas.md"})
        self.assertNotIn("ejes.png", (self.salida / "A/resumen.md").read_text(encoding="utf-8"))

    def test_pregunta_antes_de_reemplazar(self):
        self.app.alternar([self.fila(self.a)])
        self.guardar()[0].assert_not_called()
        archivo = self.salida / "A/movimiento.png"
        archivo.write_bytes(b"previo")
        self.guardar(sobrescribir=False)[0].assert_called_once()
        self.assertEqual(archivo.read_bytes(), b"previo")

    def test_cancelar_carpeta_no_guarda(self):
        self.app.alternar([self.fila(self.a)])
        with patch.object(ventana.filedialog, "askdirectory", return_value=""):
            self.app.guardar()
        self.assertIsNone(self.app.trabajo)
        self.assertFalse(self.salida.exists())

    def test_cancelar_guardado(self):
        self.app.marcar_todos(True)
        self.app.destino = self.salida
        self.app.guardar()
        self.app.guardar()
        self.root.update()
        self.assertIsNone(self.app.trabajo)
        self.assertIn("Guardar 2", self.app.boton_guardar.cget("text"))

    def test_csv_incompatible_no_impide_los_demas(self):
        malo = self.datos / "malo.csv"
        malo.write_text("a,b\n1,2\n", encoding="utf-8")
        self.app.agregar([malo], marcar=True)
        self.app.alternar([self.fila(self.a)])
        aviso = self.guardar()[1]
        aviso.assert_called_once()
        self.assertEqual(self.archivos(), {"A/movimiento.png"})

    def test_no_repite_y_quitar_no_borra(self):
        self.app.agregar([self.a], marcar=True)
        self.assertEqual(len(self.app.csv), 2)
        self.app.lista.selection_set(self.fila(self.a))
        self.app.quitar()
        self.assertEqual(self.app.rutas(), [])
        self.assertTrue(self.a.exists())

    def test_homonimos_en_carpetas_distintas(self):
        rutas = [Path("uno/A.csv"), Path("dos/A.csv"), Path("otra/dos/A.csv")]
        nombres = [p.name for p in carpetas_de_salida(rutas, Path("s")).values()]
        self.assertEqual(nombres, ["A", "A (dos)", "A (dos) 2"])


if __name__ == "__main__":
    unittest.main()
