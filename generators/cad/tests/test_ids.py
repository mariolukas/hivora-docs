"""Pure-Python tests for id generation (no FreeCAD needed)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from export_assembly import IdCollisionError, group_instances, part_id, slugify  # noqa: E402


def test_slugify_umlauts_and_parentheses():
    assert slugify("Kameragehäuse links (liegend)") == "kameragehaeuse_links"
    assert slugify("Standfuß") == "standfuss"
    assert slugify("Docht (Spülschwamm)") == "docht"
    assert slugify("Öse Über") == "oese_ueber"


def test_part_id_aliases():
    assert part_id("Deckelring Standard") == "deckelring"
    assert part_id("Ständer Rastung liegend (Schwalbe 45°)") == "staender"
    assert part_id("Dach zentriert (Variante Rastung)") == "dach"
    assert part_id("XIAO ESP32-S3 Sense mit Kamera (STEP-Referenz)") == "elektronik"
    assert part_id("Becher") == "becher"


def test_same_body_twice_is_one_part_with_count():
    groups = group_instances([
        (("Doc", "Body"), "Becher", "a.FCStd"),
        (("Foot", "Body"), "Standfuß", "b.FCStd"),
        (("Doc", "Body"), "Becher", "a.FCStd"),
    ])
    assert [(g["id"], g["anzahl"], g["first"]) for g in groups] == [("becher", 2, 0), ("standfuss", 1, 1)]


def test_different_bodies_same_id_raise():
    with pytest.raises(IdCollisionError) as exc:
        group_instances([
            (("A", "Body"), "Dach (alt)", "A.FCStd"),
            (("B", "Body"), "Dach (neu)", "B.FCStd"),
        ])
    msg = str(exc.value)
    assert "dach" in msg and "A.FCStd" in msg and "B.FCStd" in msg
    assert "Dach (alt)" in msg and "Dach (neu)" in msg


def test_parse_replace():
    from export_assembly import parse_replace
    assert parse_replace("") == {}
    assert parse_replace("a.FCStd=b.FCStd; c=d") == {"a.FCStd": "b.FCStd", "c": "d"}
    with pytest.raises(ValueError):
        parse_replace("a.FCStd")
