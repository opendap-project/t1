# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""Where KiCad is, for the board's generator, PCB build and studies: kicad-cli is $KICAD_CLI when set, else
KiCad.app's ($KICAD_APP, default /Applications/KiCad/KiCad.app), else the first kicad-cli on PATH. The same
order as the Developer Toolkit's locator (tools core/kicad/kicadcli.py). `env()` is the environment every KiCad
process the board's scripts start runs with: ODAP_LIBS_DIR set to the pinned libs checkout (libsdir.py), so the
library tables resolve and a DRC never reports missing libraries. Python 3.9, standard library only."""
import os
import shutil

DEFAULT_APP = "/Applications/KiCad/KiCad.app"


def app():
    """KiCad.app: $KICAD_APP, else the default install."""
    return os.environ.get("KICAD_APP") or DEFAULT_APP


def env(base=None):
    """A copy of the environment (os.environ, or `base`) with ODAP_LIBS_DIR set: the caller's value when it has
    one, else the libs checkout board/component.toml pins (libsdir.libs_dir)."""
    import libsdir  # here, so the locator above needs no libs checkout
    e = dict(os.environ if base is None else base)
    if not e.get("ODAP_LIBS_DIR"):
        e["ODAP_LIBS_DIR"] = libsdir.libs_dir()
    return e


def cli():
    """The kicad-cli to run, or None when there is none."""
    if os.environ.get("KICAD_CLI"):
        return os.environ["KICAD_CLI"]
    for c in (os.path.join(app(), "Contents", "MacOS", "kicad-cli"), shutil.which("kicad-cli")):
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return None
