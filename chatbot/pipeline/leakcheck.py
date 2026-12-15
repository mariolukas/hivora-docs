"""Leak check of the negatives: cosine of every "unbekannt" training row to every test question
under a strong reference embedder (both halves), complementing the token-Jaccard leak guard.

Usage (R.A.L.F., torch + transformers):
  python -m pipeline.leakcheck <train.jsonl> <fragen.jsonl> <report.json> [--drop 0.85 --out <train.jsonl>]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

UNBEKANNT = "unbekannt"


def naechste_paare(train: np.ndarray, test: np.ndarray, schwelle: float) -> list[dict]:
    """Per training row its nearest test question, sorted by cosine (descending)."""
    sims = train @ test.T
    best = sims.argmax(axis=1)
    pairs = [{"zeile": i, "test": int(best[i]), "cos": round(float(sims[i, best[i]]), 4),
              "zu_nah": bool(sims[i, best[i]] >= schwelle)} for i in range(len(train))]
    return sorted(pairs, key=lambda p: (-p["cos"], p["zeile"]))


def main() -> None:
    from .filter import embed_reference
    from .testset import load_testset

    ap = argparse.ArgumentParser()
    ap.add_argument("train", type=Path)
    ap.add_argument("fragen", type=Path)
    ap.add_argument("report", type=Path)
    ap.add_argument("--base", default="deutsche-telekom/gbert-large-paraphrase-cosine")
    ap.add_argument("--drop", type=float, default=0.85, help="cosine at which a negative is dropped")
    ap.add_argument("--out", type=Path, default=None, help="write the train rows without dropped negatives")
    a = ap.parse_args()
    rows = [json.loads(x) for x in a.train.read_text(encoding="utf-8").splitlines() if x.strip()]
    tests = load_testset(a.fragen)
    neg = [i for i, r in enumerate(rows) if r["id"] == UNBEKANNT]
    tv = embed_reference([rows[i]["text"] for i in neg], a.base)
    qv = embed_reference([t["frage"] for t in tests], a.base)
    pairs = naechste_paare(tv, qv, a.drop)
    out = [{"text": rows[neg[p["zeile"]]]["text"], "frage": tests[p["test"]]["frage"],
            "erwartet": tests[p["test"]]["erwartet"], "cos": p["cos"], "zu_nah": p["zu_nah"]}
           for p in pairs]
    drop = {neg[p["zeile"]] for p in pairs if p["zu_nah"]}
    report = {"negative": len(neg), "max_cos": out[0]["cos"] if out else 0.0, "schwelle": a.drop,
              "gedroppt": len(drop), "naechste": out[:25]}
    a.report.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.out:
        kept = [r for i, r in enumerate(rows) if i not in drop]
        a.out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "naechste"}))


if __name__ == "__main__":
    main()
