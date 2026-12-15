"""Export the static browser artifacts (knowledge, train data, embedding variant, manifest)."""
from __future__ import annotations

import argparse
import gzip
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from .embed import effective_matrix, embed_texts, lda_projektion, quantize
from .knowledge import assert_public

NEO_LIMIT = 500_000          # bytes, raw model.neo.de.json
EMB_GZIP_LIMIT = 15_000_000  # bytes, gzip sum of emb/*
# Pipeline-only entry fields that are not shipped (design 8.1): `quelle` is a vault path.
NOT_SHIPPED = ("quelle",)


def _git_head(cwd: Path) -> str:
    """Short HEAD; "-dirty" if the tree has uncommitted changes (the artifacts are usually
    committed after the export, so a clean HEAD alone would claim the wrong commit)."""
    try:
        git = lambda *a: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True,  # noqa: E731
                                        text=True).stdout.strip()
        head = git("rev-parse", "--short", "HEAD")
        return (head + "-dirty" if git("status", "--porcelain") else head) or "unbekannt"
    except (OSError, subprocess.CalledProcessError):
        return "unbekannt"


def _write_text(path: Path, text: str) -> None:
    assert_public(text)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def shipped_entries(entries: list[dict]) -> list[dict]:
    """Entries as shipped in knowledge.de.json: without the pipeline-only fields."""
    return [{k: v for k, v in e.items() if k not in NOT_SHIPPED} for e in entries]


def write_manifest(out: Path, eintraege: int, trainzeilen: int, erzeugt: str | None = None) -> dict:
    """Write `out/manifest.json` (sizes of every shipped file, no provenance) and return it."""
    out = Path(out)
    # Draft dialogs (make dialog-entwurf, gitignored) are local only and never listed.
    files = sorted(p for p in out.rglob("*")
                   if p.is_file() and p.name != "manifest.json" and not p.name.endswith(".entwurf.json"))
    manifest = {
        "erzeugt": erzeugt or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "eintraege": eintraege,
        "trainzeilen": trainzeilen,
        "groessen": {p.relative_to(out).as_posix(): p.stat().st_size for p in files},
        "groessen_gzip": {p.relative_to(out).as_posix(): len(gzip.compress(p.read_bytes(), 9)) for p in files},
    }
    _write_text(out / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=1))
    return manifest


def write_build_record(path: Path, manifest: dict, vault_commit: str | None = None,
                       docs_commit: str | None = None) -> dict:
    """Write the unshipped build record (provenance) next to the training data."""
    record = {
        "erzeugt": manifest["erzeugt"],
        "eintraege": manifest["eintraege"],
        "trainzeilen": manifest["trainzeilen"],
        "vault_commit": vault_commit or os.environ.get("VAULT_COMMIT") or "unbekannt",
        "docs_commit": docs_commit or os.environ.get("DOCS_COMMIT") or _git_head(Path(__file__).parent),
    }
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return record


def export(out: Path, knowledge: Path, train: Path, model, vault_commit: str | None = None,
           docs_commit: str | None = None, projektion: np.ndarray | None = None,
           hybrid: dict | None = None, record: Path | None = None) -> dict:
    """Write all artifacts into `out` and return the manifest.

    `model` needs `.tokenizer` (a `tokenizers.Tokenizer`) and `.embedding` (Model2Vec StaticModel
    or anything with the same attributes). The Neo model (`model.neo.de.json`), if already
    present in `out`, is listed in the manifest. Raises ValueError on non-public markers.
    `projektion` (dims x k, e.g. from `embed.lda_projektion`) is baked into the vocabulary;
    `hybrid` (C, ew, min_df, ns) trains the hybrid recognizer -> hybrid/*.
    The shipped manifest carries no provenance; `vault_commit`/`docs_commit` go to the unshipped
    build record `record` (if given). Shipped entries lose the pipeline-only `quelle` field.
    """
    out = Path(out)
    entries = json.loads(Path(knowledge).read_text(encoding="utf-8"))
    rows = [json.loads(line) for line in Path(train).read_text(encoding="utf-8").splitlines() if line.strip()]
    for e in entries:
        assert_public(e["titel"] + "\n" + e["text"])

    _write_text(out / "knowledge.de.json", json.dumps(shipped_entries(entries), ensure_ascii=False))
    _write_text(out / "train.de.json", json.dumps(rows, ensure_ascii=False))

    matrix = effective_matrix(model)
    if projektion is not None:
        matrix = (matrix @ projektion).astype(np.float32)
    vocab_q, vocab_scale = quantize(matrix)
    # Train vectors come from the dequantized matrix so they match what the browser computes.
    deq = vocab_q.astype(np.float32) * vocab_scale
    vecs = embed_texts(model.tokenizer, deq, [r["text"] for r in rows])
    train_q, train_scale = quantize(vecs)

    emb = out / "emb"
    emb.mkdir(parents=True, exist_ok=True)
    _write_text(emb / "tokenizer.json", model.tokenizer.to_str())
    (emb / "vocab-emb.i8.bin").write_bytes(vocab_q.tobytes())
    (emb / "train-vecs.i8.bin").write_bytes(train_q.tobytes())
    _write_text(emb / "scale.json", json.dumps({"vocab": vocab_scale, "train": train_scale,
                                                "dims": int(matrix.shape[1]), "rows": int(matrix.shape[0]),
                                                "train_rows": len(rows)}))
    _write_text(emb / "train-ids.json", json.dumps([r["id"] for r in rows], ensure_ascii=False))

    if hybrid is not None:
        from . import hybrid as hyb
        # The hybrid sees exactly the sentence vectors the browser computes (dequantized emb/*).
        m = hyb.trainiere(rows, entries, lambda ts: embed_texts(model.tokenizer, deq, ts),
                          ns=tuple(hybrid.get("ns", hyb.NS)), min_df=hybrid.get("min_df", 2),
                          C=hybrid.get("C", 10.0), ew=hybrid.get("ew", 0.5))
        meta, _ = m.als_json()
        assert_public(json.dumps(meta, ensure_ascii=False))
        hyb.exportiere(m, out)

    manifest = write_manifest(out, len(entries), len(rows))
    if record is not None:
        write_build_record(record, manifest, vault_commit, docs_commit)
    sizes, gz = manifest["groessen"], manifest["groessen_gzip"]

    if sizes.get("model.neo.de.json", 0) >= NEO_LIMIT:
        raise ValueError(f"model.neo.de.json is {sizes['model.neo.de.json']} bytes, limit {NEO_LIMIT}")
    emb_gz = sum(v for k, v in gz.items() if k.startswith("emb/"))
    if emb_gz >= EMB_GZIP_LIMIT:
        raise ValueError(f"emb/* gzip sum is {emb_gz} bytes, limit {EMB_GZIP_LIMIT}")
    return manifest


def main() -> None:
    from model2vec import StaticModel

    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--knowledge", type=Path, required=True)
    ap.add_argument("--train", type=Path, required=True)
    ap.add_argument("--model", type=Path, required=True, help="saved distilled StaticModel directory")
    ap.add_argument("--lda", type=float, default=None, metavar="SHRINKAGE",
                    help="bake an LDA projection fitted on the training rows into the vocabulary")
    ap.add_argument("--hybrid", type=Path, default=None, help="hybrid parameters (JSON) -> hybrid/*")
    ap.add_argument("--record", type=Path, default=None,
                    help="unshipped build record with vault/docs commits (e.g. data/build-record.json)")
    a = ap.parse_args()
    model = StaticModel.from_pretrained(a.model)
    proj = None
    if a.lda is not None:
        rows = [json.loads(x) for x in a.train.read_text(encoding="utf-8").splitlines() if x.strip()]
        base = effective_matrix(model)
        q, s = quantize(base)
        x = embed_texts(model.tokenizer, q.astype(np.float32) * s, [r["text"] for r in rows])
        proj = lda_projektion(x, [r["id"] for r in rows], shrinkage=a.lda)
    hyb = json.loads(a.hybrid.read_text(encoding="utf-8")) if a.hybrid else None
    m = export(a.out, a.knowledge, a.train, model, projektion=proj, hybrid=hyb, record=a.record)
    print(json.dumps({k: m[k] for k in ("eintraege", "trainzeilen")}))
    for k, v in m["groessen"].items():
        print(f"{k:28s} {v:>10d} raw {m['groessen_gzip'][k]:>10d} gzip")


if __name__ == "__main__":
    main()
