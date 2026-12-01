#!/usr/bin/env python3
"""Evaluate every period/derivative family for one game against live prices.

Uses the engine's own period method (build_week12_sunday_360_full_package:
normal on period mean with sd scaled from the full-game sd, then blended toward
Pinnacle's de-vigged fair probability) while reading a bundle or dossier so the
numbers reflect the active simulation rather than a stale snapshot.

Supports:
  - `--pinnacle`: explicit Pinnacle 360 pricecheck JSON (with sensible fresh-first defaults)
  - `--kalshi`: optional Kalshi JSON snapshot to display Kalshi implied win prob alongside
    Pinnacle fair prob on full-game moneyline
  - Generic Stage 2 primary-branch and Stage 3/4 schema lookup across Week 12 matchups

Families with no two-sided price are reported as projections only, never as plays.

Usage:
    python scripts/ops/eval_period_families.py --bundle <bundle.json> --matchup CAR@TB
    python scripts/ops/eval_period_families.py --bundle <bundle.json> --matchup CAR@TB --pinnacle <pin.json> --kalshi <kalshi.json>
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from statistics import NormalDist
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS_DIR = str(Path(__file__).resolve().parent)
if _OPS_DIR not in sys.path:
    sys.path.insert(0, _OPS_DIR)

PINNACLE_CANDIDATES = (
    REPO_ROOT / "data" / "engine" / "week12_sunday_pinnacle_360_pricecheck_fresh_2026_11_30.json",
    REPO_ROOT / "data" / "engine" / "week12_sunday_pinnacle_360_pricecheck_2026_11_29.json",
    REPO_ROOT / "data" / "engine" / "nov22_sun_mon_pinnacle_360_pricecheck_2026_11_21.json",
)
ND = NormalDist()

BLEND_PERIOD = 0.42   # engine applies 0.42*model + 0.58*market for 1H/1Q
BLEND_FULL = 0.55


def _resolve_path(path_arg: str | Path) -> Path:
    p = Path(path_arg)
    return p if p.is_absolute() else (REPO_ROOT / p)


def _default_pinnacle_path() -> Path:
    for cand in PINNACLE_CANDIDATES:
        if cand.is_file():
            return cand
    return PINNACLE_CANDIDATES[0]


def n_cdf(x: float, mu: float, sd: float) -> float:
    return ND.cdf((x - mu) / max(1e-6, sd))


def cal(raw: float, fair: float, blend: float) -> float:
    return min(0.86, max(0.14, blend * raw + (1.0 - blend) * fair))


def implied(american: float | None) -> float | None:
    if american is None:
        return None
    a = float(american)
    return (-a) / (-a + 100.0) if a < 0 else 100.0 / (a + 100.0)


def _extract_primary_branch(s2: dict[str, Any]) -> dict[str, Any]:
    """Locate the primary simulation branch generically across bundle/dossier schemas."""
    if isinstance(s2.get("primary_branch"), dict) and s2["primary_branch"]:
        return s2["primary_branch"]
    if isinstance(s2.get("branch_a_tuten_out_primary"), dict) and s2["branch_a_tuten_out_primary"]:
        return s2["branch_a_tuten_out_primary"]
    for key, val in s2.items():
        if key.startswith("branch_") and isinstance(val, dict) and (
            "away_score" in val or "home_score" in val or "total_points" in val
        ):
            return val
    return s2


def _extract_stage_blocks(bundle: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    s2 = (
        bundle.get("stage2_jev_spine_and_10k_simulation")
        or bundle.get("stage2")
        or {}
    )
    s34 = (
        bundle.get("stage3_4_conserved_post_sim_projections")
        or bundle.get("stage3_and_4_projections_and_situational")
        or bundle.get("stage3_4")
        or {}
    )
    return (s2 if isinstance(s2, dict) else {}), (s34 if isinstance(s34, dict) else {})


def _normalize_matchup(matchup: str) -> tuple[str, str, str]:
    cleaned = matchup.strip().upper().replace(" ", "")
    if "@" not in cleaned:
        raise ValueError(f"Expected AWAY@HOME matchup format, got: {matchup!r}")
    away, home = cleaned.split("@", 1)
    return f"{away}@{home}", away, home


def _load_kalshi_ml(kalshi_path: Path, away: str, home: str) -> dict[str, Any] | None:
    """Resolve Kalshi moneyline implied probabilities for away@home from a local JSON file."""
    payload = json.loads(kalshi_path.read_text(encoding="utf-8"))
    markets: list[dict[str, Any]] = []
    if isinstance(payload, dict):
        if isinstance(payload.get("series"), dict):
            k_list = payload["series"].get("KXNFLGAME") or []
            if isinstance(k_list, list):
                markets = [m for m in k_list if isinstance(m, dict)]
        elif isinstance(payload.get("markets"), list):
            markets = [m for m in payload["markets"] if isinstance(m, dict)]
        elif isinstance(payload.get("games"), dict):
            g_blk = payload["games"].get(f"{away}@{home}")
            if isinstance(g_blk, dict) and (
                "home_prob_devig" in g_blk or "fair_home_prob" in g_blk
            ):
                ph = float(g_blk.get("home_prob_devig") or g_blk.get("fair_home_prob"))
                pa = float(g_blk.get("away_prob_devig") or g_blk.get("fair_away_prob") or (1.0 - ph))
                return {
                    "resolved": True,
                    "away": away,
                    "home": home,
                    "away_prob_raw": float(g_blk.get("away_prob_raw") or pa),
                    "home_prob_raw": float(g_blk.get("home_prob_raw") or ph),
                    "away_prob_devig": pa,
                    "home_prob_devig": ph,
                }
    elif isinstance(payload, list):
        markets = [m for m in payload if isinstance(m, dict)]

    if not markets:
        return None

    try:
        from kalshi_crosscheck import resolve_game
        res = resolve_game(markets, away, home)
        return res if res.get("resolved") else None
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Evaluate period/derivative families vs Pinnacle (and optional Kalshi).")
    ap.add_argument("--bundle", required=True, help="Path to workflow bundle or connected dossier JSON")
    ap.add_argument("--matchup", required=True, help="Matchup key, e.g. CAR@TB")
    ap.add_argument(
        "--pinnacle",
        default=str(_default_pinnacle_path()),
        help="Path to Pinnacle 360 pricecheck JSON",
    )
    ap.add_argument(
        "--kalshi",
        default=None,
        help="Optional path to Kalshi JSON snapshot for full-game ML comparison",
    )
    args = ap.parse_args()

    matchup_key, away, home = _normalize_matchup(args.matchup)
    bundle_path = _resolve_path(args.bundle)
    pinnacle_path = _resolve_path(args.pinnacle)

    b = json.loads(bundle_path.read_text(encoding="utf-8"))
    s2, s34 = _extract_stage_blocks(b)
    br = _extract_primary_branch(s2)

    deriv = s34.get("derivatives_and_exotics_360") or {}
    qh = deriv.get("quarters_and_halves_team_projections") or {}
    q1h1 = deriv.get("first_quarter_and_first_half_player_projections") or {}
    idp = deriv.get("idp_pass_rush_sack_projections") or {}
    td = deriv.get("touchdown_scorer_probabilities") or []
    longest = deriv.get("longest_play_projections") or {}

    pin_doc = json.loads(pinnacle_path.read_text(encoding="utf-8"))
    pin_games = pin_doc.get("games") or {}
    pin = pin_games.get(matchup_key) or pin_games.get(args.matchup)
    if not isinstance(pin, dict):
        raise KeyError(f"Matchup {matchup_key!r} not found in Pinnacle file {pinnacle_path} (keys={list(pin_games)})")
    periods = pin.get("periods") or {}

    kalshi_res: dict[str, Any] | None = None
    if args.kalshi:
        kalshi_path = _resolve_path(args.kalshi)
        if kalshi_path.is_file():
            kalshi_res = _load_kalshi_ml(kalshi_path, away, home)

    aw = br.get("away_score") or {}
    hm = br.get("home_score") or {}
    tot = br.get("total_points") or {}
    aw_m, aw_s = float(aw.get("mean") or 0), max(4.5, float(aw.get("std") or 9))
    hm_m, hm_s = float(hm.get("mean") or 0), max(4.5, float(hm.get("std") or 9))
    tot_m, tot_s = float(tot.get("mean") or (aw_m + hm_m)), max(6.5, float(tot.get("std") or 13))
    m_m = hm_m - aw_m
    m_s = math.sqrt(aw_s ** 2 + hm_s ** 2) * 0.92

    print(f"[PERIODS] {matchup_key} fresh sim: {aw_m:.2f} / {hm_m:.2f} / total {tot_m:.2f} (pinnacle={pinnacle_path.name})")
    print(f"[PERIODS] full-game sd: away {aw_s:.2f} home {hm_s:.2f} total {tot_s:.2f} margin {m_s:.2f}")

    rows: list[tuple[str, str, Any, float, float, float, float, float | None]] = []
    for p_key, scale_tot, scale_side, scale_margin, blend in (
        ("full_game", 1.0, 1.0, 1.0, BLEND_FULL),
        ("1H", 0.70, 0.68, 0.70, BLEND_PERIOD),
        ("1Q", 0.50, 0.48, 0.50, BLEND_PERIOD),
    ):
        p = periods.get(p_key) or {}
        if not p:
            continue
        if p_key == "full_game":
            am, hm2, tm = aw_m, hm_m, tot_m
        else:
            blk = qh.get(p_key) or {}
            am = float(blk.get("away_mean") or 0)
            hm2 = float(blk.get("home_mean") or 0)
            tm = float(blk.get("total_mean") or (am + hm2))
        mm = hm2 - am
        ts = tot_s * scale_tot
        ms = m_s * scale_margin

        if "moneyline" in p:
            ml_blk = p["moneyline"]
            if p_key == "full_game" and br.get("home_win_prob") is not None and br.get("away_win_prob") is not None:
                hw = float(br["home_win_prob"])
                awp = float(br["away_win_prob"])
                raw_h = hw / max(1e-9, hw + awp)
            else:
                raw_h = 1.0 - n_cdf(0.0, mm, ms)
            fair_h = float(ml_blk.get("fair_home_prob") or 0.5)
            fair_a = float(ml_blk.get("fair_away_prob") or (1.0 - fair_h))
            ph = cal(raw_h, fair_h, blend)
            kh = float(kalshi_res["home_prob_devig"]) if (p_key == "full_game" and kalshi_res) else None
            ka = float(kalshi_res["away_prob_devig"]) if (p_key == "full_game" and kalshi_res) else None
            rows.append((f"{p_key} ML", f"Home ({home})", ml_blk.get("home_odds"), ph, fair_h, mm, ms, kh))
            rows.append((f"{p_key} ML", f"Away ({away})", ml_blk.get("away_odds"), 1.0 - ph, fair_a, -mm, ms, ka))

        if "total" in p:
            line = float(p["total"]["line"])
            raw_o = 1.0 - n_cdf(line, tm, ts)
            fair_o = float(p["total"].get("fair_over_prob") or 0.5)
            po = cal(raw_o, fair_o, blend)
            rows.append((f"{p_key} TOTAL", f"Over {line:g}", p["total"].get("over_odds"), po, fair_o, tm, ts, None))
            rows.append((f"{p_key} TOTAL", f"Under {line:g}", p["total"].get("under_odds"), 1.0 - po, 1.0 - fair_o, tm, ts, None))

        if "spread" in p:
            line = float(p["spread"]["home_line"])
            # home covers when margin + home_line > 0, i.e. margin > -home_line
            raw_h = 1.0 - n_cdf(-line, mm, ms)
            fair_h = float(p["spread"].get("fair_home_cover_prob") or 0.5)
            ph = cal(raw_h, fair_h, blend)
            rows.append((f"{p_key} SPREAD", f"Home {line:+g}", p["spread"].get("home_odds"), ph, fair_h, mm, ms, None))
            rows.append((f"{p_key} SPREAD", f"Away {-line:+g}", p["spread"].get("away_odds"), 1.0 - ph, 1.0 - fair_h, mm, ms, None))

        for side in ("team_total_home", "team_total_away"):
            if side not in p:
                continue
            blk = p[side]
            line = float(blk["line"])
            mean = hm2 if side.endswith("home") else am
            sd = (hm_s if side.endswith("home") else aw_s) * scale_side
            raw_o = 1.0 - n_cdf(line, mean, sd)
            fair_o = float(blk.get("fair_over_prob") or 0.5)
            ppo = cal(raw_o, fair_o, blend)
            label = side.split("_")[-1].upper()
            rows.append((f"{p_key} TT {label}", f"Over {line:g}", blk.get("over_odds"), ppo, fair_o, mean, sd, None))
            rows.append((f"{p_key} TT {label}", f"Under {line:g}", blk.get("under_odds"), 1.0 - ppo, 1.0 - fair_o, mean, sd, None))

    if kalshi_res:
        print(
            f"\n{'FAMILY':16s} {'SELECTION':16s} {'ODDS':>5} {'MODEL':>6} {'FAIR':>6} {'KALSHI':>7} {'EDGE':>7} {'MEAN':>6} {'SD':>6}"
        )
    else:
        print(f"\n{'FAMILY':16s} {'SELECTION':16s} {'ODDS':>5} {'MODEL':>6} {'FAIR':>6} {'EDGE':>7} {'MEAN':>6} {'SD':>6}")

    rows.sort(key=lambda r: -(r[3] - r[4]))
    for fam, sel, odds, pm, pf, mean, sd, k_prob in rows:
        if kalshi_res:
            k_str = f"{k_prob:7.3f}" if k_prob is not None else f"{'-':>7}"
            print(f"{fam:16s} {sel:16s} {str(odds):>5} {pm:6.3f} {pf:6.3f} {k_str} {(pm - pf) * 100:+7.1f} {mean:6.2f} {sd:6.2f}")
        else:
            print(f"{fam:16s} {sel:16s} {str(odds):>5} {pm:6.3f} {pf:6.3f} {(pm - pf) * 100:+7.1f} {mean:6.2f} {sd:6.2f}")

    if kalshi_res:
        fg_ml = (periods.get("full_game") or {}).get("moneyline") or {}
        pin_h = float(fg_ml.get("fair_home_prob") or 0.5)
        pin_a = float(fg_ml.get("fair_away_prob") or (1.0 - pin_h))
        print(
            f"\n[KALSHI ML CROSSCHECK] {matchup_key} | "
            f"{home} ML: Pinnacle fair={pin_h:.4f} vs Kalshi devig={kalshi_res['home_prob_devig']:.4f} "
            f"(raw_mid={kalshi_res['home_prob_raw']:.4f}) | "
            f"{away} ML: Pinnacle fair={pin_a:.4f} vs Kalshi devig={kalshi_res['away_prob_devig']:.4f} "
            f"(raw_mid={kalshi_res['away_prob_raw']:.4f})"
        )

    print("\n[PERIODS] families WITHOUT a two-sided price (projection only, never a play):")
    print(f"  2Q team proj: {json.dumps(qh.get('2Q'))}")
    print(f"  3Q team proj: {json.dumps(qh.get('3Q'))}")
    print(f"  4Q team proj: {json.dumps(qh.get('4Q'))}")
    print(f"  2H team proj: {json.dumps(qh.get('2H'))}")
    if isinstance(q1h1, dict) and q1h1:
        print(f"  1Q/1H player projections: {len(q1h1)} entries, sample keys {list(q1h1)[:5]}")
    elif isinstance(q1h1, list) and q1h1:
        print(f"  1Q/1H player projections: {len(q1h1)} entries, sample {[r.get('athlete') for r in q1h1[:5] if isinstance(r, dict)]}")
    if isinstance(idp, dict) and idp:
        print(f"  IDP/sacks: {len(idp)} entries, sample {list(idp)[:4]}")
    elif isinstance(idp, list) and idp:
        print(f"  IDP/sacks: {len(idp)} entries, sample {[(r.get('athlete'), r.get('mean_sacks')) for r in idp[:4] if isinstance(r, dict)]}")
    if isinstance(td, list) and td:
        print(f"  TD scorers: {len(td)} entries, top {[(t.get('athlete'), round(float(t.get('anytime_td_prob', 0.0)), 3)) for t in td[:5] if isinstance(t, dict)]}")
    if longest:
        print(f"  longest play: {json.dumps(longest)[:200]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
