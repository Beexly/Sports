#!/usr/bin/env python3
"""Betting Market Microstructure, Wong Key-Number Push Value, Buchdahl p-value,
Fractional Kelly Sizing, and Real 2026 Open/Close + Action Network Split Diagnostics.

Grounded strictly in Wave-2 acquired texts & real 2026 datasets:
  - Stanford Wong (Sharp Sports Betting): empirical NFL key numbers {3, 7, 6, 10, 4, 14}
  - Joseph Buchdahl (Squares & Sharps, Suckers & Sharks): yield t/z-test p-value (luck vs skill)
  - Ed Miller (Logic of Sports Betting) / King Yao (Weighing the Odds) / Kelly-Thorp fractional Kelly
  - Real 2026 datasets:
      * data/market/nfl_2026_odds_open_close.csv (162 games, 21 bookmakers)
      * data/market/public_betting_splits_2026_11_27.csv (364 Action Network splits)
      * data/calibration/vakyr_football_calibration_benchmark/calibration_overall.csv (38,241 matches)
Strict Polymarket compliance hold: never reads archive (3).zip or Polymarket price gaps.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import norm

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_HARNESS_PATH = REPO_ROOT / "data" / "nflverse" / "games_harness_rows.jsonl"
DEFAULT_ODDS_2026_PATH = REPO_ROOT / "data" / "market" / "nfl_2026_odds_open_close.csv"
DEFAULT_SPLITS_2026_PATH = REPO_ROOT / "data" / "market" / "public_betting_splits_2026_11_27.csv"
DEFAULT_VAKYR_OVERALL_PATH = REPO_ROOT / "data" / "calibration" / "vakyr_football_calibration_benchmark" / "calibration_overall.csv"
DEFAULT_OUT_PATH = REPO_ROOT / "data" / "calibration" / "market_microstructure_wong_buchdahl_2026_11_29.json"

_TEAM_ALIAS = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}


def _norm_abbr(t: str) -> str:
    s = (t or "").strip().upper()
    return _TEAM_ALIAS.get(s, s)


def compute_wong_key_number_half_point_table(harness_path: Path | None = None) -> dict[str, Any]:
    """Empirical NFL winning-margin key-number frequency & half-point push value (Wong Sharp Sports Betting)."""
    hp = harness_path or DEFAULT_HARNESS_PATH
    rows = [json.loads(ln) for ln in hp.read_text(encoding="utf-8").splitlines() if ln.strip()]
    df = pd.DataFrame(rows).dropna(subset=["homeScore", "awayScore", "season"]).copy()
    df["abs_margin"] = (df["homeScore"].astype(float) - df["awayScore"].astype(float)).abs().round().astype(int)
    train = df[df["season"].astype(int) <= 2021]
    oos = df[df["season"].astype(int) >= 2022]

    key_nums = [3, 7, 6, 10, 4, 14]
    table: dict[str, Any] = {}
    for k in key_nums:
        tr_p = float((train["abs_margin"] == k).mean())
        oos_p = float((oos["abs_margin"] == k).mean()) if len(oos) > 0 else tr_p
        all_p = float((df["abs_margin"] == k).mean())
        # Fair value of buying 0.5 pt across +-k at -110 (~0.5238 breakeven; half of push probability flips push->win or loss->push)
        cents_value = round(100.0 * 0.5 * all_p / 0.25, 2)
        table[str(k)] = {
            "train_le2021_freq": round(tr_p, 4),
            "oos_ge2022_freq": round(oos_p, 4),
            "full_sample_freq": round(all_p, 4),
            "approx_half_pt_buy_value_pct": round(all_p * 50.0, 2),
        }
    return {
        "n_total_games": int(len(df)),
        "n_train_le2021": int(len(train)),
        "n_oos_ge2022": int(len(oos)),
        "key_numbers": table,
        "citation": "Stanford Wong, Sharp Sports Betting (NFL 3-and-7 push concentration)",
    }


def fractional_kelly_stake(
    model_prob: float,
    decimal_odds: float,
    fraction: float = 0.25,
    max_bankroll_cap: float = 0.05,
) -> dict[str, Any]:
    """Quarter-Kelly bankroll sizing capped strictly at 5% (Kelly / Thorp / Yao / Miller)."""
    p = max(1e-6, min(1.0 - 1e-6, float(model_prob)))
    d = max(1.01, float(decimal_odds))
    b = d - 1.0
    q = 1.0 - p
    f_full = (b * p - q) / b
    if f_full <= 0.0:
        return {"full_kelly": 0.0, "fractional_kelly": 0.0, "recommended_stake": 0.0, "positive_ev": False}
    f_frac = float(fraction) * f_full
    capped = min(float(max_bankroll_cap), f_frac)
    return {
        "full_kelly": round(f_full, 5),
        "fractional_kelly": round(f_frac, 5),
        "recommended_stake": round(capped, 5),
        "positive_ev": True,
        "expected_roi": round(p * d - 1.0, 5),
    }


def buchdahl_skill_vs_luck_pvalue(
    n_bets: int,
    observed_yield: float,
    avg_decimal_odds: float,
) -> dict[str, Any]:
    """Joseph Buchdahl (Squares & Sharps) z-score & p-value distinguishing skill from luck."""
    if n_bets <= 0 or avg_decimal_odds <= 1.0:
        return {"n_bets": n_bets, "z_score": 0.0, "one_sided_p_value": 1.0, "passes_0_05": False}
    # Expected per-bet variance at fair probability p = 1/d is (d - 1) under unit staking
    se_yield = math.sqrt(max(1e-9, float(avg_decimal_odds) - 1.0) / float(n_bets))
    z = float(observed_yield) / se_yield
    p_val = float(norm.sf(z))
    return {
        "n_bets": int(n_bets),
        "observed_yield": round(float(observed_yield), 5),
        "avg_decimal_odds": round(float(avg_decimal_odds), 3),
        "z_score": round(z, 3),
        "one_sided_p_value": round(p_val, 6),
        "passes_0_05": bool(p_val < 0.05),
        "citation": "Joseph Buchdahl, Squares & Sharps, Suckers & Sharks (binomial ROI z-test)",
    }


def evaluate_2026_open_close_clv_and_buchdahl_audit(
    odds_path: Path | None = None,
    vakyr_path: Path | None = None,
) -> dict[str, Any]:
    """Evaluate 2026 NFL open-to-close line movement & closing calibration + VAKYR 38k benchmark."""
    op = odds_path or DEFAULT_ODDS_2026_PATH
    df = pd.read_csv(op)
    df["home_won"] = (df["moneyline_winner"].astype(str) == "home").astype(float)
    df["open_p"] = pd.to_numeric(df["open_home_win_prob"], errors="coerce").clip(1e-4, 1.0 - 1e-4)
    df["close_p"] = pd.to_numeric(df["close_home_win_prob"], errors="coerce").clip(1e-4, 1.0 - 1e-4)
    valid = df.dropna(subset=["open_p", "close_p", "home_won"]).copy()
    valid["prob_move"] = valid["close_p"] - valid["open_p"]
    valid["spread_move"] = pd.to_numeric(valid["close_spread_home"], errors="coerce") - pd.to_numeric(valid["open_spread_home"], errors="coerce")

    open_brier = float(np.mean((valid["home_won"] - valid["open_p"]) ** 2))
    close_brier = float(np.mean((valid["home_won"] - valid["close_p"]) ** 2))
    # Evaluate Buchdahl test on taking closing-line steam (>= +0.03 prob move toward home/away from open)
    steam = valid[valid["prob_move"].abs() >= 0.03].copy()
    if len(steam) > 0:
        steam_side_home = steam["prob_move"] > 0
        # Assume opening price + vig (~4.5%) or fair open price
        steam_dec = np.where(steam_side_home, 1.0 / steam["open_p"], 1.0 / (1.0 - steam["open_p"]))
        steam_win = np.where(steam_side_home, steam["home_won"], 1.0 - steam["home_won"])
        steam_yield = float(np.mean(steam_win * steam_dec - 1.0))
        buchdahl_steam = buchdahl_skill_vs_luck_pvalue(len(steam), steam_yield, float(np.mean(steam_dec)))
    else:
        buchdahl_steam = buchdahl_skill_vs_luck_pvalue(0, 0.0, 2.0)

    # VAKYR 38,241-match football calibration benchmark (weighted ECE)
    vp = vakyr_path or DEFAULT_VAKYR_OVERALL_PATH
    vakyr_summary: dict[str, Any] = {"status": "NOT_FOUND"}
    if vp.is_file():
        vdf = pd.read_csv(vp)
        mkt_ece: dict[str, float] = {}
        for mkt, grp in vdf.groupby("market"):
            tot_n = float(grp["n"].sum())
            ece = float(np.sum(grp["n"] * (grp["mean_predicted"] - grp["observed_rate"]).abs()) / max(1.0, tot_n))
            mkt_ece[str(mkt)] = round(ece, 5)
        vakyr_summary = {
            "total_bin_observations": int(vdf["n"].sum()),
            "markets_count": len(mkt_ece),
            "weighted_ece_by_market": mkt_ece,
        }

    return {
        "n_games_2026": int(len(valid)),
        "mean_abs_open_close_prob_move": round(float(valid["prob_move"].abs().mean()), 5),
        "mean_abs_spread_move_pts": round(float(valid["spread_move"].dropna().abs().mean()), 3),
        "open_brier_2026": round(open_brier, 6),
        "close_brier_2026": round(close_brier, 6),
        "close_beats_open_brier": bool(close_brier < open_brier),
        "buchdahl_opening_steam_test": buchdahl_steam,
        "vakyr_benchmark": vakyr_summary,
    }


def load_public_betting_splits_2026(splits_path: Path | None = None) -> dict[tuple[str, str], dict[str, Any]]:
    """Load real Action Network 2026 public ticket vs money splits keyed by (away_abbr, home_abbr)."""
    sp = splits_path or DEFAULT_SPLITS_2026_PATH
    out: dict[tuple[str, str], dict[str, Any]] = {}
    if not sp.is_file():
        return out
    df = pd.read_csv(sp)
    df = df[df["league"].astype(str).str.lower() == "nfl"].copy()
    if "startTime" in df.columns:
        df = df.sort_values("startTime")
    for _, r in df.iterrows():
        at = _norm_abbr(str(r.get("awayAbbrev") or ""))
        ht = _norm_abbr(str(r.get("homeAbbrev") or ""))
        if not at or not ht:
            continue
        ml_bets = pd.to_numeric(r.get("moneyline_home_betsPct"), errors="coerce")
        ml_money = pd.to_numeric(r.get("moneyline_home_moneyPct"), errors="coerce")
        sp_bets = pd.to_numeric(r.get("spread_home_betsPct"), errors="coerce")
        sp_money = pd.to_numeric(r.get("spread_home_moneyPct"), errors="coerce")
        out[(at, ht)] = {
            "gameId": str(r.get("gameId") or ""),
            "status": str(r.get("status") or ""),
            "total_bets": int(r["totalBets"]) if pd.notna(r.get("totalBets")) else 0,
            "ml_home_ticket_pct": round(float(ml_bets) / 100.0, 4) if pd.notna(ml_bets) else None,
            "ml_home_money_pct": round(float(ml_money) / 100.0, 4) if pd.notna(ml_money) else None,
            "spread_home_ticket_pct": round(float(sp_bets) / 100.0, 4) if pd.notna(sp_bets) else None,
            "spread_home_money_pct": round(float(sp_money) / 100.0, 4) if pd.notna(sp_money) else None,
            "has_sharp_signal": bool(r.get("hasSharpSignal")) if pd.notna(r.get("hasSharpSignal")) else False,
            "sharp_spread_side": str(r.get("sharpSignals_spread_side") or ""),
        }
    return out


def build_market_microstructure_audit(out_path: Path | None = None, write_artifact: bool = True) -> dict[str, Any]:
    """Compile Wong key numbers, 2026 open/close CLV + Buchdahl test, splits coverage & Kelly example."""
    wong = compute_wong_key_number_half_point_table()
    clv = evaluate_2026_open_close_clv_and_buchdahl_audit()
    splits = load_public_betting_splits_2026()
    sharp_count = sum(1 for v in splits.values() if v.get("has_sharp_signal"))
    payload = {
        "schema": "market_microstructure_wong_buchdahl_v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "refit_cadence": "weekly_tuesday_post_mnf_settlement",
        "wong_key_numbers": wong,
        "clv_and_buchdahl_2026": clv,
        "public_splits_2026_summary": {
            "unique_nfl_matchups": len(splits),
            "sharp_signal_matchups": sharp_count,
            "source": "data/market/public_betting_splits_2026_11_27.csv",
        },
        "fractional_kelly_reference_58pct_at_minus110": fractional_kelly_stake(0.58, 1.9091, fraction=0.25, max_bankroll_cap=0.05),
        "polymarket_compliance_hold": True,
    }
    if write_artifact:
        target = out_path or DEFAULT_OUT_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    aud = build_market_microstructure_audit(write_artifact=True)
    kn = aud["wong_key_numbers"]["key_numbers"]
    c26 = aud["clv_and_buchdahl_2026"]
    print(
        f"MICROSTRUCTURE key3={kn['3']['full_sample_freq']} key7={kn['7']['full_sample_freq']} | "
        f"2026_games={c26['n_games_2026']} close_brier={c26['close_brier_2026']} open_brier={c26['open_brier_2026']} | "
        f"splits={aud['public_splits_2026_summary']['unique_nfl_matchups']} vakyr_n={c26['vakyr_benchmark'].get('total_bin_observations')}"
    )
