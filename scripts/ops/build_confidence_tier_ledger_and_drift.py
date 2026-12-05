#!/usr/bin/env python3
"""Consolidate settled cohorts, fit stratified Confidence-Tier Lock & Drift Ledger.

Consolidates strictly read-only inputs:
  - apps/web/__tests__/calibration-audit/evidence/prod-settled-sample-full.csv
  - docs/predictions/research/2026-11-23/season_2026_w1_w11_master_graded_ledger.csv
  - data/engine/settlements/week9_sunday_2026-11-08_settlement.json
  - data/engine/tnf_ind_hou_week11_live_grade_2026_11_19.json
  - data/engine/settlements/week11_mnf_cin_was_2026-11-23_settlement.json
  - data/engine/week12_gb_lar_settlement_and_forensic_autopsy_2026_11_25.json
  - data/engine/week12_{chi_det,den_pit,kc_buf,phi_dal}_postgame_settlement_*.json
  - data/engine/settlements/week13_tnf_kc_lar_2026-12-03_settlement.json
  - data/calibration/overnight_pin_snaps.db (table pin_settled)
  - apps/web/lib/ledger/verified-ledger.json (read-only discrepancy audit)

Writes:
  - data/calibration/confidence_tier_calibration_ledger.json
  - docs/engine/research/2026-12-05/CONFIDENCE-TIER-EMPIRICAL-AUDIT-AND-LOCK-2026-12-05.md
  - brain/feeds/2026-12-05/confidence_tier_empirical_calibration_2026_12_05.jsonl
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import json
import logging
import math
from pathlib import Path
import sqlite3
import sys
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.calibration.confidence_tier_lock_engine import (  # noqa: E402
    CANONICAL_MARKET_FAMILIES,
    fit_stratified_confidence_lock_model,
    normalize_market_family,
)

logger = logging.getLogger(__name__)

DEFAULT_OUT_LEDGER = REPO_ROOT / "data" / "calibration" / "confidence_tier_calibration_ledger.json"
DEFAULT_OUT_REPORT = (
    REPO_ROOT
    / "docs"
    / "engine"
    / "research"
    / "2026-12-05"
    / "CONFIDENCE-TIER-EMPIRICAL-AUDIT-AND-LOCK-2026-12-05.md"
)
DEFAULT_OUT_FEED = (
    REPO_ROOT
    / "brain"
    / "feeds"
    / "2026-12-05"
    / "confidence_tier_empirical_calibration_2026_12_05.jsonl"
)


def _parse_prob_or_conf(prob_val: Any, conf_val: Any = None) -> float | None:
    for candidate in (prob_val, conf_val):
        if candidate is None or isinstance(candidate, bool):
            continue
        s = str(candidate).strip()
        if not s:
            continue
        if "/" in s:
            s = s.split("/", 1)[0].strip()
        try:
            v = float(s)
        except ValueError:
            continue
        if not math.isfinite(v):
            continue
        if v > 1.0:
            v = v / 100.0
        if 0.0 <= v <= 1.0:
            return min(1.0 - 1e-4, max(1e-4, float(v)))
    return None


def _parse_outcome_flag(raw_outcome: Any) -> str:
    s = str(raw_outcome or "").strip().upper()
    if s in ("1", "WIN", "WON", "TRUE", "HIT"):
        return "WIN"
    if s in ("0", "LOSS", "LOST", "FALSE", "MISS"):
        return "LOSS"
    if s in ("PUSH", "PUSHED", "TIE"):
        return "PUSH"
    if s in ("VOID", "VOIDED", "CANCELLED"):
        return "VOID"
    return "OTHER"


def _summarize_cohort_counts(records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    wins = sum(1 for r in records if r.get("outcome_norm") == "WIN")
    losses = sum(1 for r in records if r.get("outcome_norm") == "LOSS")
    pushes = sum(1 for r in records if r.get("outcome_norm") == "PUSH")
    voids = sum(1 for r in records if r.get("outcome_norm") == "VOID")
    other = len(records) - wins - losses - pushes - voids
    decided = wins + losses
    with_prob = sum(1 for r in records if r.get("outcome_norm") in ("WIN", "LOSS") and r.get("p") is not None)
    return {
        "total_rows": len(records),
        "decided": decided,
        "wins": wins,
        "losses": losses,
        "pushes": pushes,
        "voids": voids,
        "other": other,
        "wlp_str": f"{wins}-{losses}-{pushes}",
        "decided_with_prob": with_prob,
        "decided_missing_prob": decided - with_prob,
    }


def load_prod_settled_cohort(repo_root: Path) -> list[dict[str, Any]]:
    csv_path = repo_root / "apps" / "web" / "__tests__" / "calibration-audit" / "evidence" / "prod-settled-sample-full.csv"
    if not csv_path.is_file():
        logger.warning("Missing prod-settled CSV: %s", csv_path)
        return []
    out: list[dict[str, Any]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            p_val = _parse_prob_or_conf(row.get("p"))
            y_raw = str(row.get("y") or "").strip()
            outcome_norm = "WIN" if y_raw == "1" else ("LOSS" if y_raw == "0" else "OTHER")
            out.append({
                "cohort": "prod_settled",
                "record_id": str(row.get("id") or ""),
                "market_family": normalize_market_family(row.get("pick_type")),
                "p": p_val,
                "y": 1 if outcome_norm == "WIN" else (0 if outcome_norm == "LOSS" else None),
                "outcome_norm": outcome_norm,
                "in_play": str(row.get("in_play") or "").strip().lower() == "t",
                "model_version": str(row.get("model_version") or ""),
                "source_file": "apps/web/__tests__/calibration-audit/evidence/prod-settled-sample-full.csv",
            })
    return out


def load_season_w1_w11_master_cohort(repo_root: Path) -> list[dict[str, Any]]:
    csv_path = (
        repo_root
        / "docs"
        / "predictions"
        / "research"
        / "2026-11-23"
        / "season_2026_w1_w11_master_graded_ledger.csv"
    )
    if not csv_path.is_file():
        logger.warning("Missing season W1-W11 master CSV: %s", csv_path)
        return []
    out: list[dict[str, Any]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        for idx, row in enumerate(csv.DictReader(fh)):
            outcome_norm = _parse_outcome_flag(row.get("outcome"))
            p_val = _parse_prob_or_conf(row.get("model_prob"), row.get("confidence"))
            fam = normalize_market_family(row.get("market_family"))
            out.append({
                "cohort": "season_w1_w11_master",
                "record_id": f"w1_w11_{idx}",
                "week": str(row.get("week") or ""),
                "slate": str(row.get("slate") or ""),
                "matchup": str(row.get("matchup") or ""),
                "entity": str(row.get("entity") or ""),
                "market_family": fam,
                "p": p_val,
                "y": 1 if outcome_norm == "WIN" else (0 if outcome_norm == "LOSS" else None),
                "outcome_norm": outcome_norm,
                "source_file": str(row.get("source_file") or csv_path.name),
            })
    return out


def load_w9_w13_tickets_cohort(repo_root: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []

    # 1. Week 9 Sunday settlement
    w9_p = repo_root / "data" / "engine" / "settlements" / "week9_sunday_2026-11-08_settlement.json"
    if w9_p.is_file():
        doc = json.loads(w9_p.read_text(encoding="utf-8"))
        for idx, tk in enumerate((doc.get("stage5_official_plays_summary") or {}).get("official_play_tickets") or []):
            outcome_norm = _parse_outcome_flag(tk.get("outcome"))
            p_val = _parse_prob_or_conf(tk.get("post_sim_prob"), tk.get("confidence"))
            records.append({
                "cohort": "w9_w13_tickets",
                "sub_source": "week9_sunday_2026-11-08_settlement.json",
                "record_id": f"w9_{idx}",
                "week": "9",
                "matchup": str(tk.get("matchup") or "").replace(" ", ""),
                "selection": str(tk.get("selection") or ""),
                "market_family": normalize_market_family(tk.get("market")),
                "p": p_val,
                "y": 1 if outcome_norm == "WIN" else (0 if outcome_norm == "LOSS" else None),
                "outcome_norm": outcome_norm,
            })

    # 2. Week 11 TNF IND@HOU 24 props
    w11_tnf_p = repo_root / "data" / "engine" / "tnf_ind_hou_week11_live_grade_2026_11_19.json"
    if w11_tnf_p.is_file():
        doc = json.loads(w11_tnf_p.read_text(encoding="utf-8"))
        for pr in doc.get("props_24") or []:
            outcome_norm = _parse_outcome_flag(pr.get("status"))
            p_val = _parse_prob_or_conf(pr.get("win_prob"), pr.get("confidence"))
            records.append({
                "cohort": "w9_w13_tickets",
                "sub_source": "tnf_ind_hou_week11_live_grade_2026_11_19.json",
                "record_id": f"w11_tnf_{pr.get('rank')}",
                "week": "11",
                "matchup": "IND@HOU",
                "selection": f"{pr.get('player')} {pr.get('side')} {pr.get('line')} {pr.get('market')}",
                "market_family": "PROP",
                "p": p_val,
                "y": 1 if outcome_norm == "WIN" else (0 if outcome_norm == "LOSS" else None),
                "outcome_norm": outcome_norm,
            })

    # 3. Week 11 MNF CIN@WAS settlement
    w11_mnf_p = repo_root / "data" / "engine" / "settlements" / "week11_mnf_cin_was_2026-11-23_settlement.json"
    if w11_mnf_p.is_file():
        doc = json.loads(w11_mnf_p.read_text(encoding="utf-8"))
        for tk in doc.get("official_play_tickets") or []:
            outcome_norm = _parse_outcome_flag(tk.get("outcome"))
            p_val = _parse_prob_or_conf(tk.get("p_mean"), tk.get("confidence"))
            records.append({
                "cohort": "w9_w13_tickets",
                "sub_source": "week11_mnf_cin_was_2026-11-23_settlement.json",
                "record_id": str(tk.get("pickId") or ""),
                "week": "11",
                "matchup": "CIN@WAS",
                "selection": str(tk.get("selection") or ""),
                "market_family": normalize_market_family(tk.get("market")),
                "p": p_val,
                "y": 1 if outcome_norm == "WIN" else (0 if outcome_norm == "LOSS" else None),
                "outcome_norm": outcome_norm,
            })

    # 4. Week 12 GB@LAR forensic settlement
    w12_gb_p = repo_root / "data" / "engine" / "week12_gb_lar_settlement_and_forensic_autopsy_2026_11_25.json"
    if w12_gb_p.is_file():
        doc = json.loads(w12_gb_p.read_text(encoding="utf-8"))
        for tk in doc.get("graded_singles") or []:
            outcome_norm = _parse_outcome_flag(tk.get("outcome"))
            p_val = _parse_prob_or_conf(tk.get("p_mean"), tk.get("confidence"))
            records.append({
                "cohort": "w9_w13_tickets",
                "sub_source": w12_gb_p.name,
                "record_id": str(tk.get("pick_id") or ""),
                "week": "12",
                "matchup": "GB@LAR",
                "selection": str(tk.get("selection") or ""),
                "market_family": normalize_market_family(tk.get("stat_key") or "PROP"),
                "p": p_val,
                "y": 1 if outcome_norm == "WIN" else (0 if outcome_norm == "LOSS" else None),
                "outcome_norm": outcome_norm,
            })

    # 5. Week 12 postgame settlements (CHI@DET, DEN@PIT, KC@BUF, PHI@DAL)
    for w12_p in sorted((repo_root / "data" / "engine").glob("week12_*_postgame_settlement_*.json")):
        doc = json.loads(w12_p.read_text(encoding="utf-8"))
        matchup = str(doc.get("matchup") or "").replace(" ", "")
        gs = doc.get("graded_surfaces") or {}
        for surface_key in ("merkle_sniper_card", "official_tracked_singles"):
            for tk in (gs.get(surface_key) or {}).get("plays") or []:
                outcome_norm = _parse_outcome_flag(tk.get("status"))
                p_val = _parse_prob_or_conf(tk.get("p_mean"), tk.get("confidence"))
                records.append({
                    "cohort": "w9_w13_tickets",
                    "sub_source": w12_p.name,
                    "record_id": str(tk.get("pick_id") or ""),
                    "week": "12",
                    "matchup": matchup,
                    "selection": str(tk.get("selection") or ""),
                    "market_family": normalize_market_family(tk.get("market")),
                    "p": p_val,
                    "y": 1 if outcome_norm == "WIN" else (0 if outcome_norm == "LOSS" else None),
                    "outcome_norm": outcome_norm,
                })

    # 6. Week 13 TNF KC@LAR settlement (official Sniper-5 + box-verifiable sheet plays)
    w13_p = repo_root / "data" / "engine" / "settlements" / "week13_tnf_kc_lar_2026-12-03_settlement.json"
    if w13_p.is_file():
        doc = json.loads(w13_p.read_text(encoding="utf-8"))
        for tk in doc.get("official_play_tickets") or []:
            outcome_norm = _parse_outcome_flag(tk.get("outcome"))
            p_val = _parse_prob_or_conf(tk.get("p_mean"), tk.get("confidence"))
            records.append({
                "cohort": "w9_w13_tickets",
                "sub_source": w13_p.name,
                "record_id": str(tk.get("pickId") or ""),
                "week": "13",
                "matchup": "KC@LAR",
                "selection": str(tk.get("selection") or ""),
                "market_family": normalize_market_family(tk.get("market_family") or tk.get("market")),
                "p": p_val,
                "y": 1 if outcome_norm == "WIN" else (0 if outcome_norm == "LOSS" else None),
                "outcome_norm": outcome_norm,
            })
        for tk in doc.get("box_verifiable_sheet_plays") or []:
            outcome_norm = _parse_outcome_flag(tk.get("outcome"))
            if outcome_norm not in ("WIN", "LOSS", "PUSH"):
                continue
            p_val = _parse_prob_or_conf(tk.get("p_mean"), tk.get("confidence"))
            records.append({
                "cohort": "w9_w13_tickets",
                "sub_source": f"{w13_p.name}:sheet",
                "record_id": str(tk.get("sheet_id") or ""),
                "week": "13",
                "matchup": "KC@LAR",
                "selection": str(tk.get("selection") or ""),
                "market_family": normalize_market_family(tk.get("market_family") or tk.get("market")),
                "p": p_val,
                "y": 1 if outcome_norm == "WIN" else (0 if outcome_norm == "LOSS" else None),
                "outcome_norm": outcome_norm,
            })

    return records


def load_pin_settled_benchmark(repo_root: Path) -> dict[str, Any]:
    db_path = repo_root / "data" / "calibration" / "overnight_pin_snaps.db"
    if not db_path.is_file():
        return {"available": False, "reason": "db_missing", "records": []}
    records: list[dict[str, Any]] = []
    try:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        con = sqlite3.connect(str(db_path))
    try:
        cols_info = con.execute("PRAGMA table_info(pin_settled)").fetchall()
        col_names = {str(c[1]).lower() for c in cols_info}
        if not col_names or "fair" not in col_names or "over_won" not in col_names:
            return {
                "available": False,
                "reason": f"unexpected_schema:{sorted(col_names)}",
                "records": [],
            }
        has_stat = "stat" in col_names
        query = (
            "SELECT fair, over_won, stat FROM pin_settled WHERE fair IS NOT NULL AND over_won IS NOT NULL"
            if has_stat
            else "SELECT fair, over_won FROM pin_settled WHERE fair IS NOT NULL AND over_won IS NOT NULL"
        )
        for idx, row in enumerate(con.execute(query).fetchall()):
            fair_f = float(row[0])
            over_won_i = int(row[1])
            if not math.isfinite(fair_f) or not (0.0 < fair_f < 1.0):
                continue
            # Orient to favored side [0.50, 1.0) so bucket table measures confidence accuracy
            if fair_f >= 0.5:
                p_side = fair_f
                y_side = 1 if over_won_i == 1 else 0
            else:
                p_side = 1.0 - fair_f
                y_side = 1 if over_won_i == 0 else 0
            stat_s = str(row[2]) if has_stat else "PROP"
            records.append({
                "cohort": "pin_settled_benchmark",
                "record_id": f"pin_{idx}",
                "market_family": normalize_market_family(stat_s),
                "p": p_side,
                "y": y_side,
                "outcome_norm": "WIN" if y_side == 1 else "LOSS",
            })
    except sqlite3.Error as exc:
        logger.warning("SQLite error reading pin_settled: %s", exc)
        return {"available": False, "reason": str(exc), "records": []}
    finally:
        con.close()

    return {"available": True, "reason": "ok", "records": records}


def audit_verified_ledger_discrepancy(repo_root: Path) -> dict[str, Any]:
    vl_path = repo_root / "apps" / "web" / "lib" / "ledger" / "verified-ledger.json"
    if not vl_path.is_file():
        return {"available": False, "reason": "missing_verified_ledger"}
    try:
        doc = json.loads(vl_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"available": False, "reason": f"parse_error:{exc}"}

    official = doc.get("official") or {}
    wlp = official.get("wlp") or {}
    settled = int(wlp.get("settled") or 0)
    buckets = official.get("confidenceBuckets") or []
    buckets_sum = sum(int(b.get("count") or 0) for b in buckets if isinstance(b, dict))
    covered_picks = int((official.get("units") or {}).get("coveredPicks") or 0)
    gate = official.get("gate") or {}
    clv_backed = int(gate.get("clvBackedSettled") or 0)

    mismatch = (buckets_sum != settled) or (covered_picks != settled)
    return {
        "available": True,
        "read_only_audit": True,
        "path": "apps/web/lib/ledger/verified-ledger.json",
        "official_wlp": wlp,
        "official_settled": settled,
        "confidence_buckets_sum": buckets_sum,
        "units_covered_picks": covered_picks,
        "clv_backed_settled": clv_backed,
        "bucket_sum_mismatch": bool(mismatch),
        "buckets": buckets,
        "note": (
            f"Discrepancy detected: official.confidenceBuckets sum={buckets_sum} and "
            f"official.units.coveredPicks={covered_picks} != official.wlp.settled={settled}."
            if mismatch
            else "official.confidenceBuckets sum matches official.wlp.settled."
        ),
    }


def _dedupe_combined_gse_records(
    prod_rows: Sequence[Mapping[str, Any]],
    master_rows: Sequence[Mapping[str, Any]],
    w9_w13_rows: Sequence[Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Combine GSE cohorts while excluding W9 Sunday & W11 TNF duplicates already in master CSV."""
    master_sources_present = {str(r.get("source_file") or "") for r in master_rows}
    skip_sub_sources: set[str] = set()
    if any("week9_sunday_2026-11-08_settlement.json" in s for s in master_sources_present):
        skip_sub_sources.add("week9_sunday_2026-11-08_settlement.json")
    if any("tnf_ind_hou_week11_live_grade_2026_11_19.json" in s for s in master_sources_present):
        skip_sub_sources.add("tnf_ind_hou_week11_live_grade_2026_11_19.json")

    combined: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    skipped_dupes = 0

    for row in prod_rows:
        if row.get("outcome_norm") not in ("WIN", "LOSS") or row.get("p") is None:
            continue
        rid = f"prod:{row.get('record_id')}"
        if rid in seen_ids:
            skipped_dupes += 1
            continue
        seen_ids.add(rid)
        combined.append(dict(row))

    for row in master_rows:
        if row.get("outcome_norm") not in ("WIN", "LOSS") or row.get("p") is None:
            continue
        combined.append(dict(row))

    for row in w9_w13_rows:
        if row.get("outcome_norm") not in ("WIN", "LOSS") or row.get("p") is None:
            continue
        if str(row.get("sub_source") or "") in skip_sub_sources:
            skipped_dupes += 1
            continue
        combined.append(dict(row))

    return combined, {
        "combined_decided_with_prob": len(combined),
        "overlap_duplicates_excluded": skipped_dupes,
        "overlap_sources_excluded_from_w9_w13": sorted(skip_sub_sources),
    }


def _render_markdown_report(ledger: Mapping[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Empirical Confidence-Tier Audit and Drift Lock Ledger (2026-12-05)")
    lines.append("")
    lines.append(f"- **Generated UTC:** `{ledger['generated_at_utc']}`")
    lines.append(f"- **Schema:** `{ledger['schema']}`")
    lines.append("- **Primary Calibration Artifact:** `data/calibration/confidence_tier_calibration_ledger.json`")
    lines.append("")
    lines.append("## 1. Cohort Coverage Summary")
    lines.append("")
    lines.append("| Cohort | Total Rows | Decided | W-L-P | Decided w/ Prob | Missing Prob |")
    lines.append("|---|---:|---:|---|---:|---:|")
    for cname, cdata in (ledger.get("cohorts") or {}).items():
        cnt = cdata.get("counts") or {}
        lines.append(
            f"| `{cname}` | {cnt.get('total_rows', 0)} | {cnt.get('decided', 0)} | "
            f"{cnt.get('wlp_str', '0-0-0')} | {cnt.get('decided_with_prob', 0)} | "
            f"{cnt.get('decided_missing_prob', 0)} |"
        )
    lines.append("")
    ded = ledger.get("deduplication") or {}
    lines.append(
        f"- **Combined GSE Calibration Corpus (`combined_gse_decided`):** "
        f"`{ded.get('combined_decided_with_prob', 0)}` decided records with probabilities "
        f"(`{ded.get('overlap_duplicates_excluded', 0)}` overlapping W9 Sunday / W11 TNF rows excluded from double-counting)."
    )
    lines.append("")
    lines.append("## 2. Enforced Drift Lock Caps by Market Family (`combined_gse_decided`)")
    lines.append("")
    lines.append("| Market Family | N | Empirical Win% | Raw ECE | OOF ECE | OOF SmoothECE | OOF Brier | Slope | Max Allowed Conf | Drift Lock Status |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    strata = (ledger.get("primary_model") or {}).get("strata") or {}
    for fam in CANONICAL_MARKET_FAMILIES:
        st = strata.get(fam) or {}
        rm = st.get("raw_metrics") or {}
        om = st.get("oof_metrics") or {}
        lp = st.get("lock_policy") or {}
        emp = f"{(rm.get('empirical_win_rate') or 0.0) * 100:.2f}%" if rm.get("empirical_win_rate") is not None else "n/a"
        r_ece = f"{rm['ece_binned']:.4f}" if rm.get("ece_binned") is not None else "n/a"
        o_ece = f"{om['ece_binned']:.4f}" if om.get("ece_binned") is not None else "n/a"
        o_sm = f"{om['smooth_ece']:.4f}" if om.get("smooth_ece") is not None else "n/a"
        o_br = f"{om['brier']:.4f}" if om.get("brier") is not None else "n/a"
        slp = f"{om['calibration_slope']:.3f}" if om.get("calibration_slope") is not None else "n/a"
        lines.append(
            f"| `{fam}` | {st.get('n_samples', 0)} | {emp} | {r_ece} | {o_ece} | {o_sm} | {o_br} | {slp} | "
            f"**{lp.get('max_allowed_confidence', 54)}/100** | `{lp.get('drift_lock_status', 'UNKNOWN')}` |"
        )
    lines.append("")
    lines.append("## 3. Raw Confidence-Tier Reliability Audit (`combined_gse_decided`)")
    lines.append("")
    for fam in ("MONEYLINE", "SPREAD", "TOTAL", "PROP"):
        st = strata.get(fam) or {}
        rm = st.get("raw_metrics") or {}
        lines.append(f"### `{fam}` (n={rm.get('n', 0)}, overall={((rm.get('empirical_win_rate') or 0.0) * 100):.2f}%)")
        lines.append("")
        lines.append("| Tier | N | W-L | Raw Claimed | Empirical Hit | Gap | Wilson 90% CI | Clopper-Pearson 90% CI |")
        lines.append("|---|---:|---|---:|---:|---:|---|---|")
        for b in rm.get("buckets") or []:
            if int(b.get("n") or 0) == 0:
                continue
            mc = f"{b['mean_claimed'] * 100:.2f}%"
            eh = f"{b['empirical_win_rate'] * 100:.2f}%"
            gp = f"{b['gap'] * 100:+.2f}pp"
            w_ci = f"[{b['wilson_low_90'] * 100:.1f}%, {b['wilson_high_90'] * 100:.1f}%]"
            cp_ci = f"[{b['clopper_pearson_low_90'] * 100:.1f}%, {b['clopper_pearson_high_90'] * 100:.1f}%]"
            lines.append(
                f"| `{b['tier']}` | {b['n']} | {b['wins']}-{b['losses']} | {mc} | {eh} | {gp} | {w_ci} | {cp_ci} |"
            )
        lines.append("")

    pin_info = ((ledger.get("cohorts") or {}).get("pin_settled_benchmark") or {})
    pin_strata = (pin_info.get("model") or {}).get("strata") or {}
    pin_global = (pin_strata.get("GLOBAL") or {}).get("raw_metrics") or {}
    lines.append("## 4. Sharp Pinnacle Benchmark (`pin_settled`, n=" + str(pin_global.get("n", 0)) + ")")
    lines.append("")
    if pin_global.get("n"):
        lines.append("| Tier | N | W-L | Fair Claimed | Empirical Hit | Gap | Wilson 90% CI |")
        lines.append("|---|---:|---|---:|---:|---:|---|")
        for b in pin_global.get("buckets") or []:
            if int(b.get("n") or 0) == 0:
                continue
            lines.append(
                f"| `{b['tier']}` | {b['n']} | {b['wins']}-{b['losses']} | "
                f"{b['mean_claimed'] * 100:.2f}% | {b['empirical_win_rate'] * 100:.2f}% | "
                f"{b['gap'] * 100:+.2f}pp | [{b['wilson_low_90'] * 100:.1f}%, {b['wilson_high_90'] * 100:.1f}%] |"
            )
        lines.append("")

    vl = ledger.get("verified_ledger_read_only_audit") or {}
    lines.append("## 5. Read-Only Audit of `verified-ledger.json`")
    lines.append("")
    if vl.get("available"):
        lines.append(f"- **Path:** `{vl.get('path')}` (NOT modified)")
        lines.append(f"- **official.wlp.settled:** `{vl.get('official_settled')}` (`{vl.get('official_wlp')}`)")
        lines.append(f"- **sum(official.confidenceBuckets):** `{vl.get('confidence_buckets_sum')}`")
        lines.append(f"- **official.units.coveredPicks:** `{vl.get('units_covered_picks')}`")
        lines.append(f"- **Discrepancy Flagged:** `{vl.get('bucket_sum_mismatch')}` - {vl.get('note')}")
    else:
        lines.append(f"- Unavailable: {vl.get('reason')}")
    lines.append("")
    return "\n".join(lines)


def _build_trainer_feed_records(ledger: Mapping[str, Any]) -> list[dict[str, Any]]:
    ts = str(ledger.get("generated_at_utc") or "")
    strata = (ledger.get("primary_model") or {}).get("strata") or {}
    feed_rows: list[dict[str, Any]] = []
    for fam in CANONICAL_MARKET_FAMILIES:
        st = strata.get(fam) or {}
        rm = st.get("raw_metrics") or {}
        om = st.get("oof_metrics") or {}
        lp = st.get("lock_policy") or {}
        feed_rows.append({
            "id": f"conf_tier_lock_{fam.lower()}_2026_12_05",
            "schema": "gse_confidence_tier_calibration_feed_v1",
            "generated_at_utc": ts,
            "market_family": fam,
            "n_samples": int(st.get("n_samples") or 0),
            "raw_empirical_win_rate": rm.get("empirical_win_rate"),
            "raw_ece_binned": rm.get("ece_binned"),
            "oof_ece_binned": om.get("ece_binned"),
            "oof_smooth_ece": om.get("smooth_ece"),
            "oof_brier": om.get("brier"),
            "max_allowed_confidence": lp.get("max_allowed_confidence"),
            "drift_lock_status": lp.get("drift_lock_status"),
            "inversion_detected": lp.get("inversion_detected"),
            "rule": (
                f"Stratified Drift Lock caps {fam} confidence at {lp.get('max_allowed_confidence')}/100 "
                f"({lp.get('drift_lock_status')}) based on {st.get('n_samples', 0)} decided plays."
            ),
        })
    return feed_rows


def build_confidence_tier_ledger_and_drift(
    *,
    repo_root: Path = REPO_ROOT,
    out_ledger: Path | None = None,
    out_report: Path | None = None,
    out_feed: Path | None = None,
) -> dict[str, Any]:
    """Consolidate all verified settled cohorts, fit stratified Drift Lock ledger, and write artifacts."""
    repo_root = Path(repo_root).resolve()
    ledger_path = Path(out_ledger) if out_ledger else (repo_root / "data" / "calibration" / "confidence_tier_calibration_ledger.json")
    report_path = Path(out_report) if out_report else (
        repo_root / "docs" / "engine" / "research" / "2026-12-05" / "CONFIDENCE-TIER-EMPIRICAL-AUDIT-AND-LOCK-2026-12-05.md"
    )
    feed_path = Path(out_feed) if out_feed else (
        repo_root / "brain" / "feeds" / "2026-12-05" / "confidence_tier_empirical_calibration_2026_12_05.jsonl"
    )

    prod_rows = load_prod_settled_cohort(repo_root)
    master_rows = load_season_w1_w11_master_cohort(repo_root)
    w9_w13_rows = load_w9_w13_tickets_cohort(repo_root)
    pin_info = load_pin_settled_benchmark(repo_root)
    pin_rows = pin_info.get("records") or []

    combined_gse_rows, dedupe_meta = _dedupe_combined_gse_records(prod_rows, master_rows, w9_w13_rows)

    prod_model = fit_stratified_confidence_lock_model(
        [r for r in prod_rows if r.get("outcome_norm") in ("WIN", "LOSS") and r.get("p") is not None]
    )
    master_model = fit_stratified_confidence_lock_model(
        [r for r in master_rows if r.get("outcome_norm") in ("WIN", "LOSS") and r.get("p") is not None]
    )
    w9_w13_model = fit_stratified_confidence_lock_model(
        [r for r in w9_w13_rows if r.get("outcome_norm") in ("WIN", "LOSS") and r.get("p") is not None]
    )
    pin_model = (
        fit_stratified_confidence_lock_model(pin_rows)
        if pin_rows
        else {"schema": "gse_confidence_tier_lock_model_v1", "strata": {}}
    )
    primary_model = fit_stratified_confidence_lock_model(combined_gse_rows)

    verified_audit = audit_verified_ledger_discrepancy(repo_root)

    ledger: dict[str, Any] = {
        "schema": "gse_confidence_tier_calibration_ledger_v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "cohorts": {
            "prod_settled": {
                "counts": _summarize_cohort_counts(prod_rows),
                "model": prod_model,
            },
            "season_w1_w11_master": {
                "counts": _summarize_cohort_counts(master_rows),
                "model": master_model,
            },
            "w9_w13_tickets": {
                "counts": _summarize_cohort_counts(w9_w13_rows),
                "model": w9_w13_model,
            },
            "pin_settled_benchmark": {
                "available": bool(pin_info.get("available")),
                "reason": str(pin_info.get("reason") or ""),
                "counts": _summarize_cohort_counts(pin_rows),
                "model": pin_model,
            },
            "combined_gse_decided": {
                "counts": _summarize_cohort_counts(combined_gse_rows),
            },
        },
        "deduplication": dedupe_meta,
        "primary_model": primary_model,
        "verified_ledger_read_only_audit": verified_audit,
    }

    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

    report_md = _render_markdown_report(ledger)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report_md, encoding="ascii")

    feed_rows = _build_trainer_feed_records(ledger)
    feed_path.parent.mkdir(parents=True, exist_ok=True)
    with feed_path.open("w", encoding="ascii", newline="\n") as fh:
        for row in feed_rows:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    return ledger


def main() -> int:
    parser = argparse.ArgumentParser(description="Build empirical confidence-tier calibration and drift lock ledger")
    parser.add_argument("--repo-root", default=str(REPO_ROOT), help="Repository root path")
    parser.add_argument("--out-ledger", default="", help="Override output ledger JSON path")
    parser.add_argument("--out-report", default="", help="Override output markdown report path")
    parser.add_argument("--out-feed", default="", help="Override output trainer JSONL feed path")
    args = parser.parse_args()

    res = build_confidence_tier_ledger_and_drift(
        repo_root=Path(args.repo_root),
        out_ledger=Path(args.out_ledger) if args.out_ledger else None,
        out_report=Path(args.out_report) if args.out_report else None,
        out_feed=Path(args.out_feed) if args.out_feed else None,
    )
    strata = (res.get("primary_model") or {}).get("strata") or {}
    caps = {
        fam: f"{(strata.get(fam) or {}).get('lock_policy', {}).get('max_allowed_confidence')}/100 "
        f"({(strata.get(fam) or {}).get('lock_policy', {}).get('drift_lock_status')})"
        for fam in CANONICAL_MARKET_FAMILIES
    }
    print(
        f"[CONFIDENCE-TIER-LOCK] combined_n={res['deduplication']['combined_decided_with_prob']} | caps={caps}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
