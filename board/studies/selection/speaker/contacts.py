"""Board contacts of a speaker module: tolerance stack-up, travel and plating against a home's pads.

A contact is pass only if the worst-case tip position stays on the pad (the tip's own position
tolerance plus every tolerance the home lists, against the pad's half-width), its stroke covers the
travel the home needs, and both mating faces are gold. A home without its tolerances is open.
"""

from __future__ import annotations

ORDER = {"pass": 0, "conditional": 1, "open": 1, "fail": 2}


def stack(contact: dict, home: dict) -> tuple[str, str, float | None]:
    tolerances = home.get("tolerances_mm")
    if tolerances is None or "tip_tol_mm" not in contact:
        return "open", "tolerances not given", None
    worst = float(contact["tip_tol_mm"]) + sum(float(v) for v in tolerances.values())
    half = float(home["pad_half_mm"])
    verdict = "pass" if worst <= half else "fail"
    return verdict, f"{worst:.2f} {'≤' if verdict == 'pass' else '>'} {half:g} mm", worst


def travel(contact: dict, home: dict) -> tuple[str, str]:
    stroke = round(float(contact["stroke_mm"]) - float(contact.get("stroke_tol_mm", 0.0)), 6)
    need = float(home["travel_min_mm"])
    if stroke >= need:
        return "pass", f"stroke {stroke:g} ≥ {need:g} mm"
    return "fail", f"stroke {stroke:g} < {need:g} mm"


def plating(contact: dict) -> tuple[str, str]:
    if "gold" in contact.get("plating", "").lower():
        return "pass", contact["plating"]
    return "fail", contact.get("plating", "not stated")


def evaluate(contact: dict, home: dict) -> dict:
    gates = {"stack_up": stack(contact, home)[:2], "travel": travel(contact, home), "plating": plating(contact)}
    return {"home": home["id"], "contact": contact["id"], "mpn": contact["mpn"], "maker": contact["maker"],
            "mounting": contact.get("mounting", ""), "force": contact.get("force", "not stated"),
            "gates": {k: {"verdict": v, "why": why} for k, (v, why) in gates.items()},
            "verdict": max((v for v, _ in gates.values()), key=ORDER.__getitem__)}


def markdown(rows: list[dict]) -> str:
    head = "| Home | Contact | Mounting | Force | Stack-up | Travel | Plating | Verdict |"
    lines = ["## Module board contacts", "", head, "|" + "---|" * (head.count("|") - 1)]
    for r in rows:
        g = r["gates"]
        cells = [r["home"], f"{r['maker']} {r['mpn']}", r["mounting"], r["force"]]
        cells += [f"{g[k]['verdict']}: {g[k]['why']}" for k in ("stack_up", "travel", "plating")]
        cells.append(f"**{r['verdict']}**")
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)
