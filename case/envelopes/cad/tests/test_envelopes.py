"""The envelope models: each screw where its seat is, reaching what it threads into; the pack in its layer; the
build record current."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build  # noqa: E402
import plan as planmod  # noqa: E402


class Envelopes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.core = planmod.inputs()
        cls.models = planmod.plan(cls.data, cls.core)

    def shanks(self, part):
        return [f for f in self.models[part]["features"] if f["id"].endswith("-shank")]

    def test_a_model_per_part(self):
        self.assertEqual(sorted(self.models), ["anchor-screw", "battery-pack", "side-key-lock-screw", "speaker-screw"])
        self.assertEqual([build.bodies(self.models[k]["features"]) for k in sorted(self.models)], [4, 1, 4, 1])

    def test_anchor_screws_reach_the_faceplate_sleeves(self):
        anchors = {tuple(a["at"]): a for a in self.core["faceplate_anchors"]}
        for s in self.shanks("anchor-screw"):
            a = anchors[tuple(s["at"])]
            self.assertGreater(s["z"][1], a["z"][0], s["id"])      # past the sleeve's foot
            self.assertLessEqual(s["z"][1], a["z"][1], s["id"])    # not through its top
        self.assertEqual(len(anchors), 4)

    def test_lock_screw_tips_stay_under_the_board(self):
        back = self.core["planes"]["board"][1]
        self.assertEqual(len(self.shanks("side-key-lock-screw")), 4)
        for s in self.shanks("side-key-lock-screw"):
            self.assertLess(s["z"][1], back, s["id"])

    def test_the_speaker_screw_ends_in_its_insert(self):
        hole = planmod.feature(self.core, "speaker-insert-hole")
        (s,) = self.shanks("speaker-screw")
        self.assertEqual(s["at"], hole["at"])
        self.assertTrue(hole["z"][0] < s["z"][1] <= hole["z"][1])

    def test_the_pack_fills_the_battery_layer_over_the_pocket(self):
        (f,) = self.models["battery-pack"]["features"]
        self.assertEqual(f["z"], sorted(self.core["planes"]["battery"]))

    def test_record_current(self):
        self.assertEqual(build.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
