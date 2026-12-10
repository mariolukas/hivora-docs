"""Load and validate an assembly order (`<produkt>/montage.yaml`).

Pure Python (PyYAML only), so it runs in the test venv and inside Blender's
Python alike. See the header comment of `sense/montage.yaml` for the schema.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

KAMERAS = ("front_iso", "top", "side")
_DETAIL = re.compile(r"^detail_(.+)$")


@dataclass
class Step:
    nr: int
    titel: str
    neu: list[str]
    sichtbar: list[str]
    richtung: tuple[float, float, float]
    kamera: str
    hinweis: str
    bewegt: list[str] = field(default_factory=list)


def _ids(raw, key: str, nr) -> list[str]:
    if raw is None:
        return []
    if not isinstance(raw, list) or not all(isinstance(x, str) for x in raw):
        raise ValueError(f"step {nr}: {key} must be a list of part ids, got {raw!r}")
    return list(raw)


def _richtung(raw, nr) -> tuple[float, float, float]:
    if not isinstance(raw, list) or len(raw) != 3 or not all(isinstance(x, (int, float)) for x in raw):
        raise ValueError(f"step {nr}: richtung must be [x, y, z], got {raw!r}")
    if abs(math.sqrt(sum(x * x for x in raw)) - 1.0) > 1e-3:
        raise ValueError(f"step {nr}: richtung must be a unit vector, got {raw!r}")
    return tuple(float(x) for x in raw)


def load_montage(path: str | Path, parts: list[dict]) -> list[Step]:
    """Read `path` and check it against `parts` (the parts.json list).

    Raises ValueError (naming the offending part id / field) when a step uses an
    unknown part, shows or moves a part that is not mounted yet, mounts a part
    twice, has a bad camera, direction or numbering.
    """
    known = {p["id"] for p in parts}
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    raw_steps = (data or {}).get("schritte")
    if not isinstance(raw_steps, list) or not raw_steps:
        raise ValueError(f"{path}: no 'schritte' list")

    mounted: set[str] = set()
    steps: list[Step] = []
    for i, raw in enumerate(raw_steps, start=1):
        nr = raw.get("nr")
        if nr != i:
            raise ValueError(f"step #{i}: nr must be {i}, got {nr!r}")
        neu = _ids(raw.get("neu"), "neu", nr)
        sichtbar = _ids(raw.get("sichtbar"), "sichtbar", nr)
        bewegt = _ids(raw.get("bewegt"), "bewegt", nr)
        for pid in neu + sichtbar + bewegt:
            if pid not in known:
                raise ValueError(f"step {nr}: unknown part id '{pid}' (not in parts.json)")
        if not neu and not bewegt:
            raise ValueError(f"step {nr}: neu (or bewegt) must name at least one part")
        for pid in neu:
            if pid in mounted:
                raise ValueError(f"step {nr}: part '{pid}' is already mounted (neu twice)")
        for key, ids in (("sichtbar", sichtbar), ("bewegt", bewegt)):
            for pid in ids:
                if pid not in mounted:
                    raise ValueError(f"step {nr}: {key} part '{pid}' is not mounted yet")
        kamera = raw.get("kamera")
        detail = _DETAIL.match(kamera) if isinstance(kamera, str) else None
        if detail:
            if detail.group(1) not in known:
                raise ValueError(f"step {nr}: kamera '{kamera}' names unknown part '{detail.group(1)}'")
        elif kamera not in KAMERAS:
            raise ValueError(f"step {nr}: kamera must be one of {KAMERAS} or detail_<part>, got {kamera!r}")
        titel, hinweis = raw.get("titel"), raw.get("hinweis")
        if not titel or not hinweis:
            raise ValueError(f"step {nr}: titel and hinweis are required")
        mounted.update(neu)
        steps.append(Step(
            nr=nr, titel=str(titel), neu=neu, sichtbar=sichtbar,
            richtung=_richtung(raw.get("richtung"), nr), kamera=kamera,
            hinweis=str(hinweis), bewegt=bewegt,
        ))
    return steps
