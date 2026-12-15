# CAD renderings (Hivora Sense assembly)

The assembly guide images come from the FreeCAD model in `../hivora-sense/3D_Files`
(read-only). The pipeline lives in `generators/cad/` and has two stages:
FreeCAD export to GLB, then Blender renders. The renders are written to
`docs/_assets/sense/de/montage/`. The images contain no text, so there is only a
`de` folder and the EN build falls back to it.

## Source and pipeline

1. **Export** (FreeCAD 1.1, built-in Assembly). `run_export.sh` copies the CAD
   root to a temp dir, then writes one GLB per part plus `parts.json` (world
   coordinates, meters, Y-up).

   ```sh
   P=PartDesign_Neuaufbau/Variante_Rastung_liegend
   generators/cad/run_export.sh \
     --replace $P/Einzelteile/Kameragehaeuse_Rast_liegend.FCStd=$P/Einzelteile/Kameragehaeuse_Rast_liegend_Kuehl.FCStd \
     $P/Hivora_Sense_Assembly_Rast_liegend.FCStd \
     generators/cad/out/sense
   ```

   - The `_Kuehl` camera housing (opening in the lid for one 10 × 10 mm
     heatsink) is the standard. The assembly still links the plain housing, so
     `--replace` relinks it on the temp copy. Always export with this command.

   - `generators/cad/out/` is gitignored.
   - When the model changes, copy the new `out/sense/parts.json` over the
     committed `generators/cad/sense/parts.json`. A test compares the two.

2. **Render** (Blender 5.2, Cycles + Freestyle). `run_render.sh` runs
   `render_steps.py`:

   ```sh
   generators/cad/run_render.sh generators/cad/out/sense/parts.json \
     generators/cad/sense/montage.yaml docs/_assets/sense/de              # final, ~6 min
   generators/cad/run_render.sh … /tmp/x --preview                       # 800 px, 16 samples
   generators/cad/run_render.sh … /tmp/x --only titelbild,schritt-07,teile/dach
   ```

   - Final quality: 1600 px wide, 64 samples, OIDN denoise, WebP q90. The GPU
     (Metal) is used when available.
   - Env `BLENDER` overrides the binary (default `/Applications/Blender.app`).
   - A full run deletes `montage/*.webp` and `montage/teile/*.webp` files that
     are no longer produced.
   - If a part id in `montage.yaml` is unknown, or a GLB is missing, the run
     prints an error naming the id and exits with code 1.

Outputs, with deterministic names:

| File | Content |
|---|---|
| `montage/schritt-<nr:02d>.webp` | one per step, 1600x1200 |
| `montage/titelbild.webp` | assembled product, all neutral, 1600x1200 |
| `montage/produktbild.webp` | assembled product, roof + camera housing in the accent, transparent, 1200x1200 (input of the start-page overview) |
| `montage/fertig-leer.webp` | assembled product, all neutral, empty cup (no bait), 1600x1200 (`style.FERTIG_LEER`, last image of `montage.md`) |
| `montage/explosion.webp` | exploded view without the wick, 1200x1600 |
| `montage/led-fenster.webp` | close-up from below the roof: accent arrow at the LED light slits on the side of the camera housing, 1600x1200 (`style.LED_FENSTER`, used in `fehlersuche.md`) |
| `montage/teile/<id>.webp` | one per CAD part, neutral, 800x800 |

Pages reference the images language-neutrally as
`/_assets/sense/montage/<name>.webp`; `hivora_assets` resolves subfolders to
`/_assets/sense/<lang>/montage/<name>.webp` and falls back to `de`.

## Assembly sequence (montage.yaml)

`generators/cad/sense/montage.yaml` is approved by Mario (19 steps). The schema
is in its header comment. `montage.py` validates it and `tests/test_montage.py`
covers it. Fields per step:

- `neu`: parts mounted in this step. Each part is `neu` exactly once.
- `sichtbar`: parts already mounted and shown neutral.
- `bewegt`: a pre-assembled unit that moves in this step.
- `kaufteile`: purchased items, drawn as stand-ins. These are the USB-C cable,
  the cable tie and the heatsink.
- `material`: self-made materials. Lockstoff is mixed by the user after its own
  guide.
- `richtung`: the explode direction, in the FreeCAD frame (Z up, the stand at +Y).
- `bewegung`: `stecken`, `schieben` or `drehen` (arrow style). Leave it out for
  parts that are only put down; those steps get no arrow.
- `abnehmen: true`: the step takes parts off. The arrows point away from the seat.
- `kamera`: `front_iso`, `top`, `side` or `detail_<id>`.
- `titel`, `hinweis`: German page text. Task 10 builds the pages from them.

Order:

1. foot
2. cup into the foot
3. wick through the lid slot (lid in the hand)
4. turn the cup into the lid
5. Deckelring
6. cable tie through the rear opening of the ring holder
7. right housing half
8. electronics
9. close the housing
10. glue the heatsink through the lid opening onto the XIAO board
11. press the flat antenna into the clip on the front face
12. stand
13. camera into the stand's groove
14. USB-C into the upper oval port (the flat slot below it is the SD card)
15. roof
16. stand into the Deckelring
17. turn the cup out of the lid
18. fill the Lockstoff
19. turn the cup back in

## Rendering style

All values are in `generators/cad/style.py`.

- Colours:
  - Background `#f6f5f1`.
  - Mounted parts warm grey `#d9d6cf`, matte.
  - New or moving parts in the Hivora accent `#f5930a`.
  - Thin dark Freestyle outlines.
  - Soft sun plus fill light, and a shadow catcher floor.
  - Orthographic camera.
  - No text in the images.
- Arrows are flat 2D shapes as in classic assembly instructions
  (`arrows2d.py`, sizes in `style.ARROW_2D`): uniform near-black (`#2b2a27`,
  accent for marker arrows), no shading or shadow, a thin halo in the background
  colour, drawn on top of the parts with a constant size on screen. Where the
  arrow starts behind the moving part, it starts where it comes out from
  behind it. The shape depends on the step:
  - `stecken`/`schieben`: a straight arrow from the camera-facing edge of the
    offset part to its seat.
  - `drehen`: an extra flat arc around the CUP (with a triangular head). The cup is the part that turns; the
    lid is held. Seen from above, the cup turns clockwise to come off and
    counter-clockwise to go back in (right-hand thread). The hinweis states the
    direction "von unten gesehen".
- `render_plan.py` is pure Python and unit tested. It decides, per image, which
  parts are shown and highlighted, the explode offset (overlap with the mounted
  parts plus a gap), the arrows and the stand-ins.
- `STEP_OVERRIDES` in `style.py` holds tweaks per step number that were checked
  by looking at the renders: `view`, `focus`, `explode_mm`, `active`,
  `highlight`, `seat`, `guide_axis`, `guide_xy`. When steps are renumbered,
  renumber the overrides too.
- Stand-ins (`style.STANDINS`) carry their placement assumptions in comments:
  - USB-C plug and cable. Port centre (0.04, 5.5, 143.8) mm; the cable runs
    through the fork of the stand.
  - Wi-Fi antenna: flat black patch (~38 x 10.5 mm, estimated from the parts
    photo) standing in the clip slot on the front face, cable from the front
    opening. Not drawn before step 11 and not in the explosion.
  - Cable tie around the ring. It runs through the opening between the ring
    wall and the holder at the back.
  - Heatsink: a 10 × 10 mm finned block on the XIAO board top (z 146.63),
    centred in the lid opening of the `_Kuehl` housing (0.03, -5.30). The
    5 mm height and the fins are illustrative. It is also drawn above the
    electronics in the explosion (`EXPLOSION["standin_offsets"]`).
  - Lockstoff (1:1:1 Schwarzbier, sweet white wine, raspberry syrup). Liquid
    in the cup, following the measured inner wall, with a meniscus. In step 16
    there is also a plain, translucent PET bottle and a stream.
  - The liquid material (`style.LIQUID`): Principled with transmission 1,
    IOR 1.34, roughness 0.05, plus Volume Absorption (dark reddish brown,
    density 55 per m). The thin stream looks lighter and the full cup deeper.
  - The stream is one bezier curve with bevel, taper and a slight wobble, with
    ripple rings at the surface.
  - Liquid objects are in the `helpers` collection, so they get no Freestyle
    outlines.
  - In the filling step, a small area light above the cup makes the colour
    read.

## Render style rules (owner decisions)

Binding for every re-render. Change them only on Mario's request.

- Arrows are flat 2D shapes with a thin light halo, drawn on top of the parts.
  A rotation arc means: the cup turns, the lid is held.
- No arrow where nothing moves (parts that are only put down get none).
- Accent orange marks the new or moving part. Mounted parts are neutral grey,
  except parts drawn in their real colour (wick, heatsink, cup).
- The cup is clear, transparent plastic; as the moving part translucent orange.
- The wick is a green sponge-cloth strip, soft and floppy. It sticks out at most
  4-5 mm above the lid, so a hornet sits on top of it with its back visible to
  the camera. It is pushed through the lid before the lid ring is mounted.
- The bait is filled at the very end (cup turned out of the lid and back in).
- The heatsink is a black 10 x 10 mm pin heatsink, glued on after the housing is
  closed, through the lid opening; peel off the protective film first. The
  `_Kuehl` housing is the standard.
- Lockstoff is a self-mixed liquid poured from a plain PET bottle (only the spout
  end is in the picture), never shown as a purchased part.
- The flat Wi-Fi antenna is pressed into the clip on the front face of the right
  housing half like a sheet of paper, after the housing is closed: long side
  horizontal, short side vertical; its cable leaves the housing through the
  opening next to the clip. Drawn black when mounted.
- The cable tie runs through the opening at the back of the ring holder.
- USB-C goes into the upper port, not into the flat SD slot below it.
- The exploded view has no wick.
- Preparing the camera electronics stays with photos, not renders.
- Look at every changed image before committing.

## Re-rendering and publishing

1. Re-export, and refresh `sense/parts.json` if the model changed.
2. Edit `montage.yaml` / `style.py`.
3. Run `.venv/bin/pytest generators/cad`. The Blender tests render everything at
   160 px and take ~2.5 min.
4. Check the sequence with `--preview` into `generators/cad/out/preview/`. Open
   `index.html` / `REVIEW.md` there; they are regenerated by hand from
   `montage.yaml` for Mario's review.
5. Render the final set into `docs/_assets/sense/de` and look at every image.
6. Commit the WebP files together with the code change.

## Print plate image (3d-druck.md)

`generators/cad/render_druckplatte.py` renders a Bambu Studio `.3mf` print plate in the
assembly-image look (neutral parts on a dark 180 × 180 mm bed, settings in
`style.DRUCKPLATTE`). Re-render whenever the plate changes:

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 \
      -P generators/cad/render_druckplatte.py -- \
      <hivora-sense>/3D_Files/PartDesign_Neuaufbau/Variante_Rastung_liegend/Druckdateien/Hivora_Sense_Druckplatte_A1mini.3mf \
      docs/_assets/sense/de/3d-druck/druckplatte.webp
