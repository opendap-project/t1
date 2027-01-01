"""Hold OpenCASCADE to a few threads in a freecadcmd run (the case's FreeCAD builds exec this before their writer).

FreeCAD 1.1 runs every boolean in OpenCASCADE's parallel mode and has no setting for it, so one build takes several
cores on a shared machine. OCC's own knob is its default thread pool (OSD_ThreadPool::DefaultPool, Init), reached
here in the OCC library FreeCAD loaded: $CASE_OCC_THREADS threads (default 1; 0 leaves OCC's default, one per
logical core). The same cap as tools' odw mech interfere worker. Measured there (the case core against the board's
STEP, eight commons): uncapped 17.0 s at up to 165 % CPU, capped 17.3 s at 100 %.
"""
import ctypes
import os
import sys

import Part


def occ_threads(n):
    """Size OCC's default pool to n threads; True when it took (or n is 0)."""
    if n <= 0:
        return True
    name = "libTKernel.dylib" if sys.platform == "darwin" else "libTKernel.so"
    try:
        lib = ctypes.CDLL(os.path.join(os.path.dirname(Part.__file__), name))
        pool_of = getattr(lib, "_ZN14OSD_ThreadPool11DefaultPoolEi")
        init = getattr(lib, "_ZN14OSD_ThreadPool4InitEi")
    except (OSError, AttributeError):
        return False
    pool_of.restype, pool_of.argtypes = ctypes.c_void_p, [ctypes.c_int]
    init.restype, init.argtypes = None, [ctypes.c_void_p, ctypes.c_int]
    pool = ctypes.c_void_p.from_address(pool_of(n)).value     # the pool's handle holds its address first
    if not pool:
        return False
    init(pool, n)
    return True


if not occ_threads(int(os.environ.get("CASE_OCC_THREADS", "1"))):
    print("occ_threads.py: OpenCASCADE's thread pool could not be sized; the booleans run on every core",
          file=sys.stderr)
