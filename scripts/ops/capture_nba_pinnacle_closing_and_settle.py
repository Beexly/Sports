#!/usr/bin/env python3
"""
scripts/ops/capture_nba_pinnacle_closing_and_settle.py

NBA Phase-2 Pinnacle 487 T-15m..T-1m Closing-Line Capture,
07:25 UTC Free-First Settlement, and TIER_B -> TIER_A Gate Evaluator.

Doctrines enforced:
  - Strict two-sided Pinnacle 487 pricing (ZERO synthetic -110/-110 fallbacks).
  - Tipoff-anchored T-15m..T-1m pre-tipoff closing window capture with REB & PTS
    prop priority (combo/PRA props checked before single-stat REB/PTS) plus
    ML/spread/total game markets.
  - Free-first 07:25 UTC settlement via ESPN scoreboard/boxscores (oddsApiRequired=False).
  - Engine B remains strictly TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING
    (publish_official_picks_allowed=False) until live Pinnacle 487 closing-line
    paper sample clears n >= 150 (REB & PTS priority), brier < market,
    mean_clv > 0, and Walsh-Joshi 2-branch pass.
  - Pure 7-bit ASCII ONLY.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.nba.calibration.nba_closing_line_distillation_and_fusion import (  # noqa: E402
    CausalNbaLakeIndex,
    _compute_walsh_joshi_two_branch,
    offset_logit_fuse,
    score_pinnacle_487_quote_causal_prob,
    to_nba_us_slate_date,
)
from intelligence.nba.nba_live_feeds import (  # noqa: E402
    devig_two_way_american,
    fetch_espn_game_summary,
    fetch_espn_scoreboard,
    fetch_pinnacle_nba_markets,
    normalize_nba_team,
    normalize_player_name,
    to_ascii,
)
from scripts.ops.runtime_kill_switch import RuntimeGovernanceGuard  # noqa: E402

DATA_CALIBRATION_DIR = REPO_ROOT / "data" / "calibration"
DATA_ENGINE_NBA_DIR = REPO_ROOT / "data" / "engine" / "nba"
DATA_NBA_DIR = REPO_ROOT / "data" / "nba"
BRAIN_FEEDS_DIR = REPO_ROOT / "brain" / "feeds"

TIER_B_LABEL = "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING"
TIER_A_LABEL = "TIER_A_LIVE_PINNACLE_487_AND_OOS_CLEARED"
MIN_LIVE_PINNACLE_487_PAPER_N = 150
CLOSING_WINDOW_MIN_MINUTES = 1.0
CLOSING_WINDOW_MAX_MINUTES = 45.0
SETTLEMENT_UTC_TIME = "07:25"
NEON_SLEEP_START_UTC_HM = 830
NEON_SLEEP_END_UTC_HM = 1230


def _parse_iso_utc(raw: Any) -> Optional[datetime]:
    s = str(raw or "").strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def is_within_closing_window(
    cutoff_at_utc: Any,
    now_utc: Optional[datetime] = None,
    min_minutes: float = CLOSING_WINDOW_MIN_MINUTES,
    max_minutes: float = CLOSING_WINDOW_MAX_MINUTES,
) -> Tuple[bool, Optional[float]]:
    """
    Return (in_window, minutes_to_cutoff) for T-45m..T-1m closing capture.
    Always returns False when mins <= 0 (at or after tipoff/cutoff).
    """
    cutoff_dt = _parse_iso_utc(cutoff_at_utc)
    if cutoff_dt is None:
        return False, None
    ref = now_utc or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    mins = (cutoff_dt - ref).total_seconds() / 60.0
    if mins <= 0.0:
        return False, round(mins, 3)
    in_win = float(min_minutes) <= mins <= float(max_minutes)
    return in_win, round(mins, 3)


def _resolve_tipoff_utc(
    row: Mapping[str, Any],
    tipoff_by_matchup: Optional[Mapping[Any, str]] = None,
) -> str:
    for key in ("tipoff_utc", "event_start_utc", "start_time"):
        val = to_ascii(row.get(key, "")).strip()
        if val:
            return val
    if tipoff_by_matchup is not None:
        mid = row.get("matchup_id")
        if mid in tipoff_by_matchup and tipoff_by_matchup[mid]:
            return to_ascii(tipoff_by_matchup[mid]).strip()
        if str(mid) in tipoff_by_matchup and tipoff_by_matchup[str(mid)]:
            return to_ascii(tipoff_by_matchup[str(mid)]).strip()
    return to_ascii(row.get("cutoff_at", "")).strip()


def classify_prop_priority(category: str, description: str) -> Tuple[str, int]:
    """
    Classify NBA player prop stat family and priority rank.
    Combo/PRA patterns are checked BEFORE single-stat REB/PTS so PRA props
    never misclassify as pure REB/PTS priority 1.
    """
    blob = f" {category} {description} ".lower()
    combo_tokens = (
        "pra",
        "pts+reb+ast",
        "pts & rebs & asts",
        "pts+rebs+asts",
        "points + rebounds + assists",
        "points & rebounds & assists",
        "points+rebounds+assists",
        "points+rebounds",
        "points + rebounds",
        "points & rebounds",
        "pts & rebs",
        "points+assists",
        "points + assists",
        "points & assists",
        "pts & asts",
        "rebounds+assists",
        "rebounds + assists",
        "rebounds & assists",
        "rebs & asts",
        "double-double",
        "double double",
        "triple-double",
        "triple double",
    )
    has_pts = bool(re.search(r"\b(?:points?|pts)\b", blob))
    has_reb = bool(re.search(r"\b(?:rebounds?|rebs?)\b", blob))
    has_ast = bool(re.search(r"\b(?:assists?|asts?)\b", blob))
    has_3pm = (
        bool(re.search(r"\b(?:threes?|three[- ]?pointers?|3pm|3-?pt(?:m|fg)?)\b", blob))
        or "3-point" in blob
        or "3pt" in blob
    )
    families_present = sum((has_pts, has_reb, has_ast, has_3pm))

    if any(tok in blob for tok in combo_tokens) or families_present >= 2:
        if (
            "pra" in blob
            or "pts+reb+ast" in blob
            or "pts & rebs & asts" in blob
            or (has_pts and has_reb and has_ast)
        ):
            return "PRA", 2
        return "COMBO", 2

    if has_reb:
        return "REB", 1
    if has_pts:
        return "PTS", 1
    if has_ast:
        return "AST", 2
    if has_3pm:
        return "3PM", 2
    return "OTHER", 3


def _validate_two_sided_devig(row: Mapping[str, Any]) -> Optional[Dict[str, float]]:
    price_a = row.get("price_a")
    price_b = row.get("price_b")
    if price_a is None or price_b is None:
        return None
    try:
        pa_int = float(price_a)
        pb_int = float(price_b)
        if not (math.isfinite(pa_int) and math.isfinite(pb_int)):
            return None
        return devig_two_way_american(pa_int, pb_int, method="shin")
    except (TypeError, ValueError):
        return None


def _load_player_l10_logs(path: Optional[Path] = None) -> Dict[str, Any]:
    target = path or (DATA_NBA_DIR / "nba_player_l10_logs.json")
    if not target.exists():
        return {}
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
        players = data.get("players") if isinstance(data, Mapping) else None
        return dict(players) if isinstance(players, Mapping) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _load_dossier_player_stats(engine_dir: Optional[Path] = None) -> Dict[str, Dict[str, float]]:
    base = engine_dir or DATA_ENGINE_NBA_DIR
    if not base.exists():
        return {}
    out: Dict[str, Dict[str, float]] = {}
    for path in sorted(base.glob("nba_workflow_dossier_*.json")):
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        ps = ((doc.get("stage2_simulation") or {}).get("player_summary")) or {}
        if not isinstance(ps, Mapping):
            continue
        for side_key in ("home", "away"):
            for row in ps.get(side_key) or []:
                if not isinstance(row, Mapping):
                    continue
                norm = normalize_player_name(str(row.get("player", "")))
                if not norm:
                    continue
                out[norm] = {
                    k: float(row[k])
                    for k in (
                        "pts_mean",
                        "pts_sd",
                        "reb_mean",
                        "reb_sd",
                        "ast_mean",
                        "ast_sd",
                        "fg3m_mean",
                        "fg3m_sd",
                    )
                    if row.get(k) is not None
                }
    return out


def _negbin_survival_ge(k_min: int, mu: float, var: float) -> float:
    """P(X >= k_min) for Negative Binomial parameterized by (mu, var > mu)."""
    if k_min <= 0:
        return 1.0
    if mu <= 0.0 or var <= mu:
        sd = math.sqrt(max(var, 1e-6))
        return 0.5 * math.erfc(((k_min - 0.5) - mu) / (sd * math.sqrt(2.0)))
    r = (mu * mu) / (var - mu)
    p = r / (r + mu)
    lg_r = math.lgamma(r)
    log_p = math.log(max(p, 1e-12))
    log_q = math.log(max(1.0 - p, 1e-12))
    cdf = 0.0
    for k in range(min(k_min, 250)):
        log_pmf = math.lgamma(k + r) - lg_r - math.lgamma(k + 1) + r * log_p + k * log_q
        cdf += math.exp(min(log_pmf, 0.0))
        if cdf >= 1.0 - 1e-9:
            return 0.0
    return float(min(max(1.0 - cdf, 0.0), 1.0))


def _normal_survival_gt(line: float, mu: float, sd: float) -> float:
    s = max(sd, 1e-3)
    return float(min(max(0.5 * math.erfc((line - mu) / (s * math.sqrt(2.0))), 0.0), 1.0))


def _extract_l10_stat_series(
    games: Sequence[Mapping[str, Any]],
    stat_family: str,
    description: str,
    slate_date: str,
) -> List[float]:
    blob = description.lower()
    vals: List[float] = []
    for g in games:
        if not isinstance(g, Mapping):
            continue
        gd = str(g.get("game_date", ""))[:10]
        if slate_date and gd and gd >= slate_date:
            continue
        if stat_family in ("PTS", "REB", "AST", "3PM", "PRA"):
            if stat_family in g and g[stat_family] is not None:
                vals.append(float(g[stat_family]))
        elif stat_family == "COMBO":
            has_p = "point" in blob or "pts" in blob
            has_r = "rebound" in blob or "reb" in blob
            has_a = "assist" in blob or "ast" in blob
            total = 0.0
            matched = False
            if has_p and g.get("PTS") is not None:
                total += float(g["PTS"])
                matched = True
            if has_r and g.get("REB") is not None:
                total += float(g["REB"])
                matched = True
            if has_a and g.get("AST") is not None:
                total += float(g["AST"])
                matched = True
            if matched:
                vals.append(total)
    return vals


def _score_player_prop_with_empirical_and_residual(
    prop_rec: Mapping[str, Any],
    lake_index: CausalNbaLakeIndex,
    model_health: Mapping[str, Any],
    l10_players: Mapping[str, Any],
    dossier_stats: Mapping[str, Mapping[str, float]],
) -> Dict[str, Any]:
    scored = score_pinnacle_487_quote_causal_prob(
        prop_rec, lake_index=lake_index, model_health=model_health
    )
    fair_p = float(min(max(float(prop_rec.get("fair_prob_a") or 0.5), 0.02), 0.98))
    line_raw = prop_rec.get("points_a")
    if line_raw is None:
        return scored
    try:
        line = float(line_raw)
    except (TypeError, ValueError):
        return scored
    if not math.isfinite(line):
        return scored

    stat_fam = str(prop_rec.get("stat_family") or "").upper()
    desc = str(prop_rec.get("description") or "")
    side_a = str(prop_rec.get("side_a") or "over").strip().lower()
    player_norm = _extract_player_name_from_desc(desc)
    slate_date = to_nba_us_slate_date(
        prop_rec.get("tipoff_utc") or prop_rec.get("cutoff_at") or ""
    )

    vals: List[float] = []
    if player_norm and player_norm in l10_players:
        p_entry = l10_players[player_norm]
        if isinstance(p_entry, Mapping):
            vals = _extract_l10_stat_series(
                p_entry.get("games") or [], stat_fam, desc, slate_date
            )

    d_stat = dossier_stats.get(player_norm) if player_norm else None
    d_mean: Optional[float] = None
    d_var: Optional[float] = None
    if isinstance(d_stat, Mapping):
        if stat_fam == "PTS" and "pts_mean" in d_stat:
            d_mean = d_stat["pts_mean"]
            d_var = max(d_stat.get("pts_sd", 4.0) ** 2, 1.0)
        elif stat_fam == "REB" and "reb_mean" in d_stat:
            d_mean = d_stat["reb_mean"]
            d_var = max(d_stat.get("reb_sd", 2.0) ** 2, 0.5)
        elif stat_fam == "AST" and "ast_mean" in d_stat:
            d_mean = d_stat["ast_mean"]
            d_var = max(d_stat.get("ast_sd", 2.0) ** 2, 0.5)
        elif stat_fam == "3PM" and "fg3m_mean" in d_stat:
            d_mean = d_stat["fg3m_mean"]
            d_var = max(d_stat.get("fg3m_sd", 1.2) ** 2, 0.25)
        elif stat_fam == "PRA" and all(k in d_stat for k in ("pts_mean", "reb_mean", "ast_mean")):
            d_mean = d_stat["pts_mean"] + d_stat["reb_mean"] + d_stat["ast_mean"]
            d_var = (
                d_stat.get("pts_sd", 4.0) ** 2
                + d_stat.get("reb_sd", 2.0) ** 2
                + d_stat.get("ast_sd", 2.0) ** 2
            )

    if not vals and d_mean is None:
        return scored

    if vals:
        arr = np.array(vals, dtype=np.float64)
        l_mean = float(np.mean(arr))
        l_var = float(np.var(arr, ddof=1)) if len(arr) > 1 else max(l_mean, 1.0)
        if d_mean is not None and d_var is not None:
            mu = 0.65 * l_mean + 0.35 * d_mean
            var = 0.65 * l_var + 0.35 * d_var
        else:
            mu = l_mean
            var = max(l_var, 0.5)
    else:
        mu = float(d_mean or 0.0)
        var = max(float(d_var or 1.0), 0.5)

    sd = math.sqrt(max(var, 0.25))
    if stat_fam in ("REB", "AST", "3PM") and var > mu > 0.0:
        k_min = int(math.floor(line)) + 1
        p_surv = _negbin_survival_ge(k_min, mu, var)
    else:
        p_surv = _normal_survival_gt(line, mu, sd)

    if len(vals) >= 3:
        hits = sum(1.0 if v > line else (0.5 if abs(v - line) < 1e-9 else 0.0) for v in vals)
        emp_hit = (hits + 1.0) / (len(vals) + 2.0)
        p_over = 0.70 * p_surv + 0.30 * emp_hit
    else:
        p_over = p_surv

    p_over = float(min(max(p_over, 0.04), 0.96))
    p_side = (1.0 - p_over) if side_a == "under" else p_over
    emp_dl = math.log(p_side / (1.0 - p_side)) - math.log(fair_p / (1.0 - fair_p))
    emp_dl = float(min(max(emp_dl, -0.60), 0.60))

    orth_w = float(scored.get("weight", 0.10))
    combined_dl = 0.18 * emp_dl + orth_w * float(scored.get("delta_logit", 0.0))
    combined_dl = float(min(max(combined_dl, -0.35), 0.35))
    p_fused = float(offset_logit_fuse(fair_p, combined_dl, weight=1.0, temperature=1.0))
    p_model = float(min(max(p_fused, 0.02), 0.98))
    return {
        "p_model": round(p_model, 6),
        "delta_logit": round(combined_dl, 6),
        "weight": round(orth_w, 4),
        "causal_feature_version": f"{scored['causal_feature_version']}_emp_nb",
    }


def _build_matchup_metadata_map(
    pinnacle_payload: Mapping[str, Any],
    tipoff_by_matchup: Optional[Mapping[Any, str]] = None,
) -> Dict[str, Dict[str, str]]:
    meta: Dict[str, Dict[str, str]] = {}

    def _ensure(key: Any) -> Dict[str, str]:
        ks = str(key)
        if ks not in meta:
            meta[ks] = {"parent_id": "", "away_team": "", "home_team": "", "start_time": ""}
        return meta[ks]

    for m in pinnacle_payload.get("matchups") or []:
        if not isinstance(m, Mapping):
            continue
        mid = m.get("id") if m.get("id") is not None else m.get("matchup_id")
        if mid is None:
            continue
        entry = _ensure(mid)
        pid = m.get("parent_id") if m.get("parent_id") is not None else m.get("parentId")
        if pid is not None and not entry["parent_id"]:
            entry["parent_id"] = str(pid)
        away_raw = m.get("away_team") or m.get("away_name") or ""
        home_raw = m.get("home_team") or m.get("home_name") or ""
        if not (away_raw and home_raw):
            for p in m.get("participants") or []:
                if not isinstance(p, Mapping):
                    continue
                if p.get("alignment") == "away" and not away_raw:
                    away_raw = p.get("name") or ""
                elif p.get("alignment") == "home" and not home_raw:
                    home_raw = p.get("name") or ""
        if away_raw and not entry["away_team"]:
            entry["away_team"] = normalize_nba_team(str(away_raw))
        if home_raw and not entry["home_team"]:
            entry["home_team"] = normalize_nba_team(str(home_raw))
        st = (
            m.get("tipoff_utc")
            or m.get("event_start_utc")
            or m.get("start_time")
            or m.get("startTime")
            or m.get("cutoff_at")
            or m.get("cutoffAt")
            or ""
        )
        if st and not entry["start_time"]:
            entry["start_time"] = to_ascii(st).strip()

    for mk in list(pinnacle_payload.get("markets") or []) + list(
        pinnacle_payload.get("game_markets") or []
    ):
        if not isinstance(mk, Mapping):
            continue
        mid = mk.get("matchup_id") if mk.get("matchup_id") is not None else mk.get("matchupId")
        if mid is None:
            continue
        entry = _ensure(mid)
        if mk.get("away_team") and not entry["away_team"]:
            entry["away_team"] = normalize_nba_team(str(mk["away_team"]))
        if mk.get("home_team") and not entry["home_team"]:
            entry["home_team"] = normalize_nba_team(str(mk["home_team"]))
        st = (
            mk.get("tipoff_utc")
            or mk.get("event_start_utc")
            or mk.get("start_time")
            or mk.get("startTime")
            or mk.get("cutoff_at")
            or mk.get("cutoffAt")
            or ""
        )
        if st and not entry["start_time"]:
            entry["start_time"] = to_ascii(st).strip()

    if tipoff_by_matchup:
        for k, v in tipoff_by_matchup.items():
            if v:
                entry = _ensure(k)
                if not entry["start_time"]:
                    entry["start_time"] = to_ascii(v).strip()

    return meta


def extract_two_sided_pinnacle_487_closing_quotes(
    pinnacle_payload: Mapping[str, Any],
    now_utc: Optional[datetime] = None,
    enforce_window: bool = True,
    min_minutes: float = CLOSING_WINDOW_MIN_MINUTES,
    max_minutes: float = CLOSING_WINDOW_MAX_MINUTES,
    tipoff_by_matchup: Optional[Mapping[Any, str]] = None,
    lake_index: Optional[CausalNbaLakeIndex] = None,
    model_health: Optional[Mapping[str, Any]] = None,
    l10_players: Optional[Mapping[str, Any]] = None,
    dossier_stats: Optional[Mapping[str, Mapping[str, float]]] = None,
) -> Dict[str, Any]:
    """
    Extract strictly two-sided Pinnacle 487 closing quotes in the T-15m..T-1m
    pre-tipoff window, prioritizing REB & PTS player props alongside ML/spread/total,
    and attach a strictly causal non-null p_model to every captured quote.
    """
    ref_now = now_utc or datetime.now(timezone.utc)
    if ref_now.tzinfo is None:
        ref_now = ref_now.replace(tzinfo=timezone.utc)

    idx = lake_index if lake_index is not None else CausalNbaLakeIndex()
    health_doc = model_health if model_health is not None else _load_model_health_metrics()
    l10_map = l10_players if l10_players is not None else _load_player_l10_logs()
    dossier_map = dossier_stats if dossier_stats is not None else _load_dossier_player_stats()
    matchup_meta = _build_matchup_metadata_map(
        pinnacle_payload, tipoff_by_matchup=tipoff_by_matchup
    )

    def _resolve_matchup_fields(row: Mapping[str, Any]) -> Tuple[str, str, str]:
        mid = row.get("matchup_id") if row.get("matchup_id") is not None else row.get("matchupId")
        pid = row.get("parent_id") if row.get("parent_id") is not None else row.get("parentId")
        m_entry = matchup_meta.get(str(mid), {}) if mid is not None else {}
        if not pid and m_entry.get("parent_id"):
            pid = m_entry["parent_id"]
        p_entry = matchup_meta.get(str(pid), {}) if pid else {}

        away = normalize_nba_team(row.get("away_team")) if row.get("away_team") else ""
        home = normalize_nba_team(row.get("home_team")) if row.get("home_team") else ""
        if not away:
            away = m_entry.get("away_team") or p_entry.get("away_team") or ""
        if not home:
            home = m_entry.get("home_team") or p_entry.get("home_team") or ""

        tipoff = _resolve_tipoff_utc(row, tipoff_by_matchup=tipoff_by_matchup)
        if not tipoff:
            tipoff = m_entry.get("start_time") or p_entry.get("start_time") or ""
        return away, home, tipoff

    captured_props: List[Dict[str, Any]] = []
    captured_games: List[Dict[str, Any]] = []
    skipped_one_sided = int(pinnacle_payload.get("skipped_one_sided") or 0)
    skipped_outside_window = 0

    for row in pinnacle_payload.get("player_props") or []:
        if not isinstance(row, Mapping):
            continue
        raw_period = row.get("period")
        try:
            period_int = int(raw_period) if raw_period is not None else 0
        except (TypeError, ValueError):
            period_int = -1
        if period_int != 0:
            continue
        if bool(row.get("is_alternate", False)):
            continue
        cat = to_ascii(row.get("category", ""))
        desc = to_ascii(row.get("description", ""))
        cat_low = cat.strip().lower()
        desc_low = desc.lower()
        m_type_raw = to_ascii(row.get("market_type", "")).strip()
        m_type_low = m_type_raw.lower()
        if (
            (
                cat_low
                and not (
                    cat_low == "player props"
                    or (cat_low.startswith("player ") and "special" not in cat_low)
                )
            )
            or (m_type_low and m_type_low != "total")
            or row.get("points_a") is None
            or row.get("points_b") is None
            or "odd/even" in desc_low
            or "odd or even" in desc_low
        ):
            continue
        devig = _validate_two_sided_devig(row)
        if devig is None:
            skipped_one_sided += 1
            continue
        away_tm, home_tm, tipoff_utc = _resolve_matchup_fields(row)
        cutoff_at = to_ascii(row.get("cutoff_at", "")) or tipoff_utc
        in_win, mins_to_tip = is_within_closing_window(
            tipoff_utc,
            now_utc=ref_now,
            min_minutes=min_minutes,
            max_minutes=max_minutes,
        )
        _, mins_to_cutoff = is_within_closing_window(
            cutoff_at,
            now_utc=ref_now,
            min_minutes=min_minutes,
            max_minutes=max_minutes,
        )
        if mins_to_tip is None or mins_to_tip <= 0.0:
            skipped_outside_window += 1
            continue
        if enforce_window and not in_win:
            skipped_outside_window += 1
            continue
        stat_family, priority_rank = classify_prop_priority(cat, desc)
        prop_rec: Dict[str, Any] = {
            "market_group": "player_prop",
            "stat_family": stat_family,
            "priority_rank": priority_rank,
            "is_reb_or_pts_priority": stat_family in ("REB", "PTS"),
            "matchup_id": row.get("matchup_id"),
            "away_team": away_tm,
            "home_team": home_tm,
            "category": cat,
            "description": desc,
            "market_type": m_type_raw or "total",
            "period": period_int,
            "tipoff_utc": tipoff_utc,
            "cutoff_at": cutoff_at,
            "minutes_to_tip": mins_to_tip,
            "minutes_to_cutoff": mins_to_cutoff,
            "side_a": to_ascii(row.get("side_a", "over")),
            "side_b": to_ascii(row.get("side_b", "under")),
            "points_a": row.get("points_a"),
            "points_b": row.get("points_b"),
            "price_a": row.get("price_a"),
            "price_b": row.get("price_b"),
            "fair_prob_a": devig["fair_prob_a"],
            "fair_prob_b": devig["fair_prob_b"],
            "overround": devig["overround"],
            "pinnacle_487_priced": True,
            "closing_window_t15_t1": bool(in_win),
        }
        scored = _score_player_prop_with_empirical_and_residual(
            prop_rec,
            lake_index=idx,
            model_health=health_doc,
            l10_players=l10_map,
            dossier_stats=dossier_map,
        )
        prop_rec["p_model"] = scored["p_model"]
        prop_rec["delta_logit"] = scored["delta_logit"]
        prop_rec["causal_feature_version"] = scored["causal_feature_version"]
        captured_props.append(prop_rec)

    for row in list(pinnacle_payload.get("markets") or []) + list(
        pinnacle_payload.get("game_markets") or []
    ):
        if not isinstance(row, Mapping):
            continue
        if bool(row.get("is_alternate", False)):
            continue
        raw_period = row.get("period")
        try:
            period_int = int(raw_period) if raw_period is not None else 0
        except (TypeError, ValueError):
            period_int = -1
        if period_int != 0:
            continue
        m_type = to_ascii(row.get("market_type", "")).lower()
        if m_type not in ("moneyline", "spread", "total"):
            continue
        devig = _validate_two_sided_devig(row)
        if devig is None:
            skipped_one_sided += 1
            continue
        away_tm, home_tm, tipoff_utc = _resolve_matchup_fields(row)
        cutoff_at = to_ascii(row.get("cutoff_at", "")) or tipoff_utc
        in_win, mins_to_tip = is_within_closing_window(
            tipoff_utc,
            now_utc=ref_now,
            min_minutes=min_minutes,
            max_minutes=max_minutes,
        )
        _, mins_to_cutoff = is_within_closing_window(
            cutoff_at,
            now_utc=ref_now,
            min_minutes=min_minutes,
            max_minutes=max_minutes,
        )
        if mins_to_tip is None or mins_to_tip <= 0.0:
            skipped_outside_window += 1
            continue
        if enforce_window and not in_win:
            skipped_outside_window += 1
            continue
        game_rec: Dict[str, Any] = {
            "market_group": "game_line",
            "stat_family": m_type.upper(),
            "priority_rank": 2,
            "is_reb_or_pts_priority": False,
            "matchup_id": row.get("matchup_id"),
            "away_team": away_tm,
            "home_team": home_tm,
            "market_type": m_type,
            "period": period_int,
            "tipoff_utc": tipoff_utc,
            "cutoff_at": cutoff_at,
            "minutes_to_tip": mins_to_tip,
            "minutes_to_cutoff": mins_to_cutoff,
            "side_a": to_ascii(row.get("side_a", "")),
            "side_b": to_ascii(row.get("side_b", "")),
            "points_a": row.get("points_a"),
            "points_b": row.get("points_b"),
            "price_a": row.get("price_a"),
            "price_b": row.get("price_b"),
            "fair_prob_a": devig["fair_prob_a"],
            "fair_prob_b": devig["fair_prob_b"],
            "overround": devig["overround"],
            "pinnacle_487_priced": True,
            "closing_window_t15_t1": bool(in_win),
        }
        scored = score_pinnacle_487_quote_causal_prob(
            game_rec, lake_index=idx, model_health=health_doc
        )
        game_rec["p_model"] = scored["p_model"]
        game_rec["delta_logit"] = scored["delta_logit"]
        game_rec["causal_feature_version"] = scored["causal_feature_version"]
        captured_games.append(game_rec)

    captured_props.sort(
        key=lambda r: (
            int(r["priority_rank"]),
            str(r["tipoff_utc"]),
            str(r["description"]),
        )
    )
    reb_pts_count = sum(1 for r in captured_props if r["is_reb_or_pts_priority"])

    return {
        "schema": "gse_nba_pinnacle_487_closing_capture_v1",
        "source": to_ascii(pinnacle_payload.get("source") or "pinnacle_arcadia_487"),
        "captured_at_utc": ref_now.isoformat(),
        "closing_window_minutes": [min_minutes, max_minutes],
        "enforce_window": bool(enforce_window),
        "player_props_captured": len(captured_props),
        "reb_pts_priority_props_captured": reb_pts_count,
        "game_lines_captured": len(captured_games),
        "total_two_sided_captured": len(captured_props) + len(captured_games),
        "skipped_one_sided": skipped_one_sided,
        "skipped_outside_window": skipped_outside_window,
        "player_props": captured_props,
        "game_lines": captured_games,
    }


def _build_dry_run_pinnacle_payload(now_utc: datetime) -> Dict[str, Any]:
    tipoff = (now_utc + timedelta(minutes=8)).isoformat()
    return {
        "source": "pinnacle_arcadia_487_dry_run",
        "fetched_at_utc": now_utc.isoformat(),
        "skipped_one_sided": 0,
        "player_props": [
            {
                "matchup_id": 900001,
                "category": "Player Rebounds",
                "description": "Nikola Jokic Total Rebounds",
                "market_type": "total",
                "period": 0,
                "tipoff_utc": tipoff,
                "cutoff_at": tipoff,
                "side_a": "over",
                "side_b": "under",
                "points_a": 12.5,
                "points_b": 12.5,
                "price_a": -115,
                "price_b": -115,
            },
            {
                "matchup_id": 900001,
                "category": "Player Points",
                "description": "Nikola Jokic Total Points",
                "market_type": "total",
                "period": 0,
                "tipoff_utc": tipoff,
                "cutoff_at": tipoff,
                "side_a": "over",
                "side_b": "under",
                "points_a": 28.5,
                "points_b": 28.5,
                "price_a": -108,
                "price_b": -122,
            },
        ],
        "markets": [
            {
                "matchup_id": 900001,
                "away_team": "BOS",
                "home_team": "DEN",
                "market_type": "moneyline",
                "period": 0,
                "is_alternate": False,
                "tipoff_utc": tipoff,
                "cutoff_at": tipoff,
                "side_a": "away",
                "side_b": "home",
                "points_a": None,
                "points_b": None,
                "price_a": 118,
                "price_b": -132,
            }
        ],
    }


def is_in_neon_sleep_window(now_utc: Optional[datetime] = None) -> bool:
    """Enforce Neon sleep-window guard (08:30-12:30 UTC -> skip DB calls)."""
    ref = now_utc or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    else:
        ref = ref.astimezone(timezone.utc)
    hm = ref.hour * 100 + ref.minute
    return NEON_SLEEP_START_UTC_HM <= hm < NEON_SLEEP_END_UTC_HM


def _connect_neon(database_url: Optional[str] = None) -> Tuple[Any, Optional[str]]:
    db_url = (database_url if database_url is not None else os.environ.get("DATABASE_URL", "")).strip()
    if not db_url:
        return None, "DATABASE_URL_UNSET"
    try:
        import psycopg  # type: ignore[import-not-found]

        return psycopg.connect(db_url, connect_timeout=10), None
    except ImportError as imp_exc:
        _ = imp_exc
    try:
        import psycopg2  # type: ignore[import-not-found]

        return psycopg2.connect(db_url, connect_timeout=10), None
    except ImportError:
        return None, "PSYCOPG_UNAVAILABLE"
    except Exception as exc:
        return None, f"NEON_CONNECT_ERROR:{type(exc).__name__}"


def _derive_slate_date(row: Mapping[str, Any], fallback_utc: datetime) -> str:
    tip_raw = row.get("tipoff_utc") or row.get("cutoff_at")
    if tip_raw:
        resolved = to_nba_us_slate_date(tip_raw)
        if resolved:
            return resolved
    return to_nba_us_slate_date(fallback_utc.isoformat())


def _snapshot_dedupe_key(
    row: Mapping[str, Any],
    default_slate_date: str = "",
) -> Tuple[str, str, str, str, str, str]:
    slate_date = str(row.get("slate_date") or "")
    if not slate_date:
        tip_raw = to_ascii(row.get("tipoff_utc", "")).strip()
        slate_date = to_nba_us_slate_date(tip_raw) if tip_raw else str(default_slate_date)
    away = to_ascii(row.get("away_team", "")).strip()
    home = to_ascii(row.get("home_team", "")).strip()
    matchup = f"{away}@{home}" if (away and home) else str(row.get("matchup_id") or "NBA")
    matchup = matchup[:24]
    game_id = str(row.get("matchup_id") or matchup)[:64]
    prop_family = to_ascii(row.get("stat_family") or row.get("market_type") or "OTHER").upper()[:24]
    raw_period = row.get("period")
    period = str(raw_period if raw_period is not None else "0")[:16]
    if period.upper() == "FULL":
        period = "0"
    is_game_line = str(row.get("market_group", "")) == "game_line"
    player_name = matchup if is_game_line else (to_ascii(row.get("description") or matchup) or matchup)
    canonical_name = (
        matchup.lower()
        if is_game_line
        else (_extract_player_name_from_desc(player_name) or player_name.lower())
    )
    side = to_ascii(row.get("side_a") or "").lower()[:16]
    return (slate_date, game_id, prop_family, period, canonical_name, side)


def _row_to_neon_snapshot_tuple(row: Mapping[str, Any], captured_at: datetime) -> Tuple[Any, ...]:
    slate_date = _derive_slate_date(row, captured_at)
    away = to_ascii(row.get("away_team", "")).strip()
    home = to_ascii(row.get("home_team", "")).strip()
    matchup = f"{away}@{home}" if (away and home) else str(row.get("matchup_id") or "NBA")
    matchup = matchup[:24]
    game_id = str(row.get("matchup_id") or matchup)[:64]
    prop_family = to_ascii(row.get("stat_family") or row.get("market_type") or "OTHER").upper()[:24]
    is_game_line = str(row.get("market_group", "")) == "game_line"
    player_name = matchup if is_game_line else (to_ascii(row.get("description") or matchup) or matchup)
    canonical_name = (
        matchup.lower()
        if is_game_line
        else (_extract_player_name_from_desc(player_name) or player_name.lower())
    )
    raw_period = row.get("period")
    period = str(raw_period if raw_period is not None else "0")[:16]
    if period.upper() == "FULL":
        period = "0"
    side = to_ascii(row.get("side_a") or "")[:16]
    line = float(row["points_a"]) if row.get("points_a") is not None else 0.0
    pa = row.get("price_a")
    pb = row.get("price_b")
    amer_a = int(round(float(pa))) if pa is not None and math.isfinite(float(pa)) else None
    amer_b = int(round(float(pb))) if pb is not None and math.isfinite(float(pb)) else None
    fair_p = float(row["fair_prob_a"]) if row.get("fair_prob_a") is not None else None
    p_model = float(row["p_model"]) if row.get("p_model") is not None else None
    raw_key = f"{slate_date}|{game_id}|{prop_family}|{period}|{canonical_name}|{side.lower()}"
    snap_id = "p487_" + hashlib.sha256(raw_key.encode("ascii", errors="ignore")).hexdigest()[:24]
    return (
        snap_id,
        slate_date,
        game_id,
        matchup,
        player_name,
        canonical_name,
        prop_family,
        period,
        side,
        line,
        "pinnacle_487",
        amer_a,
        amer_b,
        bool(row.get("pinnacle_487_priced", True)),
        fair_p,
        fair_p,
        p_model,
        "TIER_B",
        "PAPER_CAPTURE",
        captured_at,
    )


def persist_captured_snapshots_to_neon(
    captured_payload: Mapping[str, Any],
    now_utc: Optional[datetime] = None,
    database_url: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Persist two-sided Pinnacle 487 quotes into Neon NbaPlayerPropSnapshot
    ("nba_player_prop_snapshots"). Enforces 08:30-12:30 UTC sleep window and
    degrades to a graceful no-op if DATABASE_URL or psycopg is unavailable.
    """
    ref_now = now_utc or datetime.now(timezone.utc)
    if bool(captured_payload.get("dry_run", False)):
        return {"persisted": 0, "skipped_reason": "DRY_RUN"}
    if is_in_neon_sleep_window(ref_now):
        return {"persisted": 0, "skipped_reason": "NEON_SLEEP_WINDOW"}

    quotes: List[Mapping[str, Any]] = []
    quotes.extend(captured_payload.get("player_props") or [])
    quotes.extend(captured_payload.get("game_lines") or [])
    if not quotes:
        return {"persisted": 0, "skipped_reason": "NO_QUOTES"}

    conn, reason = _connect_neon(database_url=database_url)
    if conn is None:
        return {"persisted": 0, "skipped_reason": reason}

    sql = """
        INSERT INTO "nba_player_prop_snapshots" (
            "id", "slateDate", "gameId", "matchup", "playerName", "canonicalName",
            "propFamily", "period", "side", "line", "bookmaker",
            "americanOdds", "oppAmericanOdds", "twoSidedVerified",
            "pMarketFair", "marketBreakeven", "pModel",
            "qualificationTier", "decision", "capturedAt"
        ) VALUES (
            %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s, %s,
            %s, %s, %s,
            %s, %s, %s
        )
        ON CONFLICT ("id") DO UPDATE SET
            "line" = EXCLUDED."line",
            "americanOdds" = EXCLUDED."americanOdds",
            "oppAmericanOdds" = EXCLUDED."oppAmericanOdds",
            "twoSidedVerified" = EXCLUDED."twoSidedVerified",
            "pMarketFair" = EXCLUDED."pMarketFair",
            "marketBreakeven" = EXCLUDED."marketBreakeven",
            "pModel" = COALESCE(EXCLUDED."pModel", "nba_player_prop_snapshots"."pModel"),
            "capturedAt" = EXCLUDED."capturedAt"
        WHERE EXCLUDED."capturedAt" >= "nba_player_prop_snapshots"."capturedAt"
    """
    persisted = 0
    try:
        with conn.cursor() as cur:
            for q in quotes:
                if not isinstance(q, Mapping):
                    continue
                cur.execute(sql, _row_to_neon_snapshot_tuple(q, ref_now))
                persisted += 1
        conn.commit()
        return {"persisted": persisted, "skipped_reason": None}
    except Exception as exc:
        try:
            conn.rollback()
        except Exception as rb_exc:
            sys.stderr.write(f"Neon rollback warning: {type(rb_exc).__name__}\n")
        return {"persisted": 0, "skipped_reason": f"NEON_WRITE_ERROR:{type(exc).__name__}"}
    finally:
        try:
            conn.close()
        except Exception as close_exc:
            sys.stderr.write(f"Neon close warning: {type(close_exc).__name__}\n")


def load_captured_snapshots_from_neon(
    slate_date: str,
    now_utc: Optional[datetime] = None,
    database_url: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Load Pinnacle 487 snapshots for slate_date from Neon NbaPlayerPropSnapshot.
    Respects 08:30-12:30 UTC sleep window and returns empty lists when offline.
    """
    ref_now = now_utc or datetime.now(timezone.utc)
    if is_in_neon_sleep_window(ref_now):
        return {"player_props": [], "game_lines": [], "skipped_reason": "NEON_SLEEP_WINDOW"}

    conn, reason = _connect_neon(database_url=database_url)
    if conn is None:
        return {"player_props": [], "game_lines": [], "skipped_reason": reason}

    sql = """
        SELECT "gameId", "matchup", "playerName", "propFamily", "period",
               "side", "line", "americanOdds", "oppAmericanOdds",
               "twoSidedVerified", "pMarketFair", "pModel"
        FROM "nba_player_prop_snapshots"
        WHERE "slateDate" = %s AND "bookmaker" = 'pinnacle_487'
    """
    props: List[Dict[str, Any]] = []
    games: List[Dict[str, Any]] = []
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (slate_date,))
            rows = cur.fetchall()
        for r in rows:
            game_id, matchup, player_name, prop_fam, period, side, line, amer_a, amer_b, verified, fair_p, p_mod = r
            away_tm, home_tm = ("", "")
            if isinstance(matchup, str) and "@" in matchup:
                a_p, h_p = matchup.split("@", 1)
                away_tm = normalize_nba_team(a_p)
                home_tm = normalize_nba_team(h_p)
            fam = str(prop_fam or "").upper()
            base_rec: Dict[str, Any] = {
                "slate_date": slate_date,
                "matchup_id": game_id,
                "away_team": away_tm,
                "home_team": home_tm,
                "stat_family": fam,
                "period": period,
                "side_a": str(side or ""),
                "points_a": line,
                "price_a": amer_a,
                "price_b": amer_b,
                "fair_prob_a": fair_p,
                "pinnacle_487_priced": bool(verified),
            }
            if p_mod is not None:
                base_rec["p_model"] = float(p_mod)
            if fam in ("MONEYLINE", "SPREAD", "TOTAL"):
                base_rec["market_group"] = "game_line"
                base_rec["market_type"] = fam.lower()
                games.append(base_rec)
            else:
                base_rec["market_group"] = "player_prop"
                base_rec["description"] = str(player_name or "")
                base_rec["is_reb_or_pts_priority"] = fam in ("REB", "PTS")
                props.append(base_rec)
        return {"player_props": props, "game_lines": games, "skipped_reason": None}
    except Exception as exc:
        return {"player_props": [], "game_lines": [], "skipped_reason": f"NEON_READ_ERROR:{type(exc).__name__}"}
    finally:
        try:
            conn.close()
        except Exception as close_exc:
            sys.stderr.write(f"Neon read close warning: {type(close_exc).__name__}\n")


def merge_captured_snapshots(
    slate_date: str,
    captures_dir: Optional[Path] = None,
    now_utc: Optional[datetime] = None,
    database_url: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Merge local/downloaded-artifact closing-capture JSONs with Neon snapshots
    for slate_date, deduplicating quotes across multiple capture runs.
    """
    ref_now = now_utc or datetime.now(timezone.utc)
    seen_props: Dict[Tuple[str, ...], Dict[str, Any]] = {}
    seen_games: Dict[Tuple[str, ...], Dict[str, Any]] = {}

    if captures_dir is not None and captures_dir.exists():
        for path in sorted(captures_dir.rglob("nba_pinnacle_487_closing*.json")):
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(payload, Mapping) or bool(payload.get("dry_run", False)):
                continue
            fallback_dt = _parse_iso_utc(payload.get("captured_at_utc")) or ref_now
            for row in payload.get("player_props") or []:
                if not isinstance(row, Mapping):
                    continue
                if _derive_slate_date(row, fallback_dt) != slate_date:
                    continue
                seen_props[_snapshot_dedupe_key(row, default_slate_date=slate_date)] = dict(row)
            for row in payload.get("game_lines") or []:
                if not isinstance(row, Mapping):
                    continue
                if _derive_slate_date(row, fallback_dt) != slate_date:
                    continue
                seen_games[_snapshot_dedupe_key(row, default_slate_date=slate_date)] = dict(row)

    neon_data = load_captured_snapshots_from_neon(
        slate_date, now_utc=ref_now, database_url=database_url
    )
    for row in neon_data.get("player_props") or []:
        seen_props.setdefault(_snapshot_dedupe_key(row, default_slate_date=slate_date), dict(row))
    for row in neon_data.get("game_lines") or []:
        seen_games.setdefault(_snapshot_dedupe_key(row, default_slate_date=slate_date), dict(row))

    return {
        "schema": "gse_nba_pinnacle_487_closing_capture_merged_v1",
        "slate_date": slate_date,
        "player_props": list(seen_props.values()),
        "game_lines": list(seen_games.values()),
        "neon_skipped_reason": neon_data.get("skipped_reason"),
    }


def capture_pinnacle_487_closing_lines(
    now_utc: Optional[datetime] = None,
    pinnacle_payload: Optional[Mapping[str, Any]] = None,
    enforce_window: bool = True,
    dry_run: bool = False,
    output_path: Optional[Path] = None,
    tipoff_by_matchup: Optional[Mapping[Any, str]] = None,
) -> Dict[str, Any]:
    ref_now = now_utc or datetime.now(timezone.utc)
    if pinnacle_payload is not None:
        raw_payload = pinnacle_payload
    elif dry_run:
        raw_payload = _build_dry_run_pinnacle_payload(ref_now)
    else:
        raw_payload = fetch_pinnacle_nba_markets(use_cache=False)

    result = extract_two_sided_pinnacle_487_closing_quotes(
        raw_payload,
        now_utc=ref_now,
        enforce_window=enforce_window,
        tipoff_by_matchup=tipoff_by_matchup,
    )
    result["dry_run"] = bool(dry_run)

    if not dry_run:
        out = output_path or (DATA_ENGINE_NBA_DIR / "nba_pinnacle_487_closing_latest.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
        result["neon_persistence"] = persist_captured_snapshots_to_neon(result, now_utc=ref_now)
    return result


def _is_espn_event_final(ev: Mapping[str, Any]) -> bool:
    state = str(ev.get("status_state", "")).strip().lower()
    detail = str(ev.get("status_detail", "")).strip().lower()
    return state == "post" or "final" in detail


def _extract_player_stats_from_boxscore(box_payload: Mapping[str, Any]) -> Dict[str, Dict[str, float]]:
    """
    Parse either ESPN summary `boxscore.players` structure or a simplified
    {player_name: {PTS, REB, AST, 3PM}} mapping into normalized-name stats.
    """
    out: Dict[str, Dict[str, float]] = {}
    box = box_payload.get("boxscore") if isinstance(box_payload.get("boxscore"), Mapping) else box_payload
    players_blocks = box.get("players") if isinstance(box, Mapping) else None

    if isinstance(players_blocks, list):
        for team_blk in players_blocks:
            if not isinstance(team_blk, Mapping):
                continue
            for stat_grp in team_blk.get("statistics") or []:
                if not isinstance(stat_grp, Mapping):
                    continue
                names = [str(n).upper() for n in (stat_grp.get("names") or [])]
                idx_map = {n: i for i, n in enumerate(names)}
                for ath in stat_grp.get("athletes") or []:
                    if not isinstance(ath, Mapping):
                        continue
                    disp = ((ath.get("athlete") or {}).get("displayName")) or ath.get("name") or ""
                    norm_name = normalize_player_name(disp)
                    if not norm_name:
                        continue
                    stats_arr = ath.get("stats") or []
                    if not stats_arr:
                        continue

                    def _get_num(col: str) -> float:
                        i = idx_map.get(col)
                        if i is None or i >= len(stats_arr):
                            return 0.0
                        raw = str(stats_arr[i]).strip()
                        if "-" in raw:
                            raw = raw.split("-", 1)[0]
                        try:
                            return float(raw)
                        except ValueError:
                            return 0.0

                    pts = _get_num("PTS")
                    reb = _get_num("REB")
                    ast = _get_num("AST")
                    fg3m = _get_num("3PT") if "3PT" in idx_map else _get_num("3PM")
                    out[norm_name] = {
                        "PTS": pts,
                        "REB": reb,
                        "AST": ast,
                        "3PM": fg3m,
                        "PRA": pts + reb + ast,
                    }
        return out

    if isinstance(box, Mapping):
        for k, v in box.items():
            if not isinstance(v, Mapping):
                continue
            norm_name = normalize_player_name(str(k))
            if not norm_name:
                continue
            pts = float(v.get("PTS", v.get("pts", 0.0)) or 0.0)
            reb = float(v.get("REB", v.get("reb", 0.0)) or 0.0)
            ast = float(v.get("AST", v.get("ast", 0.0)) or 0.0)
            fg3m = float(v.get("3PM", v.get("fg3m", 0.0)) or 0.0)
            out[norm_name] = {
                "PTS": pts,
                "REB": reb,
                "AST": ast,
                "3PM": fg3m,
                "PRA": pts + reb + ast,
            }
    return out


def _extract_player_name_from_desc(description: str) -> str:
    cleaned = re.sub(r"\([^)]*\)", " ", description)
    cleaned = re.sub(
        r"(?:\s+\btotal\b.*$|\b(?:points\s*[+&]\s*rebounds\s*[+&]\s*assists|pts\s*[+&]\s*rebs?\s*[+&]\s*asts?|points|rebounds|rebs|assists|asts|3-point\s+field\s+goals|three\s+pointers|threes(?:\s+made)?|3pm|pra|reb|pts|ast)\b.*$)",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = cleaned.strip(" -:")
    return normalize_player_name(cleaned or description)


def _grade_captured_quotes_against_espn(
    captured_payload: Mapping[str, Any],
    settlement_date: str,
    espn_scoreboard: Optional[Mapping[str, Any]] = None,
    espn_boxscores: Optional[Mapping[Any, Mapping[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    sb = espn_scoreboard
    if sb is None:
        sb = fetch_espn_scoreboard(settlement_date.replace("-", ""), use_cache=False)

    final_events: List[Dict[str, Any]] = []
    event_by_teams: Dict[Tuple[str, str], Dict[str, Any]] = {}
    event_by_id: Dict[str, Dict[str, Any]] = {}
    for ev in sb.get("events") or []:
        if not isinstance(ev, Mapping) or not _is_espn_event_final(ev):
            continue
        ev_d = dict(ev)
        h_tm = normalize_nba_team(ev_d.get("home_team"))
        a_tm = normalize_nba_team(ev_d.get("away_team"))
        ev_d["home_team"] = h_tm
        ev_d["away_team"] = a_tm
        final_events.append(ev_d)
        if a_tm and h_tm:
            event_by_teams[(a_tm, h_tm)] = ev_d
        eid = str(ev_d.get("event_id", "")).strip()
        if eid:
            event_by_id[eid] = ev_d

    box_cache: Dict[str, Dict[str, Dict[str, float]]] = {}
    if espn_boxscores:
        for k, v in espn_boxscores.items():
            box_cache[str(k)] = _extract_player_stats_from_boxscore(v)

    def _get_player_stats(player_norm: str, quote: Mapping[str, Any]) -> Optional[Dict[str, float]]:
        for key_cand in (quote.get("event_id"), quote.get("matchup_id")):
            if key_cand is not None and str(key_cand) in box_cache:
                if player_norm in box_cache[str(key_cand)]:
                    return box_cache[str(key_cand)][player_norm]
        a_tm = normalize_nba_team(quote.get("away_team")) if quote.get("away_team") else ""
        h_tm = normalize_nba_team(quote.get("home_team")) if quote.get("home_team") else ""
        matched_ev = event_by_teams.get((a_tm, h_tm))
        candidates = [matched_ev] if matched_ev is not None else final_events
        for ev in candidates:
            eid = str(ev.get("event_id", "")).strip()
            if not eid:
                continue
            if eid not in box_cache:
                if espn_boxscores is not None:
                    continue
                summary = fetch_espn_game_summary(eid, use_cache=False)
                box_cache[eid] = _extract_player_stats_from_boxscore(summary)
            if player_norm in box_cache[eid]:
                return box_cache[eid][player_norm]
        return None

    settled: List[Dict[str, Any]] = []

    for gl in captured_payload.get("game_lines") or []:
        if not isinstance(gl, Mapping):
            continue
        a_tm = normalize_nba_team(gl.get("away_team")) if gl.get("away_team") else ""
        h_tm = normalize_nba_team(gl.get("home_team")) if gl.get("home_team") else ""
        ev = event_by_teams.get((a_tm, h_tm))
        if ev is None:
            continue
        try:
            hs = float(ev.get("home_score"))
            as_ = float(ev.get("away_score"))
        except (TypeError, ValueError):
            continue

        m_type = str(gl.get("market_type", "")).strip().lower()
        side_a = str(gl.get("side_a", "")).strip().lower()
        y_val: Optional[float] = None

        if m_type == "moneyline":
            if hs == as_:
                continue
            if side_a == "home" or normalize_nba_team(side_a) == h_tm:
                y_val = 1.0 if hs > as_ else 0.0
            elif side_a == "away" or normalize_nba_team(side_a) == a_tm:
                y_val = 1.0 if as_ > hs else 0.0
        elif m_type == "spread":
            if gl.get("points_a") is None:
                continue
            pts = float(gl["points_a"])
            if side_a == "home" or normalize_nba_team(side_a) == h_tm:
                diff = (hs + pts) - as_
            elif side_a == "away" or normalize_nba_team(side_a) == a_tm:
                diff = (as_ + pts) - hs
            else:
                continue
            if abs(diff) < 1e-9:
                continue
            y_val = 1.0 if diff > 0.0 else 0.0
        elif m_type == "total":
            if gl.get("points_a") is None:
                continue
            pts = float(gl["points_a"])
            tot = hs + as_
            if abs(tot - pts) < 1e-9:
                continue
            if side_a == "over":
                y_val = 1.0 if tot > pts else 0.0
            elif side_a == "under":
                y_val = 1.0 if tot < pts else 0.0

        if y_val is None:
            continue
        p_mkt = float(gl["fair_prob_a"])
        p_mod = float(gl.get("p_model", p_mkt))
        clv = float(gl.get("clv", p_mod - p_mkt))
        settled.append(
            {
                **dict(gl),
                "settlement_date": settlement_date,
                "espn_event_id": ev.get("event_id"),
                "p_model": round(p_mod, 6),
                "p_market_close": round(p_mkt, 6),
                "y": y_val,
                "brier_model": round((p_mod - y_val) ** 2, 6),
                "brier_market": round((p_mkt - y_val) ** 2, 6),
                "clv": round(clv, 6),
            }
        )

    for pp in captured_payload.get("player_props") or []:
        if not isinstance(pp, Mapping):
            continue
        stat_fam = str(pp.get("stat_family", "")).upper()
        if stat_fam not in ("PTS", "REB", "AST", "3PM", "PRA"):
            continue
        if pp.get("points_a") is None:
            continue
        line = float(pp["points_a"])
        player_norm = _extract_player_name_from_desc(str(pp.get("description", "")))
        p_stats = _get_player_stats(player_norm, pp)
        if not p_stats or stat_fam not in p_stats:
            continue
        actual_val = float(p_stats[stat_fam])
        if abs(actual_val - line) < 1e-9:
            continue
        side_a = str(pp.get("side_a", "over")).strip().lower()
        if side_a == "over":
            y_val = 1.0 if actual_val > line else 0.0
        elif side_a == "under":
            y_val = 1.0 if actual_val < line else 0.0
        else:
            continue
        p_mkt = float(pp["fair_prob_a"])
        p_mod = float(pp.get("p_model", p_mkt))
        clv = float(pp.get("clv", p_mod - p_mkt))
        settled.append(
            {
                **dict(pp),
                "settlement_date": settlement_date,
                "actual_stat": actual_val,
                "p_model": round(p_mod, 6),
                "p_market_close": round(p_mkt, 6),
                "y": y_val,
                "brier_model": round((p_mod - y_val) ** 2, 6),
                "brier_market": round((p_mkt - y_val) ** 2, 6),
                "clv": round(clv, 6),
            }
        )

    return settled


def settle_nba_closing_paper_ledger(
    settlement_date: Optional[str] = None,
    now_utc: Optional[datetime] = None,
    dry_run: bool = False,
    feeds_dir: Path = BRAIN_FEEDS_DIR,
    aggregate_all: bool = False,
    captured_payload: Optional[Mapping[str, Any]] = None,
    espn_scoreboard: Optional[Mapping[str, Any]] = None,
    espn_boxscores: Optional[Mapping[Any, Mapping[str, Any]]] = None,
    captures_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Free-first 07:25 UTC NBA closing-line settlement summary.
    Scopes strictly to feeds_dir / s_date / nba_pinnacle_487_closing_settled.jsonl
    unless aggregate_all=True is explicitly requested for cumulative gate checking.
    """
    ref_now = now_utc or datetime.now(timezone.utc)
    s_date = settlement_date or ((ref_now - timedelta(hours=5)) - timedelta(days=1)).strftime("%Y-%m-%d")

    settled_records: List[Dict[str, Any]] = []
    if captured_payload is not None:
        settled_records = _grade_captured_quotes_against_espn(
            captured_payload,
            settlement_date=s_date,
            espn_scoreboard=espn_scoreboard,
            espn_boxscores=espn_boxscores,
        )
        if not dry_run and settled_records:
            out_file = feeds_dir / s_date / "nba_pinnacle_487_closing_settled.jsonl"
            out_file.parent.mkdir(parents=True, exist_ok=True)
            out_file.write_text(
                "\n".join(json.dumps(r, ensure_ascii=True) for r in settled_records) + "\n",
                encoding="utf-8",
            )
    elif not dry_run:
        if feeds_dir.exists():
            if aggregate_all:
                feed_files = sorted(feeds_dir.glob("*/nba_pinnacle_487_closing_settled.jsonl"))
            else:
                target = feeds_dir / s_date / "nba_pinnacle_487_closing_settled.jsonl"
                feed_files = [target] if target.exists() else []
            for feed_file in feed_files:
                with feed_file.open("r", encoding="utf-8") as fh:
                    for line in fh:
                        s = line.strip()
                        if not s:
                            continue
                        rec = json.loads(s)
                        if bool(rec.get("pinnacle_487_priced", False)):
                            settled_records.append(rec)

        if not aggregate_all and captures_dir is not None:
            merged = merge_captured_snapshots(
                s_date, captures_dir=captures_dir, now_utc=ref_now
            )
            if merged["player_props"] or merged["game_lines"]:
                newly_settled = _grade_captured_quotes_against_espn(
                    merged,
                    settlement_date=s_date,
                    espn_scoreboard=espn_scoreboard,
                    espn_boxscores=espn_boxscores,
                )
                if newly_settled:
                    dedup: Dict[Tuple[str, ...], Dict[str, Any]] = {
                        _snapshot_dedupe_key(r): r for r in settled_records
                    }
                    for r in newly_settled:
                        dedup[_snapshot_dedupe_key(r)] = r
                    settled_records = list(dedup.values())
                    out_file = feeds_dir / s_date / "nba_pinnacle_487_closing_settled.jsonl"
                    out_file.parent.mkdir(parents=True, exist_ok=True)
                    out_file.write_text(
                        "\n".join(json.dumps(r, ensure_ascii=True) for r in settled_records) + "\n",
                        encoding="utf-8",
                    )

    return {
        "schema": "gse_nba_pinnacle_487_settlement_summary_v1",
        "settlement_date": s_date,
        "aggregate_all": bool(aggregate_all),
        "scheduled_utc": SETTLEMENT_UTC_TIME,
        "checked_at_utc": ref_now.isoformat(),
        "odds_api_required": False,
        "settlement_path": "free_first_espn",
        "dry_run": bool(dry_run),
        "settled_pinnacle_487_n": len(settled_records),
        "settled_records": settled_records,
    }


def evaluate_tier_a_promotion_gate(
    paper_records: Optional[Sequence[Mapping[str, Any]]] = None,
    live_pinnacle_487_paper_n: Optional[int] = None,
    model_brier: Optional[float] = None,
    market_brier: Optional[float] = None,
    mean_clv: Optional[float] = None,
    walsh_joshi_two_branch_passed: bool = False,
    min_n: int = MIN_LIVE_PINNACLE_487_PAPER_N,
) -> Dict[str, Any]:
    """
    Fail-closed TIER_B -> TIER_A promotion gate.

    Requires ALL of:
      1. live_pinnacle_487_paper_n >= 150
      2. model_brier < market_brier
      3. mean_clv > 0
      4. walsh_joshi_two_branch_passed == True
    """
    reb_pts_n = 0
    if paper_records is not None:
        valid = [r for r in paper_records if bool(r.get("pinnacle_487_priced", False))]
        n_eff = len(valid)
        if valid:
            reb_pts_n = sum(
                1
                for r in valid
                if str(r.get("stat_family", "")).upper() in ("REB", "PTS")
                or bool(r.get("is_reb_or_pts_priority", False))
            )
            if model_brier is None and all("p_model" in r and "y" in r for r in valid):
                model_brier = sum((float(r["p_model"]) - float(r["y"])) ** 2 for r in valid) / n_eff
            if market_brier is None and all("p_market_close" in r and "y" in r for r in valid):
                market_brier = sum((float(r["p_market_close"]) - float(r["y"])) ** 2 for r in valid) / n_eff
            if mean_clv is None and all("clv" in r for r in valid):
                mean_clv = sum(float(r["clv"]) for r in valid) / n_eff
    else:
        n_eff = int(live_pinnacle_487_paper_n or 0)

    sample_passed = n_eff >= int(min_n)
    brier_passed = (
        model_brier is not None
        and market_brier is not None
        and math.isfinite(float(model_brier))
        and math.isfinite(float(market_brier))
        and float(model_brier) < float(market_brier)
    )
    clv_passed = (
        mean_clv is not None
        and math.isfinite(float(mean_clv))
        and float(mean_clv) > 0.0
    )
    wj_passed = bool(walsh_joshi_two_branch_passed)

    rejection_reasons: List[str] = []
    if not sample_passed:
        rejection_reasons.append("INSUFFICIENT_LIVE_PINNACLE_487_N")
    if not brier_passed:
        rejection_reasons.append("MODEL_BRIER_NOT_BELOW_MARKET")
    if not clv_passed:
        rejection_reasons.append("MEAN_CLV_NOT_POSITIVE")
    if not wj_passed:
        rejection_reasons.append("WALSH_JOSHI_TWO_BRANCH_NOT_PASSED")

    all_passed = len(rejection_reasons) == 0
    return {
        "readiness_tier": TIER_A_LABEL if all_passed else TIER_B_LABEL,
        "publish_official_picks_allowed": bool(all_passed),
        "paper_ledger_only": not all_passed,
        "unlocked": bool(all_passed),
        "fail_closed": not all_passed,
        "live_pinnacle_487_paper_n": int(n_eff),
        "min_n_required": int(min_n),
        "reb_pts_priority_n": int(reb_pts_n),
        "model_brier": round(float(model_brier), 6) if model_brier is not None else None,
        "market_brier": round(float(market_brier), 6) if market_brier is not None else None,
        "mean_clv": round(float(mean_clv), 6) if mean_clv is not None else None,
        "checks": {
            "sample_n_passed": sample_passed,
            "brier_beats_market": brier_passed,
            "mean_clv_positive": clv_passed,
            "walsh_joshi_two_branch_passed": wj_passed,
        },
        "rejection_reasons": rejection_reasons,
    }


def _load_model_health_metrics(health_path: Optional[Path] = None) -> Dict[str, Any]:
    path = health_path or (DATA_CALIBRATION_DIR / "nba_model_health.json")
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def propagate_walsh_joshi_to_model_health(
    records: Sequence[Mapping[str, Any]],
    health_path: Optional[Path] = None,
    gate: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Propagate full walsh_joshi_occupancy (two_branch_passed, reb_slice, pts_slice)
    into nba_model_health.json while keeping TIER_B and publish_official_picks_allowed=False
    unless the full TIER_A gate is unlocked.
    """
    path = health_path or (DATA_CALIBRATION_DIR / "nba_model_health.json")
    health = _load_model_health_metrics(path)
    if not isinstance(health, dict):
        health = {}

    if records and all("p_model" in r and "y" in r for r in records):
        probs = np.array([float(r["p_model"]) for r in records], dtype=np.float64)
        ys = np.array([float(r["y"]) for r in records], dtype=np.float64)
        overall_wj = _compute_walsh_joshi_two_branch(probs, ys)
        reb_recs = [r for r in records if str(r.get("stat_family", "")).upper() == "REB"]
        pts_recs = [r for r in records if str(r.get("stat_family", "")).upper() == "PTS"]
        reb_slice = (
            _compute_walsh_joshi_two_branch(
                np.array([float(r["p_model"]) for r in reb_recs], dtype=np.float64),
                np.array([float(r["y"]) for r in reb_recs], dtype=np.float64),
            )
            if reb_recs
            else _compute_walsh_joshi_two_branch(np.array([], dtype=np.float64), np.array([], dtype=np.float64))
        )
        pts_slice = (
            _compute_walsh_joshi_two_branch(
                np.array([float(r["p_model"]) for r in pts_recs], dtype=np.float64),
                np.array([float(r["y"]) for r in pts_recs], dtype=np.float64),
            )
            if pts_recs
            else _compute_walsh_joshi_two_branch(np.array([], dtype=np.float64), np.array([], dtype=np.float64))
        )
    else:
        existing_wj = health.get("walsh_joshi_occupancy") or {}
        reb_pts = health.get("reb_pts_prop_calibration") or {}
        reb_slice = (
            existing_wj.get("reb_slice")
            or (reb_pts.get("REB") or {}).get("walsh_joshi_occupancy")
            or _compute_walsh_joshi_two_branch(np.array([], dtype=np.float64), np.array([], dtype=np.float64))
        )
        pts_slice = (
            existing_wj.get("pts_slice")
            or (reb_pts.get("PTS") or {}).get("walsh_joshi_occupancy")
            or _compute_walsh_joshi_two_branch(np.array([], dtype=np.float64), np.array([], dtype=np.float64))
        )
        overall_wj = dict(existing_wj) if isinstance(existing_wj, Mapping) else {}
        if "two_branch_passed" not in overall_wj:
            overall_wj = _compute_walsh_joshi_two_branch(
                np.array([], dtype=np.float64), np.array([], dtype=np.float64)
            )

    health["walsh_joshi_occupancy"] = {
        **overall_wj,
        "two_branch_passed": bool(overall_wj.get("two_branch_passed", False)),
        "reb_slice": reb_slice,
        "pts_slice": pts_slice,
    }
    promo = dict(health.get("promotion_gate") or {})
    if gate is not None:
        promo["live_pinnacle_487_paper_n"] = int(gate.get("live_pinnacle_487_paper_n", 0))
        promo["live_walsh_joshi_two_branch_passed"] = bool(overall_wj.get("two_branch_passed", False))
    health["promotion_gate"] = promo
    health["readiness_tier"] = TIER_B_LABEL
    health["publish_official_picks_allowed"] = False
    health["paper_ledger_only"] = True

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(health, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return health


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="NBA Pinnacle 487 T-15m..T-1m closing capture, 07:25 UTC settlement, and TIER_A gate check."
    )
    parser.add_argument(
        "--mode",
        choices=("capture", "settle", "gate-check"),
        required=True,
        help="Operation mode",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without writing live artifacts or requiring DB/API credentials",
    )
    parser.add_argument(
        "--date",
        default=None,
        help="Optional settlement date YYYY-MM-DD",
    )
    args = parser.parse_args(argv)

    guard = RuntimeGovernanceGuard(
        "nba_pinnacle_487_paper_loop",
        max_cost_usd=0.0,
        max_turns=20,
        timeout_seconds=480.0,
    )
    if guard.is_killed():
        print(
            json.dumps(
                {
                    "ok": True,
                    "skipped": True,
                    "reason": guard.kill_reason(),
                    "mode": args.mode,
                },
                indent=2,
            )
        )
        return 0
    guard.record_turn(cost_usd=0.0, turns=1)

    if args.mode == "capture":
        res = capture_pinnacle_487_closing_lines(dry_run=bool(args.dry_run))
        print(json.dumps({k: v for k, v in res.items() if k not in ("player_props", "game_lines")}, indent=2))
        return 0

    if args.mode == "settle":
        res = settle_nba_closing_paper_ledger(
            settlement_date=args.date,
            dry_run=bool(args.dry_run),
            captures_dir=DATA_ENGINE_NBA_DIR,
        )
        print(json.dumps({k: v for k, v in res.items() if k != "settled_records"}, indent=2))
        return 0

    health = _load_model_health_metrics()
    promo = health.get("promotion_gate") or {}
    if not args.dry_run:
        try:
            settle_nba_closing_paper_ledger(
                settlement_date=args.date,
                dry_run=False,
                captures_dir=DATA_ENGINE_NBA_DIR,
            )
        except Exception as settle_exc:
            sys.stderr.write(f"Pre-gate settle warning: {type(settle_exc).__name__}\n")
    settled = settle_nba_closing_paper_ledger(
        settlement_date=args.date,
        dry_run=bool(args.dry_run),
        aggregate_all=True,
        captures_dir=DATA_ENGINE_NBA_DIR,
    )
    records = settled["settled_records"]
    wj_passed = False
    if records and all("p_model" in r and "y" in r for r in records):
        probs = np.array([float(r["p_model"]) for r in records], dtype=np.float64)
        ys = np.array([float(r["y"]) for r in records], dtype=np.float64)
        wj = _compute_walsh_joshi_two_branch(probs, ys)
        wj_passed = bool(wj["two_branch_passed"])

    gate = evaluate_tier_a_promotion_gate(
        paper_records=records if records else None,
        live_pinnacle_487_paper_n=int(promo.get("live_pinnacle_487_paper_n", 0)),
        model_brier=promo.get("walkforward_fused_brier_ml") if not records else None,
        market_brier=promo.get("walkforward_market_brier_ml") if not records else None,
        mean_clv=None,
        walsh_joshi_two_branch_passed=wj_passed,
    )
    if not args.dry_run:
        propagate_walsh_joshi_to_model_health(records, gate=gate)
    print(json.dumps(gate, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
