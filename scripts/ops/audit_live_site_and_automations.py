#!/usr/bin/env python3
"""
Daily Live Site Health, Auth CSP, Link Integrity & Freshness Auditor.

Checks https://www.galaxysportsedge.com (or --base-url override) at $0 cost:
  1. Core routes return HTTP 200.
  2. /nba redirects cleanly to /fantasy/nba (HTTP 200).
  3. /auth/signin Content-Security-Policy allows https://accounts.google.com in form-action.
  4. /api/ev snapshot is fresh (< 45 min outside 08:30-12:30 UTC Neon sleep window) and carries zero stale Dec 2 NBA situational leaks.
  5. /api/props/nba slateDate is within 1 calendar day of US/Eastern today.
  6. /today has zero fictional "Vale" sample copy.
  7. /weather exposes live stadium venue weather content.
  8. Internal links extracted across key landing pages return 200 (zero 404s).

Pure 7-bit ASCII output. Exits 0 if all critical checks pass, else 1.
"""
from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
import json
from pathlib import Path
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo

ET_TZ = ZoneInfo("America/New_York")

CORE_ROUTES_200: Tuple[str, ...] = (
    "/",
    "/ev",
    "/picks",
    "/props",
    "/fantasy/dfs",
    "/fantasy/nba",
    "/matchups",
    "/standings",
    "/weather",
    "/record",
    "/pricing",
    "/packages",
    "/today",
    "/auth/signin",
    "/api/health",
    "/api/ev",
    "/api/props/nba",
    "/llms.txt",
    "/robots.txt",
    "/sitemap.xml",
)

JARGON_AUDIT_ROUTES: Tuple[str, ...] = ("/picks", "/fantasy/dfs", "/matchups", "/standings")
JARGON_AUDIT_RE = re.compile(
    r"\b(?:JEV|HMNN|DropConnect|Sinkhorn(?:-Knopp)?|Cholesky|tau_hat|62-23-1)\b|Romano\s+CQR|10,000\s+worlds",
    re.IGNORECASE,
)

LINK_CRAWL_SEEDS: Tuple[str, ...] = ("/", "/today", "/ev", "/picks", "/weather", "/matchups", "/standings")

HREF_RE = re.compile(r'href=["\'](/[^"\'#?]*(?:\?[^"\'#]*)?)["\']', re.IGNORECASE)

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> Any:
        return None


def default_fetch(
    url: str,
    *,
    follow_redirects: bool = True,
    timeout: int = 25,
) -> Tuple[int, Dict[str, str], str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    opener = (
        urllib.request.build_opener()
        if follow_redirects
        else urllib.request.build_opener(_NoRedirectHandler())
    )
    last_exc: Optional[Exception] = None
    for attempt in range(2):
        try:
            with opener.open(req, timeout=timeout) as resp:
                headers = {k.lower(): v for k, v in resp.headers.items()}
                body = resp.read().decode("utf-8", errors="ignore")
                return int(resp.status), headers, body
        except urllib.error.HTTPError as err:
            headers = {k.lower(): v for k, v in err.headers.items()} if err.headers else {}
            body = err.read().decode("utf-8", errors="ignore") if err.fp else ""
            return int(err.code), headers, body
        except Exception as exc:
            last_exc = exc
            if attempt == 0:
                import time

                time.sleep(0.5)
    return 0, {"x-fetch-error": str(last_exc)}, ""


def is_neon_sleep_window(now_utc: Optional[datetime] = None) -> bool:
    ref = now_utc or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    else:
        ref = ref.astimezone(timezone.utc)
    hm = ref.hour * 100 + ref.minute
    return 830 <= hm < 1230


def _parse_iso_dt(raw: Any) -> Optional[datetime]:
    txt = str(raw or "").strip()
    if not txt:
        return None
    try:
        dt = datetime.fromisoformat(txt.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def audit_site(
    base_url: str = "https://www.galaxysportsedge.com",
    *,
    fetch_fn: Callable[..., Tuple[int, Dict[str, str], str]] = default_fetch,
    now_utc: Optional[datetime] = None,
    max_ev_age_minutes: float = 45.0,
) -> Dict[str, Any]:
    ref_utc = now_utc or datetime.now(timezone.utc)
    if ref_utc.tzinfo is None:
        ref_utc = ref_utc.replace(tzinfo=timezone.utc)
    today_et = ref_utc.astimezone(ET_TZ).date()
    in_sleep_window = is_neon_sleep_window(ref_utc)

    base = base_url.rstrip("/")
    failures: List[str] = []
    warnings: List[str] = []
    route_statuses: Dict[str, int] = {}
    bodies: Dict[str, str] = {}
    headers_by_route: Dict[str, Dict[str, str]] = {}

    # 1. Core HTTP 200 checks
    for route in CORE_ROUTES_200:
        code, hdrs, body = fetch_fn(f"{base}{route}", follow_redirects=True)
        route_statuses[route] = code
        headers_by_route[route] = hdrs
        bodies[route] = body
        if code != 200:
            failures.append(f"route {route} returned HTTP {code} (expected 200)")

    # 2. /nba redirect check
    nba_code, nba_hdrs, _ = fetch_fn(f"{base}/nba", follow_redirects=False)
    nba_loc = nba_hdrs.get("location", "")
    if nba_code not in (301, 302, 307, 308) or "/fantasy/nba" not in nba_loc:
        failures.append(
            f"/nba redirect failed: status={nba_code}, location='{nba_loc}' (expected redirect to /fantasy/nba)"
        )

    # 3. /auth/signin CSP allows Google OAuth redirect
    signin_csp = headers_by_route.get("/auth/signin", {}).get("content-security-policy", "")
    form_match = re.search(r"form-action\s+([^;]+)", signin_csp, re.IGNORECASE)
    if not form_match or "https://accounts.google.com" not in form_match.group(1):
        failures.append(
            f"/auth/signin CSP form-action missing https://accounts.google.com (got '{form_match.group(1) if form_match else 'none'}')"
        )

    # 4. /api/ev freshness & stale Dec 2 NBA situational leak check
    ev_summary: Dict[str, Any] = {}
    try:
        ev_data = json.loads(bodies.get("/api/ev") or "{}")
        gen_dt = _parse_iso_dt(ev_data.get("generatedAt"))
        age_min = (ref_utc - gen_dt).total_seconds() / 60.0 if gen_dt else None
        edges = ev_data.get("edges") or []
        ev_summary = {
            "source": ev_data.get("source"),
            "generatedAt": ev_data.get("generatedAt"),
            "age_minutes": round(age_min, 2) if age_min is not None else None,
            "edge_count": len(edges),
        }
        if age_min is None:
            failures.append("/api/ev missing valid generatedAt timestamp")
        elif (not in_sleep_window) and age_min > max_ev_age_minutes:
            failures.append(f"/api/ev snapshot is stale ({age_min:.1f}m > {max_ev_age_minutes:.0f}m)")

        stale_nba_leaks: List[str] = []
        for e in edges:
            if str(e.get("sport") or "").upper() != "NBA":
                continue
            sit = e.get("nba_situational") or {}
            if not isinstance(sit, dict) or not sit:
                continue
            s_date_raw = sit.get("slate_date")
            if not s_date_raw:
                stale_nba_leaks.append(f"{e.get('player_name')}:{sit.get('matchup')}:no_slate_date")
                continue
            try:
                s_date = date.fromisoformat(str(s_date_raw)[:10])
                if abs((today_et - s_date).days) > 1:
                    stale_nba_leaks.append(f"{e.get('player_name')}:{sit.get('matchup')}:{s_date.isoformat()}")
            except ValueError:
                stale_nba_leaks.append(f"{e.get('player_name')}:invalid_slate_date")
        ev_summary["stale_nba_situational_leaks"] = stale_nba_leaks
        if stale_nba_leaks:
            failures.append(f"/api/ev contains stale NBA situational tags: {stale_nba_leaks[:5]}")
    except Exception as exc:
        failures.append(f"/api/ev JSON parse failed: {exc}")

    # 5. /api/props/nba slateDate freshness check
    nba_props_summary: Dict[str, Any] = {}
    try:
        nba_data = json.loads(bodies.get("/api/props/nba") or "{}")
        slate_raw = nba_data.get("slateDate") or ""
        rows = nba_data.get("rows") or []
        nba_props_summary = {
            "slateDate": slate_raw,
            "rowCount": len(rows),
            "generatedAtUtc": nba_data.get("generatedAtUtc"),
        }
        if not slate_raw:
            failures.append("/api/props/nba missing slateDate")
        else:
            s_date = date.fromisoformat(str(slate_raw)[:10])
            if abs((today_et - s_date).days) > 1:
                failures.append(
                    f"/api/props/nba slateDate is stale ({s_date.isoformat()} vs today_et={today_et.isoformat()})"
                )
    except Exception as exc:
        failures.append(f"/api/props/nba JSON parse failed: {exc}")

    # 6. /today has zero fictional "Vale" sample copy
    today_body = bodies.get("/today") or ""
    if "Vale will not play" in today_body or "reporters and injury reports below are fictional" in today_body:
        failures.append("/today still contains fictional 'Vale' sample copy")

    # 7. /weather contains live stadium data
    weather_body = bodies.get("/weather") or ""
    if "Stadium Weather" not in weather_body and "venues live" not in weather_body.lower():
        warnings.append("/weather body missing expected live weather headings")

    # 8. Internal link integrity across seed HTML pages
    discovered_paths: set[str] = set()
    for seed in LINK_CRAWL_SEEDS:
        html = bodies.get(seed) or ""
        for m in HREF_RE.finditer(html):
            p = m.group(1).strip()
            if p.startswith("//") or p.startswith("/_next") or p.startswith("/api/"):
                continue
            discovered_paths.add(p)

    broken_links: List[Dict[str, Any]] = []
    for p in sorted(discovered_paths):
        if p in route_statuses:
            if route_statuses[p] >= 400 or route_statuses[p] == 0:
                broken_links.append({"path": p, "status": route_statuses[p]})
            continue
        code, _, _ = fetch_fn(f"{base}{p}", follow_redirects=True)
        if code >= 400 or code == 0:
            broken_links.append({"path": p, "status": code})

    if broken_links:
        failures.append(f"broken internal links discovered: {broken_links[:10]}")

    # 9. Private founder brief endpoint must fail closed (401) unauthenticated
    cmd_brief_code, _, _ = fetch_fn(f"{base}/api/ops/founder-command-brief", follow_redirects=False)
    if cmd_brief_code != 401:
        failures.append(
            f"/api/ops/founder-command-brief returned HTTP {cmd_brief_code} unauthenticated (expected 401)"
        )

    # 10. Zero internal jargon leak on key public routes + zero Schedule Pending on /matchups
    jargon_leaks: List[str] = []
    for route in JARGON_AUDIT_ROUTES:
        body = bodies.get(route) or ""
        m = JARGON_AUDIT_RE.search(body)
        if m:
            jargon_leaks.append(f"{route}:{m.group(0)}")
    if jargon_leaks:
        failures.append(f"internal jargon detected on public routes: {jargon_leaks}")

    matchups_body = bodies.get("/matchups") or ""
    if "Schedule Pending" in matchups_body or "Verified kickoff times post here as soon as ESPN confirms" in matchups_body:
        failures.append("/matchups still rendering stale Schedule Pending copy instead of active slate games")

    return {
        "status": "PASS" if not failures else "FAIL",
        "audited_at_utc": ref_utc.isoformat(),
        "base_url": base,
        "in_neon_sleep_window": in_sleep_window,
        "core_routes_checked": len(CORE_ROUTES_200),
        "internal_links_checked": len(discovered_paths),
        "broken_links": broken_links,
        "founder_brief_unauth_status": cmd_brief_code,
        "jargon_leaks": jargon_leaks,
        "ev_summary": ev_summary,
        "nba_props_summary": nba_props_summary,
        "nba_redirect_status": nba_code,
        "nba_redirect_location": nba_loc,
        "failures": failures,
        "warnings": warnings,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Audit live GSE production site health, CSP, links, and freshness.")
    parser.add_argument("--base-url", default="https://www.galaxysportsedge.com")
    parser.add_argument("--max-ev-age-minutes", type=float, default=45.0)
    args = parser.parse_args(argv)

    result = audit_site(base_url=args.base_url, max_ev_age_minutes=float(args.max_ev_age_minutes))
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
