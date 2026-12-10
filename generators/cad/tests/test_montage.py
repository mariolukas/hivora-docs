"""Pure-Python tests for the assembly order loader (no FreeCAD/Blender needed)."""
import json
import sys
from pathlib import Path

import pytest

CAD_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CAD_DIR))
from montage import Step, load_montage  # noqa: E402

SENSE = CAD_DIR / "sense"
PARTS = json.loads((SENSE / "parts.json").read_text(encoding="utf-8"))
PART_IDS = {p["id"] for p in PARTS}


@pytest.fixture(scope="module")
def steps() -> list[Step]:
    return load_montage(SENSE / "montage.yaml", PARTS)


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "montage.yaml"
    path.write_text(text, encoding="utf-8")
    return path


MINI_PARTS = [{"id": "standfuss"}, {"id": "becher"}, {"id": "dach"}]


def mini(step2: str = "") -> str:
    base = """\
produkt: sense
schritte:
  - nr: 1
    titel: Standfuß aufstellen
    neu: [standfuss]
    sichtbar: []
    richtung: [0, 0, -1]
    kamera: front_iso
    hinweis: Fuß hinstellen
"""
    return base + step2


STEP2 = """\
  - nr: 2
    titel: Becher einsetzen
    neu: [{neu}]
    sichtbar: [{sichtbar}]
    richtung: {richtung}
    kamera: {kamera}
    hinweis: Becher rein
"""


def step2(neu="becher", sichtbar="standfuss", richtung="[0, 0, -1]", kamera="front_iso"):
    return STEP2.format(neu=neu, sichtbar=sichtbar, richtung=richtung, kamera=kamera)


# --- the real Sense montage.yaml -------------------------------------------

def test_all_ids_exist_in_parts(steps):
    for step in steps:
        for pid in step.neu + step.sichtbar + step.bewegt:
            assert pid in PART_IDS, f"step {step.nr}: unknown part {pid}"


def test_every_part_mounted_once(steps):
    counts = {pid: 0 for pid in PART_IDS}
    for step in steps:
        for pid in step.neu:
            counts[pid] += 1
    assert counts == {pid: 1 for pid in PART_IDS}
    # The electronics are prepared in the photo section and inserted into one
    # housing half; that half must already lie there, the other one closes over it.
    order = {pid: s.nr for s in steps for pid in s.neu}
    assert order["kameragehaeuse_rechts"] < order["elektronik"] < order["kameragehaeuse_links"]


def test_steps_numbered_and_complete(steps):
    assert [s.nr for s in steps] == list(range(1, len(steps) + 1))
    assert all(s.titel and s.hinweis for s in steps)
    # the final step shows the complete device
    last = steps[-1]
    assert set(last.sichtbar) | set(last.neu) | set(last.bewegt) == PART_IDS


POT = {"standfuss", "becher", "docht", "becherdeckel", "deckelring"}
STAND_UNIT = {"staender", "kameragehaeuse_rechts", "elektronik", "kameragehaeuse_links", "dach"}


def test_stand_unit_built_separately_and_docked(steps):
    # camera + roof are built onto the stand away from the pot ...
    for step in steps:
        if set(step.neu) & STAND_UNIT:
            assert not set(step.sichtbar) & POT, f"step {step.nr} shows the pot"
    order = {pid: s.nr for s in steps for pid in s.neu}
    assert order["staender"] > order["kameragehaeuse_links"]
    # ... and the finished stand unit goes into the holder on the Deckelring
    dock = next(s for s in steps if set(s.bewegt) == STAND_UNIT)
    assert dock.neu == [] and dock.nr > order["dach"]
    assert set(dock.sichtbar) == POT


def test_wick_goes_through_the_lid_before_the_cup_is_screwed_in(steps):
    order = {pid: s.nr for s in steps for pid in s.neu}
    wick = steps[order["docht"] - 1]
    assert set(wick.neu) == {"becherdeckel", "docht"} and wick.bewegung == "stecken"
    screw_in = steps[wick.nr]
    assert set(screw_in.bewegt) == {"standfuss", "becher"} and screw_in.bewegung == "drehen"
    assert not screw_in.abnehmen and set(screw_in.sichtbar) == {"becherdeckel", "docht"}
    assert order["deckelring"] > screw_in.nr


def test_bait_comes_last(steps):
    off, bait, on = steps[-3:]
    lid_unit = (POT | STAND_UNIT) - {"standfuss", "becher"}
    for s in (off, on):
        assert set(s.bewegt) == {"standfuss", "becher"} and s.bewegung == "drehen"
        assert set(s.sichtbar) == lid_unit
    assert off.abnehmen and not on.abnehmen
    assert bait.material == ["Lockstoff"] and bait.kaufteile == []
    assert set(bait.sichtbar) == {"standfuss", "becher"}


def test_arrows_only_where_something_is_joined(steps):
    for s in steps:
        if s.sichtbar and (s.neu or s.bewegt or s.kaufteile):
            assert s.bewegung in ("stecken", "schieben", "drehen"), f"step {s.nr}"
        if not s.sichtbar and len(s.neu) == 1:  # a single part is just put down
            assert s.bewegung is None, f"step {s.nr}"


def test_purchased_parts(steps):
    tie = next(s for s in steps if "Kabelbinder" in s.kaufteile)
    assert tie.neu == [] and "deckelring" in tie.sichtbar
    assert any(s.kaufteile == ["USB-C-Kabel"] for s in steps)
    assert not any("Lockstoff" in s.kaufteile for s in steps)


# --- loader validation -----------------------------------------------------

def test_load_minimal(tmp_path):
    result = load_montage(write(tmp_path, mini(step2())), MINI_PARTS)
    assert result[1] == Step(
        nr=2, titel="Becher einsetzen", neu=["becher"], sichtbar=["standfuss"],
        richtung=(0.0, 0.0, -1.0), kamera="front_iso", hinweis="Becher rein", bewegt=[],
        kaufteile=[],
    )


def test_unknown_id_error_names_part(tmp_path):
    with pytest.raises(ValueError, match="kaffeetasse"):
        load_montage(write(tmp_path, mini(step2(neu="kaffeetasse"))), MINI_PARTS)
    with pytest.raises(ValueError, match="untertasse"):
        load_montage(write(tmp_path, mini(step2(sichtbar="untertasse"))), MINI_PARTS)


def test_visible_part_must_be_mounted_before(tmp_path):
    with pytest.raises(ValueError, match="dach"):
        load_montage(write(tmp_path, mini(step2(sichtbar="dach"))), MINI_PARTS)


def test_kamera_values(tmp_path):
    load_montage(write(tmp_path, mini(step2(kamera="detail_becher"))), MINI_PARTS)
    load_montage(write(tmp_path, mini(step2(kamera="detail_standfuss"))), MINI_PARTS)
    with pytest.raises(ValueError, match="detail_dach"):  # dach is not in this step
        load_montage(write(tmp_path, mini(step2(kamera="detail_dach"))), MINI_PARTS)
    with pytest.raises(ValueError, match="kamera"):
        load_montage(write(tmp_path, mini(step2(kamera="fisheye"))), MINI_PARTS)
    with pytest.raises(ValueError, match="detail_tasse"):
        load_montage(write(tmp_path, mini(step2(kamera="detail_tasse"))), MINI_PARTS)


def test_richtung_must_be_unit_vector(tmp_path):
    with pytest.raises(ValueError, match="richtung"):
        load_montage(write(tmp_path, mini(step2(richtung="[0, 0, -2]"))), MINI_PARTS)
    with pytest.raises(ValueError, match="richtung"):
        load_montage(write(tmp_path, mini(step2(richtung="[0, -1]"))), MINI_PARTS)
    with pytest.raises(ValueError, match="richtung"):
        load_montage(write(tmp_path, mini(step2(richtung="[false, false, true]"))), MINI_PARTS)
    with pytest.raises(ValueError, match="richtung"):
        load_montage(write(tmp_path, mini(step2(richtung="[.nan, 0, 1]"))), MINI_PARTS)


def test_numbering_must_be_sequential(tmp_path):
    text = mini(step2()).replace("nr: 2", "nr: 3")
    with pytest.raises(ValueError, match="nr"):
        load_montage(write(tmp_path, text), MINI_PARTS)


def test_bewegt_moves_mounted_subassembly(tmp_path):
    text = mini(step2()) + """\
  - nr: 3
    titel: Fuß mit Becher aufs Dach
    neu: []
    bewegt: [standfuss, becher]
    sichtbar: [dach]
    richtung: [0, 0, 1]
    kamera: side
    hinweis: umdrehen
"""
    with pytest.raises(ValueError, match="dach"):  # dach not mounted yet
        load_montage(write(tmp_path, text), MINI_PARTS)
    text = text.replace("sichtbar: [dach]", "sichtbar: []")
    assert load_montage(write(tmp_path, text), MINI_PARTS)[2].bewegt == ["standfuss", "becher"]
    with pytest.raises(ValueError, match="dach"):  # bewegt only for mounted parts
        load_montage(write(tmp_path, text.replace("[standfuss, becher]", "[dach]")), MINI_PARTS)


def test_step_needs_new_or_moved_part(tmp_path):
    with pytest.raises(ValueError, match="neu"):
        load_montage(write(tmp_path, mini(step2(neu=""))), MINI_PARTS)


def test_unknown_id_in_bewegt_names_part(tmp_path):
    text = mini(step2()).replace("    sichtbar: [standfuss]\n", "    sichtbar: [standfuss]\n    bewegt: [teekanne]\n")
    with pytest.raises(ValueError, match="teekanne"):
        load_montage(write(tmp_path, text), MINI_PARTS)


def test_duplicate_id_in_neu(tmp_path):
    with pytest.raises(ValueError, match="becher"):
        load_montage(write(tmp_path, mini(step2(neu="becher, becher"))), MINI_PARTS)


@pytest.mark.parametrize("text", [
    "- just a list\n",
    "produkt: sense\nschritte: 5\n",
    "produkt: sense\nschritte:\n  - 5\n",
    "produkt: sense\nschritte:\n  - {nr: 1, titel: [a], neu: [standfuss], sichtbar: [], "
    "richtung: [0, 0, 1], kamera: top, hinweis: x}\n",
    "produkt: sense\nschritte:\n  - {nr: 1, titel: a, neu: [standfuss], sichtbar: [], "
    "richtung: [0, 0, 1], kamera: 5, hinweis: x}\n",
    "produkt: sense\nschritte:\n  - {nr: true, titel: a, neu: [standfuss], sichtbar: [], "
    "richtung: [0, 0, 1], kamera: top, hinweis: x}\n",
    "produkt: sense\nschritte:\n  - {nr: 1, titel: a, neu: standfuss, sichtbar: [], "
    "richtung: [0, 0, 1], kamera: top, hinweis: x}\n",
])
def test_malformed_yaml_raises_value_error(tmp_path, text):
    with pytest.raises(ValueError):
        load_montage(write(tmp_path, text), MINI_PARTS)


def test_kaufteile(tmp_path):
    text = mini(step2()) + """\
  - nr: 3
    titel: Kabel einstecken
    neu: []
    kaufteile: [USB-C-Kabel]
    sichtbar: [standfuss, becher]
    richtung: [0, 0, 1]
    kamera: front_iso
    hinweis: einstecken
"""
    assert load_montage(write(tmp_path, text), MINI_PARTS)[2].kaufteile == ["USB-C-Kabel"]
    with pytest.raises(ValueError, match="kaufteile"):
        load_montage(write(tmp_path, text.replace("[USB-C-Kabel]", "[3]")), MINI_PARTS)


def test_yaml_syntax_error_raises_value_error(tmp_path):
    with pytest.raises(ValueError, match="invalid YAML"):
        load_montage(write(tmp_path, "produkt: [unclosed\n"), MINI_PARTS)


def test_kaufteile_rejects_blank_names(tmp_path):
    text = mini(step2()).replace("    sichtbar: [standfuss]\n", "    sichtbar: [standfuss]\n    kaufteile: ['   ']\n")
    with pytest.raises(ValueError, match="kaufteile"):
        load_montage(write(tmp_path, text), MINI_PARTS)


def test_bewegung_values(tmp_path):
    assert load_montage(write(tmp_path, mini(step2())), MINI_PARTS)[1].bewegung is None
    for value in ("stecken", "schieben", "drehen"):
        text = mini(step2()).replace("    kamera: front_iso\n    hinweis: Becher rein",
                                     f"    bewegung: {value}\n    kamera: front_iso\n    hinweis: Becher rein")
        assert load_montage(write(tmp_path, text), MINI_PARTS)[1].bewegung == value
    text = mini(step2()).replace("    hinweis: Becher rein", "    bewegung: werfen\n    hinweis: Becher rein")
    with pytest.raises(ValueError, match="bewegung"):
        load_montage(write(tmp_path, text), MINI_PARTS)


def test_abnehmen_flag(tmp_path):
    assert load_montage(write(tmp_path, mini(step2())), MINI_PARTS)[1].abnehmen is False
    text = mini(step2()).replace("    hinweis: Becher rein", "    abnehmen: true\n    hinweis: Becher rein")
    assert load_montage(write(tmp_path, text), MINI_PARTS)[1].abnehmen is True
    with pytest.raises(ValueError, match="abnehmen"):
        load_montage(write(tmp_path, text.replace("abnehmen: true", "abnehmen: ja")), MINI_PARTS)


def test_material_only_step(tmp_path):
    text = mini(step2()) + """\
  - nr: 3
    titel: Lockstoff einfüllen
    neu: []
    material: [Lockstoff]
    sichtbar: [standfuss, becher]
    richtung: [0, 0, 1]
    kamera: front_iso
    hinweis: einfüllen
"""
    step = load_montage(write(tmp_path, text), MINI_PARTS)[2]
    assert step.material == ["Lockstoff"] and step.kaufteile == []
    assert load_montage(write(tmp_path, mini(step2())), MINI_PARTS)[1].material == []
    with pytest.raises(ValueError, match="material"):
        load_montage(write(tmp_path, text.replace("[Lockstoff]", "[' ']")), MINI_PARTS)
    with pytest.raises(ValueError, match="material"):
        load_montage(write(tmp_path, text.replace("[Lockstoff]", "Lockstoff")), MINI_PARTS)
