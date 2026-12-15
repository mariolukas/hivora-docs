"""Static-embedding variant: distill a Model2Vec model, quantize it, pre-embed the training sentences.

The browser reproduces `embed_texts` exactly: tokenize with the exported `tokenizer.json`
(its own normalizer, no special tokens), look up the int8 rows of `vocab-emb.i8.bin`, average,
L2-normalize. The shared `normalize()` of the other variants is NOT applied here: the base
tokenizer is a cased/uncased WordPiece model whose vocabulary contains real umlauts, and its
tokenizer.json already carries the right normalizer.
"""
from __future__ import annotations

import json

import numpy as np

MAX_VOCAB = 64_000


def check_base(base: str) -> dict:
    """Return info about the base tokenizer; raise if it is not WordPiece or has > 64k tokens."""
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(hf_hub_download(base, "tokenizer.json"))
    model_type = json.loads(tok.to_str())["model"]["type"]
    size = tok.get_vocab_size()
    if model_type != "WordPiece":
        raise ValueError(f"{base}: tokenizer is {model_type}, expected WordPiece")
    if size > MAX_VOCAB:
        raise ValueError(f"{base}: vocabulary has {size} tokens, limit is {MAX_VOCAB}")
    return {"base": base, "type": model_type, "vocab": size}


def distill(base: str, dims: int = 256):
    """Distill `base` (a sentence-transformer) into a Model2Vec StaticModel with `dims` dimensions."""
    from model2vec.distill import distill as m2v_distill

    check_base(base)
    return m2v_distill(model_name=base, pca_dims=dims)


def quantize(m: np.ndarray) -> tuple[np.ndarray, float]:
    """Symmetric int8 quantization with one scale per matrix: m ~ q * scale."""
    peak = float(np.abs(m).max())
    scale = peak / 127.0 if peak > 0 else 1.0
    q = np.clip(np.rint(m / scale), -127, 127).astype(np.int8)
    return q, scale


def effective_matrix(model) -> np.ndarray:
    """One row per tokenizer id, with Model2Vec's token mapping and token weights baked in."""
    emb = np.asarray(model.embedding, dtype=np.float32)
    mapping = getattr(model, "token_mapping", None)
    if mapping is not None:
        emb = emb[np.asarray(mapping)]
    weights = getattr(model, "weights", None)
    if weights is not None:
        emb = emb * np.asarray(weights, dtype=np.float32)[:, None]
    return emb


def embed_texts(tokenizer, matrix: np.ndarray, texts: list[str]) -> np.ndarray:
    """Mean of the token rows, L2-normalized (zero vector if a text has no tokens)."""
    out = np.zeros((len(texts), matrix.shape[1]), dtype=np.float32)
    for i, enc in enumerate(tokenizer.encode_batch(list(texts), add_special_tokens=False)):
        if enc.ids:
            out[i] = matrix[enc.ids].mean(axis=0)
    norms = np.linalg.norm(out, axis=1, keepdims=True)
    return out / np.where(norms == 0, 1.0, norms)


def lda_projektion(x: np.ndarray, ids: list[str], shrinkage: float = 0.3,
                   dims: int | None = None) -> np.ndarray:
    """Linear discriminant projection (dims x k, k <= classes - 1) fitted on sentence vectors.

    Within-class scatter is shrunk towards a scaled identity, (1 - s) Sw + s tr(Sw)/d I, then the
    generalized eigenproblem Sb v = l Sw v is solved through whitening. Because a sentence vector is
    the mean of its token rows, `matrix @ W` bakes the projection into the vocabulary and the browser
    contract (mean, L2-normalize, cosine) stays unchanged.
    """
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(ids)
    classes = sorted(set(ids))
    d = x.shape[1]
    mu = x.mean(axis=0)
    sw = np.zeros((d, d))
    sb = np.zeros((d, d))
    for c in classes:
        xc = x[y == c]
        mc = xc.mean(axis=0)
        sw += (xc - mc).T @ (xc - mc)
        sb += len(xc) * np.outer(mc - mu, mc - mu)
    sw /= len(x)
    sb /= len(x)
    sw = (1 - shrinkage) * sw + shrinkage * np.trace(sw) / d * np.eye(d)
    evals, evecs = np.linalg.eigh(sw)
    whiten = evecs / np.sqrt(evals)  # sw^-1/2 (up to rotation)
    lb, vb = np.linalg.eigh(whiten.T @ sb @ whiten)
    order = np.argsort(lb)[::-1]
    k = min(dims or len(classes) - 1, len(classes) - 1, d)
    return (whiten @ vb[:, order[:k]]).astype(np.float32)
