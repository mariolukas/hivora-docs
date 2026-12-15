import json
from pathlib import Path

import numpy as np
import pytest
from tokenizers import Tokenizer, models, normalizers, pre_tokenizers

from pipeline.embed import embed_texts, quantize
from pipeline.export import export

CHATBOT = Path(__file__).resolve().parent.parent
# The local build (make knowledge) if present, else the committed shipped copy (same entries).
_CACHE = CHATBOT / ".cache" / "knowledge.de.json"
KNOWLEDGE = _CACHE if _CACHE.exists() else CHATBOT / "poc" / "public" / "artefakte" / "knowledge.de.json"
TRAIN = Path(__file__).resolve().parent.parent / "data" / "train" / "train.de.jsonl"


class FakeModel:
    """Duck-typed stand-in for a model2vec StaticModel (tokenizer + embedding matrix)."""

    def __init__(self):
        vocab = {"[UNK]": 0, "powerbank": 1, "geht": 2, "aus": 3, "app": 4, "sync": 5}
        tok = Tokenizer(models.WordPiece(vocab, unk_token="[UNK]"))
        tok.normalizer = normalizers.BertNormalizer(lowercase=True)
        tok.pre_tokenizer = pre_tokenizers.BertPreTokenizer()
        self.tokenizer = tok
        rng = np.random.default_rng(0)
        self.embedding = rng.normal(size=(len(vocab), 8)).astype(np.float32)


def _write_inputs(tmp_path: Path, text: str = "Lade die Powerbank."):
    knowledge = [{"id": "faq/a", "art": "faq", "produkt": "sense", "titel": "A", "text": text,
                  "quelle": "/x#a", "geloest": None}]
    train = [{"text": "powerbank geht aus", "id": "faq/a"}, {"text": "app sync", "id": "unbekannt"}]
    k = tmp_path / "knowledge.json"
    k.write_text(json.dumps(knowledge, ensure_ascii=False), encoding="utf-8")
    t = tmp_path / "train.jsonl"
    t.write_text("\n".join(json.dumps(r) for r in train), encoding="utf-8")
    return k, t


def test_quantize_roundtrip():
    rng = np.random.default_rng(1)
    m = rng.normal(size=(100, 256)).astype(np.float32)
    q, scale = quantize(m)
    assert q.dtype == np.int8
    deq = q.astype(np.float32) * scale
    cos = (m * deq).sum(1) / (np.linalg.norm(m, axis=1) * np.linalg.norm(deq, axis=1))
    assert (cos >= 0.99).all()


def test_embed_texts_unit_norm():
    vecs = embed_texts(FakeModel().tokenizer, FakeModel().embedding, ["Powerbank geht aus", "app sync"])
    assert vecs.shape == (2, 8)
    assert np.allclose(np.linalg.norm(vecs, axis=1), 1.0, atol=1e-5)


def test_export_manifest_sizes(tmp_path):
    k, t = _write_inputs(tmp_path)
    out = tmp_path / "out"
    record = tmp_path / "build-record.json"
    export(out, knowledge=k, train=t, model=FakeModel(), vault_commit="abc1234", docs_commit="def5678",
           record=record)
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert man["eintraege"] == 1 and man["trainzeilen"] == 2
    assert "erzeugt" in man
    # Provenance stays in the unshipped build record, never in the shipped manifest.
    assert "vault_commit" not in man and "docs_commit" not in man
    rec = json.loads(record.read_text(encoding="utf-8"))
    assert rec["vault_commit"] == "abc1234" and rec["docs_commit"] == "def5678"
    assert rec["erzeugt"] == man["erzeugt"] and not (out / record.name).exists()
    for name in ("knowledge.de.json", "train.de.json", "emb/tokenizer.json", "emb/vocab-emb.i8.bin",
                 "emb/scale.json", "emb/train-vecs.i8.bin", "emb/train-ids.json"):
        assert name in man["groessen"], name
    for name, size in man["groessen"].items():
        assert (out / name).stat().st_size == size
    assert man["groessen"]["emb/vocab-emb.i8.bin"] == 6 * 8
    assert man["groessen"]["emb/train-vecs.i8.bin"] == 2 * 8
    assert json.loads((out / "emb/train-ids.json").read_text()) == ["faq/a", "unbekannt"]
    scale = json.loads((out / "emb/scale.json").read_text())
    assert scale["dims"] == 8 and scale["vocab"] > 0 and scale["train"] > 0


def test_shipped_knowledge_has_no_vault_paths(tmp_path):
    k, t = _write_inputs(tmp_path)
    out = tmp_path / "out"
    export(out, knowledge=k, train=t, model=FakeModel())
    shipped = json.loads((out / "knowledge.de.json").read_text(encoding="utf-8"))
    assert list(shipped[0]) == ["id", "art", "produkt", "titel", "text", "geloest"]


def test_committed_artifacts_carry_no_provenance():
    art = CHATBOT / "poc" / "public" / "artefakte"
    man = json.loads((art / "manifest.json").read_text(encoding="utf-8"))
    assert "vault_commit" not in man and "docs_commit" not in man
    assert all("quelle" not in e for e in json.loads((art / "knowledge.de.json").read_text(encoding="utf-8")))


def test_export_public(tmp_path):
    k, t = _write_inputs(tmp_path, text="Lade die Powerbank.[^1]")
    with pytest.raises(ValueError):
        export(tmp_path / "out", knowledge=k, train=t, model=FakeModel(),
               vault_commit="x", docs_commit="y")


def test_train_ids_covered_by_knowledge():
    ids = {e["id"] for e in json.loads(KNOWLEDGE.read_text(encoding="utf-8"))}
    train_ids = {json.loads(line)["id"] for line in TRAIN.read_text(encoding="utf-8").splitlines() if line}
    assert train_ids - {"unbekannt"} <= ids


def test_lda_projection_separates_classes():
    from pipeline.embed import lda_projektion
    rng = np.random.default_rng(3)
    # class signal in dim 0 is small next to large noise in dims 1..7
    n = 200
    y = np.array(["a", "b"] * (n // 2))
    x = rng.normal(size=(n, 8)) * np.array([0.1] + [3.0] * 7)
    x[:, 0] += np.where(y == "a", 0.5, -0.5)
    w = lda_projektion(x.astype(np.float32), list(y), shrinkage=0.001)
    assert w.shape == (8, 1)
    z = (x @ w)[:, 0]
    acc = max(((z > 0) == (y == "a")).mean(), ((z < 0) == (y == "a")).mean())
    assert acc > 0.95


def test_export_applies_projection_and_trains_hybrid(tmp_path):
    k, t = _write_inputs(tmp_path)
    out = tmp_path / "out"
    proj = np.eye(8, 3, dtype=np.float32)
    export(out, knowledge=k, train=t, model=FakeModel(), vault_commit="a", docs_commit="b",
           projektion=proj, hybrid={"C": 10.0, "ew": 0.5, "min_df": 1, "ns": [3, 4, 5]})
    scale = json.loads((out / "emb/scale.json").read_text())
    assert scale["dims"] == 3
    assert (out / "emb/vocab-emb.i8.bin").stat().st_size == 6 * 3
    meta = json.loads((out / "hybrid/modell.json").read_text())
    assert meta["klassen"] == ["faq/a", "unbekannt"] and meta["dims"] == 3
    groessen = json.loads((out / "manifest.json").read_text())["groessen"]
    assert groessen["hybrid/gewichte.i8.bin"] == 2 * (len(meta["grams"]) + 3)


def test_git_head_marks_dirty_tree(tmp_path):
    import subprocess
    from pipeline.export import _git_head
    run = lambda *a: subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True)  # noqa: E731
    run("init", "-q")
    run("-c", "user.email=x@y", "-c", "user.name=x", "commit", "-q", "--allow-empty", "-m", "x")
    clean = _git_head(tmp_path)
    assert clean and not clean.endswith("-dirty")
    (tmp_path / "f").write_text("x")
    assert _git_head(tmp_path) == clean + "-dirty"


def test_export_manifest_skips_draft_dialogs(tmp_path):
    """dialoge.entwurf.json (make dialog-entwurf) is local only and never named in the manifest."""
    k, t = _write_inputs(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    (out / "dialoge.de.json").write_text("[]", encoding="utf-8")
    (out / "dialoge.entwurf.json").write_text("[]", encoding="utf-8")
    export(out, knowledge=k, train=t, model=FakeModel(), vault_commit="a", docs_commit="b")
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert "dialoge.de.json" in man["groessen"]
    assert not any("entwurf" in name for name in [*man["groessen"], *man["groessen_gzip"]])
