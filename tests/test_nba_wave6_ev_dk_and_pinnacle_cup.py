"""Wave 6 verification tests: Engine A EV yield, DK Classic 70 salaries, and NBA Cup Pinnacle 487 loop."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

import pytest

from intelligence.kernels import multisport_pickem_dp_nba_nhl_cfb_v59 as v59_pk
from intelligence.nba import nba_360_multi_venue_spine as spine360
from intelligence.nba import nba_live_feeds as live_feeds
from intelligence.nba.calibration import nba_closing_line_distillation_and_fusion as dist
from intelligence.nba.dfs import nba_dk_classic_and_showdown_optimizer as dk_opt
from scripts.ops import capture_nba_pinnacle_closing_and_settle as p487
from scripts.ops import gse_ev_pickem_scanner as ev_scan


def _future_iso(hours: float = 3.0) -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def test_wave6_exact_flex_roi_gate_and_underdog_dynamic_both_directions(tmp_path: Path) -> None:
    now = datetime.now(timezone.utc)
    # Keep legacy pickem_ev_pct helper intact
    assert ev_scan.pickem_ev_pct(0.55, ev_scan.BREAKEVEN_5_FLEX) == pytest.approx(1.21457, rel=1e-3)

    # 1) Standard 1.0x .5 prop at ~55.2% fair prob clears >= +3.0% 5/6-flex Slip ROI
    #    -123 / +100 -> devigged over prob ~ 0.525? Use -144 / +117 -> ~0.552
    #    Check exact prob via Pinnacle lookup helper
    pp_rows = [
        {
            "book": "PrizePicks",
            "sport": "NBA",
            "player_name": "Jalen Brunson",
            "player_key": "jalen brunson",
            "team": "NYK",
            "stat_display": "Points",
            "stat_key": "pts",
            "line": 24.5,
            "start_time": _future_iso(3.0),
            "snapshot_fetched_at": _now_iso(),
        },
        {
            "book": "PrizePicks",
            "sport": "NBA",
            "player_name": "Josh Hart",
            "player_key": "josh hart",
            "team": "NYK",
            "stat_display": "Rebounds",
            "stat_key": "reb",
            "line": 8.5,
            "start_time": _future_iso(3.0),
            "snapshot_fetched_at": _now_iso(),
        },
        {
            "book": "PrizePicks",
            "sport": "NBA",
            "player_name": "Mikal Bridges",
            "player_key": "mikal bridges",
            "team": "NYK",
            "stat_display": "Points",
            "stat_key": "pts",
            "line": 17.5,
            "start_time": _future_iso(3.0),
            "snapshot_fetched_at": _now_iso(),
        },
    ]

    ud_payload = {
        "games": [
            {
                "id": 901,
                "abbreviated_title": "PHI@ATL",
                "away_team_id": "t_phi",
                "home_team_id": "t_atl",
                "scheduled_at": _future_iso(3.0),
            }
        ],
        "appearances": [
            {"id": "app_maxey", "player_id": "pl_maxey", "match_id": 901, "team_id": "t_phi"}
        ],
        "players": [
            {"id": "pl_maxey", "first_name": "Tyrese", "last_name": "Maxey", "team_id": "t_phi"}
        ],
        "over_under_lines": [
            {
                "status": "active",
                "stat_value": "26.5",
                "expires_at": _future_iso(3.0),
                "over_under": {
                    "title": "Tyrese Maxey Points",
                    "appearance_stat": {"appearance_id": "app_maxey", "stat": "points", "display_stat": "Points"},
                },
                "options": [
                    {"choice": "higher", "payout_multiplier": "0.88"},
                    {"choice": "lower", "payout_multiplier": "1.09"},
                ],
            },
            {
                "status": "active",
                "stat_value": "3.5",
                "expires_at": _future_iso(3.0),
                "over_under": {
                    "title": "Tyrese Maxey 3PM Too Extreme",
                    "appearance_stat": {"appearance_id": "app_maxey", "stat": "three_pointers_made", "display_stat": "3PM"},
                },
                "options": [
                    {"choice": "higher", "payout_multiplier": "0.75"},
                    {"choice": "lower", "payout_multiplier": "1.30"},
                ],
            },
        ],
    }
    ud_rows = ev_scan.parse_underdog_payload(ud_payload, "NBA", fetched_at_iso=_now_iso())
    assert len(ud_rows) == 1
    assert ud_rows[0]["higher_decimal_mult"] == pytest.approx(0.88)
    assert ud_rows[0]["lower_decimal_mult"] == pytest.approx(1.09)

    pinnacle_lookup = {
        ("NBA", "jalen brunson", "pts"): {
            "sport": "NBA",
            "player_name": "Jalen Brunson",
            "stat_display": "Points",
            "line": 24.5,
            "fair_over_prob": 0.552,
            "fair_under_prob": 0.448,
            "over_american": -144,
            "under_american": 117,
            "start_time": _future_iso(3.0),
            "updated_at": _now_iso(),
        },
        ("NBA", "josh hart", "reb"): {
            "sport": "NBA",
            "player_name": "Josh Hart",
            "stat_display": "Rebounds",
            "line": 8.5,
            "fair_over_prob": 0.5478,
            "fair_under_prob": 0.4522,
            "over_american": -138,
            "under_american": 113,
            "start_time": _future_iso(3.0),
            "updated_at": _now_iso(),
        },
        ("NBA", "mikal bridges", "pts"): {
            "sport": "NBA",
            "player_name": "Mikal Bridges",
            "stat_display": "Points",
            "line": 17.5,
            "fair_over_prob": 0.542,
            "fair_under_prob": 0.458,
            "over_american": -130,
            "under_american": 110,
            "start_time": _future_iso(3.0),
            "updated_at": _now_iso(),
        },
        ("NBA", "tyrese maxey", "pts"): {
            "sport": "NBA",
            "player_name": "Tyrese Maxey",
            "stat_display": "Points",
            "line": 26.5,
            "fair_over_prob": 0.495,
            "fair_under_prob": 0.505,
            "over_american": -108,
            "under_american": -112,
            "start_time": _future_iso(3.0),
            "updated_at": _now_iso(),
        },
    }

    board = ev_scan.build_ev_opportunities(
        pp_rows,
        ud_rows,
        pinnacle_lookup=pinnacle_lookup,
        now=now,
        nba_excluded_players=set(),
        repo_root=tmp_path,
    )
    by_player = {e["player_name"]: e for e in board["edges"]}
    assert "Jalen Brunson" in by_player
    assert by_player["Jalen Brunson"]["ev_5flex_pct"] >= 3.0
    assert by_player["Jalen Brunson"]["ev_6flex_pct"] >= 3.0
    # 0.5478 clears on 6-Flex even while 5-Flex is ~2.8%
    assert "Josh Hart" in by_player
    assert by_player["Josh Hart"]["ev_6flex_pct"] >= 3.0
    # 0.542 fails both 5-Flex and 6-Flex
    assert "Mikal Bridges" not in by_player
    # Underdog 1.09x UNDER clears >= 3.0% even at ~50.5% prob
    assert "Tyrese Maxey" in by_player
    assert by_player["Tyrese Maxey"]["direction"] == "UNDER"
    assert max(by_player["Tyrese Maxey"]["ev_5flex_pct"], by_player["Tyrese Maxey"]["ev_6flex_pct"]) >= 3.0


def test_wave6_stale_stage0_ignored_and_active_pinnacle_exempt(tmp_path: Path) -> None:
    nba_dir = tmp_path / "data" / "nba"
    nba_dir.mkdir(parents=True, exist_ok=True)
    # Stale 2026-12-02 file vs 2026-12-04 current ET date -> must be ignored
    (nba_dir / "stage0_truth_latest.json").write_text(
        json.dumps(
            {
                "slate_date": "2026-12-02",
                "scratched_players": ["Tyrese Maxey", "Joel Embiid"],
                "doubtful_players": [],
                "book_pulled_star_names": [],
            }
        ),
        encoding="utf-8",
    )
    assert ev_scan.load_stage0_nba_excluded_players(tmp_path, current_slate_date="2026-12-04") == set()

    # Same-day Stage-0 scratch: active Pinnacle player is NEVER scratched
    (nba_dir / "stage0_truth_latest.json").write_text(
        json.dumps(
            {
                "slate_date": "2026-12-04",
                "scratched_players": ["Tyrese Maxey", "Out Player"],
            }
        ),
        encoding="utf-8",
    )
    assert "tyrese maxey" in ev_scan.load_stage0_nba_excluded_players(tmp_path, current_slate_date="2026-12-04")
    pp_rows = [
        {
            "book": "PrizePicks",
            "sport": "NBA",
            "player_name": "Tyrese Maxey",
            "player_key": "tyrese maxey",
            "team": "PHI",
            "stat_display": "Points",
            "stat_key": "pts",
            "line": 25.5,
            "start_time": _future_iso(3.0),
            "snapshot_fetched_at": _now_iso(),
        }
    ]
    pinnacle_lookup = {
        ("NBA", "tyrese maxey", "pts"): {
            "sport": "NBA",
            "player_name": "Tyrese Maxey",
            "stat_display": "Points",
            "line": 25.5,
            "fair_over_prob": 0.56,
            "fair_under_prob": 0.44,
            "over_american": -145,
            "under_american": 115,
            "start_time": _future_iso(3.0),
            "updated_at": _now_iso(),
        }
    }
    now_2026_12_04 = datetime(2026, 12, 4, 18, 0, tzinfo=timezone.utc)
    pp_rows[0]["start_time"] = (now_2026_12_04 + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ")
    pp_rows[0]["snapshot_fetched_at"] = now_2026_12_04.strftime("%Y-%m-%dT%H:%M:%SZ")
    pinnacle_lookup[("NBA", "tyrese maxey", "pts")]["start_time"] = pp_rows[0]["start_time"]
    pinnacle_lookup[("NBA", "tyrese maxey", "pts")]["updated_at"] = pp_rows[0]["snapshot_fetched_at"]

    board = ev_scan.build_ev_opportunities(
        pp_rows,
        [],
        pinnacle_lookup=pinnacle_lookup,
        now=now_2026_12_04,
        repo_root=tmp_path,
    )
    assert len(board["edges"]) == 1
    assert board["edges"][0]["player_name"] == "Tyrese Maxey"


def test_wave6_nhl_pts_negbin_dispersion_cfb_consensus_and_sheaf_alignment() -> None:
    nhl_res = v59_pk.compute_scale_aware_prop_prob_and_push("pts", 1.5, 0.5, "UNDER", 0.65, sport="NHL")
    nba_res = v59_pk.compute_scale_aware_prop_prob_and_push("pts", 1.5, 0.5, "UNDER", 0.65, sport="NBA")
    assert v59_pk._SPORT_STAT_DISCRETE_DISPERSION_R.get(("NHL", "pts")) == pytest.approx(3.5)
    assert v59_pk._SPORT_STAT_DISCRETE_DISPERSION_R.get(("NBA", "pts")) is None
    assert nhl_res["p_win_given_action"] != pytest.approx(nba_res["p_win_given_action"], abs=1e-3)

    # CFB fallback vs two-way Underdog American price when Pinnacle has 0 CFB props
    now = datetime.now(timezone.utc)
    ud_cfb = [
        {
            "book": "Underdog",
            "sport": "CFB",
            "player_name": "QB One",
            "player_key": "qb one",
            "team": "TEX",
            "stat_display": "Passing Yards",
            "stat_key": "pass_yds",
            "line": 250.5,
            "start_time": _future_iso(3.0),
            "snapshot_fetched_at": _now_iso(),
            "higher_decimal_mult": 1.09,
            "lower_decimal_mult": 0.90,
            "higher_american": -125,
            "lower_american": -105,
        }
    ]
    cfb_board = ev_scan.build_ev_opportunities([], ud_cfb, pinnacle_lookup={}, now=now, nba_excluded_players=set())
    assert len(cfb_board["edges"]) == 1
    assert cfb_board["edges"][0]["compare_book"] == "Underdog"
    assert cfb_board["edges"][0]["sport"] == "CFB"

    # Sheaf H^1 market alignment: team ML/spread must never compare against player prop
    k_ml = ev_scan._collect_nba_multi_venue_probs(
        dk_markets=[
            {
                "market_type": "moneyline",
                "matchup": "PHI @ ATL",
                "side_a": "PHI",
                "fair_prob_a": 0.65,
                "fair_prob_b": 0.35,
            },
            {
                "player_key": "tyrese maxey",
                "stat_key": "pts",
                "line": 26.5,
                "fair_prob_a": 0.56,
                "fair_prob_b": 0.44,
            },
        ],
        kalshi_markets=[
            {
                "ok": True,
                "series_ticker": "KXNBAGAME",
                "ticker": "KXNBAGAME-26DEC04PHIATL-PHI",
                "mid_prob": 0.64,
            }
        ],
    )
    assert "PHI|moneyline" in k_ml
    assert "Kalshi" in k_ml["PHI|moneyline"]
    assert "prop|tyrese maxey|pts|26.5" in k_ml
    assert "Kalshi" not in k_ml["prop|tyrese maxey|pts|26.5"]
    test_edge: List[Dict[str, Any]] = [
        {
            "sport": "NBA",
            "compare_book": "Pinnacle",
            "player_name": "Tyrese Maxey",
            "team": "PHI",
            "stat_key": "pts",
            "soft_line": 26.5,
            "sharp_line": 26.5,
            "direction": "OVER",
            "fair_prob": 0.56,
        }
    ]
    ev_scan._attach_nba_wave3_flex_and_sheaf(test_edge, nba_venue_probs=k_ml)
    assert "Kalshi" not in test_edge[0]["sheaf_venues"]
    assert "DraftKings_42648" in test_edge[0]["sheaf_venues"]


def test_wave6_dk_classic_70_selection_position_sync_and_verified_milp(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    lobby_raw = {
        "DraftGroups": [
            {"DraftGroupId": 9901, "Sport": "NBA", "GameCount": 5, "ContestTypeId": 188, "GameTypeId": 99},
            {"DraftGroupId": 9902, "Sport": "NBA", "GameCount": 5, "ContestTypeId": 70, "GameTypeId": 1},
            {"DraftGroupId": 9903, "Sport": "NBA", "GameCount": 1, "ContestTypeId": 81, "GameTypeId": 96},
        ]
    }
    parsed_lobby = live_feeds.parse_dk_nba_contests_payload(lobby_raw)
    assert parsed_lobby["draft_groups"][0]["game_type_id"] == 99
    assert parsed_lobby["draft_groups"][1]["contest_type_id"] == 70

    # Mock draftables for DG 9902 (Classic) and DG 9903 (Showdown)
    def _mk_player(i: int, name: str, team: str, pos: str, sal: int) -> Dict[str, Any]:
        return {
            "player": name,
            "norm_name": spine360._norm_player(name),
            "team": team,
            "position": pos,
            "salary": sal,
            "cpt_salary": int(round(sal * 1.5)),
            "draftable_id": 1000 + i,
            "dk_draftables_verified": True,
        }

    classic_players = [
        _mk_player(1, "Guard One", "PHI", "PG", 8200),
        _mk_player(2, "Guard Two", "ATL", "SG", 7400),
        _mk_player(3, "Forward One", "PHI", "SF", 6800),
        _mk_player(4, "Forward Two", "ATL", "PF", 6200),
        _mk_player(5, "Wing One", "PHI", "SG/SF", 5000),
        _mk_player(6, "Big One", "ATL", "PF/C", 4800),
        _mk_player(7, "Center One", "SAS", "C", 7900),
        _mk_player(8, "Guard Three", "SAS", "PG/SG", 5400),
        _mk_player(9, "Forward Three", "DAL", "SF/PF", 4500),
        _mk_player(10, "Center Two", "DAL", "PF/C", 3600),
        _mk_player(11, "Guard Four", "PHI", "PG/SG", 3500),
        _mk_player(12, "Center Three", "ATL", "PF/C", 3500),
    ]
    fetched_ids: List[int] = []

    def _fake_fetch_dk_draftables(dg_id: int, mode: str = "classic", timeout: int = 12) -> Dict[str, Any]:
        fetched_ids.append(dg_id)
        return {
            "source": "draftkings_draftables",
            "draft_group_id": dg_id,
            "mode": mode,
            "dk_draftables_verified": True,
            "players_count": len(classic_players),
            "players": classic_players,
        }

    # Test position sync in merge_dk_draftables_into_pool and verified-only MILP filter
    pool_rows = [
        {
            "player": p["player"],
            "team": p["team"],
            "position": "C",  # intentionally wrong pre-merge to prove DK sync overwrites
            "salary": 5000,
            "raw_projection": 34.0 - idx * 1.2,
            "expected_minutes": 30.0,
            "status": "ACTIVE",
            "game_id": "g1" if p["team"] in ("PHI", "ATL") else "g2",
            "game_total": 228.5,
            "game_spread": -2.5,
        }
        for idx, p in enumerate(classic_players)
    ]
    # Add an unverified cheap dummy star that MILP would otherwise pick if unverified rows leaked in
    pool_rows.append(
        {
            "player": "Unverified Leak",
            "team": "CLE",
            "position": "PG/SG/SF/PF/C",
            "salary": 3000,
            "raw_projection": 65.0,
            "expected_minutes": 36.0,
            "status": "ACTIVE",
            "game_id": "g3",
            "game_total": 230.0,
            "game_spread": -1.0,
        }
    )

    merged, verified_flag = spine360.merge_dk_draftables_into_pool(
        pool_rows,
        {"dk_draftables_verified": True, "players": classic_players},
    )
    assert verified_flag is True
    assert merged[0]["position"] == "PG"
    assert merged[-1]["dk_draftables_verified"] is False

    classic_res = dk_opt.optimize_dk_nba_classic_portfolio(
        pool_rows,
        n_lineups=1,
        n_worlds=200,
        n_field_lineups=20,
        dk_draftables_payload={"dk_draftables_verified": True, "players": classic_players},
    )
    picked_names = set(classic_res["lineups"][0]["players"])
    assert "Unverified Leak" not in picked_names
    assert len(picked_names) == 8

    # Verify build_nba_dk_dfs_verification_receipt skips 188 and fetches 70 (classic) & 81 (showdown)
    monkeypatch.setattr(dk_opt, "fetch_dk_nba_contests", lambda use_cache=False: parsed_lobby)
    monkeypatch.setattr(dk_opt, "fetch_espn_scoreboard", lambda use_cache=False: {"events": []})
    monkeypatch.setattr(dk_opt, "fetch_dk_nba_draftables", _fake_fetch_dk_draftables)
    monkeypatch.setattr(dk_opt, "_build_slate_pool_from_lake", lambda *a, **kw: pool_rows[:12])
    receipt = dk_opt.build_nba_dk_dfs_verification_receipt(
        output_path=tmp_path / "receipt.json", use_cache=False, n_worlds=200
    )
    assert 9901 not in fetched_ids
    assert 9902 in fetched_ids
    assert 9903 in fetched_ids
    assert receipt["classic_portfolio_summary"]["dk_draftables_verified"] is True


def test_wave6_pinnacle_487_cup_filtering_dedupe_names_and_game_line_weight() -> None:
    assert p487.CLOSING_WINDOW_MAX_MINUTES == pytest.approx(45.0)
    assert p487.classify_prop_priority("Player Props", "Tyrese Maxey Total Pts & Rebs & Asts") == ("PRA", 2)
    assert p487._extract_player_name_from_desc("Tyrese Maxey Total Threes Made") == "tyrese maxey"
    assert live_feeds.normalize_player_name("Nikola Jokic (DEN)") == "nikola jokic"
    assert p487._extract_player_name_from_desc("Nikola Jokic (DEN)") == "nikola jokic"

    now = datetime(2026, 12, 4, 23, 20, tzinfo=timezone.utc)
    tip_t40 = (now + timedelta(minutes=40)).strftime("%Y-%m-%dT%H:%M:%SZ")
    in_win, mins = p487.is_within_closing_window(tip_t40, now_utc=now)
    assert in_win is True
    assert mins == pytest.approx(40.0)

    # parse_pinnacle_nba_payload must filter period!=0, Odd/Even, Player Specials, missing points
    raw_arcadia = {
        "matchups": [
            {
                "id": 1001,
                "parentId": None,
                "type": "matchup",
                "startTime": tip_t40,
                "participants": [
                    {"id": 1, "name": "Philadelphia 76ers", "alignment": "away"},
                    {"id": 2, "name": "Atlanta Hawks", "alignment": "home"},
                ],
            },
            {
                "id": 1002,
                "parentId": 1001,
                "type": "special",
                "startTime": tip_t40,
                "special": {"category": "Player Props", "description": "Tyrese Maxey Total Threes Made"},
                "participants": [{"id": 10, "name": "Over"}, {"id": 11, "name": "Under"}],
            },
            {
                "id": 1003,
                "parentId": 1001,
                "type": "special",
                "startTime": tip_t40,
                "special": {"category": "Player Props", "description": "Tyrese Maxey Total Points Odd/Even"},
                "participants": [{"id": 12, "name": "Odd"}, {"id": 13, "name": "Even"}],
            },
            {
                "id": 1004,
                "parentId": 1001,
                "type": "special",
                "startTime": tip_t40,
                "special": {"category": "Team Props", "description": "Hawks Team Total Points"},
                "participants": [{"id": 14, "name": "Over"}, {"id": 15, "name": "Under"}],
            },
        ],
        "markets": [
            # Full game moneyline (keep)
            {
                "matchupId": 1001,
                "type": "moneyline",
                "period": 0,
                "isAlternate": False,
                "cutoffAt": tip_t40,
                "prices": [{"participantId": 1, "price": 120}, {"participantId": 2, "price": -140}],
            },
            # 1Q spread (skip)
            {
                "matchupId": 1001,
                "type": "spread",
                "period": 1,
                "isAlternate": False,
                "cutoffAt": tip_t40,
                "prices": [
                    {"participantId": 1, "points": 1.5, "price": -110},
                    {"participantId": 2, "points": -1.5, "price": -110},
                ],
            },
            # Valid player total prop (keep)
            {
                "matchupId": 1002,
                "type": "total",
                "period": 0,
                "isAlternate": False,
                "cutoffAt": tip_t40,
                "prices": [
                    {"participantId": 10, "points": 3.5, "price": -115},
                    {"participantId": 11, "points": 3.5, "price": -115},
                ],
            },
            # 1Q player prop (skip)
            {
                "matchupId": 1002,
                "type": "total",
                "period": 1,
                "isAlternate": False,
                "cutoffAt": tip_t40,
                "prices": [
                    {"participantId": 10, "points": 1.5, "price": -110},
                    {"participantId": 11, "points": 1.5, "price": -110},
                ],
            },
            # Odd/Even no-points moneyline special (skip)
            {
                "matchupId": 1003,
                "type": "moneyline",
                "period": 0,
                "isAlternate": False,
                "cutoffAt": tip_t40,
                "prices": [{"participantId": 12, "price": -105}, {"participantId": 13, "price": -115}],
            },
            # Team Props (skip)
            {
                "matchupId": 1004,
                "type": "total",
                "period": 0,
                "isAlternate": False,
                "cutoffAt": tip_t40,
                "prices": [
                    {"participantId": 14, "points": 114.5, "price": -110},
                    {"participantId": 15, "points": 114.5, "price": -110},
                ],
            },
        ],
    }
    parsed_pin = live_feeds.parse_pinnacle_nba_payload(
        raw_arcadia["matchups"], raw_arcadia["markets"]
    )
    assert len(parsed_pin["markets"]) == 1
    assert parsed_pin["markets"][0]["period"] == 0
    assert len(parsed_pin["player_props"]) == 1
    assert parsed_pin["player_props"][0]["description"] == "Tyrese Maxey Total Threes Made"

    cap = p487.extract_two_sided_pinnacle_487_closing_quotes(
        parsed_pin, now_utc=now, lake_index=dist.CausalNbaLakeIndex()
    )
    assert len(cap["game_lines"]) == 1
    assert len(cap["player_props"]) == 1

    # Dedupe key and Neon snap_id must NOT include line:.3f so line moves overwrite same snapshot
    q1 = dict(cap["player_props"][0], points_a=3.5)
    q2 = dict(cap["player_props"][0], points_a=4.5)
    assert p487._snapshot_dedupe_key(q1) == p487._snapshot_dedupe_key(q2)
    t1 = p487._row_to_neon_snapshot_tuple(q1, now)
    t2 = p487._row_to_neon_snapshot_tuple(q2, now + timedelta(minutes=10))
    assert t1[0] == t2[0]
    assert t1[9] == 3.5 and t2[9] == 4.5

    # Game-line weight must remain non-zero causal orthogonal (weight = 0.10) when cols == []
    class _FakeIdx(dist.CausalNbaLakeIndex):
        def get_orthogonal_features(self, row: Any) -> Dict[str, float]:
            return {
                "elo_delta": 0.65,
                "net_rating_delta": 0.40,
                "rest_days_delta": 0.25,
                "b2b_delta": 0.0,
                "fatigue_3in4_delta": 0.0,
                "spatial_net_delta": 0.20,
                "ref_foul_prior": 0.0,
                "pace_feature": 0.10,
                "ref_pace_prior": 0.0,
                "total_sign": 1.0,
            }

    health_stub = {
        "promotion_gate": {"mean_selected_weight_ml": 0.10},
        "fitted_ridge_params": {
            "moneyline": {"cols": [], "beta": [], "mu": [], "sd": [], "weight": 0.0, "temperature": 1.0}
        },
    }
    ml_scored = dist.score_pinnacle_487_quote_causal_prob(
        {
            "market_group": "game_line",
            "market_type": "moneyline",
            "stat_family": "MONEYLINE",
            "away_team": "PHI",
            "home_team": "ATL",
            "side_a": "away",
            "fair_prob_a": 0.454545,
            "tipoff_utc": tip_t40,
        },
        lake_index=_FakeIdx(),
        model_health=health_stub,
    )
    assert ml_scored["weight"] == pytest.approx(0.10)
    assert ml_scored["p_model"] != pytest.approx(0.454545, abs=1e-4)
