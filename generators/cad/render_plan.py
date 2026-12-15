"""What to render for the assembly guide, as plain data (no Blender).

`plan_jobs(steps, parts)` turns the assembly order (`montage.load_montage`) and
`parts.json` into one `Job` per output image: which parts are shown and
highlighted, how far moving parts are offset (explode), stand-ins for
purchased items, the guide line and the camera choice. `render_steps.py`
executes the jobs inside Blender. All lengths in mm, FreeCAD frame (Z up).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import style

Vec = tuple[float, float, float]
ZERO: Vec = (0.0, 0.0, 0.0)
OUT_DIR = "montage"


@dataclass
class StandIn:
    highlight: bool
    offset: Vec = ZERO


@dataclass
class Guide:
    start: Vec   # at the offset part
    end: Vec     # at the seat; the arrow head points here
    lead: str | None = None   # part whose leading face the guide starts at
    travel: float = 0.0       # explode distance (mm): how far the lead part moves
    reverse: bool = False     # start/end swapped (taking parts off)
    beside: bool = False      # part is put down: arrow beside it, down to its seat
    seats: list[str] = field(default_factory=list)  # only these parts end the guide
    clip: bool = False        # fixed position: end where the line first hits a mounted part


@dataclass
class Rotation:
    center: Vec          # point on the turning axis at the height of the arc (mm)
    axis: Vec            # unit vector, (0, 0, 1)
    radius: float        # mm
    ccw: bool            # counter-clockwise seen from above (from the tip of `axis`)


@dataclass
class Job:
    name: str                    # output path relative to the language folder
    kind: str                    # schritt | titelbild | produktbild | explosion | led | teil (key of style.SIZES)
    shown: list[str]
    highlight: set[str]
    offsets: dict[str, Vec] = field(default_factory=dict)
    standins: dict[str, StandIn] = field(default_factory=dict)
    guide: Guide | None = None
    family: str = "front_iso"    # camera preset family (style.KAMERA_PRESETS)
    view: tuple[float, float] | None = None   # fixed (azimuth, elevation)
    focus: list[str] | None = None            # frame on these ids instead of all shown
    rotation: Rotation | None = None          # bewegung: drehen
    nr: int | None = None
    guide_accent: bool = False                # arrow in the accent colour (marks a spot)
    frame_margin: float | None = None         # instead of style.FRAME_MARGIN


def step_name(nr: int) -> str:
    return f"{OUT_DIR}/schritt-{nr:02d}.webp"


def part_name(pid: str) -> str:
    return f"{OUT_DIR}/teile/{pid}.webp"


def output_names(steps, parts) -> list[str]:
    return ([f"{OUT_DIR}/titelbild.webp", f"{OUT_DIR}/produktbild.webp", f"{OUT_DIR}/explosion.webp",
             f"{OUT_DIR}/led-fenster.webp", f"{OUT_DIR}/fertig-leer.webp"]
            + [step_name(s.nr) for s in steps] + [part_name(p["id"]) for p in parts])


# --- geometry helpers ---------------------------------------------------------------

def _dot(a, b) -> float:
    return sum(x * y for x, y in zip(a, b))


def _add(a, b) -> Vec:
    return tuple(x + y for x, y in zip(a, b))


def _scale(a, k) -> Vec:
    return tuple(x * k for x in a)


def _basis(r: Vec) -> tuple[Vec, Vec]:
    """Two unit vectors perpendicular to r and to each other."""
    helper = (1.0, 0.0, 0.0) if abs(r[0]) < 0.9 else (0.0, 1.0, 0.0)
    u = (r[1] * helper[2] - r[2] * helper[1], r[2] * helper[0] - r[0] * helper[2],
         r[0] * helper[1] - r[1] * helper[0])
    n = math.sqrt(_dot(u, u))
    u = _scale(u, 1 / n)
    v = (r[1] * u[2] - r[2] * u[1], r[2] * u[0] - r[0] * u[2], r[0] * u[1] - r[1] * u[0])
    return u, v


def _corners(bb) -> list[Vec]:
    lo, hi = bb["min"], bb["max"]
    return [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]


def _range(points, axis) -> tuple[float, float]:
    vals = [_dot(p, axis) for p in points]
    return min(vals), max(vals)


def _overlap(a: tuple[float, float], b: tuple[float, float]) -> bool:
    return a[0] < b[1] - 1e-6 and b[0] < a[1] - 1e-6


class _Geo:
    """Bounding-box projections of parts along an explode direction."""

    def __init__(self, parts, r: Vec):
        self.r = r
        self.u, self.v = _basis(r)
        self.box = {p["id"]: p["bbox_world_mm"] for p in parts}

    def along(self, pid):
        return _range(_corners(self.box[pid]), self.r)

    def footprint_overlap(self, a, b) -> bool:
        ca, cb = _corners(self.box[a]), _corners(self.box[b])
        return (_overlap(_range(ca, self.u), _range(cb, self.u))
                and _overlap(_range(ca, self.v), _range(cb, self.v)))

    def center(self, pid) -> Vec:
        lo, hi = self.box[pid]["min"], self.box[pid]["max"]
        return tuple((a + b) / 2 for a, b in zip(lo, hi))


def explode_distance(active, neutrals, richtung, parts) -> float:
    """Offset (mm) for the moving parts along `richtung`.

    Enough to clear every shown part they overlap with (seen along richtung)
    plus a gap proportional to their own extent. With nothing else shown the
    part is lifted by the gap only (it is being put down).
    """
    if not active:
        return 0.0
    geo = _Geo(parts, richtung)
    overlap = 0.0
    for a in active:
        amin = geo.along(a)[0]
        for n in neutrals:
            if geo.footprint_overlap(a, n):
                overlap = max(overlap, geo.along(n)[1] - amin)
    lo = min(geo.along(a)[0] for a in active)
    hi = max(geo.along(a)[1] for a in active)
    gap = min(max(style.GAP_FACTOR * (hi - lo), style.GAP_MIN_MM), style.GAP_MAX_MM)
    return overlap + gap


def _guide(active, neutrals, richtung, parts, d, seat_parts=None) -> Guide:
    """Line from the leading face of the offset unit back to where it seats."""
    geo = _Geo(parts, richtung)
    seats = seat_parts or neutrals

    def seat_of(a):
        return max([geo.along(n)[1] for n in seats if geo.footprint_overlap(a, n)] + [geo.along(a)[0]])

    # leading part = the one entering first; with a short (overridden) explode
    # distance it may still overlap its seat, then take the next part that is clear
    order = sorted(active, key=lambda a: (geo.along(a)[0], -(geo.along(a)[1] - geo.along(a)[0]), a))
    lead = next((a for a in order if geo.along(a)[0] + d > seat_of(a) + 1.0), order[0])
    lmin = geo.along(lead)[0]
    seat = seat_of(lead)
    c = geo.center(lead)
    base = _add(c, _scale(richtung, -_dot(c, richtung)))
    if not neutrals:  # nothing to put it on: arrow beside the part down to the floor
        mid = lmin + d + (geo.along(lead)[1] - lmin) * 0.5
        return Guide(start=_add(base, _scale(richtung, mid)), end=_add(base, _scale(richtung, lmin)),
                     lead=lead, travel=mid - lmin, beside=True)
    return Guide(start=_add(base, _scale(richtung, lmin + d)), end=_add(base, _scale(richtung, seat)), lead=lead,
                 travel=d, seats=list(seat_parts or []))


# --- jobs -----------------------------------------------------------------------------

def _intro(spec, steps):
    """Step number that introduces a stand-in (purchased part or self-made material)."""
    for s in steps:
        if spec.get("kaufteil") in s.kaufteile or spec.get("material") in s.material:
            return s.nr
    return None


def _standins_for_step(step, steps, offsets) -> dict[str, StandIn]:
    """Stand-ins shown in `step` (introduced now or earlier, anchor part shown)."""
    out = {}
    shown = set(step.neu) | set(step.bewegt) | set(step.sichtbar)
    for kind, spec in style.STANDINS.items():
        intro = _intro(spec, steps)
        if intro is None or intro > step.nr or spec["anchor"] not in shown:
            continue
        out[kind] = StandIn(highlight=intro == step.nr, offset=offsets.get(spec["anchor"], ZERO))
    return out


def _step_job(step, steps, parts) -> Job:
    joined = list(dict.fromkeys(step.neu + step.bewegt))
    override = style.STEP_OVERRIDES.get(step.nr, {})
    active = [p for p in joined if p in override["active"]] if "active" in override else joined
    neutrals = list(dict.fromkeys(step.sichtbar + [p for p in joined if p not in active]))
    d = override.get("explode_mm")
    if d is None:
        # parts that are only put down (no bewegung) stay where they are, no arrow
        d = explode_distance(active, neutrals, step.richtung, parts) if step.bewegung else 0.0
    offset = _scale(step.richtung, d) if active else ZERO
    offsets = {pid: (offset if pid in active else ZERO) for pid in joined + step.sichtbar}
    standins = _standins_for_step(step, steps, offsets)
    guide = rotation = None
    if active and d > 0 and step.bewegung:
        guide = _guide(active, neutrals, step.richtung, parts, d, override.get("seat"))
        axis = override.get("guide_axis")
        if axis:  # fixed guide: through the centre of `axis` down to its top
            geo = _Geo(parts, step.richtung)
            c = geo.center(axis)
            base = _add(c, _scale(step.richtung, -_dot(c, step.richtung)))
            lead_min = _dot(guide.start, step.richtung) - d
            guide = Guide(start=_add(base, _scale(step.richtung, lead_min + d)),
                          end=_add(base, _scale(step.richtung, geo.along(axis)[1])))
        xy = override.get("guide_xy")
        if xy:  # fixed guide at (x, y): from the lead part's leading face to the first part below
            lead_min = _dot(guide.start, step.richtung) - d
            base = (float(xy[0]), float(xy[1]), 0.0)
            guide = Guide(start=_add(base, _scale(step.richtung, lead_min + d)),
                          end=_add(base, _scale(step.richtung, lead_min)), clip=True)
        if step.bewegung == "drehen":
            rotation = _rotation(offsets, parts, step.abnehmen)
    elif not joined:
        # purchased item / material is the only content
        for kind, si in standins.items():
            spec = style.STANDINS[kind]
            if not si.highlight or spec.get("static"):
                continue
            if "guide" in spec:  # fixed arrow, the item is shown in place
                start, end = spec["guide"]
                guide = Guide(start=tuple(start), end=tuple(end))
                continue
            dist = spec.get("explode_mm", style.STANDIN_EXPLODE_MM)
            si.offset = _scale(step.richtung, dist)
            mount = spec["mount_point"]
            guide = Guide(start=_add(mount, _scale(step.richtung, dist - spec["insert_mm"])), end=mount)
    if guide is not None and step.abnehmen:  # taking off: arrow points away from the seat
        guide = Guide(start=guide.end, end=guide.start, lead=guide.lead, travel=guide.travel,
                      reverse=True, seats=guide.seats, clip=guide.clip)
    family, focus = step.kamera, None
    if step.kamera.startswith("detail_"):
        family = "front_iso"
        focus = list(dict.fromkeys([step.kamera[len("detail_"):], *active,
                                    *(k for k, si in standins.items() if si.highlight)]))
    focus = override.get("focus", focus)
    highlight = set(override.get("highlight", active))
    return Job(name=step_name(step.nr), kind="schritt",
               shown=list(dict.fromkeys(joined + step.sichtbar)), highlight=highlight,
               offsets=offsets, standins=standins, guide=guide, family=family,
               view=override.get("view"), focus=focus, nr=step.nr, rotation=rotation)


def _rotation(offsets, parts, unscrew) -> Rotation:
    """Arc around the turned part (the cup) near its thread, on its current (offset) position."""
    spec = style.ROTATION
    box = next(p for p in parts if p["id"] == spec["part"])["bbox_world_mm"]
    off = offsets.get(spec["part"], ZERO)
    lo, hi = box["min"], box["max"]
    center = ((lo[0] + hi[0]) / 2 + off[0], (lo[1] + hi[1]) / 2 + off[1],
              hi[2] - spec["below_top_mm"] + off[2])
    half = max(hi[0] - lo[0], hi[1] - lo[1]) / 2
    ccw = spec["unscrew_ccw_from_above"] if unscrew else not spec["unscrew_ccw_from_above"]
    return Rotation(center=center, axis=(0.0, 0.0, 1.0), radius=half + spec["clearance_mm"], ccw=ccw)


def adjust_parts(parts) -> list[dict]:
    """parts.json with the render-time z ranges of style.PART_Z_RANGE applied to
    the bounding boxes (the mesh is moved/shortened the same way in Blender)."""
    out = []
    for p in parts:
        rng = style.PART_Z_RANGE.get(p["id"])
        if rng:
            p = dict(p, bbox_world_mm={"min": [*p["bbox_world_mm"]["min"][:2], rng["bottom_z"]],
                                       "max": [*p["bbox_world_mm"]["max"][:2], rng["top_z"]]})
            p["bbox_mm"] = [p["bbox_mm"][0], p["bbox_mm"][1], rng["top_z"] - rng["bottom_z"]]
        out.append(p)
    return out


def remap_z(z, z_min, z_max, rng, straight_above_z) -> float:
    """Render-time z of a wick vertex: shifted so the top lands on rng["top_z"]; the
    part below `straight_above_z` (after the shift) is compressed so the bottom
    lands on rng["bottom_z"]."""
    shift = rng["top_z"] - z_max
    z1 = z + shift
    lo = z_min + shift
    if z1 >= straight_above_z or straight_above_z - lo <= 1e-9:
        return z1
    return rng["bottom_z"] + (z1 - lo) * (straight_above_z - rng["bottom_z"]) / (straight_above_z - lo)


def plan_jobs(steps, parts) -> list[Job]:
    parts = adjust_parts(parts)
    ids = [p["id"] for p in parts]
    all_standins = {k: StandIn(highlight=False) for k, spec in style.STANDINS.items()
                    if _intro(spec, steps) is not None}
    exploded = [pid for pid in ids if pid not in style.EXPLOSION.get("exclude", [])]
    jobs = [
        Job(name=f"{OUT_DIR}/titelbild.webp", kind="titelbild", shown=list(ids),
            highlight=set(style.TITELBILD["highlight"]) & set(ids),
            standins=dict(all_standins), view=tuple(style.TITELBILD["view"])),
        Job(name=f"{OUT_DIR}/produktbild.webp", kind="produktbild", shown=list(ids),
            highlight=set(style.PRODUKTBILD["highlight"]) & set(ids),
            standins={k: v for k, v in all_standins.items()
                      if k not in style.PRODUKTBILD.get("standins_exclude", [])},
            view=tuple(style.PRODUKTBILD["view"])),
        Job(name=f"{OUT_DIR}/fertig-leer.webp", kind="titelbild", shown=list(ids),
            highlight=set(style.FERTIG_LEER["highlight"]) & set(ids),
            standins={k: v for k, v in all_standins.items()
                      if k not in style.FERTIG_LEER["standins_exclude"]},
            view=tuple(style.FERTIG_LEER["view"])),
        Job(name=f"{OUT_DIR}/explosion.webp", kind="explosion", shown=exploded, highlight=set(),
            offsets={pid: tuple(float(x) for x in style.EXPLOSION["offsets"].get(pid, ZERO))
                     for pid in exploded},
            standins={k: StandIn(highlight=False, offset=tuple(float(x) for x in off))
                      for k, off in style.EXPLOSION.get("standin_offsets", {}).items()
                      if k in all_standins},
            view=tuple(style.EXPLOSION["view"])),
    ]
    led = style.LED_FENSTER
    start, end = (tuple(float(x) for x in p) for p in led["arrow"])
    jobs.append(Job(name=f"{OUT_DIR}/led-fenster.webp", kind="led",
                    shown=[pid for pid in led["shown"] if pid in ids], highlight=set(),
                    standins={k: StandIn(highlight=False) for k in led["standins"] if k in all_standins},
                    guide=Guide(start=start, end=end), guide_accent=True,
                    frame_margin=led.get("frame_margin"),
                    view=tuple(led["view"]), focus=list(led["focus"])))
    jobs += [_step_job(s, steps, parts) for s in steps]
    jobs += [Job(name=part_name(pid), kind="teil", shown=[pid], highlight=set(),
                 family=style.TEIL["family"]) for pid in ids]
    return jobs
