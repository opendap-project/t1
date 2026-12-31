#!/usr/bin/env python3
"""Speaker selection study: every candidate speaker against every home the case offers.

Run with Python 3.11 or later:

    python3 board/studies/selection/speaker/speaker_select.py CANDIDATES.toml HOMES.toml [--out DIR]

CANDIDATES.toml holds the amplifier limits (`[amp]`), the reference part (`reference = "<id>"`) and one
`[[candidate]]` table per part, every value transcribed from the maker's data sheet. HOMES.toml holds one
`[[home]]` per place the case can give the speaker. The tests' fixtures show both formats.

Gates per candidate and home, each pass, conditional or fail; the verdict is the worst of them:

- fit: the part, and the front clearance its diaphragm needs, inside the home. An open speaker
  needs the home's walls; an enclosed module brings its own box unless the home
  houses it inside its own module walls (`walls_for_enclosed`); `outline_tol_mm` adds the outline
  tolerance to each dimension. Two mountings are tried: lying
  flat, with the front cavity ducted to the port, and front to the wall;
- back volume: the volume left behind an open speaker, estimated from the home's own figure for its
  reference speaker by subtracting the difference in displaced volume. It passes when it is at least
  the box the data sheet rates the part in. A part rated only in free air fails: the selection rule
  asks for a part rated for a back volume the product can give;
- amplifier: the nominal impedance against the loads the amplifier is characterised at (pass) and
  its minimum load (conditional);
- connection: a home lists the connection kinds it can take. Springs need a bare board within the
  part's spring reach; pads and bare wire leads need hand soldering, which fails the
  manufacturing floor (part selection G9);
- sound path: a front-firing part needs a sealed front; a part without its own gasket or adhesive
  face is conditional on a gasket part. The IP column is the part's own rating; the home's IP path
  (a membrane on the port's land) is the case's.

A home with `module_contacts = true` gives the speaker a module with its own contacts to the board:
a speaker with springs or pads lands on them, with no soldering. The module's board contacts are
scored in a second table (contacts.py): their tip tolerance stacked on the home's tolerances against
the pad's half-width, their stroke against the travel the home needs, and their plating.

The level at the drive is the data sheet's level moved to 10 cm and to the RMS voltage the
amplifier and the part's rating allow, whichever is lower. Where the data sheet gives Vas and a
resonance, the closed-box resonance in the estimated back volume is Fs·√(1 + Vas/Vb).
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contacts  # noqa: E402

ORDER = {"pass": 0, "conditional": 1, "fail": 2}
CONNECTIONS = ("wires_connector", "springs", "pads", "wires", "flex")
HAND_SOLDER = ("pads", "wires")


def worst(*verdicts: str) -> str:
    return max(verdicts, key=ORDER.__getitem__)


def load(path: Path) -> dict:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def test_voltage(cand: dict) -> float:
    """The RMS voltage of the data sheet's level condition."""
    if "spl_test_vrms" in cand:
        return float(cand["spl_test_vrms"])
    return math.sqrt(float(cand["spl_test_w"]) * float(cand["impedance_ohm"]))


def drive_voltage(cand: dict, amp: dict) -> tuple[float, str]:
    """The RMS voltage the speaker gets: the amplifier's limit or the part's rating, whichever is lower."""
    rating = math.sqrt(float(cand["rated_w"]) * float(cand["impedance_ohm"]))
    limit = float(amp["vrms_max"])
    return (rating, "part rating") if rating < limit else (limit, "amplifier")


def spl_at_drive(cand: dict, amp: dict) -> float:
    distance = float(cand.get("spl_distance_m", 0.1))
    voltage, _ = drive_voltage(cand, amp)
    return (float(cand["spl_db"]) + 20 * math.log10(distance / 0.1)
            + 20 * math.log10(voltage / test_voltage(cand)))


def displaced_cc(cand: dict, front_mm: float) -> float:
    """Volume an open speaker takes from its home, front clearance included (cm³)."""
    length, width, height = cand["outline_mm"]
    return length * width * (height + front_mm) / 1000


def back_volume_cc(cand: dict, home: dict, ref: dict) -> float | None:
    if cand.get("enclosed"):
        return None
    front = float(home["front_clearance_mm"])
    return float(home["vb_ref_cc"]) + displaced_cc(ref, front) - displaced_cc(cand, front)


def fs_free(cand: dict) -> float | None:
    if "fs_free_hz" in cand:
        return float(cand["fs_free_hz"])
    if "fs_box_hz" in cand and "vas_cc" in cand and "rated_box_cc" in cand:
        return float(cand["fs_box_hz"]) / math.sqrt(1 + float(cand["vas_cc"]) / float(cand["rated_box_cc"]))
    return None


def closed_box_fc(cand: dict, vb_cc: float | None) -> float | None:
    fs = fs_free(cand)
    if fs is None or "vas_cc" not in cand:
        return None
    if vb_cc is None:
        return float(cand["fs_box_hz"]) if "fs_box_hz" in cand else None
    if vb_cc <= 0:
        return None
    return fs * math.sqrt(1 + float(cand["vas_cc"]) / vb_cc)


def inner(home: dict, cand: dict) -> tuple[float, float, float]:
    """The space a part can use: the envelope, less the home's walls for an open speaker."""
    own_box = cand.get("enclosed") and not home.get("walls_for_enclosed")
    walls = 0.0 if own_box else 2 * float(home["wall_mm"])
    x, y, z = home["envelope_mm"]
    return x - walls, y - walls, z - walls


def fit(cand: dict, home: dict) -> tuple[str, str]:
    """Pass with the first mounting that fits; otherwise fail with the shortfall per axis."""
    tol = float(home.get("outline_tol_mm", 0.0))
    length, width, height = (v + tol for v in cand["outline_mm"])
    stack = height + float(home["front_clearance_mm"]) + float(home.get("back_min_mm", 0.0))
    ix, iy, iz = inner(home, cand)
    shortfalls = []
    mountings = {
        "flat": (max(length, width), min(length, width), stack, ix, iy, iz),
        "front to wall": (max(length, width), stack, min(length, width), ix, iy, iz),
    }
    for name, (a, b, c, lx, ly, lz) in mountings.items():
        if name not in home.get("mountings", ["flat", "front to wall"]):
            continue
        over = [round(a - lx, 2), round(b - ly, 2), round(c - lz, 2)]
        if max(over) <= 0:
            return "pass", name
        shortfalls.append(f"{name}: over by x {max(over[0], 0):g}, y {max(over[1], 0):g}, z {max(over[2], 0):g} mm")
    return "fail", "; ".join(shortfalls)


def box_gate(cand: dict, vb_cc: float | None) -> tuple[str, str]:
    if vb_cc is None:
        return "pass", "own box"
    rated = cand.get("rated_box_cc")
    if rated is None:
        return "fail", "rated in free air only"
    if vb_cc >= float(rated):
        return "pass", f"{vb_cc:.2f} ≥ {rated:g} cc"
    return "fail", f"{vb_cc:.2f} < {rated:g} cc"


def amp_gate(cand: dict, amp: dict) -> tuple[str, str]:
    ohm = float(cand["impedance_ohm"])
    if ohm in [float(x) for x in amp["loads_ohm"]]:
        return "pass", f"{ohm:g} Ω characterised"
    if ohm >= float(amp["min_load_ohm"]):
        return "conditional", f"{ohm:g} Ω within the amplifier's range, not characterised"
    return "fail", f"{ohm:g} Ω below the amplifier's minimum load"


def connection_gate(cand: dict, home: dict) -> tuple[str, str]:
    kind = cand["connection"]
    if kind not in CONNECTIONS:
        raise ValueError(f"{cand['id']}: unknown connection {kind!r}")
    if kind in ("springs", "pads") and home.get("module_contacts"):
        return "pass", f"{kind} onto the module's own contacts (custom box)"
    if kind in HAND_SOLDER:
        return "fail", f"{kind}: hand soldering (G9 floor)"
    if kind not in home["connections"]:
        return "fail", f"{kind}: not possible in this home"
    if kind == "springs":
        gap = float(home.get("board_gap_mm", math.inf))
        if "spring_reach_mm" not in cand:
            return "fail", f"spring reach not stated, board {gap:g} mm away"
        reach = float(cand["spring_reach_mm"])
        if gap > reach:
            return "fail", f"springs reach {reach:g} mm, board {gap:g} mm away"
    return "pass", kind


def sound_gate(cand: dict) -> tuple[str, str]:
    if cand.get("front_seal"):
        return "pass", cand["front_seal"]
    return "conditional", "needs a gasket part"


def evaluate(cand: dict, home: dict, ref: dict, amp: dict) -> dict:
    vb = back_volume_cc(cand, home, ref)
    gates = {
        "fit": fit(cand, home),
        "back_volume": box_gate(cand, vb),
        "amplifier": amp_gate(cand, amp),
        "connection": connection_gate(cand, home),
        "sound_path": sound_gate(cand),
    }
    spl = spl_at_drive(cand, amp)
    voltage, limited_by = drive_voltage(cand, amp)
    fc = closed_box_fc(cand, vb)
    return {
        "home": home["id"], "candidate": cand["id"], "mpn": cand["mpn"], "maker": cand["maker"],
        "outline_mm": cand["outline_mm"], "connection": cand["connection"],
        "rated_box_cc": cand.get("rated_box_cc"), "vb_cc": None if vb is None else round(vb, 2),
        "spl_drive_db": round(spl, 1), "drive_vrms": round(voltage, 2), "drive_limited_by": limited_by,
        "fc_hz": None if fc is None else round(fc),
        "gates": {k: {"verdict": v, "why": why} for k, (v, why) in gates.items()},
        "verdict": worst(*(v for v, _ in gates.values())),
        "ip": cand.get("ip", "none stated"),
        "dfm_prototype": cand.get("dfm_prototype", ""), "dfm_production": cand.get("dfm_production", ""),
    }


def run(cands: dict, homes: dict) -> dict:
    amp = cands["amp"]
    by_id = {c["id"]: c for c in cands["candidate"]}
    ref = by_id[cands["reference"]]
    rows = []
    for home in homes["home"]:
        ref_spl = spl_at_drive(ref, amp)
        for cand in cands["candidate"]:
            row = evaluate(cand, home, ref, amp)
            row["delta_ref_db"] = round(row["spl_drive_db"] - ref_spl, 1)
            rows.append(row)
    rows.sort(key=lambda r: (r["home"], ORDER[r["verdict"]], -r["spl_drive_db"]))
    contact_rows = [contacts.evaluate(c, h) for h in homes["home"] if "pad_half_mm" in h
                    for c in cands.get("contact", [])]
    return {"reference": ref["id"], "amp": amp, "rows": rows, "contacts": contact_rows}


def fmt(value, unit: str = "") -> str:
    return "—" if value is None else f"{value:g}{unit}"


def markdown(result: dict) -> str:
    lines = ["# Speaker selection matrix", "", f"Reference: `{result['reference']}`. Level at the drive: 10 cm, at the lower of the amplifier's "
             f"{result['amp']['vrms_max']:g} Vrms and the part's rating.", ""]
    head = ("| Home | Part | Outline (mm) | Connection | Rated box (cc) | Vb (cc) | SPL @ drive (dB) | Δ ref (dB) "
            "| Fc in Vb (Hz) | IP (part) | Fit | Back volume | Amplifier | Connection gate | Sound path | DFM prototype "
            "| DFM production | Verdict |")
    lines += [head, "|" + "---|" * (head.count("|") - 1)]
    for r in result["rows"]:
        g = r["gates"]
        cells = [r["home"], f"{r['maker']} {r['mpn']}", "×".join(f"{v:g}" for v in r["outline_mm"]),
                 r["connection"], fmt(r["rated_box_cc"]), fmt(r["vb_cc"]) if r["vb_cc"] is not None else "own box",
                 f"{r['spl_drive_db']:g}", f"{r['delta_ref_db']:+g}", fmt(r["fc_hz"]), r["ip"]]
        cells += [f"{g[k]['verdict']}: {g[k]['why']}" for k in ("fit", "back_volume", "amplifier", "connection",
                                                               "sound_path")]
        cells += [r["dfm_prototype"], r["dfm_production"], f"**{r['verdict']}**"]
        lines.append("| " + " | ".join(cells) + " |")
    if result.get("contacts"):
        lines += ["", contacts.markdown(result["contacts"])]
    return "\n".join(lines) + "\n"


def write(result: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "speaker.result.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    (out / "matrix.md").write_text(markdown(result))
    with (out / "matrix.csv").open("w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["home", "candidate", "mpn", "connection", "rated_box_cc", "vb_cc", "spl_drive_db",
                    "delta_ref_db", "fc_hz", "fit", "back_volume", "amplifier", "connection_gate", "sound_path",
                    "verdict"])
        for r in result["rows"]:
            w.writerow([r["home"], r["candidate"], r["mpn"], r["connection"], r["rated_box_cc"], r["vb_cc"],
                        r["spl_drive_db"], r["delta_ref_db"], r["fc_hz"]]
                       + [r["gates"][k]["verdict"] for k in ("fit", "back_volume", "amplifier", "connection",
                                                              "sound_path")] + [r["verdict"]])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("candidates", type=Path)
    parser.add_argument("homes", type=Path)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "results")
    args = parser.parse_args(argv)
    result = run(load(args.candidates), load(args.homes))
    write(result, args.out)
    passing = [r for r in result["rows"] if r["verdict"] == "pass"]
    print(f"{len(result['rows'])} rows, {len(passing)} pass; written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
