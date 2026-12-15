"""Hybrid recognizer, Python reference of poc/src/hybrid.ts (used for tuning and parity tests).

Two experts per query:
- char n-gram TF-IDF: one document per entry (title x `titel_gewicht`, entry text, its training
  rows), cosine to the query; "unbekannt" gets the max cosine to any single negative row;
- static embedding: 1-NN max cosine per id over the pre-embedded training rows (emb/*).
Each expert's scores go through a softmax with its own temperature (`t1`, `t2`), the two
distributions are mixed with weight `a` (char) and `1 - a` (embedding). The score of an id is its
mixed probability, so a confident, unambiguous answer scores high and a split one scores low.
Parameters live in artefakte/hybrid.json.
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict

from .normalize import normalize

UNBEKANNT = "unbekannt"
NS = (3, 4, 5)


def grams(text: str, ns=NS) -> Counter:
    """Char n-grams of every normalized word padded with one space on each side."""
    c: Counter = Counter()
    for w in normalize(text).split():
        w = f" {w} "
        for n in ns:
            for i in range(len(w) - n + 1):
                c[w[i:i + n]] += 1
    return c


class CharIndex:
    def __init__(self, docs: dict[str, str], neg: list[str], ns=NS):
        self.ns = tuple(ns)
        tfs = {k: grams(t, self.ns) for k, t in docs.items()}
        df = Counter(g for tf in tfs.values() for g in tf)
        n = len(tfs)
        self.idf = {g: math.log((1 + n) / (1 + d)) + 1 for g, d in df.items()}
        self.ids = list(docs)
        self.post: dict[str, list[tuple[str, float]]] = defaultdict(list)
        for k, tf in tfs.items():
            for g, x in self._vec(tf).items():
                self.post[g].append((k, x))
        self.neg = [self._vec(grams(t, self.ns)) for t in neg]

    def _vec(self, tf: Counter) -> dict[str, float]:
        v = {g: (1 + math.log(c)) * self.idf[g] for g, c in tf.items() if g in self.idf}
        norm = math.sqrt(sum(x * x for x in v.values()))
        return {g: x / norm for g, x in v.items()} if norm else {}

    def scores(self, text: str) -> dict[str, float]:
        q = self._vec(grams(text, self.ns))
        s = {k: 0.0 for k in self.ids}
        for g, x in q.items():
            for k, y in self.post.get(g, ()):
                s[k] += x * y
        s[UNBEKANNT] = max((sum(x * nv.get(g, 0.0) for g, x in q.items()) for nv in self.neg),
                           default=0.0)
        return s


def softmax(scores: dict[str, float], t: float) -> dict[str, float]:
    m = max(scores.values())
    e = {k: math.exp((v - m) / t) for k, v in scores.items()}
    z = sum(e.values())
    return {k: v / z for k, v in e.items()}


def mische(p1: dict[str, float], p2: dict[str, float], a: float) -> dict[str, float]:
    return {k: a * p1.get(k, 0.0) + (1 - a) * p2.get(k, 0.0) for k in p1.keys() | p2.keys()}


def kombiniere(char: dict[str, float], emb: dict[str, float], params: dict, k: int = 5):
    """Top-k (id, score) of the mixed softmax distributions, best first (ties by id)."""
    p = mische(softmax(char, params["t1"]), softmax(emb, params["t2"]), params["a"])
    return sorted(p.items(), key=lambda x: (-x[1], x[0]))[:k]


def klassen_docs(entries: list[dict], rows: list[dict], titel_gewicht: int = 2):
    """One document per entry id and the list of negative rows."""
    docs = {e["id"]: " ".join([e["titel"]] * titel_gewicht + [e["text"]]) for e in entries}
    neg = []
    for r in rows:
        if r["id"] == UNBEKANNT:
            neg.append(r["text"])
        elif r["id"] in docs:
            docs[r["id"]] += " " + r["text"]
    return docs, neg
