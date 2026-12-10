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
from render_plan import explode_distance, output_names, plan_jobs  # noqa: E402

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
    assert "montage/explosion.webp" in names
    for s in STEPS:
        assert f"montage/schritt-{s.nr:02d}.webp" in names
    for p in PARTS:
        assert f"montage/teile/{p['id']}.webp" in names
    assert len(names) == len(set(names)) == 2 + len(STEPS) + len(PARTS)


def test_plan_has_a_job_per_output(jobs):
    assert sorted(jobs) == sorted(output_names(STEPS, PARTS))


def test_step_highlight_and_shown(jobs):
    for s in STEPS:
        job = jobs[f"montage/schritt-{s.nr:02d}.webp"]
        assert job.highlight == set(s.neu) | set(s.bewegt)
        assert set(job.shown) == set(s.neu) | set(s.bewegt) | set(s.sichtbar)


def test_moving_parts_clear_the_mounted_ones(jobs):
    for s in STEPS:
        job = jobs[f"montage/schritt-{s.nr:02d}.webp"]
        active = set(s.neu) | set(s.bewegt)
        for pid in s.sichtbar:
            assert job.offsets.get(pid, (0, 0, 0)) == (0, 0, 0)
        if not active:
            continue
        offs = {job.offsets[pid] for pid in active}
        assert len(offs) == 1, f"step {s.nr}: active parts must move as one unit"
        off = offs.pop()
        d = sum(o * r for o, r in zip(off, s.richtung))
        assert d > 0
        auto = explode_distance(sorted(active), s.sichtbar, s.richtung, PARTS)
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
        if job.guide is None:
            continue
        vec = [e - a for a, e in zip(job.guide.start, job.guide.end)]
        along = sum(v * r for v, r in zip(vec, s.richtung))
        if s.abnehmen:
            assert along > 0, f"step {s.nr}: taking off: arrow must point away from the seat"
        elif job.standins.get("lockstoff") and job.standins["lockstoff"].highlight:
            continue  # pouring arrow, fixed in style.STANDINS
        else:
            assert along < 0, f"step {s.nr}: guide must point from the offset part back to its seat"


def test_standins(jobs):
    def step(nr):
        return jobs[f"montage/schritt-{nr:02d}.webp"]

    assert "kabelbinder" not in step(4).standins
    tie = step(5).standins["kabelbinder"]
    assert tie.highlight and "deckelring" not in step(5).highlight
    assert tie.offset == pytest.approx(tuple(style.STANDIN_EXPLODE_MM * r for r in STEPS[4].richtung))
    assert not step(13).standins["kabelbinder"].highlight
    assert "usb_c_kabel" not in step(10).standins
    usb = step(11).standins["usb_c_kabel"]
    assert usb.highlight
    assert usb.offset == pytest.approx(tuple(style.STANDIN_EXPLODE_MM * r for r in STEPS[10].richtung))
    assert step(11).guide is not None
    assert not step(12).standins["usb_c_kabel"].highlight
    assert step(13).standins["usb_c_kabel"].offset == step(13).offsets["elektronik"]


def test_every_step_with_content_has_an_arrow(jobs):
    for s in STEPS:
        job = jobs[f"montage/schritt-{s.nr:02d}.webp"]
        assert job.guide is not None, f"step {s.nr}: no arrow"


def test_rotation_arrow_for_drehen(jobs):
    for s in STEPS:
        job = jobs[f"montage/schritt-{s.nr:02d}.webp"]
        if s.bewegung != "drehen":
            assert job.rotation is None
            continue
        rot = job.rotation
        assert rot is not None and rot.ccw == s.abnehmen
        assert rot.axis == s.richtung
        assert rot.radius > 31.0  # wider than the lid (becherdeckel, r 31)
        assert abs(rot.center[0]) < 1 and abs(rot.center[1]) < 1


def test_lockstoff_step(jobs):
    s = next(s for s in STEPS if "Lockstoff" in s.kaufteile)
    job = jobs[f"montage/schritt-{s.nr:02d}.webp"]
    assert job.standins["lockstoff"].highlight
    assert job.guide.start == tuple(style.STANDINS["lockstoff"]["guide"][0])
    assert not jobs[f"montage/schritt-{s.nr + 1:02d}.webp"].standins["lockstoff"].highlight


def test_whole_product_jobs(jobs):
    titel = jobs["montage/titelbild.webp"]
    assert set(titel.shown) == {p["id"] for p in PARTS}
    assert titel.highlight == set(style.TITELBILD["highlight"])
    expl = jobs["montage/explosion.webp"]
    assert set(expl.shown) == {p["id"] for p in PARTS}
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
    for name in ("titelbild", "explosion"):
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
    bad.write_text(MONTAGE.read_text(encoding="utf-8").replace("neu: [docht]", "neu: [docht_fehlt]"),
                   encoding="utf-8")
    proc = run_render(export_dir / "parts.json", bad, tmp_path / "out", *TEST_ARGS)
    assert proc.returncode != 0
    assert "docht_fehlt" in proc.stderr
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
