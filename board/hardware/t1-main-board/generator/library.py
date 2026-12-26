"""The engine's symbol libraries for the block modules (api.library), and the board's folders."""

from __future__ import annotations

import os

import eng

_lib = eng.api.library
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)                      # hardware/t1-main-board
HW = os.path.dirname(PROJECT)                        # hardware
LIBS, SECOND_SOURCES, SECOND_SOURCES_USED = _lib.LIBS, _lib.SECOND_SOURCES, _lib.SECOND_SOURCES_USED
load, reset_local, outward, rotate = _lib.load, _lib.reset_local, _lib.outward, _lib.rotate
