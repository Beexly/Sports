"""Unit tests for Sniper-5 Stage-5 conjunction purge, QB backup tiers, and Sinkhorn injury shares."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS_DIR = REPO_ROOT / "scripts" / "ops"
for _p in (str(_OPS_DIR), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gse_coach_mind_simulator as sim  # noqa: E402
import run_week13_gameday_all_hands_5stage as runner  # noqa: E402
from intelligence.guardrails.empirical_football_reality_gate import (  # noqa: E402
    check_stage5_banned_market_and_pinnacle_benchmark,
)


def _cand(
    *,
    game_id: str,
    matchup: str,
    market: str,
    selection: str,
    side: str = "OVER",
    american_odds: int = -105,
    edge: float = 0.075,
    p_cal: float = 0.585,
    p_low_90: float = 0.555,
    market_breakeven: float = 0.5122,
    is_core: bool = True,
    has_catalyst: bool = False,
) -> dict[str, Any]:
    return {
        "gameId": game_id,
        "matchup": matchup,
        "market": market,
        "category": "Game Lines" if is_core else "Props",
        "selection": selection,
        "side": side,
        "line": 44.5 if is_core else 55.5,
        "american_odds": american_odds,
        "opp_american_odds": -115,
        "market_fair_prob": round(p_cal - edge, 4),
        "market_breakeven": market_breakeven,
        "p_coach_sim": p_cal,
        "p_mean": p_cal,
        "p_low_90": p_low_90,
        "edge": edge,
        "ev_pct": round(edge * 130.0, 2),
        "confidence": f"{int(round(p_cal * 100))}/100",
        "is_core": is_core,
        "player_key": "player_x" if not is_core else "",
        "environment": "outdoor",
        "kickoff_utc": "2026-12-08T01:15:00Z",
        "has_weather_or_injury_catalyst": has_catalyst,
        "decision": "PLAY",
    }


def test_stage5_conjunction_quarantines_divergence_ci_and_banned_markets() -> None:
    """Enforce >12% divergence audit, CI margin, banned props/periods, max 1/game, and 3-8 cap."""
    ok_div, reason_div = check_stage5_banned_market_and_pinnacle_benchmark(
        market="SPREAD",
        side="SEA -3.5",
        edge=0.125,
        p_low_90=0.58,
        market_breakeven=0.5238,
        american_odds=-110,
    )
    assert ok_div is False
    assert reason_div == "PASS_MODEL_DIVERGENCE_AUDIT"

    ok_ci, reason_ci = check_stage5_banned_market_and_pinnacle_benchmark(
        market="SPREAD",
        side="SEA -3.5",
        edge=0.055,
        p_low_90=0.535,
        market_breakeven=0.5238,
        american_odds=-110,
    )
    assert ok_ci is False
    assert reason_ci == "STAGE5_CREDIBLE_INTERVAL_BELOW_BREAKEVEN_MARGIN"

    cands = [
        _cand(
            game_id="G_DIV",
            matchup="DAL@SEA",
            market="SPREAD",
            selection="SEA -3.5",
            edge=0.135,
            p_cal=0.635,
            p_low_90=0.60,
        ),
        _cand(
            game_id="G_LOWCI",
            matchup="DAL@SEA",
            market="TOTAL",
            selection="Total OVER 48.5",
            edge=0.055,
            p_cal=0.555,
            p_low_90=0.520,
        ),
        _cand(
            game_id="G_1Q",
            matchup="DAL@SEA",
            market="1Q_TOTAL",
            selection="Total 1st Quarter OVER 9.5",
            is_core=False,
        ),
        _cand(
            game_id="G_PY",
            matchup="DAL@SEA",
            market="Pass Yds",
            selection="Dak Prescott Pass Yds OVER 245.5",
            is_core=False,
        ),
        _cand(
            game_id="G_PA",
            matchup="DAL@SEA",
            market="Pass Att",
            selection="Dak Prescott Pass Att OVER 34.5",
            is_core=False,
        ),
        _cand(
            game_id="G_FG",
            matchup="DAL@SEA",
            market="FG Made",
            selection="Jason Myers FG Made OVER 1.5",
            is_core=False,
        ),
        _cand(
            game_id="G_ML",
            matchup="DAL@SEA",
            market="MONEYLINE",
            selection="SEA Moneyline",
            side="SEA",
            american_odds=-190,
            market_breakeven=0.6552,
            p_cal=0.71,
            p_low_90=0.68,
            edge=0.06,
        ),
        _cand(
            game_id="G_UNCAT_U",
            matchup="DAL@SEA",
            market="TOTAL",
            selection="Total UNDER 48.5",
            side="UNDER",
            has_catalyst=False,
        ),
        _cand(
            game_id="G_PARLAY",
            matchup="DAL@SEA",
            market="Parlay",
            selection="SEA ML + Over 48.5",
            is_core=False,
        ),
    ]

    # Add 10 valid games (with 2 plays in G_VALID_1 to verify <= 1/game + 3-8 cap)
    cands.append(
        _cand(
            game_id="G_VALID_1",
            matchup="A1@H1",
            market="Receiving Yards",
            selection="WR1 Rec Yds OVER 64.5",
            is_core=False,
            edge=0.065,
        )
    )
    for i in range(1, 11):
        cands.append(
            _cand(
                game_id=f"G_VALID_{i}",
                matchup=f"A{i}@H{i}",
                market="SPREAD",
                selection=f"A{i} +3.5",
                side=f"A{i} +3.5",
                edge=0.075 + i * 0.002,
            )
        )

    audited_div = runner._audit_stage5_candidate(cands[0])
    assert audited_div["decision"] == "PASS"
    assert audited_div["blocked_reason"] == "PASS_MODEL_DIVERGENCE_AUDIT"

    q_top = runner._select_stage5_qualifying_top(cands, max_total=10)
    assert 3 <= len(q_top) <= 8
    assert len({r["gameId"] for r in q_top}) == len(q_top)
    assert all(r["gameId"].startswith("G_VALID_") for r in q_top)

    sniper = runner._select_sniper_card_items(cands, max_plays=10)
    assert 3 <= len(sniper) <= 8
    assert len({r["gameId"] for r in sniper}) == len(sniper)
    assert all(r["gameId"].startswith("G_VALID_") for r in sniper)

    board = runner._build_personal_360_board(cands, [{"id": "sgp_x", "title": "SGP"}])
    assert board["correlated_sgps"] == []
    board_plays = [
        row
        for bkt, rows in board.items()
        if bkt != "correlated_sgps"
        for row in rows
        if row["decision"] == "PLAY"
    ]
    assert 3 <= len(board_plays) <= 8
    assert len({r["gameId"] for r in board_plays}) == len(board_plays)
    assert all(r["gameId"].startswith("G_VALID_") for r in board_plays)


def test_qb_backup_tier_and_pbp_injury_token_propagation_in_simulate_matchup_pbp() -> None:
    """QB backup share -> tier mapping -> non-empty PBP injury tokens & monotonic EPA drop."""
    _, share_qb1, raw_qb1 = runner._resolve_active_qb_share_and_tier(
        "Dak Prescott",
        {"season_primary_qb": "Dak Prescott", "shares": {"dak prescott": 0.94}},
    )
    _, share_qb2, raw_qb2 = runner._resolve_active_qb_share_and_tier(
        "Backup QB",
        {"season_primary_qb": "Dak Prescott", "shares": {"backup qb": 0.40}},
    )
    _, share_qb3, raw_qb3 = runner._resolve_active_qb_share_and_tier(
        "UDFA QB3",
        {"season_primary_qb": "Dak Prescott", "shares": {}},
    )
    assert share_qb1 == pytest.approx(0.94)
    assert share_qb2 == pytest.approx(0.40)
    assert share_qb3 == 0.0
    assert runner._pbp_qb_tier(raw_qb1) == "QB1_STARTER"
    assert runner._pbp_qb_tier(raw_qb2) == "QB2_BACKUP"
    assert runner._pbp_qb_tier(raw_qb3) == "EMERGENCY_QB3_UDFA"

    inj_qb1 = runner._build_pbp_injury_tokens([], raw_qb1)
    inj_qb2 = runner._build_pbp_injury_tokens(["WR1"], raw_qb2)
    inj_qb3 = runner._build_pbp_injury_tokens(["WR1"], raw_qb3)
    assert inj_qb1 == []
    assert inj_qb2 == ["WR1", "QB2_BACKUP"]
    assert inj_qb3 == ["WR1", "EMERGENCY_QB3_UDFA"]

    sealed_obj, sealed_hash = sim.load_sealed_object_readonly()
    ovr_qb1 = runner._build_stage2_w1_w7_override(
        away="DAL",
        home="SEA",
        away_qb="Dak Prescott",
        home_qb="Sam Darnold",
        away_qb_tier=raw_qb1,
        home_qb_tier="QB1",
        away_off_base=0.06,
        away_def_base=-0.01,
        home_off_base=0.04,
        home_def_base=-0.02,
        away_off_adj=0.06,
        home_off_adj=0.04,
        away_qb_haircut=0.0,
        home_qb_haircut=0.0,
    )
    ovr_qb2 = runner._build_stage2_w1_w7_override(
        away="DAL",
        home="SEA",
        away_qb="Backup QB",
        home_qb="Sam Darnold",
        away_qb_tier=raw_qb2,
        home_qb_tier="QB1",
        away_off_base=0.06,
        away_def_base=-0.01,
        home_off_base=0.04,
        home_def_base=-0.02,
        away_off_adj=0.01,
        home_off_adj=0.04,
        away_qb_haircut=-0.05,
        home_qb_haircut=0.0,
    )
    ovr_qb3 = runner._build_stage2_w1_w7_override(
        away="DAL",
        home="SEA",
        away_qb="UDFA QB3",
        home_qb="Sam Darnold",
        away_qb_tier=raw_qb3,
        home_qb_tier="QB1",
        away_off_base=0.06,
        away_def_base=-0.01,
        home_off_base=0.04,
        home_def_base=-0.02,
        away_off_adj=-0.05,
        home_off_adj=0.04,
        away_qb_haircut=-0.11,
        home_qb_haircut=0.0,
    )
    assert ovr_qb1["away_qb_tier"] == "QB1_STARTER"
    assert ovr_qb2["away_qb_tier"] == "QB2_BACKUP"
    assert ovr_qb3["away_qb_tier"] == "EMERGENCY_QB3_UDFA"

    res_qb1 = sim.simulate_matchup_pbp(
        "DAL",
        "SEA",
        inj_qb1,
        [],
        sealed_obj,
        sealed_hash,
        n_sims=300,
        seed=20261207,
        w1_w7_override=ovr_qb1,
        return_vectors=True,
        pure_coach_first=True,
    )
    res_qb2 = sim.simulate_matchup_pbp(
        "DAL",
        "SEA",
        inj_qb2,
        [],
        sealed_obj,
        sealed_hash,
        n_sims=300,
        seed=20261207,
        w1_w7_override=ovr_qb2,
        return_vectors=True,
        pure_coach_first=True,
    )
    res_qb3 = sim.simulate_matchup_pbp(
        "DAL",
        "SEA",
        inj_qb3,
        [],
        sealed_obj,
        sealed_hash,
        n_sims=300,
        seed=20261207,
        w1_w7_override=ovr_qb3,
        return_vectors=True,
        pure_coach_first=True,
    )

    assert res_qb2["away_injuries_applied"] == ["WR1", "QB2_BACKUP"]
    assert res_qb3["away_injuries_applied"] == ["WR1", "EMERGENCY_QB3_UDFA"]

    mu1 = float(np.mean(res_qb1["vectors"]["away_score"]))
    mu2 = float(np.mean(res_qb2["vectors"]["away_score"]))
    mu3 = float(np.mean(res_qb3["vectors"]["away_score"]))
    assert mu1 > mu2 > mu3


def test_sinkhorn_scratched_skill_shares_and_simulate_matchup_pbp_integration() -> None:
    """Scratched WR1..RB1 skill roles drive non-zero Sinkhorn mass shift and PBP sim vectors."""
    dk_team_players = [
        {"name": "CeeDee Lamb", "depthRole": "WR1", "status": "O"},
        {"name": "George Pickens", "depthRole": "WR2", "status": "S"},
        {"name": "Jalen Tolbert", "depthRole": "WR3", "status": "S"},
        {"name": "Jake Ferguson", "depthRole": "TE1", "status": "S"},
        {"name": "Javonte Williams", "depthRole": "RB1", "status": "OUT"},
    ]
    scratched = runner._resolve_scratched_skill_roles(dk_team_players, set())
    assert scratched == ["WR1", "RB1"]

    sealed_obj, sealed_hash = sim.load_sealed_object_readonly()
    base_shares = [0.28, 0.20, 0.14, 0.22, 0.16]
    healthy_sh, zero_mass = sim.sinkhorn_reallocate_weights(
        sealed_obj["costMatrixC"], base_shares, [], eps=0.10
    )
    realloc_sh, moved_mass = sim.sinkhorn_reallocate_weights(
        sealed_obj["costMatrixC"], base_shares, scratched, eps=0.10
    )
    assert zero_mass < 1e-6
    assert moved_mass > 0.25
    assert abs(float(np.sum(realloc_sh)) - 1.0) < 1e-6
    # Scratched WR1 (idx 0) and RB1 (idx 4) collapse while healthy WR2/WR3/TE1 absorb share.
    assert realloc_sh[0] < healthy_sh[0] * 0.15
    assert realloc_sh[4] < healthy_sh[4] * 0.15
    assert realloc_sh[1] > healthy_sh[1]
    assert realloc_sh[3] > healthy_sh[3]

    away_inj = runner._build_pbp_injury_tokens(scratched, "QB1")
    assert away_inj == ["WR1", "RB1"]
    sim_healthy = sim.simulate_matchup_pbp(
        "DAL",
        "SEA",
        [],
        [],
        sealed_obj,
        sealed_hash,
        n_sims=250,
        seed=20261208,
        return_vectors=True,
        pure_coach_first=True,
    )
    sim_scratched = sim.simulate_matchup_pbp(
        "DAL",
        "SEA",
        away_inj,
        [],
        sealed_obj,
        sealed_hash,
        n_sims=250,
        seed=20261208,
        return_vectors=True,
        pure_coach_first=True,
    )
    assert sim_scratched["away_injuries_applied"] == ["WR1", "RB1"]
    assert float(np.mean(sim_scratched["vectors"]["away_score"])) < float(
        np.mean(sim_healthy["vectors"]["away_score"])
    )
