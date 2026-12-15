"""Hybrid recognizer: multinomial logistic regression over char n-gram TF-IDF + sentence embedding.

Python reference of poc/src/hybrid.ts (parity via tests/fixtures/hybrid.json).

Features of a text:
- char n-grams (n in `ns`) of every normalize()d word padded with one space on each side;
  TF-IDF with sublinear tf (1 + ln tf), smooth idf ln((1 + n) / (1 + df)) + 1 over the training
  documents, L2-normalized; vocabulary = grams in >= `min_df` documents;
- the embedding variant's sentence vector (emb/*, i.e. the LDA-projected static embedding),
  times `ew`.
Training documents: every training row plus one "titel text" document per entry; "unbekannt" is an
ordinary class. Score of an id = softmax probability, so a split decision scores low.

Artifacts: hybrid/modell.json (klassen, grams, idf, ns, ew, bias, skala per class, dims) and
hybrid/gewichte.i8.bin (int8, row-major, klassen x (len(grams) + dims), row k times skala[k]).
"""
from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

from .normalize import normalize

NS = (3, 4, 5)


def grams(text: str, ns=NS) -> Counter:
    c: Counter = Counter()
    for w in normalize(text).split():
        w = f" {w} "
        for n in ns:
            for i in range(len(w) - n + 1):
                c[w[i:i + n]] += 1
    return c


def vokabular(docs: list[str], ns=NS, min_df: int = 2) -> tuple[list[str], np.ndarray]:
    df: Counter = Counter()
    for d in docs:
        df.update(grams(d, ns).keys())
    vocab = sorted(g for g, n in df.items() if n >= min_df)
    idf = np.array([math.log((1 + len(docs)) / (1 + df[g])) + 1 for g in vocab])
    return vocab, idf


def tfidf(text: str, index: dict[str, int], idf: np.ndarray, ns=NS) -> tuple[np.ndarray, np.ndarray]:
    """Sparse L2-normalized TF-IDF vector as (sorted indices, values)."""
    pairs = sorted((index[g], (1 + math.log(c)) * idf[index[g]])
                   for g, c in grams(text, ns).items() if g in index)
    idx = np.array([i for i, _ in pairs], dtype=np.int64)
    val = np.array([v for _, v in pairs], dtype=np.float64)
    norm = float(np.sqrt((val * val).sum()))
    return idx, (val / norm if norm else val)


def top(p: dict[str, float], k: int = 5) -> list[tuple[str, float]]:
    return sorted(p.items(), key=lambda x: (-x[1], x[0]))[:k]


class HybridModell:
    def __init__(self, klassen, vocab, idf, W, b, ew, ns=NS):
        self.klassen, self.vocab, self.idf = list(klassen), list(vocab), np.asarray(idf, dtype=np.float64)
        self.W, self.b = np.asarray(W, dtype=np.float64), np.asarray(b, dtype=np.float64)
        self.ew, self.ns = float(ew), tuple(ns)
        self.index = {g: i for i, g in enumerate(self.vocab)}

    def wahrscheinlichkeiten(self, text: str, emb: np.ndarray | None) -> dict[str, float]:
        f = len(self.vocab)
        idx, val = tfidf(text, self.index, self.idf, self.ns)
        z = self.b + self.W[:, idx] @ val
        if emb is not None:
            z = z + self.W[:, f:] @ (np.asarray(emb, dtype=np.float64) * self.ew)
        z = np.exp(z - z.max())
        z /= z.sum()
        return dict(zip(self.klassen, z.tolist()))

    def als_json(self) -> tuple[dict, np.ndarray]:
        peak = np.abs(self.W).max(axis=1)
        skala = np.where(peak > 0, peak / 127.0, 1.0)
        q = np.clip(np.rint(self.W / skala[:, None]), -127, 127).astype(np.int8)
        meta = {"klassen": self.klassen, "grams": self.vocab, "idf": self.idf.tolist(),
                "ns": list(self.ns), "ew": self.ew, "bias": self.b.tolist(),
                "skala": skala.tolist(), "dims": int(self.W.shape[1] - len(self.vocab))}
        return meta, q

    @classmethod
    def aus_json(cls, meta: dict, q: np.ndarray) -> "HybridModell":
        c = len(meta["klassen"])
        W = q.reshape(c, -1).astype(np.float64) * np.asarray(meta["skala"])[:, None]
        return cls(meta["klassen"], meta["grams"], meta["idf"], W, meta["bias"], meta["ew"], meta["ns"])


def trainiere(rows: list[dict], entries: list[dict], embed, ns=NS, min_df: int = 2,
              C: float = 10.0, ew: float = 0.5) -> HybridModell:
    """`embed(texts) -> (n, dims)` must be what the browser computes (dequantized emb/*)."""
    from scipy.sparse import csr_matrix, hstack
    from sklearn.linear_model import LogisticRegression

    texts = [r["text"] for r in rows] + [f'{e["titel"]} {e["text"]}' for e in entries]
    ids = [r["id"] for r in rows] + [e["id"] for e in entries]
    vocab, idf = vokabular(texts, ns, min_df)
    index = {g: i for i, g in enumerate(vocab)}
    data, ind, ptr = [], [], [0]
    for t in texts:
        i, v = tfidf(t, index, idf, ns)
        ind.extend(i.tolist())
        data.extend(v.tolist())
        ptr.append(len(ind))
    xc = csr_matrix((data, ind, ptr), shape=(len(texts), len(vocab)))
    x = hstack([xc, csr_matrix(np.asarray(embed(texts), dtype=np.float64) * ew)]).tocsr()
    clf = LogisticRegression(alpha=1.0 / C, max_iter=5000).fit(x, ids)
    W, b = clf.coef_, clf.intercept_
    if len(clf.classes_) == 2:  # sklearn keeps one row; softmax([-z/2, z/2]) == sigmoid(z)
        W, b = np.vstack([-W / 2, W / 2]), np.concatenate([-b / 2, b / 2])
    return HybridModell([str(k) for k in clf.classes_], vocab, idf, W, b, ew, ns)


def exportiere(m: HybridModell, out: Path) -> list[str]:
    meta, q = m.als_json()
    d = Path(out) / "hybrid"
    d.mkdir(parents=True, exist_ok=True)
    (d / "modell.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    (d / "gewichte.i8.bin").write_bytes(q.tobytes())
    return ["hybrid/gewichte.i8.bin", "hybrid/modell.json"]


def lade(out: Path) -> HybridModell:
    d = Path(out) / "hybrid"
    meta = json.loads((d / "modell.json").read_text(encoding="utf-8"))
    return HybridModell.aus_json(meta, np.frombuffer((d / "gewichte.i8.bin").read_bytes(), dtype=np.int8))


def aus_artefakten(basis: Path):
    """The full browser path in Python: emb/tokenizer.json, int8 vocab x scale, mean, L2,
    then the hybrid model. Returns text -> top 5 (id, score)."""
    from tokenizers import Tokenizer

    from .embed import embed_texts

    basis = Path(basis)
    sc = json.loads((basis / "emb/scale.json").read_text(encoding="utf-8"))
    tok = Tokenizer.from_file(str(basis / "emb/tokenizer.json"))
    vocab = np.frombuffer((basis / "emb/vocab-emb.i8.bin").read_bytes(), dtype=np.int8)
    mat = vocab.reshape(sc["rows"], sc["dims"]).astype(np.float32) * np.float32(sc["vocab"])
    m = lade(basis)

    def erkenne(text: str) -> list[tuple[str, float]]:
        t = text[:500]
        v = embed_texts(tok, mat, [t])[0]
        return top(m.wahrscheinlichkeiten(t, v if np.any(v) else None))
    return erkenne
