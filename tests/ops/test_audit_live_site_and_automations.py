from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Dict, Tuple

from scripts.ops.audit_live_site_and_automations import (
    CORE_ROUTES_200,
    audit_site,
)


def _healthy_mock_fetch(csp_form_action: str = "'self' https://accounts.google.com", slate_date: str = "2026-12-07"):
    def _fetch(url: str, *, follow_redirects: bool = True, timeout: int = 20) -> Tuple[int, Dict[str, str], str]:
        if url.endswith("/nba") and not follow_redirects:
            return 308, {"location": "/fantasy/nba"}, ""
        if url.endswith("/auth/signin"):
            return 200, {"content-security-policy": f"default-src 'self'; form-action {csp_form_action};"}, "<html>Sign in</html>"
        if url.endswith("/api/ev"):
            payload = {
                "source": "neon_live",
                "generatedAt": "2026-12-07T20:40:00Z",
                "edges": [
                    {
                        "sport": "NBA",
                        "player_name": "Stephen Curry",
                        "nba_situational": {"slate_date": slate_date, "matchup": "GS@NO"},
                    }
                ],
            }
            return 200, {}, json.dumps(payload)
        if url.endswith("/api/props/nba"):
            return 200, {}, json.dumps({"slateDate": slate_date, "rows": [{"player": "Curry"}]})
        if url.endswith("/today"):
            return 200, {}, '<html><body>Everything you need today <a href="/ev">EV</a></body></html>'
        if url.endswith("/weather"):
            return 200, {}, '<html><body>Stadium Weather 20 venues live</body></html>'
        return 200, {}, '<html><body><a href="/picks">Picks</a></body></html>'

    return _fetch


def test_audit_site_passes_when_all_contracts_hold() -> None:
    now = datetime(2026, 12, 7, 20, 50, tzinfo=timezone.utc)
    res = audit_site(fetch_fn=_healthy_mock_fetch(), now_utc=now)
    assert res["status"] == "PASS"
    assert res["failures"] == []
    assert res["core_routes_checked"] == len(CORE_ROUTES_200)
    assert res["nba_redirect_status"] == 308


def test_audit_site_catches_blocked_google_csp_and_stale_nba_context() -> None:
    now = datetime(2026, 12, 7, 20, 50, tzinfo=timezone.utc)
    res = audit_site(
        fetch_fn=_healthy_mock_fetch(csp_form_action="'self'", slate_date="2026-12-02"),
        now_utc=now,
    )
    assert res["status"] == "FAIL"
    joined = "\n".join(res["failures"])
    assert "accounts.google.com" in joined
    assert "stale NBA situational tags" in joined
    assert "/api/props/nba slateDate is stale" in joined
