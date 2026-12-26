# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""Every must requirement (confirmed or draft) of board, product and the touch faceplate has a case in its
component's verification matrix, and every case verifies a requirement of that component."""
import pathlib
import tomllib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
COMPONENTS = ["board", "product", "faceplates/touch"]


def requirements(component):
    data = tomllib.loads((ROOT / component / "docs/requirements/requirements.toml").read_text())
    return [r for block in data["block"] for r in block.get("requirement", [])]


def musts(component):
    return {r["id"] for r in requirements(component) if r["priority"] == "must" and r["status"] in ("confirmed", "draft")}


def verified(component):
    data = tomllib.loads((ROOT / component / "verification/matrix.toml").read_text())
    return {v for case in data["case"] for v in case.get("verifies", [])}


class Coverage(unittest.TestCase):
    def test_every_must_requirement_has_a_case(self):
        for component in COMPONENTS:
            with self.subTest(component=component):
                self.assertEqual(sorted(musts(component) - verified(component)), [], "must requirements with no case")

    def test_every_case_verifies_a_requirement_of_its_component(self):
        for component in COMPONENTS:
            with self.subTest(component=component):
                every = {r["id"] for r in requirements(component)}
                self.assertEqual(sorted(verified(component) - every), [], "cases naming another component's requirement")


if __name__ == "__main__":
    unittest.main()
