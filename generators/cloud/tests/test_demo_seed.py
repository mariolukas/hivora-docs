"""Tests for the cloud demo seed.

Unit tests cover the pure helpers. The integration test runs the (idempotent,
demo-only) seed against a local dev stack and is skipped when no backend is
reachable at DOCS_BACKEND_URL (default http://localhost:8000).
"""
from __future__ import annotations

import importlib.util
import os
import sys
import urllib.request
from pathlib import Path

import pytest

SEED_PATH = Path(__file__).resolve().parents[1] / "seed" / "demo_seed.py"
_spec = importlib.util.spec_from_file_location("demo_seed", SEED_PATH)
demo_seed = importlib.util.module_from_spec(_spec)
sys.modules["demo_seed"] = demo_seed  # dataclasses resolve their module
_spec.loader.exec_module(demo_seed)

BACKEND = os.environ.get("DOCS_BACKEND_URL", "http://localhost:8000")


def test_refuses_remote_backend():
    with pytest.raises(SystemExit):
        demo_seed.assert_local_backend("https://api.hivora.eu")
    demo_seed.assert_local_backend("http://127.0.0.1:8000")
    demo_seed.assert_local_backend("http://localhost:8000")


def test_demo_identities_use_reserved_example_domain():
    for email in (
        demo_seed.DEMO_USER_EMAIL,
        demo_seed.DOCS_USER_EMAIL,
        demo_seed.NEW_USER_EMAIL,
        demo_seed.WORKSHOP_USER_EMAIL,
    ):
        assert email.endswith("@hivora.example")
    assert demo_seed.DEMO_TENANT_NAME == "Hivora Demo-Verein"
    assert len(demo_seed.DEMO_STATIONS) == 3
    assert all(s.name.startswith("Demo ") for s in demo_seed.DEMO_STATIONS)


def test_sighting_plan_is_deterministic_and_about_ten():
    plans = [demo_seed.sighting_plan(i, s, 1_800_000_000) for i, s in enumerate(demo_seed.DEMO_STATIONS)]
    again = [demo_seed.sighting_plan(i, s, 1_800_000_000) for i, s in enumerate(demo_seed.DEMO_STATIONS)]
    assert plans == again
    flat = [p for plan in plans for p in plan]
    assert len(flat) == 10
    assert len({p["image_tag"] for p in flat}) == 10
    for p in flat:
        # Stays in the fictional rural area east of Karlsruhe.
        assert 48.95 < p["lat"] < 49.10 and 8.45 < p["lng"] < 8.65
        assert p["captured_at_epoch"] < 1_800_000_000
        assert 0.5 <= p["score"] <= 1


def test_sighting_plan_marks_review_outcome():
    flat = [p for i, s in enumerate(demo_seed.DEMO_STATIONS) for p in demo_seed.sighting_plan(i, s, 1_800_000_000)]
    # Two stay "under review" so the moderation views have work; the rest are approved.
    assert sum(1 for p in flat if p["approve"]) == 8
    assert {p["species_slug"] for p in flat} == {"Vespa_velutina", "Vespa_crabro"}
    for p in flat:
        assert p["species_slug"] == ("Vespa_crabro" if p["class_id"] == 1 else "Vespa_velutina")


def test_jpeg_variant_keeps_jfif_header_and_changes_bytes():
    base = demo_seed.DEMO_IMAGE.read_bytes()
    a = demo_seed.jpeg_variant(base, "a")
    b = demo_seed.jpeg_variant(base, "b")
    assert a != b != base
    for v in (a, b):
        assert v[:2] == b"\xff\xd8"
        assert v[6:10] == b"JFIF"  # what the backend's imghdr check looks at
        assert v.endswith(b"\xff\xd9")


def test_demo_nests_cover_open_claimed_and_closed():
    nests = demo_seed.DEMO_NESTS
    assert all(n.description.startswith("Demo-Nest ") for n in nests)
    assert len({n.description for n in nests}) == len(nests)
    # one unclaimed citizen report, claims by the admin and by the member, one closed
    assert any(n.via_form and n.claimed_by is None for n in nests)
    assert {n.claimed_by for n in nests} >= {"demo", "member"}
    assert any(n.nest_status == "removed" for n in nests)
    for n in nests:
        assert 48.95 < n.lat < 49.10 and 8.45 < n.lng < 8.65
        assert not (n.via_form and n.claimed_by), "a form report stays unclaimed"


def test_demo_form_and_contacts_are_fictional():
    form = demo_seed.DEMO_FORM
    assert form["name"].startswith("Demo-")
    assert set(form["report_kinds"]) == {"hornet_sighting", "nest_report"}
    # localhost for the local embed fixture, otherwise only reserved .example hosts
    assert all(d == "localhost" or d.endswith(".example") for d in form["domains"])
    assert demo_seed.DEMO_REPORTER["email"].endswith("@hivora.example")
    assert demo_seed.DEMO_MASTER_DATA["contact_email"].endswith("@hivora.example")


def test_demo_workshop_pool_is_small_and_fictional():
    pool = demo_seed.DEMO_POOL
    assert 1 <= pool["count"] <= 10
    assert pool["name_prefix"].startswith("Demo-")
    assert pool["workshop_ssid"].startswith("Demo-")
    # The backend requires >= 8 characters; the value is an obvious placeholder.
    assert len(pool["workshop_pass"]) >= 8 and pool["workshop_pass"].startswith("Beispiel")
    names = {f"{pool['name_prefix']} {i + 1}" for i in range(pool["count"])}
    assert set(demo_seed.DEMO_POOL_PROVISIONED) < names
    assert demo_seed.WORKSHOP_ROLE_NAME == "workshop_organizer"


def _backend_reachable() -> bool:
    try:
        with urllib.request.urlopen(f"{BACKEND}/api/v1/health", timeout=2) as resp:
            return resp.status == 200
    except Exception:
        return False


@pytest.mark.skipif(not _backend_reachable(), reason=f"no local Hivora backend at {BACKEND}")
def test_seed_is_idempotent_against_local_stack():
    first = demo_seed.run(BACKEND)
    second = demo_seed.run(BACKEND)
    assert second["created"] == [], second["created"]
    assert first["tenant_id"] == second["tenant_id"]
