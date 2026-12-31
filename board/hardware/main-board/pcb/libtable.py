"""Resolve footprint library nicknames through the project's fp-lib-table (pure Python)."""

from __future__ import annotations

import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.abspath(os.path.join(PROJECT, "..")))
import libsdir  # noqa: E402  the pinned libs checkout (ODAP_LIBS_DIR, D-LIBS-PIN)

KICAD_SHARED = os.environ.get("KICAD_SHARED", "/Applications/KiCad/KiCad.app/Contents/SharedSupport")

_LIB = re.compile(r'\(lib \(name "([^"]+)"\)\(type "[^"]+"\)\(uri "([^"]+)"\)')


def _project_vars(project: str) -> dict:
    """The project's text variables (.kicad_pro), which KiCad also applies to library and model paths."""
    for pro in glob.glob(os.path.join(project, "*.kicad_pro")):
        with open(pro, encoding="utf-8") as fh:
            return dict(json.load(fh).get("text_variables", {}))
    return {}


def expand(uri: str, project: str = PROJECT) -> str:
    env = {
        "KIPRJMOD": project,
        "KICAD10_FOOTPRINT_DIR": os.environ.get("KICAD10_FOOTPRINT_DIR", os.path.join(KICAD_SHARED, "footprints")),
        "KICAD10_3DMODEL_DIR": os.environ.get("KICAD10_3DMODEL_DIR", os.path.join(KICAD_SHARED, "3dmodels")),
    }
    env.update(_project_vars(project))
    sub = lambda text: re.sub(r"\$\{([^}]+)\}", lambda m: env.get(m.group(1), m.group(0)), text)
    out = sub(sub(uri))  # twice: a project variable may itself use ${KIPRJMOD} or ${ODAP_LIBS_DIR}
    if "${ODAP_LIBS_DIR}" in out:
        out = out.replace("${ODAP_LIBS_DIR}", libsdir.libs_dir())
    return os.path.normpath(out)


def read(path: str = os.path.join(PROJECT, "fp-lib-table"), project: str = PROJECT) -> dict:
    """Nickname -> absolute .pretty directory."""
    with open(path, encoding="utf-8") as fh:
        return {name: expand(uri, project) for name, uri in _LIB.findall(fh.read())}
