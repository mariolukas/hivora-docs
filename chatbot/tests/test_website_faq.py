import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from pipeline.website_faq import Faq, faq_hash, lade_faq

HERE = Path(__file__).parent
FIXTURES = HERE / "fixtures"
WEBSITE_DE = FIXTURES / "website-de.json"
HASH_FIXTURE = FIXTURES / "faq-hash.json"
# Same default as the Makefile's CLOUD variable: repo root ../hivora-cloud next to the worktree.
CLOUD = Path(os.environ.get("HIVORA_CLOUD", HERE.parents[2] / "hivora-cloud"))
REAL_DE = CLOUD / "docker" / "hivora-frontend" / "src" / "i18n" / "locales" / "de.json"
GENERATE_LLMS_NAMESPACES = ["landing", "hornetlog", "sense", "cloud", "pricing"]

# One-liner that copies the pair loop of faqPairs() in
# docker/hivora-frontend/scripts/generate-llms.mjs. The script itself is not imported because it writes files.
NODE_PAIRS = """
const locale = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"));
const faqPairs = (namespace) => {
    const section = locale[namespace] ?? {};
    const pairs = [];
    for (let n = 1; ; n += 1) {
        const question = section[`faq${n}Q`];
        const answer = section[`faq${n}A`];
        if (!question || !answer) break;
        pairs.push({ key: `${namespace}.faq${n}`, question });
    }
    return pairs;
};
const out = %s.flatMap((ns) => faqPairs(ns).map((p) => [p.key, p.question]));
process.stdout.write(JSON.stringify(out));
""" % json.dumps(GENERATE_LLMS_NAMESPACES)


def test_lade_faq_order_and_ids():
    faqs = lade_faq(WEBSITE_DE)
    assert [(f.id, f.schluessel) for f in faqs] == [
        ("faq-web/landing.faq1", "landing.faq1"),
        ("faq-web/landing.faq2", "landing.faq2"),
        ("faq-web/landing.faq3", "landing.faq3"),
        ("faq-web/sense.faq1", "sense.faq1"),
        ("faq-web/sense.faq2", "sense.faq2"),
        ("faq-web/pricing.faq1", "pricing.faq1"),
        ("faq-web/pricing.faq2", "pricing.faq2"),
    ]
    assert all(isinstance(f, Faq) and f.antwort for f in faqs)
    assert "Pilotkondition" not in " ".join(f.frage + f.antwort for f in faqs)


def test_lade_faq_stops_at_gap(tmp_path):
    de = tmp_path / "de.json"
    de.write_text(
        json.dumps(
            {
                "landing": {
                    "faq1Q": "Eins?",
                    "faq1A": "Eins.",
                    "faq2Q": "Zwei?",
                    "faq2A": "Zwei.",
                    "faq4Q": "Vier?",
                    "faq4A": "Vier.",
                }
            }
        ),
        encoding="utf-8",
    )
    faqs = lade_faq(de)
    assert [f.schluessel for f in faqs] == ["landing.faq1", "landing.faq2"]


def test_faq_hash_matches_fixture():
    fixture = json.loads(HASH_FIXTURE.read_text(encoding="utf-8"))
    faqs = [
        Faq(id=f"faq-web/{key}", schluessel=key, frage=frage, antwort="")
        for key, frage in fixture["paare"]
    ]
    assert faq_hash(faqs) == fixture["hash"]


@pytest.mark.skipif(not REAL_DE.exists(), reason=f"hivora-cloud checkout missing: {REAL_DE}")
def test_real_de_json_has_49_pairs():
    assert len(lade_faq(REAL_DE)) == 49


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
@pytest.mark.skipif(not REAL_DE.exists(), reason=f"hivora-cloud checkout missing: {REAL_DE}")
def test_matches_generate_llms():
    result = subprocess.run(
        ["node", "-e", NODE_PAIRS, str(REAL_DE)],
        capture_output=True,
        text=True,
        check=True,
    )
    expected = json.loads(result.stdout)
    actual = [[f.schluessel, f.frage] for f in lade_faq(REAL_DE)]
    assert actual == expected
