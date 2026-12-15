"""Training data for the intent classifier: LLM paraphrases, typos and negatives."""
import json
import random
import re
import sys
from pathlib import Path

from .knowledge import Entry
from .normalize import normalize
from .testset import UNKNOWN, load_testset

MAX_LEN = 200
MAX_TOKENS = 2500  # a looping model is cut off here instead of decoding for minutes
_STRING = re.compile(r'"(?:[^"\\]|\\.)*"')
LEAK_JACCARD = 0.8
LEAK_JACCARD_UNBEKANNT = 0.5  # stricter for negatives: they must not paraphrase a test question
_BATCH = 30
_UMLAUT = {"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss"}

PARA_SYSTEM = (
    "Du hilfst beim Erstellen von Trainingsdaten für einen Support-Chatbot rund um "
    "Hornissen-Meldungen und Imkerei-Technik. Du bekommst einen Wissenseintrag und "
    "formulierst Fragen, mit denen Imker ohne Technikwissen genau diesen Eintrag "
    "ansteuern würden. Mische du-Form und Sie-Form, kurze und lange Fragen, "
    "Umgangssprache und ganze Sätze. Füge keine Fakten hinzu, die nicht im Eintrag "
    "stehen, und benutze keine Fachbegriffe, die ein Laie nicht kennt. Antworte nur "
    "mit einer JSON-Liste von Strings, ohne weiteren Text."
)
NEG_SYSTEM = (
    "Du hilfst beim Erstellen von Trainingsdaten für einen Support-Chatbot für "
    "Hornissen-Meldungen und Imkerei-Technik. Erzeuge Fragen, die der Chatbot nicht "
    "beantworten kann, weil sie fachfremd sind: Alltag, Wetter, Kochen, Politik, Sport, "
    "Computer, andere Produkte, Smalltalk, aber auch Imkerei-Themen ohne Bezug zur "
    "Hivora-Technik. Mische du-Form und Sie-Form, kurze und lange Fragen, "
    "Umgangssprache. Antworte nur mit einer JSON-Liste von Strings, ohne weiteren Text."
)


# Round 2: stricter prompts. Every question must stand alone and name the device or feature.
PRODUKTE = {
    "app": "die kostenlose App HornetLog (Hornissen-App) zum Melden von Sichtungen",
    "sense": "Hivora Sense, der selbst gebaute Kamera-Locktopf (ESP32-Kamera, Gerätesoftware, "
             "WLAN, SD-Karte, Powerbank, 3D-Druckteile)",
    "cloud": "die Webseite hivora.eu mit Benutzerkonto",
    "allgemein": "Hivora allgemein (App HornetLog, Kamera-Locktopf Hivora Sense, Webseite hivora.eu)",
}
STRENG_SYSTEM = (
    "Du erzeugst Trainingsdaten für den Support-Chatbot von Hivora. Zu Hivora gehören die "
    "kostenlose App HornetLog zum Melden der Asiatischen Hornisse, der selbst gebaute "
    "Kamera-Locktopf Hivora Sense und die Webseite hivora.eu mit Benutzerkonto. Du bekommst "
    "EINEN Wissenseintrag und schreibst Fragen und Problembeschreibungen echter Nutzer, die "
    "genau dieser Eintrag beantwortet.\n"
    "Regeln:\n"
    "1. Jede Frage ist für sich allein verständlich, ohne vorheriges Gespräch. Keine Bezüge wie "
    "„da“, „das dort“, „dieser Weg“, „die Sichtung“ ohne zu sagen, worum es geht.\n"
    "2. Jede Frage nennt das Gerät oder die Funktion: App/HornetLog, Locktopf (Laien sagen auch "
    "Topf, Kameratopf, Kamera, Gerät, Falle), Webseite/Konto, Karte, Sichtung/Meldung, Nest, "
    "Software/Firmware, Powerbank/Akku, SD-Karte, WLAN, Live-Bild usw.\n"
    "3. Decke die Situationen, Ursachen, Schritte und Details aus dem Eintragstext ab, nicht nur "
    "Umformulierungen des Titels. Schildere auch Symptome aus Nutzersicht („bei mir passiert …“).\n"
    "4. Mische die Tonlage: ein Drittel ganze, höfliche Sätze, ein Drittel umgangssprachlich und "
    "knapp (gern klein geschrieben, ohne Satzzeichen), ein Drittel Stichworte oder sehr kurze "
    "Fragen. Ab und zu ein Tippfehler. Nutze Alltagswörter statt der Wörter aus dem Titel.\n"
    "5. Keine Frage darf besser zu einem der genannten anderen Einträge passen.\n"
    "6. Erfinde nichts, was dem Eintrag widerspricht.\n"
    "Antworte nur mit einer JSON-Liste von Strings, ohne weiteren Text."
)
# Category-free on purpose: the first version listed topics that mirrored the test unknowns
# (fix round 1). Only a neutral product description and the answered titles are given.
LUECKEN_SYSTEM = (
    "Du erzeugst Trainingsdaten für den Support-Chatbot von Hivora. Hivora besteht aus drei "
    "Teilen: HornetLog, einer kostenlosen Handy-App, mit der man Sichtungen der Asiatischen "
    "Hornisse meldet; Hivora Sense, einem selbst gebauten Locktopf mit Kamera, der Hornissen "
    "fotografiert und erkennt; und der Webseite hivora.eu mit Benutzerkonto. Der Chatbot kennt "
    "nur die Einträge, deren Titel du bekommst; was diese Einträge beantworten, ist abgedeckt. "
    "Schreibe realistische Nutzerfragen zu Hivora, auf die keiner dieser Einträge eine Antwort "
    "gibt. Jede Frage ist für sich allein verständlich. Mische ganze Sätze, Umgangssprache und "
    "kurze Fragen. Antworte nur mit einer JSON-Liste von Strings, ohne weiteren Text."
)


def _llm():
    """Import tools/llm.py lazily: only real generation needs it, tests use fakes."""
    import llm
    return llm


def _complete(complete):
    return complete if complete is not None else _llm().complete


def _first_list(answer: str) -> list:
    decoder = json.JSONDecoder()
    pos = answer.find("[")
    while pos != -1:
        try:
            value, _ = decoder.raw_decode(answer, pos)
        except ValueError:
            value = None
        if isinstance(value, list):
            return value
        pos = answer.find("[", pos + 1)
    # A capped (looping) answer ends inside the list: keep its complete string literals.
    start = answer.find("[")
    if start == -1:
        return []
    out = []
    for m in _STRING.finditer(answer, start):
        try:
            out.append(json.loads(m.group(0)))
        except ValueError:
            pass
    return out


def _clean(items: list, seen: set[str] | None = None) -> list[str]:
    seen = set() if seen is None else seen
    out = []
    for item in items:
        if not isinstance(item, str):
            continue
        item = item.strip()
        key = normalize(item)
        if not key or len(item) > MAX_LEN or key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def paraphrasen(entry: Entry, n: int, complete=None, avoid: list[str] = ()) -> list[str]:
    user = (f"Eintrag: {entry.titel}\n\n{entry.text}\n\n"
            f"Schreibe {n} verschiedene Fragen dazu als JSON-Liste von Strings.")
    if avoid:
        user += "\n\nDiese Formulierungen gibt es schon, sie dürfen nicht noch einmal vorkommen:\n"
        user += json.dumps(list(avoid), ensure_ascii=False)
    return _clean(_first_list(_complete(complete)(PARA_SYSTEM, user)), {normalize(a) for a in avoid})


def fachfremd(n: int, complete=None, avoid: list[str] = ()) -> list[str]:
    user = f"Schreibe {n} verschiedene fachfremde Fragen als JSON-Liste von Strings."
    if avoid:
        user += "\n\nDiese gibt es schon, nicht wiederholen:\n"
        user += json.dumps(list(avoid)[-40:], ensure_ascii=False)
    return _clean(_first_list(_complete(complete)(NEG_SYSTEM, user)), {normalize(a) for a in avoid})


def nachbarn(entries, k: int = 6) -> dict[str, list[str]]:
    """Titles of the k entries with the highest token overlap (titel + text), per entry id."""
    toks = {e.id: _tokens(e.titel + " " + e.text) for e in entries}
    out = {}
    for e in entries:
        ranked = sorted((o for o in entries if o.id != e.id),
                        key=lambda o: (-_jaccard(toks[e.id], toks[o.id]), o.id))
        out[e.id] = [o.titel for o in ranked[:k]]
    return out


def fragen_streng(entry: Entry, n: int, nachbar_titel: list[str], complete=None,
                  avoid: list[str] = ()) -> list[str]:
    """Stand-alone user questions for one entry (round-2 prompt)."""
    user = (f"Produkt: {PRODUKTE.get(entry.produkt, PRODUKTE['allgemein'])}\n"
            f"Eintrag: {entry.titel}\n\n{entry.text}\n\n"
            "Andere Einträge, die NICHT gemeint sind:\n"
            + "".join(f"- {t}\n" for t in nachbar_titel)
            + f"\nSchreibe {n} verschiedene Fragen zu diesem Eintrag als JSON-Liste von Strings.")
    if avoid:
        user += "\n\nDiese Formulierungen gibt es schon, nicht wiederholen:\n"
        user += json.dumps(list(avoid), ensure_ascii=False)
    return _clean(_first_list(_complete(complete)(STRENG_SYSTEM, user)), {normalize(a) for a in avoid})


def luecken(entries, n: int, complete=None, avoid: list[str] = ()) -> list[str]:
    """In-domain questions that no entry answers (labelled unbekannt)."""
    user = ("Diese Einträge sind schon beantwortet, vermeide ihre Themen:\n"
            + "".join(f"- {e.titel}\n" for e in entries)
            + f"\nSchreibe {n} Fragen, die von diesen Einträgen nicht beantwortet werden, "
            "als JSON-Liste von Strings.")
    if avoid:
        user += "\n\nDiese gibt es schon, nicht wiederholen:\n"
        user += json.dumps(list(avoid)[-60:], ensure_ascii=False)
    return _clean(_first_list(_complete(complete)(LUECKEN_SYSTEM, user)), {normalize(a) for a in avoid})


def _swap(text, rng):
    pos = [i for i in range(len(text) - 1)
           if text[i].isalpha() and text[i + 1].isalpha() and text[i] != text[i + 1]]
    if not pos:
        return text
    i = rng.choice(pos)
    return text[:i] + text[i + 1] + text[i] + text[i + 2:]


def _drop(text, rng):
    pos = [i for i, c in enumerate(text) if c.isalpha()]
    if len(pos) < 2:
        return text
    i = rng.choice(pos)
    return text[:i] + text[i + 1:]


def _umlaut(text, rng):
    pos = [i for i, c in enumerate(text) if c in _UMLAUT]
    if not pos:
        return text
    i = rng.choice(pos)
    return text[:i] + _UMLAUT[text[i]] + text[i + 1:]


def _lower(text, rng):
    return text.lower()


def _space(text, rng):
    pos = [i for i, c in enumerate(text)
           if c == " " and 0 < i < len(text) - 1 and text[i - 1] != " " and text[i + 1] != " "]
    if not pos:
        return text
    i = rng.choice(pos)
    return text[:i] + text[i + 1:]


_TYPOS = (_swap, _drop, _umlaut, _lower, _space)


def tippfehler(text: str, rng: random.Random) -> str:
    """Apply exactly one typo-style disturbance (falls back to others if one is a no-op)."""
    order = list(_TYPOS)
    rng.shuffle(order)
    for fn in order:
        out = fn(text, rng)
        if out != text:
            return out
    return text[:-1] if len(text) > 1 else text


def _tokens(text: str) -> frozenset[str]:
    return frozenset(normalize(text).split())


def _jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


def _load_checkpoint(path: Path | None) -> dict[str, list[str]]:
    done: dict[str, list[str]] = {}
    if path is not None and path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                done[row["id"]] = row["texts"]
    return done


def _save(path: Path | None, key: str, texts: list[str]) -> None:
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"id": key, "texts": texts}, ensure_ascii=False) + "\n")


def _gather(n: int, ask, tries: int = 4) -> list[str]:
    got: list[str] = []
    for _ in range(tries):
        if len(got) >= n:
            break
        got += ask(min(_BATCH, n - len(got)), got)
    return got[:n]


LUECKEN_KEY = "unbekannt/luecken-neutral"  # "unbekannt/luecken" (round 2) was discarded


def build_dataset(entries, testset, n_para=30, n_typo=5, n_neg=150, seed=15,
                  complete=None, checkpoint: Path | None = None,
                  stats: dict | None = None, log=lambda msg: None,
                  streng: bool = False, n_luecken: int = 0) -> list[dict]:
    """Rows {"text", "id"}; id "unbekannt" marks negatives. Generated texts are
    checkpointed per entry, so an interrupted run resumes without new LLM calls.
    `streng` switches to the round-2 prompt (stand-alone questions, neighbour titles);
    `n_luecken` adds in-domain questions no entry answers (labelled unbekannt)."""
    nb = nachbarn(entries) if streng else {}

    def para(e, m, have):
        if streng:
            return fragen_streng(e, m, nb[e.id], complete, have)
        return paraphrasen(e, m, complete, have)

    rng = random.Random(seed)
    done = _load_checkpoint(checkpoint)
    stats = {} if stats is None else stats
    stats.update(generated=0, dup=0, leak=0, leak_unbekannt=0, max_jaccard_unbekannt=0.0,
                 per_entry={}, negatives=0, luecken=0, failed=[])
    test_tokens = [_tokens(t["frage"]) for t in testset]
    seen: set[str] = set()
    rows: list[dict] = []

    def add(text, label):
        key = normalize(text)
        if key in seen:
            stats["dup"] += 1
            return False
        tok = _tokens(text)
        best = max((_jaccard(tok, t) for t in test_tokens), default=0.0)
        if best >= LEAK_JACCARD:
            stats["leak"] += 1
            return False
        if label == UNKNOWN:
            if best >= LEAK_JACCARD_UNBEKANNT:
                stats["leak_unbekannt"] += 1
                return False
            stats["max_jaccard_unbekannt"] = max(stats["max_jaccard_unbekannt"], round(best, 3))
        seen.add(key)
        rows.append({"text": text, "id": label})
        return True

    for k, e in enumerate(entries, 1):
        if e.id not in done:
            done[e.id] = _gather(n_para, lambda m, have: para(e, m, have))
            log(f"[{k}/{len(entries)}] {e.id}: {len(done[e.id])} paraphrases")
            if done[e.id]:
                _save(checkpoint, e.id, done[e.id])
            else:  # not checkpointed: a rerun tries this entry again
                stats["failed"].append(e.id)
        base = [e.titel] + done[e.id]
        stats["generated"] += len(base)
        kept = [t for t in base if add(t, e.id)]
        typo_src = kept[:]
        for _ in range(n_typo if typo_src else 0):
            add(tippfehler(rng.choice(typo_src), rng), e.id)
        stats["per_entry"][e.id] = sum(r["id"] == e.id for r in rows)

    if n_neg:
        if UNKNOWN not in done:
            done[UNKNOWN] = _gather(n_neg, lambda m, have: fachfremd(m, complete, have))
            log(f"negatives: {len(done[UNKNOWN])}")
            if done[UNKNOWN]:
                _save(checkpoint, UNKNOWN, done[UNKNOWN])
            else:
                stats["failed"].append(UNKNOWN)
        stats["generated"] += len(done.get(UNKNOWN, []))
        for t in done.get(UNKNOWN, []):
            add(t, UNKNOWN)
    if n_luecken:
        if LUECKEN_KEY not in done:
            done[LUECKEN_KEY] = _gather(n_luecken, lambda m, have: luecken(entries, m, complete, have))
            log(f"luecken: {len(done[LUECKEN_KEY])}")
            if done[LUECKEN_KEY]:
                _save(checkpoint, LUECKEN_KEY, done[LUECKEN_KEY])
            else:
                stats["failed"].append(LUECKEN_KEY)
        stats["generated"] += len(done.get(LUECKEN_KEY, []))
        stats["luecken"] = sum(add(t, UNKNOWN) for t in done.get(LUECKEN_KEY, []))
    stats["negatives"] = sum(r["id"] == UNKNOWN for r in rows)
    return rows


def _capped_body(system: str, user: str, model: str, temperature: float, max_tokens: int) -> dict:
    # Thinking off: Gemma 4 otherwise spends ~85 % of the tokens on hidden reasoning (and can loop
    # there); llama.cpp passes chat_template_kwargs to the chat template.
    return {"model": model, "temperature": temperature, "max_tokens": max_tokens,
            "chat_template_kwargs": {"enable_thinking": False},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}


def _capped_complete(system: str, user: str, config) -> str:
    """Like llm.complete for the openai provider, but with max_tokens (llm.py has no cap)."""
    import urllib.error
    import urllib.request
    llm = _llm()
    if config.provider != "openai":
        return llm.complete(system, user, config)
    config.validate()
    headers = {"Content-Type": "application/json"}
    if config.api_key:
        headers["Authorization"] = f"Bearer {config.api_key}"
    body = _capped_body(system, user, config.model, config.temperature, MAX_TOKENS)
    req = urllib.request.Request(config.base_url.rstrip("/") + "/chat/completions",
                                 data=json.dumps(body).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=config.timeout) as resp:
            data = json.load(resp)
        content = data["choices"][0]["message"].get("content") or ""
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError) as err:
        raise llm.LLMError(f"{config.label()}: {err}") from err
    if not content.strip():
        raise llm.LLMError(f"{config.label()}: empty answer")
    return llm.clean(content)


def vereinige(listen: list[list[dict]]) -> list[dict]:
    """Concatenate row lists; a text (after normalize) is kept only at its first occurrence."""
    seen: set[str] = set()
    out = []
    for rows in listen:
        for r in rows:
            key = normalize(r["text"])
            if key not in seen:
                seen.add(key)
                out.append(r)
    return out


def robust_complete(system: str, user: str, config=None, tries: int = 3) -> str:
    """llm.complete with a short timeout, a livelier temperature (a low one made the
    model loop for tens of thousands of tokens) and retries; "" after the last failure."""
    import dataclasses
    llm = _llm()
    config = config or dataclasses.replace(llm.LLMConfig.from_env(), temperature=0.7,
                                           timeout=240.0)
    for attempt in range(tries):
        try:
            return _capped_complete(system, user, config)
        except llm.LLMError as err:
            print(f"LLM error (attempt {attempt + 1}/{tries}): {err}", flush=True)
    return ""


def main(knowledge: Path, testset: Path, out_dir: Path, streng: bool = False) -> None:
    """`streng`: round-2 prompts, 40 questions + 8 typos per entry, in-domain negatives;
    checkpoint .cache/dataset-raw-streng.jsonl (round 1: .cache/dataset-raw.jsonl)."""
    import time
    entries = [Entry(**e) for e in json.loads(knowledge.read_text(encoding="utf-8"))]
    tests = load_testset(testset)
    out_dir.mkdir(parents=True, exist_ok=True)
    stats: dict = {}
    t0 = time.time()
    cache = Path(__file__).resolve().parent.parent / ".cache"
    kw = dict(streng=True, n_para=40, n_typo=8, n_luecken=150,
              checkpoint=cache / "dataset-raw-streng.jsonl") if streng else dict(
              checkpoint=cache / "dataset-raw.jsonl")
    rows = build_dataset(entries, tests, complete=robust_complete, stats=stats,
                         log=lambda m: print(m, flush=True), **kw)
    stats["seconds"] = round(time.time() - t0)
    stats["rows"] = len(rows)
    (out_dir / "train.de.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    (out_dir / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
    print(json.dumps({k: v for k, v in stats.items() if k != "per_entry"}))


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


if __name__ == "__main__":
    if sys.argv[1] == "--vereinige":  # --vereinige <out> <in>...
        rows = vereinige([_jsonl(Path(p)) for p in sys.argv[3:]])
        Path(sys.argv[2]).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                     encoding="utf-8")
        print(f"{len(rows)} rows -> {sys.argv[2]}")
    else:
        main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), "--streng" in sys.argv[4:])
