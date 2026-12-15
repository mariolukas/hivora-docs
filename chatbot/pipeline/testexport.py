"""Write the test set for the PoC page: every row plus its half ("kalibrierung" or "messung").

The split is the stable hash split of `testset.split`; the page must not reimplement it.
Usage: python -m pipeline.testexport <fragen.de.jsonl> <test.de.json>
"""
import json
import sys
from pathlib import Path

from .knowledge import assert_public
from .testset import load_testset, split


def export_testset(src: Path, out: Path) -> int:
    rows = load_testset(src)
    calib, measure = split(rows)
    in_calib = {id(r) for r in calib}
    result = [{**r, "haelfte": "kalibrierung" if id(r) in in_calib else "messung"} for r in rows]
    text = json.dumps(result, ensure_ascii=False, indent=1)
    assert_public(text)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return len(result)


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("usage: python -m pipeline.testexport <fragen.de.jsonl> <test.de.json>")
    n = export_testset(Path(sys.argv[1]), Path(sys.argv[2]))
    print(f"{n} rows -> {sys.argv[2]}")


if __name__ == "__main__":
    main()
