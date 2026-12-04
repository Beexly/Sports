"""Comprehensive test suite for all clean-room Hermes extraction modules."""
from __future__ import annotations

import json
from pathlib import Path
import time

import numpy as np
import pytest

from intelligence.audit.gse_calibration_ledger_and_narratives import (
    CANONICAL_MARKET_TAXONOMY,
    build_calibration_accuracy_summary,
    compose_matchup_narrative_blocks,
    seal_prediction_payload,
    wilson_interval,
)
from intelligence.data_sources.public_feeds_spine import (
    fetch_ngs_statboard,
    fetch_open_meteo_stadium_weather,
    get_cfbd_config,
    get_odds_api_config,
    load_ffb_udk_consensus,
)
from intelligence.fantasy.gse_draft_war_and_trade_engine import (
    compute_continuous_need_factor,
    evaluate_trade,
    get_pick_trade_value,
    recommend_draft_pick,
)
from intelligence.models.vine_copula_and_ot_engine import (
    DVinePropDistributionModel,
    QuantileGBMPropModel,
    extract_nflfastr_canonical_features,
    joint_sgp_tail_probability,
    pot_sinkhorn_reallocate,
)
from intelligence.optimizer.gse_dfs_rule_dsl_optimizer import (
    GENERATE_METHODS,
    ROSTER_SETTINGS_PRESETS,
    GSELineupOptimizer,
    generate_player_alerts,
    simulate_contest_field,
)
from intelligence.props.gse_prop_composite_and_edge_engine import (
    IsotonicClampedCalibrator,
    alternate_line_log_adjustment,
    compute_composite_prop_rating,
    compute_gse_v2_prop_evaluation,
    compute_injury_cascade_impacts,
    detect_consensus_line_outliers,
    power_devig,
    quarter_kelly_stake,
)
from intelligence.warehouse.gse_canonical_lakehouse import (
    CANONICAL_TABLES,
    GSECanonicalLakehouse,
)
from scripts.ops.run_gse_intelligence_platform_pipeline import _sample_week13_dfs_pool

REPO_ROOT = Path(__file__).resolve().parents[2]
_HERMES_INTEL_DIR = Path.home() / ".hermes" / "competitor-intel"
LOCAL_RATING_SAMPLE = (
    _HERMES_INTEL_DIR / "raw" / "propfinder" / "api_capture" / "rating_criteria_sample_400.json"
)
LOCAL_NGS_DIR = _HERMES_INTEL_DIR / "vendors" / "ngs"
LOCAL_FFB_DIR = _HERMES_INTEL_DIR / "vendors" / "fantasyfootballers"


def test_lakehouse_schema_and_local_parquet_xref() -> None:
    lake = GSECanonicalLakehouse(":memory:")
    tables = lake.initialize_schema()
    for tbl in CANONICAL_TABLES:
        assert tbl in tables
    nfl_dir = REPO_ROOT / "data" / "nflverse"
    if (nfl_dir / "roster_2026.parquet").is_file():
        views = lake.register_nflverse_views(nfl_dir)
        assert "v_roster_2026" in views
        n = lake.hydrate_xref_from_nflverse_view(limit=1000)
        assert n > 0
        xref = lake.xref_coverage_report()
        assert xref["coverage_pct"] >= 95.0
        assert xref["meets_95pct_gate"] is True
    else:
        n = lake.upsert_players_from_roster_rows(
            [{"gsis_id": "00-001", "full_name": "Test Player", "position": "WR"}]
        )
        assert n == 1
        assert lake.xref_coverage_report()["coverage_pct"] == 100.0
    lake.close()


def test_prop_rating_clamping_kelly_alt_lines_and_outliers() -> None:
    res = compute_composite_prop_rating(
        game_total=44.5,
        matchup_rank=28,
        l5_hit_pct=20.0,
        season_hit_pct=25.0,
        season_avg=8.2,
        l5_avg=7.5,
        line=9.5,
        side="over",
    )
    assert len(res["criteria_waterfall"]) == 6
    assert abs(res["composite_rating"] - 15.85) < 0.05

    po, pu = power_devig(-115, -105, k=1.053)
    assert abs((po + pu) - 1.0) < 1e-4

    cal = IsotonicClampedCalibrator(max_market_deviation=0.20)
    cal.fit([0.2, 0.4, 0.5, 0.6, 0.8, 0.9], [0, 0, 1, 1, 1, 1])
    assert cal.calibrate(0.95, 0.50) <= 0.700001
    assert cal.calibrate(0.05, 0.50) >= 0.299999

    assert quarter_kelly_stake(0.45, -110) == 0.0
    assert quarter_kelly_stake(0.62, -110) > 0.0

    alt = alternate_line_log_adjustment(0.55, 50.5, 65.5, "rec_yds", "over")
    assert 0.01 <= alt < 0.55

    out = detect_consensus_line_outliers(
        [{"book": "a", "line": 55.5}, {"book": "b", "line": 55.5}, {"book": "c", "line": 51.5}],
        outlier_threshold=1.0,
    )
    assert len(out["outliers"]) == 1
    assert out["outliers"][0]["signal"] == "EASIER_OVER"

    eval_v2 = compute_gse_v2_prop_evaluation(
        player_name="Test Receiver",
        market_id=208,
        stat_type="rec_yds",
        line=50.5,
        over_odds=-110,
        under_odds=-110,
        l3_avg=62.0,
        l5_avg=59.0,
        season_avg=55.0,
        stat_sigma=15.0,
        game_total=46.0,
        matchup_rank=8,
        l5_hit_pct=80.0,
        season_hit_pct=70.0,
    )
    assert abs(eval_v2["projection"]["probability"] - eval_v2["projection"]["devig_market_prob"]) <= 0.2001

    impacts = compute_injury_cascade_impacts(
        [{"name": "Starter WR", "role": "WR1"}],
        [{"name": "Slot WR", "position": "WR", "role": "WR2"}],
        {"WR2": 0.08},
    )
    assert impacts[0]["impact"] == "positive"


@pytest.mark.skipif(not LOCAL_RATING_SAMPLE.is_file(), reason="Local rating benchmark file not present")
def test_composite_rating_r2_parity_on_captured_sample() -> None:
    rows = json.loads(LOCAL_RATING_SAMPLE.read_text(encoding="utf-8"))
    preds: list[float] = []
    actuals: list[float] = []
    for row in rows:
        crit = {c["key"]: c for c in row["crit"]["criteria"]}
        if not all(k in crit for k in ("gameTotal", "matchup", "l5HitRate", "seasonHitRate", "seasonAvg", "l5Avg")):
            continue
        ou = str(row["ou"]).lower()
        gt_det = str(crit["gameTotal"]["detail"])
        total = float(gt_det.split()[-1])
        mu_det = str(crit["matchup"]["detail"]).split()[-1]
        rank = int(mu_det.split("/")[0])
        l5_hr = float(crit["l5HitRate"]["value"])
        s_hr = float(crit["seasonHitRate"]["value"])
        sa_bin = float(crit["seasonAvg"]["value"])
        l5a_bin = float(crit["l5Avg"]["value"])
        line = float(row["line"])
        sa_val = (line + 1.0) if ((ou == "over" and sa_bin > 50) or (ou == "under" and sa_bin < 50)) else (line - 1.0)
        l5a_val = (line + 1.0) if ((ou == "over" and l5a_bin > 50) or (ou == "under" and l5a_bin < 50)) else (line - 1.0)

        res = compute_composite_prop_rating(
            game_total=total,
            matchup_rank=rank,
            l5_hit_pct=l5_hr,
            season_hit_pct=s_hr,
            season_avg=sa_val,
            l5_avg=l5a_val,
            line=line,
            side=ou,
        )
        preds.append(float(res["composite_rating"]))
        actuals.append(float(row["pf"]))

    y = np.asarray(actuals, dtype=np.float64)
    yhat = np.asarray(preds, dtype=np.float64)
    ss_res = float(np.sum((y - yhat) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r2 = 1.0 - ss_res / max(1e-9, ss_tot)
    assert len(preds) >= 150
    assert r2 >= 0.999, f"Expected R2 >= 0.999, got {r2:.6f}"


def test_dvine_copula_qgbm_nflfastr_and_pot_sinkhorn() -> None:
    rng = np.random.default_rng(7)
    X = rng.normal(0.0, 1.0, size=(100, 3))
    y = 40.0 + 12.0 * X[:, 0] + 5.0 * X[:, 1] + rng.normal(0.0, 8.0, size=100)

    dvine = DVinePropDistributionModel().fit(X, y)
    q_hi = dvine.predict_conditional_quantiles([1.2, 0.5, 0.0], line=45.0, n_draws=500)
    assert q_hi["floor_q10"] <= q_hi["q25"] <= q_hi["median_q50"] <= q_hi["q75"] <= q_hi["ceil_q90"]
    assert q_hi["confidence_100"].endswith("/100")
    assert 0.0 <= q_hi["p_over_line"] <= 1.0

    qgbm = QuantileGBMPropModel().fit(X, y)
    pred = qgbm.predict(X[:4])["predictions"][0]
    assert pred["q10"] <= pred["q25"] <= pred["q50"] <= pred["q75"] <= pred["q90"]

    sgp = joint_sgp_tail_probability(
        {"a": rng.normal(240, 40, 150), "b": rng.normal(60, 15, 150)},
        [("a", ">", 230.0), ("b", ">", 55.0)],
        n_draws=1000,
    )
    assert 0.0 <= sgp["joint_prob"] <= 1.0

    feats = extract_nflfastr_canonical_features(
        [
            {"game_id": "g1", "play_type": "pass", "down": 1, "game_seconds_remaining": 3000, "roof": "dome", "epa": 0.4},
            {"game_id": "g1", "play_type": "kickoff", "down": None, "game_seconds_remaining": 3600},
        ]
    )
    assert len(feats) == 1 and feats[0]["is_dome"] == 1

    cost_mat = [
        [0.0, 0.4, 0.7, 0.8, 1.0],
        [0.4, 0.0, 0.3, 0.5, 0.9],
        [0.7, 0.3, 0.0, 0.4, 0.8],
        [0.8, 0.5, 0.4, 0.0, 0.6],
        [1.0, 0.9, 0.8, 0.6, 0.0],
    ]
    post, moved, _ = pot_sinkhorn_reallocate(cost_mat, [0.28, 0.20, 0.14, 0.22, 0.16], [0, 3], reg=0.10)
    assert post[0] == 0.0 and post[3] == 0.0
    assert abs(sum(post) - 1.0) < 1e-5
    assert abs(moved - 0.50) < 1e-5


def test_dfs_rule_dsl_optimizer_determinism_150_lineups_and_field_sim() -> None:
    assert "dk/nfl/classic" in ROSTER_SETTINGS_PRESETS
    assert len(GENERATE_METHODS) == 10
    pool = _sample_week13_dfs_pool()
    opt = GSELineupOptimizer("dk/nfl/classic")

    t0 = time.perf_counter()
    b1 = opt.generate(pool, n_lineups=150, method="tournament_gpp", max_exposure=0.80, qb_stack=True, seed=99)
    elapsed = time.perf_counter() - t0
    b2 = opt.generate(pool, n_lineups=150, method="tournament_gpp", max_exposure=0.80, qb_stack=True, seed=99)

    assert b1["generated_lineups"] == 150
    assert elapsed < 5.0, f"150 lineups took too long: {elapsed:.2f}s"
    assert b1["params_hash"] == b2["params_hash"]
    assert b1["lineups"][0]["players"] == b2["lineups"][0]["players"]
    unique_frozensets = {frozenset(p["id"] for p in lu["players"]) for lu in b1["lineups"]}
    assert len(unique_frozensets) == 150
    for lu in b1["lineups"]:
        assert lu["total_salary"] <= 50000
        assert len(lu["players"]) == 9
        qbs = [p for p in lu["players"] if p["pos"] == "QB"]
        assert len(qbs) == 1
        qb_team = qbs[0]["team"]
        assert any(p["team"] == qb_team and p["pos"] in ("WR", "TE") for p in lu["players"])

    csv_text = opt.export_csv(b1["lineups"][:3])
    assert csv_text.startswith("QB,RB,RB,WR,WR,WR,TE,FLEX,DST")

    alerts = generate_player_alerts({"pos": "WR", "hit_streak": 3, "is_dome": True, "opp": "LA", "opp_matchup_rank": 25})
    assert len(alerts) >= 4

    rng = np.random.default_rng(11)
    sim_scores = {p["id"]: rng.normal(p["proj"], 4.0, size=100) for p in pool}
    u_lu = [[p["id"] for p in lu["players"]] for lu in b1["lineups"][:5]]
    f_lu = [[p["id"] for p in lu["players"]] for lu in b1["lineups"][5:25]]
    f_sim = simulate_contest_field(u_lu, f_lu, sim_scores, entry_fee=5.0, percent_paid=20.0)
    assert f_sim["worlds"] == 100
    assert 0.0 <= f_sim["cash_rate"] <= 1.0


def test_draft_war_trade_and_settled_calibration_ledger() -> None:
    assert get_pick_trade_value(1) == 3000.0
    low_need = compute_continuous_need_factor({"QB": 0.1}, "QB")
    high_need = compute_continuous_need_factor({"QB": 0.9}, "QB")
    assert 1.0 <= low_need < high_need <= 1.24

    recs = recommend_draft_pick(
        1,
        {"roster_gaps": {"QB": 0.95, "OT": 0.45}, "qb_grade": 62.0},
        [
            {"player_id": "p1", "name": "QB1", "position": "QB", "board_rank": 1, "war_projection": 2.4},
            {"player_id": "p2", "name": "OT1", "position": "OT", "board_rank": 3, "war_projection": 1.6},
        ],
    )
    assert recs[0]["name"] == "QB1"
    assert set(recs[0]["factors"].keys()) >= {"board_value", "need_value", "pos_value", "qb_grade_adj", "warp_expected"}

    tr = evaluate_trade(
        [{"type": "pick", "pick": 10, "season": 2027}, {"type": "pick", "pick": 32, "season": 2028}],
        [{"type": "pick", "pick": 5, "season": 2027}],
    )
    assert tr["side_a"]["receives_value"] == 1700.0
    assert tr["discounts"]["picks"] == 0.65

    seal = seal_prediction_payload({"pick": "sample"}, "2026-12-03T20:00:00Z")
    assert len(seal["content_hash"]) == 64

    lo, hi = wilson_interval(8, 10)
    assert 0.4 <= lo < hi <= 0.99

    audit = build_calibration_accuracy_summary(
        [
            {"settled": True, "predicted_p": 0.60, "outcome": 1, "market_type": "spread", "roi_delta": 0.91},
            {"settled": False, "predicted_p": 0.95, "outcome": 1, "market_type": "ml", "roi_delta": 5.0},
        ]
    )
    # Strictly excludes unsettled row even though it has outcome=1
    assert audit["settled_count"] == 1
    assert audit["unsettled_excluded_count"] == 1
    assert len(CANONICAL_MARKET_TAXONOMY) >= 25

    narr = compose_matchup_narrative_blocks({"away": "KC", "home": "LA", "is_dome": True})
    assert "%" not in json.dumps(narr)


def test_public_feeds_offline_contracts() -> None:
    dome = fetch_open_meteo_stadium_weather(33.95, -118.33, "2026-12-04T01:15:00Z", is_dome=True, allow_network=False)
    assert dome["wind_mph"] == 0.0 and dome["temp_f"] == 70.0
    assert get_cfbd_config()["env_var"] == "CFBD_API_KEY"
    assert get_odds_api_config()["env_var"] == "THE_ODDS_API_KEY"
    if LOCAL_NGS_DIR.exists():
        rows = fetch_ngs_statboard("receiving", local_fallback_dir=LOCAL_NGS_DIR, allow_network=False)
        assert len(rows) > 0 and rows[0]["gsis_id"].startswith("00-")
    if LOCAL_FFB_DIR.exists():
        ffb = load_ffb_udk_consensus(
            local_udk_json=LOCAL_FFB_DIR / "ffb__ffb_v1_udk_projections.json",
            local_search_json=LOCAL_FFB_DIR / "ffb__ffb_v1_player_search_data.json",
            allow_network=False,
        )
        assert ffb["tiers_count"] >= 10 and ffb["projections_count"] >= 500


def test_tnf_hermes_enrichment_snapshot_hook() -> None:
    from scripts.ops.run_week13_tnf_kc_la_5stage_jev import _build_hermes_enrichment_snapshot

    rng = np.random.default_rng(20261203)
    qb_pass = rng.normal(252.0, 42.0, size=1600)
    wr1_rec = 0.24 * qb_pass + rng.normal(4.0, 14.0, size=1600)
    mc = {
        "arrays": {
            "away_pass_yds": qb_pass,
            "away_wr1_yds": wr1_rec,
        },
        "summary": {
            "kc_score": {"mean": 23.7},
            "la_score": {"mean": 20.6},
        },
    }
    res = _build_hermes_enrichment_snapshot(mc)
    assert res["schema"] == "gse_hermes_enrichment_snapshot_v1"
    assert res["pot_sinkhorn"]["mass_moved"] > 0.0
    assert 0.0 <= res["vine_copula_sgp"]["joint_prob"] <= 1.0
    assert 0.0 <= res["composite_prop_sample"] <= 100.0
    assert res["narrative_block_count"] >= 5


def test_correlated_portfolio_kelly_shrinks_duplicate_legs() -> None:
    from intelligence.props.correlated_portfolio_kelly import optimize_correlated_portfolio_kelly

    rng = np.random.default_rng(77)
    n = 2000
    w = np.full(n, 1.0 / n)
    # Event A has 58% win prob at -110 (+0.9091 return); Event C is independent 58% at -110
    win_a = rng.random(n) < 0.58
    win_c = rng.random(n) < 0.58
    col_a = np.where(win_a, 100.0 / 110.0, -1.0)
    col_b = col_a.copy()  # Exact duplicate correlated bet!
    col_c = np.where(win_c, 100.0 / 110.0, -1.0)
    R = np.column_stack([col_a, col_b, col_c])
    res = optimize_correlated_portfolio_kelly(
        R,
        w,
        kelly_fraction=0.25,
        max_single_bet=0.03,
        max_total_game_exposure=0.10,
        bet_labels=["Leg A", "Leg A Dup", "Leg C Indep"],
    )
    assert res["solver_converged"] is True
    assert res["total_units"] <= 10.0 + 1e-6
    assert res["total_units"] < res["uncorrelated_sum_units"]
    assert 0.0 <= res["prob_profitable_night"] <= 1.0
    dup_pair_units = res["allocations"][0]["correlated_units"] + res["allocations"][1]["correlated_units"]
    naive_dup_units = res["allocations"][0]["uncorrelated_units"] + res["allocations"][1]["uncorrelated_units"]
    assert dup_pair_units < naive_dup_units


def test_dk_american_odds_parser_and_360_conserved_evaluator() -> None:
    from intelligence.data_sources.live_360_market_board import _parse_dk_american
    from intelligence.props.tnf_360_conserved_prop_evaluator import (
        build_conserved_player_vectors_and_evaluate_360,
    )

    assert _parse_dk_american("\u2212113") == -113
    assert _parse_dk_american("+101") == 101
    assert _parse_dk_american("EVEN") == 100

    n = 500
    rng = np.random.default_rng(20261203)
    aw_sc = rng.normal(23.5, 8.5, size=n).clip(3, 49)
    hm_sc = rng.normal(20.0, 8.5, size=n).clip(3, 45)
    mc = {
        "entropic_weights": np.full(n, 1.0 / n),
        "arrays": {
            "away_pass_yds": rng.normal(252.0, 48.0, size=n).clip(110, 420),
            "away_pass_comp": rng.normal(22.5, 4.0, size=n).clip(10, 38),
            "away_pass_att": rng.normal(35.0, 5.0, size=n).clip(20, 52),
            "away_pass_tds": rng.poisson(1.8, size=n).astype(float),
            "away_ints": rng.poisson(0.7, size=n).astype(float),
            "away_rush_yds": rng.normal(115.0, 32.0, size=n).clip(35, 220),
            "away_rush_att": rng.normal(27.0, 5.0, size=n).clip(12, 42),
            "away_qb_rush_yds": rng.normal(14.0, 10.0, size=n).clip(0, 55),
            "away_score": aw_sc,
            "away_1q_score": (aw_sc * 0.24).round(0),
            "away_1h_score": (aw_sc * 0.48).round(0),
            "away_fg_made": rng.poisson(1.7, size=n).astype(float),
            "away_kicking_pts": rng.normal(7.5, 3.0, size=n).clip(1, 18),
            "away_sacks": rng.poisson(2.4, size=n).astype(float),
            "away_wr1_longest_rec": rng.normal(23.0, 8.0, size=n).clip(8, 55),
            "home_pass_yds": rng.normal(218.0, 45.0, size=n).clip(95, 380),
            "home_pass_comp": rng.normal(20.0, 4.0, size=n).clip(9, 34),
            "home_pass_att": rng.normal(31.0, 5.0, size=n).clip(16, 48),
            "home_pass_tds": rng.poisson(1.4, size=n).astype(float),
            "home_ints": rng.poisson(0.7, size=n).astype(float),
            "home_rush_yds": rng.normal(128.0, 35.0, size=n).clip(40, 235),
            "home_rush_att": rng.normal(28.0, 5.0, size=n).clip(14, 44),
            "home_qb_rush_yds": rng.normal(3.0, 4.0, size=n).clip(0, 20),
            "home_score": hm_sc,
            "home_1q_score": (hm_sc * 0.23).round(0),
            "home_1h_score": (hm_sc * 0.47).round(0),
            "home_fg_made": rng.poisson(1.6, size=n).astype(float),
            "home_kicking_pts": rng.normal(7.2, 3.0, size=n).clip(1, 18),
            "home_sacks": rng.poisson(2.0, size=n).astype(float),
            "home_wr1_longest_rec": rng.normal(20.0, 7.0, size=n).clip(6, 48),
        },
    }
    sample_dk = {
        "one_sided_or_multi_count": 500,
        "two_sided_markets": [
            {"category_name": "Game Lines", "market_name": "Spread", "player_name": "", "line": -1.5, "side_a_label": "KC Chiefs", "side_a_odds": 101, "side_a_points": -1.5, "side_b_label": "LA Rams", "side_b_odds": -121, "side_b_points": 1.5},
            {"category_name": "Game Lines", "market_name": "Total", "player_name": "", "line": 43.5, "side_a_label": "Over", "side_a_odds": -107, "side_a_points": 43.5, "side_b_label": "Under", "side_b_odds": -112, "side_b_points": 43.5},
            {"category_name": "Passing Props", "market_name": "Patrick Mahomes Passing Yards O/U", "player_name": "Patrick Mahomes", "line": 246.5, "side_a_label": "Over", "side_a_odds": -113, "side_a_points": 246.5, "side_b_label": "Under", "side_b_odds": -111, "side_b_points": 246.5},
            {"category_name": "Receiving Props", "market_name": "Travis Kelce Receiving Yards O/U", "player_name": "Travis Kelce", "line": 48.5, "side_a_label": "Over", "side_a_odds": -110, "side_a_points": 48.5, "side_b_label": "Under", "side_b_odds": -115, "side_b_points": 48.5},
            {"category_name": "Defensive Props", "market_name": "Myles Garrett Total Sacks O/U", "player_name": "Myles Garrett", "line": 0.75, "side_a_label": "Over", "side_a_odds": -115, "side_a_points": 0.75, "side_b_label": "Under", "side_b_odds": -108, "side_b_points": 0.75},
            {"category_name": "H2H Player Props", "market_name": "Blake Corum & Kenneth Walker III - Rushing Yards Total", "player_name": "Blake Corum & Kenneth Walker III -", "line": 137.5, "side_a_label": "Over", "side_a_odds": -114, "side_a_points": 137.5, "side_b_label": "Under", "side_b_odds": -111, "side_b_points": 137.5},
        ],
    }
    stats_pq = Path(__file__).resolve().parents[2] / "data" / "nflverse" / "stats_player_week_2026.parquet"
    eval_res = build_conserved_player_vectors_and_evaluate_360(
        away="KC",
        home="LA",
        mc=mc,
        dk_board=sample_dk,
        an_splits={"books_count": 7, "line_movement": {"total_open_to_cons": -4.0}, "consensus": {}},
        ngs_profiles={"players_by_lower_name": {}},
        health={"espn_summary_injuries": {"KC": [], "LA": [{"name": "Puka Nacua", "status": "Injured Reserve"}, {"name": "Davante Adams", "status": "Injured Reserve"}]}},
        stats_parquet=stats_pq,
    )
    assert eval_res["markets_matched_to_conserved_vectors"] >= 5
    assert eval_res["la_double_wr_vacuum_sinkhorn"]["mass_moved"] > 0.40
    assert all(r["confidence_100"].endswith("/100") for r in eval_res["all_evaluated_markets"])
    assert len(eval_res["sgp_copula_candidates"]) >= 2
    assert eval_res["correlated_portfolio_kelly"]["schema"] == "gse_correlated_portfolio_kelly_v1"
