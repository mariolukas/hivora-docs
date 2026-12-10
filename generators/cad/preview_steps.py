"""Throwaway preview of montage.yaml: one Workbench PNG per step (for review only).

Run:
  /Applications/Blender.app/Contents/MacOS/Blender -b -P generators/cad/preview_steps.py -- \
      generators/cad/out/sense generators/cad/sense/montage.yaml generators/cad/out/preview

Mounted parts light grey, new/moved parts orange, offset 30 mm along `richtung`.
The real renderer is Task 9 (generators/render/).
"""
import glob
import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
for sp in glob.glob(str(HERE.parents[1] / ".venv/lib/python*/site-packages")):
    sys.path.append(sp)  # PyYAML from the repo venv (pure-Python fallback)
from montage import load_montage  # noqa: E402

OFFSET_MM = 30.0
GREY, ORANGE = (0.82, 0.82, 0.82, 1), (1.0, 0.45, 0.05, 1)
# view direction = from target towards camera (FreeCAD/Blender Z-up, front = -Y)
VIEWS = {"front_iso": (0.9, -1.4, 1.0), "top": (0.15, -0.3, 1.0), "side": (1.0, -0.15, 0.35)}

glb_dir, yaml_path, out_dir = (Path(a) for a in sys.argv[sys.argv.index("--") + 1:][:3])
out_dir.mkdir(parents=True, exist_ok=True)
parts = json.loads((glb_dir / "parts.json").read_text(encoding="utf-8"))
steps = load_montage(yaml_path, parts)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
objs = {}
for p in parts:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_dir / p["glb"]))
    new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    assert len(new) == 1, (p["id"], new)
    objs[p["id"]] = new[0]  # GLB is in world coords already
base = {pid: o.location.copy() for pid, o in objs.items()}
for o in bpy.data.objects:
    if o.type != "MESH":
        bpy.data.objects.remove(o)

scene.render.engine = "BLENDER_WORKBENCH"
shading = scene.display.shading
shading.light, shading.color_type = "STUDIO", "OBJECT"
shading.show_cavity, shading.show_object_outline = True, True
scene.render.resolution_x = scene.render.resolution_y = 800
scene.render.film_transparent = False
shading.background_type, shading.background_color = "VIEWPORT", (1, 1, 1)
scene.view_settings.view_transform = "Standard"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.type = "ORTHO"


def corners(o):
    return [o.matrix_world @ Vector(c) for c in o.bound_box]


for step in steps:
    active = step.neu + step.bewegt
    shift = Vector(step.richtung) * OFFSET_MM / 1000.0
    shown = set(active) | set(step.sichtbar)
    for pid, o in objs.items():
        o.hide_render = pid not in shown
        o.location = base[pid] + (shift if pid in active else Vector())
        o.color = ORANGE if pid in active else GREY
    bpy.context.view_layer.update()
    if step.kamera.startswith("detail_"):
        focus, view = [step.kamera[7:], *active], VIEWS["front_iso"]
    else:
        focus, view = sorted(shown), VIEWS[step.kamera]
    pts = [c for pid in focus for c in corners(objs[pid])]
    center = Vector([(min(p[i] for p in pts) + max(p[i] for p in pts)) / 2 for i in range(3)])
    d = Vector(view).normalized()
    cam.location = center + d * 1.0
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    inv = cam.matrix_world.inverted()
    loc = [inv @ p for p in pts]
    span = max(max(p.x for p in loc) - min(p.x for p in loc), max(p.y for p in loc) - min(p.y for p in loc))
    cam.data.ortho_scale = span * 1.15
    cam.data.clip_end = 5.0
    scene.render.filepath = str(out_dir / f"schritt_{step.nr:02d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"[preview] step {step.nr}: {scene.render.filepath}")
