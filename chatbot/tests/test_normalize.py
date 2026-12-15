import json
from pathlib import Path

import pytest

from pipeline.normalize import normalize, slug

CASES = json.loads((Path(__file__).parent / "fixtures" / "normalize.json").read_text("utf-8"))


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["in"])
def test_normalize_fixture(case):
    assert normalize(case["in"]) == case["out"]


def test_slug():
    assert slug("Live-Bild (Rev. B)?") == "live-bild-rev-b"
