"""Text normalization shared with the TypeScript client (see tests/fixtures/normalize.json)."""
import re
import unicodedata

_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
_NON_WORD = re.compile(r"[\W_]+")


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).lower().translate(_UMLAUTS)
    return _NON_WORD.sub(" ", text).strip()


def slug(text: str) -> str:
    out = normalize(text).replace(" ", "-")
    return re.sub(r"[^a-z0-9-]", "", out)
