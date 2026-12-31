"""PRIV_IND, contact 38 (faceplate interface v3.0 §2.1, RFC 0027, BRD-027): the electrical claims computed from
interfaces/faceplate/priv-ind.toml at the worst ends of the supply window and the resistor tolerances.

Run from the t1 root: python3 -m unittest discover -s interfaces/tests
"""
import copy
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "interfaces"))
import priv_ind  # noqa: E402


class PrivInd(unittest.TestCase):
    def setUp(self):
        self.d = priv_ind.load()

    def test_every_claim_holds(self):
        self.assertEqual(priv_ind.errors(self.d), [])

    def test_the_cited_limits(self):
        # TPS22916C SLVSDO5F §6.3 (VIH 1 V min, VIL 0.35 V max); TCA6416A SCPS194F §6.3 (VIH 0.7 x VCCP), §6.5 (IIH 1 µA)
        self.assertEqual((self.d["switch"]["vih_min_v"], self.d["switch"]["vil_max_v"]), (1.0, 0.35))
        self.assertEqual((self.d["expander"]["vih_of_vccp"], self.d["expander"]["iih_max_a"]), (0.7, 1e-6))
        self.assertEqual((self.d["supply"]["min_v"], self.d["supply"]["max_v"]), (3.135, 3.465))   # 3.3 V ± 5 %

    def test_worst_cases(self):
        c = priv_ind.cases(self.d)
        on, _, _ = c["on: PRIV_IND reaches the switch's VIH"]
        forced, _, _ = c["off: the expander cannot drive it over VIL"]
        read, vih, _ = c["read-back: the expander reads it high"]
        self.assertAlmostEqual(on, 3.135 * 4653 / (4653 + 1010), places=2)        # 2.58 V against 1 V
        self.assertAlmostEqual(forced, 3.465 * 4747 / (4747 + 99000), places=3)   # 0.159 V against 0.35 V
        self.assertAlmostEqual(vih, 0.7 * 3.465, places=3)                         # 2.43 V
        self.assertGreater(read, vih)

    def test_a_weaker_readback_resistor_lets_software_enable_it(self):
        # Wired straight, or through too little resistance, the expander could fake the indicator: the check fails.
        d = copy.deepcopy(self.d)
        d["resistors"]["body_readback_ohm"] = 33000
        self.assertTrue(any("cannot drive it over VIL" in e for e in priv_ind.errors(d)))

    def test_a_faceplate_resistor_too_large_misses_vih(self):
        d = copy.deepcopy(self.d)
        d["resistors"]["faceplate_series_ohm"] = 12000
        self.assertTrue(any("reaches the switch's VIH" in e for e in priv_ind.errors(d)))


if __name__ == "__main__":
    unittest.main()
