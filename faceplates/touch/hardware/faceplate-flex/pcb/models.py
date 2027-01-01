"""3D models for KiCad stock footprints whose KiCad 10 library ships none: the libs envelope that libs'
envelopes.toml names for the footprint (`stock`, and `mpns` where one land carries parts of several heights),
resolved by tools' electronics/library/stockmodels.py at the pinned checkouts. build.py writes it in place of the
stock model path."""

import os
import sys

import env


def model_for(fpid, mpn=""):
    """The libs envelope that replaces a missing stock model, or None (keep the footprint's own)."""
    sys.path.insert(0, os.path.join(env.tools_dir(), "electronics", "library"))
    import stockmodels
    return stockmodels.model_for(env.libs_dir(), fpid, mpn)
