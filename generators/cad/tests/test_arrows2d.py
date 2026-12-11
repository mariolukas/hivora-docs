"""Pure-Python tests for the flat (2D) arrow geometry."""
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import arrows2d as a2  # noqa: E402

VD = (0.0, -1.0, 0.0)          # camera in front, looking along +y


def width_across(poly, w):
    vals = [a2._dot(p, w) for p in poly]
    return max(vals) - min(vals)


def test_straight_arrow_tip_and_widths():
    polys = a2.straight_arrow((0, 0, 10), (0, 0, 0), VD, 1.0, 4.0, 3.0)
    shaft, head = polys
    assert len(shaft) == 4 and len(head) == 3
    assert head[1] == (0, 0, 0)                          # tip at the end point
    w = a2.side((0, 0, -10), VD)
    assert width_across(shaft, w) == pytest.approx(1.0)
    assert width_across(head, w) == pytest.approx(4.0)
    assert min(p[2] for p in head) == pytest.approx(0.0) and max(p[2] for p in head) == pytest.approx(3.0)


def test_width_is_constant_on_screen_whatever_the_depth():
    # the arrow runs partly towards the camera: the side vector stays in the image plane
    polys = a2.straight_arrow((0, 5, 10), (0, -5, 0), VD, 1.0, 4.0, 3.0)
    for poly in polys:
        for p, q in zip(poly, poly[1:] + poly[:1]):
            pass
    w = a2.side((0, -10, -10), VD)
    assert abs(a2._dot(w, VD)) < 1e-9
    assert width_across(polys[0], w) == pytest.approx(1.0)


def test_arrow_pointing_at_the_camera_is_dropped():
    assert a2.straight_arrow((0, 5, 0), (0, -5, 0), VD, 1.0, 4.0, 3.0, min_len=0.1) == []


def test_short_arrow_keeps_a_head():
    polys = a2.straight_arrow((0, 0, 1), (0, 0, 0), VD, 1.0, 4.0, 3.0)
    assert len(polys[-1]) == 3
    assert max(p[2] for p in polys[-1]) == pytest.approx(0.6)  # head at most 60 % of the length


def test_path_arrow_follows_the_arc_and_ends_with_a_head():
    pts = [(math.cos(t) * 10, 0.0, math.sin(t) * 10) for t in [i * math.pi / 32 for i in range(17)]]
    polys = a2.path_arrow(pts, VD, 1.0, 4.0, 3.0)
    head = polys[-1]
    assert head[1] == pts[-1]
    # ribbon quads have the stroke width (measured across each segment)
    for quad in polys[:-1]:
        assert math.dist(quad[0], quad[3]) == pytest.approx(1.0, rel=0.05)
    # the body stops about one head length (on screen) before the tip
    base = ((head[0][0] + head[2][0]) / 2, 0.0, (head[0][2] + head[2][2]) / 2)
    assert math.dist(base, pts[-1]) == pytest.approx(3.0, rel=0.05)


def test_halo_is_a_bit_bigger_than_the_arrow_on_screen():
    body = a2.straight_arrow((0, 0, 10), (0, 0, 0), VD, 1.0, 4.0, 3.0)
    ring = a2.halo([(0, 0, 10), (0, 0, 0)], VD, 1.0, 4.0, 3.0, 0.5)
    w = a2.side((0, 0, -10), VD)
    assert width_across(ring[0], w) == pytest.approx(2.0)
    assert min(p[2] for p in ring[-1]) < min(p[2] for p in body[-1])   # tip beyond the tip
    assert max(p[2] for p in ring[0]) > 10                              # starts before it
