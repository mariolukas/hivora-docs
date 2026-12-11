"""Tests for the FreeCAD -> glTF export of the Hivora Sense assembly."""
import json
from pathlib import Path

from conftest import CAD_DIR, read_glb_positions, run_export

EXPECTED_IDS = {
    "standfuss", "becher", "docht", "becherdeckel", "deckelring", "staender",
    "kameragehaeuse_links", "kameragehaeuse_rechts", "dach", "elektronik",
}
REQUIRED_KEYS = {"id", "label", "datei", "glb", "placement", "bbox_mm", "bbox_world_mm", "anzahl"}


def by_id(parts):
    return {p["id"]: p for p in parts}


def test_expected_parts_present(parts):
    assert EXPECTED_IDS <= set(by_id(parts))
    assert len({p["id"] for p in parts}) == len(parts), "ids must be unique"
    for p in parts:
        assert REQUIRED_KEYS <= set(p), p["id"]
        assert p["id"].isascii() and p["id"] == p["id"].lower()
        assert p["anzahl"] >= 1


def test_hidden_helper_bodies_skipped(parts):
    assert not any("werkzeug" in p["id"] for p in parts)


def test_deckelring_standard_and_housing_variant(parts):
    p = by_id(parts)
    assert p["deckelring"]["datei"].endswith("Deckelring_Standard.FCStd")
    # heatsink housing (_Kuehl) is the standard, relinked by --replace
    assert p["kameragehaeuse_links"]["datei"].endswith("Kameragehaeuse_Rast_liegend_Kuehl.FCStd")
    assert p["kameragehaeuse_rechts"]["datei"].endswith("Kameragehaeuse_Rast_liegend_Kuehl.FCStd")


def test_no_absolute_paths(parts):
    for p in parts:
        assert not Path(p["datei"]).is_absolute()
        assert not Path(p["glb"]).is_absolute()


def test_glb_files_exist_and_nonempty(parts, export_dir):
    for p in parts:
        glb = export_dir / p["glb"]
        assert glb.is_file(), glb
        assert glb.stat().st_size > 200, glb
        assert len(read_glb_positions(glb)) > 3


def test_placements_from_assembly(parts):
    p = by_id(parts)
    z = {k: p[k]["placement"][2][3] for k in p}
    assert z["standfuss"] < z["becher"] < z["dach"]
    assert abs(z["standfuss"] - 0.0) < 1e-6
    assert abs(z["becher"] - 4.0) < 1e-6
    assert abs(z["becherdeckel"] - 62.0) < 1e-6
    assert abs(z["deckelring"] - 65.0) < 1e-6
    assert abs(z["staender"] - 65.0) < 1e-6
    assert abs(z["kameragehaeuse_links"] - 130.5) < 1e-6
    assert abs(z["dach"] - 133.8) < 1e-6
    # world bboxes follow the same stacking order
    zmin = {k: p[k]["bbox_world_mm"]["min"][2] for k in p}
    assert zmin["standfuss"] < zmin["becherdeckel"] < zmin["kameragehaeuse_links"] < p["dach"]["bbox_world_mm"]["max"][2]


def test_glb_is_in_world_coordinates_meters(parts, export_dir):
    """Convention: GLB vertices are world coordinates in meters, glTF Y-up."""
    for p in parts:
        # glTF is Y-up: FreeCAD (x, y, z) == glTF (x, -z, y)
        pts = [(gx, -gz, gy) for gx, gy, gz in read_glb_positions(export_dir / p["glb"])]
        lo = [min(v[i] for v in pts) * 1000.0 for i in range(3)]
        hi = [max(v[i] for v in pts) * 1000.0 for i in range(3)]
        for i in range(3):
            assert abs(lo[i] - p["bbox_world_mm"]["min"][i]) < 0.2, (p["id"], i, lo, p["bbox_world_mm"])
            assert abs(hi[i] - p["bbox_world_mm"]["max"][i]) < 0.2, (p["id"], i, hi, p["bbox_world_mm"])
            assert abs((hi[i] - lo[i]) - p["bbox_mm"][i]) < 0.3


def test_reference_parts_json_matches_export(parts):
    """The committed reference must match a fresh export (ids, files, placements)."""
    ref = json.loads((CAD_DIR / "sense" / "parts.json").read_text(encoding="utf-8"))
    assert [p["id"] for p in ref] == [p["id"] for p in parts]
    for r, p in zip(ref, parts):
        assert r["datei"] == p["datei"] and r["glb"] == p["glb"] and r["anzahl"] == p["anzahl"]
        for a, b in zip(sum(r["placement"], []), sum(p["placement"], [])):
            assert abs(a - b) < 1e-6


def test_ids_stable_across_runs(parts, tmp_path):
    second = run_export(tmp_path / "sense")
    assert [p["id"] for p in second] == [p["id"] for p in parts]


def test_stale_output_is_removed(tmp_path):
    outdir = tmp_path / "sense"
    (outdir / "parts").mkdir(parents=True)
    stray = outdir / "parts" / "old_renamed_part.glb"
    stray.write_bytes(b"ghost")
    keep = outdir / "notes.txt"  # files outside parts/ that are not ours stay
    keep.write_text("x")
    run_export(outdir)
    assert not stray.exists()
    assert keep.exists()
    assert (outdir / "parts" / "standfuss.glb").is_file()


def test_missing_cad_root_gives_clear_error(tmp_path):
    import os
    import subprocess
    from conftest import RUN_EXPORT, ASSEMBLY
    env = dict(os.environ, HIVORA_CAD_ROOT=str(tmp_path / "nope"))
    proc = subprocess.run([str(RUN_EXPORT), ASSEMBLY, str(tmp_path / "o")],
                          env=env, capture_output=True, text=True)
    assert proc.returncode != 0
    assert "HIVORA_CAD_ROOT" in proc.stderr and "not found" in proc.stderr


def test_without_replace_the_assembly_keeps_its_own_links(tmp_path):
    from conftest import ASSEMBLY
    p = by_id(run_export(tmp_path / "sense", [ASSEMBLY]))
    assert p["kameragehaeuse_links"]["datei"].endswith("Kameragehaeuse_Rast_liegend.FCStd")


def test_replace_of_a_file_no_link_uses_fails(tmp_path):
    import os
    import subprocess
    from conftest import ASSEMBLY, RUN_EXPORT, cad_root, freecadcmd
    if freecadcmd() is None or not (cad_root() / ASSEMBLY).is_file():
        import pytest
        pytest.skip("FreeCAD or CAD sources missing")
    env = dict(os.environ, HIVORA_CAD_ROOT=str(cad_root()), FREECADCMD=freecadcmd())
    proc = subprocess.run([str(RUN_EXPORT), "--replace", "Nope.FCStd=Other.FCStd", ASSEMBLY,
                           str(tmp_path / "o")], env=env, capture_output=True, text=True)
    assert proc.returncode != 0
    assert "Nope.FCStd" in proc.stderr
