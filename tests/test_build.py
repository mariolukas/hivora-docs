"""Build tests for the Hivora handbook (Sphinx + MyST)."""

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
DOCS = REPO / "docs"
SPHINX_BUILD = Path(sys.executable).parent / "sphinx-build"


def sphinx_build(srcdir: Path, outdir: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(SPHINX_BUILD), "-b", "html", "-q", *extra, str(srcdir), str(outdir)],
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize("language", ["de", "en"])
def test_html_builds_de_and_en(tmp_path, language):
    result = sphinx_build(DOCS, tmp_path / "html", "-D", f"language={language}")
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "html" / "index.html").exists()
    # Missing images (e.g. a broken language fallback) must not occur.
    assert "image file not readable" not in result.stderr, result.stderr


def test_en_falls_back_to_de_image(tmp_path):
    src = tmp_path / "docs"
    shutil.copytree(DOCS, src, ignore=shutil.ignore_patterns("_build"))
    german_only = src / "_assets" / "sense" / "de" / "german-only.svg"
    german_only.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(DOCS / "_static" / "hivora-logo.svg", german_only)
    (src / "imagetest.md").write_text(
        "---\norphan: true\n---\n\n# Image test\n\n"
        "![German-only image](/_assets/sense/german-only.svg)\n",
        encoding="utf-8",
    )

    out = tmp_path / "html"
    result = sphinx_build(src, out, "-D", "language=en")
    assert result.returncode == 0, result.stderr

    html = (out / "imagetest.html").read_text(encoding="utf-8")
    srcs = re.findall(r'<img[^>]*src="([^"]+)"', html)
    assert srcs, html
    for img in srcs:
        assert (out / img).is_file(), f"{img} missing from the EN output"


def test_no_rst_sources_left():
    rst = [p for p in DOCS.glob("**/*.rst") if "_build" not in p.parts]
    assert rst == []
