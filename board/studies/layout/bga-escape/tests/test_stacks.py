"""Fixture tests of escape_study/stacks.py: extra candidate stacks from a TOML file (ESCAPE_STACKS)."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from escape_study import stacks  # noqa: E402

GOOD = """
[stack.z6m]
note = "core and system rails merged on L2"
roles = ["SIG", "GND", "SIG", "GND", "PWR", "SIG"]
signals = [2]
core = 4
sys = 4
front_joins = false
decap = true
"""


def load(text):
    with tempfile.NamedTemporaryFile("w", suffix=".toml", delete=False) as f:
        f.write(text)
    try:
        return stacks.load(f.name)
    finally:
        os.unlink(f.name)


class Load(unittest.TestCase):
    def test_a_stack_becomes_the_engine_s_dict(self):
        self.assertEqual(load(GOOD), {"z6m": dict(roles=["SIG", "GND", "SIG", "GND", "PWR", "SIG"], signals=[2],
                                                  core=4, sys=4, front_joins=False, decap=True)})

    def test_merge_adds_without_replacing(self):
        base = {"v3": {"roles": ["SIG"]}}
        self.assertEqual(sorted(stacks.merge(base, load(GOOD))), ["v3", "z6m"])
        with self.assertRaises(SystemExit) as e:
            stacks.merge({"z6m": {}}, load(GOOD))
        self.assertIn("z6m is already a stack of the study", str(e.exception))

    def test_env_unset_adds_nothing(self):
        self.assertEqual(stacks.from_env({}), {})


class KiCadPython(unittest.TestCase):
    def test_importing_reads_no_toml(self):  # KiCad 10's Python is 3.9: importing the module must not need tomllib
        import subprocess
        code = "import sys; sys.modules['tomllib'] = None; from escape_study import stacks; print(stacks.from_env({}))"
        r = subprocess.run([sys.executable, "-c", code], cwd=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."),
                           capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "{}"), r.stderr)


class Refuse(unittest.TestCase):
    def fails(self, text, needle):
        with self.assertRaises(SystemExit) as e:
            load(text)
        self.assertIn(needle, str(e.exception))

    def test_unknown_key(self):
        self.fails(GOOD + "sys2 = 5\n", "z6m: unknown key sys2")

    def test_unknown_role(self):
        self.fails(GOOD.replace('"PWR"', '"POWER"'), "z6m: role POWER")

    def test_plane_layer_must_be_a_power_layer(self):
        self.fails(GOOD.replace("core = 4", "core = 3"), "z6m: core layer 3 is GND, not PWR")

    def test_signal_layer_must_be_a_signal_layer(self):
        self.fails(GOOD.replace("signals = [2]", "signals = [1]"), "z6m: signal layer 1 is GND, not SIG")

    def test_missing_key(self):
        self.fails(GOOD.replace("sys = 4\n", ""), "z6m: missing sys")


if __name__ == "__main__":
    unittest.main()
