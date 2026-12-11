import csv
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from preparar_edge_impulse import Capture, Dataset, build_windows, export_dataset


def capture(labels, name="CARLOS_01_prueba.csv", time=None):
    time = np.arange(len(labels)) / 100 if time is None else time
    values = np.column_stack([np.asarray(time) + i for i in range(6)])
    return Capture.build(Path(name), name.split("_")[0], time, values, labels)


class WindowTests(unittest.TestCase):
    def test_context_varies_and_contains_whole_event(self):
        cap = capture(["undefined"] * 200 + ["tiro"] * 60 + ["undefined"] * 440)
        windows, issues = build_windows(cap)
        self.assertEqual(len(windows), 3)
        self.assertEqual(issues, [])
        before = [w.before for w in windows]
        self.assertGreater(max(before) - min(before), .7)
        for w in windows:
            self.assertLess(w.start, 2)
            self.assertGreater(w.end, 2.6)
            self.assertAlmostEqual(w.before + w.after + .6, 2)

    def test_no_crossing_gap_or_other_discrete_event(self):
        cap = capture(["undefined"] * 200 + ["pase"] * 50 + ["undefined"] * 10
                      + ["tiro"] * 50 + ["undefined"] * 390)
        windows, _ = build_windows(cap)
        for w in windows:
            other_start, other_end = (2.6, 3.1) if w.label == "pase" else (2, 2.5)
            self.assertFalse(w.start < other_end - 1e-8 and w.end > other_start + 1e-8)
        times = np.r_[np.arange(100) / 100, 5 + np.arange(100) / 100]
        gap = capture(["manejo"] * 200, time=times)
        self.assertEqual(build_windows(gap)[0], [])

    def test_continuous_windows_are_pure_and_stride_250ms(self):
        cap = capture(["reposo"] * 400)
        windows, _ = build_windows(cap)
        self.assertEqual(len(windows), 9)
        self.assertTrue(all(w.label == "reposo" for w in windows))
        np.testing.assert_allclose(np.diff([w.start for w in windows]), .25)

    def test_single_sample_and_long_event_reported(self):
        cap = capture(["undefined"] * 200 + ["tiro"] + ["undefined"] * 200
                      + ["pase"] * 220 + ["undefined"] * 300)
        windows, issues = build_windows(cap)
        self.assertFalse(windows)
        self.assertEqual({i["reason"] for i in issues}, {"single_sample", "event_too_long"})

    def test_test_set_is_not_augmented(self):
        cap = capture(["undefined"] * 200 + ["tiro"] * 60 + ["undefined"] * 440)
        windows, _ = build_windows(cap, augment=False, stride=2)
        self.assertEqual(len(windows), 1)
        self.assertAlmostEqual(windows[0].before, windows[0].after)

    def test_near_edge_clips_context_without_duplicates(self):
        cap = capture(["undefined"] * 10 + ["tiro"] * 60 + ["undefined"] * 330)
        windows, _ = build_windows(cap)
        self.assertEqual(len(windows), 1)
        self.assertAlmostEqual(windows[0].start, 0)
        self.assertGreaterEqual(windows[0].before, .05)

    def test_short_clean_context_is_reported(self):
        cap = capture(["tiro"] * 60 + ["undefined"] * 40 + ["pase"] * 60 + ["undefined"] * 40)
        windows, issues = build_windows(cap)
        self.assertFalse(windows)
        self.assertEqual({i["reason"] for i in issues}, {"insufficient_clean_context"})

    def test_export_preserves_raw_rows_and_metadata_separates_players(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            captures = []
            for player in ("CARLOS", "CESAR"):
                path = root / f"{player}_01_20261207_prueba.csv"
                fields = ["pc_time_iso", "xiao_time_us", "sequence", "ax_g", "ay_g", "az_g", "gx_dps", "gy_dps", "gz_dps", "label"]
                with path.open("w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f, delimiter=";")
                    writer.writerow(fields)
                    for i in range(700):
                        writer.writerow(["2026-12-07T12:00:00+01:00", i * 10000, i,
                                         *[i / 100 + j for j in range(6)],
                                         "tiro" if 200 <= i < 260 else "undefined"])
                captures.append(path)
            ds = Dataset.load(root)
            result = export_dataset(ds, root / "out", test_player="CESAR")
            out = root / "out"
            with (out / "todos_los_datos_etiquetados.csv").open(encoding="utf-8-sig", newline="") as f:
                raw = list(csv.DictReader(f))
            self.assertEqual(len(raw), 1400)
            self.assertEqual({r["muestra"] for r in raw}, {"01"})
            self.assertEqual({r["experimento"] for r in raw}, {"4"})
            info = json.loads((out / "para_subir" / "info.labels").read_text())
            self.assertEqual(len(info["files"]), 4)
            for item in info["files"]:
                self.assertEqual(item["category"], "testing" if item["metadata"]["jugador"] == "CESAR" else "training")
                with (out / "para_subir" / item["path"]).open(newline="") as f:
                    values = list(csv.DictReader(f))
                self.assertEqual(len(values), 200)
                self.assertEqual(float(values[-1]["timestamp"]), 1990)
                self.assertAlmostEqual(float(values[1]["ax_g"]) - float(values[0]["ax_g"]), .01, places=5)
                self.assertEqual(set(values[0]), {"timestamp", "ax_g", "ay_g", "az_g", "gx_dps", "gy_dps", "gz_dps"})
            self.assertEqual(result["raw_rows"], 1400)


if __name__ == "__main__":
    unittest.main()
