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

from intelligence.engine.stranded_modules_dynamic_bridge import (
    evaluate_rescued_signal_modules,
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
    away = str(game_ctx.get("away_team") or "AWAY").upper()
    home = str(game_ctx.get("home_team") or "HOME").upper()
    gameday = str(game_ctx.get("gameday") or game_ctx.get("commence_time_utc") or "")[:10]
    week = game_ctx.get("week")
    fkey = canonicalize_fixture_key(away, home, gameday)

    feature_bindings = dict(game_ctx.get("feature_bindings") or {})
    canon_eq_res = evaluate_canonical_271_shape_features(feature_bindings, repo_root=repo_root)
    ortho_res = compute_promoted_orthogonal_residual(feature_bindings, repo_root=repo_root)
    rescued_res = evaluate_rescued_signal_modules(game_ctx, repo_root=repo_root)
    dossier_probe = _lookup_connected_dossier_prob(away, home, week, repo_root=repo_root)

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
        "microstructure_policy": {
            "steam_execution_role": STEAM_EXECUTION_ROLE,
            "action_network_splits_status": splits_policy["epistemic_status"],
            "sgp_max_correlation_tax": sgp_policy["max_correlation_tax"],
        },
    }


def get_canonical_unified_spine_status(repo_root: Path = REPO_ROOT) -> Dict[str, Any]:
    """Return high-level status of the unified 3-engine spine for MCP & manifests."""
    eq_sum = get_full_21419_accountability_summary(repo_root)
    rescued = evaluate_rescued_signal_modules({}, repo_root=repo_root)
    return {
        "schema": "gse.canonical_unified_spine_status.v1",
        "equation_accountability": eq_sum,
        "rescued_bridge_counts": rescued["bridge_counts"],
        "steam_execution_role": STEAM_EXECUTION_ROLE,
    }
