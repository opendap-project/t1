"""freecadcmd script of figures.py: each model's STEP tessellated to a binary STL, in the device's coordinates (mm).

$FIG_JOBS names a JSON list of {part, file, min_solid_mm3, out}. Solids under min_solid_mm3 are left out (the board's
small parts, which a figure at this scale does not show). Linear deflection 0.1 mm, or 1/300 of the model's
diagonal when smaller (the strip nut), angular 0.3 rad.
"""
import json
import os

import MeshPart
import Part

for job in json.load(open(os.environ["FIG_JOBS"])):
    shape = Part.read(job["file"])
    keep = [s for s in shape.Solids if s.Volume >= job["min_solid_mm3"]] or [shape]
    comp = Part.makeCompound(keep)
    linear = min(0.1, comp.BoundBox.DiagonalLength / 300.0)
    mesh = MeshPart.meshFromShape(Shape=comp, LinearDeflection=linear, AngularDeflection=0.3)
    mesh.write(job["out"])
