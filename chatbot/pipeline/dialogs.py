"""Extract and validate guided dialogs (design section 7.3) from vault pages.

A dialog page has `type: Dialog` in its frontmatter; its steps are the first ```yaml block of
the body. Answers are never written into a dialog: a step points at a knowledge entry by id
(`eintrag:`), and the client shows that entry.

CLI:
    python -m pipeline.dialogs <pages-dir> <knowledge.json> <out.json> [--entwurf]

Without --entwurf only pages with `freigabe: öffentlich` count and the output is checked for
non-public markers (use the public excerpt as <pages-dir>). --entwurf reads draft pages straight
from the vault for local trying-out; its output must never be shipped (see README).
"""
import argparse
import json
import re
import sys
from pathlib import Path

import yaml

from .knowledge import assert_public
from .normalize import slug

TYPE = "Dialog"
PUBLIC = "öffentlich"
TITLE_PREFIX = "Dialog: "
YAML_BLOCK = re.compile(r"^```yaml[ \t]*\n(.*?)^```[ \t]*$", re.S | re.M)


def _split(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 4)
    if end == -1:
        return {}, text
    meta = yaml.safe_load(text[4:end]) or {}
    return (meta if isinstance(meta, dict) else {}), text[end + 4:]


def _dialog_id(title: str) -> str:
    if title.startswith(TITLE_PREFIX):
        title = title[len(TITLE_PREFIX):]
    return "dialog/" + slug(title)


def extract_dialogs(excerpt: Path, entwurf: bool = False) -> list[dict]:
    """All dialog pages under `excerpt`, sorted by id.

    Each result is {"id", "titel", "start", "schritte"}. Pages whose `freigabe` is not
    `öffentlich` are skipped unless `entwurf` is set.
    """
    dialoge = []
    for path in sorted(Path(excerpt).rglob("*.md")):
        meta, body = _split(path.read_text(encoding="utf-8"))
        if meta.get("type") != TYPE:
            continue
        if not entwurf and meta.get("freigabe") != PUBLIC:
            continue
        m = YAML_BLOCK.search(body)
        if not m:
            raise ValueError(f"{path}: dialog page without a yaml block")
        data = yaml.safe_load(m.group(1)) or {}
        if not isinstance(data, dict):
            raise ValueError(f"{path}: yaml block is not a mapping")
        title = str(meta.get("title") or path.stem)
        dialoge.append({"id": _dialog_id(title), "titel": title,
                        "start": data.get("start"), "schritte": data.get("schritte") or {}})
    ids = [d["id"] for d in dialoge]
    doppelt = sorted({i for i in ids if ids.count(i) > 1})
    if doppelt:
        raise ValueError(f"duplicate dialog ids: {doppelt}")
    return sorted(dialoge, key=lambda d: d["id"])


def _targets(step: dict) -> list[str]:
    out = [o.get("weiter") for o in step.get("optionen") or [] if isinstance(o, dict)]
    if step.get("weiter") is not None:
        out.append(step["weiter"])
    return [t for t in out if t is not None]


def validate_dialog(d: dict, ids: set[str]) -> list[str]:
    """Error messages for dialog `d` (empty if valid); `ids` are the knowledge entry ids."""
    fehler: list[str] = []
    did = d.get("id", "?")
    schritte = d.get("schritte")
    if not isinstance(schritte, dict) or not schritte:
        return [f"{did}: no steps"]
    start = d.get("start")
    if not start:
        fehler.append(f"{did}: start is missing")
    elif start not in schritte:
        fehler.append(f"{did}: start points at unknown step {start!r}")

    for name, s in schritte.items():
        if not isinstance(s, dict):
            fehler.append(f"{did}/{name}: step is not a mapping")
            continue
        if not (s.get("frage") or s.get("eintrag") or s.get("ende") is True):
            fehler.append(f"{did}/{name}: step has no frage, eintrag or ende")
        if s.get("frage") and s.get("eintrag"):
            fehler.append(f"{did}/{name}: step has both frage and eintrag")
        if s.get("frage"):
            optionen = s.get("optionen")
            if not isinstance(optionen, list) or not optionen:
                fehler.append(f"{did}/{name}: question without optionen")
            else:
                for i, o in enumerate(optionen):
                    if not isinstance(o, dict) or not isinstance(o.get("antwort"), str) or not o.get("weiter"):
                        fehler.append(f"{did}/{name}: option {i + 1} needs antwort (text) and weiter")
        if s.get("eintrag") and s["eintrag"] not in ids:
            fehler.append(f"{did}/{name}: eintrag {s['eintrag']!r} is not a knowledge entry id")
        if s.get("ende") is True and s.get("weiter"):
            fehler.append(f"{did}/{name}: step has both ende and weiter")
        for t in _targets(s):
            if t not in schritte:
                fehler.append(f"{did}/{name}: weiter points at unknown step {t!r}")
        # The interpreter shows one entry per turn, followed by at most one question.
        nach = schritte.get(s.get("weiter")) if s.get("eintrag") else None
        if isinstance(nach, dict) and not nach.get("frage"):
            fehler.append(f"{did}/{name}: an entry step must continue to a question, not to {s['weiter']!r}")

    if start in schritte:
        gesehen, offen = set(), [start]
        while offen:
            n = offen.pop()
            if n in gesehen or not isinstance(schritte.get(n), dict):
                continue
            gesehen.add(n)
            offen.extend(_targets(schritte[n]))
        for name in schritte:
            if name not in gesehen:
                fehler.append(f"{did}/{name}: step is unreachable from start")
    return fehler


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="pipeline.dialogs", description=__doc__.split("\n\n")[0])
    p.add_argument("pages", type=Path, help="public excerpt (or vault area with --entwurf)")
    p.add_argument("knowledge", type=Path, help="knowledge.de.json")
    p.add_argument("out", type=Path)
    p.add_argument("--entwurf", action="store_true", help="include draft pages (local use only)")
    a = p.parse_args(argv)
    ids = {e["id"] for e in json.loads(a.knowledge.read_text(encoding="utf-8"))}
    try:
        dialoge = extract_dialogs(a.pages, entwurf=a.entwurf)
    except ValueError as e:
        print(f"dialogs: {e}", file=sys.stderr)
        return 1
    fehler = [f for d in dialoge for f in validate_dialog(d, ids)]
    if fehler:
        print("\n".join(fehler), file=sys.stderr)
        return 1
    text = json.dumps(dialoge, ensure_ascii=False, indent=1)
    if not a.entwurf:
        assert_public(text)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(text + "\n", encoding="utf-8")
    label = "draft dialog(s)" if a.entwurf else "dialog(s)"
    print(f"dialogs: {len(dialoge)} {label} -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
