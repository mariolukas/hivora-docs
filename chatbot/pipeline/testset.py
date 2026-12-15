"""Load the hand-written test questions (optional "auch_richtig": equally good ids) and split them into calibration and measurement halves."""
import hashlib
import json
from pathlib import Path

TYPES = ("direkt", "umgangssprache", "tippfehler", "folgefrage", "fachfremd")
UNKNOWN = "unbekannt"


def load_testset(path: Path) -> list[dict]:
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        for key in ("frage", "erwartet", "typ"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(f"{path}:{n}: missing or empty {key!r}")
        if row["typ"] not in TYPES:
            raise ValueError(f"{path}:{n}: unknown typ {row['typ']!r}")
        if row["typ"] == "folgefrage" and not row.get("kontext"):
            raise ValueError(f"{path}:{n}: folgefrage needs 'kontext'")
        also = row.get("auch_richtig")
        if also is not None and (not isinstance(also, list) or not also
                                 or not all(isinstance(i, str) and i for i in also)):
            raise ValueError(f"{path}:{n}: 'auch_richtig' must be a non-empty list of ids")
        rows.append(row)
    return rows


def _bucket(question: str, seed: str) -> int:
    digest = hashlib.sha256(f"{seed}\x00{question}".encode("utf-8")).digest()
    return digest[0] & 1


def split(rows: list[dict], seed: str = "poc") -> tuple[list[dict], list[dict]]:
    """Stable split by hash of the question: (calibration, measurement)."""
    calib = [r for r in rows if _bucket(r["frage"], seed) == 0]
    measure = [r for r in rows if _bucket(r["frage"], seed) == 1]
    return calib, measure
