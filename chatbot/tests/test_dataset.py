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


# --- strict generation (round 2) ---

def entries3():
    return [
        Entry("faq/akku", "faq", "sense", "Wie lange hält die Powerbank?", "Etwa zwei Wochen am Locktopf.", "/q#a", None),
        Entry("faq/akku-nacht", "faq", "sense", "Powerbank schaltet nachts ab", "Die Powerbank schaltet bei wenig Strom ab.", "/q#b", None),
        Entry("faq/app", "faq", "app", "Kostet die App etwas?", "Nein, HornetLog ist kostenlos.", "/q#c", None),
    ]


def test_nachbarn_ranks_by_token_overlap_and_excludes_self():
    nb = dataset.nachbarn(entries3(), k=2)
    assert nb["faq/akku"][0] == "Powerbank schaltet nachts ab"
    assert "Wie lange hält die Powerbank?" not in nb["faq/akku"]
    assert len(nb["faq/app"]) == 2


def test_fragen_streng_prompt_names_product_and_neighbours():
    seen = {}

    def complete(system, user, config=None):
        seen["system"], seen["user"] = system, user
        return '["Wie lange läuft der Locktopf mit einer Powerbank?"]'

    e = entries3()[0]
    out = dataset.fragen_streng(e, 5, ["Powerbank schaltet nachts ab"], complete)
    assert out == ["Wie lange läuft der Locktopf mit einer Powerbank?"]
    assert "Powerbank schaltet nachts ab" in seen["user"]
    assert dataset.PRODUKTE["sense"] in seen["user"]
    assert "für sich allein" in seen["system"]


def test_luecken_prompt_lists_all_titles():
    seen = {}

    def complete(system, user, config=None):
        seen["user"] = user
        return '["Gibt es die App auf Klingonisch?"]'

    out = dataset.luecken(entries3(), 3, complete)
    assert out == ["Gibt es die App auf Klingonisch?"]
    for e in entries3():
        assert e.titel in seen["user"]


def test_build_dataset_strict_uses_strict_generators_and_extra_negatives():
    def complete(system, user, config=None):
        if "fachfremde" in user:
            return '["Wie wird das Wetter?"]'
        if "nicht beantwortet" in user:
            return '["Gibt es die App auf Klingonisch?"]'
        return '["Frage A zum Locktopf", "Frage B zum Locktopf"]' if "Locktopf" in user else '["Frage zur App"]'

    stats = {}
    rows = dataset.build_dataset(entries3(), [], n_para=2, n_typo=0, n_neg=1, n_luecken=1,
                                 complete=complete, streng=True, stats=stats)
    neg = {r["text"] for r in rows if r["id"] == "unbekannt"}
    assert neg == {"Wie wird das Wetter?", "Gibt es die App auf Klingonisch?"}
    assert stats["luecken"] == 1
    assert {"text": "Wie lange hält die Powerbank?", "id": "faq/akku"} in rows  # title kept


def test_leak_guard_is_order_insensitive_and_catches_subsets():
    # same words in another order, plus one extra word: Jaccard 0.8 -> dropped
    testset = [{"frage": "hält die powerbank wie lange", "erwartet": "faq/x", "typ": "direkt"}]
    rows = dataset.build_dataset(
        [entry()], testset, n_para=1, n_typo=0, n_neg=0,
        complete=fake('["Wann ist der Akku leer?"]'))
    assert "Wie lange hält die Powerbank?" not in [r["text"] for r in rows]


def test_first_list_salvages_strings_from_truncated_list():
    answer = '```json\n["Erste Frage?", "Zweite \\"Frage\\"?", "Dritte Fr'
    assert dataset._first_list(answer) == ["Erste Frage?", 'Zweite "Frage"?']


def test_capped_body_sets_max_tokens():
    body = dataset._capped_body("sys", "usr", model="m", temperature=0.7, max_tokens=123)
    assert body["max_tokens"] == 123 and body["model"] == "m"
    assert body["chat_template_kwargs"] == {"enable_thinking": False}
    assert body["messages"] == [{"role": "system", "content": "sys"}, {"role": "user", "content": "usr"}]


def test_vereinige_keeps_first_occurrence_after_normalize():
    a = [{"text": "Wie lange hält's?", "id": "faq/x"}, {"text": "Wetter?", "id": "unbekannt"}]
    b = [{"text": "wie lange hält s", "id": "faq/y"}, {"text": "Neu", "id": "faq/y"}]
    assert dataset.vereinige([a, b]) == [a[0], a[1], b[1]]


def test_luecken_prompt_is_category_free():
    for word in ("Sprachen", "Preise", "Zubehör", "Pflege", "Datenexport", "Garantie", "zum Beispiel"):
        assert word not in dataset.LUECKEN_SYSTEM
    assert dataset.LUECKEN_KEY != "unbekannt/luecken"  # round-2 gap questions are discarded


def test_unknown_leak_guard_is_stricter_for_negatives():
    # Jaccard 0.6 to a test question: allowed for an entry row, dropped for an unbekannt row
    testset = [{"frage": "kann ich fotos als csv exportieren", "erwartet": "unbekannt", "typ": "direkt"}]

    def complete(system, user, config=None):
        if "fachfremde" in user:
            return '["Kann ich die Fotos als CSV laden?", "Wie wird das Wetter?"]'
        return '["Kann ich Fotos als CSV sehen?"]'

    stats = {}
    rows = dataset.build_dataset([entry()], testset, n_para=1, n_typo=0, n_neg=2, complete=complete,
                                 stats=stats)
    texts = [r["text"] for r in rows]
    assert "Kann ich Fotos als CSV sehen?" in texts
    assert "Kann ich die Fotos als CSV laden?" not in texts
    assert "Wie wird das Wetter?" in texts
    assert stats["leak_unbekannt"] == 1
    assert stats["max_jaccard_unbekannt"] < dataset.LEAK_JACCARD_UNBEKANNT
