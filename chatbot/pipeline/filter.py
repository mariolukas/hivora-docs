"""Drop ambiguous training rows using a strong reference sentence embedder.

A row of entry e is ambiguous if the mean cosine to its k nearest rows of some other entry is
higher than to its k nearest rows of e itself (self excluded). An "unbekannt" row is dropped when
its nearest entry row is closer than `unbekannt_max` (it is then probably answered after all).
Titles and other protected rows are kept.

Usage (on R.A.L.F., needs torch + transformers):
  python -m pipeline.filter <in.jsonl> <out.jsonl> [--base MODEL] [--k 3]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

UNBEKANNT = "unbekannt"


def _topk_mean(s: np.ndarray, k: int) -> float:
    if s.size == 0:
        return -1.0
    k = min(k, s.size)
    return float(np.sort(s)[-k:].mean())


def mehrdeutig(vecs: np.ndarray, ids: list[str], k: int = 3, unbekannt_max: float = 0.9,
               geschuetzt: list[bool] | None = None) -> list[bool]:
    """Per row: True if it should be dropped. `vecs` are L2-normalized."""
    ids_a = np.asarray(ids)
    sims = vecs @ vecs.T
    np.fill_diagonal(sims, -np.inf)
    labels = sorted(set(ids))
    masks = {lab: ids_a == lab for lab in labels}
    out = []
    for i, lab in enumerate(ids):
        if geschuetzt is not None and geschuetzt[i]:
            out.append(False)
            continue
        row = sims[i]
        if lab == UNBEKANNT:
            known = row[~masks[UNBEKANNT]]
            out.append(bool(known.size and known.max() > unbekannt_max))
            continue
        own = _topk_mean(row[masks[lab] & np.isfinite(row)], k)
        other = max((_topk_mean(row[m], k) for l2, m in masks.items() if l2 not in (lab, UNBEKANNT)),
                    default=-1.0)
        out.append(other > own)
    return out


def embed_reference(texts: list[str], base: str, batch: int = 64) -> np.ndarray:
    """Mean-pooled, L2-normalized sentence vectors of a transformers model (CPU is fine)."""
    import torch
    from transformers import AutoModel, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(base)
    model = AutoModel.from_pretrained(base).eval()
    out = []
    with torch.inference_mode():
        for i in range(0, len(texts), batch):
            enc = tok(texts[i:i + batch], padding=True, truncation=True, max_length=128,
                      return_tensors="pt")
            h = model(**enc).last_hidden_state
            m = enc["attention_mask"].unsqueeze(-1).float()
            v = (h * m).sum(1) / m.sum(1)
            out.append(torch.nn.functional.normalize(v, dim=1).numpy())
    return np.concatenate(out).astype(np.float32)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("inp", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--knowledge", type=Path, required=True, help="titles are protected")
    ap.add_argument("--base", default="deutsche-telekom/gbert-large-paraphrase-cosine")
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--unbekannt-max", type=float, default=0.9)
    ap.add_argument("--vecs", type=Path, default=None, help="cache for the reference vectors (.npy)")
    a = ap.parse_args()
    rows = [json.loads(x) for x in a.inp.read_text(encoding="utf-8").splitlines() if x.strip()]
    titles = {e["titel"] for e in json.loads(a.knowledge.read_text(encoding="utf-8"))}
    if a.vecs and a.vecs.exists():
        vecs = np.load(a.vecs)
    else:
        vecs = embed_reference([r["text"] for r in rows], a.base)
        if a.vecs:
            np.save(a.vecs, vecs)
    drop = mehrdeutig(vecs, [r["id"] for r in rows], a.k, a.unbekannt_max,
                      [r["text"] in titles for r in rows])
    kept = [r for r, d in zip(rows, drop) if not d]
    a.out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), encoding="utf-8")
    print(json.dumps({"rows": len(rows), "dropped": sum(drop), "kept": len(kept),
                      "dropped_unbekannt": sum(d for r, d in zip(rows, drop) if r["id"] == UNBEKANNT)}))


if __name__ == "__main__":
    main()
