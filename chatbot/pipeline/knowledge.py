"""Extract FAQ and known-problem entries from the public excerpt."""
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

from .normalize import slug

FAQ_PAGE = "04-Anleitungen/support-faq.md"
PROBLEM_PAGE = "04-Anleitungen/bekannte-probleme-und-loesungen.md"

FORBIDDEN = ("sources:", "[^", "mailbox:", "repo:", "freigabe: intern")
# Exact labels only: user reports ("Nutzerbericht", "Lösung (Nutzerbericht)") are not
# team-verified and must not enter the entry text.
PROBLEM_FIELDS = ("Symptom", "Ursache", "Hinweis", "Prüfen", "Lösung", "Lösung (Hivora-Team)",
                  "Workaround (Hivora-Team)", "Stand")
SOLVED_PREFIXES = ("gelöst", "behoben", "lösung vorhanden")

_ROW = re.compile(r"^\|\s*\*\*(.+?)\*\*\s*\|\s*(.*?)\s*\|\s*$")


@dataclass
class Entry:
    id: str
    art: Literal["faq", "problem"]
    produkt: str
    titel: str
    text: str
    quelle: str
    geloest: bool | None


def assert_public(text: str) -> None:
    for marker in FORBIDDEN:
        if marker in text:
            raise ValueError(f"non-public marker {marker!r} found in: {text[:80]!r}")


def _produkt(heading: str) -> str:
    if heading.startswith("HornetLog (App)"):
        return "app"
    if heading.startswith("Hivora Sense"):
        return "sense"
    if heading.startswith("Konto auf hivora.eu"):
        return "cloud"
    return "allgemein"


def _sections(path: Path):
    """Yield (h2, h3, body) for each ### section of a page."""
    body = path.read_text(encoding="utf-8")
    if body.startswith("---"):
        body = body.split("---", 2)[2]
    h2, h3, lines = "", None, []
    for line in body.splitlines():
        m = re.match(r"^(#{1,3}) (.+?)\s*$", line)
        if m:
            if h3 is not None:
                yield h2, h3, "\n".join(lines).strip()
            level = len(m.group(1))
            if level == 3:
                h3, lines = m.group(2), []
                continue
            h3, lines = None, []
            if level == 2:
                h2 = m.group(2)
            continue
        if h3 is not None:
            lines.append(line)
    if h3 is not None:
        yield h2, h3, "\n".join(lines).strip()


def _problem(body: str) -> tuple[str, bool] | None:
    rows = []
    for line in body.splitlines():
        m = _ROW.match(line.strip())
        if m:
            rows.append((m.group(1).strip(), m.group(2).strip()))
    if not rows:
        return None
    parts, stand = [], ""
    for label, value in rows:
        if label not in PROBLEM_FIELDS:
            continue
        parts.append(f"**{label}:** {value}")
        if label == "Stand":
            stand = value
    cleaned = stand.replace("**", "").strip().lower()
    return "\n\n".join(parts), cleaned.startswith(SOLVED_PREFIXES)


def extract_entries(excerpt: Path) -> list[Entry]:
    entries: list[Entry] = []
    seen: dict[str, str] = {}

    def add(e: Entry) -> None:
        if e.id in seen:
            raise ValueError(f"duplicate id {e.id!r}: {seen[e.id]!r} and {e.titel!r}")
        seen[e.id] = e.titel
        assert_public(e.titel + "\n" + e.text)
        entries.append(e)

    faq = excerpt / FAQ_PAGE
    prob = excerpt / PROBLEM_PAGE
    for page in (faq, prob):
        if not page.exists():
            raise FileNotFoundError(f"excerpt page missing: {page}")
    for h2, h3, body in _sections(faq):
        add(Entry("faq/" + slug(h3), "faq", _produkt(h2), h3, body,
                  f"/{FAQ_PAGE}#{slug(h3)}", None))
    for h2, h3, body in _sections(prob):
        parsed = _problem(body)
        if parsed is None:
            continue
        text, solved = parsed
        add(Entry("problem/" + slug(h3), "problem", _produkt(h2), h3, text,
                  f"/{PROBLEM_PAGE}#{slug(h3)}", solved))
    return entries


def write_knowledge(entries: list[Entry], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps([asdict(e) for e in entries], ensure_ascii=False, indent=1),
                   encoding="utf-8")


if __name__ == "__main__":
    es = extract_entries(Path(sys.argv[1]))
    write_knowledge(es, Path(sys.argv[2]))
    print(f"{sum(e.art == 'faq' for e in es)} faq, {sum(e.art == 'problem' for e in es)} problem -> {sys.argv[2]}")
