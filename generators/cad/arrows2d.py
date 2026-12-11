"""Flat (2D) arrows for the assembly renders, as plain geometry (no Blender).

Classic assembly instructions draw arrows as flat, uniformly coloured shapes
with a constant stroke width on the page. With the orthographic camera this is
a ribbon whose width vector is perpendicular to both the arrow direction and
the view direction: its depth does not matter, its on-screen width is constant.
`render_steps.py` turns the polygons into a mesh with a flat (emission)
material and moves it towards the camera so it is drawn on top.

All points are 3-tuples in one length unit (the caller's), `vd` is the unit
vector from the scene towards the camera.
"""
from __future__ import annotations

import math

Vec = tuple[float, float, float]


def _sub(a, b) -> Vec:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b) -> Vec:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _mul(a, k) -> Vec:
    return (a[0] * k, a[1] * k, a[2] * k)


def _dot(a, b) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b) -> Vec:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a) -> float:
    return math.sqrt(_dot(a, a))


def _unit(a) -> Vec:
    n = _norm(a)
    return _mul(a, 1.0 / n) if n > 1e-12 else (0.0, 0.0, 0.0)


def screen(d, vd) -> Vec:
    """Component of d in the image plane (perpendicular to the view direction)."""
    return _sub(d, _mul(vd, _dot(d, vd)))


def side(d, vd) -> Vec:
    """Unit vector across the arrow in the image plane."""
    return _unit(_cross(screen(d, vd), vd))


def straight_arrow(start, end, vd, shaft_w, head_w, head_len, min_len=0.0) -> list[list[Vec]]:
    """Shaft quad + triangular head (tip at `end`). Empty if shorter on screen than min_len."""
    d = _sub(end, start)
    ds = screen(d, vd)
    length = _norm(ds)
    if length <= max(min_len, 1e-9):
        return []
    u = _mul(ds, 1.0 / length)
    w = side(d, vd)
    hl = min(head_len, 0.6 * length)
    hw = max(head_w, shaft_w)
    base = _sub(end, _mul(u, hl))      # on screen hl before the tip (depth of `end`)
    polys = []
    if length - hl > 1e-9:
        s0 = start
        polys.append([_add(s0, _mul(w, shaft_w / 2)), _add(base, _mul(w, shaft_w / 2)),
                      _sub(base, _mul(w, shaft_w / 2)), _sub(s0, _mul(w, shaft_w / 2))])
    polys.append([_add(base, _mul(w, hw / 2)), end, _sub(base, _mul(w, hw / 2))])
    return polys


def path_arrow(points, vd, shaft_w, head_w, head_len) -> list[list[Vec]]:
    """Ribbon along a polyline (e.g. the rotation arc) + triangular head at its last point.

    The last `head_len` of the path (measured on screen) is replaced by the head,
    which points along the path's final screen direction.
    """
    pts = list(points)
    if len(pts) < 2:
        return []
    seg = [_norm(screen(_sub(b, a), vd)) for a, b in zip(pts, pts[1:])]
    total = sum(seg)
    if total <= 1e-9:
        return []
    hl = min(head_len, 0.6 * total)
    # cut the path where the head starts
    remain = total - hl
    body = [pts[0]]
    for (a, b), s in zip(zip(pts, pts[1:]), seg):
        if s <= 1e-12:
            continue
        if remain > s:
            body.append(b)
            remain -= s
            continue
        body.append(_add(a, _mul(_sub(b, a), remain / s)))
        break
    tip = pts[-1]
    base = body[-1]
    polys = []
    # ribbon: per-vertex side vectors (averaged at the joints, no gaps)
    sides = []
    for i, p in enumerate(body):
        a = body[max(i - 1, 0)]
        b = body[min(i + 1, len(body) - 1)]
        sides.append(side(_sub(b, a), vd))
    for (p, q), (sp, sq) in zip(zip(body, body[1:]), zip(sides, sides[1:])):
        polys.append([_add(p, _mul(sp, shaft_w / 2)), _add(q, _mul(sq, shaft_w / 2)),
                      _sub(q, _mul(sq, shaft_w / 2)), _sub(p, _mul(sp, shaft_w / 2))])
    w = side(_sub(tip, base), vd)
    hw = max(head_w, shaft_w)
    polys.append([_add(base, _mul(w, hw / 2)), tip, _sub(base, _mul(w, hw / 2))])
    return polys


def extend(points, vd, back, forward) -> list[Vec]:
    """The polyline lengthened on screen by `back` before its first and `forward`
    after its last point (along the end directions); used for the halo."""
    pts = list(points)
    d0 = _unit(screen(_sub(pts[1], pts[0]), vd))
    d1 = _unit(screen(_sub(pts[-1], pts[-2]), vd))
    return [_sub(pts[0], _mul(d0, back))] + pts[1:-1] + [_add(pts[-1], _mul(d1, forward))] \
        if len(pts) > 2 else [_sub(pts[0], _mul(d0, back)), _add(pts[-1], _mul(d1, forward))]


def halo(points, vd, shaft_w, head_w, head_len, grow) -> list[list[Vec]]:
    """A slightly bigger arrow along the same path, drawn behind the arrow in the
    background colour: a thin light outline of width ~`grow` on screen."""
    pts = extend(points, vd, grow, 2.2 * grow)
    if len(pts) == 2:
        return straight_arrow(pts[0], pts[1], vd, shaft_w + 2 * grow, head_w + 4.6 * grow,
                              head_len + 2.6 * grow)
    return path_arrow(pts, vd, shaft_w + 2 * grow, head_w + 4.6 * grow, head_len + 2.6 * grow)
