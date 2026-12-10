"""Tests for the hivora_rag export (chunks.jsonl)."""

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "docs" / "_ext"))
sys.path.insert(0, str(Path(__file__).parent))

from test_build import DOCS, sphinx_build  # noqa: E402

FRONTMATTER = (
    "---\nprodukt: sense\nthema: Test\ngilt_fuer: V300\n"
    'zusammenfassung: "Summary."\nstand: 2026-12-10\n---\n\n'
)


def build(tmp_path, pages: dict[str, str], language="de", extra_conf=""):
    src = tmp_path / "src"
    src.mkdir()
    (src / "conf.py").write_text(
        f"import sys\nsys.path.insert(0, {str(REPO / 'docs' / '_ext')!r})\n"
        "extensions = ['myst_parser', 'hivora_meta', 'hivora_rag']\n"
        f"language = {language!r}\nmyst_heading_anchors = 3\n"
        "html_baseurl = 'https://example.org/de/latest/'\n" + extra_conf,
        encoding="utf-8",
    )
    for name, body in pages.items():
        # A page that brings its own frontmatter is written as is.
        text = body if body.startswith("---\n") else FRONTMATTER + body
        (src / name).write_text(text, encoding="utf-8")
    out = tmp_path / "html"
    result = sphinx_build(src, out)
    assert result.returncode == 0, result.stderr
    lines = (out / "_rag" / "chunks.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines], out


def test_one_chunk_per_h2(tmp_path):
    chunks, _ = build(
        tmp_path,
        {"index.md": "# Seite\n\nIntro.\n\n## Eins\n\nText eins.\n\n### Tief\n\nTiefer Text.\n\n## Zwei\n\nText zwei.\n"},
    )
    assert [c["abschnitt"] for c in chunks] == ["", "Eins", "Zwei"]
    eins = chunks[1]
    assert "Text eins." in eins["text"] and "Tiefer Text." in eins["text"]
    assert "Eins" not in eins["text"].split("\n")
    assert chunks[0]["text"] == "Intro."
    assert eins["titel"] == "Seite"
    assert eins["sprache"] == "de"
    assert eins["produkt"] == "sense" and eins["gilt_fuer"] == "V300"
    assert eins["stand"] == "2026-12-10" and eins["zusammenfassung"] == "Summary."


def test_duplicate_h2_ids_unique_and_match_html_anchors(tmp_path):
    chunks, out = build(
        tmp_path,
        {"index.md": "# Seite\n\n## Fehlersuche\n\nA.\n\n## Fehlersuche\n\nB.\n"},
    )
    ids = [c["id"] for c in chunks]
    assert len(set(ids)) == len(ids) == 2
    html = (out / "index.html").read_text(encoding="utf-8")
    for c in chunks:
        anchor = c["id"].split("#", 1)[1]
        assert f'id="{anchor}"' in html


def test_umlaut_heading_anchor(tmp_path):
    chunks, out = build(
        tmp_path, {"index.md": "# Seite\n\n## Stromversorgung prüfen\n\nText.\n"}
    )
    anchor = chunks[0]["id"].split("#", 1)[1]
    assert f'id="{anchor}"' in (out / "index.html").read_text(encoding="utf-8")


def test_url_is_base_plus_page_and_anchor(tmp_path):
    chunks, _ = build(tmp_path, {"index.md": "# Seite\n\nIntro.\n\n## Eins\n\nText.\n"})
    intro, eins = chunks
    # The intro chunk is anchored at the page's top section (H1).
    assert intro["id"] == "index#seite"
    assert intro["url"] == "https://example.org/de/latest/index.html#seite"
    assert eins["url"] == "https://example.org/de/latest/index.html#" + eins["id"].split("#")[1]


def test_image_alt_text_in_chunk_text(tmp_path):
    img = REPO / "docs" / "_static" / "hivora-logo.svg"
    chunks, _ = build(
        tmp_path,
        {"index.md": f"# Seite\n\n## Bild\n\nDavor.\n\n![Der Alt-Text]({img})\n"},
    )
    assert "Der Alt-Text" in chunks[0]["text"]


def test_toctree_child_pages_included(tmp_path):
    chunks, _ = build(
        tmp_path,
        {
            "index.md": "# Seite\n\nIntro.\n\n```{toctree}\nhidden.md\n```\n",
            "hidden.md": "# Versteckt\n\nText.\n",
        },
    )
    assert {c["id"].split("#")[0] for c in chunks} == {"index", "hidden"}


def test_orphan_pages_excluded(tmp_path):
    orphan = FRONTMATTER.replace("---\n", "---\norphan: true\n", 1) + "# Waise\n\nText.\n"
    chunks, _ = build(
        tmp_path,
        {"index.md": "# Seite\n\nIntro.\n", "waise.md": orphan},
    )
    assert {c["id"].split("#")[0] for c in chunks} == {"index"}


def test_doc_link_text_not_path_in_chunk(tmp_path):
    chunks, _ = build(
        tmp_path,
        {
            "index.md": "# Seite\n\n## Links\n\nSiehe {doc}`ziel`.\n\n"
            "```{toctree}\nziel.md\n```\n",
            "ziel.md": "# Zielseite\n\nText.\n",
        },
    )
    links = next(c for c in chunks if c["abschnitt"] == "Links")
    assert "Siehe Zielseite." in links["text"]
    assert "ziel." not in links["text"].replace("Zielseite", "")


def test_visible_toctree_titles_not_in_chunk(tmp_path):
    # A visible toctree resolves to a bullet list of child page titles; the
    # navigation must not leak into the section text.
    chunks, _ = build(
        tmp_path,
        {
            "index.md": "# Seite\n\n## Inhalt\n\nEinleitung.\n\n"
            "```{toctree}\n:caption: Navigation\nkind.md\n```\n",
            "kind.md": "# Kindseite Titelmarker\n\nText.\n",
        },
    )
    inhalt = next(c for c in chunks if c["abschnitt"] == "Inhalt")
    assert "Einleitung." in inhalt["text"]
    assert "Titelmarker" not in inhalt["text"]
    assert "Navigation" not in inhalt["text"]


def test_raw_html_excluded_from_chunk(tmp_path):
    chunks, _ = build(
        tmp_path,
        {"index.md": "# Seite\n\n## Roh\n\nSichtbar.\n\n<div class=\"geheim\">RAWMARKER</div>\n"},
    )
    roh = next(c for c in chunks if c["abschnitt"] == "Roh")
    assert "Sichtbar." in roh["text"]
    assert "RAWMARKER" not in roh["text"] and "<div" not in roh["text"]


def test_en_build_has_english_text_and_language_en(tmp_path):
    result = sphinx_build(DOCS, tmp_path / "html", "-D", "language=en")
    assert result.returncode == 0, result.stderr
    lines = (tmp_path / "html" / "_rag" / "chunks.jsonl").read_text(encoding="utf-8").splitlines()
    chunks = [json.loads(line) for line in lines]
    assert chunks and {c["sprache"] for c in chunks} == {"en"}
    assert all(c["url"].startswith("https://docs.hivora.eu/en/latest/") for c in chunks)
    # Translated text and translated image alt text, not the German source.
    index_text = "\n".join(c["text"] for c in chunks if c["id"].startswith("index#"))
    assert "The three building blocks of Hivora" in index_text
    assert "Hivora Überblick" not in index_text
