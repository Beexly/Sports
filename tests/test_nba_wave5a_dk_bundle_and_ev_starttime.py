#!/usr/bin/env python3
"""
Tests for NBA Wave 5A-2 fixes:
1. DK Draftables double-parse prevention + dedicated Showdown draftGroupId.
2. Bounded nba_active_slate_bundle.json (< 2 MB), --no-cache refresh, and L10 logs.
3. Workflow runs export_nba_player_l10_logs.py before publish_nba_slate_to_neon.py.
4. EV pick'em scanner emits ISO start_time on every edge row.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any, Dict, List

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import intelligence.nba.dfs.nba_dk_classic_and_showdown_optimizer as dk_opt
import scripts.ops.gse_ev_pickem_scanner as ev_scanner
import scripts.ops.publish_nba_slate_to_neon as pub_neon


def _make_classic_pool() -> List[Dict[str, Any]]:
    specs = [
        ("Jalen Brunson", "NYK", "g1", "PG", 8500, 44.0),
        ("Mikal Bridges", "NYK", "g1", "SG/SF", 6400, 33.0),
        ("Karl-Anthony Towns", "NYK", "g1", "C/PF", 8800, 46.0),
        ("Josh Hart", "NYK", "g1", "SG/SF", 5800, 31.0),
        ("Miles McBride", "NYK", "g1", "PG/SG", 4200, 22.0),
        ("Mitchell Robinson", "NYK", "g1", "C", 4000, 20.0),
        ("Derrick White", "BOS", "g2", "PG/SG", 7000, 36.0),
        ("Jayson Tatum", "BOS", "g2", "SF/PF", 9200, 49.0),
        ("Jaylen Brown", "BOS", "g2", "SG/SF", 7800, 41.0),
        ("Luke Kornet", "BOS", "g2", "C", 4100, 20.5),
        ("Payton Pritchard", "BOS", "g2", "PG", 4800, 25.0),
        ("Sam Hauser", "BOS", "g2", "SF/PF", 3900, 19.0),
        ("Nikola Jokic", "DEN", "g3", "C", 10400, 58.0),
        ("Jamal Murray", "DEN", "g3", "PG", 7200, 38.0),
        ("Aaron Gordon", "DEN", "g3", "PF", 5600, 30.0),
        ("Christian Braun", "DEN", "g3", "SG/SF", 4400, 23.0),
        ("Peyton Watson", "DEN", "g3", "SF/PF", 4000, 20.0),
    ]
    pool: List[Dict[str, Any]] = []
    for idx, (name, team, gid, pos, sal, proj) in enumerate(specs, start=1):
        pool.append(
            {
                "player_id": f"p{idx}",
                "player": name,
                "position": pos,
                "team": team,
                "game_id": gid,
                "eligible_positions": pos,
                "primary_position": pos.split("/")[0],
                "salary": sal,
                "cpt_salary": int(round(sal * 1.5)),
                "raw_projection": proj,
                "projection": proj,
                "std": 7.5,
                "games_played": 20,
                "expected_minutes": 32.0,
                "status": "ACTIVE",
            }
        )
    return pool


def test_dk_draftables_never_double_parsed_in_classic_and_showdown() -> None:
    pool = _make_classic_pool()
    raw_draftables = {
        "draftables": [
            {
                "playerDkId": idx,
                "draftableId": 1000 + idx,
                "displayName": p["player"],
                "teamAbbreviation": p["team"],
                "position": p["primary_position"],
                "salary": p["salary"] + 100,
                "status": "None",
            }
            for idx, p in enumerate(pool, start=1)
        ]
    }
    already_parsed = dk_opt.parse_dk_nba_draftables(raw_draftables, draft_group_id=99901, mode="classic")
    assert already_parsed["dk_draftables_verified"] is True

    classic_res = dk_opt.optimize_dk_nba_classic_portfolio(
        pool,
        n_lineups=2,
        n_worlds=200,
        n_field_lineups=20,
        apply_tweedie_shrinkage=False,
        dk_draftables_payload=already_parsed,
    )
    assert classic_res["dk_draftables_verified"] is True
    assert classic_res["constraints_verified"]["dk_draftables_verified"] is True

    sd_pool = [p for p in pool if p["game_id"] == "g1"]
    # Add opposing team players to g1 for valid Showdown pool
    for extra_idx, (name, pos, sal, proj) in enumerate(
        [
            ("Tyrese Maxey", "PG", 9100, 44.0),
            ("Paul George", "SF/PF", 8000, 38.0),
            ("Joel Embiid", "C", 10500, 52.0),
        ],
        start=100,
    ):
        sd_pool.append(
            {
                "player_id": f"p{extra_idx}",
                "player": name,
                "position": pos,
                "team": "PHI",
                "game_id": "g1",
                "eligible_positions": pos,
                "primary_position": pos.split("/")[0],
                "salary": sal,
                "cpt_salary": int(round(sal * 1.5)),
                "raw_projection": proj,
                "projection": proj,
                "std": 7.5,
                "games_played": 20,
                "expected_minutes": 32.0,
                "status": "ACTIVE",
            }
        )
    sd_raw = {
        "draftables": [
            {
                "playerDkId": idx,
                "draftableId": 2000 + idx,
                "displayName": p["player"],
                "teamAbbreviation": p["team"],
                "position": p["primary_position"],
                "salary": p["salary"],
                "status": "None",
            }
            for idx, p in enumerate(sd_pool, start=1)
        ]
    }
    sd_parsed = dk_opt.parse_dk_nba_draftables(sd_raw, draft_group_id=99902, mode="showdown")
    assert sd_parsed["dk_draftables_verified"] is True

    sd_res = dk_opt.optimize_dk_nba_showdown_portfolio(
        sd_pool,
        n_lineups=2,
        n_worlds=200,
        n_field_lineups=20,
        apply_tweedie_shrinkage=False,
        dk_draftables_payload=sd_parsed,
    )
    assert sd_res["dk_draftables_verified"] is True
    assert sd_res["constraints_verified"]["dk_draftables_verified"] is True


def test_receipt_builder_fetches_dedicated_showdown_dg_without_double_parse(
    monkeypatch: Any,
    tmp_path: Path,
) -> None:
    pool = _make_classic_pool()
    # Add opposing team to g1 so Showdown has >= 2 teams
    for extra_idx, (name, pos, sal, proj) in enumerate(
        [
            ("Tyrese Maxey", "PG", 9100, 44.0),
            ("Paul George", "SF/PF", 8000, 38.0),
            ("Joel Embiid", "C", 10500, 52.0),
        ],
        start=50,
    ):
        pool.append(
            {
                "player_id": f"p{extra_idx}",
                "player": name,
                "position": pos,
                "team": "PHI",
                "game_id": "g1",
                "eligible_positions": pos,
                "primary_position": pos.split("/")[0],
                "salary": sal,
                "cpt_salary": int(round(sal * 1.5)),
                "raw_projection": proj,
                "projection": proj,
                "std": 7.5,
                "games_played": 20,
                "expected_minutes": 32.0,
                "status": "ACTIVE",
            }
        )

    fetch_calls: List[tuple[int, str]] = []

    def fake_fetch_contests(*, use_cache: bool = True) -> Dict[str, Any]:
        return {
            "source": "draftkings_nba_lobby",
            "fetched_at_utc": "2026-12-04T15:00:00Z",
            "contests_count": 2,
            "draft_groups_count": 2,
            "draft_groups": [
                {"draft_group_id": 11101, "game_count": 4},
                {"draft_group_id": 22202, "game_count": 1},
            ],
            "contests": [],
        }

    def fake_fetch_draftables(dg_id: int, *, mode: str = "classic", timeout: int = 12) -> Dict[str, Any]:
        fetch_calls.append((dg_id, mode))
        return {
            "source": "draftkings_draftables",
            "draft_group_id": dg_id,
            "mode": mode,
            "dk_draftables_verified": True,
            "players_count": len(pool),
            "players": [
                {
                    "player": p["player"],
                    "norm_name": p["player"].lower(),
                    "team": p["team"],
                    "salary": p["salary"],
                    "cpt_salary": p["cpt_salary"],
                    "draftable_id": 3000 + i,
                    "dk_draftables_verified": True,
                }
                for i, p in enumerate(pool, start=1)
            ],
        }

    monkeypatch.setattr(dk_opt, "fetch_dk_nba_contests", fake_fetch_contests)
    monkeypatch.setattr(dk_opt, "fetch_espn_scoreboard", lambda use_cache=True: {"events": []})
    monkeypatch.setattr(dk_opt, "_build_slate_pool_from_lake", lambda events, hb, s0: pool)
    monkeypatch.setattr(dk_opt, "fetch_dk_nba_draftables", fake_fetch_draftables)

    receipt_path = tmp_path / "receipt.json"
    receipt = dk_opt.build_nba_dk_dfs_verification_receipt(
        output_path=receipt_path,
        use_cache=False,
        n_worlds=200,
    )

    assert (11101, "classic") in fetch_calls
    assert (22202, "showdown") in fetch_calls
    assert receipt["dk_draftables_verified"] is True
    assert receipt["classic_portfolio_summary"]["dk_draftables_verified"] is True
    assert receipt["showdown_portfolio_summary"]["dk_draftables_verified"] is True


def test_publish_slate_passes_no_cache_and_writes_bounded_bundle_with_l10(
    monkeypatch: Any,
    tmp_path: Path,
) -> None:
    captured_wf_args: List[List[str]] = []
    captured_dfs_argv: List[List[str]] = []

    def fake_wf_main(argv: Any = None) -> int:
        captured_wf_args.append(list(argv or []))
        return 0

    def fake_dfs_main() -> int:
        captured_dfs_argv.append(list(sys.argv))
        return 0

    monkeypatch.setitem(
        sys.modules,
        "scripts.ops.nba_connected_game_workflow",
        type("M", (), {"main": staticmethod(fake_wf_main)})(),
    )
    monkeypatch.setattr(dk_opt, "main", fake_dfs_main)
    pub_neon._run_local_refresh("2026-12-04")
    assert captured_wf_args == [["--no-cache", "--date", "2026-12-04"]]
    assert len(captured_dfs_argv) == 1
    assert "--no-cache" in captured_dfs_argv[0]

    # Test bounded bundle (< 2 MB) + L10 logs inclusion
    big_l10_players = {
        f"player_{i}": {
            "name": f"Player {i}",
            "team": "BOS" if i < 5 else "ZZZ",
            "games": [
                {"game_date": "2026-12-01", "opponent": "NYK", "PTS": 20, "REB": 5, "AST": 4}
                for _ in range(10)
            ],
        }
        for i in range(600)
    }
    dossiers = [
        {
            "game_id": "g1",
            "away_team": "NYK",
            "home_team": "BOS",
            "stage1_26_layer_context": {"l03_efficiency": {"home_drtg_adj": 107.2, "away_drtg_adj": 110.7}},
            "stage5_pinnacle_487": {"evaluations": [{"player_name": "Player 0"}]},
            "stage2_simulation": {"blob": "x" * 20000},
        }
    ]
    bundle, raw_bytes = pub_neon.build_bounded_active_slate_bundle(
        packet_id="nba_daily_2026-12-04_v1",
        slate_date="2026-12-04",
        sha256_receipt="abc123",
        stage0_sha256="def456",
        summary={"slate_date": "2026-12-04", "games": []},
        dossiers=dossiers,
        stage0={"slate_date": "2026-12-04", "team_allowlists": {"BOS": ["Player 0"]}},
        l10_logs={"players": big_l10_players},
        dk_dfs={"dk_draftables_verified": True},
        league_team_drtg={"BOS": 107.23, "NYK": 110.67},
        max_bytes=150_000,
    )
    assert len(raw_bytes) <= 150_000
    assert len(raw_bytes) < 2_000_000
    assert isinstance(bundle.get("l10_logs"), dict)
    assert "player_0" in bundle["l10_logs"]["players"]
    assert "league_team_drtg" in bundle

    wf_yaml = (REPO_ROOT / ".github" / "workflows" / "nba-daily-slate-refresh.yml").read_text(
        encoding="utf-8"
    )
    l10_pos = wf_yaml.find("scripts/data/export_nba_player_l10_logs.py")
    pub_pos = wf_yaml.find("scripts/ops/publish_nba_slate_to_neon.py --refresh-local")
    assert l10_pos != -1 and pub_pos != -1 and l10_pos < pub_pos


def test_ev_scanner_emits_iso_start_time_on_every_edge_row() -> None:
    now = datetime(2026, 12, 4, 18, 0, 0, tzinfo=timezone.utc)
    updated_iso = "2026-12-04T17:58:00Z"
    future_start_1 = "2026-12-04T23:30:00+00:00"
    future_start_2 = "2026-12-05T00:00:00Z"

    pp_rows = [
        {
            "sport": "NBA",
            "book": "PrizePicks",
            "player_name": "Jalen Brunson",
            "player_key": "jalen brunson",
            "team": "NYK",
            "stat_display": "Points",
            "stat_key": "pts",
            "line": 24.5,
            "updated_at": updated_iso,
            "start_time": future_start_1,
        },
        {
            "sport": "NBA",
            "book": "PrizePicks",
            "player_name": "Derrick White",
            "player_key": "derrick white",
            "team": "BOS",
            "stat_display": "Points",
            "stat_key": "pts",
            "line": 15.5,
            "updated_at": updated_iso,
            "start_time": future_start_2,
        },
    ]
    ud_rows = [
        {
            "sport": "NBA",
            "book": "Underdog",
            "player_name": "Derrick White",
            "player_key": "derrick white",
            "team": "BOS",
            "stat_display": "Points",
            "stat_key": "pts",
            "line": 18.5,
            "updated_at": updated_iso,
            "start_time": future_start_2,
        },
    ]
    sharp_index = {
        ("NBA", "jalen brunson", "pts"): {
            "sport": "NBA",
            "player_name": "Jalen Brunson",
            "player_key": "jalen brunson",
            "stat_key": "pts",
            "line": 27.5,
            "fair_over_prob": 0.56,
            "fair_under_prob": 0.44,
            "over_american": -125,
            "under_american": 100,
            "matchup_id": 777,
            "updated_at": updated_iso,
            "start_time": future_start_1,
        }
    }

    board = ev_scanner.build_ev_opportunities(
        pp_rows,
        ud_rows,
        pinnacle_lookup=sharp_index,
        now=now,
        min_ev_5flex_pct=3.0,
        sharp_only=False,
    )
    assert len(board["edges"]) >= 2
    for edge in board["edges"]:
        assert isinstance(edge.get("start_time"), str)
        assert edge["start_time"].endswith("Z")
        parsed = datetime.fromisoformat(edge["start_time"].replace("Z", "+00:00"))
        assert parsed > now
