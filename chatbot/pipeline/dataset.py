"""Training data for the intent classifier: LLM paraphrases, typos and negatives."""
import json
import random
import sys
from pathlib import Path

from .knowledge import Entry
from .normalize import normalize
from .testset import UNKNOWN, load_testset

MAX_LEN = 200
LEAK_JACCARD = 0.8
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
    return []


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


def build_dataset(entries, testset, n_para=30, n_typo=5, n_neg=150, seed=15,
                  complete=None, checkpoint: Path | None = None,
                  stats: dict | None = None, log=lambda msg: None) -> list[dict]:
    """Rows {"text", "id"}; id "unbekannt" marks negatives. Generated texts are
    checkpointed per entry, so an interrupted run resumes without new LLM calls."""
    rng = random.Random(seed)
    done = _load_checkpoint(checkpoint)
    stats = {} if stats is None else stats
    stats.update(generated=0, dup=0, leak=0, per_entry={}, negatives=0, failed=[])
    test_tokens = [_tokens(t["frage"]) for t in testset]
    seen: set[str] = set()
    rows: list[dict] = []

    def add(text, label):
        key = normalize(text)
        if key in seen:
            stats["dup"] += 1
            return False
        tok = _tokens(text)
        if any(_jaccard(tok, t) >= LEAK_JACCARD for t in test_tokens):
            stats["leak"] += 1
            return False
        seen.add(key)
        rows.append({"text": text, "id": label})
        return True

    for k, e in enumerate(entries, 1):
        if e.id not in done:
            done[e.id] = _gather(n_para, lambda m, have: paraphrasen(e, m, complete, have))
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
        stats["negatives"] = sum(r["id"] == UNKNOWN for r in rows)
    return rows


def robust_complete(system: str, user: str, config=None, tries: int = 3) -> str:
    """llm.complete with a short timeout, a livelier temperature (a low one made the
    model loop for tens of thousands of tokens) and retries; "" after the last failure."""
    import dataclasses
    llm = _llm()
    config = config or dataclasses.replace(llm.LLMConfig.from_env(), temperature=0.7,
                                           timeout=240.0)
    for attempt in range(tries):
        try:
            return llm.complete(system, user, config)
        except llm.LLMError as err:
            print(f"LLM error (attempt {attempt + 1}/{tries}): {err}", flush=True)
    return ""


def main(knowledge: Path, testset: Path, out_dir: Path) -> None:
    import time
    entries = [Entry(**e) for e in json.loads(knowledge.read_text(encoding="utf-8"))]
    tests = load_testset(testset)
    out_dir.mkdir(parents=True, exist_ok=True)
    stats: dict = {}
    t0 = time.time()
    rows = build_dataset(entries, tests, complete=robust_complete, checkpoint=out_dir.parent.parent / ".cache" / "dataset-raw.jsonl",
                         stats=stats, log=lambda m: print(m, flush=True))
    stats["seconds"] = round(time.time() - t0)
    stats["rows"] = len(rows)
    (out_dir / "train.de.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    (out_dir / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
    print(json.dumps({k: v for k, v in stats.items() if k != "per_entry"}))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
