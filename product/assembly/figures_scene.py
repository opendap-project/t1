"""Blender script of figures.py: one .blend per figure, for odw render's Workbench iso view.

The argument after -- names a JSON list of scenes: name, added, context, side, explode_mm, meshes (the folder of
<part>.stl) and out. The models in place are light grey, the added ones info blue (design tokens: graphite grey,
semantic.state.info), outlined in ink and studio-lit on white. The added models stand off by explode_mm along the
side's normal (front +z, back -z, toward the viewer); a back figure turns the device over about y, so odw render's
iso camera, from (1, -1, 1), sees the side the step works on.
"""
import json
import math
import os
import sys

import bpy

GREY, BLUE, INK = (0.89, 0.90, 0.91, 1.0), (0.41, 0.75, 1.0, 1.0), (0.118, 0.133, 0.149)


def srgb(c):
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c[:3]) + c[3:]


def scene(s):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.scale_length = 0.001
    up = 1.0 if s["side"] == "front" else -1.0
    for part, colour, lift in [(p, GREY, 0.0) for p in s["context"]] + [(p, BLUE, s["explode_mm"]) for p in s["added"]]:
        bpy.ops.wm.stl_import(filepath=os.path.join(s["meshes"], part + ".stl"))
        ob = bpy.context.selected_objects[0]
        ob.name = ob.data.name = part
        ob.location.z += up * lift
        ob.color = srgb(colour)
        if up < 0:
            ob.rotation_euler.y = math.pi
            ob.location.x, ob.location.z = -ob.location.x, -ob.location.z
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type = "STUDIO", "OBJECT"
    sh.show_object_outline, sh.object_outline_color = True, INK
    sh.show_cavity = False                      # screen-space cavity adds noise: a PNG four times the size
    sc.display.render_aa = "5"                  # five samples: edges clean at print size, render light
    sc.render.dither_intensity = 0.0            # no dither noise: flat faces stay flat, the PNG stays small
    world = bpy.data.worlds.new("paper")
    world.color = (1.0, 1.0, 1.0)
    sc.world = world
    sc.view_settings.view_transform = "Standard"
    bpy.ops.wm.save_as_mainfile(filepath=s["out"], compress=True)


for s in json.load(open(sys.argv[sys.argv.index("--") + 1])):
    scene(s)
