"""The checkouts and programs the flex's PCB build runs with, at the releases faceplates/touch/component.toml pins.

tools: ODAP_TOOLS_DIR when set, else the workspace's pinned working copy (<workspace>/.state/pins/tools@<tag>), else
its tools checkout when it is at the tag. libs: ODAP_LIBS_DIR when set, else what tools' consumes.py gives for this component (the same
resolution the kicad-erc and kicad-drc hooks use). KiCad: $KICAD_CLI, else KiCad.app's ($KICAD_APP), else the first
kicad-cli on PATH; its Python: $KICAD_PY, else KiCad.app's. The netlist reader reads kicad-cli's kicadsexpr netlist
with tools' core/kicad reader. Python 3.9 or later, standard library only.
"""

from __future__ import annotations

import importlib.util
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COMPONENT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))     # faceplates/touch
APP = os.environ.get("KICAD_APP") or "/Applications/KiCad/KiCad.app"


def pin(name):
    with open(os.path.join(COMPONENT, "component.toml"), encoding="utf-8") as fh:
        m = re.search(r'^%s\s*=\s*"([^"]+)"' % re.escape(name), fh.read(), re.M)
    if not m:
        sys.exit("env: faceplates/touch/component.toml pins no %s tag" % name)
    return m.group(1)


def workspace():
    d = os.environ.get("ODAP_WORKSPACE_DIR")
    if d:
        return d
    d = COMPONENT
    while d != os.path.dirname(d):
        if os.path.isfile(os.path.join(d, "manifest.toml")) and os.path.isdir(os.path.join(d, "public")):
            return d
        d = os.path.dirname(d)
    sys.exit("env: no workspace above %s; set ODAP_TOOLS_DIR and ODAP_LIBS_DIR" % COMPONENT)


def tools_dir():
    if os.environ.get("ODAP_TOOLS_DIR"):
        return os.environ["ODAP_TOOLS_DIR"]
    ws, tag = workspace(), pin("tools")
    for d in (os.path.join(ws, ".state", "pins", "tools@" + tag), os.path.join(ws, "public", "tools")):
        if os.path.isdir(os.path.join(d, "core")) and at_tag(d, tag):
            return d
    sys.exit("env: no tools checkout at %s; set ODAP_TOOLS_DIR=\"$(python3 <tools>/electronics/pcb/consumes.py "
             "repo-dir tools faceplates/touch)\"" % tag)


def at_tag(checkout, tag):
    """Whether the checkout's HEAD is the pinned tag's commit (a clone at another state runs other tools)."""
    clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}  # a hook's GIT_DIR names t1

    def rev(ref):
        r = subprocess.run(["git", "-C", checkout, "rev-parse", "--verify", "--quiet", ref], capture_output=True,
                           text=True, env=clean)
        return r.stdout.strip() if r.returncode == 0 else None
    head = rev("HEAD")
    return head is not None and head == rev(tag + "^{commit}")


def libs_dir():
    if os.environ.get("ODAP_LIBS_DIR"):
        return os.environ["ODAP_LIBS_DIR"]
    r = subprocess.run([sys.executable, os.path.join(tools_dir(), "electronics", "pcb", "consumes.py"), "libs-dir",
                        COMPONENT], capture_output=True, text=True)
    if r.returncode or not r.stdout.strip():
        sys.exit("env: no libs checkout at %s:\n%s" % (pin("libs"), r.stderr))
    return r.stdout.strip()


def kicad_env():
    e = dict(os.environ)
    e["ODAP_LIBS_DIR"] = libs_dir()
    return e


def cli():
    if os.environ.get("KICAD_CLI"):
        return os.environ["KICAD_CLI"]
    for c in (os.path.join(APP, "Contents", "MacOS", "kicad-cli"), shutil.which("kicad-cli")):
        if c and os.access(c, os.X_OK):
            return c
    sys.exit("env: no kicad-cli; set KICAD_CLI")


def kicad_python():
    return os.environ.get("KICAD_PY") or os.path.join(APP, "Contents", "Frameworks", "Python.framework", "Versions",
                                                      "Current", "bin", "python3")


def _sexpr():
    path = os.path.join(tools_dir(), "core", "kicad", "sexpr.py")
    spec = importlib.util.spec_from_file_location("_ffx_tools_sexpr", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def netlist(path):
    """{ref: {value, footprint, fields, path, sheetname, sheetfile, pins: {pad: net}}} from a kicadsexpr netlist."""
    sx = _sexpr()
    with open(path, encoding="utf-8") as fh:
        root = sx.parse(fh.read())
    comps = {}
    for c in sx.kids(sx.kid(root, "components"), "comp"):
        fields, props = {}, {}
        fl = sx.kid(c, "fields")
        for f in sx.kids(fl, "field") if fl is not None else []:
            fields[sx.val(f, "name")] = f[2] if len(f) > 2 else ""
        for p in sx.kids(c, "property"):
            props[sx.val(p, "name")] = sx.val(p, "value", "")
        sp = sx.kid(c, "sheetpath")
        names = sx.val(sp, "names", "/") if sp is not None else "/"
        comps[sx.val(c, "ref")] = {
            "value": sx.val(c, "value", ""), "footprint": sx.val(c, "footprint", ""), "fields": fields,
            "path": (sx.val(sp, "tstamps", "/") if sp is not None else "/") + sx.val(c, "tstamps", ""),
            "sheetname": names.rstrip("/").rsplit("/", 1)[-1], "sheetfile": props.get("Sheetfile", ""),
            "exclude_from_bom": "exclude_from_bom" in props, "dnp": "dnp" in props, "pins": {}}
    for n in sx.kids(sx.kid(root, "nets"), "net"):
        for nd in sx.kids(n, "node"):
            ref = sx.val(nd, "ref")
            if ref in comps:
                comps[ref]["pins"][sx.val(nd, "pin")] = sx.val(n, "name")
    return comps
