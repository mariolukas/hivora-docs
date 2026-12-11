"""Render a Bambu Studio print plate (.3mf) so readers see how the parts lie on the bed.

Run with Blender (Cycles + Freestyle), same look as the assembly images (style.py):
  Blender -b --factory-startup --python-exit-code 1 -P generators/cad/render_druckplatte.py -- \
      <plate.3mf> <out.webp> [--preview] [--bed 180]

Reads every build item of the 3MF with its component and item transforms (BambuStudio
layout: 3D/3dmodel.model -> 3D/Objects/object_N.model), draws the parts in the neutral
part colour on a square print bed and writes one WebP. Errors go to stderr, exit code 1.
"""
import argparse
import re
import sys
import zipfile
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_steps as rs  # noqa: E402
import style  # noqa: E402

MM = rs.MM


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(prog="render_druckplatte.py")
    ap.add_argument("plate", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--bed", type=float, default=style.DRUCKPLATTE["bed_mm"])
    return ap.parse_args(argv)


def matrix_3mf(text: str) -> Matrix:
    """3MF transform: 12 numbers, row-vector convention (v' = v @ M)."""
    a = [float(x) for x in text.split()]
    if len(a) != 12:
        rs.fail(f"bad 3MF transform: {text}")
    return Matrix(((a[0], a[3], a[6], a[9]),
                   (a[1], a[4], a[7], a[10]),
                   (a[2], a[5], a[8], a[11]),
                   (0, 0, 0, 1)))


def read_plate(path: Path) -> list[tuple[str, list, list]]:
    """Return (name, world vertices in mm, triangles) for every printable build item."""
    if not path.is_file():
        rs.fail(f"plate not found: {path}")
    z = zipfile.ZipFile(path)
    main = z.read("3D/3dmodel.model").decode()
    try:
        settings = z.read("Metadata/model_settings.config").decode()
    except KeyError:
        settings = ""
    names = dict(re.findall(r'<object id="(\d+)">\s*<metadata key="name" value="([^"]+)"', settings))
    comps = {}
    for oid, body in re.findall(r'<object id="(\d+)"[^>]*>(.*?)</object>', main, re.S):
        comps[oid] = re.findall(r'<component p:path="([^"]+)"[^>]*?(?:transform="([^"]+)")?\s*/>', body)
    parts = []
    for oid, t in re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"', main):
        item = matrix_3mf(t)
        verts, tris = [], []
        for cpath, ct in comps.get(oid, []):
            m = item @ (matrix_3mf(ct) if ct else Matrix.Identity(4))
            s = z.read(cpath.lstrip("/")).decode()
            base = len(verts)
            for x, y, zz in re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', s):
                verts.append(m @ Vector((float(x), float(y), float(zz))))
            tris += [(base + int(a), base + int(b), base + int(c))
                     for a, b, c in re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', s)]
        if not tris:
            rs.fail(f"item {oid} has no mesh")
        parts.append((names.get(oid, f"object_{oid}"), verts, tris))
    if not parts:
        rs.fail(f"no build items in {path}")
    return parts


def add_mesh(name, verts_mm, tris, collection, mat):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([v * MM for v in verts_mm], [], tris)
    mesh.validate()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    collection.objects.link(obj)
    for poly in mesh.polygons:
        poly.use_smooth = False
    return obj


def add_bed(size_mm, collection, mat):
    spec = style.DRUCKPLATTE
    bpy.ops.mesh.primitive_cube_add(size=1)
    bed = bpy.context.active_object
    bed.name = "bed"
    t = spec["thickness_mm"]
    bed.scale = (size_mm * MM, size_mm * MM, t * MM)
    bed.location = (size_mm / 2 * MM, size_mm / 2 * MM, -t / 2 * MM - 0.0002)
    bev = bed.modifiers.new("round", "BEVEL")
    bev.width = spec["corner_mm"] * MM
    bev.segments = 6
    bev.affect = "EDGES"
    bed.data.materials.append(mat)
    for c in bed.users_collection:
        c.objects.unlink(bed)
    collection.objects.link(bed)
    return bed


def main():
    args = parse_args()
    parts = read_plate(args.plate)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    q = style.PREVIEW if args.preview else style.FINAL
    rs.setup_render(scene, q["samples"])
    rs.setup_world(scene)
    helpers = bpy.data.collections.new("helpers")
    scene.collection.children.link(helpers)
    rs.setup_freestyle(scene, helpers)

    spec = style.DRUCKPLATTE
    part_mat = rs.material("teil", style.NEUTRAL, style.ROUGHNESS_NEUTRAL)
    bed_mat = rs.material("bett", spec["bed_color"], spec["bed_roughness"])
    coll = scene.collection
    pts = []
    for name, verts, tris in parts:
        add_mesh(name, verts, tris, coll, part_mat)
        pts += [v * MM for v in verts]
        print(f"[druckplatte] {name}: {len(tris)} triangles")
    add_bed(args.bed, coll, bed_mat)
    s = args.bed * MM
    pts += [Vector((0, 0, 0)), Vector((s, 0, 0)), Vector((0, s, 0)), Vector((s, s, 0))]

    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    scene.collection.objects.link(cam)
    scene.camera = cam
    w = q["width"]
    h = round(w * spec["size"][1] / spec["size"][0])
    az, el = spec["view"]
    rs.frame_camera(cam, scene, pts, az, el, w, h, margin=spec["margin"])
    scene.render.line_thickness = max(0.5, style.OUTLINE_PX_AT_1600 * w / 1600)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(args.out)
    bpy.ops.render.render(write_still=True)
    if not args.out.is_file():
        rs.fail("Blender wrote no file")
    print(f"[druckplatte] {args.out} {w}x{h}")


if __name__ == "__main__":
    main()
