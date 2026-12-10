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


@dataclass
class Job:
    name: str                    # output path relative to the language folder
    kind: str                    # schritt | titelbild | explosion | teil (key of style.SIZES)
    shown: list[str]
    highlight: set[str]
    offsets: dict[str, Vec] = field(default_factory=dict)
    standins: dict[str, StandIn] = field(default_factory=dict)
    guide: Guide | None = None
    family: str = "front_iso"    # camera preset family (style.KAMERA_PRESETS)
    view: tuple[float, float] | None = None   # fixed (azimuth, elevation)
    focus: list[str] | None = None            # frame on these ids instead of all shown
    nr: int | None = None


def step_name(nr: int) -> str:
    return f"{OUT_DIR}/schritt-{nr:02d}.webp"


def part_name(pid: str) -> str:
    return f"{OUT_DIR}/teile/{pid}.webp"


def output_names(steps, parts) -> list[str]:
    return ([f"{OUT_DIR}/titelbild.webp", f"{OUT_DIR}/explosion.webp"]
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
    plus a gap proportional to their own extent. 0 when nothing else is shown.
    """
    if not active or not neutrals:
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


def _guide(active, neutrals, richtung, parts, d) -> Guide:
    """Line from the leading face of the offset unit back to where it seats."""
    geo = _Geo(parts, richtung)
    lead = min(active, key=lambda a: (geo.along(a)[0], -(geo.along(a)[1] - geo.along(a)[0]), a))
    lmin = geo.along(lead)[0]
    seat = max([geo.along(n)[1] for n in neutrals if geo.footprint_overlap(lead, n)] + [lmin])
    c = geo.center(lead)
    base = _add(c, _scale(richtung, -_dot(c, richtung)))
    return Guide(start=_add(base, _scale(richtung, lmin + d)), end=_add(base, _scale(richtung, seat)), lead=lead,
                 travel=d)


# --- jobs -----------------------------------------------------------------------------

def _standins_for_step(step, steps, offsets) -> dict[str, StandIn]:
    """Purchased-item stand-ins shown in `step` (introduced now or earlier)."""
    out = {}
    shown = set(step.neu) | set(step.bewegt) | set(step.sichtbar)
    for kind, spec in style.STANDINS.items():
        intro = next((s.nr for s in steps if spec["kaufteil"] in s.kaufteile), None)
        if intro is None or intro > step.nr or spec["anchor"] not in shown:
            continue
        out[kind] = StandIn(highlight=intro == step.nr, offset=offsets.get(spec["anchor"], ZERO))
    return out


def _step_job(step, steps, parts) -> Job:
    active = list(dict.fromkeys(step.neu + step.bewegt))
    override = style.STEP_OVERRIDES.get(step.nr, {})
    d = override.get("explode_mm")
    if d is None:
        d = explode_distance(active, step.sichtbar, step.richtung, parts)
    offset = _scale(step.richtung, d) if active and step.sichtbar else ZERO
    offsets = {pid: (offset if pid in active else ZERO) for pid in active + step.sichtbar}
    standins = _standins_for_step(step, steps, offsets)
    guide = None
    if active and step.sichtbar and d > 0:
        guide = _guide(active, step.sichtbar, step.richtung, parts, d)
        axis = override.get("guide_axis")
        if axis:  # fixed guide: through the centre of `axis` down to its top
            geo = _Geo(parts, step.richtung)
            c = geo.center(axis)
            base = _add(c, _scale(step.richtung, -_dot(c, step.richtung)))
            lead_min = _dot(guide.start, step.richtung) - d
            guide = Guide(start=_add(base, _scale(step.richtung, lead_min + d)),
                          end=_add(base, _scale(step.richtung, geo.along(axis)[1])))
    elif not active:
        # purchased item is the only content: move it out along richtung
        for kind, si in standins.items():
            if si.highlight:
                spec = style.STANDINS[kind]
                si.offset = _scale(step.richtung, style.STANDIN_EXPLODE_MM)
                mount = spec["mount_point"]
                guide = Guide(
                    start=_add(mount, _scale(step.richtung, style.STANDIN_EXPLODE_MM - spec["insert_mm"])),
                    end=mount)
    family, focus = step.kamera, None
    if step.kamera.startswith("detail_"):
        family = "front_iso"
        focus = list(dict.fromkeys([step.kamera[len("detail_"):], *active]))
    focus = override.get("focus", focus)
    return Job(name=step_name(step.nr), kind="schritt",
               shown=list(dict.fromkeys(active + step.sichtbar)), highlight=set(active),
               offsets=offsets, standins=standins, guide=guide, family=family,
               view=override.get("view"), focus=focus, nr=step.nr)


def plan_jobs(steps, parts) -> list[Job]:
    ids = [p["id"] for p in parts]
    all_standins = {k: StandIn(highlight=False) for k, spec in style.STANDINS.items()
                    if any(spec["kaufteil"] in s.kaufteile for s in steps)}
    jobs = [
        Job(name=f"{OUT_DIR}/titelbild.webp", kind="titelbild", shown=list(ids),
            highlight=set(style.TITELBILD["highlight"]) & set(ids),
            standins=dict(all_standins), view=tuple(style.TITELBILD["view"])),
        Job(name=f"{OUT_DIR}/explosion.webp", kind="explosion", shown=list(ids), highlight=set(),
            offsets={pid: tuple(float(x) for x in style.EXPLOSION["offsets"].get(pid, ZERO)) for pid in ids},
            view=tuple(style.EXPLOSION["view"])),
    ]
    jobs += [_step_job(s, steps, parts) for s in steps]
    jobs += [Job(name=part_name(pid), kind="teil", shown=[pid], highlight=set(),
                 family=style.TEIL["family"]) for pid in ids]
    return jobs
