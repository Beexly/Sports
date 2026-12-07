"""Invariant tests for Week 13 Sunday/SNF/MNF All-Hands 5-Stage pipeline artifacts."""

from __future__ import annotations

import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS_DIR = REPO_ROOT / "scripts" / "ops"
for _p in (str(_OPS_DIR), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import run_week13_gameday_all_hands_5stage as runner  # noqa: E402
from intelligence.guardrails.empirical_football_reality_gate import (  # noqa: E402
    EmpiricalRealityGateError,
    check_data_freshness,
    check_stage5_banned_market_and_pinnacle_benchmark,
    reject_naive_combo_median_sum,
    run_empirical_football_reality_gate,
)

ENGINE_DIR = REPO_ROOT / "data" / "engine"
PUBLISHED_DIR = REPO_ROOT / "data" / "published"
ENGINE_DOSSIER_PATH = ENGINE_DIR / "week13_sunday_snf_mnf_5stage_jev_2026_12_06.json"
SNIPER_CARD_PATH = ENGINE_DIR / "week13_sunday_calibrated_sniper_card_2026_12_06.json"
MERKLE_COMMIT_PATH = ENGINE_DIR / "week13_sunday_merkle_commitment_2026_12_06.json"
ACTIVE_CARD_PATH = PUBLISHED_DIR / "active_sniper_card.json"
MANIFEST_PATH = PUBLISHED_DIR / "active_member_delivery_manifest.json"
SEALED_SLATE_PATH = REPO_ROOT / "apps" / "web" / "lib" / "slate" / "current-sealed-slate.json"
WRITEUPS_TS_PATH = REPO_ROOT / "apps" / "web" / "lib" / "writeups" / "week13-sunday-writeups.ts"
DK_POOL_PATH = REPO_ROOT / "apps" / "web" / "lib" / "fantasy" / "active-dk-nfl-pool.json"


def _norm_player(raw: str) -> str:
    s = re.sub(r"\s*\([^)]*\)", " ", str(raw or "").lower())
    s = re.sub(r"\b([a-z])\.([a-z])\.?", r"\1\2", s).replace("-", " ").replace("_", " ")
    s = re.sub(r"['.,]", "", s)
    s = re.sub(r"\b(?:jr|sr|ii|iii|iv|v)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def test_engine_dossier_all_13_games_five_stage_invariants() -> None:
    """Every Week 13 game satisfies books-last, JEV, 10k Sinkhorn, and conservation invariants."""
    raw = ENGINE_DOSSIER_PATH.read_text(encoding="utf-8")
    assert all(ord(c) < 128 for c in raw)
    doc = json.loads(raw)
    assert doc["week"] == 13
    assert doc["upcoming_games_count"] == 13
    games = doc["games"]
    assert len(games) == 13

    for g in games:
        s2 = g["stage2_situational"]
        assert s2["bookmaker_features_count"] == 0
        assert abs(float(s2["cognitive_router"]["clamped_log_odds_delta"])) <= 0.35

        s3a = g["stage3a_jev"]
        assert int(s3a["jev_snaps"]) >= 60

        s3b = g["stage3b_sinkhorn_10k"]
        assert int(s3b["n_worlds"]) == 10000
        assert s3b["jev_state_tensor_active"] is True

        s4 = g["stage4_conformal_and_conservation"]
        for side_key in ("away_conservation", "home_conservation"):
            audit = s4[side_key]
            pass_gap = abs(
                float(audit["team_pass_yds_mean"]) - float(audit["conserved_rec_yds_sum"])
            )
            rush_gap = abs(
                float(audit["team_rush_yds_mean"]) - float(audit["conserved_rush_yds_sum"])
            )
            assert pass_gap <= 0.5
            assert rush_gap <= 0.5

        s5 = g["stage5_dk_360"]
        assert int(s5["two_sided_markets_scanned"]) > 50


def test_sniper_card_merkle_and_anti_leakage_invariants() -> None:
    """Sniper card enforces <=1/game, Merkle parity, no Out/Tee Higgins, and no public leaks."""
    card_raw = SNIPER_CARD_PATH.read_text(encoding="utf-8")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    merkle = json.loads(MERKLE_COMMIT_PATH.read_text(encoding="utf-8"))
    active = json.loads(ACTIVE_CARD_PATH.read_text(encoding="utf-8"))
    slate_raw = SEALED_SLATE_PATH.read_text(encoding="utf-8")
    writeups_raw = WRITEUPS_TS_PATH.read_text(encoding="utf-8")

    for txt in (card_raw, slate_raw, writeups_raw):
        assert all(ord(c) < 128 for c in txt)

    card = json.loads(card_raw)
    plays = card["sniper_card"]
    assert 1 <= len(plays) <= 8
    assert len({p["gameId"] for p in plays}) == len(plays)

    assert manifest["expected_merkle_root"] == merkle["merkle_root"]
    assert manifest["committed_pick_ids"] == [p["pickId"] for p in plays]
    assert active["status"] == "ACTIVE"
    assert active["unlocked"] is True
    assert len(active["plays"]) == len(plays)

    assert "%" not in card_raw
    assert not re.search(r"tee\s+higgins", card_raw, re.IGNORECASE)

    dossier = json.loads(ENGINE_DOSSIER_PATH.read_text(encoding="utf-8"))
    out_players_all: set[str] = set()
    for g in dossier["games"]:
        for tm_outs in (g["stage1_context"].get("out_players_lower") or {}).values():
            out_players_all.update(_norm_player(n) for n in tm_outs)

    for p in plays:
        m_conf = re.fullmatch(r"(\d{2})/100", p["confidence"])
        assert m_conf is not None
        assert 50 <= int(m_conf.group(1)) <= 78
        sel_norm = _norm_player(p["selection"])
        assert not any(out_n and out_n in sel_norm for out_n in out_players_all)
        assert p["selection"] not in slate_raw
        assert p["selection"] not in writeups_raw

    slate = json.loads(slate_raw)
    assert slate["week"] == 13
    assert slate["counts"]["publish"] == 0
    for item in slate["main"] + slate["passes"] + (slate.get("watch") or {}).get("one_q", []):
        assert item["publishAllowed"] is False


def test_dk_pool_strictly_zeroes_out_players() -> None:
    """Out/IR/Doubtful rows in active-dk-nfl-pool.json have 0.0 projections and pure ASCII."""
    raw = DK_POOL_PATH.read_text(encoding="utf-8")
    assert all(ord(c) < 128 for c in raw)
    pool = json.loads(raw)
    assert len(pool["players"]) >= 700
    for pl in pool["players"]:
        if str(pl.get("status") or "").upper() in {"O", "IR", "D"}:
            assert float(pl.get("proj") or 0.0) == 0.0


def test_scoreboard_only_empty_overlay_does_not_bump_week_and_fails_r1(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Scoreboard events without parsed player boxscores must not bump overlay_max_wk."""

    def _fake_fetch(url: str, timeout: float = 15.0) -> dict[str, Any]:
        if "scoreboard?" in url:
            return {
                "events": [
                    {
                        "id": "401873999",
                        "status": {"type": {"completed": True, "state": "post"}},
                    }
                ]
            }
        if "summary?event=" in url:
            return {"boxscore": {"players": []}}
        raise AssertionError(f"Unexpected URL: {url}")

    monkeypatch.setattr(runner, "_fetch_no_proxy_json", _fake_fetch)
    logs: dict[tuple[str, str], dict[str, Any]] = {}
    overlay_max_wk, overlaid_rows = runner._overlay_live_espn_recent_gamelogs(
        logs,
        {},
        current_week=13,
        max_parquet_week=10,
    )
    assert overlay_max_wk == 10
    assert overlaid_rows == 0

    with pytest.raises(EmpiricalRealityGateError, match="R1_EMPTY_ESPN_PLAYER_OVERLAY"):
        check_data_freshness(
            10,
            13,
            has_live_espn_overlay=overlay_max_wk > 10,
            max_overlay_week=overlay_max_wk,
            overlay_player_rows=overlaid_rows,
        )

    with pytest.raises(EmpiricalRealityGateError, match="R1_EMPTY_ESPN_PLAYER_OVERLAY"):
        run_empirical_football_reality_gate(
            max_parquet_week=10,
            current_week=13,
            has_live_espn_overlay=overlay_max_wk > 10,
            max_overlay_week=overlay_max_wk,
            overlay_player_rows=overlaid_rows,
            strict=True,
        )


def test_espn_boxscore_overlay_updates_recent_stats_and_preserves_season(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Live ESPN W11/W12 boxscore overlay updates recent L2/L4 stats without overwriting season."""

    def _make_montgomery_summary(
        *, carries: str, rush_yds: str, rec: str, rec_yds: str, tgts: str
    ) -> dict[str, Any]:
        return {
            "boxscore": {
                "players": [
                    {
                        "team": {"abbreviation": "HOU"},
                        "statistics": [
                            {
                                "name": "rushing",
                                "labels": ["CAR", "YDS", "AVG", "TD", "LONG"],
                                "athletes": [
                                    {
                                        "athlete": {"displayName": "David Montgomery"},
                                        "stats": [carries, rush_yds, "4.0", "0", "15"],
                                    }
                                ],
                            },
                            {
                                "name": "receiving",
                                "labels": ["REC", "YDS", "AVG", "TD", "LONG", "TGTS"],
                                "athletes": [
                                    {
                                        "athlete": {"displayName": "David Montgomery"},
                                        "stats": [rec, rec_yds, "6.0", "0", "12", tgts],
                                    }
                                ],
                            },
                        ],
                    }
                ]
            }
        }

    def _fake_fetch(url: str, timeout: float = 15.0) -> dict[str, Any]:
        if "week=11" in url:
            return {
                "events": [
                    {"id": "ev11", "status": {"type": {"completed": True, "state": "post"}}}
                ]
            }
        if "week=12" in url:
            return {
                "events": [
                    {"id": "ev12", "status": {"type": {"completed": True, "state": "post"}}}
                ]
            }
        if "event=ev11" in url:
            return _make_montgomery_summary(
                carries="26", rush_yds="107", rec="3", rec_yds="17", tgts="4"
            )
        if "event=ev12" in url:
            return _make_montgomery_summary(
                carries="13", rush_yds="35", rec="2", rec_yds="14", tgts="3"
            )
        raise AssertionError(f"Unexpected URL: {url}")

    monkeypatch.setattr(runner, "_fetch_no_proxy_json", _fake_fetch)
    logs: dict[tuple[str, str], dict[str, Any]] = {
        ("david montgomery", "HOU"): {
            "gp": 5,
            "rush_yds": 27.6,
            "recent_rush_yds": 27.6,
            "season_rush_yds": 27.6,
            "carries": 10.4,
            "recent_carries": 10.4,
            "season_carries": 10.4,
            "l2_carries": 0.0,
            "l2_carries_list": [0.0, 0.0],
            "rec_yds": 13.4,
            "recent_rec_yds": 13.4,
            "season_rec_yds": 13.4,
            "receptions": 1.4,
            "recent_receptions": 1.4,
            "season_receptions": 1.4,
            "targets": 1.4,
            "recent_targets": 1.4,
            "season_targets": 1.4,
        }
    }

    overlay_max_wk, overlaid_rows = runner._overlay_live_espn_recent_gamelogs(
        logs,
        {},
        current_week=13,
        max_parquet_week=10,
    )
    assert overlay_max_wk == 12
    assert overlaid_rows == 2

    entry = logs[("david montgomery", "HOU")]
    assert entry["l2_rec_yds"] == pytest.approx(15.5)
    assert entry["l2_targets"] == pytest.approx(3.5)
    assert entry["recent_rec_yds"] == pytest.approx(15.5)
    assert entry["recent_targets"] == pytest.approx(3.5)
    assert entry["recent_rush_yds"] == pytest.approx(71.0)
    assert entry["l2_carries"] == pytest.approx(19.5)
    assert entry["l2_carries_list"] == [26.0, 13.0]
    assert entry["season_rec_yds"] == pytest.approx(13.4)
    assert entry["season_rush_yds"] == pytest.approx(27.6)

    # Verify 80% completion threshold: 7/10 parsed events in W12 must NOT bump overlay_max_wk to 12.
    def _fake_partial(url: str, timeout: float = 15.0) -> dict[str, Any]:
        if "week=11" in url:
            return {
                "events": [
                    {"id": "ev11", "status": {"type": {"completed": True, "state": "post"}}}
                ]
            }
        if "week=12" in url:
            return {
                "events": [
                    {"id": f"ev12_{i}", "status": {"type": {"completed": True, "state": "post"}}}
                    for i in range(10)
                ]
            }
        if "event=ev11" in url:
            return _make_montgomery_summary(
                carries="26", rush_yds="107", rec="3", rec_yds="17", tgts="4"
            )
        if "event=ev12_" in url:
            idx = int(url.rsplit("_", 1)[1])
            if idx < 7:
                return _make_montgomery_summary(
                    carries="13", rush_yds="35", rec="2", rec_yds="14", tgts="3"
                )
            return {"boxscore": {"players": []}}
        raise AssertionError(f"Unexpected URL: {url}")

    monkeypatch.setattr(runner, "_fetch_no_proxy_json", _fake_partial)
    wk_partial, rows_partial = runner._overlay_live_espn_recent_gamelogs(
        {},
        {},
        current_week=13,
        max_parquet_week=10,
    )
    assert wk_partial == 11
    assert rows_partial > 0


def test_stage5_rejects_banned_markets_divergence_ci_combo_and_enforces_one_per_game(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Enforce AGENTS.md Stage-5 bans, Pinnacle benchmark, CI floor, combo rule, and <=1/game."""
    # Direct guardrail contract checks
    for mkt in (
        "1Q_SPREAD",
        "1Q_TOTAL",
        "1Q_MONEYLINE",
        "1Q_TEAM_TOTAL",
        "Pass Attempts",
        "Passing Yards",
        "Field Goals Made",
        "FG Made",
    ):
        ok, _ = check_stage5_banned_market_and_pinnacle_benchmark(
            market=mkt,
            side="OVER",
            edge=0.06,
            p_low_90=0.55,
            market_breakeven=0.5238,
            american_odds=-110,
        )
        assert ok is False

    ok_uncat, _ = check_stage5_banned_market_and_pinnacle_benchmark(
        market="TOTAL",
        side="UNDER",
        edge=0.06,
        p_low_90=0.55,
        market_breakeven=0.5238,
        american_odds=-110,
        has_weather_or_injury_catalyst=False,
    )
    assert ok_uncat is False

    ok_div, reason_div = check_stage5_banned_market_and_pinnacle_benchmark(
        market="SPREAD",
        side="BUF -2.5",
        edge=0.135,
        p_low_90=0.60,
        market_breakeven=0.5238,
        american_odds=-110,
    )
    assert ok_div is False
    assert reason_div == "PASS_MODEL_DIVERGENCE_AUDIT"

    ok_ci, _ = check_stage5_banned_market_and_pinnacle_benchmark(
        market="SPREAD",
        side="BUF -2.5",
        edge=0.05,
        p_low_90=0.530,
        market_breakeven=0.5238,
        american_odds=-110,
    )
    assert ok_ci is False

    ok_pin, _ = check_stage5_banned_market_and_pinnacle_benchmark(
        market="SPREAD",
        side="BUF -4.5",
        edge=0.06,
        p_low_90=0.55,
        market_breakeven=0.5238,
        american_odds=-110,
        book_line=-4.5,
        pinnacle_line=-3.5,
    )
    assert ok_pin is False

    ok_combo, reason_combo = reject_naive_combo_median_sum(
        market="Passing + Rushing Yards",
        benchmark_source="pinnacle_summed_medians",
    )
    assert ok_combo is False
    assert reason_combo == "R11_NAIVE_COMBO_MEDIAN_SUM_FORBIDDEN"

    # End-to-end _evaluate_stage5_dk_360_game check across all banned & valid markets
    n_worlds = 400
    ew = np.full(n_worlds, 1.0 / n_worlds, dtype=np.float64)
    # 69.0% worlds favor BUF cover/win (within R8 <=0.20 core cap) and UNDER full-game total
    mc_vecs = {
        "away_score": np.concatenate([np.full(276, 24.0), np.full(124, 14.0)]),
        "home_score": np.concatenate([np.full(276, 13.0), np.full(124, 24.0)]),
        "total_pts_out": np.concatenate([np.full(276, 37.0), np.full(124, 51.0)]),
        "away_1h_score": np.concatenate([np.full(276, 14.0), np.full(124, 7.0)]),
        "home_1h_score": np.concatenate([np.full(276, 7.0), np.full(124, 10.0)]),
        "away_1q_score": np.concatenate([np.full(276, 7.0), np.full(124, 0.0)]),
        "home_1q_score": np.concatenate([np.full(276, 3.0), np.full(124, 0.0)]),
    }
    hi_hi = np.concatenate([np.full(292, 300.0), np.full(108, 210.0)])
    rush_hi = np.concatenate([np.full(280, 95.0), np.full(120, 50.0)])
    pvecs_both = {
        "josh allen": {
            "pos": "QB",
            "snap_pct": 100.0,
            "pass_att": np.concatenate([np.full(290, 38.0), np.full(110, 28.0)]),
            "pass_yds": hi_hi - 35.0,
            "rush_yds": np.full(n_worlds, 35.0),
            "pass_rush_yds": hi_hi,
        },
        "james cook": {
            "pos": "RB",
            "snap_pct": 68.0,
            "rush_yds": rush_hi,
        },
        "tyler bass": {
            "pos": "K",
            "snap_pct": 100.0,
            "fgm": np.concatenate([np.full(290, 3.0), np.full(110, 1.0)]),
        },
    }
    dk_board = {
        "two_sided_markets": [
            {
                "market_name": "Spread",
                "category_name": "Game Lines",
                "side_a_label": "BUF Bills",
                "side_b_label": "NE Patriots",
                "side_a_points": -2.5,
                "side_b_points": 2.5,
                "pinnacle_side_a_points": -3.5,
                "pinnacle_side_b_points": 3.5,
                "side_a_odds": -105,
                "side_b_odds": -105,
            },
            {
                "market_name": "Spread",
                "category_name": "Game Lines",
                "side_a_label": "BUF Bills",
                "side_b_label": "NE Patriots",
                "side_a_points": -4.5,
                "side_b_points": 4.5,
                "pinnacle_side_a_points": -3.5,
                "pinnacle_side_b_points": 3.5,
                "side_a_odds": -105,
                "side_b_odds": -105,
            },
            {
                "market_name": "Total",
                "category_name": "Game Lines",
                "line": 46.5,
                "side_a_label": "Over",
                "side_b_label": "Under",
                "side_a_odds": -105,
                "side_b_odds": -105,
            },
            {
                "market_name": "Moneyline",
                "category_name": "Game Lines",
                "side_a_label": "BUF Bills",
                "side_b_label": "NE Patriots",
                "side_a_odds": -185,
                "side_b_odds": 155,
            },
            {
                "market_name": "Spread 1st Quarter",
                "category_name": "1st Quarter",
                "side_a_label": "BUF Bills",
                "side_b_label": "NE Patriots",
                "side_a_points": -0.5,
                "side_b_points": 0.5,
                "side_a_odds": -105,
                "side_b_odds": -105,
            },
            {
                "market_name": "Total 1st Quarter",
                "category_name": "1st Quarter",
                "line": 7.5,
                "side_a_label": "Over",
                "side_b_label": "Under",
                "side_a_odds": -105,
                "side_b_odds": -105,
            },
            {
                "market_name": "Moneyline 1st Quarter",
                "category_name": "1st Quarter",
                "side_a_label": "BUF Bills",
                "side_b_label": "NE Patriots",
                "side_a_odds": -130,
                "side_b_odds": 110,
            },
            {
                "market_name": "BUF Bills: Team Total Points - 1st Quarter",
                "category_name": "1st Quarter",
                "line": 3.5,
                "side_a_label": "Over",
                "side_b_label": "Under",
                "side_a_odds": -105,
                "side_b_odds": -105,
            },
            {
                "market_name": "Josh Allen Passing Attempts O/U",
                "category_name": "QB Props",
                "player_name": "Josh Allen",
                "line": 33.5,
                "side_a_label": "Over",
                "side_b_label": "Under",
                "side_a_odds": -105,
                "side_b_odds": -105,
            },
            {
                "market_name": "Josh Allen Passing Yards O/U",
                "category_name": "QB Props",
                "player_name": "Josh Allen",
                "line": 235.5,
                "side_a_label": "Over",
                "side_b_label": "Under",
                "side_a_odds": -105,
                "side_b_odds": -105,
            },
            {
                "market_name": "Tyler Bass Field Goals Made O/U",
                "category_name": "Kicking",
                "player_name": "Tyler Bass",
                "line": 1.5,
                "side_a_label": "Over",
                "side_b_label": "Under",
                "side_a_odds": -105,
                "side_b_odds": -105,
            },
            {
                "market_name": "Josh Allen Passing + Rushing Yards O/U",
                "category_name": "QB Props",
                "player_name": "Josh Allen",
                "line": 270.5,
                "benchmark_source": "pinnacle_summed_medians",
                "side_a_label": "Over",
                "side_b_label": "Under",
                "side_a_odds": -105,
                "side_b_odds": -105,
            },
            {
                "market_name": "Josh Allen Passing + Rushing Yards O/U",
                "category_name": "QB Props",
                "player_name": "Josh Allen",
                "line": 270.5,
                "side_a_label": "Over",
                "side_b_label": "Under",
                "side_a_odds": -105,
                "side_b_odds": -105,
            },
            {
                "market_name": "James Cook Rushing Yards O/U",
                "category_name": "RB Props",
                "player_name": "James Cook",
                "line": 70.5,
                "side_a_label": "Over",
                "side_b_label": "Under",
                "side_a_odds": -112,
                "side_b_odds": -112,
            },
        ]
    }
    now = datetime(2026, 12, 6, 15, 0, 0, tzinfo=UTC)
    cands = runner._evaluate_stage5_dk_360_game(
        away="BUF",
        home="NE",
        game_id="2026_13_BUF_NE",
        kickoff_utc="2026-12-06T18:00:00Z",
        is_dome=False,
        wx={"is_dome": False, "wind_mph": 5.0, "wind_gust_mph": 8.0, "precip_pct": 0.0},
        mc_vecs=mc_vecs,
        ew=ew,
        pvecs_both=pvecs_both,
        dk_board=dk_board,
        out_all_lower=set(),
        now_utc=now,
        has_injury_catalyst=False,
    )

    by_sel = {(c["market"], c["selection"]): c for c in cands}
    assert by_sel[("SPREAD", "BUF Bills -2.5")]["decision"] == "PLAY"
    assert by_sel[("SPREAD", "BUF Bills -4.5")]["decision"] == "PASS"
    assert by_sel[("SPREAD", "BUF Bills -4.5")]["blocked_reason"] == "R12_WORSE_THAN_PINNACLE_LINE"
    assert by_sel[("TOTAL", "Total UNDER 46.5")]["decision"] == "PASS"
    assert by_sel[("TOTAL", "Total UNDER 46.5")]["blocked_reason"] == "STAGE5_BANNED_MARKET:TOTAL"
    assert by_sel[("MONEYLINE", "BUF Bills Moneyline")]["decision"] == "PASS"
    assert by_sel[("MONEYLINE", "BUF Bills Moneyline")]["blocked_reason"] == (
        "STAGE5_HEAVY_ML_BLOCKED"
    )
    assert by_sel[("1Q_SPREAD", "BUF Bills 1Q -0.5")]["decision"] == "PASS"
    assert by_sel[("1Q_TOTAL", "Total 1st Quarter OVER 7.5")]["decision"] == "PASS"
    assert by_sel[("1Q_MONEYLINE", "BUF Bills 1Q Moneyline")]["decision"] == "PASS"
    assert (
        by_sel[("1Q_TEAM_TOTAL", "BUF Bills: Team Total Points - 1st Quarter OVER 3.5")][
            "decision"
        ]
        == "PASS"
    )
    assert by_sel[("Pass Attempts", "Josh Allen Pass Attempts OVER 33.5")]["decision"] == "PASS"
    assert by_sel[("Passing Yards", "Josh Allen Passing Yards OVER 235.5")]["decision"] == "PASS"
    assert (
        by_sel[("Field Goals Made", "Tyler Bass Field Goals Made OVER 1.5")]["decision"] == "PASS"
    )
    assert by_sel[("Rushing Yards", "James Cook Rushing Yards OVER 70.5")]["decision"] == "PASS"
    assert by_sel[("Rushing Yards", "James Cook Rushing Yards OVER 70.5")]["blocked_reason"] == (
        "STAGE5_CREDIBLE_INTERVAL_BELOW_BREAKEVEN_MARGIN"
    )

    combo_cands = [c for c in cands if c["market"] == "Passing + Rushing Yards"]
    assert combo_cands[0]["decision"] == "PASS"
    assert combo_cands[0]["blocked_reason"] == "R11_NAIVE_COMBO_MEDIAN_SUM_FORBIDDEN"
    assert combo_cands[1]["decision"] == "PLAY"

    # With an injury catalyst, TOTAL UNDER passes Stage 5.
    cands_cat = runner._evaluate_stage5_dk_360_game(
        away="BUF",
        home="NE",
        game_id="2026_13_BUF_NE",
        kickoff_utc="2026-12-06T18:00:00Z",
        is_dome=False,
        wx={"is_dome": False, "wind_mph": 5.0, "wind_gust_mph": 8.0, "precip_pct": 0.0},
        mc_vecs=mc_vecs,
        ew=ew,
        pvecs_both=pvecs_both,
        dk_board={"two_sided_markets": [dk_board["two_sided_markets"][2]]},
        out_all_lower=set(),
        now_utc=now,
        has_injury_catalyst=True,
    )
    assert cands_cat[0]["decision"] == "PLAY"

    # Verify >12% divergence triggers PASS_MODEL_DIVERGENCE_AUDIT in Stage-5 evaluator.
    with monkeypatch.context() as mp:
        mp.setattr(runner.math, "tanh", lambda x: 1.5)
        div_cands = runner._evaluate_stage5_dk_360_game(
            away="BUF",
            home="NE",
            game_id="2026_13_BUF_NE",
            kickoff_utc="2026-12-06T18:00:00Z",
            is_dome=False,
            wx={"is_dome": False, "wind_mph": 5.0, "wind_gust_mph": 8.0, "precip_pct": 0.0},
            mc_vecs={
                **mc_vecs,
                "away_score": np.concatenate([np.full(268, 24.0), np.full(132, 14.0)]),
                "home_score": np.concatenate([np.full(268, 13.0), np.full(132, 24.0)]),
            },
            ew=ew,
            pvecs_both={},
            dk_board={"two_sided_markets": [dk_board["two_sided_markets"][0]]},
            out_all_lower=set(),
            now_utc=now,
        )
        assert div_cands[0]["decision"] == "PASS"
        assert div_cands[0]["blocked_reason"] == "PASS_MODEL_DIVERGENCE_AUDIT"

    # Enforce <= 1 play per game on both Sniper card and personal_360_board.
    sniper_items = runner._select_sniper_card_items(cands, max_plays=7)
    assert len(sniper_items) == 1
    assert sniper_items[0]["gameId"] == "2026_13_BUF_NE"

    board = runner._build_personal_360_board(cands, [])
    board_plays = [
        row
        for bkt, rows in board.items()
        if bkt != "correlated_sgps"
        for row in rows
        if row["decision"] == "PLAY"
    ]
    assert len(board_plays) == 1
    assert len({r["gameId"] for r in board_plays}) == len(board_plays)

    # Zero passing plays yield HELD cleanly.
    held_doc = runner._build_active_sniper_card_doc([], "2026-12-06T17:00:00Z")
    assert held_doc["status"] == "HELD"
    assert held_doc["unlocked"] is False
    assert held_doc["plays"] == []


def test_allocate_team_conserved_players_passes_unblended_recent_and_season_stats(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """_allocate_team_conserved_players passes unblended recent/season avgs, no double blend."""
    recorded_calls: list[tuple[float | None, float | None, float | None]] = []
    real_fn = runner.compute_realistic_player_share_weight

    def _spy_weight(
        *,
        recent_stat_avg: float | None,
        season_stat_avg: float | None,
        snap_pct: float | None,
        role_floor_cap: float = 0.0,
    ) -> float:
        recorded_calls.append((recent_stat_avg, season_stat_avg, snap_pct))
        return real_fn(
            recent_stat_avg=recent_stat_avg,
            season_stat_avg=season_stat_avg,
            snap_pct=snap_pct,
            role_floor_cap=role_floor_cap,
        )

    monkeypatch.setattr(runner, "compute_realistic_player_share_weight", _spy_weight)

    n_worlds = 50
    ew = np.full(n_worlds, 1.0 / n_worlds, dtype=np.float64)
    vecs = {
        "away_pass_yds": np.full(n_worlds, 240.0),
        "away_pass_att": np.full(n_worlds, 32.0),
        "away_pass_comp": np.full(n_worlds, 22.0),
        "away_pass_tds": np.full(n_worlds, 2.0),
        "away_ints": np.full(n_worlds, 0.5),
        "away_rush_yds": np.full(n_worlds, 120.0),
        "away_rush_att": np.full(n_worlds, 26.0),
        "away_qb_rush_yds": np.full(n_worlds, 20.0),
        "away_fg_made": np.full(n_worlds, 1.5),
        "away_kicking_pts": np.full(n_worlds, 7.0),
    }
    dk_team_players = [
        {"name": "Alpha Receiver", "pos": "WR", "snapPct": 85.0, "fppg": 16.0, "formL4": 18.0},
        {"name": "Lead Back", "pos": "RB", "snapPct": 70.0, "fppg": 15.0, "formL4": 17.0},
    ]
    player_logs = {
        ("alpha receiver", "HOU"): {
            "recent_rec_yds": 62.0,
            "season_rec_yds": 30.0,
            "rec_yds": 50.8,
            "receptions": 5.0,
        },
        ("lead back", "HOU"): {
            "recent_rush_yds": 88.0,
            "season_rush_yds": 40.0,
            "rush_yds": 71.2,
            "recent_rec_yds": 18.0,
            "season_rec_yds": 12.0,
            "rec_yds": 15.9,
            "receptions": 2.0,
            "l2_carries_list": [18.0, 16.0],
        },
    }

    runner._allocate_team_conserved_players(
        tm="HOU",
        opp="PIT",
        side_prefix="away",
        qb1_name="C.J. Stroud",
        vecs=vecs,
        ew=ew,
        dk_team_players=dk_team_players,
        out_names_lower=set(),
        player_logs=player_logs,
        ngs_map={},
        seed=42,
    )

    assert (62.0, 30.0, 85.0) in recorded_calls
    assert (88.0, 40.0, 70.0) in recorded_calls
    assert all(rec not in (50.8, 71.2, 15.9) for rec, _, _ in recorded_calls)

    # Also verify _load_nflverse_player_logs keeps distinct unblended recent/season fields.
    logs_pq, _, _ = runner._load_nflverse_player_logs()
    divergent = [
        v
        for v in logs_pq.values()
        if abs(v["recent_rush_yds"] - v["season_rush_yds"]) >= 5.0
    ]
    assert divergent
    sample = divergent[0]
    assert sample["rush_yds"] == round(
        0.65 * sample["recent_rush_yds"] + 0.35 * sample["season_rush_yds"], 2
    )


def test_evaluate_stage5_r10_heavy_juice_and_player_status_reachable() -> None:
    """R10 checks (-250 juice & T-90m Questionable) fire instead of being masked by odds_ok."""
    n = 100
    ew = np.full(n, 1.0 / n, dtype=np.float64)
    vecs = {
        "away_score": np.full(n, 24.0),
        "home_score": np.full(n, 20.0),
        "total_pts_out": np.full(n, 44.0),
        "away_1h_score": np.full(n, 13.0),
        "home_1h_score": np.full(n, 10.0),
        "away_1q_score": np.full(n, 7.0),
        "home_1q_score": np.full(n, 3.0),
    }
    pvecs = {
        "lead back": {
            "name": "Lead Back",
            "team": "HOU",
            "pos": "RB",
            "snap_pct": 75.0,
            "rush_yds": np.full(n, 95.0),
        }
    }
    dk_board = {
        "two_sided_markets": [
            {
                "market_name": "Spread",
                "category_name": "Game Lines",
                "side_a_label": "HOU -3.5",
                "side_b_label": "PIT +3.5",
                "side_a_odds": -260,
                "side_b_odds": 210,
                "side_a_points": -3.5,
                "side_b_points": 3.5,
                "pinnacle_side_a_points": -3.5,
                "pinnacle_side_b_points": 3.5,
            },
            {
                "market_name": "Lead Back Rushing Yards O/U",
                "category_name": "Player Props",
                "player_name": "Lead Back",
                "side_a_label": "Over 64.5",
                "side_b_label": "Under 64.5",
                "side_a_odds": -110,
                "side_b_odds": -110,
                "line": 64.5,
            },
        ]
    }
    now_dt = datetime(2026, 12, 7, 0, 0, tzinfo=UTC)
    kickoff = "2026-12-07T01:00:00Z"  # 60m to kickoff (< 90m)
    out_cands = runner._evaluate_stage5_dk_360_game(
        away="HOU",
        home="PIT",
        game_id="2026_13_HOU_PIT",
        kickoff_utc=kickoff,
        is_dome=False,
        wx={"is_dome": False, "wind_mph": 5.0, "wind_gust_mph": 10.0, "precip_in": 0.0},
        mc_vecs=vecs,
        ew=ew,
        pvecs_both=pvecs,
        dk_board=dk_board,
        out_all_lower=set(),
        now_utc=now_dt,
        player_status_by_name={"lead back": "Questionable"},
        has_injury_catalyst=False,
    )
    by_market = {c["market"]: c for c in out_cands}
    assert "R10_HEAVY_JUICE_FIREWALL" in by_market["SPREAD"]["blocked_reason"]
    assert "R10_UNCONFIRMED_T90M_INJURY_OVER" in by_market["Rushing Yards"]["blocked_reason"]

