"""Translation coverage of gettext catalogs.

Usage: ``python tools/po_coverage.py <locale_dir>`` prints ``<translated>/<total>``
over all ``.po`` files below ``locale_dir``. Translated means a non-empty,
non-fuzzy ``msgstr``; obsolete entries are ignored. Folders whose name starts
with ``_`` (archived catalogs) are skipped.
"""

import sys
from collections.abc import Iterable
from pathlib import Path

import polib


def catalogs(locale_dir: Path) -> list[Path]:
    """All ``.po`` files below ``locale_dir``, skipping ``_``-prefixed folders."""
    locale_dir = Path(locale_dir)
    return sorted(
        p
        for p in locale_dir.rglob("*.po")
        if not any(part.startswith("_") for part in p.relative_to(locale_dir).parent.parts)
    )


def coverage(paths: Iterable[Path]) -> tuple[int, int]:
    """Return ``(translated, total)`` over the given catalogs."""
    translated = total = 0
    for path in paths:
        for entry in polib.pofile(str(path)):
            if entry.obsolete:
                continue
            total += 1
            if entry.msgstr and "fuzzy" not in entry.flags:
                translated += 1
    return translated, total


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(f"usage: {argv[0]} <locale_dir>", file=sys.stderr)
        return 2
    translated, total = coverage(catalogs(Path(argv[1])))
    print(f"{translated}/{total}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
