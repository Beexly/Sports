#!/usr/bin/env python3
"""Unit tests for scripts/ops/audit_live_site_and_automations.py."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops.audit_live_site_and_automations import audit_site


def _make_fake_fetch(
    *,
    brief_code: int = 401,
    matchups_html: str = "<html><body><main>Week 14 Games</main></body></html>",
    picks_html: str = "<html><body><main>Official Gate</main></body></html>",
):
    now_iso = "2026-12-08T01:40:00Z"

    def _fetch(url: str, *, follow_redirects: bool = True, timeout: int = 25):
        path = urlparse(url).path
        if path == "/api/ops/founder-command-brief":
            return brief_code, {"cache-control": "no-store"}, '{"error":"unauthorized"}'
        if path == "/nba":
            return 307, {"location": "/fantasy/nba"}, ""
        if path == "/auth/signin":
            return 200, {"content-security-policy": "default-src 'self'; form-action 'self' https://accounts.google.com"}, "<html>signin</html>"
        if path == "/api/ev":
            return 200, {}, json.dumps({"source": "neon_live", "generatedAt": now_iso, "edges": []})
        if path == "/api/props/nba":
            return 200, {}, json.dumps({"slateDate": "2026-12-07", "generatedAtUtc": now_iso, "rows": []})
        if path == "/matchups":
            return 200, {}, matchups_html
        if path == "/picks":
            return 200, {}, picks_html
        if path == "/weather":
            return 200, {}, "<html><body>Stadium Weather: 14 venues live</body></html>"
        return 200, {}, "<html><body>ok</body></html>"

    return _fetch


def test_audit_site_passes_clean_and_catches_unauth_brief_and_jargon() -> None:
    ref = datetime(2026, 12, 8, 1, 45, tzinfo=timezone.utc)
    clean = audit_site(
        base_url="https://example.test",
        fetch_fn=_make_fake_fetch(),
        now_utc=ref,
    )
    assert clean["status"] == "PASS"
    assert clean["founder_brief_unauth_status"] == 401
    assert clean["jargon_leaks"] == []

    bad_brief = audit_site(
        base_url="https://example.test",
        fetch_fn=_make_fake_fetch(brief_code=200),
        now_utc=ref,
    )
    assert bad_brief["status"] == "FAIL"
    assert any("founder-command-brief" in f for f in bad_brief["failures"])

    bad_jargon = audit_site(
        base_url="https://example.test",
        fetch_fn=_make_fake_fetch(picks_html="<html><body>Powered by Sinkhorn engine</body></html>"),
        now_utc=ref,
    )
    assert bad_jargon["status"] == "FAIL"
    assert bad_jargon["jargon_leaks"] == ["/picks:Sinkhorn"]

    bad_pending = audit_site(
        base_url="https://example.test",
        fetch_fn=_make_fake_fetch(matchups_html="<html><body>Schedule Pending</body></html>"),
        now_utc=ref,
    )
    assert bad_pending["status"] == "FAIL"
    assert any("Schedule Pending" in f for f in bad_pending["failures"])
