# CAD export (FreeCAD → glTF)

First step of the handbook image pipeline: FreeCAD assembly → one GLB per part
+ `parts.json` → Blender renders (`generators/render/`, later) driven by
`montage.yaml`.

## Run

```sh
generators/cad/run_export.sh \
  PartDesign_Neuaufbau/Variante_Rastung_liegend/Hivora_Sense_Assembly_Rast_liegend.FCStd \
  generators/cad/out/sense
```

- `HIVORA_CAD_ROOT` – CAD root, default `../hivora-sense/3D_Files` (next to this repo).
  The assembly path is relative to it.
- `FREECADCMD` – `freecadcmd` binary, default the macOS `FreeCAD.app`, then `PATH`.
  Tested with FreeCAD 1.1.4 (built-in Assembly workbench).

The CAD sources are never opened in place: `run_export.sh` copies the CAD root
(without `*.FCBak`) into a temporary directory and FreeCAD works on that copy,
which is deleted afterwards. Nothing is ever saved.

Output (`out/` is gitignored):

```
out/sense/parts.json
out/sense/parts/<id>.glb
```

Before each run the script deletes its own previous output in `<outdir>`
(`parts.json` and `parts/*.glb`), so renamed or removed parts never leave stale
GLBs behind; other files in `<outdir>` are left alone.

The reference `sense/parts.json` is committed; refresh it by copying a fresh
export over it when the CAD model changes (a test compares the two).

## What is exported

Every visible `App::Link` directly inside the assembly (`Assembly::AssemblyObject`)
becomes one part. Only the linked body's result shape is used, so hidden helper
bodies in the part documents (e.g. `Werkzeug_Kehle` in the stand) never appear.
A linked `App::Part` (the electronics STEP import, whose ~100 children are all
flagged hidden) is exported as one compound part `elektronik`.

Tessellation: `MeshPart.meshFromShape`, linear deflection 0.05 mm,
angular deflection 0.2 rad.

## `parts.json` schema

A JSON list, one object per part, in assembly tree order:

| key | type | meaning |
| --- | --- | --- |
| `id` | str | stable ASCII slug of the linked body's label: text in parentheses dropped, umlauts → ae/oe/ue/ss, lower case, `_` separators; long slugs shortened via `ID_ALIASES` in `export_assembly.py` (e.g. `deckelring_standard` → `deckelring`). If two *different* bodies produce the same id, the export fails with an error naming both labels and files (rename a body or add an alias). |
| `label` | str | label of the linked body in FreeCAD (German, as in the CAD) |
| `datei` | str | source `.FCStd`, relative to `HIVORA_CAD_ROOT` |
| `glb` | str | GLB file, relative to the directory of `parts.json` |
| `placement` | 4×4 float, row-major | global placement of the part's local frame in the assembly (mm), i.e. assembly placement × link placement |
| `bbox_mm` | [x, y, z] | size of the tight world bounding box in mm |
| `bbox_world_mm` | {`min`: [x,y,z], `max`: [x,y,z]} | tight world bounding box in mm |
| `anzahl` | int | how many visible links in the assembly use this body. A body linked several times is exported **once** (GLB and `placement` of its first link in tree order) with `anzahl` = number of links. |

### Coordinate convention (important for rendering)

- **GLB meshes are in WORLD coordinates** (the assembled position), in
  **meters** and **Y-up** as glTF requires: FreeCAD (x, y, z) mm is stored as
  (x, z, -y) / 1000. Blender's glTF importer (default settings) converts this
  back to Z-up, so after importing every GLB the objects sit exactly at their
  FreeCAD coordinates (verified with Blender 5.2: imported bboxes match
  `bbox_world_mm` to < 0.05 mm). Nothing has to be applied.
- `placement` is informational (exploded views, step directions): the mesh does
  **not** need it applied. To get a part's mesh in its local frame, first undo
  the axis swap and units — glTF (gx, gy, gz) m → FreeCAD (x, y, z) =
  (gx, −gz, gy) × 1000 mm (in Blender this swap is already done by the
  importer) — then apply the inverse of `placement`.
- GLBs carry positions and indices only (no normals); use smooth-by-angle
  shading in the renderer. Each GLB has one neutral grey material named after
  the part id; colors are assigned by the renderer.

## Tests

```sh
.venv/bin/pytest generators/cad
```

The tests run the export once per session (≈2 s) and skip with a message when
`freecadcmd` or the CAD sources are missing.

## Assembly order (`<produkt>/montage.yaml`)

`sense/montage.yaml` defines the guide steps (schema in its header comment);
`montage.py` loads and validates it (`load_montage(path, parts) -> list[Step]`,
tested by `tests/test_montage.py`). `richtung` is the explode direction in the
FreeCAD frame (Z up); `bewegt` moves pre-assembled parts as a unit and
`kaufteile` names purchased items (not rendered). Throwaway review previews (Workbench, one PNG per step):

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b -P generators/cad/preview_steps.py -- \
  generators/cad/out/sense generators/cad/sense/montage.yaml generators/cad/out/preview
```
