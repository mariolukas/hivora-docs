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


def _image_srcs(src: Path, out: Path, language: str, markdown: str) -> list[str]:
    (src / "imagetest.md").write_text(
        "---\norphan: true\n---\n\n# Image test\n\n" + markdown, encoding="utf-8"
    )
    result = sphinx_build(src, out, "-D", f"language={language}")
    assert result.returncode == 0, result.stderr
    assert "image file not readable" not in result.stderr, result.stderr
    html = (out / "imagetest.html").read_text(encoding="utf-8")
    srcs = [s for s in re.findall(r'<img[^>]*src="([^"]+)"', html) if "_static" not in s]
    assert srcs, html
    for img in srcs:
        assert (out / img).is_file(), f"{img} missing from the {language} output"
    return srcs


@pytest.fixture
def subfolder_docs(tmp_path):
    """Docs copy with a subfolder image in de/ and en/ and one in de/ only."""
    src = tmp_path / "docs"
    shutil.copytree(DOCS, src, ignore=shutil.ignore_patterns("_build"))
    logo = DOCS / "_static" / "hivora-logo.svg"
    for lang in ("de", "en"):
        target = src / "_assets" / "sense" / lang / "sub" / "both.svg"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(logo.read_text(encoding="utf-8").replace("<svg", f"<svg data-lang=\"{lang}\"", 1), encoding="utf-8")
    shutil.copy(logo, src / "_assets" / "sense" / "de" / "sub" / "german-only.svg")
    return src


SUBFOLDER_MD = (
    "![Both languages](/_assets/sense/sub/both.svg)\n\n"
    "![German only](/_assets/sense/sub/german-only.svg)\n"
)


@pytest.mark.parametrize("language", ["de", "en"])
def test_subfolder_image_uses_language_variant(tmp_path, subfolder_docs, language):
    out = tmp_path / "html"
    srcs = _image_srcs(subfolder_docs, out, language, SUBFOLDER_MD)
    both = next(s for s in srcs if "both" in s)
    assert f'data-lang="{language}"' in (out / both).read_text(encoding="utf-8")


def test_subfolder_image_falls_back_to_de_in_en(tmp_path, subfolder_docs):
    out = tmp_path / "html"
    srcs = _image_srcs(subfolder_docs, out, "en", SUBFOLDER_MD)
    assert any("german-only" in s for s in srcs)


def test_flat_cloud_image_uses_en_variant(tmp_path):
    """Flat paths keep working: an EN Cloud screenshot is used in the EN build."""
    en_dir = DOCS / "_assets" / "cloud" / "en"
    name = sorted(p.name for p in en_dir.iterdir() if p.suffix == ".webp")[0]
    src = tmp_path / "docs"
    shutil.copytree(DOCS, src, ignore=shutil.ignore_patterns("_build"))
    out = tmp_path / "html"
    srcs = _image_srcs(src, out, "en", f"![Cloud](/_assets/cloud/{name})\n")
    assert (out / srcs[0]).read_bytes() == (en_dir / name).read_bytes()
