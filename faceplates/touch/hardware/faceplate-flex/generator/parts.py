"""The touch faceplate flex's catalog: the parts its schematic places from KiCad's generic symbols (capacitors,
resistors, the red LED, the privacy-LED gate). Each carries its source in `src`.

Generic passives are capture choices from the families the main board uses (Murata GRM, Yageo RC), so the
two BOMs share orderable parts: stock and DC-bias derating are not checked here (UNVERIFIED), which the BOM
pass confirms or replaces. Every part is 0402 or smaller for the flex's stiffened areas (spec §6)."""

from __future__ import annotations

MURATA = "https://www.murata.com/en-us/products/productdetail?partno="
YAGEO = "https://yageogroup.com/en/ProductSearch/PartNumberSearch?part="


def _c(value, mpn, volts, diel, src="capture choice"):
    return dict(kind="C", value=value, Footprint="Capacitor_SMD:C_0402_1005Metric", Datasheet=MURATA + mpn,
                Description=f"Capacitor, {value}, {volts} V, {diel}, 0402", Manufacturer="Murata", MPN=mpn,
                spec="", src=src)


def _r(value, code, src="capture choice"):
    mpn = f"RC0402FR-07{code}L"
    return dict(kind="R", value=value, Footprint="Resistor_SMD:R_0402_1005Metric", Datasheet=YAGEO + mpn,
                Description=f"Resistor, {value}, 1 %, 1/16 W, 0402", Manufacturer="YAGEO", MPN=mpn, spec="", src=src)


PARTS = {
    "C_100n_0402": _c("100 nF", "GRM155R71C104KA88D", 16, "X7R"),
    "C_1u_0402": _c("1 µF", "GRM155C71A105KE11D", 10, "X7S"),
    # The privacy LED's current from FP_3V3: (3.3 V - VF) / R, VF 1.70-2.20 V at 5 mA (DSE-0014128 Rev. 3 p. 3),
    # so 1.6-2.4 mA with 680 ohm: a visible indicator well inside the LED's rating; FP_3V3's budget (200 mA)
    # carries it. Design value.
    "R_680": _r("680", "680R", src="privacy LED current, about 2 mA (design value)"),
    "R_1k": _r("1 kΩ", "1K", src="PRIV_IND series resistor (faceplate interface v3.0 §2.1)"),
    "D_LED_RED": dict(kind="D", value="Red", Footprint="LED_SMD:LED_0603_1608Metric",
                      Datasheet="https://www.everlighteurope.com/custom/files/datasheets/DSE-0014128.pdf",
                      Description="LED, red, 0603", Manufacturer="Everlight", MPN="19-217/R6C-AL1M2VY/6T",
                      spec="", src="BOM line 80 (microphone privacy LED)"),
    "Q_DMG1012T": dict(kind="Q", value="DMG1012T", Footprint="Package_TO_SOT_SMD:SOT-523",
                       Datasheet="https://www.diodes.com/assets/Datasheets/ds31783.pdf",
                       Description="N-channel MOSFET, 20 V, 0.63 A, VGS(th) <= 1.0 V, SOT-523",
                       Manufacturer="Diodes Incorporated", MPN="DMG1012T-7", spec="",
                       src="BOM line 80 notes and the main board's catalog (BOM v1 line 35)"),
}


def fields(key, block, **extra):
    """Hidden fields of a placed part (CRAFT-140), from the catalog."""
    p = PARTS[key]
    f = {k: p[k] for k in ("Footprint", "Datasheet", "Description", "Manufacturer", "MPN") if k in p}
    f["Block"] = block
    f.update(extra)
    return f


def compact(key, block, top, bottom):
    """The flex places every part as catalogued."""
    return key
