"""Render the Hivora assembly-guide images with Blender (Cycles + Freestyle).

Run through run_render.sh, or directly:
  Blender -b --factory-startup --python-exit-code 1 -P generators/cad/render_steps.py -- \
      <parts.json> <montage.yaml> <outdir> [--preview] [--width W] [--samples N] [--only a,b]

<parts.json> is an export from run_export.sh (GLBs next to it). Writes to
<outdir>/montage/: titelbild.webp, produktbild.webp (alpha), explosion.webp, schritt-<nr:02d>.webp,
teile/<id>.webp. Look (colours, light, cameras) lives in style.py, the
per-image plan (shown/highlighted parts, explode offsets, guides) in
render_plan.py. Errors (unknown part, missing GLB) go to stderr, exit code 1.
"""
import argparse
import glob
import json
import math
import sys
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector, noise

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
for sp in glob.glob(str(HERE.parents[1] / ".venv/lib/python*/site-packages")):
    sys.path.append(sp)  # PyYAML from the repo venv
import arrows2d  # noqa: E402
import style  # noqa: E402
from render_plan import output_names, plan_jobs, remap_z  # noqa: E402

MM = 0.001


def fail(msg: str):
    print(f"render_steps: error: {msg}", file=sys.stderr, flush=True)
    sys.exit(1)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(prog="render_steps.py")
    ap.add_argument("parts_json", type=Path)
    ap.add_argument("montage", type=Path)
    ap.add_argument("outdir", type=Path)
    ap.add_argument("--preview", action="store_true", help="fast: few samples, 800 px")
    ap.add_argument("--width", type=int, help="width of step images in px (others scale along)")
    ap.add_argument("--samples", type=int, help="Cycles samples")
    ap.add_argument("--only", help="comma-separated image names, e.g. titelbild,schritt-07,teile/dach")
    return ap.parse_args(argv)


def load_inputs(args):
    try:
        import yaml  # noqa: F401
    except ImportError:
        fail("PyYAML not importable (create the repo .venv: python -m venv .venv && .venv/bin/pip install pyyaml)")
    from montage import load_montage
    if not args.parts_json.is_file():
        fail(f"parts.json not found: {args.parts_json}")
    parts = json.loads(args.parts_json.read_text(encoding="utf-8"))
    for p in parts:
        glb = args.parts_json.parent / p["glb"]
        if not glb.is_file():
            fail(f"part '{p['id']}': GLB missing: {glb}")
    try:
        steps = load_montage(args.montage, parts)
    except (ValueError, OSError) as e:
        fail(f"{args.montage}: {e}")
    return parts, steps


# --- colours & materials --------------------------------------------------------------

def linear(hex_color: str) -> tuple[float, float, float, float]:
    h = hex_color.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def material(name: str, hex_color: str, roughness: float, transmission: float = 0.0,
             metallic: float = 0.0, ior: float | None = None,
             emission: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = linear(hex_color)
    bsdf.inputs["Roughness"].default_value = roughness
    if metallic:
        bsdf.inputs["Metallic"].default_value = metallic
    if ior is not None and "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = ior
    if emission:  # a little self-glow keeps a transmissive tint bright instead of brownish
        for key in ("Emission Color", "Emission"):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = linear(hex_color)
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission
    if transmission:
        for key in ("Transmission Weight", "Transmission"):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = transmission
                break
    mat.diffuse_color = linear(hex_color)
    return mat


def sponge_material(name: str, hex_color: str, spec: dict) -> bpy.types.Material:
    """Sponge cloth (the wick): matte colour, bump-only texture (no geometry, so the
    Freestyle outlines stay clean): raised diamonds on a grid rotated 45 deg in the
    x-z plane of the strip plus fine noise for the porous cellulose."""
    mat = material(name, hex_color, spec["roughness"])
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    coord = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coord.outputs["Object"], sep.inputs[0])

    def math(op, a, b=None):
        n = nodes.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                links.new(v, n.inputs[i])
        return n.outputs[0]

    k = 1.0 / (spec["cell_mm"] / 1000.0)        # cells per m (object coords are m)
    x, z = sep.outputs["X"], sep.outputs["Z"]
    u = math("MULTIPLY", math("ADD", x, z), k / 1.41421356)
    v = math("MULTIPLY", math("SUBTRACT", x, z), k / 1.41421356)
    du = math("ABSOLUTE", math("SUBTRACT", math("FRACT", u), 0.5))
    dv = math("ABSOLUTE", math("SUBTRACT", math("FRACT", v), 0.5))
    edge = math("MAXIMUM", du, dv)               # 0 at the diamond centre, 0.5 at its edge
    plateau = math("MULTIPLY", math("SUBTRACT", spec["diamond"], edge), 10.0)
    plateau.node.use_clamp = True
    # only on the two wide faces of the strip (normal along y); the narrow edges stay plain
    geo = nodes.new("ShaderNodeNewGeometry")
    nsep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geo.outputs["Normal"], nsep.inputs[0])
    ny = math("ABSOLUTE", nsep.outputs["Y"])
    plateau = math("ADD", math("MULTIPLY", plateau, ny),
                   math("MULTIPLY", math("SUBTRACT", 1.0, ny), 0.5))
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = spec["noise_scale"]
    links.new(coord.outputs["Object"], noise.inputs["Vector"])
    height = math("ADD", plateau, math("MULTIPLY", noise.outputs["Fac"], spec["noise_weight"]))
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = spec["bump_strength"]
    bump.inputs["Distance"].default_value = spec["bump_distance_mm"] / 1000.0
    links.new(height, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    # raised diamonds slightly lighter, grooves darker (as in the photo)
    ramp = nodes.new("ShaderNodeValToRGB")
    lo, hi = ramp.color_ramp.elements[0], ramp.color_ramp.elements[1]
    lo.position, hi.position = 0.0, 1.0
    lo.color = linear(shade(hex_color, spec["groove_shade"]))
    hi.color = linear(shade(hex_color, spec["top_shade"]))
    links.new(plateau, ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def shade(hex_color: str, factor: float) -> str:
    """Lighter (factor > 1) or darker (< 1) sRGB hex colour."""
    h = hex_color.lstrip("#")
    rgb = [min(255, round(int(h[i:i + 2], 16) * factor)) for i in (0, 2, 4)]
    return "#" + "".join(f"{c:02x}" for c in rgb)


def liquid_material(name: str, spec: dict) -> bpy.types.Material:
    """Clear liquid: Principled with full transmission + volume absorption, so thin
    parts (the stream) look light and the filled cup looks deep."""
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    bsdf.inputs["Base Color"].default_value = linear(spec["tint"])
    bsdf.inputs["Roughness"].default_value = spec["roughness"]
    bsdf.inputs["IOR"].default_value = spec["ior"]
    for key in ("Transmission Weight", "Transmission"):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = 1.0
            break
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value = linear(spec["absorption"])
    vol.inputs["Density"].default_value = spec["density"]
    nt.links.new(vol.outputs[0], out.inputs["Volume"])
    mat.diffuse_color = linear(spec["absorption"])
    return mat


# --- scene ---------------------------------------------------------------------------------

def set_enum(obj, prop: str, wanted: list[str]):
    """Assign the first of `wanted` that this Blender accepts; return it."""
    for value in wanted:
        try:
            setattr(obj, prop, value)
            return value
        except (TypeError, ValueError):
            continue
    fail(f"none of {wanted} accepted for {type(obj).__name__}.{prop}")


def setup_render(scene, samples: int):
    set_enum(scene.render, "engine", ["CYCLES"])
    cyc = scene.cycles
    cyc.samples = samples
    cyc.seed = 0
    cyc.use_adaptive_sampling = True
    cyc.use_denoising = True
    try:
        cyc.denoiser = "OPENIMAGEDENOISE"
    except TypeError:
        pass
    cyc.max_bounces = 12
    for attr, value in (("transmission_bounces", 12), ("transparent_max_bounces", 12),
                        ("volume_bounces", 2), ("glossy_bounces", 6), ("diffuse_bounces", 4)):
        if hasattr(cyc, attr):
            setattr(cyc, attr, value)
    device = "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                prefs.compute_device_type = kind
            except TypeError:
                continue
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == kind]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type == kind
                cyc.device = "GPU"
                device = kind
                break
    except Exception as e:  # no GPU support in this build: stay on CPU
        print(f"[render] GPU setup skipped: {e}")
    print(f"[render] Cycles on {device}, {samples} samples")
    scene.render.film_transparent = False
    set_enum(scene.view_settings, "view_transform", ["Standard"])
    try:
        scene.view_settings.look = "None"
    except TypeError:
        pass
    img = scene.render.image_settings
    set_enum(img, "file_format", ["WEBP"])
    img.color_mode = "RGB"
    img.quality = style.WEBP_QUALITY
    scene.render.resolution_percentage = 100


def setup_world(scene):
    world = bpy.data.worlds.new("hivora")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    mix = nt.nodes.new("ShaderNodeMixShader")
    path = nt.nodes.new("ShaderNodeLightPath")
    fill = nt.nodes.new("ShaderNodeBackground")
    fill.inputs["Color"].default_value = (1, 1, 1, 1)
    fill.inputs["Strength"].default_value = style.WORLD_FILL
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = linear(style.BACKGROUND)
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(fill.outputs[0], mix.inputs[1])
    nt.links.new(bg.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])

    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = style.SUN_STRENGTH
    sun.data.angle = math.radians(style.SUN_ANGLE_DEG)
    sun.rotation_euler = Vector(style.SUN_DIRECTION).normalized().to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(sun)


def setup_freestyle(scene, helpers):
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    fs = scene.view_layers[0].freestyle_settings
    fs.crease_angle = math.radians(style.CREASE_ANGLE_DEG)
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("outline")
    ls.select_by_visibility = True
    ls.visibility = "VISIBLE"
    ls.select_by_edge_types = True
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_by_collection = True
    ls.collection = helpers
    ls.collection_negation = "EXCLUSIVE"
    lst = ls.linestyle or bpy.data.linestyles.new("outline")
    ls.linestyle = lst
    lst.color = linear(style.OUTLINE)[:3]
    lst.thickness = 1.0
    lst.thickness_position = "CENTER"
    lst.chaining = "PLAIN"


def import_parts(parts, base: Path) -> dict:
    objs = {}
    for p in parts:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(base / p["glb"]))
        new = [o for o in bpy.data.objects if o not in before]
        meshes = [o for o in new if o.type == "MESH"]
        if len(meshes) != 1:
            fail(f"part '{p['id']}': expected one mesh in {p['glb']}, got {len(meshes)}")
        obj = meshes[0]
        for o in new:
            if o is not obj:
                bpy.data.objects.remove(o)
        obj.name = p["id"]
        obj.parent = None
        obj.location = (0, 0, 0)  # GLB is in world coordinates already
        mesh = obj.data
        mesh.shade_smooth()
        if hasattr(mesh, "set_sharp_from_angle"):
            mesh.set_sharp_from_angle(angle=math.radians(35))
        mesh.materials.clear()
        mesh.materials.append(None)
        objs[p["id"]] = obj
    return objs


def part_material(pid: str, highlight: bool) -> str:
    """Key into mats: accent / neutral, or the part's own look (style.PART_LOOKS)."""
    look = style.PART_LOOKS.get(pid)
    if look is None:
        return "accent" if highlight else "neutral"
    return look["highlight"] if highlight else look["mounted"]


def soften_strip(obj, spec):
    """Make a straight box strip (the wick) look like floppy sponge cloth, in place:
    subdivide, round the long edges, vary the thickness and edge line with smooth
    noise, and bend the part below `straight_above_z` gently (sag + S-bend). The
    part through the lid slot and above stays straight. Mesh is in world mm*MM."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=spec["cuts"], use_grid_fill=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
    xs = [v.co.x / MM for v in bm.verts]
    ys = [v.co.y / MM for v in bm.verts]
    zs = [v.co.z / MM for v in bm.verts]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    hx, hy = (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2
    rng = style.PART_Z_RANGE.get(obj.name)
    if rng:  # move / shorten first (render_plan.remap_z), the bbox in the plan matches
        zmin, zmax = min(zs), max(zs)
        for v in bm.verts:
            v.co.z = remap_z(v.co.z / MM, zmin, zmax, rng, spec["straight_above_z"]) * MM
        zs = [v.co.z / MM for v in bm.verts]
    z0, z_top = min(zs), spec["straight_above_z"]
    r = min(spec["corner_mm"], hx * 0.9, hy * 0.9)
    for v in bm.verts:
        x, y, z = v.co.x / MM - cx, v.co.y / MM - cy, v.co.z / MM
        # round the long edges (cross-section = rounded rectangle)
        ax, ay = abs(x), abs(y)
        if ax > hx - r and ay > hy - r:
            dx, dy = ax - (hx - r), ay - (hy - r)
            d = math.hypot(dx, dy) or 1.0
            k = min(1.0, r / d)
            ax, ay = hx - r + dx * k, hy - r + dy * k
            x, y = math.copysign(ax, x), math.copysign(ay, y)
        # soft, uneven cloth: thickness and edge line vary smoothly along the strip
        n1 = noise.noise(Vector((z * spec["noise_freq"], 0.3, 1.7)))
        n2 = noise.noise(Vector((z * spec["noise_freq"], 2.1, 0.4 + (1 if x > 0 else 0))))
        y *= 1.0 + spec["thickness_var"] * n1
        x *= 1.0 + spec["edge_var"] * n2 / max(hx, 1e-6) * (abs(x) / max(hx, 1e-6))
        # gentle bend below the lid: 0 at straight_above_z, growing towards the end
        s = max(0.0, (z_top - z) / max(z_top - z0, 1e-6))
        sag = spec["sag_mm"] * s * s
        wave = spec["s_bend_mm"] * math.sin(math.pi * spec["s_bend_waves"] * s) * s
        lateral = spec["lateral_mm"] * math.sin(math.pi * 1.3 * s) * s
        v.co = Vector((cx + x + lateral, cy + y + sag + wave, z)) * MM
    bm.to_mesh(obj.data)
    bm.free()
    mesh = obj.data
    mesh.shade_smooth()
    if hasattr(mesh, "set_sharp_from_angle"):
        mesh.set_sharp_from_angle(angle=math.radians(60))


# --- helper geometry -------------------------------------------------------------------------

def new_object(name, mesh, collection, mat):
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if mat is not None:
        mesh.materials.append(mat)
    return obj


def bm_to_object(name, bm, collection, mat):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    if hasattr(mesh, "set_sharp_from_angle"):
        mesh.set_sharp_from_angle(angle=math.radians(40))
    return new_object(name, mesh, collection, mat)


def add_rod(bm, a: Vector, b: Vector, r1: float, r2: float, segments=12):
    axis = b - a
    rot = Vector((0, 0, 1)).rotation_difference(axis.normalized()).to_matrix().to_4x4()
    m = rot.copy()
    m.translation = (a + b) / 2
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=r1, radius2=r2,
                          depth=axis.length, matrix=m)


def add_box(bm, lo: Vector, hi: Vector, bevel=0.0):
    geom = bmesh.ops.create_cube(bm, size=1.0)
    verts = geom["verts"]
    size = hi - lo
    ctr = (hi + lo) / 2
    for v in verts:
        v.co = Vector((v.co.x * size.x, v.co.y * size.y, v.co.z * size.z)) + ctr
    if bevel > 0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=3, affect="EDGES", profile=0.5)


def place_guide(scene, guide, objs, shown, highlight, vd):
    """Move the plan's centre-line guide to the camera-facing edge of the lead part.

    The line starts at the lead part's leading face and runs back along the travel
    direction to the first mounted part in its way (ray cast or bounding box), at
    most the full travel. Returns (start, end) in m.
    """
    start, end = Vector(guide.start) * MM, Vector(guide.end) * MM
    if guide.lead is None or (end - start).length < 1e-6:
        if guide.clip and (end - start).length > 1e-6:  # fixed spot: stop at the first part
            d = (end - start).normalized()
            depsgraph = bpy.context.evaluated_depsgraph_get()
            hit, loc, _n, _i, hit_obj, _m = scene.ray_cast(depsgraph, start + d * 1e-4, d,
                                                           distance=(end - start).length)
            if hit and hit_obj is not None and hit_obj.name not in highlight:
                end = loc
        return start, end
    r = (start - end).normalized()
    if guide.beside:  # to the side of the part (screen horizontal), not in front of it
        w = r.cross(vd)
        corners = world_corners(objs[guide.lead])
        lo = Vector([min(c[i] for c in corners) for i in range(3)])
        hi = Vector([max(c[i] for c in corners) for i in range(3)])
        if w.length > 1e-3:
            w.normalize()
            half = sum(abs(w[i]) * (hi[i] - lo[i]) / 2 for i in range(3))
            shift = w * (half + 0.15 * (hi - lo).length)
            return start + shift, end + shift
        return start, end
    w = vd - r * vd.dot(r)
    if w.length > 1e-3:
        w.normalize()
        corners = world_corners(objs[guide.lead])
        lo = Vector([min(c[i] for c in corners) for i in range(3)])
        hi = Vector([max(c[i] for c in corners) for i in range(3)])
        half = sum(abs(w[i]) * (hi[i] - lo[i]) / 2 for i in range(3))
        start = start + w * half * 0.92
    # end: full travel, or the top (along r) of a mounted part's box the line runs into
    u = r.orthogonal().normalized()
    v = r.cross(u)
    end_proj = start.dot(r) - guide.travel * MM
    for pid in shown:
        if pid in highlight:
            continue
        cs = world_corners(objs[pid])
        if (min(c.dot(u) for c in cs) <= start.dot(u) <= max(c.dot(u) for c in cs)
                and min(c.dot(v) for c in cs) <= start.dot(v) <= max(c.dot(v) for c in cs)):
            top = max(c.dot(r) for c in cs)
            if top < start.dot(r):
                end_proj = max(end_proj, top)
    end = start - r * (start.dot(r) - end_proj)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    hit, loc, _n, _i, hit_obj, _m = scene.ray_cast(depsgraph, start - r * 1e-4, -r,
                                                   distance=(start - end).length)
    if hit and hit_obj is not None and hit_obj.name not in highlight:
        end = loc
    return start, end


def flat_material(name: str, hex_color: str) -> bpy.types.Material:
    """Uniform colour, no shading (emission; with the Standard view transform the
    output pixel is exactly hex_color)."""
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    for n in list(nodes):
        nodes.remove(n)
    out = nodes.new("ShaderNodeOutputMaterial")
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = linear(hex_color)
    em.inputs["Strength"].default_value = 1.0
    links.new(em.outputs[0], out.inputs[0])  # Surface
    mat.diffuse_color = linear(hex_color)
    return mat


def arrow_sizes(cam, width_px, height_px):
    """Arrow stroke sizes in m for the current camera (constant on screen)."""
    px = cam.data.ortho_scale / max(width_px, height_px)   # m per pixel
    k = width_px / 1600
    a = style.ARROW_2D
    return {key: a[key] * k * px for key in ("shaft_px", "head_width_px", "head_length_px", "halo_px")}


def build_flat_arrow(name, polys, vd, collection, mat, behind=0.0):
    """Mesh from flat polygons (m), moved towards the camera so it is drawn on top;
    invisible to shadows and indirect light (pure 2D overlay look)."""
    if not polys:
        return None
    lift = Vector(vd) * (style.ARROW_2D["toward_camera_m"] - behind)
    bm = bmesh.new()
    for poly in polys:
        verts = [bm.verts.new(Vector(p) + lift) for p in poly]
        bm.faces.new(verts)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = new_object(name, mesh, collection, mat)
    for attr in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission",
                 "visible_volume_scatter"):
        if hasattr(obj, attr):
            setattr(obj, attr, False)
    return obj


def unoccluded_start(scene, start, end, vd, moving) -> Vector:
    """Where the arrow comes out from behind the moving part: the first point from
    `start` towards `end` that no moving object hides from the camera (a 3D arrow
    started inside the part was hidden by it; the flat arrow is drawn on top)."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    n = 40
    for i in range(n + 1):
        p = start + (end - start) * (i / n)
        hit, _loc, _n, _i, obj, _m = scene.ray_cast(depsgraph, p + vd * 1e-4, vd, distance=1.0)
        if not hit or obj is None or obj.name not in moving:
            return p
    return start


def rotation_points(rot, vd) -> list[Vector]:
    """Arc around the screw axis on the camera side, ordered in the turning sense (m)."""
    center = Vector(rot.center) * MM
    axis = Vector(rot.axis).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)  # u -> v is counter-clockwise around axis
    face = vd - axis * vd.dot(axis)
    phi_c = math.atan2(face.dot(v), face.dot(u)) if face.length > 1e-6 else 0.0
    half = math.radians(style.ROTATION_SPAN_DEG) / 2
    a0, a1 = (phi_c - half, phi_c + half) if rot.ccw else (phi_c + half, phi_c - half)
    radius = rot.radius * MM
    n = 64
    return [center + (u * math.cos(a0 + (a1 - a0) * i / n) + v * math.sin(a0 + (a1 - a0) * i / n)) * radius
            for i in range(n + 1)]


def stream_points(spec, off: Vector) -> list[Vector]:
    """Centre line of the pour: from the spout, falling and drifting towards the
    cup centre, with a slight sideways wobble (deterministic)."""
    p0, p1 = Vector(spec["stream"][0]) + off, Vector(spec["stream"][-1]) + off
    n = spec["stream_points"]
    pts = []
    for i in range(n):
        t = i / (n - 1)
        x = p0.x + (p1.x - p0.x) * math.sqrt(t)          # leaves the spout with some speed
        z = p0.z + (p1.z - p0.z) * t
        y = p0.y + spec["stream_wobble_mm"] * math.sin(3 * math.pi * t) * (1 - t)
        pts.append(Vector((x, y, z)))
    return pts


def build_stream(pts, spec, helpers, mat):
    """One smooth tapering tube (bezier + bevel + per-point radius), subdivided and
    shaded smooth, with ripple rings where it meets the surface. In `helpers`: no
    Freestyle lines."""
    rad = spec["stream_radius"]
    curve = bpy.data.curves.new("lockstoff_stream_curve", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = rad * MM
    curve.bevel_resolution = 8
    curve.resolution_u = 32
    curve.use_fill_caps = True
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(pts) - 1)
    t0, t1 = spec["stream_taper"]
    for i, (bp, p) in enumerate(zip(spline.bezier_points, pts)):
        bp.co = p * MM
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        t = i / (len(pts) - 1)
        bp.radius = t0 + (t1 - t0) * (t ** 0.7)
    tmp = bpy.data.objects.new("lockstoff_stream_tmp", curve)
    helpers.objects.link(tmp)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(curve)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bpy.data.meshes.remove(mesh)
    surface = pts[-1]
    for ring_r, tube_r in spec["ripples"]:
        add_torus(bm, surface + Vector((0, 0, 0.15)), ring_r, tube_r)
    obj = bm_to_object("lockstoff_stream", bm, helpers, mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def add_torus(bm, center: Vector, ring_r: float, tube_r: float, seg=64, tube_seg=10):
    """Flat ring lying in the XY plane (mm in, written in m)."""
    loops = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        loop = []
        for j in range(tube_seg):
            b = 2 * math.pi * j / tube_seg
            r = ring_r + tube_r * math.cos(b)
            p = center + Vector((r * math.cos(a), r * math.sin(a), tube_r * math.sin(b)))
            loop.append(bm.verts.new(p * MM))
        loops.append(loop)
    for i in range(seg):
        a, b = loops[i], loops[(i + 1) % seg]
        for j in range(tube_seg):
            k = (j + 1) % tube_seg
            bm.faces.new((a[j], b[j], b[k], a[k]))


def build_fill(spec, off: Vector, helpers, mat):
    """Liquid body in the cup: a frustum whose top has a meniscus (rises at the wall)."""
    profile = spec["liquid"]["profile"]
    lz0, lz1 = profile[0][0], profile[-1][0]
    lr1 = profile[-1][1]
    rise, width = spec["meniscus_mm"]
    n = 96
    rings = ([(r, z) for z, r in profile[:-1]]
             + [(lr1, lz1 + rise), (lr1 - width, lz1 + rise * 0.25), (lr1 - 2.5 * width, lz1)])
    bm = bmesh.new()
    loops = []
    for r, z in rings:
        loops.append([bm.verts.new((Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z))
                                     + off) * MM) for i in range(n)])
    for a, b in zip(loops, loops[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    top = bm.verts.new((Vector((0, 0, lz1)) + off) * MM)
    bottom = bm.verts.new((Vector((0, 0, lz0)) + off) * MM)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((loops[-1][i], loops[-1][j], top))
        bm.faces.new((loops[0][j], loops[0][i], bottom))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = bm_to_object("lockstoff_liquid", bm, helpers, mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def build_lockstoff(spec, highlight, offset_mm, collection, liquid_mat, bottle_mat, helpers):
    """Self-mixed bait: liquid in the cup (always); in the filling step also a plain
    PET bottle pouring from the upper left (mostly outside the frame) and a stream."""
    off = Vector(offset_mm)
    new = [build_fill(spec, off, helpers, liquid_mat)]
    frame = []
    if highlight:
        mouth = Vector(spec["bottle_mouth"]) + off
        axis = Vector(spec["bottle_dir"]).normalized()
        neck_end = mouth + axis * spec["neck_mm"]
        shoulder_end = neck_end + axis * spec["shoulder_mm"]
        body_end = shoulder_end + axis * spec["body_mm"]
        rb, rn = spec["bottle_radius"], spec["neck_radius"]
        bm = bmesh.new()
        add_rod(bm, mouth * MM, neck_end * MM, rn * MM, rn * MM, 48)
        add_rod(bm, (mouth + axis * 2.5) * MM, (mouth + axis * 5.0) * MM, (rn + 2.2) * MM, (rn + 2.2) * MM, 48)
        add_rod(bm, neck_end * MM, shoulder_end * MM, rn * MM, rb * MM, 64)
        add_rod(bm, shoulder_end * MM, body_end * MM, rb * MM, rb * MM, 64)
        new.append(bm_to_object("lockstoff_bottle", bm, collection, bottle_mat))
        pts = stream_points(spec, off)
        lamp = bpy.data.lights.new("lockstoff_light", "AREA")
        lamp.size = spec["cup_light"]["size_mm"] * MM
        lamp.energy = spec["cup_light"]["watts"]
        light = bpy.data.objects.new("lockstoff_light", lamp)
        light.location = (Vector(spec["cup_light"]["at"]) + off) * MM
        helpers.objects.link(light)
        new.append(light)
        # one smooth tapering tube (curve with per-point radius), plus ripple rings
        # where it meets the surface; both without Freestyle lines (helpers)
        new.append(build_stream(pts, spec, helpers, liquid_mat))
        side = Vector((0, 0, rn + 3))
        frame = [mouth + side, mouth - side, neck_end + side, neck_end - side] + pts
    return new, frame


def build_usb(spec, offset_mm, ground_mm, collection, mat):
    """USB-C plug + cable: plug in the port, cable back through the stand's notch, down, away."""
    off = Vector(offset_mm)
    m = Vector(spec["mount_point"]) + off
    bx, by, bz = spec["plug_body"]
    tx, ty, tz = spec["tongue"]
    bm = bmesh.new()
    add_box(bm, (m + Vector((-bx / 2, 0, -bz / 2))) * MM, (m + Vector((bx / 2, by, bz / 2))) * MM,
            bevel=min(bx, bz) * 0.3 * MM)
    add_box(bm, (m + Vector((-tx / 2, -ty, -tz / 2))) * MM, (m + Vector((tx / 2, 0.05, tz / 2))) * MM,
            bevel=tz * 0.35 * MM)
    plug = bm_to_object("usb_c_kabel_plug", bm, collection, mat)

    rad = spec["cable_radius"]
    pts = [Vector(p) + off for p in spec["path"]]
    last = pts[-1]
    if last.z > ground_mm + 3 * rad + 10:
        pts += [Vector((last.x, last.y + 0.5, ground_mm + rad + 9)),
                Vector((last.x, last.y + 7, ground_mm + rad)),
                Vector((last.x, last.y + 7 + spec["floor_run_mm"], ground_mm + rad))]
    curve = bpy.data.curves.new("usb_c_kabel_curve", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = rad * MM
    curve.bevel_resolution = 4
    curve.use_fill_caps = True
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(pts) - 1)
    for bp, p in zip(spline.bezier_points, pts):
        bp.co = p * MM
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    tmp = bpy.data.objects.new("usb_c_kabel_tmp", curve)
    collection.objects.link(tmp)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(curve)
    mesh.shade_smooth()
    cable = new_object("usb_c_kabel_cable", mesh, collection, mat)
    corners = [m + Vector((sx * bx / 2, y, sz * bz / 2)) for sx in (-1, 1) for sz in (-1, 1)
               for y in (-ty, by)]
    frame = corners + pts[:spec["path_frame_points"]]
    return [plug, cable], frame


def build_kabelbinder(spec, offset_mm, collection, mat):
    """Thin band around the Deckelring with a lock head and a short tail."""
    off = Vector(offset_mm)
    r0, t = spec["radius_in"], spec["thickness"]
    z0, z1 = spec["z"]
    n = 360
    back = spec.get("back_opening")

    def radius_at(phi):  # inner radius; dips through the opening at the holder
        if not back:
            return r0
        dev = abs((math.degrees(phi) - back["azimuth_deg"] + 180) % 360 - 180)
        if dev <= back["flat_deg"]:
            return back["radius_in"]
        if dev >= back["ramp_deg"]:
            return r0
        k = (dev - back["flat_deg"]) / (back["ramp_deg"] - back["flat_deg"])
        k = k * k * (3 - 2 * k)
        return back["radius_in"] + (r0 - back["radius_in"]) * k

    bm = bmesh.new()
    rings = []
    for (dr, z) in ((0, z0), (t, z0), (t, z1), (0, z1)):
        ring = []
        for i in range(n):
            phi = 2 * math.pi * i / n
            r = radius_at(phi) + dr
            ring.append(bm.verts.new((Vector((r * math.cos(phi), r * math.sin(phi), z)) + off) * MM))
        rings.append(ring)
    for k in range(4):
        a, b = rings[k], rings[(k + 1) % 4]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    az = math.radians(spec["head_azimuth_deg"])
    hw, hd, hh = spec["head"]
    radial = Vector((math.cos(az), math.sin(az), 0))
    tangent = Vector((-math.sin(az), math.cos(az), 0))
    zc = (z0 + z1) / 2
    head_c = Vector((0, 0, zc)) + radial * (r0 + t + hd / 2 - 0.3) + off
    tail_c = head_c + tangent * (hw / 2 + spec["tail_mm"] / 2) + radial * (hd / 2 - t / 2 - 0.3)
    for ctr, (w, d, h), bevel in ((head_c, (hw, hd, hh), 0.6), (tail_c, (spec["tail_mm"], t, z1 - z0), 0.0)):
        geom = bmesh.ops.create_cube(bm, size=1.0)
        verts = geom["verts"]
        for v in verts:
            local = tangent * (v.co.x * w) + radial * (v.co.y * d) + Vector((0, 0, v.co.z * h))
            v.co = (ctr + local) * MM
        if bevel:
            edges = list({e for v in verts for e in v.link_edges})
            bmesh.ops.bevel(bm, geom=edges, offset=bevel * MM, segments=2, affect="EDGES", profile=0.5)
    obj = bm_to_object("kabelbinder", bm, collection, mat)
    frame = [Vector(c) for c in ((obj.matrix_world @ Vector(b)) / MM for b in obj.bound_box)]
    return [obj], frame


def build_kuehlkoerper(spec, offset_mm, collection, mat):
    """Small heatsink: solid base, on top a pin grid (fins along y, cut by cross grooves)."""
    off = Vector(offset_mm)
    cx, cy = spec["center_xy"]
    sx, sy = spec["size"]
    z0, h, base = spec["base_z"], spec["height"], spec["base_mm"]
    n, fin = spec["fins"], spec["fin_mm"]
    grooves, groove = spec["cross_grooves"], spec["groove_mm"]
    o = Vector((cx, cy, z0)) + off
    bm = bmesh.new()
    add_box(bm, (o + Vector((-sx / 2, -sy / 2, 0))) * MM, (o + Vector((sx / 2, sy / 2, base))) * MM,
            bevel=0.2 * MM)
    xpitch = (sx - fin) / (n - 1) if n > 1 else 0.0
    rows = grooves + 1
    pin_y = (sy - grooves * groove) / rows
    for i in range(n):
        x = -sx / 2 + fin / 2 + i * xpitch
        for j in range(rows):
            y0 = -sy / 2 + j * (pin_y + groove)
            add_box(bm, (o + Vector((x - fin / 2, y0, base - 0.05))) * MM,
                    (o + Vector((x + fin / 2, y0 + pin_y, h))) * MM, bevel=0.2 * MM)
    obj = bm_to_object("kuehlkoerper", bm, collection, mat)
    frame = [o + Vector((ax * sx / 2, ay * sy / 2, z)) for ax in (-1, 1) for ay in (-1, 1) for z in (0, h)]
    return [obj], frame


def mats_offset(job, spec):
    """Offset of the stand-in's anchor part in this job (mm)."""
    return job.offsets.get(spec["anchor"], (0.0, 0.0, 0.0))


def build_antenne(spec, offset_mm, anchor_offset_mm, collection, mat):
    """Flat antenna patch standing in the clip + its thin cable from the opening in
    the housing front (the cable start moves with the housing, its end with the patch)."""
    off, aoff = Vector(offset_mm), Vector(anchor_offset_mm)
    (x0, x1), (z0, z1) = spec["patch_x"], spec["patch_z"]
    y, th = spec["patch_y"], spec["patch_thickness"]
    bm = bmesh.new()
    add_box(bm, (Vector((x0, y - th / 2, z0)) + off) * MM, (Vector((x1, y + th / 2, z1)) + off) * MM,
            bevel=0.1 * MM)
    patch = bm_to_object("antenne_patch", bm, collection, mat)
    w = Vector(spec["window"]) + aoff
    attach = Vector((spec["window"][0], y + th / 2, spec["window"][2])) + off
    pts = [w + Vector((0, 0.6, 0)), w, (w + attach) / 2 + Vector((0, -1.5, 0)), attach]
    curve = bpy.data.curves.new("antenne_cable_curve", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = spec["cable_radius"] * MM
    curve.bevel_resolution = 3
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(pts) - 1)
    for bp, p in zip(spline.bezier_points, pts):
        bp.co = p * MM
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    tmp = bpy.data.objects.new("antenne_tmp", curve)
    collection.objects.link(tmp)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(curve)
    mesh.shade_smooth()
    cable = new_object("antenne_cable", mesh, collection, mat)
    frame = [Vector((x, y, z)) + off for x in (x0, x1) for z in (z0, z1)] + [w]
    return [patch, cable], frame


# --- camera -------------------------------------------------------------------------------------

def view_dir(az_deg: float, el_deg: float) -> Vector:
    az, el = math.radians(az_deg), math.radians(el_deg)
    return Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))).normalized()


def world_corners(obj) -> list[Vector]:
    return [obj.matrix_world @ Vector(c) for c in obj.bound_box]


def visible_fraction(scene, obj, vd: Vector, max_samples=250) -> float:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    verts = obj.data.vertices
    step = max(1, len(verts) // max_samples)
    mw = obj.matrix_world
    seen = total = 0
    for i in range(0, len(verts), step):
        p = mw @ verts[i].co
        hit, _loc, _n, _idx, hit_obj, _m = scene.ray_cast(depsgraph, p + vd * 3.0, -vd, distance=3.0 + 2e-4)
        total += 1
        if hit and hit_obj is not None and hit_obj.name == obj.name:
            seen += 1
    return seen / total if total else 1.0


def choose_view(scene, job, targets, ground, helpers_objs):
    """Fixed view, or the first preset candidate that shows `targets` (nearly) best
    (mean visible fraction of their vertices, ray cast)."""
    if job.view is not None:
        return tuple(job.view)
    candidates = style.KAMERA_PRESETS[job.family]
    if not targets:
        return candidates[0]
    hidden = [o for o in [ground, *helpers_objs] if o is not None]
    for o in hidden:
        o.hide_viewport = True
    bpy.context.view_layer.update()
    scores = []
    for az, el in candidates:
        vd = view_dir(az, el)
        fr = [visible_fraction(scene, o, vd) for o in targets]
        scores.append(sum(fr) / len(fr))
    for o in hidden:
        o.hide_viewport = False
    best = max(scores)
    for (az, el), s in zip(candidates, scores):
        if s >= best - 0.05:
            print(f"[render]   view ({az}, {el}): visible {s:.2f} (best {best:.2f})")
            return az, el
    return candidates[0]


def frame_camera(cam, scene, points, az, el, width, height, margin=None):
    vd = view_dir(az, el)
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    center = (lo + hi) / 2
    cam.location = center + vd * 2.0
    cam.rotation_euler = (-vd).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    inv = cam.matrix_world.inverted()
    loc = [inv @ p for p in points]
    xs, ys = [p.x for p in loc], [p.y for p in loc]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    rot = cam.matrix_world.to_3x3()
    cam.location = cam.location + rot @ Vector((cx, cy, 0))
    span_x, span_y = max(xs) - min(xs), max(ys) - min(ys)
    # ortho_scale spans the longer image side (sensor fit AUTO)
    if width >= height:
        scale = max(span_x, span_y * width / height)
    else:
        scale = max(span_x * height / width, span_y)
    cam.data.ortho_scale = scale * (margin or style.FRAME_MARGIN)
    cam.data.clip_start = 0.01
    cam.data.clip_end = 5.0
    scene.render.resolution_x, scene.render.resolution_y = width, height


# --- main ---------------------------------------------------------------------------------------

def main():
    args = parse_args()
    parts, steps = load_inputs(args)
    quality = style.PREVIEW if args.preview else style.FINAL
    width = args.width or quality["width"]
    samples = args.samples or quality["samples"]
    jobs = plan_jobs(steps, parts)
    names = output_names(steps, parts)
    if args.only:
        wanted = [t.strip() for t in args.only.split(",") if t.strip()]
        jobs = [j for j in jobs if any(j.name == t or j.name.endswith(f"/{t}.webp") for t in wanted)]
        if not jobs:
            fail(f"--only {args.only!r} matches no image")
    out_root = args.outdir
    (out_root / "montage" / "teile").mkdir(parents=True, exist_ok=True)
    if not args.only:  # full run: drop images that are no longer produced
        keep = {out_root / n for n in names}
        for pattern in ("montage/*.webp", "montage/teile/*.webp"):
            for f in out_root.glob(pattern):
                if f not in keep:
                    f.unlink()
                    print(f"[render] removed stale {f}")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    setup_render(scene, samples)
    setup_world(scene)
    helpers = bpy.data.collections.new("helpers")
    scene.collection.children.link(helpers)
    standin_coll = bpy.data.collections.new("standins")
    scene.collection.children.link(standin_coll)
    setup_freestyle(scene, helpers)
    objs = import_parts(parts, args.parts_json.parent)
    for pid, spec in style.SOFT_PARTS.items():
        if pid in objs:
            soften_strip(objs[pid], spec)
    mats = {
        "accent": material("accent", style.ACCENT, style.ROUGHNESS_ACCENT),
        "neutral": material("neutral", style.NEUTRAL, style.ROUGHNESS_NEUTRAL),
        "arrow": flat_material("arrow", style.GUIDE),
        "arrow_accent": flat_material("arrow_accent", style.ACCENT),
        "arrow_halo": flat_material("arrow_halo", style.BACKGROUND),
        "liquid": liquid_material("liquid", style.LIQUID),
        "bottle": material("bottle", style.BOTTLE, 0.12, transmission=0.85),
        "docht": sponge_material("docht", style.DOCHT["color"], style.DOCHT),
        "docht_accent": sponge_material("docht_accent", style.ACCENT,
                                        {**style.DOCHT, **style.DOCHT_ACCENT}),
        "becher_clear": material("becher_clear", style.CLEAR_CUP["color"], style.CLEAR_CUP["roughness"],
                                 transmission=style.CLEAR_CUP["transmission"], ior=style.CLEAR_CUP["ior"]),
        "becher_accent": material("becher_accent", style.CLEAR_CUP["accent_color"],
                                  style.CLEAR_CUP["accent_roughness"],
                                  transmission=style.CLEAR_CUP["accent_transmission"],
                                  ior=style.CLEAR_CUP["ior"],
                                  emission=style.CLEAR_CUP["accent_emission"]),
        "black_plastic": material("black_plastic", style.BLACK_PLASTIC["color"],
                                  style.BLACK_PLASTIC["roughness"]),
        "anodised": material("anodised", style.ANODISED["color"], style.ANODISED["roughness"],
                             metallic=style.ANODISED["metallic"]),
    }
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    cam.data.type = "ORTHO"
    scene.collection.objects.link(cam)
    scene.camera = cam
    ground = None
    if style.SHADOW_CATCHER:
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=5.0)
        ground = bm_to_object("ground", bm, helpers, None)
        ground.is_shadow_catcher = True

    for job in jobs:
        t0 = time.time()
        # clear per-job helper geometry
        for o in list(standin_coll.objects) + [o for o in helpers.objects if o is not ground]:
            data = o.data
            bpy.data.objects.remove(o)
            if data is not None and data.users == 0:
                if isinstance(data, bpy.types.Mesh):
                    bpy.data.meshes.remove(data)
                elif isinstance(data, bpy.types.Light):
                    bpy.data.lights.remove(data)
        for pid, obj in objs.items():
            shown = pid in job.shown
            obj.hide_render = obj.hide_viewport = not shown
            obj.location = Vector(job.offsets.get(pid, (0, 0, 0))) * MM
            obj.data.materials[0] = mats[part_material(pid, pid in job.highlight)]
        bpy.context.view_layer.update()

        part_pts = {pid: world_corners(objs[pid]) for pid in job.shown}
        all_pts = [p for pts in part_pts.values() for p in pts]
        # floor below everything, also below the mounted position of offset parts
        # (arrows of parts being put down end there)
        mounted_low = min(min(c[2] for c in objs[pid].bound_box) for pid in job.shown)
        ground_mm = min(min(p.z for p in all_pts), mounted_low) / MM

        standin_objs, standin_pts, targets = [], {}, [objs[p] for p in sorted(job.highlight)]
        for kind, si in job.standins.items():
            spec = style.STANDINS[kind]
            mat = mats["accent" if si.highlight else spec.get("mounted_material", "neutral")]
            if kind == "usb_c_kabel":
                new, frame = build_usb(spec, si.offset, ground_mm, standin_coll, mat)
            elif kind == "kabelbinder":
                new, frame = build_kabelbinder(spec, si.offset, standin_coll, mat)
            elif kind == "antenne":
                new, frame = build_antenne(spec, si.offset, mats_offset(job, spec), standin_coll, mat)
            elif kind == "kuehlkoerper":
                new, frame = build_kuehlkoerper(spec, si.offset, standin_coll, mat)
            elif kind == "lockstoff":
                new, frame = build_lockstoff(spec, si.highlight, si.offset, standin_coll,
                                             mats["liquid"], mats["bottle"], helpers)
            else:
                continue
            standin_objs += new
            standin_pts[kind] = [p * MM for p in frame]
            if si.highlight:
                targets += new
        bpy.context.view_layer.update()
        az, el = choose_view(scene, job, targets, ground, [])
        guide_pts = rot_pts = None
        if job.guide is not None:
            if ground is not None:
                ground.hide_viewport = True
                bpy.context.view_layer.update()
            g = job.guide
            if g.reverse:  # place as if mounting, then flip the arrow
                g = type(g)(start=g.end, end=g.start, lead=g.lead, travel=g.travel, beside=g.beside)
            start, end = place_guide(scene, g, objs, job.shown, job.highlight, view_dir(az, el))
            if job.guide.reverse:
                start, end = end, start
            guide_pts = (start, end)
        if job.rotation is not None:
            rot_pts = rotation_points(job.rotation, view_dir(az, el))
        if ground is not None:
            ground.location = (0, 0, ground_mm * MM - 1e-5)
            ground.hide_render = ground.hide_viewport = el < 0  # camera below the floor
        if job.focus:
            frame_pts = [p for f in job.focus for p in (part_pts.get(f) or standin_pts.get(f) or [])]
        else:
            frame_pts = all_pts + [p for pts in standin_pts.values() for p in pts]
        frame_pts += list(guide_pts or []) + list(rot_pts or [])
        base_w, base_h = style.SIZES[job.kind]
        w = max(16, round(base_w * width / style.FINAL["width"]))
        h = max(16, round(base_h * width / style.FINAL["width"]))
        frame_camera(cam, scene, frame_pts, az, el, w, h, job.frame_margin)
        # flat 2D arrows, sized on screen now that the camera is framed
        vd = view_dir(az, el)
        sizes = arrow_sizes(cam, w, h)
        arrow_paths = []
        if guide_pts is not None:
            start = unoccluded_start(scene, guide_pts[0], guide_pts[1], vd,
                                     set(job.highlight) | {o.name for o in targets})
            arrow_paths.append(([tuple(start), tuple(guide_pts[1])],
                                "arrow_accent" if job.guide_accent else "arrow"))
        if rot_pts is not None:
            arrow_paths.append(([tuple(p) for p in rot_pts], "arrow"))
        for i, (path, mat_key) in enumerate(arrow_paths):
            args = (tuple(vd), sizes["shaft_px"], sizes["head_width_px"], sizes["head_length_px"])
            body = (arrows2d.straight_arrow(path[0], path[1], *args, min_len=0.002) if len(path) == 2
                    else arrows2d.path_arrow(path, *args))
            if not body:
                continue
            build_flat_arrow(f"arrow{i}", body, vd, helpers, mats[mat_key])
            build_flat_arrow(f"arrow{i}_halo", arrows2d.halo(path, *args, sizes["halo_px"]), vd,
                             helpers, mats["arrow_halo"], behind=0.001)
        scene.render.line_thickness = max(0.5, style.OUTLINE_PX_AT_1600 * w / 1600)

        transparent = job.kind in style.TRANSPARENT_KINDS
        scene.render.film_transparent = transparent
        scene.render.image_settings.color_mode = "RGBA" if transparent else "RGB"

        target = out_root / job.name
        target.parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(target)
        bpy.ops.render.render(write_still=True)
        if not target.is_file():
            fail(f"{job.name}: Blender wrote no file")
        print(f"[render] {job.name} {w}x{h} view=({az}, {el}) {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
