"""Tests for the English translation (gettext catalogs) and translated summaries."""

import json
import pickle
import re
import subprocess
import sys
from pathlib import Path

import polib
import pytest
import yaml

from test_build import DOCS, REPO, SPHINX_BUILD, sphinx_build

LOCALE = DOCS / "locale"
EN_MESSAGES = LOCALE / "en" / "LC_MESSAGES"
PO_COVERAGE = REPO / "tools" / "po_coverage.py"

# Translated (non-empty, non-fuzzy) entries in the pre-MyST catalogs of the
# pages carried over from hivora-sense (introduction, material, hardware_setup,
# software_installation, troubleshooting) plus index, measured before the
# re-sync. The new catalogs of these pages must not fall below it.
BASELINE = 363
BASELINE_CATALOGS = [
    "index.po",
    "sense/einfuehrung.po",
    "sense/material.po",
    "sense/montage.po",
    "sense/software.po",
    "sense/fehlersuche.po",
]

sys.path.insert(0, str(REPO / "tools"))
from po_coverage import catalogs, coverage  # noqa: E402


def summary_of(docname: str) -> str:
    """German ``zusammenfassung`` from a page's frontmatter."""
    text = (DOCS / f"{docname}.md").read_text(encoding="utf-8")
    frontmatter = text.split("---", 2)[1]
    return yaml.safe_load(frontmatter)["zusammenfassung"]


@pytest.fixture(scope="module")
def gettext_dir(tmp_path_factory):
    out = tmp_path_factory.mktemp("gettext")
    result = subprocess.run(
        [str(SPHINX_BUILD), "-b", "gettext", "-q", str(DOCS), str(out)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    return out


@pytest.fixture(scope="module")
def en_build(tmp_path_factory):
    out = tmp_path_factory.mktemp("html-en")
    result = sphinx_build(DOCS, out, "-D", "language=en")
    assert result.returncode == 0, result.stderr
    return out


def _write_po(path: Path, entries: dict[str, str], fuzzy: tuple[str, ...] = ()) -> None:
    po = polib.POFile()
    po.metadata = {"Content-Type": "text/plain; charset=UTF-8"}
    for msgid, msgstr in entries.items():
        entry = polib.POEntry(msgid=msgid, msgstr=msgstr)
        if msgid in fuzzy:
            entry.flags.append("fuzzy")
        po.append(entry)
    path.parent.mkdir(parents=True, exist_ok=True)
    po.save(str(path))


def test_po_coverage_counts_only_translated_non_fuzzy(tmp_path):
    _write_po(tmp_path / "en" / "LC_MESSAGES" / "a.po", {"Eins": "One", "Zwei": "", "Drei": "Three"}, fuzzy=("Drei",))
    _write_po(tmp_path / "en" / "LC_MESSAGES" / "sub" / "b.po", {"Vier": "Four"})
    # Folders starting with "_" (e.g. archived catalogs) are not counted.
    _write_po(tmp_path / "_alt" / "c.po", {"Fünf": "Five"})
    assert coverage(catalogs(tmp_path)) == (2, 4)

    result = subprocess.run(
        [sys.executable, str(PO_COVERAGE), str(tmp_path)], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "2/4"


def test_po_coverage_not_below_baseline():
    translated, _ = coverage([EN_MESSAGES / name for name in BASELINE_CATALOGS])
    assert translated >= BASELINE


def test_built_pages_fully_translated(gettext_dir):
    """Every message of every built page has a reviewed English translation."""
    pots = sorted(gettext_dir.rglob("*.pot"))
    assert pots
    gaps = []
    for pot_path in pots:
        rel = pot_path.relative_to(gettext_dir).with_suffix(".po")
        po_path = EN_MESSAGES / rel
        if not po_path.exists():
            gaps.append(f"{rel}: catalog missing")
            continue
        po = {e.msgid: e for e in polib.pofile(str(po_path)) if not e.obsolete}
        for entry in polib.pofile(str(pot_path)):
            have = po.get(entry.msgid)
            if have is None or not have.msgstr or "fuzzy" in have.flags:
                gaps.append(f"{rel}: {entry.msgid[:60]!r}")
    assert gaps == [], "\n".join(gaps)


def test_gettext_extracts_summary(gettext_dir):
    pot = polib.pofile(str(gettext_dir / "sense" / "montage.pot"))
    assert summary_of("sense/montage") in {e.msgid for e in pot}


def test_en_summary_translated(en_build):
    """EN chunks and EN env.metadata carry the English summary of each page."""
    chunks = [
        json.loads(line)
        for line in (en_build / "_rag" / "chunks.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    pages = {c["id"].split("#", 1)[0]: c["zusammenfassung"] for c in chunks}
    assert "sense/montage" in pages
    for docname, summary in pages.items():
        german = summary_of(docname)
        assert summary and summary != german, f"{docname}: {summary!r}"
        po = polib.pofile(str(EN_MESSAGES / f"{docname}.po"))
        assert summary == po.find(german).msgstr

    with open(en_build / ".doctrees" / "environment.pickle", "rb") as f:
        env = pickle.load(f)
    assert env.metadata["sense/montage"]["zusammenfassung"] == pages["sense/montage"]


# Product wording: Hivora Sense is an observation device, never a "trap";
# Wi-Fi is spelled with a hyphen.
FORBIDDEN_EN = {
    re.compile(r"\btrap", re.IGNORECASE): "use 'bait station' or 'device'",
    re.compile(r"\bWiFi\b"): "use 'Wi-Fi'",
}


def test_built_catalogs_use_product_wording(gettext_dir):
    hits = []
    for pot_path in sorted(gettext_dir.rglob("*.pot")):
        rel = pot_path.relative_to(gettext_dir).with_suffix(".po")
        for entry in polib.pofile(str(EN_MESSAGES / rel)):
            if entry.obsolete:
                continue
            for pattern, hint in FORBIDDEN_EN.items():
                if pattern.search(entry.msgstr):
                    hits.append(f"{rel}: {hint}: {entry.msgstr[:80]!r}")
    assert hits == [], "\n".join(hits)
