"""Tests for the assembly-guide renderer.

Pure-Python tests of the render plan (`render_plan.py`) run everywhere.
The Blender tests render the whole set once per session in --preview mode at a
tiny size (FreeCAD export -> Blender) and skip when Blender is missing.
"""
import json
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

CAD_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CAD_DIR))
import style  # noqa: E402
from montage import load_montage  # noqa: E402
from render_plan import adjust_parts, explode_distance, output_names, plan_jobs  # noqa: E402

SENSE = CAD_DIR / "sense"
MONTAGE = SENSE / "montage.yaml"
PARTS = json.loads((SENSE / "parts.json").read_text(encoding="utf-8"))
STEPS = load_montage(MONTAGE, PARTS)
RUN_RENDER = CAD_DIR / "run_render.sh"
DEFAULT_BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
TEST_ARGS = ["--preview", "--width", "160", "--samples", "1"]


# --- render plan (pure Python) ---------------------------------------------------

@pytest.fixture(scope="module")
def jobs():
    return {j.name: j for j in plan_jobs(STEPS, PARTS)}


def bbox(pid, offset=(0, 0, 0)):
    b = next(p for p in PARTS if p["id"] == pid)["bbox_world_mm"]
    return [a + o for a, o in zip(b["min"], offset)], [a + o for a, o in zip(b["max"], offset)]


def test_output_names_are_deterministic():
    names = output_names(STEPS, PARTS)
    assert names == output_names(STEPS, PARTS)
    assert "montage/titelbild.webp" in names
    assert "montage/produktbild.webp" in names
    assert "montage/explosion.webp" in names
    for s in STEPS:
        assert f"montage/schritt-{s.nr:02d}.webp" in names
    for p in PARTS:
        assert f"montage/teile/{p['id']}.webp" in names
    assert "montage/led-fenster.webp" in names
    assert len(names) == len(set(names)) == 5 + len(STEPS) + len(PARTS)


def test_plan_has_a_job_per_output(jobs):
    assert sorted(jobs) == sorted(output_names(STEPS, PARTS))


def active_of(s):
    joined = list(dict.fromkeys(s.neu + s.bewegt))
    only = style.STEP_OVERRIDES.get(s.nr, {}).get("active")
    return [p for p in joined if only is None or p in only]


def test_step_highlight_and_shown(jobs):
    for s in STEPS:
        job = jobs[f"montage/schritt-{s.nr:02d}.webp"]
        expected = style.STEP_OVERRIDES.get(s.nr, {}).get("highlight", active_of(s))
        assert job.highlight == set(expected)
        assert set(job.shown) == set(s.neu) | set(s.bewegt) | set(s.sichtbar)


def test_cup_is_the_turned_part(jobs):
    for s in STEPS:
        if s.bewegung == "drehen":
            assert jobs[f"montage/schritt-{s.nr:02d}.webp"].highlight == {"becher"}


def test_moving_parts_clear_the_mounted_ones(jobs):
    for s in STEPS:
        job = jobs[f"montage/schritt-{s.nr:02d}.webp"]
        active = active_of(s)
        for pid in set(s.neu) | set(s.bewegt) | set(s.sichtbar):
            if pid not in active:
                assert job.offsets.get(pid, (0, 0, 0)) == (0, 0, 0)
        if not active:
            continue
        offs = {job.offsets[pid] for pid in active}
        assert len(offs) == 1, f"step {s.nr}: active parts must move as one unit"
        off = offs.pop()
        d = sum(o * r for o, r in zip(off, s.richtung))
        if s.bewegung is None:  # just put down: stays in place
            assert d == 0, f"step {s.nr}"
            continue
        neutrals = [p for p in list(s.sichtbar) + s.neu + s.bewegt if p not in active]
        auto = explode_distance(sorted(active), neutrals, s.richtung, adjust_parts(PARTS))
        assert d > 0
        assert d == pytest.approx(style.STEP_OVERRIDES.get(s.nr, {}).get("explode_mm", auto))


def test_explode_distance_leaves_a_gap():
    # becher into standfuss: becher bottom (z 4) must end up above standfuss top (z 24.94)
    d = explode_distance(["becher"], ["standfuss"], (0, 0, 1), PARTS)
    assert 4.0 + d >= 24.94 + style.GAP_MIN_MM - 1e-6
    # electronics into the right housing half along +X
    d = explode_distance(["elektronik"], ["kameragehaeuse_rechts"], (1, 0, 0), PARTS)
    assert -8.8586 + d >= 4.6 + style.GAP_MIN_MM - 1e-6


def test_guide_runs_against_richtung(jobs):
    for s in STEPS:
        job = jobs[f"montage/schritt-{s.nr:02d}.webp"]
        if job.guide is None or not (s.neu or s.bewegt):
            continue  # stand-in arrows (cable tie threading) are fixed in style.STANDINS
        vec = [e - a for a, e in zip(job.guide.start, job.guide.end)]
        along = sum(v * r for v, r in zip(vec, s.richtung))
        if s.abnehmen:
            assert along > 0, f"step {s.nr}: taking off: arrow must point away from the seat"
        else:
            assert along < 0, f"step {s.nr}: guide must point from the offset part back to its seat"


def step_nr(pred):
    return next(s.nr for s in STEPS if pred(s))


def test_standins(jobs):
    def step(nr):
        return jobs[f"montage/schritt-{nr:02d}.webp"]

    tie_nr = step_nr(lambda s: "Kabelbinder" in s.kaufteile)
    assert "kabelbinder" not in step(tie_nr - 1).standins
    tie = step(tie_nr).standins["kabelbinder"]
    assert tie.highlight and "deckelring" not in step(tie_nr).highlight
    assert tie.offset == (0, 0, 0)  # shown in place, threaded through the holder opening
    assert step(tie_nr).guide.start == tuple(style.STANDINS["kabelbinder"]["guide"][0])
    dock = step_nr(lambda s: "staender" in s.bewegt)
    assert not step(dock).standins["kabelbinder"].highlight
    usb_nr = step_nr(lambda s: "USB-C-Kabel" in s.kaufteile)
    assert "usb_c_kabel" not in step(usb_nr - 1).standins
    usb = step(usb_nr).standins["usb_c_kabel"]
    assert usb.highlight
    dist = style.STANDINS["usb_c_kabel"]["explode_mm"]
    assert usb.offset == pytest.approx(tuple(dist * r for r in STEPS[usb_nr - 1].richtung))
    guide = step(usb_nr).guide
    assert guide.end == style.STANDINS["usb_c_kabel"]["mount_point"]
    assert 142.17 < guide.end[2] < 145.38  # the USB-C receptacle, above the SD slot (z < 140)
    assert not step(usb_nr + 1).standins["usb_c_kabel"].highlight
    assert step(dock).standins["usb_c_kabel"].offset == step(dock).offsets["elektronik"]


def test_arrows_only_for_joining_steps(jobs):
    for s in STEPS:
        job = jobs[f"montage/schritt-{s.nr:02d}.webp"]
        if s.bewegung in ("stecken", "schieben", "drehen"):
            assert job.guide is not None, f"step {s.nr}: no arrow"
        else:
            assert job.guide is None and job.rotation is None, f"step {s.nr}: unexpected arrow"


def test_rotation_arrow_goes_around_the_cup(jobs):
    cup = next(p for p in PARTS if p["id"] == "becher")["bbox_world_mm"]
    for s in STEPS:
        job = jobs[f"montage/schritt-{s.nr:02d}.webp"]
        if s.bewegung != "drehen":
            assert job.rotation is None
            continue
        rot = job.rotation
        unscrew_ccw = style.ROTATION["unscrew_ccw_from_above"]
        assert rot.ccw == (unscrew_ccw if s.abnehmen else not unscrew_ccw)
        assert rot.axis == (0.0, 0.0, 1.0)
        assert rot.radius > 29.7  # wider than the cup
        assert abs(rot.center[0]) < 1 and abs(rot.center[1]) < 1
        off = job.offsets["becher"]
        assert cup["min"][2] + off[2] < rot.center[2] < cup["max"][2] + off[2]


def test_lockstoff_step(jobs):
    s = next(s for s in STEPS if "Lockstoff" in s.material)
    job = jobs[f"montage/schritt-{s.nr:02d}.webp"]
    assert job.standins["lockstoff"].highlight and job.guide is None
    assert not jobs[f"montage/schritt-{s.nr + 1:02d}.webp"].standins["lockstoff"].highlight


def test_whole_product_jobs(jobs):
    titel = jobs["montage/titelbild.webp"]
    assert set(titel.shown) == {p["id"] for p in PARTS}
    assert titel.highlight == set(style.TITELBILD["highlight"])
    produkt = jobs["montage/produktbild.webp"]
    assert set(produkt.shown) == {p["id"] for p in PARTS}
    assert produkt.highlight == set(style.PRODUKTBILD["highlight"])
    assert produkt.kind in style.TRANSPARENT_KINDS
    expl = jobs["montage/explosion.webp"]
    assert set(expl.shown) == {p["id"] for p in PARTS} - {"docht"}
    for p in PARTS:
        teil = jobs[f"montage/teile/{p['id']}.webp"]
        assert teil.shown == [p["id"]]


# --- Blender renders --------------------------------------------------------------

def blender() -> str | None:
    cmd = os.environ.get("BLENDER", DEFAULT_BLENDER)
    if Path(cmd).is_file():
        return cmd
    return shutil.which("blender")


def run_render(parts_json: Path, montage: Path, outdir: Path, *extra: str) -> subprocess.CompletedProcess:
    if blender() is None:
        pytest.skip("Blender not found (set BLENDER); skipping render tests")
    env = dict(os.environ, BLENDER=blender())
    return subprocess.run(
        [str(RUN_RENDER), str(parts_json), str(montage), str(outdir), *extra],
        env=env, capture_output=True, text=True, timeout=1800,
    )


@pytest.fixture(scope="session")
def render_dir(export_dir, tmp_path_factory) -> Path:
    if blender() is None:
        pytest.skip("Blender not found (set BLENDER); skipping render tests")
    outdir = tmp_path_factory.mktemp("render") / "de"
    proc = run_render(export_dir / "parts.json", MONTAGE, outdir, *TEST_ARGS)
    assert proc.returncode == 0, f"render failed:\n{proc.stdout[-4000:]}\n{proc.stderr[-4000:]}"
    return outdir


def webp_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    assert data[:4] == b"RIFF" and data[8:12] == b"WEBP", f"{path} is not a WebP file"
    chunk = data[12:16]
    if chunk == b"VP8X":
        w = 1 + int.from_bytes(data[24:27], "little")
        h = 1 + int.from_bytes(data[27:30], "little")
    elif chunk == b"VP8 ":
        w, h = struct.unpack_from("<HH", data, 26)
        w, h = w & 0x3FFF, h & 0x3FFF
    elif chunk == b"VP8L":
        bits = int.from_bytes(data[21:25], "little")
        w, h = (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    else:
        raise AssertionError(f"{path}: unknown WebP chunk {chunk!r}")
    return w, h


def rendered(outdir: Path) -> list[str]:
    return sorted(str(p.relative_to(outdir)) for p in outdir.rglob("*.webp"))


def test_outputs_for_every_step(render_dir):
    for s in STEPS:
        path = render_dir / "montage" / f"schritt-{s.nr:02d}.webp"
        assert path.is_file(), f"missing {path}"
        w, h = webp_size(path)
        assert w == 160 and h == 120
    for name in ("titelbild", "produktbild", "explosion"):
        assert (render_dir / "montage" / f"{name}.webp").is_file()


def test_part_thumbnails_for_every_part(render_dir):
    for p in PARTS:
        path = render_dir / "montage" / "teile" / f"{p['id']}.webp"
        assert path.is_file(), f"missing {path}"
        w, h = webp_size(path)
        assert w == h > 0


def test_images_are_not_blank(render_dir):
    # a blank frame (only background) compresses to almost nothing
    sizes = [p.stat().st_size for p in (render_dir / "montage").glob("schritt-*.webp")]
    assert min(sizes) > 600


def test_missing_part_aborts_with_name(export_dir, tmp_path):
    bad = tmp_path / "montage.yaml"
    assert "neu: [staender]" in MONTAGE.read_text(encoding="utf-8")
    bad.write_text(MONTAGE.read_text(encoding="utf-8").replace("neu: [staender]", "neu: [staender_fehlt]"),
                   encoding="utf-8")
    proc = run_render(export_dir / "parts.json", bad, tmp_path / "out", *TEST_ARGS)
    assert proc.returncode != 0
    assert "staender_fehlt" in proc.stderr
    assert not list((tmp_path / "out").rglob("*.webp"))


def test_missing_glb_aborts_with_name(export_dir, tmp_path):
    parts_dir = tmp_path / "sense"
    shutil.copytree(export_dir, parts_dir)
    (parts_dir / "parts" / "dach.glb").unlink()
    proc = run_render(parts_dir / "parts.json", MONTAGE, tmp_path / "out", *TEST_ARGS)
    assert proc.returncode != 0
    assert "dach" in proc.stderr


def test_rerender_same_filenames(export_dir, render_dir, tmp_path):
    outdir = tmp_path / "de"
    shutil.copytree(render_dir, outdir)
    before = rendered(outdir)
    stale = outdir / "montage" / "schritt-99.webp"
    stale.write_bytes(b"stale")
    proc = run_render(export_dir / "parts.json", MONTAGE, outdir, *TEST_ARGS)
    assert proc.returncode == 0, proc.stderr[-4000:]
    assert rendered(outdir) == before == sorted(output_names(STEPS, PARTS))
    assert not stale.exists()


def test_lockstoff_liquid_spec():
    spec = style.STANDINS["lockstoff"]
    prof = spec["liquid"]["profile"]
    zs, rs = [z for z, _ in prof], [r for _, r in prof]
    assert zs == sorted(zs) and rs == sorted(rs)
    # stays inside the cup's inner wall (23.0 @ z 10, 24.7 @ z 30, 26.8 @ z 48)
    inner = {10.0: 23.0, 30.0: 24.7, 48.0: 26.8}
    for z, r in prof:
        if z in inner:
            assert r < inner[z]
    t0, t1 = spec["stream_taper"]
    assert t0 > t1 > 0  # thicker at the spout
    assert spec["stream"][-1][2] == pytest.approx(zs[-1], abs=1.0)  # ends at the surface
    assert style.LIQUID["ior"] == pytest.approx(1.34) and style.LIQUID["density"] > 0


def test_heatsink_step(jobs):
    """Heatsink is glued through the lid opening right after the housing is closed."""
    nr = step_nr(lambda s: "Kühlkörper" in s.kaufteile)
    closed = STEPS[nr - 2]
    assert "kameragehaeuse_links" in closed.neu  # directly after "Gehäuse schließen"
    job = jobs[f"montage/schritt-{nr:02d}.webp"]
    hs = job.standins["kuehlkoerper"]
    assert hs.highlight and job.highlight == set()  # housing neutral, heatsink accent
    spec = style.STANDINS["kuehlkoerper"]
    assert hs.offset == pytest.approx((0.0, 0.0, spec["explode_mm"]))
    assert job.guide.end == tuple(spec["mount_point"]) and job.guide.start[2] > job.guide.end[2]
    # footprint inside the measured opening of the _Kuehl housing (x -5.27..5.33, y -10.50..-0.10)
    (cx, cy), (sx, sy) = spec["center_xy"], spec["size"]
    assert -5.27 < cx - sx / 2 and cx + sx / 2 < 5.33
    assert -10.50 < cy - sy / 2 and cy + sy / 2 < -0.10
    assert "kuehlkoerper" not in jobs[f"montage/schritt-{nr - 1:02d}.webp"].standins
    for s in STEPS[nr:]:
        later = jobs[f"montage/schritt-{s.nr:02d}.webp"]
        if "elektronik" in later.shown:
            assert not later.standins["kuehlkoerper"].highlight
            assert later.standins["kuehlkoerper"].offset == later.offsets["elektronik"]
    for name in ("titelbild", "produktbild", "explosion"):
        assert "kuehlkoerper" in jobs[f"montage/{name}.webp"].standins


def test_led_window_job(jobs):
    """Close-up of the LED light slits on the side of the camera housing."""
    led = jobs["montage/led-fenster.webp"]
    spec = style.LED_FENSTER
    assert led.kind in style.SIZES and led.kind not in style.TRANSPARENT_KINDS
    assert {"kameragehaeuse_links", "kameragehaeuse_rechts", "staender", "dach"} <= set(led.shown)
    assert led.highlight == set() and led.offsets == {}
    assert led.guide is not None and led.guide_accent
    assert set(led.focus) <= set(led.shown)
    # the arrow ends just outside the slits on the +x wall of the left half
    end = led.guide.end
    slits = spec["slits"]
    assert slits["x"] < end[0] < slits["x"] + 3
    assert slits["y"][0] <= end[1] <= slits["y"][1]
    assert slits["z"][0] <= end[2] <= slits["z"][1]
    housing = next(p for p in PARTS if p["id"] == "kameragehaeuse_links")["bbox_world_mm"]
    assert slits["x"] == pytest.approx(housing["max"][0], abs=0.01)  # slits are in the outer wall
    assert led.view[1] < 0  # from below the roof rim


def test_heatsink_shape_clears_the_roof():
    spec = style.STANDINS["kuehlkoerper"]
    # roof inner surface above the lid opening is at z >= 166.49 (measured)
    assert spec["base_z"] + spec["height"] < 166.49 - 5
    pins_y = spec["size"][1] - spec["cross_grooves"] * spec["groove_mm"]
    assert pins_y > 0 and spec["fins"] * spec["fin_mm"] < spec["size"][0]
    assert spec["mounted_material"] == "anodised" and style.ANODISED["metallic"] > 0


def test_wick_has_its_own_sponge_look():
    look = style.PART_LOOKS["docht"]
    assert look == {"mounted": "docht", "highlight": "docht_accent"}
    assert style.PART_LOOKS["becher"]["mounted"] == "becher_clear"
    assert style.DOCHT["color"].startswith("#") and style.DOCHT["roughness"] > 0.8
    assert 3.0 <= style.DOCHT["cell_mm"] <= 4.0  # raised diamonds ~3-4 mm (owner's photo)


def test_soft_wick_stays_straight_in_the_slot_and_clear_of_the_cup():
    spec = style.SOFT_PARTS["docht"]
    lid = next(p for p in PARTS if p["id"] == "becherdeckel")["bbox_world_mm"]
    assert spec["straight_above_z"] < lid["min"][2]  # straight through the lid slot
    half_x, half_y = 5.0, 2.0
    reach_y = half_y * (1 + spec["thickness_var"]) + spec["sag_mm"] + spec["s_bend_mm"]
    reach_x = half_x * (1 + spec["edge_var"]) + spec["lateral_mm"]
    assert max(reach_x, reach_y) < 22.5  # cup inner radius near the bottom


def test_wick_top_4_to_5_mm_above_the_lid_and_bottom_stays_in_the_cup():
    from render_plan import adjust_parts, remap_z
    adj = {p["id"]: p for p in adjust_parts(PARTS)}
    lid_top = adj["becherdeckel"]["bbox_world_mm"]["max"][2]
    wick = adj["docht"]["bbox_world_mm"]
    assert 4.0 <= wick["max"][2] - lid_top <= 5.0
    raw = next(p for p in PARTS if p["id"] == "docht")["bbox_world_mm"]
    assert wick["min"][2] == raw["min"][2]          # not through the cup floor
    rng, straight = style.PART_Z_RANGE["docht"], style.SOFT_PARTS["docht"]["straight_above_z"]
    zmin, zmax = raw["min"][2], raw["max"][2]
    assert remap_z(zmax, zmin, zmax, rng, straight) == pytest.approx(rng["top_z"])
    assert remap_z(zmin, zmin, zmax, rng, straight) == pytest.approx(rng["bottom_z"])
    # straight part (through the slot) is only shifted, not compressed
    shift = rng["top_z"] - zmax
    for z in (straight - shift + 0.1, 70.0, 80.0):
        assert remap_z(z, zmin, zmax, rng, straight) == pytest.approx(z + shift)
    assert straight < adj["becherdeckel"]["bbox_world_mm"]["min"][2]


def test_wick_step_arrow_ends_at_the_rendered_wick():
    nr = next(s.nr for s in STEPS if "docht" in s.neu)
    job = plan_jobs(STEPS, PARTS)
    job = {j.name: j for j in job}[f"montage/schritt-{nr:02d}.webp"]
    top = style.PART_Z_RANGE["docht"]["top_z"] + job.offsets["docht"][2]
    assert job.guide.start[2] == pytest.approx(top)


def test_product_image_without_bait_behind_the_clear_cup(jobs):
    assert "lockstoff" not in jobs["montage/produktbild.webp"].standins
    assert "lockstoff" in jobs["montage/titelbild.webp"].standins
    cup = style.CLEAR_CUP
    assert 0.85 <= cup["transmission"] <= 0.95 and cup["ior"] == pytest.approx(1.49)


def test_antenna_step_after_closing_and_mounted_later(jobs):
    nr = next(s.nr for s in STEPS if "WLAN-Antenne" in s.kaufteile)
    closed = next(s.nr for s in STEPS if "kameragehaeuse_links" in s.neu)
    assert closed < nr <= closed + 2                     # right after closing (after the heatsink)
    job = jobs[f"montage/schritt-{nr:02d}.webp"]
    ant = job.standins["antenne"]
    spec = style.STANDINS["antenne"]
    assert ant.highlight and job.highlight == set() and job.guide is not None
    assert job.guide.end == tuple(spec["mount_point"])
    # the patch stands in the measured clip slot (y -20.15 .. -19.35, floor z 138.5)
    assert -20.15 < spec["patch_y"] - spec["patch_thickness"] / 2
    assert spec["patch_y"] + spec["patch_thickness"] / 2 < -19.35
    assert spec["patch_z"][0] == pytest.approx(138.5)
    assert spec["patch_z"][1] - spec["mount_point"][2] < spec["patch_z"][1] - spec["patch_z"][0]
    for s in STEPS[nr:]:
        later = jobs[f"montage/schritt-{s.nr:02d}.webp"]
        if "kameragehaeuse_rechts" in later.shown:
            assert not later.standins["antenne"].highlight
    assert "antenne" not in jobs["montage/explosion.webp"].standins


def test_finished_empty_image_closes_the_assembly_guide(jobs):
    """End of montage.md: the assembled product, all neutral, cup still empty
    (the bait is filled in after the software setup, on lockstoff.md)."""
    assert "montage/fertig-leer.webp" in output_names(STEPS, PARTS)
    job = jobs["montage/fertig-leer.webp"]
    assert set(job.shown) == {p["id"] for p in PARTS}
    assert job.highlight == set()
    assert "lockstoff" not in job.standins
    assert "docht" in job.standins or "docht" in job.shown
    assert job.view == tuple(style.FERTIG_LEER["view"])
    assert job.kind not in style.TRANSPARENT_KINDS
