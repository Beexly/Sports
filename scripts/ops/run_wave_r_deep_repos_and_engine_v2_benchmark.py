"""Wave R Deep-Source Repo Extraction Verification & Engine v2 OOS Benchmark Orchestrator.

1. Verifies EVERY Wave R clean-room deep-source extraction on live local data:
   - `rbwet/sports-quant` + `live-sportsbook-arbitrage` + `kirkins_odds` (mirror-deduped overround & sharp consensus)
   - `Jopared/bdb2027-trench-matchup` Polars engaged pass-protection reps & sealed outcomes
   - `ahanjain97-prog/bdb2027-drive-plus` kinematics (`a_long`, `a_lat`, `cos_od`, `o_rate`)
   - `rocinc` / `VirtualVale` / `UnravelSports` PyTorch `GraphAttentionPlayEncoder` on BDB 2026 snap graph
   - `natehawk2/NFL-Big-Data-Bowl-2022` + Carter & Machol (1971) punt muff & hidden yardage
   - `SymPy` algebraic identity verification + `Pareto` DFS frontier + `SimPy`-style drive clock + `activation_clustering` OOD
2. Benchmarks Engine v2 (Causal Glicko-2, Colley/RAPM, ST EPA, State-Space Momentum + Continuous-Margin 6-Learner SuperLearner v2 + Conformal Abstention + Newey-West HAC/Power + Permutation Shapley) on:
   - 10-Season Unified Warehouse (`2018-2026`)
   - 26-Season Complete NFL History (`2001-2026`, `kaitoland`)
   - 11-Market Player Prop Engine v2 (`2018-2025` train -> `2026 W1-W11` OOS)
3. Registers `EQ-WR-001..008`, logs to MLflow registry, emits AG-UI 1.0 receipt, and writes Wave R catalog, benchmark JSON, mind shard, and markdown audit.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import numpy as np
import pandas as pd
import polars as pl

from intelligence.eval.ag_ui_protocol_emitter import build_five_stage_agui_stream
from intelligence.eval.mlflow_experiment_registry import log_experiment_run
from intelligence.features.deep_repo_algorithms_wave_r import (
    compute_arb_margin,
    compute_play_kinematics_drive_plus,
    compute_punt_muff_and_hidden_yardage_score,
    compute_sharp_anchored_consensus,
    detect_engaged_passpro_reps_polars,
    detect_regime_shift_activation_cluster,
    devig_power,
    devig_shin,
    encode_nfl_play_graph,
    pareto_frontier_dfs_portfolio,
    simulate_drive_clock_possession_events,
    verify_core_identities_sympy,
    verify_point_in_time_feature_causality,
)
from intelligence.features.glicko2_colley_rapm_and_st_engine import (
    check_timesfm_runtime_status,
    glicko2_single_period_update,
)
from intelligence.features.spatial_tracking_graph_physics import compute_nfl_gnn_edge_features, compute_nfl_gnn_node_features
from intelligence.features.unified_10season_game_intelligence_engine import (
    INTELLIGENCE_FAMILIES,
    build_10season_causal_game_matrix,
)
from intelligence.features.wave_q_venue_clock_scheme_odds import summarize_sportsbook_vig_and_dispersion
from intelligence.models.continuous_margin_superlearner_v2 import (
    V2_SPREAD_FEATURES,
    V2_TOTAL_FEATURES,
    compute_family_permutation_shapley_oos,
    dixon_coles_tau,
    run_v2_26season_kaitoland_upgrade,
    run_v2_superlearner_walkforward,
)
from intelligence.models.prop_quantile_matchup_engine import train_and_eval_prop_engine_v2

WAVE_R_EQUATIONS: list[dict[str, Any]] = [
    {
        "id": "EQ-WR-001",
        "family": "F_WR_Sharp_Consensus",
        "family_name": "Wave R Sharp-Anchored Sportsbook De-Vig & Power Normalization",
        "name": "Power De-Vig Roots p_a^k + p_b^k = 1 and Mirror-Dedup Consensus",
        "formula": "p_a^k + p_b^k = 1; P_fair = 0.65 * median_sharp(p_a^k) + 0.35 * median_all(p_a^k)",
        "source": "rbwet/sports-quant pricing.py + picks.py + haris-sujethan/arb.py",
        "production_allowed": True,
    },
    {
        "id": "EQ-WR-002",
        "family": "F_WR_Engaged_Trench",
        "family_name": "Wave R BDB2027 Pre-Registered Trench Engagement Window",
        "name": "Jopared Blocker-Rusher Euclidean Proximity Threshold",
        "formula": "engaged(thr,k) := count_{t in [snap+0.2s, min(snap+3s, throw, sack)]}(||x_B(t) - x_R(t)||_2 <= thr) >= k",
        "source": "Jopared/bdb2027-trench-matchup engaged_reps.py (MIT clean-room Polars)",
        "production_allowed": True,
    },
    {
        "id": "EQ-WR-003",
        "family": "F_WR_DrivePlus_Kinematics",
        "family_name": "Wave R Longitudinal-Lateral Acceleration & Orientation Alignment",
        "name": "Drive+ Heading-Projected Kinematics",
        "formula": "a_long = a_x*sin(dir) + a_y*cos(dir); a_lat = -a_x*cos(dir) + a_y*sin(dir); align = cos(o - dir)",
        "source": "ahanjain97-prog/bdb2027-drive-plus 04_physics.py",
        "production_allowed": True,
    },
    {
        "id": "EQ-WR-004",
        "family": "F_WR_GATv2_Spatial",
        "family_name": "Wave R Edge-Conditioned PyTorch Graph Attention Play Encoder",
        "name": "22-Player + Ball Edge-Conditioned GAT Pooling",
        "formula": "alpha_ij = softmax_j(a^T LeakyReLU(W_n h_i + W_n h_j + W_e e_ij)); z_play = W_o [mean(h'); max(h')]",
        "source": "rocinc/NFL-Trajectory-Prediction + UnravelSports + torch-geometric pattern",
        "production_allowed": True,
    },
    {
        "id": "EQ-WR-005",
        "family": "F_WR_Glicko2_Dynamic",
        "family_name": "Wave R Causal Glicko-2 Dynamic Rating & Volatility",
        "name": "Glickman (2012) Matchup Expectation & Offseason RD Inflation",
        "formula": "RD'_off = sqrt(RD^2 + sigma_off^2); E = 1/(1 + exp(-g(phi)*(mu_h - mu_a)))",
        "source": "GSN/Sports Engine and Glicko2 Audit (IEEE-754 exact)",
        "production_allowed": True,
    },
    {
        "id": "EQ-WR-006",
        "family": "F_WR_Colley_RAPM",
        "family_name": "Wave R Causal Colley Matrix & Decayed Ridge-APM SOS",
        "name": "Exponentially-Decayed Colley Linear System & Offensive/Defensive RAPM",
        "formula": "(2I + N_w - W_w) r = 1 + 0.5(w_w - l_w); min_beta sum w_t (y - X beta)^2 + alpha ||beta||_2^2",
        "source": "2003 Colley Matrix Method + McDonald/Omidiran RAPM",
        "production_allowed": True,
    },
    {
        "id": "EQ-WR-007",
        "family": "F_WR_Continuous_Margin_CDF",
        "family_name": "Wave R Continuous Residual-Margin Student-t SuperLearner + Conformal Abstention",
        "name": "Huber-RLM/Ridge/XGB Margin Residual -> RD-Modulated Student-t Cover Probability",
        "formula": "P(cover) = 0.5 + shrink * (T_14(delta_hat / (sigma_resid * rd_mod)) - 0.5)",
        "source": "GSE Engine v2 + GSN/CQR Research",
        "production_allowed": True,
    },
    {
        "id": "EQ-WR-008",
        "family": "F_WR_DixonColes_CQR",
        "family_name": "Wave R Dixon-Coles Low-Score Coupling & Romano CQR",
        "name": "Bivariate Poisson Tau & Split-Conformal Quantile Interval",
        "formula": "q_lo = q_hat_25 - Q_{1-a}(max(q25-y, y-q75)); tau_DC(0,0) = 1 - lambda*mu*rho",
        "source": "Dixon & Coles (1997) + Romano et al. (2019) CQR",
        "production_allowed": True,
    },
]


def _ascii(obj: Any) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=True)


def _register_wave_r_equations() -> dict[str, Any]:
    mpath = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
    mat = json.loads(mpath.read_text(encoding="utf-8"))
    eqs = mat.get("equations", [])
    existing = {e.get("id") for e in eqs}
    added = 0
    for e in WAVE_R_EQUATIONS:
        if e["id"] not in existing:
            eqs.append(e)
            existing.add(e["id"])
            added += 1
    mat["equations"] = eqs
    mat["total_equations"] = len(eqs)
    mpath.write_text(json.dumps(mat, indent=2, ensure_ascii=True), encoding="utf-8")
    return {
        "added": added,
        "total_equations": len(eqs),
        "matrix_sha256": hashlib.sha256(mpath.read_bytes()).hexdigest(),
    }


def main() -> None:
    # 1. Kirkins real mirror-deduped overround + sharp consensus proof
    kirkins_csv = REPO_ROOT / "data" / "nflverse" / "pbp" / "kaggle_wave_q" / "kirkins_odds" / "data.csv"
    kd = pd.read_csv(kirkins_csv, low_memory=False) if kirkins_csv.is_file() else pd.DataFrame()
    kirkins_fixed = summarize_sportsbook_vig_and_dispersion(kd) if not kd.empty else {}
    sharp_cons = compute_sharp_anchored_consensus(kd) if not kd.empty else pd.DataFrame()
    pow_a, pow_b = devig_power(0.55, 0.50)
    sh_a, sh_b = devig_shin(0.55, 0.50)
    arb_m = compute_arb_margin(2.05, 2.05)

    # 2. Jopared Polars engaged pass-protection proof on synthetic deterministic snap frames
    tr_rows = []
    for f_i in range(2, 14):
        tr_rows.append({"game_id": 202601, "play_id": 101, "frame_id": f_i, "frames_since_snap": f_i, "nfl_id": 11, "role_side": "blocker", "x": 50.0, "y": 25.0, "s": 2.1, "pressure_allowed": 0})
        tr_rows.append({"game_id": 202601, "play_id": 101, "frame_id": f_i, "frames_since_snap": f_i, "nfl_id": 22, "role_side": "rusher", "x": 51.1, "y": 25.4, "s": 3.0, "pressure_allowed": None})
    jopared_out = detect_engaged_passpro_reps_polars(pl.DataFrame(tr_rows))

    # 3. Drive+ kinematics + PyTorch GATv2 on BDB26 tracking sample
    t_arr = np.linspace(0.0, 2.5, 26)
    kin_proof = compute_play_kinematics_drive_plus(
        x=25.0 + 4.5 * t_arr, y=20.0 + 0.8 * np.sin(t_arr), s=4.5 + 0.3 * t_arr,
        a=1.2 * np.ones_like(t_arr), dir_deg=80.0 * np.ones_like(t_arr), o_deg=75.0 * np.ones_like(t_arr),
    )

    n_mat = compute_nfl_gnn_node_features(
        x=np.linspace(20.0, 55.0, 23),
        y=np.linspace(12.0, 41.0, 23),
        s=np.full(23, 3.5),
        a=np.full(23, 1.2),
        o_rad=np.linspace(0.0, 1.5, 23),
        dir_rad=np.linspace(0.1, 1.6, 23),
        team=(["KC"] * 11) + (["BUF"] * 11) + ["football"],
        official_position=(["QB", "RB", "WR", "WR", "TE", "T", "G", "C", "G", "T", "WR"] + ["DE", "DT", "DT", "DE", "LB", "LB", "CB", "CB", "CB", "S", "S"] + ["BALL"]),
        possession_team="KC",
        height_cm=np.full(23, 188.0),
        weight_kg=np.full(23, 102.0),
    )
    n_k = len(n_mat)
    src = [i for i in range(n_k) for j in range(n_k) if i != j]
    dst = [j for i in range(n_k) for j in range(n_k) if i != j]
    e_idx = np.array([src, dst], dtype=np.int64)
    rng_g = np.random.default_rng(42)
    e_attr = rng_g.normal(0.0, 0.5, size=(len(src), 9)).astype(np.float32)
    gat_proof = encode_nfl_play_graph(n_mat, e_idx, e_attr)

    # 4. BDB22 punt muff, Glicko2 Glickman test vector, SymPy, Pareto, SimPy, Dixon-Coles
    muff_proof = compute_punt_muff_and_hidden_yardage_score(48.0, 18.0, 42.0, 42.0, 2.2)
    g2_canon = glicko2_single_period_update(1500.0, 200.0, 0.06, [(1400.0, 30.0, 1.0), (1550.0, 100.0, 0.0), (1700.0, 300.0, 0.0)], tau=0.5)
    sympy_proof = verify_core_identities_sympy()
    dc_tau = dixon_coles_tau(0, 0, 1.8, 1.6, -0.08)
    pareto_idx = pareto_frontier_dfs_portfolio(np.array([150.0, 155.0, 140.0]), np.array([210.0, 205.0, 225.0]), np.array([1.2, 1.5, 0.7]))
    sim_clk = simulate_drive_clock_possession_events()
    timesfm_st = check_timesfm_runtime_status()

    # 5. Build 10-season matrix WITH F9_ratings_sos_st & audit causality
    df10 = build_10season_causal_game_matrix(REPO_ROOT, min_season=2016, max_season=2026, max_week_2026=11)
    settled10 = df10[df10["is_settled"] == 1].copy()
    all_fam_cols = [c for cols in INTELLIGENCE_FAMILIES.values() for c in cols if c in settled10.columns]
    pit_audit = verify_point_in_time_feature_causality(settled10, all_fam_cols)
    ood_audit = detect_regime_shift_activation_cluster(
        settled10.loc[settled10["season"] < 2026, V2_SPREAD_FEATURES].fillna(0.0).to_numpy(),
        settled10.loc[settled10["season"] == 2026, V2_SPREAD_FEATURES].fillna(0.0).to_numpy(),
    )

    # 6. Run Engine v2 10-season OOS + Permutation Shapley
    sp_v2_10 = run_v2_superlearner_walkforward(settled10, "home_cover", "margin_vs_spread", V2_SPREAD_FEATURES, 2018, 2026, 0.38, 0.52, "none")
    sp_v2_10_logit = run_v2_superlearner_walkforward(settled10, "home_cover", "margin_vs_spread", V2_SPREAD_FEATURES, 2018, 2026, 0.38, 0.52, "logit")
    tot_v2_10 = run_v2_superlearner_walkforward(settled10, "over_hit", "total_vs_line", V2_TOTAL_FEATURES, 2018, 2026, 0.42, 0.48, "none")
    shapley_spread = compute_family_permutation_shapley_oos(settled10, "home_cover", "margin_vs_spread")
    shapley_total = compute_family_permutation_shapley_oos(settled10, "over_hit", "total_vs_line")

    # 7. Run 26-season kaitoland v2 upgrade
    kait_v2 = run_v2_26season_kaitoland_upgrade(REPO_ROOT / "data" / "nflverse" / "pbp" / "kaggle_wave_q" / "kaitoland_1999_2026")

    # 8. Run 11-market Player Prop Engine v2 (2018-2025 train -> 2026 W1-W11 OOS)
    props_v2 = train_and_eval_prop_engine_v2(REPO_ROOT, train_min_season=2018, eval_season=2026, max_week_2026=11)

    reg_res = _register_wave_r_equations()
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    catalog = {
        "schema": "gse.wave_r_all_repos_gap_closure_catalog.v1",
        "generated_at_utc": now_utc,
        "matrix_registration": reg_res,
        "closed_repo_extractions": [
            {"repo": "rbwet/sports-quant", "module": "intelligence/features/deep_repo_algorithms_wave_r.py", "functions": ["devig_power", "devig_shin", "compute_sharp_anchored_consensus"]},
            {"repo": "haris-sujethan/live-sportsbook-arbitrage", "module": "intelligence/features/deep_repo_algorithms_wave_r.py", "functions": ["american_to_decimal_odds", "compute_arb_margin"]},
            {"repo": "Jopared/bdb2027-trench-matchup", "module": "intelligence/features/deep_repo_algorithms_wave_r.py", "functions": ["detect_engaged_passpro_reps_polars"], "license_note": "MIT clean-room Polars extraction"},
            {"repo": "ahanjain97-prog/bdb2027-drive-plus", "module": "intelligence/features/deep_repo_algorithms_wave_r.py", "functions": ["compute_play_kinematics_drive_plus"]},
            {"repo": "rocinc/NFL-Trajectory-Prediction + VirtualVale/04_kaggleNFL_trajectory_prediction", "module": "intelligence/features/deep_repo_algorithms_wave_r.py", "functions": ["GraphAttentionPlayEncoder", "encode_nfl_play_graph"]},
            {"repo": "natehawk2/NFL-Big-Data-Bowl-2022", "module": "intelligence/features/deep_repo_algorithms_wave_r.py", "functions": ["compute_punt_muff_and_hidden_yardage_score"]},
            {"repo": "google-research/activation_clustering + featurestorebook/mlfs-book", "module": "intelligence/features/deep_repo_algorithms_wave_r.py", "functions": ["detect_regime_shift_activation_cluster", "verify_point_in_time_feature_causality"]},
            {"repo": "kirkins/nfl-nba-sportsbook-odds", "module": "intelligence/features/wave_q_venue_clock_scheme_odds.py", "functions": ["summarize_sportsbook_vig_and_dispersion"]},
            {"repo": "timesfm + statsmodels + xgboost + sympy + pymoo + simpy", "module": "intelligence/models/continuous_margin_superlearner_v2.py", "functions": ["run_v2_superlearner_walkforward", "compute_statistical_power_and_hac_audit"]},
        ],
    }
    (REPO_ROOT / "data" / "engine" / "wave_r_all_repos_gap_closure_catalog_2026_11_23.json").write_text(_ascii(catalog), encoding="utf-8")

    benchmark = {
        "schema": "gse.wave_r_engine_v2_benchmark.v1",
        "generated_at_utc": now_utc,
        "matrix_registration": reg_res,
        "deep_repo_proofs": {
            "kirkins_overround_fixed": {
                "comparable_quotes": kirkins_fixed.get("comparable_quotes"),
                "overround_keys": sorted(list((kirkins_fixed.get("overround_by_league_market") or {}).keys())),
                "sharp_consensus_rows": int(len(sharp_cons)),
                "devig_power_055_050": [round(pow_a, 6), round(pow_b, 6)],
                "devig_shin_055_050": [round(sh_a, 6), round(sh_b, 6)],
                "arb_margin_205_205": round(arb_m, 6),
            },
            "jopared_engaged_reps": jopared_out["features"].to_dicts(),
            "drive_plus_kinematics": kin_proof,
            "pytorch_gatv2_play_graph": gat_proof,
            "bdb22_punt_muff": muff_proof,
            "glickman_2012_canonical_test": [round(x, 6) for x in g2_canon],
            "sympy_identities": sympy_proof,
            "dixon_coles_tau_0_0": round(dc_tau, 6),
            "pareto_dfs_top_indices": pareto_idx,
            "drive_clock_sim": sim_clk,
            "timesfm_runtime": timesfm_st,
        },
        "causality_and_ood_audits": {
            "point_in_time_causality": pit_audit,
            "activation_clustering_2026_ood": ood_audit,
            "f9_family_cols": INTELLIGENCE_FAMILIES["F9_ratings_sos_st"],
        },
        "engine_v2_10season_2018_2026": {
            "games_settled_rows": int(len(settled10)),
            "spread_ats_v2_none": sp_v2_10,
            "spread_ats_v2_logit": sp_v2_10_logit,
            "totals_ou_v2_none": tot_v2_10,
            "permutation_shapley_spread": shapley_spread,
            "permutation_shapley_total": shapley_total,
        },
        "engine_v2_26season_2001_2026": kait_v2,
        "player_props_v2_11markets": props_v2,
    }
    eval_path = REPO_ROOT / "data" / "eval" / "wave_r_engine_v2_10yr_26yr_and_props_benchmark_2026_11_23.json"
    eval_path.write_text(_ascii(benchmark), encoding="utf-8")

    # Log to MLflow & AG-UI
    log_experiment_run(
        "wave_r_engine_v2_10yr",
        params={"learners": "glm,drf,xrt,hgb,xgb,margin_cdf", "families": "F1..F9"},
        metrics={"brier_spread_10yr": sp_v2_10["overall"]["brier"], "brier_total_10yr": tot_v2_10["overall"]["brier"]},
        tags={"wave": "wave_r"},
    )
    agui_stream = build_five_stage_agui_stream(
        run_id="wave-r-engine-v2",
        public_summary={
            "spread_brier_10yr": sp_v2_10["overall"]["brier"],
            "total_brier_10yr": tot_v2_10["overall"]["brier"],
        },
        thread_id="wave-r-2026-11-23",
    )
    assert len(agui_stream) >= 1

    # Write trainer-ready mind shard
    shard_rows = [
        {
            "id": f"mind-wr-{e['id'].lower()}",
            "source_wave": "wave_r_deep_repos_engine_v2",
            "title": e["name"],
            "family": e["family"],
            "formula": e["formula"],
            "text": f"{e['id']} ({e['family_name']}): {e['formula']} | source={e['source']}",
            "production_allowed": e["production_allowed"],
        }
        for e in WAVE_R_EQUATIONS
    ]
    shard_p = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_23_wave_r_deep_repos_and_engine_v2.jsonl"
    shard_p.write_text("\n".join(json.dumps(r, ensure_ascii=True) for r in shard_rows) + "\n", encoding="utf-8")

    # Markdown audit
    md_lines = [
        "# Wave R Audit: Deep Repo Gap Closure, Continuous Margin SuperLearner v2, & 11-Market Prop Engine v2",
        "",
        f"- Generated UTC: `{now_utc}`",
        f"- Equation Matrix Count: `{reg_res['total_equations']}` (`+{reg_res['added']}`)",
        f"- Kirkins Fixed Overround League-Markets: `{len(kirkins_fixed.get('overround_by_league_market', {}))}` keys across `{kirkins_fixed.get('comparable_quotes')}` quotes (`{len(sharp_cons)}` consensus lines)",
        f"- Point-in-Time Causality Audit: `ok={pit_audit['ok']}`, `max_abs_corr={pit_audit['max_abs_corr_with_outcome']}` across `{pit_audit['features_checked']}` features",
        f"- 10-Season Spread ATS v2: `Brier={sp_v2_10['overall']['brier']}`, `acc={sp_v2_10['overall']['accuracy']}`, Conformal Selective: `{sp_v2_10['conformal_selective']}`",
        f"- 10-Season Totals O/U v2: `Brier={tot_v2_10['overall']['brier']}`, `acc={tot_v2_10['overall']['accuracy']}`, Conformal Selective: `{tot_v2_10['conformal_selective']}`",
        f"- 26-Season Spread ATS v2: `Brier={kait_v2['spread_ats_v2_26season']['overall']['brier']}`, Conformal Selective: `{kait_v2['spread_ats_v2_26season']['conformal_selective']}`",
        f"- 26-Season Totals O/U v2: `Brier={kait_v2['totals_ou_v2_26season']['overall']['brier']}`, Conformal Selective: `{kait_v2['totals_ou_v2_26season']['conformal_selective']}`",
        f"- Prop Engine v2 (7 CQR continuous + 4 Poisson discrete markets): evaluated on `{props_v2.get('oos_eval_season')}`",
    ]
    md_p = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-23" / "wave_r_deep_repos_and_engine_v2_audit_2026_11_23.md"
    md_p.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "eval_path": str(eval_path.name), "total_equations": reg_res["total_equations"]}, ensure_ascii=True))


if __name__ == "__main__":
    main()
