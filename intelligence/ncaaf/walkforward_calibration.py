"""
Strict Walk-Forward OOS Calibration & Readiness Gate for GSE NCAAF Sovereign Engine.

Runs two complementary zero-leakage benchmarks (never touching corrupted multi-scrape files):
  1. Benchmark A: Expanding chronological weeks (Week 4..13) on real 2026 FBS completed games:
     evaluates College Elo + Opponent-Adjusted Ridge Margin MAE, RMSE, causal OOS residual sigma,
     straight-up accuracy, Brier Score, Log Loss, 10-bin ECE, Gaussian empirical CRPS, and causal
     week-by-week Manokhin/Barber CSP adaptive conformal coverage.
  2. Benchmark B: Verified 2026 ESPN `pickcenter` closing-odds settled dataset joined strictly by
     exact ESPN `game_id` (`data/ncaaf/ncaaf_settled_markets_2026_verified.jsonl`): zero duplicate
     events, zero cross-week collisions, valid two-sided American odds (`|odds| >= 100`), cluster-robust
     Merkle-Flores CI by `game_id`, stratified-by-baseline placebo test, and honest `NCAAF`
     `evaluate_sport_market_readiness` TIER verdict.
"""
from __future__ import annotations

import json
import math
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from intelligence.calibration.multi_sport_readiness_and_quarantine_gate import (
    evaluate_sport_market_readiness,
)
from intelligence.calibration.proper_scoring_corpus import (
    empirical_crps,
    manokhin_csp_adaptive_quantile,
    merkle_flores_paired_score_ci,
    shuffled_time_placebo_test,
    siegert_brier_decomposition,
    spiegelhalter_z_test,
)
from intelligence.ncaaf.sovereign_ncaaf_engine import fit_chronological_college_ratings

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_VERIFIED_MARKETS_PATH = REPO_ROOT / "data" / "ncaaf" / "ncaaf_settled_markets_2026_verified.jsonl"
DEFAULT_CALIBRATION_OUT_PATH = REPO_ROOT / "data" / "ncaaf" / "ncaaf_walkforward_calibration_2026.json"


def _sigmoid_arr(z: np.ndarray) -> np.ndarray:
    zc = np.clip(z, -25.0, 25.0)
    return 1.0 / (1.0 + np.exp(-zc))


def _logit_scalar(p: float) -> float:
    pc = min(0.995, max(0.005, float(p)))
    return math.log(pc / (1.0 - pc))


def _norm_cdf_scalar(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _norm_ppf(q: float) -> float:
    qc = min(0.9999, max(0.0001, float(q)))
    lo, hi = -6.0, 6.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        if _norm_cdf_scalar(mid) < qc:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _american_to_implied(o: float) -> float:
    if o < 0.0:
        return (-o) / ((-o) + 100.0)
    return 100.0 / (o + 100.0)


def _american_to_decimal(o: float) -> float:
    if o >= 100.0:
        return 1.0 + o / 100.0
    return 1.0 + 100.0 / (-o)


def _devig_two_way(o_a: Optional[float], o_b: Optional[float]) -> Optional[Tuple[float, float, float]]:
    if o_a is None or o_b is None:
        return None
    try:
        fa, fb = float(o_a), float(o_b)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(fa) and math.isfinite(fb)) or abs(fa) < 100.0 or abs(fb) < 100.0:
        return None
    pa = _american_to_implied(fa)
    pb = _american_to_implied(fb)
    tot = pa + pb
    if tot <= 0.99:
        return None
    return pa / tot, pb / tot, tot - 1.0


def _compute_binary_metrics(probs: np.ndarray, ys: np.ndarray, n_bins: int = 10) -> Dict[str, Any]:
    p = np.clip(probs, 1e-6, 1.0 - 1e-6)
    y = ys.astype(np.float64)
    n = len(p)
    brier = float(np.mean((p - y) ** 2))
    logloss = float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))
    acc = float(np.mean((p >= 0.5) == (y == 1.0)))

    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (p >= lo) & (p <= hi if i == n_bins - 1 else p < hi)
        cnt = int(np.sum(mask))
        if cnt > 0:
            ece += (cnt / n) * abs(float(np.mean(y[mask])) - float(np.mean(p[mask])))

    k = int(np.sum((p >= 0.5) == (y == 1.0)))
    z = 1.96
    phat = k / max(1, n)
    denom = 1.0 + (z * z) / max(1, n)
    center = (phat + (z * z) / (2.0 * max(1, n))) / denom
    half = (z * math.sqrt((phat * (1.0 - phat) + (z * z) / (4.0 * max(1, n))) / max(1, n))) / denom
    return {
        "n": n,
        "brier": round(brier, 6),
        "log_loss": round(logloss, 6),
        "ece": round(ece, 6),
        "accuracy": round(acc, 6),
        "wilson_lcb_95": round(max(0.0, center - half), 6),
    }


def _fit_logistic_l2(X: np.ndarray, y: np.ndarray, l2: float = 24.0, lr: float = 0.15, iters: int = 1400) -> np.ndarray:
    n, d = X.shape
    w = np.zeros(d, dtype=np.float64)
    w[1] = 1.0
    for _ in range(iters):
        p = _sigmoid_arr(X @ w)
        grad = (X.T @ (p - y)) / max(1, n)
        reg = (l2 / max(1, n)) * w
        reg[0] = (1.0 / max(1, n)) * w[0]
        # Shrink deviation from unit market-logit slope
        reg[1] = (l2 / max(1, n)) * (w[1] - 1.0)
        w -= lr * (grad + reg)
    return w


def run_benchmark_a_fbs_season_walkforward(games: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Expanding chronological week-by-week OOS evaluation across real 2026 FBS games."""
    completed = [g for g in games if g.get("completed") and g.get("away_score") is not None and g.get("home_score") is not None]
    weeks = sorted({int(g.get("week") or 0) for g in completed if int(g.get("week") or 0) >= 4})

    # Identify core FBS teams strictly by causal appearance count threshold (or home team status in groups=80)
    oos_pred_margins: List[float] = []
    oos_obs_margins: List[float] = []
    oos_sigmas: List[float] = []
    oos_win_probs: List[float] = []
    oos_home_wins: List[int] = []
    oos_abs_residuals_history: List[float] = []
    csp_covered_flags: List[int] = []
    week_summaries: List[Dict[str, Any]] = []
    causal_game_predictions: Dict[str, Dict[str, float]] = {}

    for w in weeks:
        ratings = fit_chronological_college_ratings(completed, before_week=w)
        if ratings["n_games"] < 60:
            continue
        elo_map = ratings["elo"]
        off_map = ratings["off_rating"]
        def_map = ratings["def_rating"]
        hfa_base = float(ratings["fitted_hfa_pts"])
        # Use causal rolling OOS residual SD from earlier weeks once available (>=30 prior OOS games)
        if len(oos_obs_margins) >= 30:
            prev_res = np.array(oos_obs_margins) - np.array(oos_pred_margins)
            sigma = max(14.5, float(np.std(prev_res, ddof=1)))
        else:
            sigma = max(14.5, float(ratings["fitted_margin_sigma"]))

        # Causal Barber/Manokhin 90% conformal interval radius fit STRICTLY on earlier weeks (< w)
        wk_q90: Optional[float] = None
        if len(oos_abs_residuals_history) >= 25:
            q_res = manokhin_csp_adaptive_quantile(oos_abs_residuals_history, alpha=0.10, decay=0.96)
            if not q_res.get("infinite_prediction_set"):
                wk_q90 = q_res["quantile"]

        wk_games = [g for g in completed if int(g.get("week") or 0) == w]
        wk_preds: List[float] = []
        wk_obs: List[float] = []
        for g in wk_games:
            aw = str(g.get("away_id") or "")
            hm = str(g.get("home_id") or "")
            if aw not in elo_map and hm not in elo_map:
                continue
            hfa = 0.0 if g.get("neutral_site") else hfa_base
            elo_m = ((float(elo_map.get(hm, 1500.0)) - float(elo_map.get(aw, 1500.0))) / 24.5) + hfa
            ridge_m = (float(off_map.get(hm, 0.0)) + float(def_map.get(hm, 0.0))) - (float(off_map.get(aw, 0.0)) + float(def_map.get(aw, 0.0))) + hfa
            m_hat = 0.55 * ridge_m + 0.45 * elo_m
            obs_m = float(g["home_score"]) - float(g["away_score"])
            if obs_m == 0:
                continue
            p_win = min(0.99, max(0.01, _norm_cdf_scalar(m_hat / sigma)))
            causal_game_predictions[str(g.get("game_id") or "")] = {
                "m_hat": m_hat,
                "sigma": sigma,
                "p_home_win": p_win,
            }
            if wk_q90 is not None:
                csp_covered_flags.append(1 if abs(obs_m - m_hat) <= wk_q90 else 0)
            oos_pred_margins.append(m_hat)
            oos_obs_margins.append(obs_m)
            oos_sigmas.append(sigma)
            oos_win_probs.append(p_win)
            oos_home_wins.append(1 if obs_m > 0 else 0)
            wk_preds.append(m_hat)
            wk_obs.append(obs_m)

        if wk_preds:
            res_w = np.array(wk_obs) - np.array(wk_preds)
            oos_abs_residuals_history.extend([abs(float(x)) for x in res_w])
            week_summaries.append({
                "week": w,
                "n_games": len(wk_preds),
                "sigma_causal_pts": round(sigma, 3),
                "mae_pts": round(float(np.mean(np.abs(res_w))), 3),
                "su_accuracy": round(float(np.mean((np.array(wk_preds) > 0) == (np.array(wk_obs) > 0))), 4),
            })

    if not oos_obs_margins:
        return {"n_oos_games": 0, "status": "INSUFFICIENT_GAMES"}

    p_arr = np.array(oos_win_probs, dtype=np.float64)
    y_arr = np.array(oos_home_wins, dtype=np.float64)
    pred_m_arr = np.array(oos_pred_margins, dtype=np.float64)
    obs_m_arr = np.array(oos_obs_margins, dtype=np.float64)
    sd_arr = np.array(oos_sigmas, dtype=np.float64)
    res_all = obs_m_arr - pred_m_arr
    metrics = _compute_binary_metrics(p_arr, y_arr)

    # Exact Gaussian standard normal quantiles for CRPS against causal Normal predictive density N(m_hat, sigma_causal^2)
    qs = np.linspace(0.02, 0.98, 51, dtype=np.float64)
    z_q = np.array([_norm_ppf(float(q)) for q in qs], dtype=np.float64)
    ens_margins = pred_m_arr[:, None] + sd_arr[:, None] * z_q[None, :]
    crps_info = empirical_crps(ens_margins, obs_m_arr)
    csp_info = manokhin_csp_adaptive_quantile(res_all, alpha=0.10, decay=0.96)
    csp_info["causal_oos_90_coverage"] = round(float(np.mean(csp_covered_flags)), 4) if csp_covered_flags else None
    csp_info["causal_oos_90_n"] = len(csp_covered_flags)

    return {
        "n_oos_games": len(oos_obs_margins),
        "weeks_evaluated": [s["week"] for s in week_summaries],
        "oos_mae_pts": round(float(np.mean(np.abs(res_all))), 4),
        "oos_rmse_pts": round(float(np.sqrt(np.mean(res_all**2))), 4),
        "oos_residual_sd_pts": round(float(np.std(res_all, ddof=1)), 4),
        **metrics,
        "spiegelhalter_z": spiegelhalter_z_test(p_arr, y_arr),
        "siegert_decomposition": siegert_brier_decomposition(p_arr, y_arr, n_bins=10),
        "empirical_margin_crps": crps_info,
        "manokhin_csp_adaptive_90": csp_info,
        "by_week": week_summaries,
        "_causal_preds": causal_game_predictions,
    }


def _fetch_espn_pickcenter_odds(game: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    gid = str(game.get("game_id") or "")
    if not gid:
        return None
    try:
        req = urllib.request.Request(
            f"https://site.api.espn.com/apis/site/v2/sports/football/college-football/summary?event={gid}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        pc = data.get("pickcenter") or []
        if not pc:
            return None
        p0 = pc[0]
        h_o = p0.get("homeTeamOdds") or {}
        a_o = p0.get("awayTeamOdds") or {}
        return {
            "game_id": gid,
            "date": str(game.get("date_utc") or "")[:10].replace("-", ""),
            "week": int(game.get("week") or 0),
            "matchup": f"{game.get('away_abbr')} @ {game.get('home_abbr')}",
            "home_score": int(game["home_score"]),
            "away_score": int(game["away_score"]),
            "spread": p0.get("spread"),
            "home_spread_odds": h_o.get("spreadOdds"),
            "away_spread_odds": a_o.get("spreadOdds"),
            "over_under": p0.get("overUnder"),
            "over_odds": p0.get("overOdds"),
            "under_odds": p0.get("underOdds"),
            "home_ml": h_o.get("moneyLine"),
            "away_ml": a_o.get("moneyLine"),
        }
    except Exception:
        return None


def ensure_verified_ncaaf_settled_markets(
    games: List[Dict[str, Any]],
    *,
    output_path: Path = DEFAULT_VERIFIED_MARKETS_PATH,
    min_games_cached: int = 400,
) -> List[Dict[str, Any]]:
    """Build or load clean 1-row-per-market ESPN game_id-joined settled NCAAF closing odds dataset."""
    if output_path.is_file():
        cached: List[Dict[str, Any]] = []
        with output_path.open("r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if s:
                    cached.append(json.loads(s))
        if len({r["game_id"] for r in cached}) >= min_games_cached:
            return cached

    completed = [g for g in games if g.get("completed") and g.get("away_score") is not None and g.get("home_score") is not None]
    raw_rows: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=16) as pool:
        futs = [pool.submit(_fetch_espn_pickcenter_odds, g) for g in completed]
        for fut in as_completed(futs):
            res = fut.result()
            if res:
                raw_rows.append(res)

    raw_rows.sort(key=lambda r: (r["date"], r["game_id"]))
    records: List[Dict[str, Any]] = []
    for r in raw_rows:
        hm_pts = r["home_score"]
        aw_pts = r["away_score"]
        margin = hm_pts - aw_pts
        total_pts = hm_pts + aw_pts

        # 1. Spread market (single home-perspective row -> zero mirrored duplicate leakage)
        sp_line = r.get("spread")
        dv_sp = _devig_two_way(r.get("home_spread_odds"), r.get("away_spread_odds"))
        if sp_line is not None and dv_sp is not None and abs(margin + float(sp_line)) > 1e-6:
            p_hm_fair, p_aw_fair, hold = dv_sp
            records.append({
                "game_id": r["game_id"],
                "date": r["date"],
                "week": r["week"],
                "matchup": r["matchup"],
                "market": "SPREAD",
                "line": float(sp_line),
                "odds_a": float(r["home_spread_odds"]),
                "odds_b": float(r["away_spread_odds"]),
                "fair_a": round(p_hm_fair, 6),
                "fair_b": round(p_aw_fair, 6),
                "hold": round(hold, 6),
                "y": 1 if (margin + float(sp_line) > 0.0) else 0,
            })

        # 2. Moneyline market (home win outcome, excl ties)
        dv_ml = _devig_two_way(r.get("home_ml"), r.get("away_ml"))
        if dv_ml is not None and margin != 0:
            p_hm_ml, p_aw_ml, hold_ml = dv_ml
            records.append({
                "game_id": r["game_id"],
                "date": r["date"],
                "week": r["week"],
                "matchup": r["matchup"],
                "market": "MONEYLINE",
                "line": 0.0,
                "odds_a": float(r["home_ml"]),
                "odds_b": float(r["away_ml"]),
                "fair_a": round(p_hm_ml, 6),
                "fair_b": round(p_aw_ml, 6),
                "hold": round(hold_ml, 6),
                "y": 1 if margin > 0 else 0,
            })

        # 3. Total market (over outcome, excl exact push)
        ou_line = r.get("over_under")
        dv_tot = _devig_two_way(r.get("over_odds"), r.get("under_odds"))
        if ou_line is not None and dv_tot is not None and abs(total_pts - float(ou_line)) > 1e-6:
            p_ov_fair, p_un_fair, hold_tot = dv_tot
            records.append({
                "game_id": r["game_id"],
                "date": r["date"],
                "week": r["week"],
                "matchup": r["matchup"],
                "market": "TOTAL",
                "line": float(ou_line),
                "odds_a": float(r["over_odds"]),
                "odds_b": float(r["under_odds"]),
                "fair_a": round(p_ov_fair, 6),
                "fair_b": round(p_un_fair, 6),
                "hold": round(hold_tot, 6),
                "y": 1 if total_pts > float(ou_line) else 0,
            })

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(json.dumps(x) for x in records) + "\n", encoding="utf-8")
    return records


def run_benchmark_b_settled_markets_oos(
    games: List[Dict[str, Any]],
    causal_preds: Dict[str, Dict[str, float]],
    *,
    verified_markets_path: Path = DEFAULT_VERIFIED_MARKETS_PATH,
    holdout_after_yyyymmdd: str = "20261108",
) -> Dict[str, Any]:
    """Chronological OOS calibration & edge audit on verified exact-game-id-joined settled 2026 NCAAF closing markets."""
    records = ensure_verified_ncaaf_settled_markets(games, output_path=verified_markets_path)
    if not records:
        return {"status": "MISSING_VERIFIED_DATASET", "n_oos": 0}

    # Build strict chronological train / holdout sets joined ONLY with causal pre-game predictions (>= Week 4)
    rows: List[Dict[str, Any]] = []
    seen_keys = set()
    for r in records:
        gid = str(r["game_id"])
        key = (gid, r["market"])
        if key in seen_keys:
            continue
        seen_keys.add(key)
        pred = causal_preds.get(gid)
        if not pred:
            continue
        if abs(float(r["odds_a"])) < 100.0 or abs(float(r["odds_b"])) < 100.0 or float(r["hold"]) < -0.005:
            continue
        m_hat = float(pred["m_hat"])
        sigma = float(pred["sigma"])
        if r["market"] == "SPREAD":
            p_causal = min(0.98, max(0.02, _norm_cdf_scalar((m_hat + float(r["line"])) / sigma)))
        elif r["market"] == "MONEYLINE":
            p_causal = min(0.98, max(0.02, float(pred["p_home_win"])))
        else:
            continue  # Benchmark B calibrates directional spread + ML side probabilities against closing markets
        rows.append({
            **r,
            "p_causal": p_causal,
        })

    rows.sort(key=lambda x: (str(x["date"]), str(x["game_id"]), str(x["market"])))
    tr = [r for r in rows if str(r["date"]) <= holdout_after_yyyymmdd]
    te = [r for r in rows if str(r["date"]) > holdout_after_yyyymmdd]
    tr_gids = {r["game_id"] for r in tr}
    te_gids = {r["game_id"] for r in te}
    overlap_count = len(tr_gids & te_gids)

    if len(tr) < 100 or len(te) < 80 or overlap_count != 0:
        return {
            "status": "INSUFFICIENT_OR_OVERLAPPING_SPLIT",
            "n_train": len(tr),
            "n_oos": len(te),
            "event_overlap_count": overlap_count,
        }

    def _featurize(items: List[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        feats = []
        ys = []
        fairs = []
        for r in items:
            fair_p = float(r["fair_a"])
            causal_p = float(r["p_causal"])
            feats.append([1.0, _logit_scalar(fair_p), _logit_scalar(causal_p) - _logit_scalar(fair_p)])
            ys.append(int(r["y"]))
            fairs.append(fair_p)
        return (
            np.array(feats, dtype=np.float64),
            np.array(ys, dtype=np.float64),
            np.array(fairs, dtype=np.float64),
        )

    X_tr, y_tr, _ = _featurize(tr)
    X_te, y_te, p_fair_te = _featurize(te)
    cluster_te = [str(r["game_id"]) for r in te]

    w = _fit_logistic_l2(X_tr, y_tr, l2=30.0, lr=0.15, iters=1500)
    p_mod_te = _sigmoid_arr(X_te @ w)

    fair_metrics = _compute_binary_metrics(p_fair_te, y_te)
    model_metrics = _compute_binary_metrics(p_mod_te, y_te)
    brier_skill_score = 1.0 - (model_metrics["brier"] / max(1e-9, fair_metrics["brier"]))

    spiegelhalter_oos = spiegelhalter_z_test(p_mod_te, y_te)
    siegert_oos = siegert_brier_decomposition(p_mod_te, y_te, n_bins=10, baseline_probs=p_fair_te)
    merkle_flores_oos = merkle_flores_paired_score_ci(p_mod_te, p_fair_te, y_te, alpha=0.05, cluster_ids=cluster_te)
    placebo_oos = shuffled_time_placebo_test(p_mod_te, p_fair_te, y_te, n_perm=200, seed=42)

    # Realistic 1-side-per-market OOS flat-1u audit on >= 2.5% edge vs closing side odds (strictly |odds| >= 100)
    pnl_units: List[float] = []
    wins_bet = 0
    for idx, r in enumerate(te):
        p_m = float(p_mod_te[idx])
        o_a = float(r["odds_a"])
        o_b = float(r["odds_b"])
        y_a = int(y_te[idx])
        imp_a = _american_to_implied(o_a)
        imp_b = _american_to_implied(o_b)
        edge_a = p_m - imp_a
        edge_b = (1.0 - p_m) - imp_b
        if edge_a >= edge_b and edge_a >= 0.025:
            won = (y_a == 1)
            pnl_units.append((_american_to_decimal(o_a) - 1.0) if won else -1.0)
            wins_bet += int(won)
        elif edge_b > edge_a and edge_b >= 0.025:
            won = (y_a == 0)
            pnl_units.append((_american_to_decimal(o_b) - 1.0) if won else -1.0)
            wins_bet += int(won)

    n_bets = len(pnl_units)
    net_u = round(float(sum(pnl_units)), 3)
    roi = round(net_u / max(1, n_bets), 5)

    # Readiness Gate on REAL closing-line OOS vs fair closing market
    beats_fair = bool(model_metrics["brier"] < fair_metrics["brier"])
    stat_sig = bool(merkle_flores_oos.get("statistically_better_brier"))
    readiness = evaluate_sport_market_readiness(
        "NCAAF",
        "GAME_LINE",
        {
            "n_oos": model_metrics["n"],
            "walkforward_brier": model_metrics["brier"],
            "market_baseline_brier": fair_metrics["brier"],
            "walkforward_accuracy": model_metrics["accuracy"],
            "strictly_causal": True,
            "eligible_for_play": bool(beats_fair and stat_sig and model_metrics["accuracy"] >= 0.555),
        },
        spine_status={
            "spine_healthy": True,
            "spine_age_hours": 0.5,
            "starter_or_lineup_confirmed": False,  # NCAA lacks NFL T-90 injury release
        },
    )

    return {
        "status": "VERIFIED_OOS_CLEAN_ESPN_PICKCENTER",
        "dataset_path": str(verified_markets_path.relative_to(REPO_ROOT)),
        "date_min": rows[0]["date"],
        "date_max": rows[-1]["date"],
        "holdout_after": holdout_after_yyyymmdd,
        "n_total": len(rows),
        "n_train": len(tr),
        "n_oos": len(te),
        "n_unique_games_train": len(tr_gids),
        "n_unique_games_oos": len(te_gids),
        "event_overlap_count": overlap_count,
        "logistic_weights": [round(float(v), 5) for v in w],
        "temperature": round(float(max(0.70, min(1.15, w[1]))), 4),
        "causal_model_logit_weight": round(float(max(0.0, min(0.50, w[2]))), 4),
        "market_fair_oos": fair_metrics,
        "model_calibrated_oos": model_metrics,
        "spiegelhalter_z": spiegelhalter_oos,
        "siegert_decomposition": siegert_oos,
        "merkle_flores_paired_ci": merkle_flores_oos,
        "shuffled_time_placebo": placebo_oos,
        "brier_delta_improvement": round(fair_metrics["brier"] - model_metrics["brier"], 6),
        "brier_skill_score": round(brier_skill_score, 6),
        "beats_market_fair_brier": beats_fair,
        "flat_1u_betting_audit_2p5pct_edge": {
            "n_bets": n_bets,
            "wins": wins_bet,
            "win_rate": round(wins_bet / max(1, n_bets), 4) if n_bets else 0.0,
            "net_units": net_u,
            "roi": roi,
        },
        "readiness_gate": readiness,
    }


def run_ncaaf_walkforward_calibration(
    bundle: Dict[str, Any],
    *,
    verified_markets_path: Path = DEFAULT_VERIFIED_MARKETS_PATH,
    output_path: Path = DEFAULT_CALIBRATION_OUT_PATH,
) -> Dict[str, Any]:
    """Run full NCAAF seasonal + verified ESPN closing-line OOS walk-forward calibration & persist proof JSON."""
    games = bundle.get("games") or []
    bench_a_full = run_benchmark_a_fbs_season_walkforward(games)
    causal_preds = bench_a_full.pop("_causal_preds", {})
    bench_b = run_benchmark_b_settled_markets_oos(
        games,
        causal_preds,
        verified_markets_path=verified_markets_path,
    )

    report = {
        "schema": "gse.ncaaf_walkforward_calibration.v2",
        "fbs_season_walkforward": bench_a_full,
        "market_splits_calibrator": {
            "temperature": bench_b.get("temperature", 0.92),
            "causal_model_logit_weight": bench_b.get("causal_model_logit_weight", 0.20),
            "logistic_weights": bench_b.get("logistic_weights", [0.0, 0.95, 0.20]),
            "benchmark_b": bench_b,
        },
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
