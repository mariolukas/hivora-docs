"""Find formal address (Sie/Ihr/...) in public vault pages.

CLI: python sie_check.py <vault-bundle-root>
Lists ``path:line: hit`` and exits 1 if public pages contain hits.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

RELEASE_FIELD = "freigabe"
PUBLIC = "öffentlich"
# Mirrors hivora-agentur/src/agentur/excerpt.py (kept in sync by hand).
ALWAYS_INTERNAL = {
    "02-Entscheidungen",
    "05-Kontakte-und-Partner",
    "08-Medien-und-Assets",
    "09-Aufgaben-und-Roadmap",
}
WIKI_AREA = re.compile(r"0[1-9]-")

IHR = r"Ihr(?:e|en|em|er|es)?|Ihnen"
SIE_VERBS = "können|müssen|sollten|brauchen|finden|sehen|bekommen|erreichen"
WORD = re.compile(rf"(?<![\w-])(?P<ihr>{IHR})(?![\w-])|(?<![\w-])(?P<sie>Sie)(?![\w-])")
SIE_VERB_AFTER = re.compile(rf"\s+(?:{SIE_VERBS})\b")
LINE_PREFIX = re.compile(r"^\s*(?:(?:[-*+]|\d+[.)]|#+|\|)\s*)*")
OPENERS = "*_\"„“»«(["


FOOTNOTE = re.compile(r"\[\^[^\]]*\]")


def _ends_sentence(text: str) -> bool:
    text = FOOTNOTE.sub("", text).rstrip(OPENERS + ")]\" \t")
    return not text or text[-1] in ".!?:|"


def _at_sentence_start(line: str, pos: int, continued: bool) -> bool:
    """Whether ``pos`` opens a sentence; ``continued`` means the line wraps the previous one."""
    marker = LINE_PREFIX.match(line)
    before = line[marker.end() : pos]
    if not before.strip(OPENERS + " \t"):
        return bool(marker.group().strip()) or not continued
    return _ends_sentence(before)


def _body(text: str) -> str:
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            return text[end + 4 :]
    return text


QUOTED = re.compile(r'„[^“”"]{0,400}[“”"]|“[^“”]{0,400}”|"[^"\n]{0,400}"')


def _blank(match: re.Match) -> str:
    return re.sub(r"[^\n]", " ", match.group())


def _lines(text: str):
    """Yield (line_number, line, continued) for prose lines.

    Code, `>` quotes and quoted text („...“, "...": verbatim UI strings) are blanked.
    """
    body = _body(text)
    offset = len(text.splitlines()) - len(body.splitlines())
    in_code = False
    kept = []
    for line in body.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_code = not in_code
            line = ""
        elif in_code or line.lstrip().startswith(">"):
            line = ""
        kept.append(re.sub(r"`[^`]*`", lambda m: " " * len(m.group()), line))
    masked = QUOTED.sub(_blank, "\n".join(kept)).split("\n")
    previous = ""
    for number, line in enumerate(masked, start=offset + 1):
        yield number, line, bool(previous.strip()) and not _ends_sentence(previous)
        previous = line


def _hits(line: str, continued: bool = False) -> list[str]:
    found = []
    for m in WORD.finditer(line):
        if m.group("ihr"):
            found.append(m.group("ihr"))
        elif not _at_sentence_start(line, m.start(), continued) or SIE_VERB_AFTER.match(line, m.end()):
            found.append("Sie")
    return found


def sie_formen(text: str) -> list[str]:
    return [hit for _, line, cont in _lines(text) for hit in _hits(line, cont)]


def _frontmatter(text: str) -> dict:
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    if end == -1:
        return {}
    try:
        data = yaml.safe_load(text[4:end])
    except yaml.YAMLError:
        return {}
    return data if isinstance(data, dict) else {}


def in_public_area(rel: Path) -> bool:
    if len(rel.parts) < 2 or rel.name == "index.md":
        return False
    area = rel.parts[0]
    return WIKI_AREA.match(area) is not None and area not in ALWAYS_INTERNAL


def check(root: Path) -> list[str]:
    report = []
    for path in sorted(root.rglob("*.md")):
        rel = path.relative_to(root)
        if not in_public_area(rel):
            continue
        text = path.read_text(encoding="utf-8")
        if _frontmatter(text).get(RELEASE_FIELD) != PUBLIC:
            continue
        for number, line, cont in _lines(text):
            report.extend(f"{rel}:{number}: {hit}" for hit in _hits(line, cont))
    return report


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: sie_check.py <vault-bundle-root>", file=sys.stderr)
        return 2
    report = check(Path(argv[1]))
    print("\n".join(report))
    return 1 if report else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
