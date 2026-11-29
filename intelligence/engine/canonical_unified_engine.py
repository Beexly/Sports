"""
Canonical Unified 3-Engine Spine for Galaxy Sports Edge.

Brings together all three previously disconnected prediction engines into ONE shared
execution and cross-validation backbone:
  - Engine 1: `scripts/ops/build_week12_sunday_sniper_card.py` (Calibrated Sniper Card)
  - Engine 2: `scripts/ops/gse_connected_game_workflow.py` (5-Stage Coach-Mind + JEV + 10k Sims)
  - Engine 3: `packages/ingestion-pipeline/src/generate-signal-slate.ts` + TS Bridge

Every evaluated game passes through:
  1. Canonical fixture key (`YYYY-MM-DD|AWAY@HOME` via `cross_venue_ladder_join`).
  2. Deduplicated 271-AST equation spine (`full_21419_equation_accountability_engine`, 21,419 rows).
  3. Stranded signal module dynamic bridge (`trust-signals`, `qb-behavior`, `ratings`, `newregime`, `coaching/causal_*`).
  4. Connected Workflow dossier cross-check & 3-Engine disagreement arbiter.
  5. Market microstructure & Student-t SGP copula policy (`STEAM_EXECUTION_ROLE`, Action Splits, `18%` tax cap).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from intelligence.engine.continuous_multigrain_learning_loop import (
    load_team_multigrain_posterior,
)
from intelligence.engine.stranded_modules_dynamic_bridge import (
    evaluate_rescued_signal_modules,
)
from intelligence.engine.unified_stack_orchestrator import (
    evaluate_unified_stack_play,
    evaluate_v6_calibrated_fusion_and_prop_guard,
)
from intelligence.engine.unified_xsituational_and_settlement_bridge import (
    audit_game_xsituational_and_settlement,
)
from intelligence.equations.full_21419_equation_accountability_engine import (
    evaluate_canonical_271_shape_features,
    get_full_21419_accountability_summary,
)
from intelligence.equations.orthogonal_equation_pruner import (
    compute_promoted_orthogonal_residual,
)
from intelligence.markets.cross_venue_ladder_join import canonicalize_fixture_key
from intelligence.markets.hurdle_yardage_and_sgp_copula import (
    SgpLegSpec,
    evaluate_sgp_student_t_copula,
)
from intelligence.markets.nb2_prop_pricing_and_steam_detector import (
    STEAM_EXECUTION_ROLE,
    evaluate_action_network_split_signal,
)
from intelligence.kernels.sovereign_v70_gh12_minimind_openvino_doi5rung_mtpro2_lean_engine import (
    SOVEREIGN_V70_KERNEL_IDS,
    evaluate_sovereign_v70_suite,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def _clamp_p(val: float) -> float:
    return min(0.99, max(0.01, float(val)))


def _lookup_connected_dossier_prob(
    away_team: str,
    home_team: str,
    week: Optional[int],
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """Load Engine 2 Connected Workflow dossier probability if a verified dossier exists on disk."""
    eng_dir = repo_root / "data" / "engine"
    if not eng_dir.is_dir():
        return {"found": False}
    at = away_team.strip().lower()
    ht = home_team.strip().lower()
    cand_paths: List[Path] = []
    if week is not None:
        cand_paths.append(eng_dir / f"connected_workflow_dossier_{at}_{ht}_week{int(week)}.json")
    cand_paths.extend(sorted(eng_dir.glob(f"connected_workflow_dossier_{at}_{ht}_week*.json"), reverse=True))
    for p in cand_paths:
        if not p.is_file():
            continue
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
            br = (doc.get("stage2_jev_spine_and_10k_simulation") or {}).get("branch_a_tuten_out_primary") or {}
            # Check explicit cover prob if logged, fallback cleanly to away/home cover or win prob
            cov_h = br.get("home_cover_prob")
            if cov_h is None and br.get("away_cover_prob") is not None:
                cov_h = 1.0 - float(br["away_cover_prob"])
            win_h = br.get("home_win_prob")
            return {
                "found": True,
                "dossier_relpath": p.relative_to(repo_root).as_posix(),
                "master_bundle_sha256": doc.get("master_bundle_sha256"),
                "connected_home_cover_prob": round(float(cov_h), 4) if cov_h is not None else None,
                "connected_home_win_prob": round(float(win_h), 4) if win_h is not None else None,
                "projected_margin_mean": (br.get("home_margin_bal_minus_jax") or {}).get("mean")
                if isinstance(br.get("home_margin_bal_minus_jax"), dict)
                else None,
            }
        except Exception:
            continue
    return {"found": False}


def reconcile_three_engine_verdicts(
    engine1_sniper_prob: float,
    engine2_connected_prob: Optional[float] = None,
    engine3_web_signal_prob: Optional[float] = None,
    *,
    market_fair_prob: float = 0.5238,
    disagreement_veto_pp: float = 0.06,
) -> Dict[str, Any]:
    """
    Reconcile Engine 1 (Calibrated Sniper), Engine 2 (Connected Workflow 10k Sims),
    and Engine 3 (Web TS Signal Slate). Engine 1 remains primary calibrated probability;
    opposite-side divergence >= disagreement_veto_pp triggers CROSS_ENGINE_DISAGREEMENT_PASS.
    """
    p1 = _clamp_p(engine1_sniper_prob)
    probs: Dict[str, float] = {"engine1_sniper": round(p1, 6)}
    if engine2_connected_prob is not None:
        probs["engine2_connected"] = round(_clamp_p(engine2_connected_prob), 6)
    if engine3_web_signal_prob is not None:
        probs["engine3_web_signal"] = round(_clamp_p(engine3_web_signal_prob), 6)

    externals = [v for k, v in probs.items() if k != "engine1_sniper"]
    side1 = 1 if p1 >= 0.5 else -1
    max_diff = 0.0
    opposite = False
    agree_cnt = 1
    for ev in externals:
        diff = abs(p1 - ev)
        max_diff = max(max_diff, diff)
        side_e = 1 if ev >= 0.5 else -1
        if side_e != side1:
            opposite = True
        else:
            agree_cnt += 1

    conflict = bool(opposite and max_diff >= float(disagreement_veto_pp))
    if not externals:
        verdict = "ENGINE1_CALIBRATED_PRIMARY"
        consensus = p1
    elif conflict:
        verdict = "CROSS_ENGINE_DISAGREEMENT_PASS"
        # Conservative shrinkage toward 0.50 on active cross-engine disagreement
        consensus = 0.50
    else:
        verdict = "MULTI_ENGINE_COHERENT"
        w_sum = 0.70 * p1 + 0.30 * (sum(externals) / len(externals))
        consensus = w_sum

    return {
        "schema": "gse.three_engine_arbiter.v1",
        "engines_reporting": len(probs),
        "engines_agreeing": agree_cnt,
        "probs_by_engine": probs,
        "consensus_prob": round(consensus, 6),
        "edge_vs_market_fair": round(consensus - float(market_fair_prob), 6),
        "max_disagreement_pp": round(max_diff, 6),
        "cross_engine_conflict": conflict,
        "arbiter_verdict": verdict,
    }


def evaluate_game_on_canonical_unified_spine(
    game_ctx: Dict[str, Any],
    *,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """Run unified 21,419-equation, rescued-module, dossier, 3-engine & microstructure audit."""
    sport = str(game_ctx.get("sport") or "NFL").strip().upper()
    away = str(game_ctx.get("away_team") or "AWAY").upper()
    home = str(game_ctx.get("home_team") or "HOME").upper()
    gameday = str(game_ctx.get("gameday") or game_ctx.get("commence_time_utc") or "")[:10]
    week = game_ctx.get("week")
    fkey = canonicalize_fixture_key(away, home, gameday)

    feature_bindings = dict(game_ctx.get("feature_bindings") or {})
    rescued_res = evaluate_rescued_signal_modules(game_ctx, repo_root=repo_root)
    if sport == "NFL":
        canon_eq_res = evaluate_canonical_271_shape_features(feature_bindings, repo_root=repo_root)
        ortho_res = compute_promoted_orthogonal_residual(feature_bindings, repo_root=repo_root)
        dossier_probe = _lookup_connected_dossier_prob(away, home, week, repo_root=repo_root)
        xsit_audit = audit_game_xsituational_and_settlement(
            away_team=away,
            home_team=home,
            injuries_by_team=game_ctx.get("injuries"),
            referee_name=game_ctx.get("referee_name"),
            q_inputs=game_ctx.get("q_inputs"),
            layer2_context=game_ctx.get("layer2_context"),
            series_ticker=game_ctx.get("series_ticker"),
            repo_root=repo_root,
        )
    else:
        canon_eq_res = {"sport_isolated": sport, "evaluated": False}
        ortho_res = {"delta_logit": 0.0, "promoted_count": 0, "sport_isolated": sport}
        dossier_probe = {"matched": False, "sport_isolated": sport}
        xsit_audit = {"sport_isolated": sport, "xsweep_profiles_loaded": {}, "blocked_or_zero_nudge": True}

    if sport == "NFL":
        priors_path = repo_root / "data" / "calibration" / "multigrain_snap_play_game_priors_2026.json"
        aw_mg = load_team_multigrain_posterior(away, priors_path=priors_path)
        hm_mg = load_team_multigrain_posterior(home, priors_path=priors_path)
        mg_home_nudge = round(
            max(
                -0.03,
                min(
                    0.03,
                    0.15 * (hm_mg["pass_rate_delta"] - aw_mg["pass_rate_delta"])
                    + 0.25 * (hm_mg["explosive_delta"] - aw_mg["explosive_delta"])
                    - 0.20 * (hm_mg["disruption_delta"] - aw_mg["disruption_delta"])
                    + 0.50 * (hm_mg["game_residual_shrinkage"] - aw_mg["game_residual_shrinkage"]),
                ),
            ),
            6,
        )
    else:
        neutral_mg = {"team": None, "sport": sport, "matched": False, "pass_rate_delta": 0.0, "explosive_delta": 0.0, "disruption_delta": 0.0, "game_residual_shrinkage": 0.0}
        aw_mg = {**neutral_mg, "team": away}
        hm_mg = {**neutral_mg, "team": home}
        mg_home_nudge = 0.0

    p1 = float(game_ctx.get("engine1_sniper_prob", 0.52) or 0.52)
    p2 = dossier_probe.get("connected_home_cover_prob") if game_ctx.get("engine2_connected_prob") is None else game_ctx.get("engine2_connected_prob")
    p3 = game_ctx.get("engine3_web_signal_prob")
    arbiter = reconcile_three_engine_verdicts(
        p1,
        engine2_connected_prob=p2,
        engine3_web_signal_prob=p3,
    )

    sgp_policy = evaluate_sgp_student_t_copula(
        [
            SgpLegSpec("probe_qb", home, "pass_yds", "OVER", 0.52, role_tag="qb_pass_over"),
            SgpLegSpec("probe_wr", home, "rec_yds", "OVER", 0.50, role_tag="wr_rec_over"),
        ],
        [[1.0, 0.58], [0.58, 1.0]],
        book_american_odds=280.0,
        n_sims=2000,
    )
    splits_policy = evaluate_action_network_split_signal(
        ticket_pct=float(game_ctx.get("ticket_pct", 50.0) or 50.0),
        money_pct=float(game_ctx.get("money_pct", 50.0) or 50.0),
        line_move_pts_toward_side=float(game_ctx.get("line_move_pts", 0.0) or 0.0),
        sample_days_verified=int(game_ctx.get("splits_days_verified", 2) or 2),
    )

    return {
        "schema": "gse.canonical_unified_spine.v1",
        "fixture_key": fkey,
        "equation_21419_audit": {
            **canon_eq_res,
            "orthogonal_residual_delta_logit": ortho_res["delta_logit"],
        },
        "rescued_modules": rescued_res,
        "connected_dossier_crosscheck": dossier_probe,
        "three_engine_arbiter": arbiter,
        "multigrain_team_posteriors": {
            "away": aw_mg,
            "home": hm_mg,
            "net_home_prob_nudge": mg_home_nudge,
        },
        "xsituational_and_settlement_audit": xsit_audit,
        "microstructure_policy": {
            "steam_execution_role": STEAM_EXECUTION_ROLE,
            "action_network_splits_status": splits_policy["epistemic_status"],
            "sgp_max_correlation_tax": sgp_policy["max_correlation_tax"],
        },
    }


def evaluate_play_on_canonical_spine(
    play_ctx: Dict[str, Any],
    *,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """Evaluate a candidate side/play end-to-end through canonical spine, multigrain priors, and Rules firewall."""
    game_spine = play_ctx.get("game_spine")
    if not isinstance(game_spine, dict):
        game_spine = evaluate_game_on_canonical_unified_spine(play_ctx, repo_root=repo_root)

    cand_side = str(play_ctx.get("candidate_side") or "HOME").upper()
    mg_info = game_spine.get("multigrain_team_posteriors") or {}
    mg_home_nudge = float(mg_info.get("net_home_prob_nudge") or 0.0)
    side_mg_nudge = mg_home_nudge if cand_side == "HOME" else (-mg_home_nudge if cand_side == "AWAY" else 0.0)

    p_raw = _clamp_p(float(play_ctx.get("p_situational_raw", 0.52)) + side_mg_nudge)
    p_lo = play_ctx.get("p_sit_low_90")
    p_hi = play_ctx.get("p_sit_high_90")
    if p_lo is not None:
        p_lo = _clamp_p(float(p_lo) + side_mg_nudge)
    if p_hi is not None:
        p_hi = _clamp_p(float(p_hi) + side_mg_nudge)

    has_explicit_dist = "p_dist_raw" in play_ctx and play_ctx.get("p_dist_raw") is not None
    fam = str(play_ctx.get("market_family") or "GAME_LINE").strip().upper()
    starter_ok = bool(play_ctx.get("starter_confirmed", True)) and bool(
        play_ctx.get("roster_fresh_verified", True)
    )
    needs_pre_v6_fusion = (
        has_explicit_dist
        or fam in ("SPORTSBOOK_TWO_WAY", "KALSHI_BINARY")
        or (not starter_ok)
        or ("fusion_weight" in play_ctx)
        or (play_ctx.get("historical_probs") is not None)
    )
    side_am = float(play_ctx.get("side_american") or -110.0)
    opp_am = float(play_ctx.get("opp_american") or -110.0)
    if needs_pre_v6_fusion:
        from intelligence.engine.unified_stack_orchestrator import build_layer1_book_baseline

        pre_l1 = build_layer1_book_baseline(
            side_american=side_am,
            opp_american=opp_am,
            candidate_side=cand_side,
            posted_home_spread=play_ctx.get("posted_home_spread"),
            market_total=float(play_ctx.get("market_total") or 44.0),
            ml_home_american=play_ctx.get("ml_home_american"),
            ml_away_american=play_ctx.get("ml_away_american"),
        )
        raw_dist_input = float(play_ctx["p_dist_raw"]) if has_explicit_dist else p_raw
        v6_guard = evaluate_v6_calibrated_fusion_and_prop_guard(
            p_market_shin=float(pre_l1.get("shin_p_fair") or 0.5238),
            p_dist_raw=raw_dist_input,
            fusion_weight=float(play_ctx.get("fusion_weight", 0.20)),
            starter_confirmed=starter_ok,
            market_family=fam,
            settled_boxscore_n=int(play_ctx.get("settled_boxscore_n", 0) or 0),
            prop_hold=pre_l1.get("overround"),
            include_raw_model_edge=bool(play_ctx.get("include_raw_model_edge", False)),
            historical_probs=play_ctx.get("historical_probs"),
            historical_outcomes=play_ctx.get("historical_outcomes"),
        )
        p_fused_in = _clamp_p(float(v6_guard["p_fused"]))
        half_lo = max(0.015, p_raw - float(p_lo)) if p_lo is not None else 0.025
        half_hi = max(0.015, float(p_hi) - p_raw) if p_hi is not None else 0.025
        eff_p_raw = p_fused_in
        eff_p_lo = _clamp_p(min(p_fused_in, p_fused_in - half_lo))
        eff_p_hi = _clamp_p(max(p_fused_in, p_fused_in + half_hi))
    else:
        v6_guard = None
        eff_p_raw = p_raw
        eff_p_lo = p_lo
        eff_p_hi = p_hi

    play_eval = evaluate_unified_stack_play(
        game_id=str(play_ctx.get("game_id") or ""),
        matchup=str(play_ctx.get("matchup") or ""),
        market=str(play_ctx.get("market") or "SPREAD"),
        selection=str(play_ctx.get("selection") or ""),
        candidate_side=cand_side,
        side_american=side_am,
        opp_american=opp_am,
        p_situational_raw=eff_p_raw,
        p_sit_low_90=eff_p_lo,
        p_sit_high_90=eff_p_hi,
        p_coach_sim=play_ctx.get("p_coach_sim"),
        p_coach_low_90=play_ctx.get("p_coach_low_90"),
        p_coach_high_90=play_ctx.get("p_coach_high_90"),
        posted_home_spread=play_ctx.get("posted_home_spread"),
        market_total=float(play_ctx.get("market_total") or 44.0),
        ml_home_american=play_ctx.get("ml_home_american"),
        ml_away_american=play_ctx.get("ml_away_american"),
        environment=str(play_ctx.get("environment") or "outdoor"),
        roster_fresh_verified=bool(play_ctx.get("roster_fresh_verified", True)),
        env_base_rate=play_ctx.get("env_base_rate"),
        inactives_age_minutes=play_ctx.get("inactives_age_minutes"),
        enforce_t90_freshness=bool(play_ctx.get("enforce_t90_freshness", False)),
        wind_mph=float(play_ctx.get("wind_mph") or 0.0),
        precipitation_active=bool(play_ctx.get("precipitation_active", False)),
        home_rush_script_lean=bool(play_ctx.get("home_rush_script_lean", False)),
        max_claimed_edge=float(play_ctx.get("max_claimed_edge", 0.12)),
        min_low_ci_edge=float(play_ctx.get("min_low_ci_edge", 0.015)),
        ol_starters_out=int(play_ctx.get("ol_starters_out", 0) or 0),
        settlement_series_risk_veto=bool(play_ctx.get("settlement_series_risk_veto", False)),
        misleading_stat_violation=bool(play_ctx.get("misleading_stat_violation", False)),
        decoy_or_qb3_trap_veto=bool(play_ctx.get("decoy_or_qb3_trap_veto", False)),
        referee_or_rule_divergence_flag=bool(play_ctx.get("referee_or_rule_divergence_flag", False)),
        prop_edge_inside_sharp_hold_veto=bool(play_ctx.get("prop_edge_inside_sharp_hold_veto", False))
        or bool(v6_guard and v6_guard["blocked"]),
        raw_implied_or_blended_sport_violation=bool(play_ctx.get("raw_implied_or_blended_sport_violation", False)),
        dfs_portfolio_overlap_violation=bool(play_ctx.get("dfs_portfolio_overlap_violation", False)),
        single_book_unshopped_nhl_nba_veto=bool(play_ctx.get("single_book_unshopped_nhl_nba_veto", False)),
        prop_limit_usd=play_ctx.get("prop_limit_usd"),
    )

    l3 = play_eval.get("layer3_coach_mind_fusion") or {}
    l1 = play_eval.get("layer1_book_baseline") or {}
    l4 = play_eval.get("layer4_lessons_firewall") or {}
    resolved_p_mean = float(l3["p_mean"]) if l3.get("p_mean") is not None else eff_p_raw
    resolved_p_lo = float(l3["p_low_90"]) if l3.get("p_low_90") is not None else (eff_p_lo if eff_p_lo is not None else resolved_p_mean)
    resolved_p_hi = float(l3["p_high_90"]) if l3.get("p_high_90") is not None else (eff_p_hi if eff_p_hi is not None else resolved_p_mean)

    if v6_guard is None:
        resolved_p_mean = round(resolved_p_mean, 6)
        v6_guard = {
            "schema": "gse.v6_calibration_fusion_guard.v1",
            "rules_enforced": ["RULE_117", "RULE_118", "RULE_119"],
            "market_family": fam,
            "prop_calibration_mode": "SITUATIONAL_LAYER3_BOUNDED_PASSTHROUGH",
            "p_dist_raw": resolved_p_mean,
            "p_dist_cal": resolved_p_mean,
            "p_fused": resolved_p_mean,
            "w_eff": 0.0,
            "injury_shock_triggered": False,
            "guard_reason": "NO_GENERATIVE_DIST_SUPPLIED_LAYER3_AUTHORITATIVE",
            "murphy_stats": None,
            "vetoes": (),
            "warnings": (),
            "blocked": False,
        }
    else:
        from intelligence.engine.unified_stack_orchestrator import fuse_coach_mind_and_situational
        from intelligence.markets.nb2_prop_pricing_and_steam_detector import (
            american_to_decimal,
            fractional_kelly,
        )
        from scripts.ops.gse_sniper_card import SniperCandidate, evaluate_sniper_candidate

        p_v6_exact = float(v6_guard["p_fused"])
        lo_in = eff_p_lo if eff_p_lo is not None else max(0.01, p_v6_exact - 0.025)
        hi_in = eff_p_hi if eff_p_hi is not None else min(0.99, p_v6_exact + 0.025)
        if play_ctx.get("p_coach_sim") is not None:
            # Fuse un-clamped v6 probability directly with Coach-Mind simulation (preserving CONFLICT_WIDENED_CI)
            l3_v6 = fuse_coach_mind_and_situational(
                p_situational=p_v6_exact,
                p_sit_low_90=lo_in,
                p_sit_high_90=hi_in,
                p_coach_sim=play_ctx.get("p_coach_sim"),
                p_coach_low_90=play_ctx.get("p_coach_low_90"),
                p_coach_high_90=play_ctx.get("p_coach_high_90"),
                ml_origin_against_candidate=bool(l1.get("ml_origin_against_candidate", False)),
                steam_against_candidate=bool(l1.get("steam_against_candidate", False)),
            )
            resolved_p_mean = round(0.55 * p_v6_exact + 0.45 * float(play_ctx["p_coach_sim"]), 6)
            resolved_p_lo = min(resolved_p_mean, float(l3_v6["p_low_90"]))
            resolved_p_hi = max(resolved_p_mean, float(l3_v6["p_high_90"]))
            ci_penalty = float(l3_v6.get("cross_layer_ci_penalty") or 0.0)
            l3_out = {
                **l3_v6,
                "p_mean": resolved_p_mean,
                "p_low_90": round(resolved_p_lo, 6),
                "p_high_90": round(resolved_p_hi, 6),
            }
            v6_guard = {
                **v6_guard,
                "p_fused_pre_coach": p_v6_exact,
                "p_fused": resolved_p_mean,
            }
        else:
            resolved_p_mean = p_v6_exact
            resolved_p_lo = min(resolved_p_mean, lo_in)
            resolved_p_hi = max(resolved_p_mean, hi_in)
            ci_penalty = float(l3.get("cross_layer_ci_penalty") or 0.0)
            l3_out = {
                **l3,
                "p_mean": resolved_p_mean,
                "p_low_90": round(resolved_p_lo, 6),
                "p_high_90": round(resolved_p_hi, 6),
            }

        combined_lesson_vetoes = tuple(
            dict.fromkeys(list(l4.get("vetoes") or []) + list(v6_guard["vetoes"]))
        )
        re_cand = SniperCandidate(
            game_id=str(play_ctx.get("game_id") or ""),
            matchup=str(play_ctx.get("matchup") or ""),
            market=str(play_ctx.get("market") or "SPREAD"),
            selection=str(play_ctx.get("selection") or ""),
            american_odds=side_am,
            p_mean=resolved_p_mean,
            p_low_90=resolved_p_lo,
            p_high_90=resolved_p_hi,
            market_fair_prob=float(l1.get("shin_p_fair") or 0.5238),
            roster_fresh_verified=bool(play_ctx.get("roster_fresh_verified", True)),
            environment=str(play_ctx.get("environment") or "outdoor"),
            lesson_vetoes=combined_lesson_vetoes,
            cross_layer_ci_penalty=ci_penalty,
        )
        re_gate = evaluate_sniper_candidate(
            re_cand,
            max_claimed_edge=float(play_ctx.get("max_claimed_edge", 0.12)),
            min_low_ci_edge=float(play_ctx.get("min_low_ci_edge", 0.015)),
        )
        prop_lim = play_ctx.get("prop_limit_usd")
        max_cap = 0.05
        if prop_lim is not None:
            max_cap = 0.0 if float(prop_lim) <= 0.0 else round(0.05 * min(1.0, max(0.25, float(prop_lim) / 1000.0)), 5)
        re_approved = bool(re_gate["approved"]) and not bool(v6_guard["blocked"])
        re_kelly = (
            round(fractional_kelly(resolved_p_mean, american_to_decimal(side_am), fraction=0.25, max_stake=max_cap), 4)
            if (re_approved and max_cap > 0.0)
            else 0.0
        )
        conf_int = min(78, max(50, int(round(resolved_p_mean * 100.0))))
        play_eval = {
            **play_eval,
            "approved": re_approved,
            "decision": "APPROVED" if re_approved else "PASS",
            "confidence_100": f"{conf_int}/100",
            "kelly_fraction": re_kelly,
            "layer3_coach_mind_fusion": l3_out,
            "layer5_stage5_gate": re_gate,
        }

    merged_vetoes = list(dict.fromkeys(list(l4.get("vetoes") or []) + list(v6_guard["vetoes"])))
    merged_warnings = list(dict.fromkeys(list(l4.get("warnings") or []) + list(v6_guard["warnings"])))
    is_approved = bool(play_eval.get("approved", False)) and not bool(v6_guard["blocked"])
    return {
        "schema": "gse.canonical_play_spine.v1",
        "approved": is_approved,
        "decision": play_eval.get("decision") if is_approved else "PASS",
        "p_mean": resolved_p_mean,
        "p_fused_v6": float(v6_guard["p_fused"]),
        "p_low_90": min(resolved_p_lo, resolved_p_mean),
        "p_high_90": max(resolved_p_hi, resolved_p_mean),
        "market_fair_prob": float(l1.get("shin_p_fair") or 0.5238),
        "kelly_fraction": float(play_eval.get("kelly_fraction") or 0.0) if is_approved else 0.0,
        "vetoes": merged_vetoes,
        "warnings": merged_warnings,
        "ml_origin_against_candidate": bool(l1.get("ml_origin_against_candidate", False)),
        "multigrain_team_posteriors": mg_info,
        "unified_play_eval": play_eval,
        "v6_calibration_and_fusion_guard": v6_guard,
        "game_spine": game_spine,
    }


def get_canonical_unified_spine_status(repo_root: Path = REPO_ROOT) -> Dict[str, Any]:
    """Return high-level status of the unified 3-engine spine for MCP & manifests."""
    eq_sum = get_full_21419_accountability_summary(repo_root)
    rescued = evaluate_rescued_signal_modules({}, repo_root=repo_root)
    v70_summary = evaluate_sovereign_v70_suite()
    return {
        "schema": "gse.canonical_unified_spine_status.v1",
        "equation_accountability": eq_sum,
        "rescued_bridge_counts": rescued["bridge_counts"],
        "steam_execution_role": STEAM_EXECUTION_ROLE,
        "v6_calibration_fusion_modules": [
            "intelligence.markets.score_dist_v2",
            "intelligence.markets.market_fusion_v2",
            "intelligence.markets.prop_calibration_v2",
        ],
        "sovereign_v70_kernel_ids": list(SOVEREIGN_V70_KERNEL_IDS),
        "sovereign_v70_gh12_accounted": v70_summary["gh12_repos_accounted"],
    }
