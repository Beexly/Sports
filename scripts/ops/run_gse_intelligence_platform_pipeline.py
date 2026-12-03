#!/usr/bin/env python3
"""Integrated GSE Intelligence Platform Pipeline runner (clean-room, zero-cost spine).

Exercises all six newly wired subsystems end-to-end on live/local Week 13 data:
1. Canonical 22-table DuckDB lakehouse + zero-copy nflverse parquet views + xref check
2. Public feeds spine (NGS Statboard + Open-Meteo Dome + FFB consensus + CFBD/Odds flags)
3. 6-factor composite prop rating, V2 clamped edge, alt-line scaling, consensus outliers
4. pyvinecopulib D-vine conditional quantiles + joint SGP tail probability + POT Sinkhorn
5. HiGHS MILP Rule-DSL DFS optimizer (150 deterministic lineups) + contest field re-simulator
6. Explainable Draft WAR recommender (continuous need) + trade eval + settled-only ledger seal

Outputs a selection-free diagnostic receipt to
`data/engine/gse_hermes_full_extraction_receipt_2026_12_03.json`.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.audit.gse_calibration_ledger_and_narratives import (  # noqa: E402
    CANONICAL_MARKET_TAXONOMY,
    build_calibration_accuracy_summary,
    compose_matchup_narrative_blocks,
    seal_prediction_payload,
)
from intelligence.data_sources.public_feeds_spine import (  # noqa: E402
    fetch_ngs_statboard,
    fetch_open_meteo_stadium_weather,
    get_cfbd_config,
    get_odds_api_config,
    load_ffb_udk_consensus,
)
from intelligence.fantasy.gse_draft_war_and_trade_engine import (  # noqa: E402
    evaluate_trade,
    recommend_draft_pick,
)
from intelligence.models.vine_copula_and_ot_engine import (  # noqa: E402
    DVinePropDistributionModel,
    joint_sgp_tail_probability,
    pot_sinkhorn_reallocate,
)
from intelligence.optimizer.gse_dfs_rule_dsl_optimizer import (  # noqa: E402
    GSELineupOptimizer,
    generate_player_alerts,
    simulate_contest_field,
)
from intelligence.props.gse_prop_composite_and_edge_engine import (  # noqa: E402
    IsotonicClampedCalibrator,
    alternate_line_log_adjustment,
    compute_composite_prop_rating,
    compute_gse_v2_prop_evaluation,
    detect_consensus_line_outliers,
)
from intelligence.warehouse.gse_canonical_lakehouse import GSECanonicalLakehouse  # noqa: E402


RECEIPT_OUT = REPO_ROOT / "data" / "engine" / "gse_hermes_full_extraction_receipt_2026_12_03.json"
LOCAL_INTEL_ROOT = Path(r"C:\Users\Garrett\.hermes\competitor-intel")


def _sample_week13_dfs_pool() -> list[dict[str, Any]]:
    """Deterministic representative 2-game NFL slate pool for optimizer benchmark & smoke run."""
    return [
        {"id": "qb1", "name": "Patrick Mahomes", "pos": "QB", "team": "KC", "opp": "LA", "salary": 7200, "proj": 21.8, "ceil": 31.5, "floor": 14.2, "ownership": 22.0, "confidence": 64},
        {"id": "qb2", "name": "Matthew Stafford", "pos": "QB", "team": "LA", "opp": "KC", "salary": 6400, "proj": 18.2, "ceil": 27.4, "floor": 10.6, "ownership": 14.0, "confidence": 59},
        {"id": "qb3", "name": "Josh Allen", "pos": "QB", "team": "BUF", "opp": "NE", "salary": 7800, "proj": 23.4, "ceil": 34.0, "floor": 15.0, "ownership": 25.0, "confidence": 66},
        {"id": "qb4", "name": "Drake Maye", "pos": "QB", "team": "NE", "opp": "BUF", "salary": 5900, "proj": 17.5, "ceil": 26.2, "floor": 9.8, "ownership": 11.0, "confidence": 56},
        {"id": "rb1", "name": "Blake Corum", "pos": "RB", "team": "LA", "opp": "KC", "salary": 6500, "proj": 16.4, "ceil": 25.2, "floor": 9.5, "ownership": 19.0, "confidence": 62},
        {"id": "rb2", "name": "Kenneth Walker III", "pos": "RB", "team": "KC", "opp": "LA", "salary": 6200, "proj": 15.1, "ceil": 23.8, "floor": 8.2, "ownership": 16.0, "confidence": 60},
        {"id": "rb3", "name": "Kyren Williams", "pos": "RB", "team": "LA", "opp": "KC", "salary": 5400, "proj": 12.1, "ceil": 19.8, "floor": 6.4, "ownership": 12.0, "confidence": 58},
        {"id": "rb4", "name": "James Cook", "pos": "RB", "team": "BUF", "opp": "NE", "salary": 6900, "proj": 17.2, "ceil": 26.5, "floor": 10.0, "ownership": 21.0, "confidence": 63},
        {"id": "rb5", "name": "Rhamondre Stevenson", "pos": "RB", "team": "NE", "opp": "BUF", "salary": 5600, "proj": 12.8, "ceil": 20.4, "floor": 7.0, "ownership": 10.0, "confidence": 56},
        {"id": "rb6", "name": "Emmett Johnson", "pos": "RB", "team": "KC", "opp": "LA", "salary": 4400, "proj": 9.4, "ceil": 16.2, "floor": 4.2, "ownership": 6.0, "confidence": 54},
        {"id": "wr1", "name": "Rashee Rice", "pos": "WR", "team": "KC", "opp": "LA", "salary": 6800, "proj": 16.9, "ceil": 27.1, "floor": 9.1, "ownership": 24.0, "confidence": 64},
        {"id": "wr2", "name": "Xavier Worthy", "pos": "WR", "team": "KC", "opp": "LA", "salary": 5300, "proj": 12.3, "ceil": 21.8, "floor": 5.5, "ownership": 13.0, "confidence": 57},
        {"id": "wr3", "name": "Josh Downs", "pos": "WR", "team": "KC", "opp": "LA", "salary": 5000, "proj": 11.8, "ceil": 19.5, "floor": 6.0, "ownership": 11.0, "confidence": 58},
        {"id": "wr4", "name": "Konata Mumpfield", "pos": "WR", "team": "LA", "opp": "KC", "salary": 4700, "proj": 11.2, "ceil": 19.0, "floor": 5.2, "ownership": 12.0, "confidence": 56},
        {"id": "wr5", "name": "Tutu Atwell", "pos": "WR", "team": "LA", "opp": "KC", "salary": 4100, "proj": 8.9, "ceil": 16.5, "floor": 3.5, "ownership": 7.0, "confidence": 53},
        {"id": "wr6", "name": "Khalil Shakir", "pos": "WR", "team": "BUF", "opp": "NE", "salary": 6100, "proj": 14.8, "ceil": 23.0, "floor": 8.4, "ownership": 17.0, "confidence": 61},
        {"id": "wr7", "name": "Keon Coleman", "pos": "WR", "team": "BUF", "opp": "NE", "salary": 5200, "proj": 11.9, "ceil": 20.6, "floor": 5.1, "ownership": 9.0, "confidence": 56},
        {"id": "wr8", "name": "Kayshon Boutte", "pos": "WR", "team": "NE", "opp": "BUF", "salary": 4300, "proj": 9.5, "ceil": 17.2, "floor": 4.0, "ownership": 6.0, "confidence": 54},
        {"id": "te1", "name": "Travis Kelce", "pos": "TE", "team": "KC", "opp": "LA", "salary": 5800, "proj": 14.5, "ceil": 23.2, "floor": 8.0, "ownership": 20.0, "confidence": 63},
        {"id": "te2", "name": "Tyler Higbee", "pos": "TE", "team": "LA", "opp": "KC", "salary": 3900, "proj": 9.6, "ceil": 16.4, "floor": 4.5, "ownership": 10.0, "confidence": 58},
        {"id": "te3", "name": "Dalton Kincaid", "pos": "TE", "team": "BUF", "opp": "NE", "salary": 5000, "proj": 12.4, "ceil": 20.1, "floor": 6.5, "ownership": 14.0, "confidence": 60},
        {"id": "te4", "name": "Hunter Henry", "pos": "TE", "team": "NE", "opp": "BUF", "salary": 3800, "proj": 9.1, "ceil": 15.8, "floor": 4.1, "ownership": 8.0, "confidence": 56},
        {"id": "dst1", "name": "Chiefs", "pos": "DST", "team": "KC", "opp": "LA", "salary": 3300, "proj": 8.6, "ceil": 15.0, "floor": 3.0, "ownership": 15.0, "confidence": 61},
        {"id": "dst2", "name": "Rams", "pos": "DST", "team": "LA", "opp": "KC", "salary": 2900, "proj": 6.8, "ceil": 13.0, "floor": 1.8, "ownership": 8.0, "confidence": 55},
        {"id": "dst3", "name": "Bills", "pos": "DST", "team": "BUF", "opp": "NE", "salary": 3500, "proj": 9.2, "ceil": 16.0, "floor": 3.5, "ownership": 18.0, "confidence": 62},
        {"id": "dst4", "name": "Patriots", "pos": "DST", "team": "NE", "opp": "BUF", "salary": 2600, "proj": 5.9, "ceil": 12.0, "floor": 1.2, "ownership": 5.0, "confidence": 53},
    ]


def run_pipeline() -> dict[str, Any]:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. Canonical Lakehouse + Parquet Views + Crosswalk
    lake = GSECanonicalLakehouse(":memory:")
    tables = lake.initialize_schema()
    views = lake.register_nflverse_views(REPO_ROOT / "data" / "nflverse")
    roster_n = lake.hydrate_xref_from_nflverse_view()
    xref_report = lake.xref_coverage_report()
    rice_hist = lake.query_player_prop_history("Rashee Rice", "receiving_yards", 44.5, opponent_team="LA")

    # 2. Public Feeds Spine (offline-safe fallback to cached verified captures when local)
    ngs_dir = LOCAL_INTEL_ROOT / "vendors" / "ngs"
    ffb_dir = LOCAL_INTEL_ROOT / "vendors" / "fantasyfootballers"
    ngs_rec = fetch_ngs_statboard("receiving", season=2026, local_fallback_dir=ngs_dir if ngs_dir.exists() else None, allow_network=False)
    if ngs_rec:
        lake.upsert_ngs_metrics(2026, "REG", "receiving", ngs_rec)
    weather = fetch_open_meteo_stadium_weather(33.9535, -118.3390, "2026-12-04T01:15:00Z", is_dome=True, allow_network=False)
    ffb_summary = load_ffb_udk_consensus(
        local_udk_json=ffb_dir / "ffb__ffb_v1_udk_projections.json" if ffb_dir.exists() else None,
        local_search_json=ffb_dir / "ffb__ffb_v1_player_search_data.json" if ffb_dir.exists() else None,
        allow_network=False,
    )

    # 3. Prop Composite Rating + Clamped V2 Edge + Alternate Line Scaling + Outliers
    rng = np.random.default_rng(20261203)
    cal = IsotonicClampedCalibrator(max_market_deviation=0.20)
    raw_hist = rng.uniform(0.35, 0.75, size=80)
    y_hist = (rng.random(80) < raw_hist).astype(int)
    cal.fit(raw_hist, y_hist)
    prop_eval = compute_gse_v2_prop_evaluation(
        player_name="Sample Receiver",
        market_id=208,
        stat_type="rec_yds",
        line=50.5,
        over_odds=-112,
        under_odds=-108,
        l3_avg=61.0,
        l5_avg=57.5,
        season_avg=54.2,
        stat_sigma=16.5,
        opp_pos_epa_adj=0.04,
        ngs_adj=0.03,
        game_total=43.5,
        matchup_rank=21,
        l5_hit_pct=60.0,
        season_hit_pct=55.0,
        volume_trend_z=0.5,
        calibrator=cal,
    )
    alt_prob = alternate_line_log_adjustment(prop_eval["projection"]["probability"], 50.5, 65.5, "rec_yds", "over")
    outliers = detect_consensus_line_outliers(
        [{"book": "book_a", "line": 51.5}, {"book": "book_b", "line": 50.5}, {"book": "book_c", "line": 48.5}],
        outlier_threshold=1.0,
    )

    # 4. pyvinecopulib D-Vine Copula Conditional Quantiles + Joint Tail + POT Sinkhorn
    X_syn = rng.normal(0.0, 1.0, size=(120, 3))
    y_syn = 55.0 + 9.0 * X_syn[:, 0] + 6.0 * X_syn[:, 1] - 4.0 * X_syn[:, 2] + rng.normal(0.0, 10.0, size=120)
    dvine = DVinePropDistributionModel().fit(X_syn, y_syn)
    q_band = dvine.predict_conditional_quantiles([0.6, 0.4, -0.3], line=50.5, n_draws=600)

    qb_y = rng.normal(247.0, 50.0, size=200)
    wr_y = 0.25 * qb_y + rng.normal(5.0, 15.0, size=200)
    sgp_tail = joint_sgp_tail_probability(
        {"qb_pass_yds": qb_y, "wr1_rec_yds": wr_y},
        [("qb_pass_yds", ">", 245.5), ("wr1_rec_yds", ">", 54.5)],
        n_draws=2000,
    )
    cost_mat = [
        [0.0, 0.4, 0.7, 0.8, 1.0],
        [0.4, 0.0, 0.3, 0.5, 0.9],
        [0.7, 0.3, 0.0, 0.4, 0.8],
        [0.8, 0.5, 0.4, 0.0, 0.6],
        [1.0, 0.9, 0.8, 0.6, 0.0],
    ]
    ot_shares, ot_moved, ot_backend = pot_sinkhorn_reallocate(cost_mat, [0.28, 0.20, 0.14, 0.22, 0.16], [0], reg=0.10)

    # 5. HiGHS MILP Rule-DSL DFS Optimizer (150 deterministic lineups) + Field Re-Simulator
    pool = _sample_week13_dfs_pool()
    opt = GSELineupOptimizer("dk/nfl/classic")
    t0 = time.perf_counter()
    batch = opt.generate(pool, n_lineups=150, method="tournament_gpp", max_exposure=0.75, qb_stack=True, seed=20261203)
    opt_sec = round(time.perf_counter() - t0, 3)

    user_lu_ids = [[p["id"] for p in lu["players"]] for lu in batch["lineups"][:10]]
    field_lu_ids = [[p["id"] for p in lu["players"]] for lu in batch["lineups"][10:60]]
    sim_scores = {
        p["id"]: rng.normal(p["proj"], max(2.0, 0.25 * (p["ceil"] - p["floor"])), size=400)
        for p in pool
    }
    field_sim = simulate_contest_field(user_lu_ids, field_lu_ids, sim_scores, entry_fee=3.0, percent_paid=20.0)
    sample_alerts = generate_player_alerts({"pos": "RB1", "role": "RB1", "hit_streak": 4, "is_dome": True, "opp": "KC", "opp_matchup_rank": 24, "injury_share_boost": 0.06})

    # 6. Draft WAR + Trade Eval + Calibration Audit + Narratives + Seal
    draft_recs = recommend_draft_pick(
        pick_no=1,
        team_profile={"roster_gaps": {"QB": 0.95, "OT": 0.65, "WR": 0.40}, "qb_grade": 61.0},
        available_prospects=[
            {"player_id": "p1", "name": "Prospect Alpha", "position": "QB", "board_rank": 1, "war_projection": 2.35},
            {"player_id": "p2", "name": "Prospect Beta", "position": "ED", "board_rank": 2, "war_projection": 1.65},
            {"player_id": "p3", "name": "Prospect Gamma", "position": "OT", "board_rank": 4, "war_projection": 1.50},
        ],
    )
    trade_res = evaluate_trade(
        [{"type": "pick", "pick": 10, "season": 2027}, {"type": "pick", "pick": 42, "season": 2028}],
        [{"type": "pick", "pick": 5, "season": 2027}],
    )
    audit_res = build_calibration_accuracy_summary(
        [
            {"settled": True, "predicted_p": 0.58, "outcome": 1, "market_type": "spread", "roi_delta": 0.91},
            {"settled": True, "predicted_p": 0.56, "outcome": 1, "market_type": "total", "roi_delta": 0.91},
            {"settled": True, "predicted_p": 0.54, "outcome": 0, "market_type": "ml", "roi_delta": -1.0},
            {"settled": False, "predicted_p": 0.62, "outcome": None, "market_type": "spread", "roi_delta": 0.0},
        ]
    )
    narrative = compose_matchup_narrative_blocks(
        {
            "away": "KC",
            "home": "LA",
            "away_proj_score": 23.7,
            "home_proj_score": 20.6,
            "is_dome": True,
            "temp_f": 70.0,
            "wind_mph": 0.0,
            "chaos_score": 52,
        }
    )

    receipt = {
        "schema": "gse_hermes_full_extraction_receipt_v1",
        "generated_at_utc": ts,
        "lakehouse": {
            "tables_created": len(tables),
            "parquet_views_registered": len(views),
            "roster_players_hydrated": roster_n,
            "xref": xref_report,
            "sample_prop_history_games": rice_hist["games"],
        },
        "public_feeds": {
            "ngs_receiving_rows": len(ngs_rec),
            "open_meteo_sofi": weather,
            "ffb_tiers_count": ffb_summary["tiers_count"],
            "ffb_projections_count": ffb_summary["projections_count"],
            "cfbd": get_cfbd_config(),
            "the_odds_api": get_odds_api_config(),
        },
        "prop_and_copula_engine": {
            "sample_prop_score": prop_eval["prop_score"],
            "sample_alt_prob": alt_prob,
            "consensus_outlier_count": len(outliers["outliers"]),
            "dvine_backend": q_band["backend"],
            "dvine_band": q_band,
            "sgp_joint_backend": sgp_tail["backend"],
            "sgp_corr_multiplier": sgp_tail["correlation_multiplier"],
            "pot_backend": ot_backend,
            "pot_shares_sum": round(sum(ot_shares), 6),
            "pot_mass_moved": ot_moved,
        },
        "dfs_optimizer": {
            "preset": batch["preset"],
            "solver_backend": batch["solver_backend"],
            "generated_lineups": batch["generated_lineups"],
            "elapsed_sec": opt_sec,
            "params_hash": batch["params_hash"],
            "field_sim": field_sim,
            "alerts_sample_count": len(sample_alerts),
        },
        "draft_and_audit": {
            "top_draft_rec_name": draft_recs[0]["name"],
            "top_draft_factors": draft_recs[0]["factors"],
            "trade_fairness_ratio": trade_res["fairness_ratio"],
            "market_taxonomy_count": len(CANONICAL_MARKET_TAXONOMY),
            "audit_settled_only": audit_res,
            "narrative_block_count": narrative["block_count"],
        },
    }
    seal = seal_prediction_payload(receipt, ts)
    receipt["ledger_seal"] = seal
    RECEIPT_OUT.parent.mkdir(parents=True, exist_ok=True)
    RECEIPT_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=True), encoding="ascii")
    lake.close()
    return receipt


if __name__ == "__main__":
    res = run_pipeline()
    print(
        f"PIPELINE_OK | tables={res['lakehouse']['tables_created']} "
        f"views={res['lakehouse']['parquet_views_registered']} "
        f"xref_pct={res['lakehouse']['xref']['coverage_pct']} "
        f"dvine={res['prop_and_copula_engine']['dvine_backend']} "
        f"pot={res['prop_and_copula_engine']['pot_backend']} "
        f"dfs_lineups={res['dfs_optimizer']['generated_lineups']} "
        f"dfs_sec={res['dfs_optimizer']['elapsed_sec']} "
        f"seal={res['ledger_seal']['content_hash'][:12]}",
        flush=True,
    )
