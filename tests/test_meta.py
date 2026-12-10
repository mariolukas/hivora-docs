"""Tests for the hivora_meta frontmatter check."""

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "docs" / "_ext"))
sys.path.insert(0, str(Path(__file__).parent))

from hivora_meta import check_metadata  # noqa: E402
from test_build import sphinx_build  # noqa: E402

VALID = {"produkt": "sense", "zusammenfassung": "Text.", "stand": "2026-12-10"}


def test_valid_metadata_has_no_problems():
    assert check_metadata("sense/montage", VALID) == []


def test_date_object_is_accepted():
    import datetime

    assert check_metadata("a", {**VALID, "stand": datetime.date(2026, 12, 10)}) == []


def test_missing_field_reported():
    assert check_metadata("sense/montage", {"produkt": "sense"}) == [
        "sense/montage: missing field 'zusammenfassung'",
        "sense/montage: missing field 'stand'",
    ]


def test_invalid_produkt():
    problems = check_metadata("a", {**VALID, "produkt": "web"})
    assert any("invalid produkt 'web'" in p for p in problems)


def test_invalid_stand():
    problems = check_metadata("a", {**VALID, "stand": "gestern"})
    assert any("stand" in p for p in problems)


def test_build_warns_for_page_without_frontmatter(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "conf.py").write_text(
        f"import sys\nsys.path.insert(0, {str(REPO / 'docs' / '_ext')!r})\n"
        "extensions = ['myst_parser', 'hivora_meta']\n",
        encoding="utf-8",
    )
    (src / "index.md").write_text("# Without frontmatter\n", encoding="utf-8")
    result = sphinx_build(src, tmp_path / "html")
    assert "index: missing field 'produkt'" in result.stderr, result.stderr


def test_german_build_keeps_zusammenfassung_out_of_page(tmp_path):
    # docutils maps the German field name to "abstract" and would render it.
    src = tmp_path / "src"
    src.mkdir()
    (src / "conf.py").write_text(
        f"import sys\nsys.path.insert(0, {str(REPO / 'docs' / '_ext')!r})\n"
        "extensions = ['myst_parser', 'hivora_meta']\nlanguage = 'de'\n",
        encoding="utf-8",
    )
    (src / "index.md").write_text(
        "---\nprodukt: sense\n"
        'zusammenfassung: "Unique summary text."\n'
        'stand: "2026-12-10"\n---\n\n# Title\n',
        encoding="utf-8",
    )
    result = sphinx_build(src, tmp_path / "html")
    assert "missing field" not in result.stderr, result.stderr
    html = (tmp_path / "html" / "index.html").read_text(encoding="utf-8")
    assert "Unique summary text." not in html


def _meta_project(tmp_path, language):
    src = tmp_path / "src"
    src.mkdir()
    (src / "conf.py").write_text(
        f"import sys\nsys.path.insert(0, {str(REPO / 'docs' / '_ext')!r})\n"
        f"extensions = ['myst_parser', 'hivora_meta']\nlanguage = {language!r}\n",
        encoding="utf-8",
    )
    (src / "index.md").write_text(
        "---\nprodukt: sense\n"
        'zusammenfassung: "Wie **starte** ich `Hivora` und [hier](https://x.y) mehr?"\n'
        'stand: "2026-12-10"\n---\n\n# Title\n',
        encoding="utf-8",
    )
    return src


def _metadata(tmp_path, language):
    from sphinx.application import Sphinx

    src = _meta_project(tmp_path, language)
    app = Sphinx(str(src), str(src), str(tmp_path / "out"), str(tmp_path / "doctrees"), "html", status=None, warning=None)
    app.build()
    return app.env.metadata["index"]


def test_zusammenfassung_is_plain_text_in_de(tmp_path):
    assert _metadata(tmp_path, "de")["zusammenfassung"] == "Wie starte ich Hivora und hier mehr?"


def test_zusammenfassung_is_plain_text_in_en(tmp_path):
    assert _metadata(tmp_path, "en")["zusammenfassung"] == "Wie starte ich Hivora und hier mehr?"
