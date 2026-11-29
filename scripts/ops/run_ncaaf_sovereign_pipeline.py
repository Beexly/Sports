#!/usr/bin/env python3
"""
End-to-End NCAAF / CFB Sovereign Engine Runner.

1. Harvests fresh live & 2026 FBS season games + Action Network Pinnacle/soft-book odds & splits +
   ESPN team stats/news + Open-Meteo venue weather & altitude (`data/ncaaf/fbs_games_2026_live.json`).
2. Executes chronological Walk-Forward OOS Calibration on 2026 FBS games and 2,034 settled NCAAF
   markets (`data/ncaaf/ncaaf_walkforward_calibration_2026.json`).
3. Simulates & grades every upcoming pre-kickoff Rivalry Saturday game (`STATUS_SCHEDULED`) via
   Phase I Odds-Last 10k Negative-Binomial drive sims, Empirical NCAAF Key-Number Dist,
   BK-528 NCAA sack-adjusted QB rush model, and Canonical 21,419-Eq Spine
   (`data/ncaaf/ncaaf_2026_11_28_rivalry_saturday_card.json`).
4. Emits trainer feed under `brain/feeds/2026-11-28/` and pure 7-bit ASCII research dossier under
   `docs/predictions/research/2026-11-28/`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.ncaaf.data_ingestor import (  # noqa: E402
    DEFAULT_FBS_DATA_PATH,
    harvest_2026_fbs_and_live_slate,
)
from intelligence.ncaaf.sovereign_ncaaf_engine import evaluate_ncaaf_slate  # noqa: E402
from intelligence.ncaaf.walkforward_calibration import (  # noqa: E402
    DEFAULT_CALIBRATION_OUT_PATH,
    run_ncaaf_walkforward_calibration,
)


def _ensure_ascii(text: str) -> str:
    return (
        text.replace("\u2014", "--")
        .replace("\u2013", "-")
        .replace("\u2264", "<=")
        .replace("\u2265", ">=")
        .encode("ascii", errors="replace")
        .decode("ascii")
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run NCAAF / CFB Sovereign Pipeline")
    parser.add_argument("--slate-date", default="20261128", help="YYYYMMDD slate date")
    args = parser.parse_args(argv)
    slate_date = str(args.slate_date)

    bundle = harvest_2026_fbs_and_live_slate(slate_date_yyyymmdd=slate_date, output_path=DEFAULT_FBS_DATA_PATH)
    cal = run_ncaaf_walkforward_calibration(bundle, output_path=DEFAULT_CALIBRATION_OUT_PATH)
    card = evaluate_ncaaf_slate(bundle, walkforward_cal=cal, repo_root=REPO_ROOT)

    card_path = REPO_ROOT / "data" / "ncaaf" / "ncaaf_2026_11_28_rivalry_saturday_card.json"
    card_path.write_text(json.dumps(card, indent=2) + "\n", encoding="utf-8")

    # Emit trainer-ready feed (never write brain/mind.jsonl directly)
    feed_path = REPO_ROOT / "brain" / "feeds" / "2026-11-28" / "ncaaf_sovereign_model_and_walkforward_feed.jsonl"
    feed_path.parent.mkdir(parents=True, exist_ok=True)
    bm_a = cal["fbs_season_walkforward"]
    bm_b = cal["market_splits_calibrator"]["benchmark_b"]
    feed_records = [
        {
            "schema": "gse.mind_feed.ncaaf_calibration.v2",
            "date": f"{slate_date[:4]}-{slate_date[4:6]}-{slate_date[6:8]}",
            "sport": "NCAAF",
            "fbs_games_harvested": bundle["total_2026_fbs_games"],
            "completed_fbs_games": bundle["completed_2026_fbs_games"],
            "fitted_hfa_pts": card["ratings_summary"]["fitted_hfa_pts"],
            "fitted_margin_sigma": card["ratings_summary"]["fitted_margin_sigma"],
            "fbs_walkforward_oos": {k: bm_a.get(k) for k in ("n_oos_games", "oos_mae_pts", "oos_rmse_pts", "brier", "ece", "accuracy")},
            "settled_markets_oos": {
                "n_oos": bm_b.get("n_oos"),
                "event_overlap_count": bm_b.get("event_overlap_count"),
                "market_fair_brier": (bm_b.get("market_fair_oos") or {}).get("brier"),
                "model_brier": (bm_b.get("model_calibrated_oos") or {}).get("brier"),
                "brier_skill_score": bm_b.get("brier_skill_score"),
                "beats_market_fair_brier": bm_b.get("beats_market_fair_brier"),
                "readiness_tier": ((bm_b.get("readiness_gate") or {}).get("readiness_tier")),
            },
            "pre_kickoff_slate_receipt_sha256": card["pre_kickoff_slate_receipt_sha256"],
        }
    ]
    for g in card["games"][:25]:
        feed_records.append({
            "schema": "gse.mind_feed.ncaaf_game_eval.v1",
            "game_id": g["game_id"],
            "matchup": g["matchup"],
            "kickoff_utc": g["kickoff_utc"],
            "phase1_internal_sha256": g["phase1_internal_sha256"],
            "mu_margin_internal": g["mu_margin_internal"],
            "mu_total_internal": g["mu_total_internal"],
            "sim_sd_margin": g.get("sim_sd_margin"),
            "sim_p_home_win": g["sim_p_home_win"],
            "weather": g["situational_overlay"]["weather_altitude"],
        })
    feed_path.write_text("\n".join(json.dumps(r, ensure_ascii=True) for r in feed_records) + "\n", encoding="utf-8")

    # Write strict 7-bit ASCII research dossier honoring quarantine gate
    dossier_path = REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-28" / "ncaaf-sovereign-model-and-rivalry-saturday-dossier-2026-11-28.md"
    dossier_path.parent.mkdir(parents=True, exist_ok=True)
    rs = card["ratings_summary"]
    rg = bm_b.get("readiness_gate") or {}
    lines = [
        "# NCAAF / CFB Sovereign Model, Walk-Forward OOS Calibration & Pre-Kickoff Slate Dossier",
        "",
        f"- **Generated UTC:** `{card['generated_at_utc']}`",
        f"- **Pre-Kickoff Slate Receipt SHA-256:** `{card['pre_kickoff_slate_receipt_sha256']}`",
        f"- **Live FBS Dataset:** `{bundle['total_2026_fbs_games']}` total games (`{bundle['completed_2026_fbs_games']}` completed, `{bundle['scheduled_today_count']}` pre-kickoff scheduled, `{bundle['team_stats_count']}` ESPN team stat profiles, `{bundle['action_network_games_matched']}` Action Network multi-book splits matched)",
        f"- **Fitted College Parameters (Zero NFL Constants):** `sigma = {rs['fitted_margin_sigma']}` pts (never NFL 13.45), `HFA = {rs['fitted_hfa_pts']}` pts, `league_ppg = {rs['league_ppg']}` pts",
        "",
        "## 1. Benchmark A -- Expanding 2026 FBS Season Walk-Forward (Weeks 4-13 OOS)",
        "",
        f"- **OOS Games Evaluated:** `{bm_a.get('n_oos_games')}`",
        f"- **OOS Margin MAE / RMSE:** `{bm_a.get('oos_mae_pts')}` / `{bm_a.get('oos_rmse_pts')}` pts (`resid_sd = {bm_a.get('oos_residual_sd_pts')}`)",
        f"- **OOS Straight-Up Win Accuracy:** `{bm_a.get('accuracy')}` (95% Wilson LCB `{bm_a.get('wilson_lcb_95')}`)",
        f"- **OOS Brier / Log-Loss / ECE:** `{bm_a.get('brier')}` / `{bm_a.get('log_loss')}` / `{bm_a.get('ece')}`",
        f"- **Gaussian Empirical CRPS / Causal CSP 90% Coverage:** `{((bm_a.get('empirical_margin_crps') or {}).get('crps_mean'))}` pts / `{((bm_a.get('manokhin_csp_adaptive_90') or {}).get('causal_oos_90_coverage'))}` (n=`{((bm_a.get('manokhin_csp_adaptive_90') or {}).get('causal_oos_90_n'))}`)",
        "",
        "## 2. Benchmark B -- Verified ESPN Closing-Line Settled NCAAF Markets Walk-Forward OOS",
        "",
        f"- **Train <= 2026-11-08 / OOS > 2026-11-08:** `{bm_b.get('n_train')}` / `{bm_b.get('n_oos')}` unique settled markets (`event_overlap_count = {bm_b.get('event_overlap_count')}`)",
        f"- **Market Fair OOS Brier / ECE:** `{(bm_b.get('market_fair_oos') or {}).get('brier')}` / `{(bm_b.get('market_fair_oos') or {}).get('ece')}`",
        f"- **GSE NCAAF Calibrated OOS Brier / ECE:** `{(bm_b.get('model_calibrated_oos') or {}).get('brier')}` / `{(bm_b.get('model_calibrated_oos') or {}).get('ece')}`",
        f"- **Brier Improvement / Skill Score:** `{bm_b.get('brier_delta_improvement')}` (`BSS = {bm_b.get('brier_skill_score')}`, beats market = `{bm_b.get('beats_market_fair_brier')}`)",
        f"- **Flat-1u >= 2.5% Edge OOS Bets:** `{(bm_b.get('flat_1u_betting_audit_2p5pct_edge') or {}).get('n_bets')}` bets, net `{(bm_b.get('flat_1u_betting_audit_2p5pct_edge') or {}).get('net_units')}u` (`ROI = {(bm_b.get('flat_1u_betting_audit_2p5pct_edge') or {}).get('roi')}`)",
        f"- **Honest Readiness Gate Verdict:** `{rg.get('readiness_tier')}` (`publish_official_picks_allowed = {rg.get('publish_official_picks_allowed')}`; reasons: `{'; '.join(str(x) for x in (rg.get('reasons') or []))}`)",
        f"- **Proper Scoring Corpus Audit (Clustered by game_id):** `Spiegelhalter Z = {((bm_b.get('spiegelhalter_z') or {}).get('z_score'))}`, `Siegert BSS = {((bm_b.get('siegert_decomposition') or {}).get('brier_skill_score'))}`, `Merkle-Flores dBrier 95% CI = [{((bm_b.get('merkle_flores_paired_ci') or {}).get('delta_brier_improvement') or {}).get('ci_low')}, {((bm_b.get('merkle_flores_paired_ci') or {}).get('delta_brier_improvement') or {}).get('ci_high')}]`, `Stratified Placebo p = {((bm_b.get('shuffled_time_placebo') or {}).get('placebo_p_value'))}`",
        "",
        f"## 3. Pre-Kickoff Evaluations ({card['pre_kickoff_games_evaluated']} Games Audited | Published Paid Edges: {card['qualified_edges_count']} | Quarantined Paper Candidates: {card['paper_candidates_count']})",
        "",
        "| Matchup | Kickoff UTC | Market | Selection | Model Prob | Fair Prob | Best Price | Edge vs Fair | EV/1u | Kelly | Publish Allowed | Decision |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    rows_to_list = card["qualified_plays"][:15] if card["qualified_plays"] else card.get("paper_candidates", [])[:15]
    for p in rows_to_list:
        lines.append(
            f"| {p['matchup']} | {p['kickoff_utc'][:16]} | {p['market']} | {p['selection']} | "
            f"{p['p_model_calibrated']:.3f} | {p['p_market_fair']:.3f} | {p['best_odds']:+g} ({p['best_book']}) | "
            f"{p['edge_vs_fair']:+.3f} | {p['ev_per_unit']:+.3f} | {p['kelly_fraction']:.4f} | {p['publishAllowed']} | {p['decision']} |"
        )
    dossier_path.write_text(_ensure_ascii("\n".join(lines) + "\n"), encoding="ascii")

    print(json.dumps({
        "fbs_games": bundle["total_2026_fbs_games"],
        "completed_fbs": bundle["completed_2026_fbs_games"],
        "scheduled_today": bundle["scheduled_today_count"],
        "an_matched": bundle["action_network_games_matched"],
        "team_stats": bundle["team_stats_count"],
        "fitted_hfa_pts": rs["fitted_hfa_pts"],
        "fitted_margin_sigma": rs["fitted_margin_sigma"],
        "bench_a_oos_games": bm_a.get("n_oos_games"),
        "bench_a_su_acc": bm_a.get("accuracy"),
        "bench_b_n_oos": bm_b.get("n_oos"),
        "bench_b_overlap": bm_b.get("event_overlap_count"),
        "bench_b_fair_brier": (bm_b.get("market_fair_oos") or {}).get("brier"),
        "bench_b_model_brier": (bm_b.get("model_calibrated_oos") or {}).get("brier"),
        "pre_kickoff_eval": card["pre_kickoff_games_evaluated"],
        "qualified_edges": card["qualified_edges_count"],
        "paper_candidates": card["paper_candidates_count"],
        "receipt_sha256": card["pre_kickoff_slate_receipt_sha256"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
