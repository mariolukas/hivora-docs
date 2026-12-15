"""Look of the assembly-guide renders: colours, light, sizes, camera presets.

Pure data (no Blender imports), shared by `render_plan.py` (pure Python,
tested in the venv) and `render_steps.py` (runs inside Blender).
All lengths in mm, FreeCAD frame (Z up, camera front points to -Y, the stand
sits at +Y).
"""

# --- colours (sRGB hex) ------------------------------------------------------
ACCENT = "#f5930a"        # Hivora accent, docs/_static/hivora-shibuya.css --accent-9
NEUTRAL = "#d9d6cf"       # already mounted parts: light warm grey, matte
BACKGROUND = "#f6f5f1"    # image background (light, matches the docs page)
GUIDE = "#2b2a27"         # movement arrows (bold, near-black)
OUTLINE = "#3a3936"       # Freestyle contour lines
# Lockstoff (Schwarzbier + sweet white wine + raspberry syrup): clear liquid with
# volume absorption, dark reddish brown; thin stream lighter, full cup deeper.
LIQUID = {"tint": "#f3d9cf", "absorption": "#a8401f", "density": 55.0,  # density per m
          "ior": 1.34, "roughness": 0.05}
BOTTLE = "#e4e6e3"        # PET bottle: clear-ish neutral plastic

# Wick (`docht`): a strip cut from a green sponge cloth (owner's photo): mid green,
# soft cellulose, one face with raised diamonds ~3-4 mm on a grid rotated 45 deg.
# Drawn with a bump-only texture (no geometry, Freestyle stays clean).
DOCHT = {"color": "#3c8a45", "roughness": 0.92, "cell_mm": 3.5, "diamond": 0.36,
         "noise_scale": 1800.0, "noise_weight": 0.15, "bump_strength": 1.0,
         "bump_distance_mm": 0.6, "top_shade": 1.12, "groove_shade": 0.8}
# Soft shape for the wick at render time (the CAD stays a straight 10 x 4 x 77.2 mm
# box at x -5..5, y -2..2, z 4.8..82): straight from z 58 up (through the lid slot,
# lid z 62..74, and the 8 mm above it); below it a gentle sag and S-bend of a few
# mm. The cup's inner radius is >= 22.5 mm there, so the strip stays clear of the
# wall. Rounded long edges, smooth thickness/edge variation (no geometry noise that
# would show up as Freestyle lines).
# Wick height (owner): at most 4-5 mm above the lid top (z 74.0) so a hornet sits ON
# the wick while feeding (back clearly visible to the camera) instead of hanging at
# its side. The CAD wick ends at z 82.0 (8 mm); rendered with its top at z 78.5
# (4.5 mm). The hanging part is shortened so the bottom stays at the CAD bottom
# z 4.8 (cup floor) instead of poking through it.
PART_Z_RANGE = {"docht": {"top_z": 78.5, "bottom_z": 4.8}}
SOFT_PARTS = {"docht": {"cuts": 24, "straight_above_z": 58.0, "corner_mm": 1.2,
                        "sag_mm": 3.0, "s_bend_mm": 1.4, "s_bend_waves": 1.5,
                        "lateral_mm": 1.2, "noise_freq": 0.12, "thickness_var": 0.12,
                        "edge_var": 0.35}}
# As the moving part (step 3) the wick keeps the accent (convention), with the same
# texture but less colour contrast so it stays clearly orange.
DOCHT_ACCENT = {"top_shade": 1.04, "groove_shade": 0.94, "bump_strength": 0.45}
# Parts with their own look instead of neutral grey / accent: material keys used
# when the part is mounted (neutral) and when it is the moving part (highlight).
# The cup is a purchased clear plastic cup: clear-ish, slightly frosted plastic so
# the wick and the bait show through the wall. As the moving part transparent orange
# plastic: a pale orange base with high transmission (light passes both walls, so
# the tint adds up to a clean accent orange instead of brown) and a faint glow;
# chosen from variants on step 2/4 (owner: clearly transparent, clearly orange).
CLEAR_CUP = {"color": "#f7fafb", "roughness": 0.1, "transmission": 0.95, "ior": 1.49,
             "accent_roughness": 0.05, "accent_transmission": 0.98,
             "accent_color": "#ffd08a", "accent_emission": 0.04}
PART_LOOKS = {"docht": {"mounted": "docht", "highlight": "docht_accent"},
              "becher": {"mounted": "becher_clear", "highlight": "becher_accent"}}

BLACK_PLASTIC = {"color": "#262624", "roughness": 0.55}

# black anodised aluminium (mounted heatsink stand-in): dark, slightly metallic
ANODISED = {"color": "#2b2a27", "roughness": 0.4, "metallic": 0.5}

ROUGHNESS_NEUTRAL = 0.65
ROUGHNESS_ACCENT = 0.5

# --- light (Cycles) ------------------------------------------------------------
# Key light: a soft sun from the upper front left; the world gives an even fill.
SUN_DIRECTION = (-0.3, -0.35, -1.0)    # direction the light travels
SUN_STRENGTH = 1.7
SUN_ANGLE_DEG = 18.0                   # larger = softer shadow edge
WORLD_FILL = 0.55                      # uniform environment light (not seen by camera)
SHADOW_CATCHER = True                  # soft contact shadow on an invisible floor

# --- Freestyle outlines ------------------------------------------------------------
OUTLINE_PX_AT_1600 = 1.6               # line thickness at 1600 px image width
CREASE_ANGLE_DEG = 120.0

# --- output ----------------------------------------------------------------------
# (width, height) at final quality; --preview halves, --width overrides
SIZES = {
    "schritt": (1600, 1200),
    "explosion": (1200, 1600),
    "titelbild": (1600, 1200),
    "produktbild": (1200, 1200),
    "led": (1600, 1200),
    "teil": (800, 800),
}
WEBP_QUALITY = 90
FINAL = {"samples": 64, "width": 1600}
PREVIEW = {"samples": 16, "width": 800}

# --- camera ------------------------------------------------------------------------
# A view is (azimuth, elevation) in degrees. Azimuth 0 = camera in front (-Y),
# positive turns the camera towards +X (the viewer's right). Orthographic camera,
# framed automatically on the bounding box of the shown parts.
# Each preset family lists candidates; the renderer picks the first candidate
# that shows the highlighted parts (nearly) best (mean ray-cast visibility of
# their vertices), so a part hidden behind another one gets a better angle.
KAMERA_PRESETS = {
    "front_iso": [(35, 28), (-35, 28), (20, 20), (55, 30), (35, 45)],
    "side": [(80, 18), (100, 18), (60, 15), (80, 5)],
    "top": [(25, 65), (-25, 65), (25, 80)],
}
FRAME_MARGIN = 1.12                    # 1.0 = parts touch the image border

# Per-step tweaks, verified by looking at the renders:
#   view  (az, el) fixed view instead of the preset search
#   focus ids (parts or stand-ins) to frame on instead of all shown parts
#   explode_mm  fixed explode distance
#   active  subset of neu/bewegt that moves (the rest of them is shown neutral, in place)
#   highlight  ids drawn in the accent instead of the moving parts
#   seat  ids the arrow may end at (default: every shown, not moving part)
#   guide_axis  part id: guide runs through its centre down to its top
#               (instead of the camera-facing edge of the moving part)
#   guide_xy  (x, y) mm: guide at this fixed spot, from the moving part to the
#             first part it meets (e.g. straight into a groove)
_CUP_TURN = {"highlight": ["becher"], "explode_mm": 40.0, "seat": ["becherdeckel"]}
STEP_OVERRIDES = {
    # Wick: the lid is in the hand (neutral), only the wick moves (from below).
    # Seen from slightly below, so the slot on the underside and the arrow beside
    # the wick (pointing up to the lid) are not hidden by the lid.
    3: {"active": ["docht"], "explode_mm": 50.0, "guide_xy": (10.0, 0.0), "view": (35, -18)},
    # Cup (in the foot) is turned into the held lid: the cup is the highlighted
    # part; foot + cup are drawn 40 mm low, the wick already hangs into the cup.
    4: dict(_CUP_TURN),
    # Cable tie: from straight behind, so the strap shows going into the holder
    # opening on one side and coming out on the other.
    6: {"view": (180, 12)},
    # Heatsink: from above the front right so the square opening in the lid of the
    # closed housing shows; frame on the housing and the heatsink.
    10: {"focus": ["kameragehaeuse_links", "kameragehaeuse_rechts", "kuehlkoerper"], "view": (30, 38)},
    # Antenna into the clip: from the front left and above, so the clip on the
    # front face of the right half (x -7.5 .. -1) and its slot read; close-up.
    11: {"focus": ["kameragehaeuse_links", "kameragehaeuse_rechts", "antenne"], "view": (-35, 16)},
    # Camera housing straight above the dovetail groove of the stand
    # (groove at x 0, y 8.4..8.8, top z 137.9); side view shows the gap.
    13: {"guide_xy": (0.0, 8.6), "view": (70, 12)},
    # USB-C: close-up of the camera back: upper oval port = USB-C, the flat slot
    # below it is the SD card.
    14: {"focus": ["kameragehaeuse_rechts", "kameragehaeuse_links", "usb_c_kabel"],
         "view": (118, 16)},
    # Roof: lift it well clear of the camera, look from lower, and point the
    # guide at the fork of the stand it clips onto.
    15: {"view": (30, 12), "explode_mm": 45.0, "guide_axis": "staender"},
    # The dome hides the camera housing from above: look from slightly below
    # the roof rim so the housing under it stays visible.
    16: {"view": (-20, -15)},
    17: dict(_CUP_TURN),
    # Bait: look into the cup from above the front; the bottle comes in from the
    # upper left and is cut off by the frame (only the neck counts for framing).
    18: {"view": (30, 50), "focus": ["standfuss", "becher", "lockstoff"]},
    19: dict(_CUP_TURN),
}

# --- explode distance -----------------------------------------------------------------
# New/moved parts are drawn offset along `richtung` by
#   (overlap with the already shown parts along richtung) + gap,
# gap = clamp(GAP_FACTOR * extent of the moving parts along richtung).
GAP_FACTOR = 0.3
GAP_MIN_MM = 12.0
GAP_MAX_MM = 35.0
STANDIN_EXPLODE_MM = 10.0              # purchased item that is the step's only content

# --- arrows ------------------------------------------------------------------------------
# Flat 2D arrows as in classic assembly instructions (arrows2d.py): uniform colour
# (GUIDE, or ACCENT for a marker arrow), no shading or shadow, drawn on top of the
# parts, constant size on screen. Sizes in px at 1600 px image width.
ARROW_2D = {"shaft_px": 14.0, "head_width_px": 44.0, "head_length_px": 46.0,
            "halo_px": 4.0,           # thin outline in the background colour (dark areas)
            "toward_camera_m": 0.5}   # moved this far towards the camera: drawn on top
# Rotation arrow (bewegung: drehen): the CUP is turned (the lid is held). Arc around
# the cup just below its rim, on the camera side. Convention, seen from ABOVE: the
# cup turns clockwise to come off (= counter-clockwise seen from below, from its
# bottom, as the user holds it) and counter-clockwise to go back in (right-hand thread).
ROTATION = {"part": "becher", "below_top_mm": 10.0, "clearance_mm": 9.0,
            "unscrew_ccw_from_above": False}
ROTATION_SPAN_DEG = 150.0

# --- whole-product views ---------------------------------------------------------------
TITELBILD = {"view": (-20, -15), "highlight": []}
# Free-standing product shot for the docs overview image (generators/cloud/overview):
# from the upper front left, roof and camera housing in the accent, transparent
# background so it can be layered over the screenshots.
PRODUKTBILD = {"view": (-35, 20),
               "highlight": ["dach", "kameragehaeuse_links", "kameragehaeuse_rechts"],
               # no bait: seen through the clear cup on the transparent background
               # the refracted liquid only makes dark blotches
               "standins_exclude": ["lockstoff"]}
TRANSPARENT_KINDS = {"produktbild"}
# Last image of the assembly guide (montage.md): the assembled product, all neutral,
# cup still empty. The bait is filled in later, after the software setup (lockstoff.md).
FERTIG_LEER = {"view": (-25, 10), "highlight": [], "standins_exclude": ["lockstoff"]}
# Print plate render (render_druckplatte.py): all parts in the neutral colour on a dark
# square bed (Bambu Lab A1 mini, 180 x 180 mm), seen from the front at a steep angle.
DRUCKPLATTE = {"bed_mm": 180.0, "thickness_mm": 4.0, "corner_mm": 6.0,
               "bed_color": "#4a4945", "bed_roughness": 0.8,
               "view": (-25, 50), "size": (1600, 1200), "margin": 1.06}
# Where the board LEDs can be seen: the three LED light slits in the outer side
# walls of both housing halves (pockets L_LEDSchlitz / R_LEDSchlitz, behind them
# the wall is thinned from the inside, L_LEDi / R_LEDi). Measured in
# Kameragehaeuse_Rast_liegend_Kuehl, local frame: left half x = 11.02, right half
# x = -10.96, y -1 .. 3.7, z 11.9 .. 14.9; the housing sits at (0, -0.5, 130.5),
# so in the assembly: y -1.5 .. 3.2, z 142.4 .. 145.4. Shown on the +x side (left
# half), close-up from below the roof rim; a short accent arrow points at the slits.
LED_FENSTER = {
    "shown": ["staender", "kameragehaeuse_rechts", "elektronik", "kameragehaeuse_links", "dach"],
    "standins": ["kuehlkoerper"],
    "focus": ["kameragehaeuse_links", "kameragehaeuse_rechts"],
    "frame_margin": 1.9,                   # wider than FRAME_MARGIN: roof rim and stand in view
    "view": (65, -22),
    "slits": {"x": 11.02, "y": (-1.5, 3.2), "z": (142.4, 145.4)},
    # arrow from the front below up to the slit centre, 1.5 mm off the wall (mm)
    "arrow": [(13.5, -20.0, 132.0), (12.5, -1.0, 143.9)],
}    # rendered with alpha (film_transparent)
EXPLOSION = {
    "view": (-35, 22),
    "exclude": ["docht"],   # Mario: explosion drawing without the wick
    # offset of every part from its mounted position (mm)
    # purchased stand-ins drawn in the explosion, offset like the parts (mm):
    # the heatsink floats above the electronics
    "standin_offsets": {"kuehlkoerper": (0, -38, 90)},  # antenna left out: it hid the electronics
    "offsets": {
        "standfuss": (0, 0, 0),
        "becher": (0, 0, 28),
        "becherdeckel": (0, 0, 46),
        "deckelring": (0, 0, 62),
        "staender": (0, 10, 82),
        "kameragehaeuse_rechts": (-24, -38, 82),
        "elektronik": (0, -38, 82),
        "kameragehaeuse_links": (24, -38, 82),
        "dach": (0, 0, 118),
    },
}
TEIL = {"family": "front_iso"}

# --- purchased-part stand-ins ---------------------------------------------------------
# Not in the CAD model; simple procedural shapes in the renderer. Placement
# assumptions (mm, mounted position) are taken from the CAD geometry:
#   USB-C: the receptacle of the XIAO (elektronik) is the oval at the UPPER back:
#     x -4.43..4.51, z 142.17..145.38, front at y 5.53; the flat slot below it
#     (z 138.1..139.8, y 7.1) is the SD card. The plug body rests on the housing
#     back (y = 8.6); the cable runs back through the U-notch on top of the stand
#     (notch floor z = 140.3, y 28.7..36.6), then down behind the stand (y = 46)
#     and away along the floor.
#   Kabelbinder: band around the outside of the Deckelring (outer radius 34.0,
#     ring z 65..75) at z 68.4..72.0, below the three eyelets (z 73..75). At the
#     back the ring wall is open between the wall (r 31) and the dovetail block of
#     the holder (y 34.3, |x| < ~6): the band runs through that opening at r 31.6.
#     Lock head at azimuth -50 deg (front right).
#   Kuehlkoerper: the 10 x 10 mm heatsink that comes with the XIAO ESP32-S3 Sense,
#     self-adhesive, glued through the opening in the lid of the closed _Kuehl
#     housing onto the XIAO board. Opening (Kameragehaeuse_Rast_liegend_Kuehl, both
#     halves, measured in the assembly): x -5.27..5.33, y -10.50..-0.10 (10.6 x 10.4),
#     lid z 147.13..148.73. Board top under it: z 146.63 (flat, no parts above it).
#     Centre of the 10 x 10 footprint = centre of the opening (0.03, -5.30).
#     Shape and proportions from the owner's photo of the heatsinks actually used
#     (generic 10 x 10 mm aluminium, black anodised): solid base, on top a pin grid
#     of three fins split by one cross groove (3 x 2 pins); height about the width,
#     so ~10 mm (approximate, no spec). Top then at z 156.63; the roof inner
#     surface above the opening is at z >= 166.49, so it stays clear of the roof.
#   Antenne: the flat FPC Wi-Fi antenna of the XIAO kit, pressed into the clip on
#     the front face of the right half like a sheet of paper (owner): standing in
#     the clip slot, long side horizontal, short side vertical. Clip measured in
#     Kameragehaeuse_Rast_liegend_Kuehl (assembly frame): slot 0.8 mm at y -20.15 ..
#     -19.35 between the spring tongue (front) and the front wall, x -7.52 .. -1,
#     floor z 138.5, open at the top (z ~147.5). The cable leaves the housing through
#     the front opening ("Fenster vorne") at x 3.21 .. 6.31, z 142.27 .. 144.1.
#     Patch size ~38 x 10.5 mm is an estimate from the parts photo (board = 21 mm),
#     its position along x (centred on the housing front) an assumption.
#   Lockstoff: self-mixed bait (1:1:1 Schwarzbier, sweet white wine, raspberry
#     syrup), not a product. Liquid in the cup (inner radius 23.0 at z 5 .. 26.8
#     at z 48), a plain PET bottle pouring from the upper left, one smooth tapering
#     stream with ripple rings at the surface (no outlines).
STANDINS = {
    "usb_c_kabel": {
        "kaufteil": "USB-C-Kabel",
        "anchor": "elektronik",
        "mount_point": (0.04, 8.6, 143.78),    # plug body touches the housing back here
        "plug_body": (12.2, 13.0, 6.8),        # x, length along +y, z
        "tongue": (8.4, 4.0, 2.6),             # metal tongue, sticks out of the body (-y)
        "insert_mm": 4.0,                      # = tongue length; explode guide ends at the port
        "cable_radius": 1.8,
        # cable centre line after the plug body (mounted position, mm); the last
        # point is followed by a drop to the floor and a run along it (+y).
        "explode_mm": 8.0,                     # plug pulled back; clears the stand's fork
        "path": [(0.04, 21.6, 143.78), (0.04, 27.5, 142.8), (0.04, 33.0, 142.2),
                 (0.04, 39.0, 142.2), (0.04, 45.0, 138.0), (0.04, 46.0, 125.0)],
        "path_frame_points": 4,                # first N path points count for framing
        "floor_run_mm": 30.0,
    },
    "kabelbinder": {
        "kaufteil": "Kabelbinder",
        "anchor": "deckelring",
        "radius_in": 34.05,
        "thickness": 1.15,
        "z": (68.4, 72.0),
        "head_azimuth_deg": -50.0,
        # band shown in place; at the back it dips through the holder opening
        "back_opening": {"azimuth_deg": 90.0, "radius_in": 31.6, "flat_deg": 9.0, "ramp_deg": 16.0},
        # threading arrow along the band, outside it, into the opening (+x side)
        "guide": [(27.6, 27.6, 70.2), (6.83, 35.14, 70.2)],
        "head": (6.0, 4.6, 7.0),               # tangential, radial, z
        "tail_mm": 10.0,
    },
    "kuehlkoerper": {
        "kaufteil": "Kühlkörper",
        "anchor": "elektronik",
        "center_xy": (0.03, -5.30),
        "base_z": 146.63,                      # XIAO board top
        "size": (10.0, 10.0),
        "height": 10.0,                        # approximate (owner's photo: about as tall as wide)
        "base_mm": 3.0,                        # solid base under the pins
        "fins": 3,                             # fins run along y ...
        "fin_mm": 2.2,
        "cross_grooves": 1,                    # ... cut by one groove across them: 3 x 2 pins
        "groove_mm": 1.8,
        "mounted_material": "anodised",        # mounted: dark like the real part
        "mount_point": (0.03, -5.30, 148.73),  # opening centre at the lid top
        "insert_mm": 2.1,                      # lid top - board top: guide ends in the opening
        "explode_mm": 18.0,
    },
    "antenne": {
        "kaufteil": "WLAN-Antenne",
        "anchor": "kameragehaeuse_rechts",
        "patch_x": (-18.97, 19.03),            # ~38 mm long, centred on the housing front
        "patch_z": (138.5, 149.0),             # ~10.5 mm high, standing on the clip floor
        "patch_y": -19.75,                     # centre of the 0.8 mm clip slot
        "patch_thickness": 0.3,
        "window": (4.76, -19.35, 143.19),      # cable opening, centre on the outer wall
        "cable_radius": 0.4,
        "mounted_material": "black_plastic",   # black FPC antenna
        "mount_point": (-4.26, -19.75, 147.5),  # slot top, middle of the clip
        "insert_mm": 9.0,                      # slot top - slot floor
        "explode_mm": 16.0,
    },
    "lockstoff": {
        "material": "Lockstoff",
        "anchor": "becher",
        "static": True,                        # no explode, no arrow (the stream shows it)
        # liquid body: (z, radius) mm, 0.4 mm inside the measured inner wall of the cup
        # (23.0 @ z 10, 23.6 @ 20, 24.7 @ 30, 26.8 @ 48), so it never cuts the wall
        "liquid": {"profile": [(5.0, 22.5), (10.0, 22.6), (20.0, 23.2), (30.0, 24.3),
                               (40.0, 25.5), (48.0, 26.4)]},
        "bottle_mouth": (-12.0, 0.0, 100.0),
        "bottle_dir": (-0.82, 0.0, 0.57),      # from the mouth into the bottle (tilted 35 deg)
        "bottle_radius": 32.0,
        "body_mm": 150.0,
        "shoulder_mm": 30.0,
        "neck_radius": 13.0,
        "neck_mm": 16.0,
        "stream": [(-10.0, 0.0, 97.0), (-2.5, 0.0, 48.6)],  # spout .. surface (mm)
        "stream_points": 9,
        "stream_wobble_mm": 0.35,
        "stream_radius": 2.8,
        "stream_taper": (1.2, 0.5),            # radius factor at the spout .. at the surface
        "ripples": [(4.2, 0.5), (8.5, 0.3)],  # (ring radius, tube radius) mm
        "meniscus_mm": (0.6, 1.2),             # rise at the wall, width
        # small area light above the cup so the liquid colour reads (filling step only)
        "cup_light": {"at": (0.0, -10.0, 170.0), "size_mm": 90.0, "watts": 0.12},
    },
}
