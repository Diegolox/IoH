import codecs
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import tkinter as tk
from types import SimpleNamespace

from re_etiquetador import Captura, Editor


HEADER = b"xiao_time_us;ax_g;ay_g;az_g;gx_dps;gy_dps;gz_dps;label;extra\r\n"
DATA = (
    b"4294967280;1.000;0;0;0;0;0;pase;a\r\n"
    b'4;2.000;0;0;0;0;0;undefined;"b;c"\r\n'
    b'24;3.000;0;0;0;0;0;tiro;"d\r\ne"'
)
ORIGINAL = codecs.BOM_UTF8 + HEADER + DATA


class CapturaTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "movimiento.csv"
        self.path.write_bytes(ORIGINAL)
        self.capture = Captura(self.path)

    def test_guarda_solo_etiquetas_y_conserva_la_primera_copia(self):
        self.capture.apply(1, 2, "manejo")
        self.assertEqual(self.path.read_bytes(), ORIGINAL)
        self.assertEqual(self.capture.save(), 2)
        self.assertEqual(
            self.path.read_bytes(),
            ORIGINAL.replace(b";undefined;", b";manejo;").replace(b";tiro;", b";manejo;"),
        )
        self.capture.apply(1, 1, "reposo")
        self.capture.save()
        self.assertEqual(self.capture.backup.read_bytes(), ORIGINAL)
        self.assertEqual(Captura(self.path).labels, ["pase", "reposo", "manejo"])

    def test_seleccion_invertida_y_clic_sobre_una_muestra(self):
        self.assertEqual(self.capture.times, [0, 0.000020, 0.000040])
        self.assertEqual(self.capture.selection(0.000039, 0.000019), (1, 2))
        self.assertEqual(self.capture.selection(0.000019, 0.000019), (1, 1))

    def test_deshacer_despues_de_guardar_vuelve_a_marcar_cambios(self):
        self.capture.apply(0, 1, "reposo")
        self.capture.save()
        self.assertFalse(self.capture.dirty)
        self.capture.undo()
        self.assertTrue(self.capture.dirty)
        self.capture.save()
        self.assertEqual(self.path.read_bytes(), ORIGINAL)

    def test_no_sobrescribe_cambios_externos(self):
        self.capture.apply(0, 0, "reposo")
        external = ORIGINAL.replace(b";pase;", b";tiro;")
        self.path.write_bytes(external)
        with self.assertRaises(ValueError):
            self.capture.save()
        self.assertEqual(self.path.read_bytes(), external)
        self.assertFalse(self.capture.backup.exists())


class NavegacionTest(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.editor = Editor(self.root)
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "movimiento.csv"
        self.path.write_bytes(ORIGINAL)

    def test_barra_sigue_el_zoom_desplazamiento_y_reinicio(self):
        editor = self.editor
        self.assertEqual(editor.scrollbar.get(), (0.0, 1.0))
        editor.open(self.path)
        editor.zoom(SimpleNamespace(x=62, delta=120))
        self.assertAlmostEqual(editor.scrollbar.get()[1], 0.8)
        editor.set_view(0.0001, 0.0004)
        self.assertEqual(editor.scrollbar.get(), (0.1, 0.5))
        editor.reset_view()
        self.assertEqual(editor.scrollbar.get(), (0.0, 1.0))

    def press(self, keysym, state=0, widget=None):
        self.root.deiconify()
        self.root.update()
        target = widget or self.editor.canvas
        target.focus_force()
        self.root.update()
        target.event_generate("<KeyPress>", keysym=keysym, state=state)

    def test_atajos_etiquetan_solo_la_seleccion_y_permiten_deshacer(self):
        editor = self.editor
        editor.open(self.path)
        editor.selected = (1, 2)
        editor.shortcuts_switch.invoke()
        for key, label in (("m", "manejo"), ("p", "pase"), ("r", "recepcion"),
                           ("t", "tiro"), ("q", "reposo"), ("M", "manejo"),
                           ("Delete", "undefined"), ("q", "reposo"),
                           ("BackSpace", "undefined")):
            with self.subTest(key=key):
                previous = editor.capture.labels.copy()
                self.press(key)
                self.assertEqual(editor.capture.labels, ["pase", label, label])
                self.assertEqual(editor.selected, (1, 2))
                self.press("z", state=4)
                self.assertEqual(editor.capture.labels, previous)
        self.assertEqual(self.path.read_bytes(), ORIGINAL)

    def test_atajos_sin_captura_o_seleccion_no_modifican_nada(self):
        self.editor.shortcuts_switch.invoke()
        self.press("m")
        self.editor.open(self.path)
        self.press("Delete")
        self.assertFalse(self.editor.capture.dirty)
        self.assertEqual(self.editor.capture.history, [])

    def test_atajos_respetan_modificadores(self):
        editor = self.editor
        editor.open(self.path)
        editor.selected = (1, 2)
        editor.shortcuts_switch.invoke()
        alt = 0x20000 if self.root.tk.call("tk", "windowingsystem") == "win32" else 0x8
        for state in (4, alt):
            self.press("m", state=state)
        self.assertFalse(editor.capture.dirty)
        # Seleccionar en la gráfica devuelve el foco tras usar el selector.
        editor.combo.focus_force()
        editor.canvas.event_generate("<ButtonPress-1>", x=62, y=40)
        editor.canvas.event_generate("<ButtonRelease-1>", x=62, y=40)
        self.root.update()
        self.assertEqual(self.root.focus_get(), editor.canvas)

    def test_bloq_num_de_windows_no_bloquea_las_etiquetas(self):
        if self.root.tk.call("tk", "windowingsystem") != "win32":
            self.skipTest("El estado 0x8 corresponde a Bloq Num en Windows")
        editor = self.editor
        editor.open(self.path)
        editor.selected = (1, 2)
        editor.shortcuts_switch.invoke()
        for key, label, state in (("p", "pase", 0x8), ("r", "recepcion", 0x8),
                                  ("t", "tiro", 0x8), ("m", "manejo", 0x8),
                                  ("q", "reposo", 0x8),
                                  ("Delete", "undefined", 0x40008),
                                  ("P", "pase", 0xA),
                                  ("BackSpace", "undefined", 0x8)):
            with self.subTest(key=key, state=hex(state)):
                self.press(key, state=state)
                self.assertEqual(editor.capture.labels, ["pase", label, label])

    def test_p_aplica_con_el_foco_en_el_selector(self):
        self.editor.open(self.path)
        self.root.deiconify()
        self.root.update()
        self.editor.set_view(0, self.editor.capture.times[-1])
        first = int(self.editor.x_at(self.editor.capture.times[1]))
        last = int(self.editor.x_at(self.editor.capture.times[2]))
        self.editor.canvas.event_generate("<ButtonPress-1>", x=first, y=40)
        self.editor.canvas.event_generate("<B1-Motion>", x=last, y=40)
        self.editor.canvas.event_generate("<ButtonRelease-1>", x=last, y=40)
        self.assertEqual(self.editor.selected, (1, 2))
        self.editor.shortcuts_switch.invoke()
        for widget in (self.editor.combo, self.editor.apply_button,
                       self.editor.scrollbar, self.editor.shortcuts_switch):
            with self.subTest(widget=widget.winfo_class()):
                self.press("p", widget=widget)
                self.assertEqual(self.editor.capture.labels, ["pase", "pase", "pase"])
                self.editor.undo()

    def test_interruptor_desactivado_por_defecto_y_reversible(self):
        editor = self.editor
        editor.open(self.path)
        editor.selected = (1, 2)
        editor.update_controls()
        self.assertFalse(editor.shortcuts_enabled.get())
        self.press("p")
        self.assertFalse(editor.capture.dirty)
        # El etiquetado con el botón sigue disponible con los atajos apagados.
        editor.label.set("Manejo")
        editor.apply_button.invoke()
        self.assertEqual(editor.capture.labels, ["pase", "manejo", "manejo"])
        editor.shortcuts_switch.invoke()
        self.press("p")
        self.assertEqual(editor.capture.labels, ["pase", "pase", "pase"])
        editor.shortcuts_switch.invoke()
        self.press("Delete")
        self.press("m")
        self.assertEqual(editor.capture.labels, ["pase", "pase", "pase"])
        self.assertEqual(editor.selected, (1, 2))

    def test_arrastre_recorridos_y_limites_conservan_zoom_y_seleccion(self):
        editor = self.editor
        editor.open(self.path)
        editor.selected = (1, 2)
        editor.set_view(0, 0.0004)
        # Se ejercita el callback real de Tk.
        command = editor.scrollbar.cget("command")
        self.root.tk.call(command, "moveto", "0.5")
        self.assertAlmostEqual(editor.view[0], 0.0005)
        self.assertAlmostEqual(editor.view[1] - editor.view[0], 0.0004)
        self.root.tk.call(command, "moveto", "1")
        self.assertAlmostEqual(editor.scrollbar.get()[0], 0.6)
        self.assertEqual(editor.scrollbar.get()[1], 1.0)
        self.root.tk.call(command, "scroll", "-1", "pages")
        self.assertAlmostEqual(editor.view[0], 0.00024)
        self.root.tk.call(command, "scroll", "-1", "units")
        self.assertAlmostEqual(editor.view[0], 0.00020)
        self.root.tk.call(command, "moveto", "-1")
        self.assertEqual(editor.view[0], 0)
        self.assertAlmostEqual(editor.view[1], 0.0004)
        self.assertEqual(editor.selected, (1, 2))
        self.assertFalse(editor.capture.dirty)
        self.assertEqual(self.path.read_bytes(), ORIGINAL)


if __name__ == "__main__":
    unittest.main()
