"""3D models for KiCad stock footprints whose KiCad 10 library ships none: libs' envelopes (kicad/generator/
envelopes.toml, kicad/3dmodels/), by footprint, written in place of the stock model path. The same table as the main
board's pcb/plan.py MODEL_BY_FOOTPRINT, for the footprints the flex uses."""

LIB_MODEL = "${OPENDAP_KICAD_3DMODELS}/%s.3dshapes/%s.step"
MODEL_BY_FOOTPRINT = {
    "Package_TO_SOT_SMD:SOT-523": LIB_MODEL % ("diodes-inc", "SOT-523"),   # KiCad 10 has no SOT-523 model
}


def model_for(fpid):
    """The libs envelope that replaces a missing stock model, or None (keep the footprint's own)."""
    return MODEL_BY_FOOTPRINT.get(fpid)
