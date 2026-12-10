#!/usr/bin/env python3
"""Idempotent demo seed for the Hivora Cloud handbook screenshots.

Creates, through the public/admin HTTP API of a LOCAL dev stack only:

- users ``demo@hivora.example`` (club admin, owns the bait stations),
  ``docs-demo@hivora.example`` (club member) and ``neu-demo@hivora.example``
  (new account without a plan, for the first-login plan picker)
- the club (tenant) ``Hivora Demo-Verein`` via the regular operator signup of
  the demo user (trial license, home region Landkreis Karlsruhe)
- 3 demo bait stations (Locktöpfe / Hivora Sense) named ``Demo Sense 1..3``
- 10 demo sightings uploaded *as those bait stations* (device auth + media
  upload + sighting), with fictional field coordinates east of Karlsruhe and a
  placeholder image clearly labelled "Hivora Demo · sample image"

The seed only ever creates records. It never updates or deletes anything that
is not one of the demo records above; the one update it may do is rotating the
secret of a demo bait station when that station still lacks sightings (the
secret is only shown once at creation).

Usage:
    python3 generators/cloud/seed/demo_seed.py --backend http://localhost:8000

Admin credentials: E2E_ADMIN_EMAIL / E2E_ADMIN_PASSWORD (defaults as in the
hivora-cloud e2e helpers). Demo password: DOCS_DEMO_PASSWORD.
Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEMO_TENANT_NAME = "Hivora Demo-Verein"
DEMO_USER_EMAIL = "demo@hivora.example"
DOCS_USER_EMAIL = "docs-demo@hivora.example"
# A fresh account with no plan chosen and no club: first login shows the
# "How will you use Hivora?" picker (/choose-plan). Flows must never pick a plan.
NEW_USER_EMAIL = "neu-demo@hivora.example"
DEMO_PASSWORD = os.environ.get("DOCS_DEMO_PASSWORD", "HivoraDemo-2026!")
ADMIN_EMAIL = os.environ.get("E2E_ADMIN_EMAIL", "admin@hivora.eu")
ADMIN_PASSWORD = os.environ.get("E2E_ADMIN_PASSWORD", "admin")
MAILHOG_URL = os.environ.get("MAILHOG_URL", "http://localhost:8025")

HOME_REGION_CODE = "DE123"  # NUTS3 Landkreis Karlsruhe
MEMBER_ROLE_NAME = "operations_member"
DEMO_IMAGE = Path(__file__).resolve().parent / "assets" / "demo-capture.jpg"

LOCAL_HOSTS = {"localhost", "127.0.0.1"}


@dataclass(frozen=True)
class DemoStation:
    name: str
    lat: float
    lng: float
    sightings: int


# Fictional points in open fields east of Karlsruhe (no addresses, no real sites).
DEMO_STATIONS = (
    DemoStation("Demo Sense 1", 49.0215, 8.5480, 4),
    DemoStation("Demo Sense 2", 49.0342, 8.5627, 3),
    DemoStation("Demo Sense 3", 49.0127, 8.5713, 3),
)


# --------------------------------------------------------------------------- pure helpers


def assert_local_backend(url: str) -> None:
    host = urllib.parse.urlparse(url).hostname
    if host not in LOCAL_HOSTS:
        raise SystemExit(f"Refusing to seed non-local backend {url!r} (host {host!r}).")


def sighting_plan(station_index: int, station: DemoStation, now_epoch: int) -> list[dict[str, Any]]:
    """Deterministic sightings for one station: positions, times, detection payloads."""
    plan = []
    for i in range(station.sightings):
        # Small deterministic jitter (< ~40 m) around the station position.
        dlat = ((i * 37 + station_index * 11) % 7 - 3) * 0.00009
        dlng = ((i * 53 + station_index * 17) % 7 - 3) * 0.00012
        days_ago = 1 + i * 3 + station_index
        class_id = 1 if (station_index == 2 and i == 1) else 0  # one European hornet, rest Vespa velutina
        score = round(0.81 + ((i + station_index) % 5) * 0.035, 3)
        plan.append(
            {
                "event_id": i + 1,
                "lat": round(station.lat + dlat, 6),
                "lng": round(station.lng + dlng, 6),
                "captured_at_epoch": now_epoch - days_ago * 86400 - (i * 2 + 9) * 3600,
                "class_id": class_id,
                "score": score,
                "image_tag": f"hivora-demo:{station.name}:{i + 1}",
                "species_slug": "Vespa_crabro" if class_id == 1 else "Vespa_velutina",
                # The newest sighting of stations 1 and 2 stays "under review".
                "approve": not (station_index in (0, 1) and i == station.sightings - 1),
            }
        )
    return plan


def jpeg_variant(base: bytes, tag: str) -> bytes:
    """Return ``base`` with a JPEG COM segment carrying ``tag`` after the APP0 header.

    Gives every demo sighting distinct image bytes (the backend de-duplicates
    on the image SHA-256) while keeping a valid JFIF file.
    """
    if base[:2] != b"\xff\xd8" or base[2:4] != b"\xff\xe0":
        raise ValueError("expected a JFIF JPEG")
    app0_len = int.from_bytes(base[4:6], "big")
    split = 4 + app0_len
    payload = tag.encode("utf-8")
    com = b"\xff\xfe" + (len(payload) + 2).to_bytes(2, "big") + payload
    return base[:split] + com + base[split:]


def detection_payload(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "event_id": item["event_id"],
        "score": item["score"],
        "class_id": item["class_id"],
        "detection_count": 1,
        "bbox": {"x": 0.36, "y": 0.35, "w": 0.35, "h": 0.3},
        "bbox_px": {"x": 230, "y": 168, "w": 224, "h": 144},
        "frame": {"width": 640, "height": 480},
        "save_reason": "detection",
    }


# --------------------------------------------------------------------------- HTTP


class ApiError(RuntimeError):
    pass


class Api:
    def __init__(self, backend: str) -> None:
        self.base = backend.rstrip("/") + "/api/v1"

    def call(
        self,
        method: str,
        path: str,
        *,
        token: str | None = None,
        json_body: Any = None,
        form: dict[str, str] | None = None,
        raw: tuple[bytes, str] | None = None,
        query: dict[str, Any] | None = None,
        ok: tuple[int, ...] = (200, 201),
    ) -> Any:
        url = self.base + path
        if query:
            url += "?" + urllib.parse.urlencode(query)
        headers: dict[str, str] = {"Accept": "application/json"}
        data: bytes | None = None
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if json_body is not None:
            data = json.dumps(json_body).encode()
            headers["Content-Type"] = "application/json"
        elif form is not None:
            data = urllib.parse.urlencode(form).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        elif raw is not None:
            data, headers["Content-Type"] = raw
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                status, body = resp.status, resp.read()
        except urllib.error.HTTPError as exc:
            status, body = exc.code, exc.read()
        if status not in ok:
            raise ApiError(f"{method} {path} -> {status}: {body[:500].decode('utf-8', 'replace')}")
        return json.loads(body) if body else None


def items(body: Any) -> list[dict[str, Any]]:
    if isinstance(body, list):
        return body
    if isinstance(body, dict) and isinstance(body.get("items"), list):
        return body["items"]
    return []


def multipart(field: str, filename: str, content: bytes, mime: str) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    head = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; filename=\"{filename}\"\r\n"
        f"Content-Type: {mime}\r\n\r\n"
    ).encode()
    return head + content + f"\r\n--{boundary}--\r\n".encode(), f"multipart/form-data; boundary={boundary}"


def mailhog_otp(email: str, sent_after: float, timeout: float = 15.0) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline:
        q = urllib.parse.urlencode({"kind": "to", "query": email})
        with urllib.request.urlopen(f"{MAILHOG_URL}/api/v2/search?{q}", timeout=10) as resp:
            data = json.loads(resp.read())
        for msg in data.get("items") or []:
            received = (msg["Content"]["Headers"].get("Received") or [""])[0]
            from email.utils import parsedate_to_datetime

            try:
                ts = parsedate_to_datetime(received.rsplit(";", 1)[-1].strip()).timestamp()
            except (TypeError, ValueError):
                ts = None
            if ts is not None and ts < sent_after - 1:
                continue
            parts = (msg.get("MIME") or {}).get("Parts") or []
            body = "\n".join(p.get("Body", "") for p in parts) or msg["Content"]["Body"]
            body = re.sub(r"=\r?\n", "", body).replace("=3D", "=")
            match = re.search(r"\b(\d{6})\b", body)
            if match:
                return match.group(1)
        time.sleep(0.5)
    raise ApiError(f"No OTP mail for {email}")


def login(api: Api, email: str, password: str) -> str:
    """Password login; completes the e-mail OTP via MailHog when MFA is on (as the e2e helper)."""
    resp = api.call("POST", "/auth/jwt/login", form={"username": email, "password": password})
    if resp.get("access_token"):
        return resp["access_token"]
    if resp.get("status") != "mfa_required" or not resp.get("mfa_token"):
        raise ApiError(f"Unexpected login response for {email}: {resp}")
    sent_after = time.time() - 10
    try:
        api.call("POST", "/auth/mfa/email/request", json_body={"mfa_token": resp["mfa_token"]})
    except ApiError as exc:
        if "-> 429" not in str(exc):
            raise
        time.sleep(65)
        sent_after = time.time() - 10
        api.call("POST", "/auth/mfa/email/request", json_body={"mfa_token": resp["mfa_token"]})
    otp = mailhog_otp(email, sent_after)
    verified = api.call("POST", "/auth/mfa/email/verify", json_body={"mfa_token": resp["mfa_token"], "otp": otp})
    return verified["access_token"]


# --------------------------------------------------------------------------- seed steps


def log(msg: str) -> None:
    print(msg, flush=True)


def ensure_user(api: Api, admin: str, email: str, summary: dict[str, Any]) -> dict[str, Any]:
    for row in items(api.call("GET", "/admin/users", token=admin, query={"email": email, "page_size": 50})):
        if (row.get("email") or "").lower() == email:
            summary["existing"].append(f"user {email}")
            return row
    created = api.call(
        "POST",
        "/admin/users",
        token=admin,
        json_body={
            "email": email,
            "password": DEMO_PASSWORD,
            "is_verified": True,
            "multi_factor_enabled": False,
            "preferred_language": "de",
        },
    )
    summary["created"].append(f"user {email}")
    return created


def find_demo_tenant(api: Api, admin: str) -> dict[str, Any] | None:
    for row in items(api.call("GET", "/admin/tenants", token=admin)):
        if row.get("name") == DEMO_TENANT_NAME:
            return row
    return None


def ensure_tenant(api: Api, admin: str, summary: dict[str, Any]) -> dict[str, Any]:
    tenant = find_demo_tenant(api, admin)
    if tenant:
        summary["existing"].append(f"tenant {DEMO_TENANT_NAME}")
        return tenant
    demo_token = login(api, DEMO_USER_EMAIL, DEMO_PASSWORD)
    api.call(
        "POST",
        "/public/operator/signup",
        token=demo_token,
        json_body={
            "organization_name": DEMO_TENANT_NAME,
            "country_code": "DE",
            "home_region_code": HOME_REGION_CODE,
            "member_count": 42,
            "member_class": "xs",
        },
    )
    tenant = find_demo_tenant(api, admin)
    if not tenant:
        raise ApiError("Operator signup succeeded but the demo tenant is not listed.")
    summary["created"].append(f"tenant {DEMO_TENANT_NAME} (operator trial)")
    return tenant


def ensure_member(
    api: Api, admin: str, tenant_id: str, user: dict[str, Any], summary: dict[str, Any]
) -> None:
    email = user["email"]
    rows = items(api.call("GET", f"/admin/tenants/{tenant_id}/memberships", token=admin, query={"page_size": 100}))
    for row in rows:
        if str(row.get("user_id")) == str(user["id"]):
            summary["existing"].append(f"membership {email}")
            return
    roles = items(api.call("GET", "/admin/tenants/roles/all", token=admin))
    role = next((r for r in roles if r.get("name") == MEMBER_ROLE_NAME), None)
    if role is None:
        raise ApiError(f"Role {MEMBER_ROLE_NAME!r} not found")
    api.call(
        "POST",
        f"/admin/tenants/{tenant_id}/memberships/assign",
        token=admin,
        json_body={"email": email, "role_id": role["id"]},
    )
    summary["created"].append(f"membership {email} ({MEMBER_ROLE_NAME})")


def list_owned_traps(api: Api, admin: str, owner_id: str) -> list[dict[str, Any]]:
    return items(api.call("GET", "/admin/traps", token=admin, query={"owner_user_id": owner_id, "page_size": 100}))


def ensure_stations(
    api: Api, admin: str, owner_id: str, tenant_id: str, summary: dict[str, Any]
) -> list[tuple[DemoStation, dict[str, Any], str | None]]:
    existing = {t.get("name"): t for t in list_owned_traps(api, admin, owner_id)}
    out = []
    for station in DEMO_STATIONS:
        trap = existing.get(station.name)
        if trap:
            summary["existing"].append(f"bait station {station.name}")
            out.append((station, trap, None))
            continue
        created = api.call(
            "POST",
            "/admin/traps",
            token=admin,
            json_body={"owner_user_id": owner_id, "tenant_id": tenant_id, "name": station.name},
        )
        summary["created"].append(f"bait station {station.name}")
        out.append((station, created, created.get("plaintext_secret")))
    return out


def ensure_sightings(
    api: Api,
    admin: str,
    stations: list[tuple[DemoStation, dict[str, Any], str | None]],
    summary: dict[str, Any],
) -> None:
    base_image = DEMO_IMAGE.read_bytes()
    now = int(time.time())
    for index, (station, trap, secret) in enumerate(stations):
        trap_id = trap.get("id") or trap.get("trap_id")
        listing = api.call("GET", f"/admin/traps/{trap_id}/sightings", token=admin, query={"limit": 100})
        have = int(listing.get("total") or len(listing.get("sightings") or []))
        if have >= station.sightings:
            summary["existing"].append(f"{have} sightings of {station.name}")
            continue
        if secret is None:
            # Secret is only returned once; rotate it on this demo station to upload.
            secret = api.call("POST", f"/admin/traps/{trap_id}/rotate-secret", token=admin)["plaintext_secret"]
        device_id = trap["device_id"]
        device = api.call("POST", "/trap-device/auth", json_body={"device_id": device_id, "secret": secret})
        dev_token = device["access_token"]
        created = 0
        for item in sighting_plan(index, station, now)[have:]:
            image = jpeg_variant(base_image, item["image_tag"])
            media = api.call(
                "POST",
                "/trap-device/media",
                token=dev_token,
                raw=multipart("file", f"demo-{item['event_id']}.jpg", image, "image/jpeg"),
            )
            result = api.call(
                "POST",
                "/trap-device/sightings",
                token=dev_token,
                json_body={
                    "device_id": device_id,
                    "location": {"lat": item["lat"], "lng": item["lng"]},
                    "captured_at_epoch": item["captured_at_epoch"],
                    "media_ids": [media["media_id"]],
                    "detection": detection_payload(item),
                    "raw_capture_meta": {"image_filename": f"demo-{item['event_id']}.jpg", "firmware_version": "demo"},
                },
            )
            if result.get("id"):
                created += 1
        summary["created"].append(f"{created} sightings of {station.name}")


def review_sightings(
    api: Api,
    admin: str,
    stations: list[tuple[DemoStation, dict[str, Any], str | None]],
    summary: dict[str, Any],
) -> None:
    """Moderator pass over the demo sightings (the AI review agent is not part of the dev stack).

    Sets the human species label (so the default "Vespa velutina" filter of the
    dashboards counts them) and approves the planned ones. Only demo sightings of
    the demo stations are touched; already-reviewed ones are skipped.
    """
    now = int(time.time())
    labelled = approved = 0
    for index, (station, trap, _secret) in enumerate(stations):
        trap_id = trap.get("id") or trap.get("trap_id")
        plan = {p["event_id"]: p for p in sighting_plan(index, station, now)}
        listing = api.call("GET", f"/admin/traps/{trap_id}/sightings", token=admin, query={"limit": 100})
        for doc in listing.get("sightings") or []:
            objects = (doc.get("detection") or {}).get("detectedObjects") or []
            try:
                item = plan[int(objects[0]["id"])]
            except (IndexError, KeyError, TypeError, ValueError):
                continue
            sid = urllib.parse.quote(doc["_id"], safe="")
            if not doc.get("effective_species_slug"):
                api.call(
                    "PUT",
                    f"/sightings/admin/{sid}/detections",
                    token=admin,
                    json_body={
                        "boxes": [
                            {
                                "species_slug": item["species_slug"],
                                "normal_box": {"x": 0.36, "y": 0.35, "width": 0.35, "height": 0.3},
                            }
                        ]
                    },
                )
                labelled += 1
            if item["approve"] and doc.get("moderationStatus") == "under_review":
                api.call(
                    "PATCH",
                    f"/sightings/admin/{sid}/moderation",
                    token=admin,
                    json_body={"moderation_status": "approved"},
                )
                approved += 1
    if labelled or approved:
        summary["created"].append(f"review: {labelled} labelled, {approved} approved")
    else:
        summary["existing"].append("review of demo sightings")


def run(backend: str) -> dict[str, Any]:
    assert_local_backend(backend)
    api = Api(backend)
    summary: dict[str, Any] = {"created": [], "existing": []}
    admin = login(api, ADMIN_EMAIL, ADMIN_PASSWORD)
    demo_user = ensure_user(api, admin, DEMO_USER_EMAIL, summary)
    docs_user = ensure_user(api, admin, DOCS_USER_EMAIL, summary)
    ensure_user(api, admin, NEW_USER_EMAIL, summary)
    tenant = ensure_tenant(api, admin, summary)
    ensure_member(api, admin, tenant["id"], docs_user, summary)
    stations = ensure_stations(api, admin, demo_user["id"], tenant["id"], summary)
    ensure_sightings(api, admin, stations, summary)
    review_sightings(api, admin, stations, summary)
    summary["tenant_id"] = tenant["id"]
    summary["demo_user_id"] = demo_user["id"]
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--backend", default=os.environ.get("DOCS_BACKEND_URL", "http://localhost:8000"))
    args = parser.parse_args(argv)
    summary = run(args.backend)
    log(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
