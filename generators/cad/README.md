# CAD export (FreeCAD → glTF)

First step of the handbook image pipeline: FreeCAD assembly → one GLB per part
+ `parts.json` → Blender renders (`render_steps.py`, see below) driven by
`montage.yaml`.

## Run

```sh
P=PartDesign_Neuaufbau/Variante_Rastung_liegend
generators/cad/run_export.sh \
  --replace $P/Einzelteile/Kameragehaeuse_Rast_liegend.FCStd=$P/Einzelteile/Kameragehaeuse_Rast_liegend_Kuehl.FCStd \
  $P/Hivora_Sense_Assembly_Rast_liegend.FCStd \
  generators/cad/out/sense
```

- `--replace OLD=NEW` (repeatable, paths relative to the CAD root): relinks every
  assembly link to a body in `OLD` to the body with the same object name in `NEW`,
  on the temporary copy only. The handbook uses the heatsink camera housing
  (`_Kuehl`, opening in the lid for one 10 × 10 mm heatsink) as the standard, while
  the assembly file still links the plain housing; the command above is the
  reference export (the tests use it too). The export fails if no link uses `OLD`.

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
`kaufteile` names purchased items and `material` self-made materials (both drawn
as simple stand-ins by the renderer); `bewegung` (`stecken`/`schieben`/`drehen`)
picks the arrow style (omitted: part is just put down, no arrow) and
`abnehmen: true` marks a step that takes parts off (arrows reversed). Throwaway review previews (Workbench, one PNG per step):

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b -P generators/cad/preview_steps.py -- \
  generators/cad/out/sense generators/cad/sense/montage.yaml generators/cad/out/preview
```

## Renders (Blender → `docs/_assets/sense/de/montage/`)

```sh
generators/cad/run_render.sh generators/cad/out/sense/parts.json \
  generators/cad/sense/montage.yaml docs/_assets/sense/de            # final: Cycles 1600 px, 64 samples
generators/cad/run_render.sh … --preview                             # 800 px, 16 samples
generators/cad/run_render.sh … --only titelbild,schritt-07,teile/dach  # subset
```

- `BLENDER` – Blender binary, default the macOS `Blender.app`, then `PATH` (tested with 5.2).
- Output: `montage/titelbild.webp`, `montage/produktbild.webp` (transparent,
  input of `generators/cloud/overview`), `montage/explosion.webp`,
  `montage/led-fenster.webp` (LED light slits, `style.LED_FENSTER`),
  `montage/schritt-<nr:02d>.webp`, `montage/teile/<id>.webp`. A full run (no
  `--only`) deletes images in those places that are no longer produced.
- `render_plan.py` (pure Python, tested) decides per image what is shown,
  highlighted (Hivora accent = `neu` ∪ `bewegt`) and offset along `richtung`;
  `style.py` holds colours, light, sizes, camera presets and per-step overrides;
  `render_steps.py` runs inside Blender.
- Purchased items (`kaufteile`) that are not in the CAD (USB-C cable, cable tie,
  heatsink) are drawn as simple procedural stand-ins; their placement is
  documented in `style.STANDINS`.
- Errors (unknown part id in `montage.yaml`, missing GLB) go to stderr with the
  id, exit code 1. Tests render everything once at 160 px (`tests/test_render.py`).
