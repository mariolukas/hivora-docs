"""Read the website FAQ from the frontend i18n file (hivora-cloud, de.json).

The pair rule mirrors faqPairs() in docker/hivora-frontend/scripts/generate-llms.mjs:
namespaces in a fixed order, faq1Q/faq1A, faq2Q/faq2A, ... until the first missing or empty
question or answer. Keys such as pricing.faqPilotQ are not part of the FAQ.
"""
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

FAQ_NAMESPACES = ("landing", "hornetlog", "sense", "cloud", "pricing")


@dataclass(frozen=True)
class Faq:
    id: str
    schluessel: str
    frage: str
    antwort: str


def lade_faq(de_json: Path) -> list[Faq]:
    locale = json.loads(Path(de_json).read_text(encoding="utf-8"))
    faqs: list[Faq] = []
    for namespace in FAQ_NAMESPACES:
        section = locale.get(namespace) or {}
        n = 1
        while True:
            frage = section.get(f"faq{n}Q")
            antwort = section.get(f"faq{n}A")
            if not frage or not antwort:
                break
            schluessel = f"{namespace}.faq{n}"
            faqs.append(Faq(id=f"faq-web/{schluessel}", schluessel=schluessel,
                            frage=frage, antwort=antwort))
            n += 1
    return faqs


def faq_hash(faqs: list[Faq]) -> str:
    """sha256 over the same bytes as JSON.stringify([[key, question], ...]) in JS."""
    payload = json.dumps([[f.schluessel, f.frage] for f in faqs],
                         ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
