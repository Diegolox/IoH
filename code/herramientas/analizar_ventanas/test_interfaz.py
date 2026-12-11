from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import tkinter as tk
import unittest
from unittest.mock import patch

from analizar_ventanas import App


def close_root(root):
    root.update_idletasks()
    root.destroy()


def fixture(path):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["pc_time_iso", "xiao_time_us", "sequence", "ax_g", "ay_g", "az_g", "gx_dps", "gy_dps", "gz_dps", "label"])
        for i in range(80):
            writer.writerow(["2026-12-11T12:00:00", i*50000, i, 1, 0, 0, i, 0, 0,
                             "tiro" if 10 <= i < 25 else "undefined"])


class InterfaceTests(unittest.TestCase):
    def test_invalid_parameters_preserve_evaluated_player_and_dataset(self):
        root = tk.Tk()
        root.withdraw()
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(close_root, root)
        fixture(Path(folder.name) / "LUISMI_01.csv")
        fixture(Path(folder.name) / "CESAR_01.csv")
        app = App(root, Path(folder.name))
        root.update()
        previous = app.dataset
        app.length.set("no-valido")
        app.player_var.set("LUISMI")
        with patch("analizar_ventanas.messagebox.showerror"):
            app.evaluate()
        app.gesture_var.set("Pase")
        app.refresh_views()
        self.assertIsNone(app.player)
        self.assertEqual(app.player_var.get(), "Todos")
        self.assertEqual({r["player"] for r in app.result.groups}, set(previous.players))
        with patch("analizar_ventanas.messagebox.showerror"):
            app.load(previous.folder)
        self.assertIs(app.dataset, previous)

    def test_load_filter_parameters_and_trace_selection(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "LUISMI_01.csv"
            fixture(path)
            root = tk.Tk()
            root.withdraw()
            self.addCleanup(close_root, root)
            app = App(root, Path(temp))
            root.update()
            self.assertEqual(len(app.dataset.captures), 1)
            self.assertEqual(len(app.stats_tree.get_children()), 1)
            self.assertEqual(len(app.candidate_tree.get_children()), 8)
            self.assertEqual(len(app.event_fig.axes), 2)
            self.assertEqual(len(app.movement_fig.axes), 4)
            self.assertIn(("tiro", None), app.profile_cache)
            app.length.set("0,75")
            app.overlap.set("75")
            app.threshold.set("50")
            app.player_var.set("LUISMI")
            app.evaluate()
            root.update()
            self.assertEqual(app.settings, (.75, .75, .5))
            self.assertTrue(all(w.player == "LUISMI" for w in app.result.windows))
            app.gesture_var.set("Pase")
            app.refresh_views()
            root.update()
            self.assertEqual(len(app.event_tree.get_children()), 0)
            self.assertEqual(len(app.event_fig.axes), 0)
            self.assertEqual(len(app.movement_fig.axes), 4)
            app.gesture_var.set("Tiro")
            app.refresh_views()
            app.candidate_tree.selection_set("2")
            app.choose_candidate()
            root.update()
            self.assertEqual(app.settings[0], 1.)
            self.assertEqual(len(app.event_fig.axes), 2)


if __name__ == "__main__":
    unittest.main()
