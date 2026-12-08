#!/usr/bin/env python3
"""Post-MNF DAL @ SEA & Dec 7 NBA 5-Minute Film-Room Autopsy Script.

Fetches live or final ESPN summaries for:
  - DAL @ SEA (event 401873108)
  - BKN @ CHI and GSW @ NOP (NBA scoreboard 20261207)

Grades all 6 of Garrett's live Dec 7 DraftKings Predictions tickets ($67.34 staked)
and his 4 MNF Week 13 Rayzerr #10 DFS lineup slots (Sam Darnold, Zach Charbonnet,
Jaxon Smith-Njigba, AJ Barner), audits whether any W9-W13 failure pattern fired,
and saves a structured JSON receipt to:
  docs/predictions/research/2026-12-07/post_mnf_dal_sea_autopsy_2026_12_07.json
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from intelligence.gates.learning_loop_w9_w13_guardrails import (  # noqa: E402
    evaluate_predictions_ticket_guardrails,
)

OUT_JSON = ROOT / "docs" / "predictions" / "research" / "2026-12-07" / "post_mnf_dal_sea_autopsy_2026_12_07.json"
ESPN_MNF_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event=401873108"
ESPN_NBA_SB_URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261207"


def fetch_json(url: str, timeout: int = 15) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "curl/8.5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _parse_stat_num(raw: Any) -> Optional[float]:
    if raw is None:
        return None
    txt = str(raw).strip()
    if "/" in txt:
        txt = txt.split("/", 1)[0]
    elif "-" in txt and not txt.startswith("-"):
        txt = txt.split("-", 1)[0]
    try:
        return float(txt)
    except ValueError:
        return None


def extract_nfl_player_stats(summary: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for team_blk in (summary.get("boxscore") or {}).get("players", []):
        abbr = team_blk.get("team", {}).get("abbreviation", "")
        for cat in team_blk.get("statistics", []):
            cname = cat.get("name", "")
            labels = cat.get("labels", [])
            for ath in cat.get("athletes", []):
                nm = ath.get("athlete", {}).get("displayName", "")
                if not nm:
                    continue
                entry = out.setdefault(nm, {"team": abbr})
                entry[cname] = dict(zip(labels, ath.get("stats", [])))
    return out


def extract_nba_box_players(scoreboard: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for ev in scoreboard.get("events", []):
        eid = ev.get("id")
        comp = (ev.get("competitions") or [{}])[0]
        state = comp.get("status", {}).get("type", {}).get("state", "pre")
        desc = comp.get("status", {}).get("type", {}).get("description", "")
        teams = [c.get("team", {}).get("abbreviation") for c in comp.get("competitors", [])]
        if not any(t in teams for t in ("BKN", "CHI", "GS", "GSW", "NOP", "NO")):
            continue
        try:
            box = fetch_json(
                f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={eid}"
            )
        except Exception:
            continue
        for tb in (box.get("boxscore") or {}).get("players", []):
            abbr = tb.get("team", {}).get("abbreviation", "")
            for cat in tb.get("statistics", []):
                labels = cat.get("labels", [])
                for ath in cat.get("athletes", []):
                    nm = ath.get("athlete", {}).get("displayName", "")
                    if not nm:
                        continue
                    stats_map = dict(zip(labels, ath.get("stats", [])))
                    out[nm] = {"team": abbr, "state": state, "status_desc": desc, "stats": stats_map}
    return out


def _eval_leg(ok: Optional[bool], label: str, actual: Any) -> Dict[str, Any]:
    status = "PENDING" if ok is None else ("HIT" if ok else "MISS")
    return {"leg": label, "status": status, "actual": actual}


def run_autopsy(write_output: bool = True) -> Dict[str, Any]:
    mnf = fetch_json(ESPN_MNF_URL)
    comp = (mnf.get("header") or {}).get("competitions", [{}])[0]
    nfl_state = comp.get("status", {}).get("type", {}).get("state", "pre")
    nfl_detail = comp.get("status", {}).get("type", {}).get("detail", "")
    scores = {
        c.get("team", {}).get("abbreviation"): int(c.get("score") or 0)
        for c in comp.get("competitors", [])
    }
    dal_pts = scores.get("DAL", 0)
    sea_pts = scores.get("SEA", 0)
    total_pts = dal_pts + sea_pts
    is_final = nfl_state == "post"

    nfl_players = extract_nfl_player_stats(mnf)

    def get_stat(player: str, cat: str, label: str) -> Optional[float]:
        return _parse_stat_num((nfl_players.get(player) or {}).get(cat, {}).get(label))

    dak_cmp = get_stat("Dak Prescott", "passing", "C/ATT")
    dak_int = get_stat("Dak Prescott", "passing", "INT")
    lamb_rec_yds = get_stat("CeeDee Lamb", "receiving", "YDS")
    pickens_rec_yds = get_stat("George Pickens", "receiving", "YDS")
    horton_raw_yds = get_stat("Tory Horton", "receiving", "YDS")
    horton_rec_yds = 0.0 if (is_final and horton_raw_yds is None) else horton_raw_yds
    darnold_rush_yds = get_stat("Sam Darnold", "rushing", "YDS")
    aubrey_fg = get_stat("Brandon Aubrey", "kicking", "FG")
    charb_rush_td = get_stat("Zach Charbonnet", "rushing", "TD") or 0.0
    charb_rec_td = get_stat("Zach Charbonnet", "receiving", "TD") or 0.0
    charb_td = charb_rush_td + charb_rec_td

    # NBA games
    nba_sb = fetch_json(ESPN_NBA_SB_URL)
    nba_players = extract_nba_box_players(nba_sb)

    def get_nba(player: str) -> tuple[Optional[float], Optional[float], str]:
        row = nba_players.get(player) or {}
        st = row.get("stats") or {}
        reb = _parse_stat_num(st.get("REB"))
        three_pt = _parse_stat_num(st.get("3PT"))
        return reb, three_pt, str(row.get("state", "pre"))

    mpj_reb, _, mpj_state = get_nba("Michael Porter Jr.")
    bey_reb, _, bey_state = get_nba("Saddiq Bey")
    _, lend_3pm, lend_state = get_nba("Yaxel Lendeborg")

    def leg_check(cond: Optional[bool], state_flag: bool) -> Optional[bool]:
        if not state_flag or cond is None:
            return None
        return cond

    tickets = [
        {
            "id": "T1_NBA_3PICK",
            "staked": 9.86,
            "max_payout": 46.00,
            "legs": [
                _eval_leg(leg_check(mpj_reb < 7.5 if mpj_reb is not None else None, mpj_state == "post"), "MPJ Under 7.5 Reb", mpj_reb),
                _eval_leg(leg_check(bey_reb < 4.5 if bey_reb is not None else None, bey_state == "post"), "Saddiq Bey Under 4.5 Reb", bey_reb),
                _eval_leg(leg_check(lend_3pm >= 2 if lend_3pm is not None else None, lend_state == "post"), "Yaxel Lendeborg 2+ 3PM", lend_3pm),
            ],
        },
        {
            "id": "T2_SEA_TT_U30_5",
            "staked": 19.80,
            "max_payout": 33.00,
            "legs": [
                _eval_leg(leg_check(sea_pts < 30.5, is_final), "SEA Team Total Under 30.5", sea_pts),
            ],
        },
        {
            "id": "T3_DAL_PASS_3PICK_BOOST",
            "staked": 9.86,
            "max_payout": 53.23,
            "legs": [
                _eval_leg(leg_check(dak_cmp >= 23 if dak_cmp is not None else None, is_final), "Dak 23+ Comp", dak_cmp),
                _eval_leg(leg_check(lamb_rec_yds > 81.5 if lamb_rec_yds is not None else None, is_final), "Lamb Over 81.5 Rec Yds", lamb_rec_yds),
                _eval_leg(leg_check(pickens_rec_yds > 63.5 if pickens_rec_yds is not None else None, is_final), "Pickens Over 63.5 Rec Yds", pickens_rec_yds),
            ],
        },
        {
            "id": "T4_SEA_CHARB_2PICK",
            "staked": 9.80,
            "max_payout": 20.00,
            "legs": [
                _eval_leg(leg_check((sea_pts - dal_pts) > 2.5, is_final), "SEA -2.5", sea_pts - dal_pts),
                _eval_leg(leg_check(charb_td >= 1, is_final or charb_td >= 1), "Zach Charbonnet Anytime TD", charb_td),
            ],
        },
        {
            "id": "T5_MNF_5PICK_ALT",
            "staked": 13.05,
            "max_payout": 176.00,
            "legs": [
                _eval_leg(leg_check(total_pts < 54.5, is_final), "Total Under 54.5", total_pts),
                _eval_leg(leg_check((dal_pts - sea_pts) > -12.5, is_final), "DAL +12.5", dal_pts - sea_pts),
                _eval_leg(leg_check(lamb_rec_yds >= 80 if lamb_rec_yds is not None else None, is_final), "Lamb 80+ Rec Yds", lamb_rec_yds),
                _eval_leg(leg_check(pickens_rec_yds >= 50 if pickens_rec_yds is not None else None, is_final), "Pickens 50+ Rec Yds", pickens_rec_yds),
                _eval_leg(leg_check(horton_rec_yds > 6.5 if horton_rec_yds is not None else None, is_final or (horton_rec_yds or 0) > 6.5), "Tory Horton Over 6.5 Rec Yds", horton_rec_yds),
            ],
        },
        {
            "id": "T6_CARRYOVER_4PICK",
            "staked": 4.97,
            "max_payout": 52.00,
            "legs": [
                _eval_leg(True, "Mason Rudolph 1+ INT (Dec 6)", 1),
                _eval_leg(leg_check(darnold_rush_yds > 6.5 if darnold_rush_yds is not None else None, is_final or (darnold_rush_yds or 0) > 6.5), "Sam Darnold Over 6.5 Rush Yds", darnold_rush_yds),
                _eval_leg(leg_check(aubrey_fg >= 2 if aubrey_fg is not None else None, is_final or (aubrey_fg or 0) >= 2), "Brandon Aubrey 2+ FGs", aubrey_fg),
                _eval_leg(leg_check(dak_int >= 1 if dak_int is not None else None, is_final or (dak_int or 0) >= 1), "Dak Prescott 1+ INT", dak_int),
            ],
        },
    ]

    for t in tickets:
        statuses = [l["status"] for l in t["legs"]]
        if "MISS" in statuses:
            t["ticket_status"] = "LOST"
            t["returned"] = 0.0
        elif all(s == "HIT" for s in statuses):
            t["ticket_status"] = "WON"
            t["returned"] = t["max_payout"]
        else:
            t["ticket_status"] = "LIVE_PENDING"
            t["returned"] = None

    # W9-W13 Guardrail check on tonight's MNF tickets
    ticket_guardrail_defs = {
        "T2_SEA_TT_U30_5": [{"market": "team_total", "direction": "UNDER", "line": 30.5, "game_id": "DAL_SEA", "team": "SEA"}],
        "T3_DAL_PASS_3PICK_BOOST": [
            {"market": "qb_pass_cmp", "direction": "OVER", "line": 23.0, "game_id": "DAL_SEA", "team": "DAL"},
            {"market": "wr_rec_yds", "direction": "OVER", "line": 81.5, "game_id": "DAL_SEA", "team": "DAL"},
            {"market": "wr_rec_yds", "direction": "OVER", "line": 63.5, "game_id": "DAL_SEA", "team": "DAL"},
        ],
        "T4_SEA_CHARB_2PICK": [
            {"market": "spread", "direction": "SIDE", "line": -2.5, "game_id": "DAL_SEA", "team": "SEA"},
            {"market": "anytime_td", "direction": "OVER", "line": 0.5, "game_id": "DAL_SEA", "team": "SEA"},
        ],
        "T5_MNF_5PICK_ALT": [
            {"market": "alt_total", "direction": "UNDER", "line": 54.5, "game_id": "DAL_SEA"},
            {"market": "spread", "direction": "SIDE", "line": 12.5, "game_id": "DAL_SEA", "team": "DAL"},
            {"market": "wr_rec_yds", "direction": "OVER", "line": 80.0, "game_id": "DAL_SEA", "team": "DAL"},
            {"market": "wr_rec_yds", "direction": "OVER", "line": 50.0, "game_id": "DAL_SEA", "team": "DAL"},
            {"market": "wr_rec_yds", "direction": "OVER", "line": 6.5, "game_id": "DAL_SEA", "team": "SEA"},
        ],
        "T6_CARRYOVER_4PICK": [
            {"market": "qb_ints", "direction": "OVER", "line": 0.5, "game_id": "HOU_PIT", "team": "PIT"},
            {"market": "qb_rush_yds", "direction": "OVER", "line": 6.5, "game_id": "DAL_SEA", "team": "SEA"},
            {"market": "fg_made", "direction": "OVER", "line": 1.5, "game_id": "DAL_SEA", "team": "DAL"},
            {"market": "qb_ints", "direction": "OVER", "line": 0.5, "game_id": "DAL_SEA", "team": "DAL"},
        ],
    }
    for t in tickets:
        t["w9_w13_guardrail_audit"] = evaluate_predictions_ticket_guardrails(
            ticket_guardrail_defs.get(t["id"], [])
        )

    dfs_mnf_slots = {
        player: nfl_players.get(player, {})
        for player in ("Sam Darnold", "Zach Charbonnet", "Jaxon Smith-Njigba", "AJ Barner")
    }

    receipt = {
        "schema_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "mnf_status": {"state": nfl_state, "detail": nfl_detail, "DAL": dal_pts, "SEA": sea_pts},
        "weather": (mnf.get("gameInfo") or {}).get("weather"),
        "tickets": tickets,
        "dfs_w13_mnf_slots": dfs_mnf_slots,
    }

    if write_output:
        OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
        with OUT_JSON.open("w", encoding="utf-8", newline="\n") as fh:
            json.dump(receipt, fh, indent=2, ensure_ascii=False)
            fh.write("\n")

    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description="Post-MNF DAL@SEA & Dec 7 NBA 5-minute autopsy")
    parser.add_argument("--dry-run", action="store_true", help="Do not write JSON receipt to disk")
    args = parser.parse_args()
    res = run_autopsy(write_output=not args.dry_run)
    st = res["mnf_status"]
    print(f"[post-mnf-autopsy] DAL {st['DAL']} @ SEA {st['SEA']} | state={st['state']} ({st['detail']})")
    for t in res["tickets"]:
        g = t.get("w9_w13_guardrail_audit", {})
        print(f"  {t['id']} (${t['staked']:.2f} -> ${t['max_payout']:.2f}): {t['ticket_status']} | guardrail={g.get('tier')} allowed={g.get('allowed')}")
        for leg in t["legs"]:
            print(f"    - {leg['leg']}: {leg['status']} (actual={leg['actual']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
