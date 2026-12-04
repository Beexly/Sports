#!/usr/bin/env python3
"""
scripts/ops/nba_connected_game_workflow.py

NBA Sovereign Connected 6-Stage Game Workflow & Stage-5 Pinnacle 487 Gate (w4-s02).

Executes the unbroken cryptographic SHA-256 chain across the NBA slate:
  - Stage 0 (stage0_receipt_sha256):
      `nba_stage0_roster_and_lineup_gate.build_and_write_stage0_truth`
      (CRC Sheaf Integrity, book-pulled stars, questionable returners,
      zero-contamination allowlist).
  - Stage 1 (stage1_receipt_sha256, chained to Stage 0):
      `nba_26_layer_context_builder.build_nba_26_layer_context_packet`
      (L01..L25 pure zero-bookmaker packet enforcing `BookmakerContaminationError`
      and `TemporalLeakageError`).
  - Stage 2 (stage2_receipt_sha256, chained to Stage 1):
      `nba_zero_book_possession_simulator.simulate_nba_game_10k_worlds`
      (10,000 paired antithetic + Rizzo control-variate worlds, zero bookmakers).
  - Stage 3/4 (stage3_4_receipt_sha256, chained to Stage 2):
      `nba_conserved_360_board_builder.build_nba_360_board`
      (Filipe < 1e-6 conservation, 7 period derivatives, 20 prop families,
      Nelsen/BCa quarantined SGP research matrix).
  - Stage 5 (stage5_receipt_sha256, chained to Stage 3/4):
      Prices LAST against real two-sided Pinnacle Arcadia League 487
      (`fetch_pinnacle_nba_markets` + `devig_two_way_american`, ZERO synthetic -110/-110):
        * Eligible edge band: +3.5% .. +12.0% (> 12.0% -> PASS_MODEL_DIVERGENCE_AUDIT)
        * Credible interval gate: p_low_90 >= market_breakeven + 0.015, else PASS
        * Conviction cap: integer <= 78/100 (XX/100, ZERO % badges)
        * Volume cap: <= 1 play per game, max 3 per slate
        * Sizing: Dotan Model Combo filter + 1/5 fractional Kelly (0.20 * full_kelly)
        * Merkle commitment: `build_merkle_slate_commitment` with
          slate_key=f"nba_sniper_card_{slate_date}" and strictly pre-tipoff frozen_at_utc
        * Fail-Closed TIER_B Gate: publish_official_picks_allowed = False,
          readiness_tier = "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING",
          paper_ledger_only = True until BOTH historical OOS AND live
          Pinnacle 487 n >= 150 closing-line paper sample pass.

Pure 7-bit ASCII ONLY. Relative Path(__file__) roots ONLY.
NEVER writes brain/mind.jsonl (trainer feeds emitted to brain/feeds/<date>/).
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.markets.score_dist_v2 import nba_pace_ot_dist  # noqa: E402
from intelligence.nba.nba_live_feeds import (  # noqa: E402
    american_to_implied_prob,
    devig_two_way_american,
    fetch_espn_scoreboard,
    fetch_pinnacle_nba_markets,
    normalize_nba_team,
    normalize_player_name,
    to_ascii,
)
from intelligence.nba.nba_stage0_roster_and_lineup_gate import (  # noqa: E402
    assert_zero_nba_roster_contamination,
    build_and_write_stage0_truth,
)
from intelligence.nba.props.nba_conserved_360_board_builder import (  # noqa: E402
    HEAVY_JUICE_MAX_PRICE,
    MAX_OFFICIAL_CONVICTION,
    PROP_FAMILY_QUALIFICATION_TIERS,
    assert_public_basketball_copy,
    build_nba_360_board,
    compute_integer_conviction,
    evaluate_heavy_juice_firewall,
    evaluate_nba_prop_survival_nba02,
)
from intelligence.nba.reasoning.nba_26_layer_context_builder import (  # noqa: E402
    assert_zero_bookmaker_contamination_pre_stage5,
    build_nba_26_layer_context_packet,
)
from intelligence.nba.nba_hmnn_venn_abers_and_csp import (  # noqa: E402
    NbaSequentialHMNNFilter,
    nba_betting_martingale_e_process,
    offset_logit_fuse,
    select_nba_seasonal_pool,
)
from intelligence.nba.sim.nba_zero_book_possession_simulator import (  # noqa: E402
    simulate_nba_game_10k_worlds,
)
from scripts.ops.commit_sniper_slate_to_neon_and_r2 import (  # noqa: E402
    build_merkle_slate_commitment,
)


DATA_ENGINE_NBA_DIR = REPO_ROOT / "data" / "engine" / "nba"
LATEST_SUMMARY_PATH = DATA_ENGINE_NBA_DIR / "nba_connected_workflow_latest_summary.json"
BRAIN_FEEDS_DIR = REPO_ROOT / "brain" / "feeds"
DOCS_RESEARCH_DIR = REPO_ROOT / "docs" / "predictions" / "research"
MULTISPORT_HEADS_PATH = REPO_ROOT / "data" / "calibration" / "multisport_walkforward_heads_2026.json"

TIER_B_READINESS_LABEL = "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING"
TIER_A_READINESS_LABEL = "TIER_A_LIVE_PINNACLE_487_AND_OOS_CLEARED"

MIN_EDGE_ELIGIBLE = 0.035
MAX_EDGE_DIVERGENCE_QUARANTINE = 0.120
MIN_P_LOW_90_MARGIN = 0.015
DOTAN_KELLY_MULTIPLIER = 0.20  # 1/5 fractional Kelly
DOTAN_MIN_GAMES_PLAYED = 8
MAX_PLAYS_PER_GAME = 1
MAX_PLAYS_PER_SLATE = 3
MIN_LIVE_PINNACLE_487_PAPER_N = 150

PINNACLE_PERIOD_MAP: Dict[int, str] = {
    0: "FULL",
    1: "1H",
    2: "2H",
    3: "1Q",
    4: "2Q",
}

PINNACLE_PROP_DESC_SUFFIX_MAP: Tuple[Tuple[str, str], ...] = (
    ("Total Pts & Rebs & Asts", "PRA"),
    ("Total Pts & Rebs", "PR"),
    ("Total Pts & Asts", "PA"),
    ("Total Rebs & Asts", "RA"),
    ("Total Threes Made", "3PM"),
    ("Total Rebounds", "REB"),
    ("Total Assists", "AST"),
    ("Total Points", "PTS"),
    ("Total Steals", "STL"),
    ("Total Blocks", "BLK"),
    ("Total Turnovers", "TOV"),
)


def _sha256_canonical(obj: Any) -> str:
    canon = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, default=str)
    return hashlib.sha256(canon.encode("ascii")).hexdigest()


def _parse_utc(ts: Any) -> datetime:
    if isinstance(ts, datetime):
        dt = ts
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    s = str(ts or "").strip()
    if not s:
        raise ValueError("Empty UTC timestamp")
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _utc_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _default_slate_date(now_utc: Optional[datetime] = None) -> str:
    ref = now_utc or datetime.now(timezone.utc)
    et_dt = ref - timedelta(hours=5)
    return et_dt.strftime("%Y-%m-%d")


def _sanitize_stage0_for_pre_stage5(stage0_truth: Mapping[str, Any]) -> Dict[str, Any]:
    """Strip any secondary board metadata keys (e.g. prizepicks/underdog) before Stage 1."""
    clean_scratched = [
        {
            "name": to_ascii(r.get("name", "")),
            "normalized_name": to_ascii(r.get("normalized_name", "")),
            "team": to_ascii(r.get("team", "")),
            "canonical_status": to_ascii(r.get("canonical_status", "OUT")),
        }
        for r in (stage0_truth.get("scratched_player_records") or [])
        if isinstance(r, Mapping)
    ]
    clean_doubtful = [
        {
            "name": to_ascii(r.get("name", "")),
            "normalized_name": to_ascii(r.get("normalized_name", "")),
            "team": to_ascii(r.get("team", "")),
            "canonical_status": to_ascii(r.get("canonical_status", "DOUBTFUL")),
        }
        for r in (stage0_truth.get("doubtful_player_records") or [])
        if isinstance(r, Mapping)
    ]
    clean_returners = [
        {
            "name": to_ascii(r.get("name", "")),
            "normalized_name": to_ascii(r.get("normalized_name", "")),
            "team": to_ascii(r.get("team", "")),
            "restored_live_status": to_ascii(r.get("restored_live_status", "QUESTIONABLE")),
        }
        for r in (stage0_truth.get("questionable_returners") or [])
        if isinstance(r, Mapping)
    ]
    return {
        "schema": to_ascii(stage0_truth.get("schema", "gse-nba-stage0-truth-v1")),
        "slate_date": to_ascii(stage0_truth.get("slate_date", "")),
        "scratched_players": [to_ascii(x) for x in (stage0_truth.get("scratched_players") or [])],
        "scratched_player_records": clean_scratched,
        "doubtful_players": [to_ascii(x) for x in (stage0_truth.get("doubtful_players") or [])],
        "doubtful_player_records": clean_doubtful,
        "questionable_returners": clean_returners,
        "questionable_returner_names": [
            to_ascii(x) for x in (stage0_truth.get("questionable_returner_names") or [])
        ],
        "book_pulled_star_names": [
            to_ascii(x) for x in (stage0_truth.get("book_pulled_star_names") or [])
        ],
        "confirmed_starters_by_game": dict(stage0_truth.get("confirmed_starters_by_game") or {}),
        "team_allowlists": dict(stage0_truth.get("team_allowlists") or {}),
        "stage0_receipt_sha256": to_ascii(stage0_truth.get("stage0_receipt_sha256", "")),
    }


def _count_settled_live_pinnacle_487_paper_picks(feeds_dir: Path = BRAIN_FEEDS_DIR) -> int:
    """Count graded Pinnacle-487-priced closing-line paper picks across settlement feeds."""
    if not feeds_dir.is_dir():
        return 0
    total = 0
    for fpath in sorted(feeds_dir.glob("*/nba_settlement_residuals.jsonl")):
        try:
            for line in fpath.read_text(encoding="ascii").splitlines():
                line_s = line.strip()
                if not line_s:
                    continue
                rec = json.loads(line_s)
                for gp in rec.get("graded_paper_picks") or []:
                    if not isinstance(gp, Mapping):
                        continue
                    if (
                        str(gp.get("status") or "").upper() in {"WON", "LOST"}
                        and bool(gp.get("pinnacle_487_priced", False))
                        and gp.get("closing_line") is not None
                    ):
                        total += 1
        except Exception:
            continue
    return total


def _resolve_historical_nba_oos_passed(
    heads_path: Path = MULTISPORT_HEADS_PATH,
    *,
    min_n_oos: int = 5000,
) -> bool:
    """Resolve whether historical NBA walkforward OOS head passes >= 5000 sample + causal Brier gate."""
    if not heads_path.is_file():
        return False
    try:
        doc = json.loads(heads_path.read_text(encoding="ascii"))
        nba = ((doc.get("sports") or {}).get("NBA") or {})
        obs = ((nba.get("readiness") or {}).get("observed") or nba)
        strictly_causal = bool(obs.get("strictly_causal", nba.get("strictly_causal", False)))
        n_oos = int(obs.get("n_oos") or nba.get("n_oos") or 0)
        wf_brier = float(obs.get("walkforward_brier", nba.get("walkforward_brier", 1.0)))
        mkt_brier = float(obs.get("market_baseline_brier", nba.get("market_baseline_brier", 0.25)))
        wf_acc = float(obs.get("walkforward_accuracy", nba.get("walkforward_accuracy", 0.0)))
        return bool(
            strictly_causal
            and n_oos >= int(min_n_oos)
            and wf_brier < mkt_brier
            and wf_acc >= 0.555
        )
    except Exception:
        return False


PLAYER_BOX_PARQUET_PATH = REPO_ROOT / "data" / "nba" / "lake" / "player_box.parquet"


def _load_causal_player_game_logs(
    as_of_date: str,
    *,
    parquet_path: Path = PLAYER_BOX_PARQUET_PATH,
    lookback_games: int = 25,
) -> Dict[str, Dict[str, Any]]:
    """
    Load strictly causal pre-game player box-score arrays (`game_date < as_of_date`)
    for independent NBA-02 analytic Negative-Binomial survival pricing.
    """
    if not parquet_path.is_file():
        return {}
    try:
        import duckdb  # local import to keep module import lightweight

        con = duckdb.connect(":memory:")
        rows = con.execute(
            """
            WITH ranked AS (
                SELECT
                    athlete_display_name,
                    CAST(minutes AS DOUBLE) AS mins,
                    CAST(COALESCE(points, 0) AS DOUBLE) AS pts,
                    CAST(COALESCE(rebounds, 0) AS DOUBLE) AS reb,
                    CAST(COALESCE(assists, 0) AS DOUBLE) AS ast,
                    CAST(COALESCE(three_point_field_goals_made, 0) AS DOUBLE) AS fg3m,
                    CAST(COALESCE(steals, 0) AS DOUBLE) AS stl,
                    CAST(COALESCE(blocks, 0) AS DOUBLE) AS blk,
                    CAST(COALESCE(turnovers, 0) AS DOUBLE) AS tov,
                    ROW_NUMBER() OVER (
                        PARTITION BY athlete_display_name
                        ORDER BY game_date DESC, game_id DESC
                    ) AS rn
                FROM read_parquet(?)
                WHERE CAST(game_date AS VARCHAR) < ?
                  AND COALESCE(did_not_play, FALSE) = FALSE
                  AND COALESCE(minutes, 0) > 0
            )
            SELECT athlete_display_name, mins, pts, reb, ast, fg3m, stl, blk, tov
            FROM ranked
            WHERE rn <= ?
            ORDER BY athlete_display_name ASC, rn DESC
            """,
            [str(parquet_path), str(as_of_date), int(lookback_games)],
        ).fetchall()
    except Exception:
        return {}

    grouped: Dict[str, Dict[str, List[float]]] = {}
    for pname, mins, pts, reb, ast, fg3m, stl, blk, tov in rows:
        norm_p = normalize_player_name(str(pname or ""))
        if not norm_p:
            continue
        rec = grouped.setdefault(
            norm_p,
            {
                "min": [],
                "PTS": [],
                "REB": [],
                "AST": [],
                "3PM": [],
                "STL": [],
                "BLK": [],
                "TOV": [],
                "PRA": [],
                "PR": [],
                "PA": [],
                "RA": [],
            },
        )
        m_v = float(mins)
        p_v = float(pts)
        r_v = float(reb)
        a_v = float(ast)
        rec["min"].append(m_v)
        rec["PTS"].append(p_v)
        rec["REB"].append(r_v)
        rec["AST"].append(a_v)
        rec["3PM"].append(float(fg3m))
        rec["STL"].append(float(stl))
        rec["BLK"].append(float(blk))
        rec["TOV"].append(float(tov))
        rec["PRA"].append(p_v + r_v + a_v)
        rec["PR"].append(p_v + r_v)
        rec["PA"].append(p_v + a_v)
        rec["RA"].append(r_v + a_v)

    out: Dict[str, Dict[str, Any]] = {}
    for norm_p, cols in grouped.items():
        mins_arr = np.asarray(cols["min"], dtype=np.float64)
        entry: Dict[str, Any] = {
            "games_n": int(mins_arr.size),
            "baseline_min": float(np.mean(mins_arr)) if mins_arr.size > 0 else 0.0,
        }
        for fam, vals in cols.items():
            if fam != "min":
                entry[fam] = np.asarray(vals, dtype=np.float64)
        out[norm_p] = entry
    return out


def _rebalance_conserved_pace_fga(
    sim_result: Dict[str, Any],
    packet: Mapping[str, Any],
    *,
    min_trigger_fga: float = 80.0,
) -> Dict[str, Any]:
    """
    Scale shot-volume FGA per world onto realistic pace-matched NBA shot volume
    (`clip(expected_pace * 0.87, 80.5, 92.0)`) BEFORE `build_nba_360_board` whenever
    a side's simulated `mean(TeamFGA) < min_trigger_fga`, preserving EXACT per-world
    Filipe conservation (`sum(player_fga) == TeamFGA`, `FGA >= FGM`, unchanged `PTS`).
    """
    l02 = ((packet.get("layers") or {}).get("L02_nba_pace_and_four_factors_prior") or {}).get("signals") or {}
    expected_pace = float(l02.get("expected_game_pace") or sim_result.get("expected_pace") or 98.5)
    target_mean_fga = float(np.clip(expected_pace * 0.87, 80.5, 92.0))

    twa = sim_result.get("team_world_arrays") or {}
    pwa = sim_result.get("player_world_arrays") or {}
    p_summary = sim_result.get("player_summary") or {}
    adjustments: Dict[str, Any] = {}

    for side_key in ("home", "away"):
        team_fga = np.asarray(twa.get(f"{side_key}_fga"), dtype=np.float64)
        side_players = pwa.get(side_key) or {}
        if team_fga.size == 0 or not side_players:
            continue
        curr_mean = float(np.mean(team_fga))
        if curr_mean >= float(min_trigger_fga):
            adjustments[side_key] = {
                "scaled": False,
                "original_mean_fga": round(curr_mean, 4),
                "adjusted_mean_fga": round(curr_mean, 4),
            }
            continue

        p_names = list(side_players.keys())
        n_w = int(team_fga.size)
        n_p = len(p_names)
        fga_mat = np.column_stack([np.asarray(side_players[nm]["fga"], dtype=np.float64) for nm in p_names])
        min_mat = np.column_stack([np.asarray(side_players[nm]["min"], dtype=np.float64) for nm in p_names])

        scale_ratio = target_mean_fga / max(1.0, curr_mean)
        delta_team = np.maximum(0, np.rint(team_fga * (scale_ratio - 1.0)).astype(np.int64))

        w_mat = np.where(min_mat > 0.0, np.maximum(0.0, fga_mat) + 0.25 * min_mat, 0.0)
        w_sum = np.sum(w_mat, axis=1, keepdims=True)
        probs = np.where(w_sum > 0.0, w_mat / np.maximum(1e-12, w_sum), 1.0 / max(1, n_p))

        exact = delta_team[:, None] * probs
        alloc = np.floor(exact).astype(np.int64)
        rem = exact - alloc
        shortfall = delta_team - np.sum(alloc, axis=1)
        max_sf = int(np.max(shortfall))
        if max_sf > 0:
            order = np.argsort(-rem, axis=1, kind="mergesort")
            ranks = np.empty_like(order)
            rows = np.arange(n_w)[:, None]
            ranks[rows, order] = np.arange(n_p)[None, :]
            alloc += (ranks < shortfall[:, None]).astype(np.int64)

        new_fga_mat = fga_mat + alloc.astype(np.float64)
        new_team_fga = team_fga + delta_team.astype(np.float64)

        for j, nm in enumerate(p_names):
            side_players[nm]["fga"] = new_fga_mat[:, j]
        twa[f"{side_key}_fga"] = new_team_fga

        if isinstance(p_summary.get(side_key), list):
            mean_by_name = {nm: float(np.mean(new_fga_mat[:, j])) for j, nm in enumerate(p_names)}
            for row in p_summary[side_key]:
                r_name = str(row.get("player") or row.get("player_name") or "")
                if r_name in mean_by_name and "fga" in row:
                    row["fga"] = round(mean_by_name[r_name], 3)

        adjustments[side_key] = {
            "scaled": True,
            "original_mean_fga": round(curr_mean, 4),
            "adjusted_mean_fga": round(float(np.mean(new_team_fga)), 4),
            "target_mean_fga": round(target_mean_fga, 4),
        }

    sim_result["fga_pace_conserved_adjustment"] = adjustments
    return adjustments


def _american_to_decimal_profit(american_odds: float) -> float:
    price = float(american_odds)
    if price < 0.0:
        return 100.0 / (-price)
    return price / 100.0


def compute_one_fifth_kelly(p_win: float, american_odds: float | int) -> Dict[str, float]:
    """Compute full Kelly and Dotan 1/5 fractional Kelly (0.20 * full_kelly)."""
    p = max(0.0, min(1.0, float(p_win)))
    b = _american_to_decimal_profit(float(american_odds))
    if b <= 0.0:
        return {
            "full_kelly_fraction": 0.0,
            "fractional_kelly_multiplier": DOTAN_KELLY_MULTIPLIER,
            "kelly_one_fifth_fraction": 0.0,
            "recommended_units": 0.0,
        }
    full_k = max(0.0, (p * b - (1.0 - p)) / b)
    one_fifth_k = DOTAN_KELLY_MULTIPLIER * full_k
    rec_units = round(min(2.50, one_fifth_k * 100.0), 3)
    return {
        "full_kelly_fraction": round(full_k, 6),
        "fractional_kelly_multiplier": DOTAN_KELLY_MULTIPLIER,
        "kelly_one_fifth_fraction": round(one_fifth_k, 6),
        "recommended_units": rec_units,
    }


def evaluate_stage5_offer(
    *,
    game_id: str,
    matchup: str,
    kickoff_utc: str,
    market_group: str,
    market_name: str,
    period: str,
    line: Optional[float],
    side_a_label: str,
    side_b_label: str,
    p_sim_a: float,
    p_sim_b: float,
    p_analytic_a: float,
    p_analytic_b: float,
    price_a: Optional[float | int],
    price_b: Optional[float | int],
    p_push: float = 0.0,
    n_worlds: int = 10000,
    home_games_played: int = 20,
    away_games_played: int = 20,
    causal_prior_edge_a: float = 0.0,
    causal_prior_edge_b: float = 0.0,
    qualification_tier: str = "PRIMARY_ALPHA",
    oos_cleared: bool = True,
    pinnacle_cutoff_at: str = "",
    player_name: Optional[str] = None,
    prop_family: Optional[str] = None,
    analytic_meta: Optional[Mapping[str, Any]] = None,
    use_layer1_offset_logit_fuse: bool = False,
    offset_fuse_weight: float = 0.25,
    lineup_confirmed: bool = True,
    hmnn_regime_meta: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Evaluate a single two-sided Pinnacle 487 market offer through every Stage-5 gate:
      1. Real two-sided Pinnacle odds present (ZERO synthetic -110/-110).
      2. Heavy-juice firewall (<= -250 -> PASS_HEAVY_JUICE_FIREWALL).
      3. Trap-Blocker #1 OOS family eligibility (oos_cleared / PRIMARY_ALPHA).
      4. Dotan 8-game burn-in (home_gp >= 8 and away_gp >= 8).
      5. Dotan Model Combo filter (sim + analytic + causal rating agree on edge).
      6. Eligible edge band +3.5% .. +12.0% (> 12.0% -> PASS_MODEL_DIVERGENCE_AUDIT).
      7. Credible interval gate: p_low_90 >= market_breakeven + 0.015.
      8. Conviction integer <= 78/100 (ZERO % badges).
      9. 1/5 fractional Kelly sizing (0.20 * full_kelly).
    """
    non_push = max(1e-9, 1.0 - float(p_push))
    p_cond_sim_a = float(np.clip(p_sim_a / non_push, 0.0, 1.0))
    p_cond_sim_b = float(np.clip(p_sim_b / non_push, 0.0, 1.0))
    p_cond_ana_a = float(np.clip(p_analytic_a / non_push, 0.0, 1.0))
    p_cond_ana_b = float(np.clip(p_analytic_b / non_push, 0.0, 1.0))

    if price_a is None or price_b is None:
        conv = compute_integer_conviction(0.0, max(p_cond_sim_a, p_cond_sim_b), qualification_tier)
        return {
            "gameId": game_id,
            "matchup": matchup,
            "kickoff_utc": kickoff_utc,
            "market_group": market_group,
            "market": market_name,
            "period": period,
            "line": line,
            "player_name": player_name,
            "prop_family": prop_family,
            "qualification_tier": qualification_tier,
            "pinnacle_487_priced": False,
            "two_sided_verified": False,
            "selection": side_a_label if p_cond_sim_a >= p_cond_sim_b else side_b_label,
            "opp_selection": side_b_label if p_cond_sim_a >= p_cond_sim_b else side_a_label,
            "american_odds": None,
            "opp_american_odds": None,
            "p_model": round(max(p_cond_sim_a, p_cond_sim_b), 6),
            "p_analytic": round(max(p_cond_ana_a, p_cond_ana_b), 6),
            "p_low_90": None,
            "p_high_90": None,
            "p_market_fair": None,
            "market_breakeven": None,
            "edge": None,
            "ev_pct": None,
            "dotan_cold_start_passed": bool(
                home_games_played >= DOTAN_MIN_GAMES_PLAYED and away_games_played >= DOTAN_MIN_GAMES_PLAYED
            ),
            "dotan_model_combo_passed": False,
            "full_kelly_fraction": 0.0,
            "fractional_kelly_multiplier": DOTAN_KELLY_MULTIPLIER,
            "kelly_one_fifth_fraction": 0.0,
            "recommended_units": 0.0,
            "conviction_score": conv["conviction_score"],
            "conviction": conv["conviction_badge"],
            "decision": "PASS_NO_TWO_SIDED_MARKET_PRICE",
            "gate_reasons": ["NO_TWO_SIDED_PINNACLE_487_PRICE"],
            "publishAllowed": False,
            "paper_ledger_only": True,
        }

    try:
        devig = devig_two_way_american(price_a, price_b, method="shin")
    except ValueError:
        return evaluate_stage5_offer(
            game_id=game_id,
            matchup=matchup,
            kickoff_utc=kickoff_utc,
            market_group=market_group,
            market_name=market_name,
            period=period,
            line=line,
            side_a_label=side_a_label,
            side_b_label=side_b_label,
            p_sim_a=p_sim_a,
            p_sim_b=p_sim_b,
            p_analytic_a=p_analytic_a,
            p_analytic_b=p_analytic_b,
            price_a=None,
            price_b=None,
            p_push=p_push,
            n_worlds=n_worlds,
            home_games_played=home_games_played,
            away_games_played=away_games_played,
            qualification_tier=qualification_tier,
            oos_cleared=oos_cleared,
            player_name=player_name,
            prop_family=prop_family,
        )

    fair_a = float(devig["shin_prob_a"])
    fair_b = float(devig["shin_prob_b"])
    fuse_a_meta: Optional[Dict[str, Any]] = None
    fuse_b_meta: Optional[Dict[str, Any]] = None
    if use_layer1_offset_logit_fuse:
        fuse_a_meta = offset_logit_fuse(
            fair_a,
            p_cond_sim_a,
            weight=float(offset_fuse_weight),
            lineup_confirmed=bool(lineup_confirmed),
        )
        fuse_b_meta = offset_logit_fuse(
            fair_b,
            p_cond_sim_b,
            weight=float(offset_fuse_weight),
            lineup_confirmed=bool(lineup_confirmed),
        )
        p_eval_a = float(fuse_a_meta["p_fused"])
        p_eval_b = float(fuse_b_meta["p_fused"])
    else:
        p_eval_a = p_cond_sim_a
        p_eval_b = p_cond_sim_b

    edge_a = p_eval_a - fair_a
    edge_b = p_eval_b - fair_b

    if edge_a >= edge_b:
        sel_side = side_a_label
        opp_side = side_b_label
        sel_odds = int(round(float(price_a)))
        opp_odds = int(round(float(price_b)))
        sel_p_sim = p_eval_a
        sel_p_ana = p_cond_ana_a
        sel_p_raw = float(p_eval_a * non_push)
        sel_fair = fair_a
        sel_edge = edge_a
        sel_causal_bias = float(causal_prior_edge_a)
        sel_fuse_meta = fuse_a_meta
    else:
        sel_side = side_b_label
        opp_side = side_a_label
        sel_odds = int(round(float(price_b)))
        opp_odds = int(round(float(price_a)))
        sel_p_sim = p_eval_b
        sel_p_ana = p_cond_ana_b
        sel_p_raw = float(p_eval_b * non_push)
        sel_fair = fair_b
        sel_edge = edge_b
        sel_causal_bias = float(causal_prior_edge_b)
        sel_fuse_meta = fuse_b_meta

    market_be = american_to_implied_prob(sel_odds)
    b_profit = _american_to_decimal_profit(sel_odds)
    ev = float(sel_p_raw * b_profit - max(0.0, 1.0 - sel_p_raw - float(p_push)))

    # 90% credible interval combining Monte Carlo SE + epistemic sample/analytic SE
    min_gp = max(1, min(int(home_games_played), int(away_games_played)))
    se_mc = math.sqrt(max(1e-8, sel_p_sim * (1.0 - sel_p_sim) / max(8, int(n_worlds))))
    se_sample = math.sqrt(max(1e-6, sel_p_sim * (1.0 - sel_p_sim) / (100.0 + 8.0 * float(min_gp))))
    se_ana = 0.50 * abs(sel_p_sim - sel_p_ana)
    se_total = math.hypot(se_mc, max(0.015, se_sample, se_ana))
    p_low_90 = float(np.clip(sel_p_sim - 1.28155 * se_total, 0.01, sel_p_sim))
    p_high_90 = float(np.clip(sel_p_sim + 1.28155 * se_total, sel_p_sim, 0.99))

    # Dotan (2020) 8-game burn-in + Model Combo consensus filter
    dotan_cold_start_ok = bool(
        int(home_games_played) >= DOTAN_MIN_GAMES_PLAYED
        and int(away_games_played) >= DOTAN_MIN_GAMES_PLAYED
    )
    dotan_combo_ok = bool(
        (sel_p_sim > sel_fair)
        and (sel_p_ana > sel_fair)
        and (sel_causal_bias >= -0.020)
    )

    juice_res = evaluate_heavy_juice_firewall(sel_odds)
    kelly_res = compute_one_fifth_kelly(sel_p_sim, sel_odds)
    conv = compute_integer_conviction(
        sel_edge,
        sel_p_sim,
        qualification_tier=qualification_tier,
        max_cap=MAX_OFFICIAL_CONVICTION,
    )

    gate_reasons: List[str] = []
    decision = "PAPER_PLAY"

    if juice_res["heavy_juice_rejected"]:
        decision = "PASS_HEAVY_JUICE_FIREWALL"
        gate_reasons.append(f"HEAVY_JUICE_{sel_odds}_LE_{HEAVY_JUICE_MAX_PRICE}")
    elif not oos_cleared:
        decision = "PASS_TRAP_BLOCKER_1_OOS_PENDING"
        gate_reasons.append("TRAP_BLOCKER_1_PENDING_200_OOS_POSITIVE_CLV")
    elif not dotan_cold_start_ok:
        decision = "PASS_DOTAN_COLD_START_8G"
        gate_reasons.append(f"DOTAN_COLD_START_MIN_GP_{min_gp}_LT_{DOTAN_MIN_GAMES_PLAYED}")
    elif sel_edge > MAX_EDGE_DIVERGENCE_QUARANTINE:
        decision = "PASS_MODEL_DIVERGENCE_AUDIT"
        gate_reasons.append(
            f"EDGE_{sel_edge:.4f}_GT_MAX_QUARANTINE_{MAX_EDGE_DIVERGENCE_QUARANTINE:.4f}"
        )
    elif sel_edge < MIN_EDGE_ELIGIBLE or ev <= 0.0:
        decision = "PASS"
        gate_reasons.append(f"EDGE_{sel_edge:.4f}_LT_MIN_{MIN_EDGE_ELIGIBLE:.4f}")
    elif not dotan_combo_ok:
        decision = "PASS_DOTAN_MODEL_COMBO_DISAGREEMENT"
        gate_reasons.append(
            f"MODEL_COMBO_DISAGREE_sim={sel_p_sim:.4f}_ana={sel_p_ana:.4f}_fair={sel_fair:.4f}"
        )
    elif p_low_90 < (market_be + MIN_P_LOW_90_MARGIN):
        decision = "PASS"
        gate_reasons.append(
            f"CREDIBLE_INTERVAL_GATE_p_low_90={p_low_90:.4f}_LT_be+0.015={market_be + MIN_P_LOW_90_MARGIN:.4f}"
        )

    if decision != "PAPER_PLAY":
        kelly_eff = {
            "full_kelly_fraction": kelly_res["full_kelly_fraction"],
            "fractional_kelly_multiplier": DOTAN_KELLY_MULTIPLIER,
            "kelly_one_fifth_fraction": 0.0,
            "recommended_units": 0.0,
        }
    else:
        kelly_eff = kelly_res

    out_rec: Dict[str, Any] = {
        "pickId": f"nba_{game_id}_{period}_{market_name}_{to_ascii(sel_side).replace(' ', '_')}",
        "gameId": game_id,
        "matchup": matchup,
        "kickoff_utc": kickoff_utc,
        "market_group": market_group,
        "market": market_name,
        "period": period,
        "line": line,
        "player_name": player_name,
        "prop_family": prop_family,
        "qualification_tier": qualification_tier,
        "pinnacle_487_priced": True,
        "pinnacle_cutoff_at": pinnacle_cutoff_at,
        "two_sided_verified": True,
        "selection": to_ascii(sel_side),
        "opp_selection": to_ascii(opp_side),
        "american_odds": sel_odds,
        "opp_american_odds": opp_odds,
        "overround": round(float(devig["overround"]), 6),
        "p_model": round(sel_p_sim, 6),
        "p_analytic": round(sel_p_ana, 6),
        "se_ana": round(se_ana, 6),
        "p_low_90": round(p_low_90, 6),
        "p_high_90": round(p_high_90, 6),
        "p_market_fair": round(sel_fair, 6),
        "market_breakeven": round(market_be, 6),
        "edge": round(sel_edge, 6),
        "ev_pct": round(ev * 100.0, 3),
        "dotan_cold_start_passed": dotan_cold_start_ok,
        "dotan_model_combo_passed": dotan_combo_ok,
        "full_kelly_fraction": kelly_eff["full_kelly_fraction"],
        "fractional_kelly_multiplier": kelly_eff["fractional_kelly_multiplier"],
        "kelly_one_fifth_fraction": kelly_eff["kelly_one_fifth_fraction"],
        "recommended_units": kelly_eff["recommended_units"],
        "conviction_score": int(conv["conviction_score"]),
        "conviction": str(conv["conviction_badge"]),
        "decision": decision,
        "gate_reasons": gate_reasons,
        "publishAllowed": False,
        "paper_ledger_only": True,
    }
    if analytic_meta:
        out_rec["analytic_meta"] = dict(analytic_meta)
    if sel_fuse_meta is not None or hmnn_regime_meta is not None:
        out_rec["wave2_calibration_meta"] = {
            "layer1_offset_logit_fuse": sel_fuse_meta,
            "hmnn_regime": dict(hmnn_regime_meta) if hmnn_regime_meta is not None else None,
        }
    return out_rec


def _extract_pinnacle_prop_lookup(
    pinnacle_data: Mapping[str, Any],
) -> Dict[Tuple[str, str], List[Dict[str, Any]]]:
    lookup: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    for row in pinnacle_data.get("player_props") or []:
        if not isinstance(row, Mapping):
            continue
        if str(row.get("category") or "") != "Player Props":
            continue
        desc = to_ascii(row.get("description") or "")
        family = None
        player_raw = ""
        for suffix, fam in PINNACLE_PROP_DESC_SUFFIX_MAP:
            token = f" {suffix}"
            if desc.endswith(token):
                family = fam
                player_raw = desc[: -len(token)].strip()
                break
        if not family or not player_raw:
            continue
        norm_p = normalize_player_name(player_raw)
        if not norm_p:
            continue
        rec = dict(row)
        rec["parsed_player"] = player_raw
        rec["norm_player"] = norm_p
        rec["prop_family"] = family
        lookup.setdefault((norm_p, family), []).append(rec)
    return lookup


def _price_game_stage5_against_pinnacle(
    *,
    game_id: str,
    away_team: str,
    home_team: str,
    kickoff_utc: str,
    packet: Mapping[str, Any],
    sim_result: Mapping[str, Any],
    board: Mapping[str, Any],
    pinnacle_data: Mapping[str, Any],
    home_gp: int,
    away_gp: int,
    player_baselines: Optional[Mapping[str, Mapping[str, Any]]] = None,
) -> Dict[str, Any]:
    """Price Stage 3/4 conserved outputs LAST against real two-sided Pinnacle 487 quotes."""
    matchup = f"{away_team}@{home_team}"
    n_worlds = int(sim_result.get("n_worlds") or 10000)

    twa = sim_result.get("team_world_arrays") or {}
    per_wa = sim_result.get("period_world_arrays") or {}
    pwa = sim_result.get("player_world_arrays") or {}

    h_full = np.asarray(twa.get("home_pts"), dtype=np.float64)
    a_full = np.asarray(twa.get("away_pts"), dtype=np.float64)
    h_q1 = np.asarray((per_wa.get("Q1") or {}).get("home_pts"), dtype=np.float64)
    a_q1 = np.asarray((per_wa.get("Q1") or {}).get("away_pts"), dtype=np.float64)
    h_q2 = np.asarray((per_wa.get("Q2") or {}).get("home_pts"), dtype=np.float64)
    a_q2 = np.asarray((per_wa.get("Q2") or {}).get("away_pts"), dtype=np.float64)

    period_arrays: Dict[str, Tuple[np.ndarray, np.ndarray]] = {
        "FULL": (h_full, a_full),
        "1H": (h_q1 + h_q2, a_q1 + a_q2),
        "1Q": (h_q1, a_q1),
        "2Q": (h_q2, a_q2),
    }

    layers = packet.get("layers") or {}
    l01_s = (layers.get("L01_nba_schedule_and_tipoff") or {}).get("signals") or {}
    l03 = (layers.get("L03_nba_net_rating_and_lrapm") or {}).get("signals") or {}
    l05_s = (layers.get("L05_nba_rest_b2b_travel_altitude") or {}).get("signals") or {}
    l25 = (layers.get("L25_nba_80_rules_interactions_and_treecomp") or {}).get("signals") or {}
    net_diff = float(l03.get("home_net_rtg_adj", 0.0)) - float(l03.get("away_net_rtg_adj", 0.0))
    rules_adj = float(l25.get("rules_80_net_firewall_adjustment", 0.0))

    hmnn_filter = NbaSequentialHMNNFilter()
    hs_state = hmnn_filter.get_state(home_team)
    as_state = hmnn_filter.get_state(away_team)
    hs_state.off_rtg_mean = float(l03.get("home_ortg_adj") or 113.0)
    hs_state.def_rtg_mean = float(l03.get("home_drtg_adj") or 113.0)
    hs_state.games_seen = int(home_gp)
    as_state.off_rtg_mean = float(l03.get("away_ortg_adj") or 113.0)
    as_state.def_rtg_mean = float(l03.get("away_drtg_adj") or 113.0)
    as_state.games_seen = int(away_gp)
    is_h_b2b = bool(l05_s.get("home_is_b2b", False))
    is_a_b2b = bool(l05_s.get("away_is_b2b", False))
    rest_diff_val = float(l05_s.get("rest_days_diff", 0.0))
    hmnn_post = hmnn_filter.predict_game_posterior(
        home_team,
        away_team,
        spread_line=0.0,
        is_home_b2b=is_h_b2b,
        is_away_b2b=is_a_b2b,
        rest_diff=rest_diff_val,
        neutral_site=bool(l01_s.get("neutral_site", False)),
        n_samples=160,
        seed=20261204,
    )
    tip_month = _parse_utc(kickoff_utc).month if kickoff_utc else 12
    seasonal_pool = select_nba_seasonal_pool(
        tip_month,
        is_b2b=(is_h_b2b or is_a_b2b),
        is_altitude=(hmnn_post["regime_head"] == "high_altitude_den_uta"),
    )

    matched_markets = [
        m
        for m in (pinnacle_data.get("markets") or [])
        if isinstance(m, Mapping)
        and normalize_nba_team(m.get("away_team")) == away_team
        and normalize_nba_team(m.get("home_team")) == home_team
        and not bool(m.get("is_alternate", False))
    ]

    evaluations: List[Dict[str, Any]] = []
    for mk in matched_markets:
        p_code = mk.get("period")
        if p_code is None:
            continue
        period = PINNACLE_PERIOD_MAP.get(int(p_code))
        if period not in period_arrays:
            continue
        mtype = str(mk.get("market_type") or "").lower()
        if mtype not in {"spread", "total", "moneyline"}:
            continue

        h_arr, a_arr = period_arrays[period]
        margin = h_arr - a_arr
        tot_arr = h_arr + a_arr
        mu_m = float(np.mean(margin))
        mu_t = float(np.mean(tot_arr))
        sd_m = max(3.5, float(np.std(margin, ddof=1)))
        sd_t = max(3.5, float(np.std(tot_arr, ddof=1)))

        side_a_raw = str(mk.get("side_a") or "").lower()
        side_b_raw = str(mk.get("side_b") or "").lower()
        price_a = mk.get("price_a")
        price_b = mk.get("price_b")
        pts_a = mk.get("points_a")
        pts_b = mk.get("points_b")
        cutoff_at = to_ascii(mk.get("cutoff_at") or "")
        is_full = period == "FULL"

        if mtype == "spread":
            if side_a_raw == "home" and pts_a is not None:
                h_spread = float(pts_a)
                h_odds, a_odds = price_a, price_b
            elif side_b_raw == "home" and pts_b is not None:
                h_spread = float(pts_b)
                h_odds, a_odds = price_b, price_a
            else:
                continue

            p_home = float(np.mean((margin + h_spread) > 0.0))
            p_away = float(np.mean((margin + h_spread) < 0.0))
            p_push = float(np.mean((margin + h_spread) == 0.0))

            if is_full:
                ana = nba_pace_ot_dist(
                    mu_margin=mu_m,
                    mu_total=mu_t,
                    home_spread=h_spread,
                    total_line=round(mu_t * 2.0) / 2.0,
                )
                p_ana_h = float(ana["p_home_cover"])
                p_ana_a = float(ana["p_away_cover"])
            else:
                p_ana_h = 0.5 * (1.0 + math.erf((mu_m + h_spread) / (sd_m * math.sqrt(2.0))))
                p_ana_a = 1.0 - p_ana_h

            causal_bias_h = 0.008 * net_diff + 0.005 * rules_adj
            evaluations.append(
                evaluate_stage5_offer(
                    game_id=game_id,
                    matchup=matchup,
                    kickoff_utc=kickoff_utc,
                    market_group="GAME_LINE",
                    market_name=f"{period}_SPREAD",
                    period=period,
                    line=h_spread,
                    side_a_label=f"{home_team} {h_spread:+.1f}",
                    side_b_label=f"{away_team} {-h_spread:+.1f}",
                    p_sim_a=p_home,
                    p_sim_b=p_away,
                    p_analytic_a=p_ana_h,
                    p_analytic_b=p_ana_a,
                    price_a=h_odds,
                    price_b=a_odds,
                    p_push=p_push,
                    n_worlds=n_worlds,
                    home_games_played=home_gp,
                    away_games_played=away_gp,
                    causal_prior_edge_a=causal_bias_h,
                    causal_prior_edge_b=-causal_bias_h,
                    qualification_tier="PRIMARY_ALPHA" if is_full else "SECONDARY_MONITOR",
                    oos_cleared=is_full,
                    pinnacle_cutoff_at=cutoff_at,
                    use_layer1_offset_logit_fuse=True,
                    offset_fuse_weight=0.25,
                    lineup_confirmed=True,
                    hmnn_regime_meta=hmnn_post,
                )
            )

        elif mtype == "total":
            if side_a_raw == "over" and pts_a is not None:
                tot_line = float(pts_a)
                o_odds, u_odds = price_a, price_b
            elif side_b_raw == "over" and pts_b is not None:
                tot_line = float(pts_b)
                o_odds, u_odds = price_b, price_a
            else:
                continue

            p_over = float(np.mean(tot_arr > tot_line))
            p_under = float(np.mean(tot_arr < tot_line))
            p_push = float(np.mean(tot_arr == tot_line))

            if is_full:
                ana = nba_pace_ot_dist(
                    mu_margin=mu_m,
                    mu_total=mu_t,
                    home_spread=0.0,
                    total_line=tot_line,
                )
                p_ana_o = float(ana["p_over"])
                p_ana_u = float(ana["p_under"])
            else:
                p_ana_o = 1.0 - 0.5 * (1.0 + math.erf((tot_line - mu_t) / (sd_t * math.sqrt(2.0))))
                p_ana_u = 1.0 - p_ana_o

            evaluations.append(
                evaluate_stage5_offer(
                    game_id=game_id,
                    matchup=matchup,
                    kickoff_utc=kickoff_utc,
                    market_group="GAME_LINE",
                    market_name=f"{period}_TOTAL",
                    period=period,
                    line=tot_line,
                    side_a_label=f"OVER {tot_line:.1f}",
                    side_b_label=f"UNDER {tot_line:.1f}",
                    p_sim_a=p_over,
                    p_sim_b=p_under,
                    p_analytic_a=p_ana_o,
                    p_analytic_b=p_ana_u,
                    price_a=o_odds,
                    price_b=u_odds,
                    p_push=p_push,
                    n_worlds=n_worlds,
                    home_games_played=home_gp,
                    away_games_played=away_gp,
                    causal_prior_edge_a=0.0,
                    causal_prior_edge_b=0.0,
                    qualification_tier="PRIMARY_ALPHA" if is_full else "SECONDARY_MONITOR",
                    oos_cleared=is_full,
                    pinnacle_cutoff_at=cutoff_at,
                    use_layer1_offset_logit_fuse=True,
                    offset_fuse_weight=0.25,
                    lineup_confirmed=True,
                    hmnn_regime_meta=hmnn_post,
                )
            )

        elif mtype == "moneyline":
            if side_a_raw == "home":
                h_odds, a_odds = price_a, price_b
            elif side_b_raw == "home":
                h_odds, a_odds = price_b, price_a
            else:
                continue

            p_home_ml = float(np.mean(h_arr > a_arr))
            p_away_ml = float(np.mean(a_arr > h_arr))
            p_tie = float(np.mean(h_arr == a_arr))

            if is_full:
                ana = nba_pace_ot_dist(
                    mu_margin=mu_m,
                    mu_total=mu_t,
                    home_spread=0.0,
                    total_line=round(mu_t * 2.0) / 2.0,
                )
                p_ana_h = float(ana["p_home_ml"])
                p_ana_a = float(ana["p_away_ml"])
            else:
                p_ana_h = 0.5 * (1.0 + math.erf(mu_m / (sd_m * math.sqrt(2.0))))
                p_ana_a = 1.0 - p_ana_h

            causal_bias_h = 0.008 * net_diff + 0.005 * rules_adj
            evaluations.append(
                evaluate_stage5_offer(
                    game_id=game_id,
                    matchup=matchup,
                    kickoff_utc=kickoff_utc,
                    market_group="GAME_LINE",
                    market_name=f"{period}_MONEYLINE",
                    period=period,
                    line=None,
                    side_a_label=f"{home_team} ML",
                    side_b_label=f"{away_team} ML",
                    p_sim_a=p_home_ml,
                    p_sim_b=p_away_ml,
                    p_analytic_a=p_ana_h,
                    p_analytic_b=p_ana_a,
                    price_a=h_odds,
                    price_b=a_odds,
                    p_push=p_tie,
                    n_worlds=n_worlds,
                    home_games_played=home_gp,
                    away_games_played=away_gp,
                    causal_prior_edge_a=causal_bias_h,
                    causal_prior_edge_b=-causal_bias_h,
                    qualification_tier="PRIMARY_ALPHA" if is_full else "SECONDARY_MONITOR",
                    oos_cleared=is_full,
                    pinnacle_cutoff_at=cutoff_at,
                    use_layer1_offset_logit_fuse=True,
                    offset_fuse_weight=0.25,
                    lineup_confirmed=True,
                    hmnn_regime_meta=hmnn_post,
                )
            )

    # Price matched Pinnacle 487 player props against conserved simulated player arrays
    # AND genuine independent causal NBA-02 analytic Negative-Binomial survival
    l02_sig = (layers.get("L02_nba_pace_and_four_factors_prior") or {}).get("signals") or {}
    l17_sig = (layers.get("L17_nba_player_vs_scheme_shot_zones") or {}).get("signals") or {}
    expected_pace = float(
        l02_sig.get("expected_game_pace") or sim_result.get("expected_pace") or 98.5
    )
    pace_ratio = float(np.clip(expected_pace / 98.5, 0.80, 1.25))

    p_summary_map = sim_result.get("player_summary") or {}
    eff_baselines = player_baselines or {}

    prop_lookup = _extract_pinnacle_prop_lookup(pinnacle_data)
    for side_key in ("home", "away"):
        opp_side = "away" if side_key == "home" else "home"
        opp_drtg = float(l03.get(f"{opp_side}_drtg_adj") or 112.5)
        opp_efg = float(l02_sig.get(f"{opp_side}_opp_efg_pct") or 0.535)
        opp_tov = float(l02_sig.get(f"{opp_side}_tov_pct") or 0.138)
        diet = l17_sig.get(f"{side_key}_5zone_shot_diet") or {}
        shot_qual = float(diet.get("shot_quality_avg") or 1.075)
        zone_factor = float(np.clip(shot_qual / 1.075, 0.90, 1.10))

        scoring_matchup_ratio = float(
            np.clip(
                (opp_drtg / 112.5) * (0.5 + 0.5 * zone_factor) * (0.5 + 0.5 * (opp_efg / 0.535)),
                0.84,
                1.18,
            )
        )
        reb_matchup_ratio = float(
            np.clip((1.0 - opp_efg) / max(0.35, 1.0 - 0.535), 0.85, 1.15)
        )
        play_matchup_ratio = float(
            np.clip(0.5 * (opp_drtg / 112.5) + 0.5 * (opp_tov / 0.138), 0.85, 1.15)
        )
        matchup_ratio_by_fam = {
            "PTS": scoring_matchup_ratio,
            "3PM": scoring_matchup_ratio,
            "PRA": scoring_matchup_ratio,
            "PR": scoring_matchup_ratio,
            "PA": scoring_matchup_ratio,
            "REB": reb_matchup_ratio,
            "RA": reb_matchup_ratio,
            "AST": play_matchup_ratio,
            "STL": play_matchup_ratio,
            "BLK": play_matchup_ratio,
            "TOV": play_matchup_ratio,
        }

        summary_min_lookup: Dict[str, float] = {}
        for row in p_summary_map.get(side_key) or []:
            rn = normalize_player_name(str(row.get("player") or row.get("player_name") or ""))
            if rn and row.get("min") is not None:
                summary_min_lookup[rn] = float(row["min"])

        side_dict = pwa.get(side_key) or {}
        for pname, pstats in side_dict.items():
            norm_p = normalize_player_name(pname)
            if not norm_p:
                continue
            pts_arr = np.asarray(pstats["pts"], dtype=np.float64)
            reb_arr = np.asarray(pstats["reb"], dtype=np.float64)
            ast_arr = np.asarray(pstats["ast"], dtype=np.float64)
            fg3m_arr = np.asarray(pstats["fg3m"], dtype=np.float64)
            stl_arr = np.asarray(pstats.get("stl", np.zeros_like(pts_arr)), dtype=np.float64)
            blk_arr = np.asarray(pstats.get("blk", np.zeros_like(pts_arr)), dtype=np.float64)
            tov_arr = np.asarray(pstats.get("tov", np.zeros_like(pts_arr)), dtype=np.float64)
            if "min" in pstats and pstats["min"] is not None:
                expected_min = float(np.mean(np.asarray(pstats["min"], dtype=np.float64)))
            else:
                expected_min = float(summary_min_lookup.get(norm_p, 24.0))

            hist_rec = eff_baselines.get(norm_p)
            has_hist_min = bool(
                hist_rec
                and int(hist_rec.get("games_n", 0)) >= 3
                and float(hist_rec.get("baseline_min", 0.0)) > 0.0
            )
            baseline_min = (
                float(hist_rec["baseline_min"])
                if has_hist_min
                else max(8.0, expected_min * 0.96)
            )
            minutes_ratio = float(np.clip(expected_min / max(4.0, baseline_min), 0.35, 1.85))

            fam_map = {
                "PTS": pts_arr,
                "REB": reb_arr,
                "AST": ast_arr,
                "3PM": fg3m_arr,
                "STL": stl_arr,
                "BLK": blk_arr,
                "TOV": tov_arr,
                "PRA": pts_arr + reb_arr + ast_arr,
                "PR": pts_arr + reb_arr,
                "PA": pts_arr + ast_arr,
                "RA": reb_arr + ast_arr,
            }
            for fam, arr in fam_map.items():
                quotes = prop_lookup.get((norm_p, fam)) or []
                if not quotes:
                    continue
                q = quotes[0]
                if q.get("points_a") is None:
                    continue
                line_val = float(q["points_a"])
                side_a_s = str(q.get("side_a") or "").lower()
                if side_a_s == "over":
                    o_odds, u_odds = q.get("price_a"), q.get("price_b")
                else:
                    o_odds, u_odds = q.get("price_b"), q.get("price_a")

                p_over_mc = float(np.mean(arr > line_val))
                p_under_mc = float(np.mean(arr < line_val))
                p_push_mc = float(np.mean(arr == line_val))

                hist_fam_arr = hist_rec.get(fam) if has_hist_min and hist_rec else None
                if (
                    hist_fam_arr is not None
                    and len(hist_fam_arr) >= 3
                    and float(np.mean(hist_fam_arr)) > 0.0
                ):
                    ana_base = np.asarray(hist_fam_arr, dtype=np.float64)
                    ana_source = "causal_player_box_nb_survival"
                    causal_n = int(len(ana_base))
                else:
                    ana_base = arr
                    ana_source = "sim_array_nba02_scaled_fallback"
                    causal_n = 0

                fam_matchup_ratio = float(matchup_ratio_by_fam.get(fam, scoring_matchup_ratio))
                surv = evaluate_nba_prop_survival_nba02(
                    base_samples=ana_base,
                    line=line_val,
                    pace_ratio=pace_ratio,
                    matchup_ratio=fam_matchup_ratio,
                    minutes_ratio=minutes_ratio,
                    is_binary_event=False,
                )
                tier_spec = PROP_FAMILY_QUALIFICATION_TIERS.get(
                    fam, {"tier": "SECONDARY_MONITOR", "default_oos_cleared": False}
                )
                tier_label = str(tier_spec["tier"])
                fam_oos = bool(tier_spec.get("default_oos_cleared", False))

                evaluations.append(
                    evaluate_stage5_offer(
                        game_id=game_id,
                        matchup=matchup,
                        kickoff_utc=kickoff_utc,
                        market_group="PLAYER_PROP",
                        market_name=f"{pname} {fam}",
                        period="FULL",
                        line=line_val,
                        side_a_label=f"{pname} {fam} OVER {line_val}",
                        side_b_label=f"{pname} {fam} UNDER {line_val}",
                        p_sim_a=p_over_mc,
                        p_sim_b=p_under_mc,
                        p_analytic_a=float(surv["p_over"]),
                        p_analytic_b=float(surv["p_under"]),
                        price_a=o_odds,
                        price_b=u_odds,
                        p_push=p_push_mc,
                        n_worlds=n_worlds,
                        home_games_played=home_gp,
                        away_games_played=away_gp,
                        causal_prior_edge_a=0.0,
                        causal_prior_edge_b=0.0,
                        qualification_tier=tier_label,
                        oos_cleared=fam_oos,
                        pinnacle_cutoff_at=to_ascii(q.get("cutoff_at") or ""),
                        player_name=pname,
                        prop_family=fam,
                        analytic_meta={
                            "analytic_source": ana_source,
                            "analytic_method": str(surv.get("method") or ""),
                            "causal_games_n": causal_n,
                            "pace_ratio": round(pace_ratio, 4),
                            "matchup_ratio": round(fam_matchup_ratio, 4),
                            "minutes_ratio": round(minutes_ratio, 4),
                        },
                        use_layer1_offset_logit_fuse=True,
                        offset_fuse_weight=0.25,
                        lineup_confirmed=True,
                        hmnn_regime_meta=hmnn_post,
                    )
                )

    paper_candidates = [e for e in evaluations if e["decision"] == "PAPER_PLAY"]
    quarantined_divergence = [
        e for e in evaluations if e["decision"] == "PASS_MODEL_DIVERGENCE_AUDIT"
    ]
    heavy_juice_rejected = [
        e for e in evaluations if e["decision"] == "PASS_HEAVY_JUICE_FIREWALL"
    ]

    return {
        "pinnacle_source": to_ascii(pinnacle_data.get("source") or "pinnacle_arcadia_487"),
        "pinnacle_fetched_at_utc": to_ascii(pinnacle_data.get("fetched_at_utc") or ""),
        "priced_offers_count": len(evaluations),
        "paper_candidates_count": len(paper_candidates),
        "divergence_quarantined_count": len(quarantined_divergence),
        "heavy_juice_rejected_count": len(heavy_juice_rejected),
        "wave2_offset_logit_fuse_enabled": True,
        "wave2_seasonal_pool": seasonal_pool,
        "wave2_hmnn_posterior": hmnn_post,
        "evaluations": evaluations,
    }


def select_slate_paper_plays(
    all_evaluations: Sequence[Mapping[str, Any]],
    *,
    slate_date: str,
    frozen_at_utc: str,
    max_per_game: int = MAX_PLAYS_PER_GAME,
    max_per_slate: int = MAX_PLAYS_PER_SLATE,
    historical_oos_passed: Optional[bool] = None,
    live_pinnacle_487_paper_n: Optional[int] = None,
    live_pinnacle_487_sample_passed: bool = False,
) -> Dict[str, Any]:
    """
    Enforce <= 1 play/game, max 3/slate, Merkle pre-tipoff commitment, and
    the fail-closed TIER_B gate (`publish_official_picks_allowed = False` until
    BOTH historical OOS AND live Pinnacle 487 n >= 150 closing-line paper sample pass).
    """
    eff_hist_oos = (
        _resolve_historical_nba_oos_passed()
        if historical_oos_passed is None
        else bool(historical_oos_passed)
    )
    if live_pinnacle_487_paper_n is None:
        paper_n = _count_settled_live_pinnacle_487_paper_picks()
    else:
        paper_n = int(live_pinnacle_487_paper_n)

    tier_a_unlocked = bool(
        eff_hist_oos
        and live_pinnacle_487_sample_passed
        and paper_n >= MIN_LIVE_PINNACLE_487_PAPER_N
    )
    readiness_tier = TIER_A_READINESS_LABEL if tier_a_unlocked else TIER_B_READINESS_LABEL
    publish_allowed = bool(tier_a_unlocked)
    paper_ledger_only = not tier_a_unlocked

    eligible = [dict(ev) for ev in all_evaluations if ev.get("decision") == "PAPER_PLAY"]
    # Rank strictly by conservative credible margin (p_low_90 - market_breakeven), then edge
    eligible.sort(
        key=lambda ev: (
            float(ev.get("p_low_90") or 0.0) - float(ev.get("market_breakeven") or 1.0),
            float(ev.get("edge") or 0.0),
        ),
        reverse=True,
    )

    selected: List[Dict[str, Any]] = []
    volume_capped: List[Dict[str, Any]] = []
    game_counts: Dict[str, int] = {}

    for ev in eligible:
        gid = str(ev.get("gameId") or "")
        cur_game_n = game_counts.get(gid, 0)
        if cur_game_n >= max_per_game or len(selected) >= max_per_slate:
            capped = dict(ev)
            capped["decision"] = "PASS_VOLUME_CAP"
            capped["gate_reasons"] = list(capped.get("gate_reasons") or []) + [
                f"VOLUME_CAP_GAME_{cur_game_n}_SLATE_{len(selected)}"
            ]
            capped["recommended_units"] = 0.0
            capped["kelly_one_fifth_fraction"] = 0.0
            capped["publishAllowed"] = False
            capped["paper_ledger_only"] = True
            volume_capped.append(capped)
            continue

        play = dict(ev)
        play["publishAllowed"] = publish_allowed
        play["paper_ledger_only"] = paper_ledger_only
        play["readiness_tier"] = readiness_tier
        play["grade"] = "OFFICIAL_TIER_A" if publish_allowed else "PAPER_TIER_B"
        play["lockLine"] = play.get("line") if play.get("line") is not None else "ML"
        play["lockPrice"] = play.get("american_odds")
        selected.append(play)
        game_counts[gid] = cur_game_n + 1

    merkle_commitment = build_merkle_slate_commitment(
        sniper_plays=selected,
        frozen_at_utc=frozen_at_utc,
        slate_key=f"nba_sniper_card_{slate_date}",
    )

    return {
        "slate_date": slate_date,
        "frozen_at_utc": frozen_at_utc,
        "readiness_tier": readiness_tier,
        "publish_official_picks_allowed": publish_allowed,
        "paper_ledger_only": paper_ledger_only,
        "tier_b_gate_status": {
            "historical_oos_passed": bool(eff_hist_oos),
            "live_pinnacle_487_paper_n": paper_n,
            "live_pinnacle_487_min_n_required": MIN_LIVE_PINNACLE_487_PAPER_N,
            "live_pinnacle_487_sample_passed": bool(
                live_pinnacle_487_sample_passed and paper_n >= MIN_LIVE_PINNACLE_487_PAPER_N
            ),
            "unlocked": tier_a_unlocked,
        },
        "volume_caps": {
            "max_plays_per_game": max_per_game,
            "max_plays_per_slate": max_per_slate,
            "selected_count": len(selected),
            "volume_capped_count": len(volume_capped),
        },
        "selected_paper_plays": selected,
        "volume_capped_candidates": volume_capped,
        "merkle_commitment": merkle_commitment,
    }


def _render_slate_markdown_dossier(
    summary: Mapping[str, Any],
    game_dossiers: Sequence[Mapping[str, Any]],
    stage0_truth: Mapping[str, Any],
) -> str:
    """Render pure 7-bit ASCII human basketball slate dossier (integer XX/100, zero % badges)."""
    slate_date = summary["slate_date"]
    gate = summary["stage5_slate_selection"]
    lines: List[str] = [
        f"# NBA Slate Research Dossier - {slate_date}",
        "",
        "## Readiness & Paper Ledger Status",
        f"- Readiness Tier: `{gate['readiness_tier']}`",
        f"- Official Publishing Enabled: `{gate['publish_official_picks_allowed']}`",
        f"- Paper Ledger Only: `{gate['paper_ledger_only']}`",
        (
            f"- Paper Calibration Progress: {gate['tier_b_gate_status']['live_pinnacle_487_paper_n']}"
            f" of {gate['tier_b_gate_status']['live_pinnacle_487_min_n_required']} live closing-line"
            " paper picks settled"
        ),
        f"- Games Evaluated: {summary['games_completed_count']} / {summary['games_total_count']}",
        "- Injury & Roster Provenance: Source: Official NBA 15-min Injury Report PDF & ESPN Injuries (2026-27 active rosters)",
        f"- Pre-Tipoff Freeze (UTC): `{gate['frozen_at_utc']}`",
        f"- Merkle Root (`{gate['merkle_commitment']['slateKey']}`): `{gate['merkle_commitment']['merkle_root']}`",
        "",
        "## Paper Sniper Card Selections (Max 1 Per Game, Max 3 Per Slate)",
        "",
    ]

    selected = gate.get("selected_paper_plays") or []
    if not selected:
        lines.append("- No plays cleared all selection gates tonight. Disciplined PASS across the slate.")
    else:
        for idx, p in enumerate(selected, start=1):
            odds_s = f"+{p['american_odds']}" if int(p["american_odds"]) > 0 else str(p["american_odds"])
            edge_cents = round(float(p["edge"]) * 100.0, 2)
            lines.append(
                f"{idx}. **{p['matchup']}** - {p['selection']} ({odds_s}) | "
                f"Conviction: `{p['conviction']}` | "
                f"Edge: +{edge_cents:.2f} cents per dollar | "
                f"Suggested Paper Stake: {p['recommended_units']:.2f}u (one-fifth fractional Kelly) | "
                f"Status: `PAPER_LEDGER_ONLY`"
            )
    lines.append("")
    lines.append("## Game-by-Game Basketball Breakdown")
    lines.append("")

    for gd in game_dossiers:
        s0 = gd["stage0_roster_gate"]
        s2 = gd["stage2_simulation"]
        s34 = gd["stage3_4_conserved_board"]
        s5 = gd["stage5_pinnacle_487"]
        away = gd["away_team"]
        home = gd["home_team"]
        lines.append(f"### {away} at {home} (Tipoff: {gd['kickoff_utc']})")
        lines.append(
            f"- Projected Score: {away} {s2['expected_away_pts']:.1f} - "
            f"{home} {s2['expected_home_pts']:.1f} (Total {s2['expected_total']:.1f}, "
            f"Home Margin {s2['expected_margin']:+.1f}, Pace {s2['expected_pace']:.1f})"
        )
        full_p = (s34.get("period_derivatives") or {}).get("FULL") or {}
        full_spread_conv = ((full_p.get("markets") or {}).get("spread") or {}).get("conviction_badge", "50/100")
        full_total_conv = ((full_p.get("markets") or {}).get("total") or {}).get("conviction_badge", "50/100")
        lines.append(
            f"- Full-Game Side Conviction: `{full_spread_conv}` | Total Conviction: `{full_total_conv}`"
        )
        lines.append(
            f"- Stage-0 Availability Check: {len(s0['away_excluded_players'])} {away} out/excluded, "
            f"{len(s0['home_excluded_players'])} {home} out/excluded, "
            f"{len(s0['questionable_returners'])} active questionable returners tracked "
            "(Source: Official NBA 15-min Injury Report PDF & ESPN Injuries (2026-27 active rosters))"
        )
        if s0["away_excluded_players"]:
            lines.append(
                "- " + away + " Out/Excluded: " + ", ".join(f"{nm} (OUT)" for nm in s0["away_excluded_players"][:6])
            )
        if s0["home_excluded_players"]:
            lines.append(
                "- " + home + " Out/Excluded: " + ", ".join(f"{nm} (OUT)" for nm in s0["home_excluded_players"][:6])
            )
        lines.append(
            f"- Pinnacle Offers Evaluated: {s5['priced_offers_count']} | "
            f"Paper Candidates: {s5['paper_candidates_count']} | "
            f"Divergence Quarantined: {s5['divergence_quarantined_count']}"
        )
        lines.append(f"- Receipt Lineage (Stage 5): `{gd['cryptographic_receipt_chain']['stage5_receipt_sha256']}`")
        lines.append("")

    md_text = to_ascii("\n".join(lines).rstrip() + "\n")
    assert_public_basketball_copy(md_text, field_name="nba_slate_dossier_md")
    assert_zero_nba_roster_contamination(
        md_text,
        stage0_truth,
        context_label=f"nba_slate_dossier_md:{slate_date}",
        enforce_allowlist=False,
    )
    return md_text


def run_nba_connected_game_workflow(
    *,
    slate_date: Optional[str] = None,
    as_of_utc: Optional[str] = None,
    n_worlds: int = 10000,
    seed: int = 20261202,
    use_cache: bool = True,
    only_matchups: Optional[Sequence[str]] = None,
    scoreboard_data: Optional[Mapping[str, Any]] = None,
    stage0_truth: Optional[Mapping[str, Any]] = None,
    pinnacle_data: Optional[Mapping[str, Any]] = None,
    n_bootstrap: int = 1000,
    bca_max_rows: int = 500,
    write_outputs: bool = True,
    engine_out_dir: Path = DATA_ENGINE_NBA_DIR,
    docs_root_dir: Path = DOCS_RESEARCH_DIR,
    feeds_root_dir: Path = BRAIN_FEEDS_DIR,
    stage0_out_dir: Optional[Path] = None,
    historical_oos_passed: Optional[bool] = None,
    live_pinnacle_487_paper_n: Optional[int] = None,
    live_pinnacle_487_sample_passed: bool = False,
    allow_started_games: bool = False,
) -> Dict[str, Any]:
    """Execute full 6-stage NBA Connected Game Workflow across tonight's NBA slate."""
    now_utc = datetime.now(timezone.utc)
    eff_slate_date = slate_date or _default_slate_date(now_utc)
    yyyymmdd = eff_slate_date.replace("-", "")

    # Slate discovery (ESPN free-first primary)
    eff_scoreboard = (
        dict(scoreboard_data)
        if scoreboard_data is not None
        else fetch_espn_scoreboard(date_yyyymmdd=yyyymmdd if slate_date else None, use_cache=use_cache)
    )
    raw_events = list(eff_scoreboard.get("events") or [])
    if not raw_events:
        raise RuntimeError(f"No NBA scoreboard events found for slate_date={eff_slate_date}")

    wanted_set = {m.strip().upper() for m in (only_matchups or []) if m.strip()}
    selected_events: List[Dict[str, Any]] = []
    for ev in raw_events:
        away = normalize_nba_team(ev.get("away_team"))
        home = normalize_nba_team(ev.get("home_team"))
        if not away or not home:
            continue
        state = str(ev.get("status_state") or "pre").lower()
        if not allow_started_games and state != "pre":
            continue
        key = f"{away}@{home}"
        if wanted_set and key not in wanted_set:
            continue
        selected_events.append(
            {
                "event_id": to_ascii(str(ev.get("event_id") or f"{yyyymmdd}_{away}_{home}")),
                "away_team": away,
                "home_team": home,
                "matchup": key,
                "tipoff_utc": _utc_iso(_parse_utc(ev.get("date"))),
                "status_state": state,
            }
        )

    if not selected_events:
        raise RuntimeError(f"No eligible pre-tipoff NBA games found on slate_date={eff_slate_date}")

    selected_events.sort(key=lambda g: (g["tipoff_utc"], g["matchup"]))
    earliest_tip_dt = _parse_utc(selected_events[0]["tipoff_utc"])
    if as_of_utc is not None:
        base_as_of_dt = _parse_utc(as_of_utc)
    else:
        base_as_of_dt = min(now_utc, earliest_tip_dt - timedelta(minutes=5))
    frozen_at_dt = min(base_as_of_dt, earliest_tip_dt - timedelta(seconds=60))
    frozen_at_iso = _utc_iso(frozen_at_dt)
    as_of_iso = _utc_iso(base_as_of_dt)

    # Stage 0: Roster, Official Injury PDF, Prop-Board & CRC Sheaf Integrity
    eff_stage0 = (
        dict(stage0_truth)
        if stage0_truth is not None
        else build_and_write_stage0_truth(
            slate_date=eff_slate_date,
            use_cache=use_cache,
            output_dir=stage0_out_dir,
            write_files=bool(write_outputs),
        )
    )
    stage0_sha = str(eff_stage0.get("stage0_receipt_sha256") or "")
    if len(stage0_sha) != 64:
        stage0_sha = _sha256_canonical(eff_stage0)
    clean_stage0_for_l09 = _sanitize_stage0_for_pre_stage5(eff_stage0)

    # Fetch Pinnacle Arcadia League 487 ONCE for Stage 5 (strictly after Stages 1..4 per game)
    eff_pinnacle = (
        dict(pinnacle_data)
        if pinnacle_data is not None
        else fetch_pinnacle_nba_markets(use_cache=use_cache)
    )
    player_baselines = _load_causal_player_game_logs(eff_slate_date)

    scratched_recs = list(eff_stage0.get("scratched_player_records") or []) + list(
        eff_stage0.get("doubtful_player_records") or []
    )
    book_pulled_recs = list(eff_stage0.get("book_pulled_stars") or [])
    q_returner_recs = list(eff_stage0.get("questionable_returners") or [])

    game_dossiers: List[Dict[str, Any]] = []
    all_stage5_evaluations: List[Dict[str, Any]] = []

    for g_idx, gmeta in enumerate(selected_events):
        gid = gmeta["event_id"]
        away = gmeta["away_team"]
        home = gmeta["home_team"]
        tipoff_iso = gmeta["tipoff_utc"]
        game_seed = int(seed) + g_idx * 101

        # Stage 1: 26-layer context packet (L01..L25 strictly zero-bookmaker, pure_coach_first=True)
        packet = build_nba_26_layer_context_packet(
            away_team=away,
            home_team=home,
            tipoff_utc=tipoff_iso,
            as_of=as_of_iso,
            game_id=gid,
            pure_coach_first=True,
            market_weight=0.0,
            game_ctx={"stage0_truth": clean_stage0_for_l09},
            validate=True,
        )
        layers_l01_l25 = {
            k: v
            for k, v in (packet.get("layers") or {}).items()
            if k != "L26_nba_market_price_check_last"
        }
        l01_l25_digest = assert_zero_bookmaker_contamination_pre_stage5(
            layers_l01_l25, path=f"{away}@{home}.layers_l01_l25"
        )
        stage1_sha = _sha256_canonical(
            {
                "parent_stage0_receipt_sha256": stage0_sha,
                "packet_id": packet["packet_id"],
                "game_id": gid,
                "as_of": as_of_iso,
                "kickoff_utc": tipoff_iso,
                "layers_l01_l25_sha256": l01_l25_digest,
            }
        )

        # Stage 2: 10,000 paired antithetic + Rizzo CV worlds (strictly zero-bookmaker)
        sim_result = simulate_nba_game_10k_worlds(
            packet,
            stage0_truth=eff_stage0,
            n_worlds=int(n_worlds),
            seed=game_seed,
            strip_l26=True,
            enforce_allowlist=False,
        )
        fga_adj = _rebalance_conserved_pace_fga(sim_result, packet)
        stage2_sha = _sha256_canonical(
            {
                "parent_stage1_receipt_sha256": stage1_sha,
                "sim_internal_stage2_sha256": sim_result["stage2_receipt_sha256"],
                "zero_bookmaker_seal_sha256": sim_result["zero_bookmaker_seal_sha256"],
                "n_worlds": sim_result["n_worlds"],
                "expected_home_pts": sim_result["expected_home_pts"],
                "expected_away_pts": sim_result["expected_away_pts"],
                "expected_total": sim_result["expected_total"],
                "expected_margin": sim_result["expected_margin"],
                "conservation_max_abs_err": sim_result["conservation_max_abs_err"],
                "fga_pace_conserved_adjustment": fga_adj,
            }
        )

        # Stage 3/4: Conserved 360-degree board (Filipe < 1e-6, strict [78.0, 98.0] norm, 7 periods, 20 props)
        board = build_nba_360_board(
            sim_worlds=sim_result,
            game_context=packet,
            market_lines=None,
            n_worlds=int(n_worlds),
            n_bootstrap=int(n_bootstrap),
            bca_max_rows=int(bca_max_rows),
            seed=game_seed,
        )
        filipe_audit = board["filipe_conservation_audit"]

        if not filipe_audit["passed"] or float(filipe_audit["overall_max_abs_err"]) >= 1e-6:
            raise RuntimeError(
                f"Filipe conservation gate failed on {away}@{home}: {filipe_audit}"
            )
        stage3_4_sha = _sha256_canonical(
            {
                "parent_stage2_receipt_sha256": stage2_sha,
                "filipe_overall_max_abs_err": filipe_audit["overall_max_abs_err"],
                "period_derivatives_keys": sorted((board.get("period_derivatives") or {}).keys()),
                "prop_families_count": board["player_props"]["prop_families_count"],
                "sgp_publish_enabled": board["sgp_research_matrix"]["sgp_publish_enabled"],
            }
        )

        # Stage 5: Price LAST against real two-sided Pinnacle Arcadia League 487
        l03_sig = (layers_l01_l25.get("L03_nba_net_rating_and_lrapm") or {}).get("signals") or {}
        l01_sig = (layers_l01_l25.get("L01_nba_schedule_and_tipoff") or {}).get("signals") or {}
        home_gp = int(l03_sig.get("home_games_played") or (0 if l01_sig.get("cold_start_8g_quarantine_flag") else 20))
        away_gp = int(l03_sig.get("away_games_played") or (0 if l01_sig.get("cold_start_8g_quarantine_flag") else 20))

        stage5_game = _price_game_stage5_against_pinnacle(
            game_id=gid,
            away_team=away,
            home_team=home,
            kickoff_utc=tipoff_iso,
            packet=packet,
            sim_result=sim_result,
            board=board,
            pinnacle_data=eff_pinnacle,
            home_gp=home_gp,
            away_gp=away_gp,
            player_baselines=player_baselines,
        )
        stage5_sha = _sha256_canonical(
            {
                "parent_stage3_4_receipt_sha256": stage3_4_sha,
                "pinnacle_source": stage5_game["pinnacle_source"],
                "priced_offers_count": stage5_game["priced_offers_count"],
                "evaluations": stage5_game["evaluations"],
            }
        )
        all_stage5_evaluations.extend(stage5_game["evaluations"])

        away_excl = sorted(
            {
                to_ascii(r.get("name") or "")
                for r in scratched_recs + book_pulled_recs
                if normalize_nba_team(r.get("team")) == away and to_ascii(r.get("name") or "")
            }
        )
        home_excl = sorted(
            {
                to_ascii(r.get("name") or "")
                for r in scratched_recs + book_pulled_recs
                if normalize_nba_team(r.get("team")) == home and to_ascii(r.get("name") or "")
            }
        )
        game_q_ret = [
            to_ascii(r.get("name") or "")
            for r in q_returner_recs
            if normalize_nba_team(r.get("team")) in {away, home} and to_ascii(r.get("name") or "")
        ]

        # Compact period summary for dossier JSON (excludes raw 10k arrays for clean storage)
        compact_periods = {
            p_name: {
                "home_mean_pts": pdata["home_mean_pts"],
                "away_mean_pts": pdata["away_mean_pts"],
                "home_win_prob": pdata["home_win_prob"],
                "away_win_prob": pdata["away_win_prob"],
                "total_quantiles": pdata["total_quantiles"],
                "margin_home_quantiles": pdata["margin_home_quantiles"],
                "spread_conviction": pdata["markets"]["spread"]["conviction_badge"],
                "total_conviction": pdata["markets"]["total"]["conviction_badge"],
            }
            for p_name, pdata in (board.get("period_derivatives") or {}).items()
        }

        chain = {
            "stage0_receipt_sha256": stage0_sha,
            "parent_stage0_receipt_sha256": stage0_sha,
            "stage1_receipt_sha256": stage1_sha,
            "parent_stage1_receipt_sha256": stage1_sha,
            "stage2_receipt_sha256": stage2_sha,
            "parent_stage2_receipt_sha256": stage2_sha,
            "stage3_4_receipt_sha256": stage3_4_sha,
            "parent_stage3_4_receipt_sha256": stage3_4_sha,
            "stage5_receipt_sha256": stage5_sha,
        }
        l26_stripped_flag = bool(sim_result.get("l26_stripped", True))
        dossier_obj: Dict[str, Any] = {
            "schema": "gse_nba_connected_workflow_dossier_v1",
            "sport": "NBA",
            "slate_date": eff_slate_date,
            "game_id": gid,
            "away_team": away,
            "home_team": home,
            "matchup": f"{away}@{home}",
            "as_of_utc": as_of_iso,
            "kickoff_utc": tipoff_iso,
            "oddsApiRequired": False,
            "l26_stripped": l26_stripped_flag,
            "zero_bookmaker_seal_sha256": sim_result["zero_bookmaker_seal_sha256"],
            "stage0_roster_gate": {
                "stage0_receipt_sha256": stage0_sha,
                "sheaf_summary": (eff_stage0.get("sheaf_audit") or {}).get("summary") or {},
                "away_excluded_players": away_excl,
                "home_excluded_players": home_excl,
                "questionable_returners": game_q_ret,
                "scratched_players": eff_stage0.get("scratched_players") or [],
                "doubtful_players": eff_stage0.get("doubtful_players") or [],
                "book_pulled_star_names": eff_stage0.get("book_pulled_star_names") or [],
            },
            "stage1_26_layer_context": {
                "parent_stage0_receipt_sha256": stage0_sha,
                "stage1_receipt_sha256": stage1_sha,
                "packet_id": packet["packet_id"],
                "layers_l01_l25_zero_bookmaker_sha256": l01_l25_digest,
                "l01_schedule": l01_sig,
                "l03_efficiency": l03_sig,
                "l07_referee_crew": (layers_l01_l25.get("L07_nba_three_referee_crew_eb") or {}).get("signals") or {},
                "l25_rules_firewall": (layers_l01_l25.get("L25_nba_80_rules_interactions_and_treecomp") or {}).get("signals") or {},
                "l26_mode": "pure_coach_first_weight_0.0",
            },
            "stage2_simulation": {
                "parent_stage1_receipt_sha256": stage1_sha,
                "stage2_receipt_sha256": stage2_sha,
                "sim_internal_stage2_sha256": sim_result["stage2_receipt_sha256"],
                "zero_bookmaker_seal_sha256": sim_result["zero_bookmaker_seal_sha256"],
                "l26_stripped": l26_stripped_flag,
                "n_worlds": sim_result["n_worlds"],
                "seed": game_seed,
                "expected_pace": sim_result["zero_bookmaker_priors"]["expected_pace"],
                "expected_home_pts": sim_result["expected_home_pts"],
                "expected_away_pts": sim_result["expected_away_pts"],
                "expected_total": sim_result["expected_total"],
                "expected_margin": sim_result["expected_margin"],
                "home_win_prob": sim_result["home_win_prob"],
                "away_win_prob": sim_result["away_win_prob"],
                "ot_rate": sim_result["ot_rate"],
                "kl_sim_vs_analytic_nats": sim_result["kl_sim_vs_analytic_nats"],
                "conservation_max_abs_err": sim_result["conservation_max_abs_err"],
                "player_summary": sim_result["player_summary"],
            },
            "stage3_4_conserved_board": {
                "parent_stage2_receipt_sha256": stage2_sha,
                "stage3_4_receipt_sha256": stage3_4_sha,
                "filipe_conservation_audit": filipe_audit,
                "period_derivatives": compact_periods,
                "prop_families_supported": board["player_props"]["prop_families_supported"],
                "prop_families_count": board["player_props"]["prop_families_count"],
                "total_prop_offers": board["player_props"]["total_prop_offers"],
                "sgp_research_matrix_status": {
                    "research_tag": board["sgp_research_matrix"]["research_tag"],
                    "sgp_publish_enabled": board["sgp_research_matrix"]["sgp_publish_enabled"],
                    "publishAllowed": board["sgp_research_matrix"]["publishAllowed"],
                },
            },
            "stage5_pinnacle_487": {
                "parent_stage3_4_receipt_sha256": stage3_4_sha,
                "stage5_receipt_sha256": stage5_sha,
                **stage5_game,
            },
            "cryptographic_receipt_chain": chain,
        }
        game_dossiers.append(dossier_obj)

    slate_selection = select_slate_paper_plays(
        all_stage5_evaluations,
        slate_date=eff_slate_date,
        frozen_at_utc=frozen_at_iso,
        historical_oos_passed=historical_oos_passed,
        live_pinnacle_487_paper_n=live_pinnacle_487_paper_n,
        live_pinnacle_487_sample_passed=live_pinnacle_487_sample_passed,
    )

    for dossier_obj in game_dossiers:
        dossier_obj["readiness_tier"] = slate_selection["readiness_tier"]
        dossier_obj["publish_official_picks_allowed"] = slate_selection["publish_official_picks_allowed"]
        dossier_obj["paper_ledger_only"] = slate_selection["paper_ledger_only"]
        dossier_obj["stage5_pinnacle_487"]["readiness_tier"] = slate_selection["readiness_tier"]
        dossier_obj["stage5_pinnacle_487"]["publish_official_picks_allowed"] = slate_selection[
            "publish_official_picks_allowed"
        ]
        dossier_obj["master_bundle_sha256"] = _sha256_canonical(dossier_obj)

    summary: Dict[str, Any] = {
        "schema": "gse_nba_connected_workflow_summary_v1",
        "sport": "NBA",
        "slate_date": eff_slate_date,
        "generated_at_utc": _utc_iso(now_utc),
        "as_of_utc": as_of_iso,
        "oddsApiRequired": False,
        "readiness_tier": slate_selection["readiness_tier"],
        "publish_official_picks_allowed": slate_selection["publish_official_picks_allowed"],
        "paper_ledger_only": slate_selection["paper_ledger_only"],
        "n_worlds_per_game": int(n_worlds),
        "games_total_count": len(selected_events),
        "games_completed_count": len(game_dossiers),
        "stage0_receipt_sha256": stage0_sha,
        "pinnacle_source": to_ascii(eff_pinnacle.get("source") or "pinnacle_arcadia_487"),
        "stage5_slate_selection": slate_selection,
        "games": [
            {
                "game_id": gd["game_id"],
                "matchup": gd["matchup"],
                "kickoff_utc": gd["kickoff_utc"],
                "expected_away_pts": gd["stage2_simulation"]["expected_away_pts"],
                "expected_home_pts": gd["stage2_simulation"]["expected_home_pts"],
                "expected_total": gd["stage2_simulation"]["expected_total"],
                "expected_margin": gd["stage2_simulation"]["expected_margin"],
                "expected_pace": gd["stage2_simulation"]["expected_pace"],
                "filipe_max_abs_err": gd["stage3_4_conserved_board"]["filipe_conservation_audit"]["overall_max_abs_err"],
                "priced_offers_count": gd["stage5_pinnacle_487"]["priced_offers_count"],
                "paper_candidates_count": gd["stage5_pinnacle_487"]["paper_candidates_count"],
                "divergence_quarantined_count": gd["stage5_pinnacle_487"]["divergence_quarantined_count"],
                "cryptographic_receipt_chain": gd["cryptographic_receipt_chain"],
                "master_bundle_sha256": gd["master_bundle_sha256"],
                "dossier_rel_path": (
                    f"data/engine/nba/nba_workflow_dossier_{eff_slate_date}_"
                    f"{gd['away_team'].lower()}_{gd['home_team'].lower()}.json"
                ),
            }
            for gd in game_dossiers
        ],
    }
    summary["slate_summary_sha256"] = _sha256_canonical(summary)

    md_text = _render_slate_markdown_dossier(summary, game_dossiers, eff_stage0)

    if write_outputs:
        engine_out_dir.mkdir(parents=True, exist_ok=True)
        for gd in game_dossiers:
            d_path = engine_out_dir / (
                f"nba_workflow_dossier_{eff_slate_date}_"
                f"{gd['away_team'].lower()}_{gd['home_team'].lower()}.json"
            )
            d_path.write_text(json.dumps(gd, indent=2, ensure_ascii=True) + "\n", encoding="ascii")

        summary_path = engine_out_dir / "nba_connected_workflow_latest_summary.json"
        summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=True) + "\n", encoding="ascii")

        md_dir = docs_root_dir / eff_slate_date
        md_dir.mkdir(parents=True, exist_ok=True)
        md_path = md_dir / "NBA-SLATE-DOSSIER.md"
        md_path.write_text(md_text, encoding="ascii")

        feed_dir = feeds_root_dir / eff_slate_date
        feed_dir.mkdir(parents=True, exist_ok=True)
        feed_path = feed_dir / "nba_connected_lessons.jsonl"
        lesson_rows: List[str] = []
        for gd in game_dossiers:
            lesson_rows.append(
                json.dumps(
                    {
                        "schema": "nba_connected_lesson_v1",
                        "slate_date": eff_slate_date,
                        "game_id": gd["game_id"],
                        "matchup": gd["matchup"],
                        "readiness_tier": slate_selection["readiness_tier"],
                        "paper_ledger_only": slate_selection["paper_ledger_only"],
                        "expected_home_pts": gd["stage2_simulation"]["expected_home_pts"],
                        "expected_away_pts": gd["stage2_simulation"]["expected_away_pts"],
                        "expected_total": gd["stage2_simulation"]["expected_total"],
                        "expected_margin": gd["stage2_simulation"]["expected_margin"],
                        "expected_pace": gd["stage2_simulation"]["expected_pace"],
                        "kl_sim_vs_analytic_nats": gd["stage2_simulation"]["kl_sim_vs_analytic_nats"],
                        "filipe_max_abs_err": gd["stage3_4_conserved_board"]["filipe_conservation_audit"]["overall_max_abs_err"],
                        "priced_offers_count": gd["stage5_pinnacle_487"]["priced_offers_count"],
                        "paper_candidates_count": gd["stage5_pinnacle_487"]["paper_candidates_count"],
                        "divergence_quarantined_count": gd["stage5_pinnacle_487"]["divergence_quarantined_count"],
                        "cryptographic_receipt_chain": gd["cryptographic_receipt_chain"],
                    },
                    ensure_ascii=True,
                )
            )
        lesson_rows.append(
            json.dumps(
                {
                    "schema": "nba_connected_slate_summary_lesson_v1",
                    "slate_date": eff_slate_date,
                    "readiness_tier": slate_selection["readiness_tier"],
                    "publish_official_picks_allowed": slate_selection["publish_official_picks_allowed"],
                    "merkle_root": slate_selection["merkle_commitment"]["merkle_root"],
                    "selected_paper_plays_count": len(slate_selection["selected_paper_plays"]),
                    "selected_paper_plays": slate_selection["selected_paper_plays"],
                },
                ensure_ascii=True,
            )
        )
        feed_path.write_text("\n".join(lesson_rows) + "\n", encoding="ascii")

    return {
        "summary": summary,
        "dossiers": game_dossiers,
        "markdown": md_text,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run NBA Sovereign Connected 6-Stage Workflow & Stage-5 Pinnacle 487 Gate."
    )
    parser.add_argument("--date", default=None, help="Slate date YYYY-MM-DD (default: today ET)")
    parser.add_argument("--n-worlds", type=int, default=10000, help="Simulated worlds per game (default 10000)")
    parser.add_argument("--seed", type=int, default=20261202, help="Base deterministic RNG seed")
    parser.add_argument("--only", default="", help="Comma-separated AWAY@HOME filters")
    parser.add_argument("--no-cache", action="store_true", help="Bypass live feed disk cache")
    parser.add_argument("--n-bootstrap", type=int, default=1000, help="BCa bootstrap reps for SGP research matrix")
    parser.add_argument("--bca-max-rows", type=int, default=500, help="BCa subsample size")
    args = parser.parse_args(argv)

    only_list = [x.strip() for x in args.only.split(",") if x.strip()] if args.only else None
    result = run_nba_connected_game_workflow(
        slate_date=args.date,
        n_worlds=args.n_worlds,
        seed=args.seed,
        use_cache=not args.no_cache,
        only_matchups=only_list,
        n_bootstrap=args.n_bootstrap,
        bca_max_rows=args.bca_max_rows,
        write_outputs=True,
    )
    sm = result["summary"]
    gate = sm["stage5_slate_selection"]
    print(
        json.dumps(
            {
                "slate_date": sm["slate_date"],
                "games_completed": sm["games_completed_count"],
                "readiness_tier": gate["readiness_tier"],
                "publish_official_picks_allowed": gate["publish_official_picks_allowed"],
                "paper_ledger_only": gate["paper_ledger_only"],
                "selected_paper_plays": len(gate["selected_paper_plays"]),
                "merkle_root": gate["merkle_commitment"]["merkle_root"],
                "slate_summary_sha256": sm["slate_summary_sha256"],
            },
            indent=2,
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
