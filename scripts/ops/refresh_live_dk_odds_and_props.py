#!/usr/bin/env python3
"""
Fetches 100% REAL LIVE DraftKings (Provider 100) Game Lines (Spread, Total, ML)
and Player Prop Lines across ALL 14 NFL Games on the current slate from ESPN Core API,
and saves the canonical snapshot to `data/engine/live_dk_odds_and_props_2026_10_29.json`.
"""
import argparse
import concurrent.futures
from datetime import datetime, timezone
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

MAX_PAGES = 25

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
from intelligence.streaming.intake_change_hash_gate import IntakeChangeHashGate  # noqa: E402
from scripts.ops.runtime_kill_switch import RuntimeGovernanceGuard  # noqa: E402

OUT_JSON = REPO / "data" / "engine" / "live_dk_odds_and_props_latest.json"
CURSOR_PATH = REPO / "data" / "engine" / ".dk_odds_change_hash_cursors.sqlite"

athlete_cache = {}


def fetch_json(url: str, timeout: int = 12, max_retries: int = 3):
    last_err: Exception | None = None
    for attempt in range(max_retries):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as req:
                return json.loads(req.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            last_err = err
            if err.code not in (429, 500, 502, 503, 504) or attempt >= max_retries - 1:
                raise
        except (urllib.error.URLError, TimeoutError) as err:
            last_err = err
            if attempt >= max_retries - 1:
                raise
        time.sleep(min(2.0 * (2**attempt), 8.0))
    if last_err is not None:
        raise last_err
    raise RuntimeError(f"Unreachable retry loop for {url}")


def get_athlete_info(ref_url: str) -> dict:
    if not ref_url:
        return {"name": "Unknown", "id": ""}
    if ref_url in athlete_cache:
        return athlete_cache[ref_url]
    try:
        d = fetch_json(ref_url, timeout=8)
        info = {
            "id": str(d.get("id", "")),
            "name": d.get("fullName") or d.get("displayName") or "Unknown",
            "position": (d.get("position") or {}).get("abbreviation", ""),
        }
        athlete_cache[ref_url] = info
        return info
    except Exception:
        return {"name": "Unknown", "id": ""}


def fetch_event_props(ev_id: str) -> list[dict]:
    raw_items = []
    page = 1
    while True:
        url = f"https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/events/{ev_id}/competitions/{ev_id}/odds/100/propBets?limit=1000&page={page}"
        try:
            data = fetch_json(url, timeout=15)
        except Exception as e:
            if page == 1:
                print(f"  [WARN] No DK propBets for {ev_id}: {e}")
            break
        items = data.get("items", [])
        raw_items.extend(items)
        page_limit = min(int(data.get("pageCount", 1) or 1), MAX_PAGES)
        if page >= page_limit or not items:
            break
        page += 1

    wanted_markets = (
        # Full-Game Skill & QB
        "Total Passing Yards (incl. overtime)",
        "Total Pass Completions (incl. overtime)",
        "Total Passing Attempts (incl. overtime)",
        "Total Pass Attempts (incl. overtime)",
        "Total Passing Touchdowns (incl. overtime)",
        "Total Passing Interceptions (incl. overtime)",
        "Total Passing Plus Rushing Yards (incl. overtime)",
        "Longest Passing Completion (incl. overtime)",
        "Total Rushing Yards (incl. overtime)",
        "Total Carries (incl. overtime)",
        "Longest Rush (incl. overtime)",
        "Total Receiving Yards (incl. overtime)",
        "Total Receptions (incl. overtime)",
        "Total Rushing Plus Receiving Yards (incl. overtime)",
        "Longest Reception (incl. overtime)",
        # 1st Quarter & 1st Half Player Props
        "1st Quarter Total Passing Yards",
        "1st Quarter Total Rushing Yards",
        "1st Quarter Total Receiving Yards",
        "1st Half Total Passing Yards",
        "1st Half Total Rushing Yards",
        "1st Half Total Receiving Yards",
        # Quarters & Halves Game Lines
        "1st Quarter Spread",
        "1st Quarter Total",
        "2nd Quarter Spread",
        "2nd Quarter Total",
        "3rd Quarter Spread",
        "3rd Quarter Total",
        "4th Quarter Spread",
        "4th Quarter Total",
        "1st Half Spread",
        "1st Half Total",
        "Team 1st Half Total Points",
        "Team Total Touchdowns",
        # Kicking
        "Total Field Goals Made (incl. overtime)",
        "Total Kicking Points (incl. overtime)",
        "Total Extra Points Made (incl. overtime)",
        # Defense / IDP
        "Total Sacks (incl. overtime)",
        "Total Tackles Plus Assists (incl. overtime)",
        "Total Tackles (incl. overtime)",
        "Total Assists (incl. overtime)",
    )

    period_team_markets = {
        "1st Quarter Spread",
        "1st Quarter Total",
        "2nd Quarter Spread",
        "2nd Quarter Total",
        "3rd Quarter Spread",
        "3rd Quarter Total",
        "4th Quarter Spread",
        "4th Quarter Total",
        "1st Half Spread",
        "1st Half Total",
        "Team 1st Half Total Points",
        "Team Total Touchdowns",
    }

    by_key = {}
    athlete_refs = set()
    for item in raw_items:
        t_name = (item.get("type") or {}).get("name", "")
        if t_name not in wanted_markets:
            continue
        ath_ref = (item.get("athlete") or {}).get("$ref", "")
        team_ref = (item.get("team") or {}).get("$ref", "")
        cur = item.get("current") or {}
        target = (cur.get("target") or {}).get("value")
        if target is None:
            continue
        if not ath_ref and t_name not in period_team_markets:
            continue
        if ath_ref:
            athlete_refs.add(ath_ref)
        entity_key = ath_ref or team_ref or "GAME"
        key = (entity_key, t_name)
        entry = by_key.setdefault(
            key,
            {
                "athlete_ref": ath_ref,
                "market_raw": t_name,
                "line": float(target),
                "open_line": float(((item.get("open") or {}).get("target") or {}).get("value") or target),
                "over_odds": None,
                "under_odds": None,
                "last_updated": item.get("lastUpdated"),
            },
        )
        if "over" in cur and cur["over"]:
            entry["over_odds"] = cur["over"].get("alternateDisplayValue")
        if "under" in cur and cur["under"]:
            entry["under_odds"] = cur["under"].get("alternateDisplayValue")

    # Resolve athlete names concurrently
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
        futures = {pool.submit(get_athlete_info, ref): ref for ref in athlete_refs}
        for fut in concurrent.futures.as_completed(futures):
            fut.result()

    clean_market_map = {
        "Total Passing Yards (incl. overtime)": "Passing Yards",
        "Total Pass Completions (incl. overtime)": "Pass Completions",
        "Total Pass Attempts (incl. overtime)": "Pass Attempts",
        "Total Passing Touchdowns (incl. overtime)": "Passing TDs",
        "Total Rushing Yards (incl. overtime)": "Rushing Yards",
        "Total Carries (incl. overtime)": "Rushing Attempts",
        "Total Receiving Yards (incl. overtime)": "Receiving Yards",
        "Total Receptions (incl. overtime)": "Receptions",
        "Total Rushing Plus Receiving Yards (incl. overtime)": "Rush + Rec Yards",
    }

    props = []
    for (ath_ref, t_name), val in by_key.items():
        ath = athlete_cache.get(ath_ref, {"name": "Unknown", "id": "", "position": ""})
        props.append(
            {
                "player_id": ath["id"],
                "player_name": ath["name"],
                "position": ath.get("position", ""),
                "market": clean_market_map.get(t_name, t_name),
                "line": val["line"],
                "open_line": val["open_line"],
                "over_odds": val["over_odds"],
                "under_odds": val["under_odds"],
                "last_updated": val["last_updated"],
            }
        )
    props.sort(key=lambda x: (x["market"], -x["line"]))
    return props


def _strip_synthetic_prop_minus110(props_in: list[dict]) -> list[dict]:
    cleaned = []
    for p in props_in:
        cp = dict(p)
        if cp.get("over_odds") == "-110" and cp.get("under_odds") == "-110":
            cp["over_odds"] = None
            cp["under_odds"] = None
        cleaned.append(cp)
    return cleaned


def main():
    parser = argparse.ArgumentParser(description="Refresh live DraftKings odds & props via ESPN Core API")
    parser.add_argument("--out", default=str(OUT_JSON), help="Output JSON path (default: live_dk_odds_and_props_latest.json)")
    parser.add_argument("--force-write", action="store_true", help="Bypass change-hash gate and force output overwrite")
    args = parser.parse_args()
    guard = RuntimeGovernanceGuard(
        workflow_name="refresh-live-dk-odds",
        max_cost_usd=0.0,
        max_turns=32,
        timeout_seconds=480.0,
        enforce_sleep_window=False,
    )
    if guard.is_killed():
        print(
            json.dumps(
                {
                    "ok": True,
                    "skipped": True,
                    "reason": guard.kill_reason(),
                    "workflow_key": guard.workflow_key,
                }
            )
        )
        return
    out_path = Path(args.out)

    prev_by_id: dict[str, dict] = {}
    if out_path.is_file():
        try:
            prev_doc = json.loads(out_path.read_text(encoding="utf-8"))
            for pev in prev_doc.get("events", []):
                if pev.get("event_id"):
                    prev_by_id[str(pev["event_id"])] = pev
        except (OSError, ValueError) as exc:
            print(f"[warn] Could not read previous snapshot {out_path}: {exc}")
            prev_by_id = {}

    sb = fetch_json("https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard")
    events_out = []
    for ev in sb.get("events", []):
        guard.record_turn(cost_usd=0.0, turns=1)
        ev_id = str(ev["id"])
        short_name = ev.get("shortName", "")
        st_type = (ev.get("status") or {}).get("type") or {}
        st_name = str(st_type.get("name") or "")

        # Preserve pre-kickoff lines & props (with any legacy synthetic -110 stripped) for already-started/completed games
        if st_name != "STATUS_SCHEDULED" and ev_id in prev_by_id and (prev_by_id[ev_id].get("props") or []):
            preserved = dict(prev_by_id[ev_id])
            preserved["props"] = _strip_synthetic_prop_minus110(list(preserved.get("props") or []))
            preserved["props_count"] = len(preserved["props"])
            events_out.append(preserved)
            print(
                f"EVENT {ev_id} | {short_name:10s} | [PRE-KICKOFF PRESERVED] {preserved.get('details', ''):10s} | "
                f"O/U {preserved.get('over_under')} | ML {preserved.get('away_ml')}/{preserved.get('home_ml')} | Props: {preserved['props_count']}"
            )
            continue

        comp = (ev.get("competitions") or [{}])[0]
        odds_list = comp.get("odds") or []
        dk = odds_list[0] if odds_list else {}
        competitors = comp.get("competitors") or []
        home = next((c for c in competitors if c.get("homeAway") == "home"), {})
        away = next((c for c in competitors if c.get("homeAway") == "away"), {})

        # Also fetch pickcenter from summary for exact spread/ML/total juice
        summary = fetch_json(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={ev_id}")
        pc_list = summary.get("pickcenter") or []
        pc = pc_list[0] if pc_list else {}

        props = fetch_event_props(ev_id)
        if not props and ev_id in prev_by_id and (prev_by_id[ev_id].get("props") or []):
            props = _strip_synthetic_prop_minus110(list(prev_by_id[ev_id].get("props") or []))

        ev_record = {
            "event_id": ev_id,
            "short_name": short_name,
            "date_utc": ev.get("date"),
            "status_detail": st_type.get("shortDetail", ""),
            "away_abbr": (away.get("team") or {}).get("abbreviation", ""),
            "away_name": (away.get("team") or {}).get("displayName", ""),
            "home_abbr": (home.get("team") or {}).get("abbreviation", ""),
            "home_name": (home.get("team") or {}).get("displayName", ""),
            "provider": (pc.get("provider") or {}).get("name", "DraftKings"),
            "details": pc.get("details") or dk.get("details", ""),
            "spread": pc.get("spread") if pc.get("spread") is not None else dk.get("spread"),
            "over_under": pc.get("overUnder") if pc.get("overUnder") is not None else dk.get("overUnder"),
            "over_odds": pc.get("overOdds"),
            "under_odds": pc.get("underOdds"),
            "away_ml": (pc.get("awayTeamOdds") or {}).get("moneyLine"),
            "home_ml": (pc.get("homeTeamOdds") or {}).get("moneyLine"),
            "away_spread_odds": (pc.get("awayTeamOdds") or {}).get("spreadOdds"),
            "home_spread_odds": (pc.get("homeTeamOdds") or {}).get("spreadOdds"),
            "props_count": len(props),
            "props": props,
        }
        events_out.append(ev_record)
        print(
            f"EVENT {ev_id} | {short_name:10s} | {ev_record['details']:10s} | O/U {ev_record['over_under']} | "
            f"ML {ev_record['away_ml']}/{ev_record['home_ml']} | Props: {len(props)}"
        )

    gate = IntakeChangeHashGate(cursor_path=CURSOR_PATH)
    gate_res = gate.evaluate(
        source="dk_odds_props",
        entity_id=out_path.name,
        raw_payload={"events": events_out},
        slice_extractor=lambda x: x,
    )
    if not args.force_write and not gate_res.get("db_write_required", True) and out_path.is_file():
        print(
            f"\n[CHANGE-HASH SKIP] {out_path} unchanged "
            f"(tier={gate_res.get('tier')}, reason={gate_res.get('reason')}); pass --force-write to overwrite."
        )
        return

    fetched_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps({"fetched_at_utc": fetched_iso, "events": events_out}, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    print(f"\nSaved {len(events_out)} live events + props to {out_path} (fetched_at_utc={fetched_iso})")


if __name__ == "__main__":
    main()
