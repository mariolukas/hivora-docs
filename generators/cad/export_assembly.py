"""Export the visible parts of a FreeCAD assembly to GLB files + parts.json.

Runs inside freecadcmd (uses only modules shipped with FreeCAD). Called by
run_export.sh, which passes its arguments through environment variables:

  EXPORT_CAD_ROOT  CAD root (a temporary copy; paths in parts.json are relative to it)
  EXPORT_ASSEMBLY  assembly file, relative to EXPORT_CAD_ROOT
  EXPORT_OUTDIR    output directory
  EXPORT_REPLACE   optional: "old.FCStd=new.FCStd[;...]" (relative to EXPORT_CAD_ROOT);
                   links to a body in old.FCStd are relinked to the body with the
                   same object name in new.FCStd before export (variant files,
                   e.g. the heatsink camera housing). Only the in-memory copy changes.

Conventions (see README.md):
  * GLB vertices are WORLD coordinates of the assembly, in meters, Y-up
    (glTF convention): FreeCAD (x, y, z) mm -> glTF (x, z, -y) / 1000.
  * parts.json values are millimeters; "placement" is the 4x4 global placement
    of the part's local frame (row-major), for information/exploded views.
"""
import json
import os
import re
import struct
import sys
import unicodedata

LINEAR_DEFLECTION_MM = 0.05
ANGULAR_DEFLECTION_RAD = 0.2  # ~11.5 deg, keeps round parts smooth in renders

# Short, readable ids for parts whose body label slug is long. Keys are the
# slug of the linked body's label (text in parentheses removed).
ID_ALIASES = {
    "deckelring_standard": "deckelring",
    "staender_rastung_liegend": "staender",
    "dach_zentriert": "dach",
    "xiao_esp32_s3_sense_mit_kamera": "elektronik",
}

_TRANSLIT = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue"}


def slugify(label: str) -> str:
    """'Kameragehäuse links (liegend)' -> 'kameragehaeuse_links'."""
    text = re.sub(r"\([^)]*\)", " ", label)
    text = "".join(_TRANSLIT.get(c, c) for c in text)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return text


def part_id(label: str) -> str:
    slug = slugify(label)
    return ID_ALIASES.get(slug, slug)


class IdCollisionError(RuntimeError):
    """Two different bodies map to the same part id."""


def group_instances(instances):
    """Group link instances by body and assign ids.

    instances: list of (body_key, body_label, source_file) in assembly order.
    Returns one dict per distinct body, in order of first appearance:
    {"id", "label", "datei", "anzahl", "first"} ("first" = index into instances).
    Raises IdCollisionError if two different bodies get the same id.
    """
    groups, by_key, by_id = [], {}, {}
    for i, (key, label, src) in enumerate(instances):
        if key in by_key:
            by_key[key]["anzahl"] += 1
            continue
        pid = part_id(label)
        if pid in by_id:
            other = by_id[pid]
            raise IdCollisionError(
                "part id %r is produced by two different bodies: %r (%s) and %r (%s); "
                "rename one body or add an entry to ID_ALIASES"
                % (pid, other["label"], other["datei"], label, src))
        group = {"id": pid, "label": label, "datei": src, "anzahl": 1, "first": i}
        groups.append(group)
        by_key[key] = by_id[pid] = group
    return groups


def parse_replace(spec: str) -> dict:
    """'a.FCStd=b.FCStd;c=d' -> {'a.FCStd': 'b.FCStd', 'c': 'd'} (empty -> {})."""
    out = {}
    for item in filter(None, (s.strip() for s in spec.split(";"))):
        old, sep, new = item.partition("=")
        if not sep or not old.strip() or not new.strip():
            raise ValueError("bad EXPORT_REPLACE entry %r (want old.FCStd=new.FCStd)" % item)
        out[old.strip()] = new.strip()
    return out


def write_glb(path: str, name: str, points, facets) -> None:
    """Write a single-mesh GLB (positions float32, indices uint32)."""
    pos = b"".join(struct.pack("<3f", *p) for p in points)
    idx = b"".join(struct.pack("<3I", *f) for f in facets)
    pad = lambda b, fill=b"\x00": b + fill * ((4 - len(b) % 4) % 4)
    pos_p = pad(pos)
    binary = pos_p + pad(idx)
    lo = [min(p[i] for p in points) for i in range(3)]
    hi = [max(p[i] for p in points) for i in range(3)]
    gltf = {
        "asset": {"version": "2.0", "generator": "hivora-docs generators/cad/export_assembly.py"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": name, "mesh": 0}],
        "meshes": [{"name": name, "primitives": [{
            "attributes": {"POSITION": 0}, "indices": 1, "mode": 4, "material": 0}]}],
        "materials": [{"name": name, "pbrMetallicRoughness": {
            "baseColorFactor": [0.8, 0.8, 0.8, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.6}}],
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": len(pos), "target": 34962},
            {"buffer": 0, "byteOffset": len(pos_p), "byteLength": len(idx), "target": 34963},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(points), "type": "VEC3",
             "min": lo, "max": hi},
            {"bufferView": 1, "componentType": 5125, "count": 3 * len(facets), "type": "SCALAR"},
        ],
    }
    js = pad(json.dumps(gltf, separators=(",", ":")).encode("utf-8"), b" ")
    total = 12 + 8 + len(js) + 8 + len(binary)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js)
        f.write(struct.pack("<I4s", len(binary), b"BIN\x00") + binary)


def dump_parts(parts) -> str:
    """JSON with number arrays kept on one line (readable diffs)."""
    text = json.dumps(parts, ensure_ascii=False, indent=2)
    text = re.sub(r"\[\s*(-?[0-9.e+-]+(?:,\s*-?[0-9.e+-]+)*)\s*\]",
                  lambda m: "[" + ", ".join(m.group(1).split()).replace(",,", ",") + "]", text)
    return text + "\n"


def _matrix_rows(placement):
    m = placement.toMatrix()
    rows = [[m.A11, m.A12, m.A13, m.A14], [m.A21, m.A22, m.A23, m.A24],
            [m.A31, m.A32, m.A33, m.A34], [0.0, 0.0, 0.0, 1.0]]
    return [[round(v, 9) + 0.0 for v in r] for r in rows]


def _bbox(bb):
    r = lambda v: round(v, 4) + 0.0  # + 0.0 turns -0.0 into 0.0
    return {"min": [r(bb.XMin), r(bb.YMin), r(bb.ZMin)],
            "max": [r(bb.XMax), r(bb.YMax), r(bb.ZMax)]}


def _group_compound(group):
    """Compound of all shapes below an App::Part, in the part's own frame."""
    import Part
    shapes = []
    for child in group.Group:
        if child.TypeId == "App::Part":
            sub = _group_compound(child)
            if not sub.isNull():
                shapes.append(sub.transformed(child.Placement.toMatrix()))
        elif hasattr(child, "Shape") and not child.Shape.isNull() and child.Shape.Faces:
            shapes.append(child.Shape)
    return Part.makeCompound(shapes) if shapes else Part.Shape()


def _log(msg):
    print("[export] " + msg)
    sys.stdout.flush()


def main():
    import FreeCAD as App
    import MeshPart
    import Part

    cad_root = os.path.realpath(os.environ["EXPORT_CAD_ROOT"])
    assembly_rel = os.environ["EXPORT_ASSEMBLY"]
    outdir = os.environ["EXPORT_OUTDIR"]
    os.makedirs(os.path.join(outdir, "parts"), exist_ok=True)

    doc = App.openDocument(os.path.join(cad_root, assembly_rel))
    doc.recompute()  # in memory only; the document is never saved

    def _src(obj):
        return os.path.relpath(os.path.realpath(obj.Document.FileName), cad_root).replace(os.sep, "/")

    assemblies = [o for o in doc.Objects if o.TypeId == "Assembly::AssemblyObject"]
    if len(assemblies) != 1:
        raise RuntimeError("expected exactly one assembly, found %d" % len(assemblies))
    asm = assemblies[0]
    if asm.InList:
        raise RuntimeError("the assembly must be a top-level object")
    asm_placement = asm.Placement

    links = [o for o in asm.Group if o.TypeId == "App::Link"]
    replace = parse_replace(os.environ.get("EXPORT_REPLACE", ""))
    used = set()
    for link in links:
        target = link.LinkedObject
        if target is None or _src(target) not in replace:
            continue
        old = _src(target)
        new_doc = App.openDocument(os.path.join(cad_root, replace[old]))
        new_doc.recompute()
        new_target = new_doc.getObject(target.Name)
        if new_target is None or new_target.TypeId != target.TypeId:
            raise RuntimeError("replace %s -> %s: no %s named %r in the new file"
                               % (old, replace[old], target.TypeId, target.Name))
        link.LinkedObject = new_target
        used.add(old)
        _log("%s: %s -> %s (%s)" % (link.Name, old, replace[old], new_target.Label))
    unused = set(replace) - used
    if unused:
        raise RuntimeError("EXPORT_REPLACE: no link uses %s" % ", ".join(sorted(unused)))
    if used:
        doc.recompute()
    visible = []
    for link in links:
        if not link.Visibility or link.LinkedObject is None:
            _log("skip hidden/broken link %s" % link.Name)
            continue
        visible.append(link)

    groups = group_instances([
        ((l.LinkedObject.Document.Name, l.LinkedObject.Name), l.LinkedObject.Label, _src(l.LinkedObject))
        for l in visible])

    parts = []
    for group in groups:
        # Same body linked several times: exported once (first instance's
        # placement), "anzahl" carries the count.
        link = visible[group["first"]]
        target = link.LinkedObject
        pid = group["id"]

        # getShape(asm, "<link>.", transform=True) already includes asm.Placement
        placement = asm_placement.multiply(link.Placement)
        world = Part.getShape(asm, link.Name + ".", needSubElement=False, transform=True)
        local = Part.getShape(link, "", needSubElement=False, transform=False)
        if world.isNull() and target.TypeId == "App::Part":
            # STEP imports (the electronics) come as an App::Part whose children
            # are all flagged hidden; export them together as one part.
            local = _group_compound(target)
            world = local.transformed(placement.toMatrix())
            _log("%s: App::Part with hidden children, exported as one compound" % link.Name)
        if world.isNull():
            raise RuntimeError("empty shape for %s" % link.Name)

        # Sanity check: the local shape moved by the placement must equal the world shape.
        # optimalBoundingBox is tight; Shape.BoundBox can be far too large for curved faces
        moved = local.transformed(placement.toMatrix()).optimalBoundingBox(True, False)
        wb = world.optimalBoundingBox(True, False)
        if max(abs(a - b) for a, b in zip(
                (moved.XMin, moved.YMin, moved.ZMin, moved.XMax, moved.YMax, moved.ZMax),
                (wb.XMin, wb.YMin, wb.ZMin, wb.XMax, wb.YMax, wb.ZMax))) > 0.01:
            raise RuntimeError("placement mismatch for %s" % link.Name)

        mesh = MeshPart.meshFromShape(Shape=world, LinearDeflection=LINEAR_DEFLECTION_MM,
                                      AngularDeflection=ANGULAR_DEFLECTION_RAD, Relative=False)
        pts, facets = mesh.Topology
        # FreeCAD Z-up mm -> glTF Y-up m: (x, y, z) -> (x, z, -y) / 1000.
        # Blender's importer maps it back to (x, y, z) Z-up.
        pts_m = [(p.x / 1000.0, p.z / 1000.0, -p.y / 1000.0) for p in pts]
        glb_rel = "parts/%s.glb" % pid
        write_glb(os.path.join(outdir, glb_rel), pid, pts_m, facets)

        src = group["datei"]
        bbw = _bbox(wb)
        parts.append({
            "id": pid,
            "label": target.Label,
            "datei": src,
            "glb": glb_rel,
            "placement": _matrix_rows(placement),
            "bbox_mm": [round(wb.XLength, 3), round(wb.YLength, 3), round(wb.ZLength, 3)],
            "bbox_world_mm": bbw,
            "anzahl": group["anzahl"],
        })
        _log("%-22s z %8.2f .. %8.2f  %6d tris  %s" % (pid, wb.ZMin, wb.ZMax, len(facets), src))

    with open(os.path.join(outdir, "parts.json"), "w", encoding="utf-8") as f:
        f.write(dump_parts(parts))
    for name in list(App.listDocuments()):
        App.closeDocument(name)
    with open(os.path.join(outdir, ".export_ok"), "w") as f:
        f.write("ok\n")


if __name__ == "__main__" or "FreeCAD" in sys.modules:
    try:
        main()
    except Exception:  # freecadcmd swallows exit codes; make the failure visible
        import traceback
        traceback.print_exc()
        sys.stdout.flush()
