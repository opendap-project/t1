"""The microphone duct study: the model against ST AN4427's tables, the paths' verdicts, results.md current."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import study  # noqa: E402


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.load()

    def test_fit_reproduces_an4427(self):
        for table, segs, want, got, err, tol in study.calibration_rows(self.data):
            with self.subTest(table=table, tube=segs):
                self.assertIsNotNone(got, "no resonance")
                self.assertLessEqual(abs(err), tol)

    def test_fit_is_the_grid_best(self):
        _, mic = study.fit(self.data)
        for k, v in mic.items():
            self.assertEqual(self.data["microphone"][k], v, k)

    def test_longer_or_narrower_lowers_the_resonance(self):
        mic, air = self.data["microphone"], self.data["air"]
        f = lambda segs: study.first_resonance(segs, mic, air)  # noqa: E731
        self.assertGreater(f([[2.0, 0.3]]), f([[3.0, 0.3]]))
        self.assertGreater(f([[2.0, 0.4]]), f([[2.0, 0.3]]))

    def test_chosen_path_passes(self):
        rows = {r["name"]: r for r in study.path_rows(self.data)}
        chosen = [r for n, r in rows.items() if n.startswith(self.data["band"]["chosen"])]
        self.assertEqual(len(chosen), 1)
        self.assertTrue(chosen[0]["pass"])

    def test_results_current(self):
        with open(study.RESULTS, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), study.render(self.data))


if __name__ == "__main__":
    unittest.main()
