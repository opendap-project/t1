import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import plan

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import libsdir  # noqa: E402  the pinned libs checkout (D-LIBS-PIN)

LIBS_MODELS = os.path.join(libsdir.kicad_dir(), "3dmodels")


class ModelFor(unittest.TestCase):
    """plan.model_for: libs envelopes for the stock lands that ship no KiCad 10 model."""

    def test_stock_lands_without_a_model(self):
        for fpid in ("Fuse:Fuse_Littelfuse-NANO2-451_453", "Package_TO_SOT_SMD:SOT-523"):
            self.assertTrue(plan.model_for(fpid, "").endswith(".step"), fpid)

    def test_xxl4020_by_height(self):
        self.assertIn("_H1.2.step", plan.model_for("Inductor_SMD:L_Coilcraft_XxL4020", "XGL4012-221MEC"))
        self.assertIn("_H1.2.step", plan.model_for("Inductor_SMD:L_Coilcraft_XxL4020", "XEL4012-920NEC"))
        self.assertIn("_H1.5.step", plan.model_for("Inductor_SMD:L_Coilcraft_XxL4020", "XGL4015-471MEC"))
        self.assertIn("_H2.1.step", plan.model_for("Inductor_SMD:L_Coilcraft_XxL4020", "XAL4020-102MEC"))

    def test_xxl4020_unknown_part_refused(self):
        with self.assertRaises(ValueError):
            plan.model_for("Inductor_SMD:L_Coilcraft_XxL4020", "XGL4030-102MEC")

    def test_other_lands_keep_their_own(self):
        self.assertIsNone(plan.model_for("Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL"))

    def test_the_map_is_libs_data_not_a_local_table(self):
        self.assertFalse(hasattr(plan, "MODEL_BY_FOOTPRINT") or hasattr(plan, "MODEL_BY_MPN"))

    def test_every_envelope_exists_in_the_pinned_libs(self):
        mpns = {"Inductor_SMD:L_Coilcraft_XxL4020": ["XGL4012-221MEC", "XGL4015-471MEC", "XAL4020-102MEC"]}
        for fpid in ("Fuse:Fuse_Littelfuse-NANO2-451_453", "Package_TO_SOT_SMD:SOT-523",
                     "Inductor_SMD:L_Coilcraft_XxL4020"):
            for mpn in mpns.get(fpid, [""]):
                p = plan.model_for(fpid, mpn)
                with self.subTest(model=p):
                    f = p.replace("${OPENDAP_KICAD_3DMODELS}", LIBS_MODELS)
                    self.assertTrue(os.path.exists(f), "missing %s: bump the libs pin in board/component.toml" % f)


if __name__ == "__main__":
    unittest.main()
