from pathlib import Path
import unittest
import numpy as np

from modelo import Capture, Dataset
from perfiles import aligned_summary, vector_spectrum, spectral_excerpt, movement_data


def make_capture(name, peak=.5, duration=1, label="tiro"):
    t = np.arange(0, duration + .00001, .01)
    pulse = np.exp(-((t-peak)/.07)**2)
    v = np.column_stack((1+2*pulse, np.zeros((len(t), 2)),
                         100*pulse, np.zeros((len(t), 2))))
    return Capture.build(Path(name), name.split("_")[0], t, v, [label]*len(t))


class ProfileTests(unittest.TestCase):
    def test_alignment_removes_temporal_offset_without_stretching(self):
        profiles = []
        for peak in (.35, .65):
            cap = make_capture("LUISMI_01.csv", peak)
            profiles.append((cap.time - peak, np.linalg.norm(cap.values[:, 3:], axis=1)))
        grid = np.arange(-.8, .8001, .01)
        result = aligned_summary(profiles, grid)
        self.assertAlmostEqual(grid[np.nanargmax(result[1])], 0, places=6)
        self.assertAlmostEqual(np.nanmax(result[1]), 100)
        self.assertTrue(np.isnan(result[1][0]))
        self.assertEqual(int(result[3][np.argmin(abs(grid))]), 2)

    def test_psd_detects_frequency_and_preserves_vector_power(self):
        fs = 100
        t = np.arange(100) / fs
        signal = np.sin(2*np.pi*10*t)
        values = np.column_stack((signal, np.zeros((100, 5))))
        freq, power = vector_spectrum(values, fs)
        self.assertEqual(freq[power[:, 0].argmax()], 10)
        self.assertAlmostEqual(power[:, 0].sum()*(freq[1]-freq[0]), .5, places=6)
        rotated = values.copy()
        rotated[:, 0] = signal / np.sqrt(2)
        rotated[:, 1] = signal / np.sqrt(2)
        np.testing.assert_allclose(vector_spectrum(rotated, fs)[1], power, atol=1e-12)

    def test_excerpt_stays_inside_label_when_peak_is_at_edge(self):
        cap = make_capture("CESAR_01.csv", .01, .5)
        t, values = spectral_excerpt(cap, cap.events[0], .3)
        self.assertEqual(len(values), 31)
        self.assertGreaterEqual(t[0], cap.time[0])
        self.assertLessEqual(t[-1], cap.time[-1] + 1e-8)
        self.assertIsNone(spectral_excerpt(cap, cap.events[0], 1))

    def test_pooling_combines_files_without_concatenating_signals(self):
        ds = Dataset([make_capture("LUISMI_01.csv", .3), make_capture("LUISMI_02.csv", .7),
                      make_capture("CESAR_01.csv", .5)])
        data = movement_data(ds, "tiro")
        luismi = data["players"]["LUISMI"]
        self.assertEqual(luismi["n_events"], 2)
        self.assertEqual(luismi["n_psd"], 2)
        self.assertEqual(luismi["files"], 2)
        self.assertAlmostEqual(data["time"][np.nanargmax(luismi["time_bands"][1][:, 1])], 0, places=6)
        self.assertEqual(len(luismi["durations"]), 2)

    def test_continuous_activity_uses_representative_two_second_excerpt(self):
        ds = Dataset([make_capture("CARLOS_01.csv", 1, 5, label="manejo")])
        data = movement_data(ds, "manejo")
        p = data["players"]["CARLOS"]
        self.assertFalse(data["discrete"])
        self.assertEqual(p["n_psd"], 2)
        self.assertEqual(data["time"][0], 0)
        self.assertAlmostEqual(data["time"][-1], 2)
        self.assertEqual(len(p["durations"]), 1)

    def test_constant_signal_has_no_variation_power(self):
        _, psd = vector_spectrum(np.ones((100, 6)), 100)
        np.testing.assert_allclose(psd, 0, atol=1e-12)


if __name__ == "__main__":
    unittest.main()
