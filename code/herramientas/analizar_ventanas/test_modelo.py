import csv
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from modelo import Capture, Dataset, simulate, statistics_rows, export_analysis


def capture(labels, step=.25, time=None, name="LUISMI_01.csv"):
    time = np.arange(len(labels)) * step if time is None else np.array(time, dtype=float)
    values = np.tile([1., 0, 0, 0, 0, 0], (len(labels), 1))
    return Capture.build(Path(name), name.split("_")[0], time, values, labels)


class ModelTests(unittest.TestCase):
    def test_duration_uses_sample_support_and_keeps_timestamp_span(self):
        c = capture(["undefined", "pase", "pase", "tiro", "tiro", "undefined"], step=.1)
        s = c.events[0]
        self.assertAlmostEqual(s.start, .1)
        self.assertAlmostEqual(s.end, .3)
        self.assertAlmostEqual(s.duration, .2)
        self.assertAlmostEqual(s.timestamp_span, .1)

    def test_gaps_split_blocks_and_never_fill_a_window(self):
        c = capture(["pase"] * 6, time=[0, 1, 2, 20, 21, 22])
        self.assertEqual(len(c.blocks), 2)
        self.assertEqual([s.duration for s in c.events], [3, 3])
        self.assertEqual(len(simulate(Dataset([c]), 4, .5, .8).windows), 0)

    def test_files_are_not_concatenated(self):
        ds = Dataset([capture(["pase"] * 8), capture(["tiro"] * 8, name="CESAR_01.csv")])
        self.assertEqual(len(simulate(ds, 3, 0, .8).windows), 0)

    def test_tied_classes_are_mixed_even_at_half_threshold(self):
        ds = Dataset([capture(["pase"] * 2 + ["tiro"] * 2, step=1)])
        window = simulate(ds, 4, 0, .5).windows[0]
        self.assertEqual(window.assigned, "mixta")
        self.assertEqual(window.fractions["pase"], .5)

    def test_grid_can_cut_a_gesture_that_fits_by_duration(self):
        labels = ["undefined"] * 16
        labels[3:6] = ["pase"] * 3  # [0.75, 1.50)
        ds = Dataset([capture(labels)])
        no_overlap = simulate(ds, 1, 0, .7).groups[0]
        overlap = simulate(ds, 1, .5, .7).groups[0]
        self.assertEqual(no_overlap["fits_pct"], 100)
        self.assertEqual(no_overlap["contained_pct"], 0)
        self.assertEqual(overlap["contained_pct"], 100)
        self.assertEqual(overlap["accepted_pct"], 100)

    def test_purity_includes_undefined_and_threshold_is_inclusive(self):
        ds = Dataset([capture(["pase"] * 3 + ["undefined"])])
        accepted = simulate(ds, 1, 0, .75)
        rejected = simulate(ds, 1, 0, .8)
        self.assertEqual(accepted.windows[0].assigned, "pase")
        self.assertEqual(rejected.windows[0].assigned, "mixta")
        self.assertEqual(rejected.groups[0]["contained_pct"], 100)
        self.assertEqual(rejected.groups[0]["accepted_pct"], 0)

    def test_window_limit_and_fraction_sums(self):
        ds = Dataset([capture(["pase", "undefined"] * 8)])
        result = simulate(ds, 1, .5, .8)
        self.assertEqual(len(result.windows), 7)
        self.assertAlmostEqual(result.windows[-1].end, 4)
        for w in result.windows:
            self.assertAlmostEqual(sum(w.fractions.values()), 1)

    def test_statistics_show_long_tail_and_single_sample(self):
        labels = ["pase"] + ["undefined"] + ["pase"] * 2 + ["undefined"] + ["pase"] * 10 + ["undefined"]
        row = statistics_rows(Dataset([capture(labels, step=1)]))[0]
        self.assertEqual(row["n"], 3)
        self.assertEqual(row["p50"], 2)
        self.assertAlmostEqual(row["mean"], 13 / 3)
        self.assertAlmostEqual(row["p95"], 9.2)
        self.assertEqual(row["max"], 10)
        self.assertEqual(row["singletons"], 1)

    def test_continuous_classes_do_not_receive_event_coverage(self):
        result = simulate(Dataset([capture(["manejo"] * 16)]), 1, .5, .8)
        row = result.groups[0]
        self.assertIsNone(row["contained_pct"])
        self.assertEqual(row["assigned_windows"], 7)

    def test_invalid_times_labels_and_settings_are_rejected(self):
        with self.assertRaises(ValueError):
            capture(["pase"] * 3, time=[0, 0, 1])
        with self.assertRaises(ValueError):
            capture(["otro"] * 3)
        ds = Dataset([capture(["pase"] * 8)])
        for settings in ((0, .5, .8), (1, 1, .8), (1, -.1, .8), (1, .5, .4), (float('nan'), .5, .8)):
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                simulate(ds, *settings)

    def test_loading_export_and_input_hashes(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            path = folder / "LUISMI_01.csv"
            with path.open("w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow(["pc_time_iso", "xiao_time_us", "sequence", "ax_g", "ay_g", "az_g", "gx_dps", "gy_dps", "gz_dps", "label"])
                for i in range(16):
                    writer.writerow(["2026-12-11T12:00:00", i*250000, i, 1, 0, 0, 0, 0, 0, "pase"])
            before = path.read_bytes()
            ds = Dataset.load(folder)
            export_analysis(ds, folder / "salida", 1, .5, .8)
            manifest = json.loads((folder / "salida" / "analisis.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["inputs"][path.name], hashlib.sha256(before).hexdigest())
            self.assertEqual(path.read_bytes(), before)
            self.assertTrue((folder / "salida" / "comparativa_ventanas.csv").exists())
            path.write_bytes(before + b"\n")
            with self.assertRaises(ValueError):
                export_analysis(ds, folder / "salida", 1, .5, .8)


if __name__ == "__main__":
    unittest.main()
