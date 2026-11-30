#!/usr/bin/env python3
"""Evaluate every period/derivative family for one game against live prices.

Uses the engine's own period method (build_week12_sunday_360_full_package:
normal on period mean with sd scaled from the full-game sd, then blended toward
Pinnacle's de-vigged fair probability) but reads a FRESH bundle so the numbers
reflect tonight's sim rather than a sealed dossier.

Families with no two-sided price are reported as projections only, never as
plays.

Usage: python scripts/ops/eval_period_families.py --bundle <bundle.json> --matchup LV@CLE
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from statistics import NormalDist

REPO_ROOT = Path(__file__).resolve().parents[2]
PINNACLE = REPO_ROOT / "data" / "engine" / "week12_sunday_pinnacle_360_pricecheck_2026_11_29.json"
ND = NormalDist()


def n_cdf(x: float, mu: float, sd: float) -> float:
    return ND.cdf((x - mu) / sd)

BLEND_PERIOD = 0.42   # engine applies 0.42*model + 0.58*market for 1H/1Q
BLEND_FULL = 0.55


def cal(raw: float, fair: float, blend: float) -> float:
    return min(0.86, max(0.14, blend * raw + (1 - blend) * fair))


def implied(american: float | None) -> float | None:
    if american is None:
        return None
    a = float(american)
    return (-a) / (-a + 100.0) if a < 0 else 100.0 / (a + 100.0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--matchup", required=True)
    args = ap.parse_args()

    b = json.loads((REPO_ROOT / args.bundle).read_text(encoding="utf-8"))
    s2 = b.get("stage2_jev_spine_and_10k_simulation") or {}
    br = s2.get("branch_a_tuten_out_primary") or {}
    s34 = b.get("stage3_4_conserved_post_sim_projections") or {}
    deriv = s34.get("derivatives_and_exotics_360") or {}
    qh = deriv.get("quarters_and_halves_team_projections") or {}
    q1h1 = deriv.get("first_quarter_and_first_half_player_projections") or {}
    idp = deriv.get("idp_pass_rush_sack_projections") or {}
    td = deriv.get("touchdown_scorer_probabilities") or []
    longest = deriv.get("longest_play_projections") or {}

    pin = json.loads(PINNACLE.read_text(encoding="utf-8"))["games"][args.matchup]
    periods = pin.get("periods") or {}

    aw = (br.get("away_score") or {})
    hm = (br.get("home_score") or {})
    tot = (br.get("total_points") or {})
    aw_m, aw_s = float(aw.get("mean") or 0), max(4.5, float(aw.get("std") or 9))
    hm_m, hm_s = float(hm.get("mean") or 0), max(4.5, float(hm.get("std") or 9))
    tot_m, tot_s = float(tot.get("mean") or 0), max(6.5, float(tot.get("std") or 13))
    m_m = hm_m - aw_m
    m_s = math.sqrt(aw_s ** 2 + hm_s ** 2) * 0.92

    print(f"[PERIODS] {args.matchup} fresh sim: {aw_m:.2f} / {hm_m:.2f} / total {tot_m:.2f}")
    print(f"[PERIODS] full-game sd: away {aw_s:.2f} home {hm_s:.2f} total {tot_s:.2f} margin {m_s:.2f}")

    rows = []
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
            tm = float(blk.get("total_mean") or am + hm2)
        mm = hm2 - am
        ts = tot_s * scale_tot
        ms = m_s * scale_margin

        if "total" in p:
            line = float(p["total"]["line"])
            raw_o = 1 - n_cdf(line, tm, ts)
            fair_o = float(p["total"].get("fair_over_prob") or 0.5)
            po = cal(raw_o, fair_o, blend)
            rows.append((f"{p_key} TOTAL", f"Over {line:g}", p["total"].get("over_odds"),
                         po, fair_o, tm, ts))
            rows.append((f"{p_key} TOTAL", f"Under {line:g}", p["total"].get("under_odds"),
                         1 - po, 1 - fair_o, tm, ts))
        if "spread" in p:
            line = float(p["spread"]["home_line"])
            # home covers when margin + home_line > 0, i.e. margin > -home_line
            raw_h = 1 - n_cdf(-line, mm, ms)
            fair_h = float(p["spread"].get("fair_home_cover_prob") or 0.5)
            ph = cal(raw_h, fair_h, blend)
            rows.append((f"{p_key} SPREAD", f"Home {line:+g}", p["spread"].get("home_odds"),
                         ph, fair_h, mm, ms))
            rows.append((f"{p_key} SPREAD", f"Away {-line:+g}", p["spread"].get("away_odds"),
                         1 - ph, 1 - fair_h, mm, ms))
        for side in ("team_total_home", "team_total_away"):
            if side not in p:
                continue
            blk = p[side]
            line = float(blk["line"])
            mean = hm2 if side.endswith("home") else am
            sd = (hm_s if side.endswith("home") else aw_s) * scale_side
            raw_o = 1 - n_cdf(line, mean, sd)
            fair_o = float(blk.get("fair_over_prob") or 0.5)
            ppo = cal(raw_o, fair_o, blend)
            label = side.split("_")[-1].upper()
            rows.append((f"{p_key} TT {label}", f"Over {line:g}", blk.get("over_odds"), ppo, fair_o, mean, sd))
            rows.append((f"{p_key} TT {label}", f"Under {line:g}", blk.get("under_odds"), 1 - ppo, 1 - fair_o, mean, sd))

    print(f"\n{'FAMILY':16s} {'SELECTION':16s} {'ODDS':>5} {'MODEL':>6} {'FAIR':>6} {'EDGE':>7} {'MEAN':>6} {'SD':>6}")
    rows.sort(key=lambda r: -(r[3] - r[4]))
    for fam, sel, odds, pm, pf, mean, sd in rows:
        print(f"{fam:16s} {sel:16s} {str(odds):>5} {pm:6.3f} {pf:6.3f} {(pm-pf)*100:+7.1f} {mean:6.2f} {sd:6.2f}")

    print("\n[PERIODS] families WITHOUT a two-sided price (projection only, never a play):")
    print(f"  2Q team proj: {json.dumps(qh.get('2Q'))}")
    print(f"  3Q team proj: {json.dumps(qh.get('3Q'))}")
    print(f"  4Q team proj: {json.dumps(qh.get('4Q'))}")
    print(f"  2H team proj: {json.dumps(qh.get('2H'))}")
    if isinstance(q1h1, dict) and q1h1:
        k = list(q1h1)[:5]
        print(f"  1Q/1H player projections: {len(q1h1)} entries, sample keys {k}")
    if isinstance(idp, dict) and idp:
        print(f"  IDP/sacks: {len(idp)} entries, sample {list(idp)[:4]}")
    if td:
        print(f"  TD scorers: {len(td)} entries, top {[(t['athlete'], round(t['anytime_td_prob'],3)) for t in td[:5]]}")
    if longest:
        print(f"  longest play: {json.dumps(longest)[:200]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
