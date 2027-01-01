"""freecadcmd script of figures.py: each model's STEP tessellated to a binary STL, in the device's coordinates (mm).

$FIG_JOBS names a JSON list of {part, files, min_solid_mm3, offset_mm, out}: the files' solids make one part, moved by
offset_mm from the export's frame into the device's (the flat flexes' z). Solids under min_solid_mm3 are left out (the
board's small parts, which a figure at this scale does not show). Linear deflection 0.1 mm, or 1/300 of the model's
diagonal when smaller (the strip nut), angular 0.3 rad.
"""
import json
import os

import FreeCAD
import MeshPart
import Part

for job in json.load(open(os.environ["FIG_JOBS"])):
    keep = []
    for f in job["files"]:
        shape = Part.read(f)
        keep += [s for s in shape.Solids if s.Volume >= job["min_solid_mm3"]] or [shape]
    comp = Part.makeCompound(keep)
    comp.translate(FreeCAD.Vector(*job["offset_mm"]))
    linear = min(0.1, comp.BoundBox.DiagonalLength / 300.0)
    mesh = MeshPart.meshFromShape(Shape=comp, LinearDeflection=linear, AngularDeflection=0.3)
    mesh.write(job["out"])
