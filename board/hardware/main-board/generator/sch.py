"""The engine's grid and sheet helpers for the block modules (api.grid, api.sheet), and the board's rails."""

from __future__ import annotations

import eng
from powerdata import RAILS  # noqa: F401  power/rails.toml: every power symbol names one

_grid, _sheet = eng.api.grid, eng.api.sheet
G, CHAR = _grid.G, _grid.CHAR
snap, snap_up, snap_down = _grid.snap, _grid.snap_up, _grid.snap_down
uid, eff, field_side, row_height = _sheet.uid, _sheet.eff, _sheet.field_side, _sheet.row_height
