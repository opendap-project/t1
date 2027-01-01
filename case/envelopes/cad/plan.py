"""The envelopes' plan: per model, its features in the CASE-012 frame (the case core's FreeCAD writer builds them).

    plan(*inputs()) -> {model key: {"step": file, "features": [...]}}
"""
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DATA = os.path.join(REPO, "case", "envelopes", "envelopes.toml")
sys.path.insert(0, os.path.join(REPO, "case", "cad"))
import sheet  # noqa: E402  (resolve: "file#dotted.key"; load_module)


def inputs():
    with open(DATA, "rb") as fh:
        data = tomllib.load(fh)
    core = sheet.load_module("core_plan", os.path.join(REPO, "case", "core", "cad", "plan.py"))
    return data, core.plan(*core.inputs())


def screw(key, at, seat_z, d, head, length):
    """A screw from the back: its head below the seat, its shank from the seat toward the front."""
    return [{"id": key + "-head", "op": "add", "kind": "cyl", "at": list(at), "r": head[0] / 2,
             "z": [round(seat_z - head[1], 4), seat_z]},
            {"id": key + "-shank", "op": "add", "kind": "cyl", "at": list(at), "r": d / 2,
             "z": [seat_z, round(seat_z + length, 4)]}]


def feature(core, fid):
    for f in core["features"]:
        if f["id"] == fid:
            return f
    raise KeyError("the core's plan has no feature %r" % fid)


def plan(data, core):
    out = {}
    a = data["anchor_screw"]
    length = sheet.resolve(a["length_from"])[1]
    feats = []
    for anchor in core["faceplate_anchors"]:
        cb = feature(core, "boss-%s-counterbore" % anchor["hole"])
        feats += screw("anchor-%s" % anchor["hole"], cb["at"], cb["z"][1], a["d_mm"], a["head_mm"], length)
    out["anchor-screw"] = {"step": a["step"], "features": feats}

    s = data["lock_screw"]
    head = sheet.resolve(s["head_from"])
    feats = []
    for f in core["features"]:
        if f["id"].startswith("strip-lock-slot-"):
            b = f["box"]
            boss = feature(core, f["id"].replace("-slot-", "-boss-"))
            feats += screw(f["id"].replace("strip-lock-slot", "lock"), [round((b[0] + b[2]) / 2, 4),
                                                                         round((b[1] + b[3]) / 2, 4)],
                           boss["z"][0], s["d_mm"], head, s["length_mm"])
    out["side-key-lock-screw"] = {"step": s["step"], "features": feats}

    s = data["speaker_screw"]
    ear = sheet.resolve(s["ear_from"])
    boss = feature(core, "speaker-insert-boss")
    out["speaker-screw"] = {"step": s["step"], "features": screw(
        "speaker", boss["at"], round(ear["top_z"] - ear["height"], 4), s["d_mm"], sheet.resolve(s["head_from"]),
        sheet.resolve(s["length_from"]))}

    p = data["pack"]
    x0, y0, x1, y1 = sheet.resolve(p["outline_from"])
    front, back = core["planes"][p["layer"]]
    out["battery-pack"] = {"step": p["step"], "features": [
        {"id": "pack", "op": "add", "kind": "box", "box": [x0, y0, x1, y1], "z": [back, front]}]}
    return out
