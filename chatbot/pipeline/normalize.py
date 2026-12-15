"""Text normalization shared with the TypeScript client (see tests/fixtures/normalize.json)."""
import re
import unicodedata

_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
# Separator class: anything that is not a Unicode letter or digit after NFC, i.e.
# [^\p{L}\p{N}]+ (Python's \W plus "_"). Combining marks that survive NFC (scripts
# without precomposed forms) count as separators. Only a/o/u-umlaut and sharp s
# are transliterated; other accented letters (cafe with acute) stay as they are.
_NON_WORD = re.compile(r"[\W_]+")


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).lower().translate(_UMLAUTS)
    return _NON_WORD.sub(" ", text).strip()


def slug(text: str) -> str:
    out = normalize(text).replace(" ", "-")
    return re.sub(r"[^a-z0-9-]", "", out)
