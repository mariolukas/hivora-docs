import json
import random

from pipeline import dataset
from pipeline.knowledge import Entry


def entry(i="faq/x", titel="Wie lange hält die Powerbank?"):
    return Entry(i, "faq", "sense", titel, "Etwa zwei Wochen.", "/q#x", None)


def fake(answer):
    return lambda system, user, config=None: answer


def test_paraphrasen_parses_list_in_prose():
    assert dataset.paraphrasen(entry(), 2, fake('Hier:\n["a", "b"]')) == ["a", "b"]


def test_paraphrasen_takes_first_parseable_list():
    out = dataset.paraphrasen(entry(), 2, fake('[kaputt\nDann: ["a"] und ["b"]'))
    assert out == ["a"]


def test_paraphrasen_dedup():
    answer = json.dumps(["Wie lange hält's?", "wie lange hält's", "Wie LANGE hält's!!", "Anders"],
                        ensure_ascii=False)
    assert dataset.paraphrasen(entry(), 4, fake(answer)) == ["Wie lange hält's?", "Anders"]


def test_paraphrasen_drops_long_and_non_strings():
    answer = json.dumps(["x" * 201, 5, "", "ok"])
    assert dataset.paraphrasen(entry(), 4, fake(answer)) == ["ok"]


def test_tippfehler_deterministic():
    text = "Wie lange hält die Powerbank im Gerät?"
    a = dataset.tippfehler(text, random.Random(3))
    b = dataset.tippfehler(text, random.Random(3))
    assert a == b and a != text


def test_tippfehler_always_changes():
    for seed in range(200):
        for text in ("Größe", "ab", "Gerät kaufen"):
            assert dataset.tippfehler(text, random.Random(seed)) != text


def test_leak_guard():
    testset = [{"frage": "wie lange hält die powerbank", "erwartet": "faq/x", "typ": "direkt"}]
    rows = dataset.build_dataset(
        [entry()], testset, n_para=2, n_typo=0, n_neg=0,
        complete=fake('["Wie lange hält die Powerbank?", "Wann ist der Akku leer?"]'))
    texts = [r["text"] for r in rows]
    assert "Wie lange hält die Powerbank?" not in texts
    assert "Wann ist der Akku leer?" in texts


def test_unknown_label():
    def complete(system, user, config=None):
        if "fachfremde" in user:
            return '["Wie wird das Wetter?", "Was kostet Brot?", "Wer ist Kanzler?"]'
        return '["Wie lange hält der Akku?"]'

    rows = dataset.build_dataset([entry()], [], n_para=1, n_typo=0, n_neg=3, complete=complete)
    neg = [r for r in rows if r["id"] == "unbekannt"]
    assert len(neg) == 3
    assert all(r["id"] == "faq/x" for r in rows if r not in neg)


def test_build_adds_typos_and_is_deterministic():
    answer = '["Wie lange hält der Akku?", "Akkulaufzeit?", "Hält die Powerbank lange?"]'
    kw = dict(n_para=3, n_typo=2, n_neg=0, complete=fake(answer))
    a = dataset.build_dataset([entry()], [], **kw)
    b = dataset.build_dataset([entry()], [], **kw)
    assert a == b
    assert len(a) >= 3 + 2
    assert {r["id"] for r in a} == {"faq/x"}


def test_build_checkpoint_resumes(tmp_path):
    calls = []

    def counting(system, user, config=None):
        calls.append(user)
        return '["Eins", "Zwei", "Drei"]'

    cp = tmp_path / "raw.jsonl"
    dataset.build_dataset([entry()], [], n_para=3, n_typo=0, n_neg=0, complete=counting,
                          checkpoint=cp)
    n = len(calls)
    dataset.build_dataset([entry()], [], n_para=3, n_typo=0, n_neg=0, complete=counting,
                          checkpoint=cp)
    assert len(calls) == n


def test_build_skips_failed_entry_without_checkpoint(tmp_path):
    cp = tmp_path / "raw.jsonl"
    stats = {}
    rows = dataset.build_dataset([entry()], [], n_para=3, n_typo=2, n_neg=0, complete=fake(""),
                                 checkpoint=cp, stats=stats)
    assert rows[0]["text"] == "Wie lange hält die Powerbank?"  # title (plus typos) only
    assert stats["failed"] == ["faq/x"]
    assert not cp.exists()
