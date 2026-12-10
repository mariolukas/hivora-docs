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
#   guide_axis  part id: guide runs through its centre down to its top
#               (instead of the camera-facing edge of the moving part)
STEP_OVERRIDES = {
    # USB-C: frame on the camera head and the plug, not on the whole stand.
    11: {"focus": ["kameragehaeuse_rechts", "kameragehaeuse_links", "elektronik",
                   "usb_c_kabel"], "view": (125, 22)},
    # Roof: lift it well clear of the camera, look from lower, and point the
    # guide at the fork of the stand it clips onto.
    12: {"view": (30, 12), "explode_mm": 45.0, "guide_axis": "staender"},
    # Lower the lid unit only partly: the wick then already dips into the cup.
    17: {"explode_mm": 40.0},
    # Bait: look into the cup from above the front so liquid, bottle and arrow show.
    16: {"view": (30, 50)},
    # The dome hides the camera housing from above: look from slightly below
    # the roof rim so the housing under it stays visible.
    13: {"view": (-20, -15)},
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
# Straight arrow: solid shaft + cone head from the offset part to its seat.
# Sizes are fractions of the diagonal of the shown parts' bounding box.
ARROW_SHAFT = 0.0065                   # shaft radius
ARROW_HEAD_RADIUS = 0.022
ARROW_HEAD_LENGTH = 0.06
# Rotation arrow (bewegung: drehen): arc around the screw axis of the first part in
# SCREW_PARTS that moves, just below its offset position, facing the camera.
SCREW_PARTS = ["becherdeckel"]
ROTATION_BELOW_MM = 4.0
ROTATION_CLEARANCE_MM = 9.0            # arc radius = part half width + this
ROTATION_SPAN_DEG = 150.0

# --- whole-product views ---------------------------------------------------------------
TITELBILD = {"view": (-20, -15), "highlight": []}
EXPLOSION = {
    "view": (-35, 22),
    # offset of every part from its mounted position (mm)
    "offsets": {
        "standfuss": (0, 0, 0),
        "becher": (0, 0, 28),
        "docht": (-42, 0, 22),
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
#   USB-C: port centre on the back of the XIAO (elektronik, y = 7.1,
#     z 138.1..139.8, x -5.2..5.9); the plug body rests on the housing back
#     (y = 8.6); the cable runs back through the U-notch at the top of the stand
#     (notch floor z = 140.3, y 28.7..36.6), then down behind the stand (y = 46)
#     and away along the floor.
#   Kabelbinder: band around the outside of the Deckelring (outer radius 34.0,
#     ring z 65..75) at z 68.4..72.0, below the three eyelets (z 73..75);
#     lock head at azimuth -50 deg (front right).
STANDINS = {
    "usb_c_kabel": {
        "kaufteil": "USB-C-Kabel",
        "anchor": "elektronik",
        "mount_point": (0.35, 8.6, 138.96),    # plug body touches the housing back here
        "plug_body": (12.2, 13.0, 6.8),        # x, length along +y, z
        "tongue": (8.4, 4.0, 2.6),             # metal tongue, sticks out of the body (-y)
        "insert_mm": 4.0,                      # = tongue length; explode guide ends at the port
        "cable_radius": 1.8,
        # cable centre line after the plug body (mounted position, mm); the last
        # point is followed by a drop to the floor and a run along it (+y).
        "path": [(0.35, 21.6, 138.96), (0.35, 28.5, 141.6), (0.35, 33.0, 142.3),
                 (0.35, 39.0, 142.2), (0.35, 45.0, 138.0), (0.35, 46.0, 125.0)],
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
        # step 5 arrow: lock head lifted along richtung, arrow down to its seat
        "mount_point": (23.91, -28.50, 66.7),
        "insert_mm": 0.0,
        "head": (6.0, 4.6, 7.0),               # tangential, radial, z
        "tail_mm": 10.0,
    },
    "lockstoff": {
        "kaufteil": "Lockstoff",
        "anchor": "becher",
        # liquid inside the cup (inner radius 23.0 at z 5 .. 26.8 at z 48), always
        # shown once filled; the bottle only in the filling step, tilted over the cup
        "liquid": {"z": (5.0, 48.0), "radius": (22.8, 26.6)},
        "bottle_base": (-58.0, 0.0, 125.0),
        "bottle_mouth": (-16.0, 0.0, 92.0),
        "bottle_radius": 14.0,
        "neck_radius": 5.0,
        "neck_mm": 12.0,
        "guide": [(-10.0, 0.0, 84.0), (-2.0, 0.0, 54.0)],
    },
}
