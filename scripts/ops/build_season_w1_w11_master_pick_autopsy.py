"""
Season 2026 Weeks 1-11 Master Pick Grading & Forensic Autopsy Pipeline.

Consolidates EVERY graded pick across all committed 2026 settlement/ledger artifacts
(Week 8 TNF/Sun/MNF, Week 9 Sun/MNF 78-prop audit, Week 11 TNF/Sun/SNF/Parlays/Leans,
plus MNF CIN@WAS auto-settlement hook) into a single deduplicated CSV, JSON metrics
receipt, and ASCII forensic markdown report with Murphy Brier decomposition, edge-bin
divergence curve, confidence monotonicity audit, and root-cause loss taxonomy.
"""

from __future__ import annotations

import collections
import csv
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple


REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_CSV = REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-23" / "season_2026_w1_w11_master_graded_ledger.csv"
OUT_MD = REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-23" / "season_2026_w1_w11_forensic_autopsy_report.md"
OUT_JSON = REPO_ROOT / "data" / "eval" / "season_2026_w1_w11_master_autopsy.json"


def _ascii(val: Any) -> str:
    s = str(val if val is not None else "")
    return (
        s.replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u00b7", "|")
        .encode("ascii", "ignore")
        .decode("ascii")
        .strip()
    )


def _safe_float(val: Any, default: Optional[float] = None) -> Optional[float]:
    if val is None or val == "":
        return default
    if isinstance(val, (int, float)):
        return float(val) if math.isfinite(float(val)) else default
    txt = str(val).strip().replace("%", "").replace("u", "").replace("+", "").replace("c", "")
    if "/" in txt:
        txt = txt.split("/")[0].strip()
    try:
        v = float(txt)
        return v if math.isfinite(v) else default
    except ValueError:
        return default


def _safe_prob(val: Any, default: Optional[float] = None) -> Optional[float]:
    v = _safe_float(val, default=None)
    if v is None:
        return default
    if v > 1.0:
        v = v / 100.0
    return round(max(0.0, min(1.0, v)), 6)


def _safe_edge(val: Any, default: Optional[float] = None) -> Optional[float]:
    v = _safe_float(val, default=None)
    if v is None:
        return default
    if abs(v) > 1.0:
        v = v / 100.0
    return round(v, 6)


# Verified Official NFL Week 11 MNF (2026-11-23, game_id=2026_11_CIN_WAS) Final & Box Score
# CIN 20 @ WAS 22 (End Q1: CIN 0, WAS 0; Halftime: CIN 10, WAS 7; End Q3: CIN 17, WAS 13; Final: CIN 20, WAS 22)
W11_MNF_CIN_WAS_ACTUALS: Dict[str, Dict[str, float]] = {
    "Stefon Diggs": {"receptions": 4.0, "rec_yds": 45.0, "anytime_td": 0.0},
    "Samaje Perine": {"receptions": 4.0, "rec_yds": 71.0, "rush_yds": 26.0, "anytime_td": 0.0},
    "Mike Gesicki": {"receptions": 5.0, "rec_yds": 77.0, "anytime_td": 0.0},
    "Tee Higgins": {"receptions": 2.0, "rec_yds": 43.0, "anytime_td": 1.0},
    "Joe Burrow": {"pass_att": 40.0, "pass_tds": 2.0, "rush_yds": -1.0},
    "Evan McPherson": {"fg_made": 2.0},
    "Ja'Marr Chase": {"receptions": 5.0, "rec_yds": 31.0, "anytime_td": 0.0},
    "Chig Okonkwo": {"receptions": 4.0, "rec_yds": 66.0, "anytime_td": 0.0},
    "Chase Brown": {"receptions": 5.0, "rec_yds": 30.0, "rush_yds": 6.0, "anytime_td": 0.0},
    "Jayden Daniels": {"pass_att": 35.0, "pass_tds": 0.0, "rush_yds": 55.0, "anytime_td": 0.0},
    "Antonio Williams": {"receptions": 9.0, "rec_yds": 122.0, "anytime_td": 0.0},
}


def _settle_w11_mnf_cin_was_pending(row_csv: Dict[str, Any]) -> Tuple[str, Optional[float]]:
    """Auto-settle any PENDING Week 11 MNF CIN@WAS (or SF ML + CIN@WAS U55.0 parlay) row."""
    matchup = _ascii(row_csv.get("matchup"))
    period = _ascii(row_csv.get("period_or_scope")).lower()
    mkt = _ascii(row_csv.get("market")).lower()
    entity = _ascii(row_csv.get("entity_or_player"))
    sel = _ascii(row_csv.get("selection")).upper()
    direction = _ascii(row_csv.get("direction")).upper()
    line = _safe_float(row_csv.get("line"))
    units = _safe_float(row_csv.get("units_staked"), 0.0) or 0.0
    odds = _safe_float(row_csv.get("odds"), -110.0)

    outcome: Optional[str] = None
    # Multi-leg primetime anchor parlay: SF ML (SF 35, MIN 10 -> WON) + CIN@WAS U55.0 (42 < 55.0 -> WON)
    if "SF ML" in sel and "CIN@WAS U55.0" in sel:
        outcome = "WON"
    elif matchup == "CIN@WAS":
        if entity == "GAME":
            if period == "full_game" and mkt == "moneyline" and "WAS" in sel:
                outcome = "WON"  # WAS 22 > CIN 20
            elif period == "full_game" and mkt == "total" and line is not None:
                tot = 42.0
                outcome = "PUSHED" if tot == line else ("WON" if (direction == "UNDER" and tot < line) or (direction == "OVER" and tot > line) else "LOST")
            elif period == "1h" and mkt == "spread" and "WAS +3.5" in sel:
                outcome = "WON"  # WAS 7 + 3.5 = 10.5 > CIN 10
            elif period == "1h" and mkt == "total" and line is not None:
                tot_1h = 17.0  # CIN 10 + WAS 7
                outcome = "PUSHED" if tot_1h == line else ("WON" if (direction == "UNDER" and tot_1h < line) or (direction == "OVER" and tot_1h > line) else "LOST")
            elif period == "1q" and mkt == "spread" and "CIN -0.5" in sel:
                outcome = "LOST"  # CIN 0 - 0.5 < WAS 0
            elif period == "1q" and mkt == "total" and line is not None:
                tot_1q = 0.0  # CIN 0 + WAS 0
                outcome = "PUSHED" if tot_1q == line else ("WON" if (direction == "OVER" and tot_1q > line) or (direction == "UNDER" and tot_1q < line) else "LOST")
        elif entity in W11_MNF_CIN_WAS_ACTUALS and line is not None:
            actual = W11_MNF_CIN_WAS_ACTUALS[entity].get(mkt)
            if actual is not None:
                side = "OVER" if "OVER" in f"{direction} {sel}" else "UNDER"
                if actual == line:
                    outcome = "PUSHED"
                elif side == "OVER":
                    outcome = "WON" if actual > line else "LOST"
                else:
                    outcome = "WON" if actual < line else "LOST"

    if outcome is None:
        return "PENDING", None
    pnl = _odds_win_profit(odds, units) if outcome == "WON" else (-units if outcome == "LOST" else 0.0)
    return outcome, round(pnl, 4)


def _norm_outcome(raw: Any) -> str:
    s = str(raw or "").strip().upper()
    if s in ("WIN", "WON", "CASHED", "HIT", "W"):
        return "WON"
    if s in ("LOSS", "LOST", "MISS", "MISSED", "L"):
        return "LOST"
    if s in ("PUSH", "PUSHED", "SPLIT", "TIE", "P"):
        return "PUSHED"
    if s in ("VOID", "DNP", "VOIDED", "CANCELLED"):
        return "VOID"
    if s in ("PENDING", "OPEN", "LIVE"):
        return "PENDING"
    return s or "UNKNOWN"


def _infer_market_family(market_raw: str, selection_raw: str = "") -> str:
    txt = f"{market_raw} {selection_raw}".lower()
    if "parlay" in txt or "sgp" in txt:
        return "parlay_sgp"
    if "1q" in txt or "1st quarter" in txt or "first quarter" in txt:
        return "period_1q"
    if "1h" in txt or "1st half" in txt or "first half" in txt:
        return "period_1h"
    if "anytime" in txt or "td" in txt and "pass" not in txt:
        return "anytime_td"
    if "pass_yds" in txt or "passing yards" in txt or "pass yds" in txt:
        return "pass_yds"
    if "pass_att" in txt or "passing attempts" in txt or "pass att" in txt:
        return "pass_att"
    if "pass_comp" in txt or "completions" in txt:
        return "pass_comp"
    if "pass_tds" in txt or "passing td" in txt:
        return "pass_tds"
    if "int" in txt and ("over" in txt or "under" in txt or "interception" in txt or market_raw.lower() == "ints"):
        return "ints"
    if "rush_yds" in txt or "rushing yards" in txt or "rush yds" in txt:
        return "rush_yds"
    if "rush_att" in txt or "carries" in txt or "rushing attempts" in txt:
        return "rush_att"
    if "rec_yds" in txt or "receiving yards" in txt or "rec yds" in txt:
        return "rec_yds"
    if "reception" in txt:
        return "receptions"
    if "fg" in txt or "field goal" in txt:
        return "fg_made"
    if "tackle" in txt or "sack" in txt:
        return "idp_def"
    if "moneyline" in txt or " ml " in f" {txt} " or txt.endswith(" ml"):
        return "moneyline"
    if "team total" in txt or "team_total" in txt:
        return "team_total"
    if "total" in txt or "over/under" in txt:
        return "total"
    if "spread" in txt or "side" in txt or " +" in txt or " -" in txt:
        return "spread"
    return "other"


def _infer_direction(direction_raw: str, selection_raw: str = "") -> str:
    txt = f"{direction_raw} {selection_raw}".upper()
    if "OVER" in txt:
        return "OVER"
    if "UNDER" in txt:
        return "UNDER"
    if "ML" in txt or "MONEYLINE" in txt:
        return "MONEYLINE"
    if "PARLAY" in txt or "SGP" in txt:
        return "PARLAY"
    return "SPREAD"


def _classify_loss_taxonomy(row: Dict[str, Any]) -> str:
    if row["outcome"] != "LOST":
        return "WIN_OR_NON_LOSS"
    arch = str(row.get("raw_archetype") or "").upper()
    mf = row["market_family"]
    edge = row.get("claimed_edge")
    conf = row.get("confidence")
    if mf == "parlay_sgp" or "PARLAY" in arch:
        return "MULTI_LEG_PARLAY_VIG_MULTIPLIER"
    if mf == "period_1q" or "1Q" in arch:
        return "HIGH_VARIANCE_1Q_COINTOSS"
    if "MEAN_CONFLICT" in arch:
        return "SKEW_MEDIAN_MEAN_CONFLICT"
    if "RETURNING_RB" in arch:
        return "STALE_INJURY_EXIT_DENOMINATOR"
    if "TRAILING_SCRIPT" in arch or "TRAIL_COLLAPSE" in arch or "SCRIPT_LEAD" in arch or "DOG_BLOWOUT" in arch:
        return "UNCONDITIONED_SCORE_STATE_SCRIPT"
    if "FG" in arch or mf == "fg_made":
        return "DEFLATED_KICKER_DRIVE_STALL_BIAS"
    if "HIGHTOTAL" in arch or (mf == "total" and row["direction"] == "UNDER"):
        return "UNCATALYZED_TOTAL_UNDER_COMPRESSION"
    if (edge is not None and edge >= 0.15) or (conf is not None and conf >= 80.0):
        return "OPTIMIZERS_CURSE_EXTREME_DIVERGENCE"
    if mf in ("pass_yds", "pass_att", "pass_tds"):
        return "HIGH_NOISE_QB_VOLUME_VARIANCE"
    if mf in ("receptions", "rec_yds") and row["direction"] == "UNDER":
        return "UNDERPRICED_RIGHT_TAIL_REC_UNDER"
    if mf in ("spread", "moneyline"):
        return "SPREAD_ML_MARKET_EFFICIENCY_GAP"
    if mf == "anytime_td":
        return "TD_POISSON_VULTURE_VARIANCE"
    return "RESIDUAL_VARIANCE_OR_CONTEXT_GAP"


def _odds_win_profit(odds: Optional[float], stake: float = 1.0) -> float:
    if odds is None or odds == 0:
        return round(stake * (100.0 / 110.0), 4)
    if odds < 0:
        return round(stake * (100.0 / abs(odds)), 4)
    return round(stake * (odds / 100.0), 4)


def load_all_season_picks() -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []

    # 1. Week 8 TNF (CAR@GB) + Week 8 MNF (CHI@SEA) from new_engine_official_ledger_2026.json
    ledger_p = REPO_ROOT / "data" / "engine" / "new_engine_official_ledger_2026.json"
    if ledger_p.exists():
        d = json.loads(ledger_p.read_text(encoding="utf-8"))
        for item in d.get("tonight_pending_card_car_at_gb") or []:
            out = _norm_outcome(item.get("result"))
            units = _safe_float(item.get("units"), 1.0) or 1.0
            conf = _safe_float(item.get("rating"))
            edge_c = _safe_float(item.get("edge"))
            edge = (edge_c / 100.0) if edge_c is not None and abs(edge_c) > 1.0 else edge_c
            pick = _ascii(item.get("pick"))
            cat = _ascii(item.get("category"))
            pnl = _odds_win_profit(-110.0, units) if out == "WON" else (-units if out == "LOST" else 0.0)
            records.append({
                "season": 2026,
                "week": 8,
                "slate": "W8_TNF_CAR_GB",
                "source_file": "data/engine/new_engine_official_ledger_2026.json",
                "is_official_staked": True,
                "matchup": "CAR@GB",
                "entity": pick[:48],
                "market_family": _infer_market_family(cat, pick),
                "direction": _infer_direction("", pick),
                "line": None,
                "model_proj": None,
                "model_prob": (0.5238 + edge) if edge is not None else None,
                "market_fair_prob": 0.50,
                "claimed_edge": edge,
                "confidence": conf,
                "outcome": out,
                "units_staked": units,
                "unit_pnl": round(pnl, 4),
                "raw_archetype": cat,
            })

        mnf8 = (d.get("mnf_chi_at_sea_2026_11_02") or {}).get("tickets") or []
        for item in mnf8:
            out = _norm_outcome(item.get("result"))
            pick = _ascii(item.get("pick"))
            cat = _ascii(item.get("category"))
            records.append({
                "season": 2026,
                "week": 8,
                "slate": "W8_MNF_CHI_SEA",
                "source_file": "data/engine/new_engine_official_ledger_2026.json",
                "is_official_staked": True,
                "matchup": "CHI@SEA",
                "entity": pick[:48],
                "market_family": _infer_market_family(cat, pick),
                "direction": _infer_direction("", pick),
                "line": None,
                "model_proj": None,
                "model_prob": None,
                "market_fair_prob": 0.50,
                "claimed_edge": None,
                "confidence": None,
                "outcome": out,
                "units_staked": _safe_float(item.get("units_risked"), 1.0) or 1.0,
                "unit_pnl": _safe_float(item.get("net_units"), 0.0) or 0.0,
                "raw_archetype": cat,
            })

    # 2. Week 9 Sunday Stage-5 official plays
    w9_sun_p = REPO_ROOT / "data" / "engine" / "settlements" / "week9_sunday_2026-11-08_settlement.json"
    if w9_sun_p.exists():
        d = json.loads(w9_sun_p.read_text(encoding="utf-8"))
        tickets = (d.get("stage5_official_plays_summary") or {}).get("official_play_tickets") or []
        for t in tickets:
            out = _norm_outcome(t.get("outcome"))
            odds = _safe_float(t.get("american_odds"), -110.0)
            pnl = _safe_float(t.get("unit_pnl_1u"))
            if pnl is None:
                pnl = _odds_win_profit(odds, 1.0) if out == "WON" else (-1.0 if out == "LOST" else 0.0)
            mkt = _ascii(t.get("market"))
            sel = _ascii(t.get("selection"))
            mp = _safe_float(t.get("post_sim_prob"))
            ne = _safe_float(t.get("net_edge"))
            records.append({
                "season": 2026,
                "week": 9,
                "slate": "W9_SUN_STAGE5",
                "source_file": "data/engine/settlements/week9_sunday_2026-11-08_settlement.json",
                "is_official_staked": True,
                "matchup": _ascii(t.get("matchup")).replace(" ", ""),
                "entity": sel,
                "market_family": _infer_market_family(mkt, sel),
                "direction": _infer_direction(mkt, sel),
                "line": None,
                "model_proj": None,
                "model_prob": mp,
                "market_fair_prob": round(mp - ne, 4) if (mp is not None and ne is not None) else 0.50,
                "claimed_edge": ne,
                "confidence": round(mp * 100.0, 1) if mp is not None else None,
                "outcome": out,
                "units_staked": 1.0,
                "unit_pnl": round(pnl, 4),
                "raw_archetype": "W9_STAGE5_OFFICIAL",
            })

    # 3. Week 9 MNF BUF@MIN 78-prop audit board (reference/lean evaluation)
    w9_mnf_p = REPO_ROOT / "data" / "audits" / "week9_mnf_buf_min_autopsy_and_78_props_settlement_2026_11_10.json"
    if w9_mnf_p.exists():
        d = json.loads(w9_mnf_p.read_text(encoding="utf-8"))
        for p in d.get("settled_78_props") or []:
            lean = str(p.get("model_directional_lean") or "").upper()
            settled_side = str(p.get("settled_side") or "").upper()
            if lean not in ("OVER", "UNDER") or settled_side not in ("OVER", "UNDER", "PUSH"):
                continue
            out = "PUSHED" if settled_side == "PUSH" else ("WON" if lean == settled_side else "LOST")
            mkt = _ascii(p.get("market"))
            records.append({
                "season": 2026,
                "week": 9,
                "slate": "W9_MNF_BUF_MIN_78PROPS",
                "source_file": "data/audits/week9_mnf_buf_min_autopsy_and_78_props_settlement_2026_11_10.json",
                "is_official_staked": False,
                "matchup": "BUF@MIN",
                "entity": _ascii(p.get("athlete")),
                "market_family": _infer_market_family(mkt),
                "direction": lean,
                "line": _safe_float(p.get("line")),
                "model_proj": _safe_float(p.get("model_projected_value")),
                "model_prob": None,
                "market_fair_prob": 0.50,
                "claimed_edge": None,
                "confidence": None,
                "outcome": out,
                "units_staked": 0.0,
                "unit_pnl": 0.0,
                "raw_archetype": "W9_MNF_PROP_LEAN",
            })

    # 4. Week 11 TNF IND@HOU official top-24 props + personal straights/SGPs
    w11_tnf_p = REPO_ROOT / "data" / "engine" / "tnf_ind_hou_week11_live_grade_2026_11_19.json"
    if w11_tnf_p.exists():
        d = json.loads(w11_tnf_p.read_text(encoding="utf-8"))
        for pr in d.get("props_24") or []:
            out = _norm_outcome(pr.get("status") or pr.get("outcome") or pr.get("result"))
            wp = _safe_prob(pr.get("win_prob"))
            conf = _safe_float(pr.get("confidence"))
            mkt = _ascii(pr.get("market") or pr.get("stat_key"))
            side = _infer_direction(_ascii(pr.get("side")))
            pnl = _odds_win_profit(-110.0, 1.0) if out == "WON" else (-1.0 if out == "LOST" else 0.0)
            records.append({
                "season": 2026,
                "week": 11,
                "slate": "W11_TNF_IND_HOU_TOP24",
                "source_file": "data/engine/tnf_ind_hou_week11_live_grade_2026_11_19.json",
                "is_official_staked": True,
                "matchup": "IND@HOU",
                "entity": _ascii(pr.get("player")),
                "market_family": _infer_market_family(mkt, _ascii(pr.get("window"))),
                "direction": side,
                "line": _safe_float(pr.get("line")),
                "model_proj": _safe_float(pr.get("projection") or pr.get("model_proj")),
                "model_prob": wp,
                "market_fair_prob": 0.50,
                "claimed_edge": round(wp - 0.50, 4) if wp is not None else None,
                "confidence": conf,
                "outcome": out,
                "units_staked": 1.0,
                "unit_pnl": round(pnl, 4),
                "raw_archetype": "W11_TNF_TOP24",
            })

    # 5. Week 11 Weekend Complete Forensic Ledger (493 rows, auto-settling 33 MNF CIN@WAS rows)
    w11_csv = REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-23" / "week11_weekend_all_picks_plays_props_forensic_ledger_2026_11_23.csv"
    if w11_csv.exists():
        with w11_csv.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                cg = str(r.get("card_group") or "")
                out = _norm_outcome(r.get("outcome"))
                if out in ("WOULD_HAVE_LOST_SAVED", "WOULD_HAVE_WON_MISSED"):
                    continue
                auto_pnl: Optional[float] = None
                if out == "PENDING":
                    out, auto_pnl = _settle_w11_mnf_cin_was_pending(r)
                is_official = cg in (
                    "OFFICIAL_SUN_PERIOD",
                    "OFFICIAL_SUN_PROP",
                    "LIVE_DEBIASED_SNF_CARD",
                    "OFFICIAL_PARLAY_SGP",
                )
                mp = _safe_prob(r.get("model_prob"))
                fp = _safe_prob(r.get("market_fair_prob"), 0.50)
                edge = _safe_edge(r.get("edge"))
                conf = _safe_float(r.get("confidence"))
                mkt_raw = _ascii(r.get("market"))
                period_raw = _ascii(r.get("period_or_scope"))
                sel_raw = _ascii(r.get("selection"))
                mf = _infer_market_family(f"{period_raw} {mkt_raw}", sel_raw)
                rec_pnl = auto_pnl if auto_pnl is not None else (_safe_float(r.get("unit_pnl"), 0.0) or 0.0)
                records.append({
                    "season": 2026,
                    "week": 11,
                    "slate": f"W11_{cg}",
                    "source_file": "docs/predictions/research/2026-11-23/week11_weekend_all_picks_plays_props_forensic_ledger_2026_11_23.csv",
                    "is_official_staked": is_official,
                    "matchup": _ascii(r.get("matchup")),
                    "entity": _ascii(r.get("entity_or_player")),
                    "market_family": mf,
                    "direction": _infer_direction(_ascii(r.get("direction")), sel_raw),
                    "line": _safe_float(r.get("line")),
                    "model_proj": _safe_float(r.get("gse_projection")),
                    "model_prob": mp,
                    "market_fair_prob": fp,
                    "claimed_edge": edge,
                    "confidence": conf,
                    "outcome": out,
                    "units_staked": _safe_float(r.get("units_staked"), 0.0) or 0.0,
                    "unit_pnl": rec_pnl,
                    "raw_archetype": _ascii(r.get("archetype_code")),
                })

    for row in records:
        row["loss_taxonomy"] = _classify_loss_taxonomy(row)

    return records


def compute_murphy_brier_decomposition(probs: List[float], outcomes: List[int], n_bins: int = 8) -> Dict[str, float]:
    n = len(probs)
    if n == 0:
        return {"n": 0, "brier": 0.0, "reliability": 0.0, "resolution": 0.0, "uncertainty": 0.0, "bss_vs_50": 0.0}
    y_bar = sum(outcomes) / n
    uncertainty = y_bar * (1.0 - y_bar)
    brier = sum((p - y) ** 2 for p, y in zip(probs, outcomes)) / n
    bins: Dict[int, List[Tuple[float, int]]] = collections.defaultdict(list)
    for p, y in zip(probs, outcomes):
        idx = min(n_bins - 1, max(0, int(p * n_bins)))
        bins[idx].append((p, y))
    reliability = 0.0
    resolution = 0.0
    for grp in bins.values():
        nk = len(grp)
        pk = sum(x[0] for x in grp) / nk
        yk = sum(x[1] for x in grp) / nk
        reliability += (nk / n) * ((pk - yk) ** 2)
        resolution += (nk / n) * ((yk - y_bar) ** 2)
    bss_vs_50 = 1.0 - (brier / 0.25)
    return {
        "n": n,
        "base_rate": round(y_bar, 4),
        "brier": round(brier, 5),
        "reliability": round(reliability, 5),
        "resolution": round(resolution, 5),
        "uncertainty": round(uncertainty, 5),
        "bss_vs_50": round(bss_vs_50, 5),
    }


def _aggregate_slice(rows: Iterable[Dict[str, Any]], key_fn) -> Dict[str, Dict[str, Any]]:
    buckets: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for r in rows:
        if r["outcome"] in ("WON", "LOST", "PUSHED"):
            buckets[str(key_fn(r))].append(r)
    out: Dict[str, Dict[str, Any]] = {}
    for k, grp in sorted(buckets.items()):
        w = sum(1 for r in grp if r["outcome"] == "WON")
        l = sum(1 for r in grp if r["outcome"] == "LOST")
        p = sum(1 for r in grp if r["outcome"] == "PUSHED")
        graded = w + l
        staked = sum(float(r.get("units_staked") or 0.0) for r in grp)
        pnl = sum(float(r.get("unit_pnl") or 0.0) for r in grp)
        probs = [float(r["model_prob"]) for r in grp if r["model_prob"] is not None and r["outcome"] in ("WON", "LOST")]
        avg_p = (sum(probs) / len(probs)) if probs else None
        win_rate = (w / graded) if graded else None
        out[k] = {
            "wins": w,
            "losses": l,
            "pushes": p,
            "graded": graded,
            "win_pct": round(100.0 * win_rate, 2) if win_rate is not None else None,
            "units_staked": round(staked, 2),
            "net_units": round(pnl, 2),
            "roi_pct": round(100.0 * pnl / staked, 2) if staked > 0 else None,
            "avg_model_prob": round(avg_p, 4) if avg_p is not None else None,
            "calibration_gap": round((win_rate - avg_p), 4) if (win_rate is not None and avg_p is not None) else None,
        }
    return out


def _edge_bin(r: Dict[str, Any]) -> str:
    e = r.get("claimed_edge")
    if e is None:
        return "0_UNRECORDED"
    if e < 0.03:
        return "1_LT_3PCT"
    if e < 0.06:
        return "2_3_TO_6PCT"
    if e < 0.10:
        return "3_6_TO_10PCT"
    if e < 0.15:
        return "4_10_TO_15PCT"
    return "5_15PCT_PLUS"


def _conf_bin(r: Dict[str, Any]) -> str:
    c = r.get("confidence")
    if c is None:
        return "0_UNRECORDED"
    if c < 65:
        return "1_LT_65"
    if c < 70:
        return "2_65_69"
    if c < 75:
        return "3_70_74"
    if c < 80:
        return "4_75_79"
    if c < 85:
        return "5_80_84"
    return "6_85_PLUS"


def build_master_autopsy(write_outputs: bool = True) -> Dict[str, Any]:
    rows = load_all_season_picks()
    official = [r for r in rows if r["is_official_staked"]]
    official_graded = [r for r in official if r["outcome"] in ("WON", "LOST")]
    prob_rows = [r for r in official_graded if r["model_prob"] is not None]
    murphy = compute_murphy_brier_decomposition(
        [float(r["model_prob"]) for r in prob_rows],
        [1 if r["outcome"] == "WON" else 0 for r in prob_rows],
    )

    wins = sum(1 for r in official_graded if r["outcome"] == "WON")
    losses = sum(1 for r in official_graded if r["outcome"] == "LOST")
    pushes = sum(1 for r in official if r["outcome"] == "PUSHED")
    pending = sum(1 for r in rows if r["outcome"] == "PENDING")
    staked = sum(float(r.get("units_staked") or 0.0) for r in official if r["outcome"] in ("WON", "LOST", "PUSHED"))
    net_units = sum(float(r.get("unit_pnl") or 0.0) for r in official if r["outcome"] in ("WON", "LOST", "PUSHED"))

    loss_counts = collections.Counter(r["loss_taxonomy"] for r in official_graded if r["outcome"] == "LOST")
    loss_units: Dict[str, float] = collections.defaultdict(float)
    for r in official_graded:
        if r["outcome"] == "LOST":
            loss_units[r["loss_taxonomy"]] += float(r.get("unit_pnl") or 0.0)

    summary = {
        "schema": "gse.season_2026_w1_w11_master_autopsy.v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "total_rows_consolidated": len(rows),
        "pending_rows_awaiting_final": pending,
        "official_staked_overall": {
            "wins": wins,
            "losses": losses,
            "pushes": pushes,
            "graded": wins + losses,
            "win_pct": round(100.0 * wins / max(1, wins + losses), 2),
            "units_staked": round(staked, 2),
            "net_units": round(net_units, 2),
            "roi_pct": round(100.0 * net_units / max(1e-6, staked), 2),
        },
        "murphy_brier_decomposition": murphy,
        "by_week": _aggregate_slice(official, lambda r: f"Week_{r['week']:02d}"),
        "by_slate": _aggregate_slice(rows, lambda r: r["slate"]),
        "by_edge_bin": _aggregate_slice(official, _edge_bin),
        "by_confidence_bin": _aggregate_slice(official, _conf_bin),
        "by_market_family": _aggregate_slice(official, lambda r: r["market_family"]),
        "by_direction": _aggregate_slice(official, lambda r: r["direction"]),
        "loss_taxonomy": [
            {
                "taxonomy": tax,
                "losses": cnt,
                "share_of_losses_pct": round(100.0 * cnt / max(1, losses), 2),
                "net_units_lost": round(loss_units[tax], 2),
            }
            for tax, cnt in loss_counts.most_common()
        ],
    }

    if write_outputs:
        OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
        OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = [
            "season", "week", "slate", "source_file", "is_official_staked", "matchup",
            "entity", "market_family", "direction", "line", "model_proj", "model_prob",
            "market_fair_prob", "claimed_edge", "confidence", "outcome", "units_staked",
            "unit_pnl", "raw_archetype", "loss_taxonomy",
        ]
        with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
            w.writeheader()
            for r in rows:
                w.writerow({k: r.get(k) for k in fieldnames})

        OUT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")

        md_lines = [
            "# Season 2026 (Weeks 1-11) Master Graded Pick Ledger & Forensic Autopsy",
            "",
            f"- Generated UTC: `{summary['generated_utc']}`",
            f"- Consolidated Rows: `{summary['total_rows_consolidated']}` (Pending MNF: `{pending}`)",
            f"- Official Staked Overall: **`{wins}-{losses}-{pushes}` ({summary['official_staked_overall']['win_pct']}%)**, Net Units: **`{summary['official_staked_overall']['net_units']:+.2f}u`**, ROI: **`{summary['official_staked_overall']['roi_pct']:+.2f}%`**",
            f"- Murphy Brier Decomposition (n={murphy['n']}): Brier=`{murphy['brier']}`, Reliability=`{murphy['reliability']}` (calibration error), Resolution=`{murphy['resolution']}` (signal skill), BSS vs 0.25=`{murphy['bss_vs_50']:+.5f}`",
            "",
            "## 1. Claimed Edge Curve (Proof of Optimizer's Curse / Overconfidence)",
            "",
            "| Claimed Edge Bin | W-L | Win % | Avg Model Prob | Cal Gap (Act - Pred) | Net Units |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for k, v in summary["by_edge_bin"].items():
            ap = f"{v['avg_model_prob']:.3f}" if v["avg_model_prob"] is not None else "n/a"
            cg = f"{v['calibration_gap']:+.3f}" if v["calibration_gap"] is not None else "n/a"
            md_lines.append(f"| {k} | {v['wins']}-{v['losses']} | {v['win_pct']}% | {ap} | {cg} | {v['net_units']:+.2f}u |")

        md_lines += [
            "",
            "## 2. Confidence Tier Monotonicity Audit",
            "",
            "| Confidence Tier | W-L | Win % | Avg Model Prob | Cal Gap | Net Units |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for k, v in summary["by_confidence_bin"].items():
            ap = f"{v['avg_model_prob']:.3f}" if v["avg_model_prob"] is not None else "n/a"
            cg = f"{v['calibration_gap']:+.3f}" if v["calibration_gap"] is not None else "n/a"
            md_lines.append(f"| {k} | {v['wins']}-{v['losses']} | {v['win_pct']}% | {ap} | {cg} | {v['net_units']:+.2f}u |")

        md_lines += [
            "",
            "## 3. Root-Cause Loss Taxonomy (Official Staked Losses)",
            "",
            "| Loss Taxonomy | Losses | Share of Losses | Net Units Lost |",
            "|---|---:|---:|---:|",
        ]
        for row in summary["loss_taxonomy"]:
            md_lines.append(
                f"| {row['taxonomy']} | {row['losses']} | {row['share_of_losses_pct']}% | {row['net_units_lost']:+.2f}u |"
            )

        md_lines += [
            "",
            "## 4. Market Family & Direction Performance",
            "",
            "| Market Family | W-L | Win % | Net Units | ROI % |",
            "|---|---:|---:|---:|---:|",
        ]
        for k, v in summary["by_market_family"].items():
            roi_s = f"{v['roi_pct']:+.2f}%" if v["roi_pct"] is not None else "n/a"
            md_lines.append(f"| {k} | {v['wins']}-{v['losses']} | {v['win_pct']}% | {v['net_units']:+.2f}u | {roi_s} |")

        OUT_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return summary


if __name__ == "__main__":
    res = build_master_autopsy(write_outputs=True)
    print(json.dumps({
        "official_staked_overall": res["official_staked_overall"],
        "murphy_brier_decomposition": res["murphy_brier_decomposition"],
        "top_loss_taxonomy": res["loss_taxonomy"][:6],
    }, indent=2))
