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
BEWEGUNGEN = ("stecken", "schieben", "drehen")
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
    kaufteile: list[str] = field(default_factory=list)
    material: list[str] = field(default_factory=list)   # self-made, e.g. Lockstoff
    bewegung: str | None = None   # stecken | schieben | drehen (arrow style)
    abnehmen: bool = False        # the step takes parts off (arrows reversed)


def _ids(raw, key: str, nr) -> list[str]:
    if raw is None:
        return []
    if not isinstance(raw, list) or not all(isinstance(x, str) and x.strip() for x in raw):
        raise ValueError(f"step {nr}: {key} must be a list of names, got {raw!r}")
    return list(raw)


def _text(raw, key: str, nr) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f"step {nr}: {key} must be a non-empty string, got {raw!r}")
    return raw


def _richtung(raw, nr) -> tuple[float, float, float]:
    if (not isinstance(raw, list) or len(raw) != 3
            or not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in raw)):
        raise ValueError(f"step {nr}: richtung must be [x, y, z] (finite numbers), got {raw!r}")
    if abs(math.sqrt(sum(x * x for x in raw)) - 1.0) > 1e-3:
        raise ValueError(f"step {nr}: richtung must be a unit vector, got {raw!r}")
    return tuple(float(x) for x in raw)


def load_montage(path: str | Path, parts: list[dict]) -> list[Step]:
    """Read `path` and check it against `parts` (the parts.json list).

    Raises ValueError (naming the offending part id / field) when the file is
    malformed, a step uses an unknown part, an unknown bewegung, lists a part twice, shows or moves a
    part that is not mounted yet, mounts a part twice, or has a bad camera,
    direction or numbering.
    """
    known = {p["id"] for p in parts}
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise ValueError(f"{path}: invalid YAML: {e}") from e
    raw_steps = data.get("schritte") if isinstance(data, dict) else None
    if not isinstance(raw_steps, list) or not raw_steps:
        raise ValueError(f"{path}: no 'schritte' list")

    mounted: set[str] = set()
    steps: list[Step] = []
    for i, raw in enumerate(raw_steps, start=1):
        if not isinstance(raw, dict):
            raise ValueError(f"step #{i}: must be a mapping, got {raw!r}")
        nr = raw.get("nr")
        if isinstance(nr, bool) or nr != i:
            raise ValueError(f"step #{i}: nr must be {i}, got {nr!r}")
        neu = _ids(raw.get("neu"), "neu", nr)
        sichtbar = _ids(raw.get("sichtbar"), "sichtbar", nr)
        bewegt = _ids(raw.get("bewegt"), "bewegt", nr)
        kaufteile = _ids(raw.get("kaufteile"), "kaufteile", nr)
        material = _ids(raw.get("material"), "material", nr)
        for pid in neu + sichtbar + bewegt:
            if pid not in known:
                raise ValueError(f"step {nr}: unknown part id '{pid}' (not in parts.json)")
        if not (neu or bewegt or kaufteile or material):
            raise ValueError(f"step {nr}: neu, bewegt, kaufteile or material must name at least one item")
        in_step = neu + sichtbar + bewegt
        for pid in in_step:
            if in_step.count(pid) > 1:
                raise ValueError(f"step {nr}: part '{pid}' listed twice in neu/sichtbar/bewegt")
        for pid in neu:
            if pid in mounted:
                raise ValueError(f"step {nr}: part '{pid}' is already mounted (neu twice)")
        for key, ids in (("sichtbar", sichtbar), ("bewegt", bewegt)):
            for pid in ids:
                if pid not in mounted:
                    raise ValueError(f"step {nr}: {key} part '{pid}' is not mounted yet")
        kamera = _text(raw.get("kamera"), "kamera", nr)
        detail = _DETAIL.match(kamera)
        if detail:
            if detail.group(1) not in known:
                raise ValueError(f"step {nr}: kamera '{kamera}' names unknown part '{detail.group(1)}'")
            if detail.group(1) not in in_step:
                raise ValueError(f"step {nr}: kamera '{kamera}' names a part not shown in this step")
        elif kamera not in KAMERAS:
            raise ValueError(f"step {nr}: kamera must be one of {KAMERAS} or detail_<part>, got {kamera!r}")
        bewegung = raw.get("bewegung")
        if bewegung is not None and bewegung not in BEWEGUNGEN:
            raise ValueError(f"step {nr}: bewegung must be one of {BEWEGUNGEN}, got {bewegung!r}")
        abnehmen = raw.get("abnehmen", False)
        if not isinstance(abnehmen, bool):
            raise ValueError(f"step {nr}: abnehmen must be true or false, got {abnehmen!r}")
        titel = _text(raw.get("titel"), "titel", nr)
        hinweis = _text(raw.get("hinweis"), "hinweis", nr)
        mounted.update(neu)
        steps.append(Step(
            nr=nr, titel=titel, neu=neu, sichtbar=sichtbar,
            richtung=_richtung(raw.get("richtung"), nr), kamera=kamera,
            hinweis=hinweis, bewegt=bewegt, kaufteile=kaufteile,
            bewegung=bewegung, abnehmen=abnehmen, material=material,
        ))
    return steps
