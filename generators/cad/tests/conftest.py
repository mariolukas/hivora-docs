"""Shared fixtures for the CAD export tests.

The export runs once per test session (it takes a while) via run_export.sh.
Tests that need it are skipped when FreeCAD or the CAD sources are missing.
"""
import json
import os
import shutil
import struct
import subprocess
from pathlib import Path

import pytest

CAD_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = CAD_DIR.parents[1]
RUN_EXPORT = CAD_DIR / "run_export.sh"
ASSEMBLY = "PartDesign_Neuaufbau/Variante_Rastung_liegend/Hivora_Sense_Assembly_Rast_liegend.FCStd"
# The heatsink camera housing (_Kuehl) is the standard; the assembly still links
# the plain housing, so the export relinks it (same command as in README.md).
_PARTS = "PartDesign_Neuaufbau/Variante_Rastung_liegend/Einzelteile/"
HOUSING_PLAIN = _PARTS + "Kameragehaeuse_Rast_liegend.FCStd"
HOUSING_KUEHL = _PARTS + "Kameragehaeuse_Rast_liegend_Kuehl.FCStd"
EXPORT_ARGS = ["--replace", f"{HOUSING_PLAIN}={HOUSING_KUEHL}", ASSEMBLY]
DEFAULT_FREECADCMD = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"


def cad_root() -> Path:
    return Path(os.environ.get("HIVORA_CAD_ROOT", REPO_ROOT.parent / "hivora-sense" / "3D_Files")).resolve()


def freecadcmd() -> str | None:
    cmd = os.environ.get("FREECADCMD", DEFAULT_FREECADCMD)
    if Path(cmd).is_file():
        return cmd
    return shutil.which("freecadcmd")


def run_export(outdir: Path, args: list[str] | None = None) -> list[dict]:
    if freecadcmd() is None:
        pytest.skip("freecadcmd not found (set FREECADCMD); skipping CAD export tests")
    if not (cad_root() / ASSEMBLY).is_file():
        pytest.skip(f"CAD sources not found under {cad_root()} (set HIVORA_CAD_ROOT)")
    env = dict(os.environ, HIVORA_CAD_ROOT=str(cad_root()), FREECADCMD=freecadcmd())
    proc = subprocess.run(
        [str(RUN_EXPORT), *(EXPORT_ARGS if args is None else args), str(outdir)],
        env=env, capture_output=True, text=True, timeout=1800,
    )
    assert proc.returncode == 0, f"export failed:\n{proc.stdout[-4000:]}\n{proc.stderr[-4000:]}"
    return json.loads((outdir / "parts.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def export_dir(tmp_path_factory) -> Path:
    outdir = tmp_path_factory.mktemp("cad_export") / "sense"
    run_export(outdir)
    return outdir


@pytest.fixture(scope="session")
def parts(export_dir) -> list[dict]:
    return json.loads((export_dir / "parts.json").read_text(encoding="utf-8"))


def read_glb_positions(path: Path) -> list[tuple[float, float, float]]:
    """Minimal GLB reader: returns all POSITION vertices of all primitives."""
    data = path.read_bytes()
    magic, version, _length = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and version == 2
    json_len, json_type = struct.unpack_from("<I4s", data, 12)
    assert json_type == b"JSON"
    gltf = json.loads(data[20:20 + json_len])
    off = 20 + json_len
    bin_len, bin_type = struct.unpack_from("<I4s", data, off)
    assert bin_type == b"BIN\x00"
    binary = data[off + 8: off + 8 + bin_len]
    out = []
    for mesh in gltf["meshes"]:
        for prim in mesh["primitives"]:
            acc = gltf["accessors"][prim["attributes"]["POSITION"]]
            view = gltf["bufferViews"][acc["bufferView"]]
            start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
            assert acc["componentType"] == 5126 and acc["type"] == "VEC3"
            out.extend(struct.iter_unpack("<3f", binary[start:start + 12 * acc["count"]]))
    return out
