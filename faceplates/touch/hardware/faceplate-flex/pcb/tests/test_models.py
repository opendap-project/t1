"""Every 3D model the flex names comes from libs, or from a KiCad stock model KiCad 10 ships: a stock footprint whose
KiCad 10 library has no model takes the envelope libs' envelopes.toml names for it (models.py, through tools'
stockmodels), as the main board does."""

import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.dirname(HERE)
sys.path.insert(0, PCB)
import env  # noqa: E402
import models  # noqa: E402

BOARD = os.path.join(os.path.dirname(PCB), "faceplate-flex.kicad_pcb")
FOOTPRINT = re.compile(r'^\t\(footprint "([^"]+)"', re.M)
MODEL = re.compile(r'\(model "([^"]+)"')


MPN = re.compile(r'\(property "MPN" "([^"]*)"')


def board_models():
    """(footprint id, MPN, model path) for every model on the board."""
    text = open(BOARD, encoding="utf-8").read()
    starts = [(m.start(), m.group(1)) for m in FOOTPRINT.finditer(text)] + [(len(text), None)]
    out = []
    for (a, fpid), (b, _) in zip(starts, starts[1:]):
        mpn = MPN.search(text, a, b)
        out += [(fpid, mpn.group(1) if mpn else "", m) for m in MODEL.findall(text, a, b)]
    return out


class Models(unittest.TestCase):
    def test_stock_footprint_without_a_model_takes_the_libs_envelope(self):
        self.assertEqual(models.model_for("Package_TO_SOT_SMD:SOT-523"),
                         "${OPENDAP_KICAD_3DMODELS}/diodes-inc.3dshapes/SOT-523.step")
        self.assertIsNone(models.model_for("Capacitor_SMD:C_0402_1005Metric"))   # KiCad 10 ships it

    def test_the_map_is_libs_data_not_a_local_table(self):
        self.assertFalse(hasattr(models, "MODEL_BY_FOOTPRINT"))

    def test_the_board_names_the_envelopes(self):
        for fpid, mpn, path in board_models():
            want = models.model_for(fpid, mpn)
            if want:
                self.assertEqual(path, want, fpid)

    def test_libs_models_exist_at_the_pin(self):
        root = os.path.join(env.libs_dir(), "kicad", "3dmodels")
        for fpid, _, path in board_models():
            if path.startswith("${OPENDAP_KICAD_3DMODELS}/"):
                rel = path.split("/", 1)[1]
                self.assertTrue(os.path.exists(os.path.join(root, rel)), (fpid, path))


if __name__ == "__main__":
    unittest.main()
