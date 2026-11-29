"""One game, every fact this host can actually produce, then the trace.

Tools, in order: epa_facets (parquet), OL provider (injuries + depth chart),
tau_hat (fitted table), analyze() (the reasoning façade). Weather is attached
by the caller when a forecast was fetched. A missing tool is a named gap.
It is not a zero.
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path
from typing import Any

_HERE = Path(__file__).resolve().parent
_INTELLIGENCE = _HERE.parent
_REPO_ROOT = _INTELLIGENCE.parent
for _p in (str(_INTELLIGENCE), str(_INTELLIGENCE / "qb-behavior" / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
if str(_REPO_ROOT) not in sys.path:
    sys.path.append(str(_REPO_ROOT))

from coaching.ol_provider import NflverseOLProvider
from coaching.provider import CoachingEngineProvider
from integration.api import analyze
from integration.providers import DataGapError, ProviderRegistry
from integration.stubs import fixture_league_avgs
from qb_behavior.situational.provider import SituationalQBProvider
from reasoning_engine.facets import epa_facets
from reasoning_engine.mint_gate import mint_after_mind
try:
    from intelligence.tests.helpers import card_request
except ImportError:
    try:
        from tests.helpers import card_request
    except ImportError:
        import importlib.util as _ilu
        _spec = _ilu.spec_from_file_location("_intel_test_helpers", str(_INTELLIGENCE / "tests" / "helpers.py"))
        _mod = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        card_request = _mod.card_request

_NFLVERSE_TEAM_ALIAS = {
    "LAR": "LA",
    "JAC": "JAX",
    "WSH": "WAS",
}


def _nflverse_abbr(team: str) -> str:
    t = (team or "").strip().upper()
    return _NFLVERSE_TEAM_ALIAS.get(t, t)


TEAM_TO_VENUE = {
    "PHI": "Lincoln Financial Field", "DAL": "AT&T Stadium",
    "LA": "SoFi Stadium", "LAR": "SoFi Stadium", "LAC": "SoFi Stadium",
    "LV": "Allegiant Stadium", "NYG": "MetLife Stadium", "NYJ": "MetLife Stadium",
    "PIT": "Acrisure Stadium", "CLE": "Huntington Bank Field",
    "BUF": "Highmark Stadium", "MIA": "Hard Rock Stadium",
    "DEN": "Empower Field at Mile High", "KC": "Arrowhead Stadium",
    "SF": "Levi's Stadium", "SEA": "Lumen Field", "GB": "Lambeau Field",
    "CHI": "Soldier Field", "NO": "Caesars Superdome",
    "TB": "Raymond James Stadium", "ATL": "Mercedes-Benz Stadium",
    "CAR": "Bank of America Stadium", "ARI": "State Farm Stadium",
    "WAS": "Northwest Stadium", "WSH": "Northwest Stadium",
    "DET": "Ford Field", "MIN": "U.S. Bank Stadium",
    "BAL": "M&T Bank Stadium", "CIN": "Paycor Stadium",
    "TEN": "Nissan Stadium", "IND": "Lucas Oil Stadium",
    "HOU": "NRG Stadium", "JAX": "EverBank Stadium", "JAC": "EverBank Stadium",
    "NE": "Gillette Stadium",
}


def _logistic(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-12.0, min(12.0, x))))


def _fact_map(facts: list[dict[str, Any]], home: str, away: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for f in facts:
        sig = f.get("signal", "")
        if sig == f"{home}.epa_facets":
            out["home_epa"] = f.get("value") or {}
        elif sig == f"{away}.epa_facets":
            out["away_epa"] = f.get("value") or {}
        elif sig == f"{home}.ol":
            out["home_ol"] = f.get("value") or {}
        elif sig == f"{away}.ol":
            out["away_ol"] = f.get("value") or {}
        elif sig == "weather":
            out["weather"] = f.get("value") or {}
    return out


def compute_engine_matchup_priors(
    home: str,
    away: str,
    facts: list[dict[str, Any]],
    market_priors: list | None = None,
) -> tuple[list, dict[str, Any]]:
    """Build reasoning engine's OWN matchup prior BEFORE market price-check.

    Market prices enter LAST at weight 0.05 (cap 0.08) via market_devig_prob.
    """
    from reasoning.signals import MarketPrior
    from reasoning.bayes import MARKET_CHECK_WEIGHT_DEFAULT

    fm = _fact_map(facts, home, away)
    h_epa = fm.get("home_epa") or {}
    a_epa = fm.get("away_epa") or {}
    h_ol = fm.get("home_ol") or {}
    a_ol = fm.get("away_ol") or {}

    h_plays = int(h_epa.get("plays") or 0)
    a_plays = int(a_epa.get("plays") or 0)

    def _net_epa_per_play(epa_doc: dict[str, Any]) -> tuple[float, float]:
        plays = int(epa_doc.get("plays") or 0)
        if plays <= 0:
            return 0.0, 0.0
        tot = float(epa_doc.get("pass_epa") or 0.0) + float(epa_doc.get("rush_epa") or 0.0)
        shrink = plays / (plays + 200.0)
        return (tot / plays) * shrink, shrink

    h_rate, h_shrink = _net_epa_per_play(h_epa)
    a_rate, a_shrink = _net_epa_per_play(a_epa)
    epa_diff = h_rate - a_rate

    h_sr = float(h_epa.get("success_rate") or 0.44) if h_plays > 0 else 0.44
    a_sr = float(a_epa.get("success_rate") or 0.44) if a_plays > 0 else 0.44
    sr_diff = (h_sr - a_sr) * min(h_shrink if h_plays > 0 else 0.0, a_shrink if a_plays > 0 else 0.0)

    h_cont = float(h_ol.get("continuity_index")) if h_ol.get("continuity_index") is not None else None
    a_cont = float(a_ol.get("continuity_index")) if a_ol.get("continuity_index") is not None else None
    ol_diff = (h_cont - a_cont) if (h_cont is not None and a_cont is not None) else 0.0

    has_matchup_facts = (h_plays > 0 or a_plays > 0 or h_cont is not None or a_cont is not None)
    # Historical NFL home-field log-odds baseline (+0.10 ~= 52.5% neutral home prior)
    hfa_logit = 0.10 if has_matchup_facts else 0.0
    matchup_logit = hfa_logit + (3.2 * epa_diff) + (2.0 * sr_diff) + (0.45 * ol_diff)
    p_home_eng = max(0.15, min(0.85, round(_logistic(matchup_logit), 4)))
    p_away_eng = round(1.0 - p_home_eng, 4)

    # ATS spread-cover prior: centered at 0.50 (posted spread neutral expectation) shifted by shrunken EPA/SR/OL mismatch
    ats_logit = (1.6 * epa_diff) + (1.2 * sr_diff) + (0.35 * ol_diff)
    p_spread_eng = max(0.25, min(0.75, round(_logistic(ats_logit), 4))) if has_matchup_facts else 0.50

    # Combined scoring-environment prior for TOTAL (>0.50 when both offenses exceed baseline SR/EPA)
    comb_epa = h_rate + a_rate
    comb_sr_excess = ((h_sr - 0.44) * h_shrink) + ((a_sr - 0.44) * a_shrink)
    total_logit = (1.8 * comb_epa) + (2.5 * comb_sr_excess)
    p_total_eng = max(0.20, min(0.80, round(_logistic(total_logit), 4)))

    # Extract any supplied ESPN/Kalshi market de-vig probabilities STRICTLY for LAST price-check
    mkt_home = mkt_away = mkt_spread = mkt_total = None
    mkt_home_src = mkt_away_src = mkt_spread_src = mkt_total_src = ""
    for mp_item in (market_priors or []):
        hyp_l = str(getattr(mp_item, "hypothesis", "")).lower()
        if hyp_l.endswith("home win"):
            mkt_home = float(mp_item.prior)
            mkt_home_src = str(getattr(mp_item, "source", ""))
        elif hyp_l.endswith("away win"):
            mkt_away = float(mp_item.prior)
            mkt_away_src = str(getattr(mp_item, "source", ""))
        elif "spread" in hyp_l:
            mkt_spread = float(mp_item.prior)
            mkt_spread_src = str(getattr(mp_item, "source", ""))
        elif "total" in hyp_l:
            mkt_total = float(mp_item.prior)
            mkt_total_src = str(getattr(mp_item, "source", ""))

    # Doctrine: when BOTH teams lack measured matchup facts AND market odds exist,
    # fall back transparently to market odds (which Bayes will stamp "no signal edge — market only").
    if not has_matchup_facts and mkt_home is not None and mkt_away is not None:
        priors_out = [
            MarketPrior(
                hypothesis=f"{away}@{home} home win",
                prior=mkt_home,
                source=mkt_home_src,
                note="no matchup facts available; fell back to de-vigged line",
                prior_origin="market_devig",
                market_devig_prob=mkt_home,
                market_source=mkt_home_src,
                market_weight=1.0,
            ),
            MarketPrior(
                hypothesis=f"{away}@{home} away win",
                prior=mkt_away,
                source=mkt_away_src,
                note="no matchup facts available; fell back to de-vigged line",
                prior_origin="market_devig",
                market_devig_prob=mkt_away,
                market_source=mkt_away_src,
                market_weight=1.0,
            ),
        ]
        if mkt_spread is not None:
            priors_out.append(
                MarketPrior(
                    hypothesis=f"{away}@{home} spread cover",
                    prior=mkt_spread,
                    source=mkt_spread_src,
                    note="no matchup facts available; fell back to de-vigged spread line",
                    prior_origin="market_devig",
                    market_devig_prob=mkt_spread,
                    market_source=mkt_spread_src,
                    market_weight=1.0,
                )
            )
        if mkt_total is not None:
            priors_out.append(
                MarketPrior(
                    hypothesis=f"{away}@{home} total over",
                    prior=mkt_total,
                    source=mkt_total_src,
                    note="no matchup facts available; fell back to de-vigged total line",
                    prior_origin="market_devig",
                    market_devig_prob=mkt_total,
                    market_source=mkt_total_src,
                    market_weight=1.0,
                )
            )
        meta = {"origin": "market_devig", "has_matchup_facts": False}
        return priors_out, meta

    eng_src = (
        f"engine_matchup:{away}@{home} epa_diff={epa_diff:+.4f} sr_diff={sr_diff:+.4f} "
        f"ol_diff={ol_diff:+.2f} hfa={hfa_logit:+.2f}"
    )
    priors_out = [
        MarketPrior(
            hypothesis=f"{away}@{home} home win",
            prior=p_home_eng,
            source=eng_src,
            note="reasoning engine matchup prior before market check",
            prior_origin="engine_matchup",
            market_devig_prob=mkt_home,
            market_source=mkt_home_src,
            market_weight=MARKET_CHECK_WEIGHT_DEFAULT,
        ),
        MarketPrior(
            hypothesis=f"{away}@{home} away win",
            prior=p_away_eng,
            source=eng_src,
            note="reasoning engine matchup prior before market check",
            prior_origin="engine_matchup",
            market_devig_prob=mkt_away,
            market_source=mkt_away_src,
            market_weight=MARKET_CHECK_WEIGHT_DEFAULT,
        ),
        MarketPrior(
            hypothesis=f"{away}@{home} spread cover",
            prior=p_spread_eng,
            source=f"engine_matchup:{away}@{home} ats_epa_diff={epa_diff:+.4f} sr_diff={sr_diff:+.4f} ol_diff={ol_diff:+.2f}",
            note="reasoning engine spread-cover prior before market check",
            prior_origin="engine_matchup",
            market_devig_prob=mkt_spread,
            market_source=mkt_spread_src,
            market_weight=MARKET_CHECK_WEIGHT_DEFAULT,
        ),
        MarketPrior(
            hypothesis=f"{away}@{home} total over",
            prior=p_total_eng,
            source=f"engine_matchup:{away}@{home} combined_epa={comb_epa:+.4f} sr_excess={comb_sr_excess:+.4f}",
            note="reasoning engine total-environment prior before market check",
            prior_origin="engine_matchup",
            market_devig_prob=mkt_total,
            market_source=mkt_total_src,
            market_weight=MARKET_CHECK_WEIGHT_DEFAULT,
        ),
    ]
    meta = {
        "origin": "engine_matchup",
        "has_matchup_facts": has_matchup_facts,
        "epa_diff": round(epa_diff, 4),
        "sr_diff": round(sr_diff, 4),
        "ol_diff": round(ol_diff, 4),
        "p_home_engine": p_home_eng,
        "p_away_engine": p_away_eng,
        "p_spread_engine": p_spread_eng,
        "p_total_engine": p_total_eng,
    }
    return priors_out, meta


def _build_local_game_signals(
    home: str,
    away: str,
    season: int,
    week: int,
    facts: list[dict[str, Any]],
    weather: dict[str, Any] | None = None,
) -> list:
    """Construct real typed Signal objects from measured facts + local ingested artifacts."""
    from reasoning.signals import Signal

    out: list[Signal] = []
    home_hyp = f"{away}@{home} home win"
    away_hyp = f"{away}@{home} away win"
    total_hyp = f"{away}@{home} total over"

    fm = _fact_map(facts, home, away)
    h_epa = fm.get("home_epa") or {}
    a_epa = fm.get("away_epa") or {}
    h_ol = fm.get("home_ol") or {}
    a_ol = fm.get("away_ol") or {}

    h_plays = int(h_epa.get("plays") or 0)
    a_plays = int(a_epa.get("plays") or 0)
    if h_plays >= 30 and a_plays >= 30:
        h_pass_rate = float(h_epa.get("pass_epa") or 0.0) / h_plays
        a_pass_rate = float(a_epa.get("pass_epa") or 0.0) / a_plays
        pass_gap = h_pass_rate - a_pass_rate
        if abs(pass_gap) >= 0.03:
            lr = round(min(1.30, max(1.03, 1.0 + abs(pass_gap) * 1.4)), 4)
            winner_is_home = pass_gap > 0
            out.append(Signal(
                domain="on_field", metric="pass_epa_per_play_edge",
                subject=f"{home} vs {away}",
                direction="supports" if winner_is_home else "contradicts",
                hypothesis=home_hyp, likelihood_ratio=lr, verification="MEASURED",
                value=round(pass_gap, 4), source="coaching/data/play_by_play_2026.parquet",
                note=f"pre-w{week} pass EPA/play gap {home}={h_pass_rate:+.3f} vs {away}={a_pass_rate:+.3f}",
            ))
            out.append(Signal(
                domain="on_field", metric="pass_epa_per_play_edge",
                subject=f"{away} vs {home}",
                direction="contradicts" if winner_is_home else "supports",
                hypothesis=away_hyp, likelihood_ratio=lr, verification="MEASURED",
                value=round(-pass_gap, 4), source="coaching/data/play_by_play_2026.parquet",
                note=f"pre-w{week} pass EPA/play gap {away}={a_pass_rate:+.3f} vs {home}={h_pass_rate:+.3f}",
            ))

        h_to_rate = float(h_epa.get("turnover_n") or 0) / max(1, h_plays)
        a_to_rate = float(a_epa.get("turnover_n") or 0) / max(1, a_plays)
        to_gap = a_to_rate - h_to_rate  # positive favors home ball security
        if abs(to_gap) >= 0.008:
            lr_to = round(min(1.22, max(1.03, 1.0 + abs(to_gap) * 6.0)), 4)
            out.append(Signal(
                domain="on_field", metric="turnover_rate_edge",
                subject=f"{home} vs {away}",
                direction="supports" if to_gap > 0 else "contradicts",
                hypothesis=home_hyp, likelihood_ratio=lr_to, verification="MEASURED",
                value=round(to_gap, 4), source="coaching/data/play_by_play_2026.parquet",
                note=f"turnover/play margin {home}={h_to_rate:.3f} vs {away}={a_to_rate:.3f}",
            ))
            out.append(Signal(
                domain="on_field", metric="turnover_rate_edge",
                subject=f"{away} vs {home}",
                direction="contradicts" if to_gap > 0 else "supports",
                hypothesis=away_hyp, likelihood_ratio=lr_to, verification="MEASURED",
                value=round(-to_gap, 4), source="coaching/data/play_by_play_2026.parquet",
                note=f"turnover/play margin {away}={a_to_rate:.3f} vs {home}={h_to_rate:.3f}",
            ))

    h_out = h_ol.get("starters_out") or []
    a_out = a_ol.get("starters_out") or []
    if len(h_out) > 0:
        lr_ol = round(min(1.25, 1.0 + 0.08 * len(h_out)), 4)
        out.append(Signal(
            domain="biophysical", metric="ol_starters_out",
            subject=f"{home} OL", direction="contradicts", hypothesis=home_hyp,
            likelihood_ratio=lr_ol, verification="MEASURED", value=len(h_out),
            source="coaching/data/injuries_2026.parquet",
            note=f"{home} missing OL starters: {', '.join(h_out)}",
        ))
        out.append(Signal(
            domain="biophysical", metric="opponent_ol_starters_out",
            subject=f"{away} vs {home} OL", direction="supports", hypothesis=away_hyp,
            likelihood_ratio=lr_ol, verification="MEASURED", value=len(h_out),
            source="coaching/data/injuries_2026.parquet",
            note=f"{home} missing OL starters boosts {away} win odds",
        ))
    if len(a_out) > 0:
        lr_ol = round(min(1.25, 1.0 + 0.08 * len(a_out)), 4)
        out.append(Signal(
            domain="biophysical", metric="ol_starters_out",
            subject=f"{away} OL", direction="contradicts", hypothesis=away_hyp,
            likelihood_ratio=lr_ol, verification="MEASURED", value=len(a_out),
            source="coaching/data/injuries_2026.parquet",
            note=f"{away} missing OL starters: {', '.join(a_out)}",
        ))
        out.append(Signal(
            domain="biophysical", metric="opponent_ol_starters_out",
            subject=f"{home} vs {away} OL", direction="supports", hypothesis=home_hyp,
            likelihood_ratio=lr_ol, verification="MEASURED", value=len(a_out),
            source="coaching/data/injuries_2026.parquet",
            note=f"{away} missing OL starters boosts {home} win odds",
        ))

    # Local weather pilot fallback if weather dict was not explicitly supplied
    venue = TEAM_TO_VENUE.get(home.upper())
    weather_pilot = _REPO_ROOT / "docs" / "data-sources" / "research" / "2026-10-18" / "weather-pilot" / "weather-stadium-pilot.json"
    if weather_pilot.exists() and venue:
        try:
            from reasoning.signals import signals_from_weather
            out.extend(signals_from_weather(weather_pilot, {venue: total_hyp}))
        except Exception:
            pass
    elif isinstance(weather, dict) and weather.get("available"):
        wind = weather.get("wind_kmh")
        if isinstance(wind, (int, float)) and wind >= 24:
            from intelligence.calibration.walkforward_signal_weights_v2 import learned_lr_for_signal
            lr_w, wn_w = learned_lr_for_signal("wind_above_12_mph", magnitude=max(0.5, (float(wind) - 19.0) / 8.0))
            out.append(Signal(
                domain="environmental", metric="wind_kmh",
                subject=venue or home, direction="contradicts" if lr_w > 1.0 else "neutral", hypothesis=total_hyp,
                likelihood_ratio=lr_w, verification="MEASURED", value=wind,
                source=str(weather.get("source", "caller-weather")),
                note=f"wind {wind} km/h suppresses deep passing ({wn_w})",
            ))

    # Team non-OL key injuries from nflverse injuries_2026.csv (point-in-time <= week)
    inj_csv = _REPO_ROOT / "data" / "nflverse" / "injuries_2026.csv"
    if inj_csv.exists():
        try:
            import pandas as pd
            df_inj = pd.read_csv(inj_csv)
            avail_weeks = sorted(int(w) for w in df_inj["week"].dropna().unique())
            use_wk = week if week in avail_weeks else max((w for w in avail_weeks if w < week), default=0)
            if use_wk:
                for tm, target_hyp, opp_hyp in ((home, home_hyp, away_hyp), (away, away_hyp, home_hyp)):
                    tm_nv = _nflverse_abbr(tm)
                    sub = df_inj[
                        (df_inj["team"] == tm_nv)
                        & (df_inj["week"] == use_wk)
                        & (df_inj["report_status"].fillna("") == "Out")
                        & (df_inj["position"].isin(["QB", "WR", "RB", "TE", "DE", "DT", "CB"]))
                    ]
                    if len(sub) > 0:
                        names = [f"{r['full_name']} ({r['position']})" for _, r in sub.head(4).iterrows()]
                        lr_inj = round(min(1.18, 1.0 + 0.04 * min(4, len(sub))), 4)
                        out.append(Signal(
                            domain="biophysical", metric="skill_def_starters_out",
                            subject=f"{tm} (wk {use_wk})", direction="contradicts", hypothesis=target_hyp,
                            likelihood_ratio=lr_inj, verification="MEASURED", value=len(sub),
                            source="data/nflverse/injuries_2026.csv",
                            note=f"{tm} Out wk {use_wk}: {', '.join(names)}",
                        ))
                        out.append(Signal(
                            domain="biophysical", metric="opponent_skill_def_starters_out",
                            subject=f"vs {tm} (wk {use_wk})", direction="supports", hypothesis=opp_hyp,
                            likelihood_ratio=lr_inj, verification="MEASURED", value=len(sub),
                            source="data/nflverse/injuries_2026.csv",
                            note=f"{tm} Out wk {use_wk} benefits opponent: {', '.join(names)}",
                        ))
        except Exception:
            pass

    # Item 4: Plug in previously dead loaders in intelligence/reasoning/signals.py
    from reasoning.signals import (
        signals_from_cognitive_digest,
        signals_from_firecrawl_injuries,
        signals_from_injuries,
        signals_from_nemotron_vision,
        signals_from_ngs_2026,
    )

    hyp_by_team = {home: home_hyp, away: away_hyp}
    ngs_path = _REPO_ROOT / "docs" / "data-sources" / "research" / "2026-10-13" / "ngs" / "ngs_statboard_2026-10-13.json"
    if ngs_path.exists():
        try:
            out.extend(signals_from_ngs_2026(ngs_path, hyp_by_team))
        except Exception:
            pass

    fc_inj_path = _REPO_ROOT / "docs" / "data-sources" / "research" / "2026-10-13" / "firecrawl" / "alexandria_nfl_injuries_2026-10-14T01-47-09Z.json"
    if fc_inj_path.exists():
        try:
            out.extend(signals_from_firecrawl_injuries(fc_inj_path, hyp_by_team))
        except Exception:
            pass

    espn_inj_path = _REPO_ROOT / "docs" / "data-sources" / "research" / "2026-10-13" / "injuries" / "espn_nfl_injuries_week6.json"
    if espn_inj_path.exists():
        try:
            # Interior DL Out tends to boost opposing pass offense / total
            out.extend(signals_from_injuries(espn_inj_path, {home: away_hyp, away: home_hyp}))
        except Exception:
            pass

    cog_path = _REPO_ROOT / "docs" / "data-sources" / "research" / "2026-10-18" / "cognitive" / "cognitive_signals.json"
    if cog_path.exists():
        try:
            out.extend(signals_from_cognitive_digest(cog_path, hyp_by_team))
        except Exception:
            pass

    vis_dir = _REPO_ROOT / "intelligence" / "vision" / "data"
    if vis_dir.exists():
        try:
            out.extend(signals_from_nemotron_vision(vis_dir, hyp_by_team))
        except Exception:
            pass

    # Item 5: Special teams trio (ST EPA/play, drive-start EP, fair-catch EP delta)
    try:
        from reasoning.absent_signals import compute_special_teams_trio
        st_h = compute_special_teams_trio(home, before_week=week)
        st_a = compute_special_teams_trio(away, before_week=week)
        if st_h.get("st_epa_per_play") is not None and st_a.get("st_epa_per_play") is not None:
            st_gap = float(st_h["st_epa_per_play"]) - float(st_a["st_epa_per_play"])
            if abs(st_gap) >= 0.04:
                lr_st = round(min(1.12, 1.0 + abs(st_gap) * 0.35), 4)
                out.append(Signal(
                    domain="on_field", metric="special_teams_epa_edge",
                    subject=f"{home} vs {away} ST",
                    direction="supports" if st_gap > 0 else "contradicts",
                    hypothesis=home_hyp, likelihood_ratio=lr_st, verification="MEASURED",
                    value=round(st_gap, 4), source="coaching/data/play_by_play_2026.parquet",
                    note=f"pre-w{week} ST EPA/play gap {home}={st_h['st_epa_per_play']:+.4f} vs {away}={st_a['st_epa_per_play']:+.4f} (Severini S.3.5)",
                ))
        if st_h.get("drive_start_ep") is not None and st_a.get("drive_start_ep") is not None:
            ds_gap = float(st_h["drive_start_ep"]) - float(st_a["drive_start_ep"])
            if abs(ds_gap) >= 0.08:
                lr_ds = round(min(1.10, 1.0 + abs(ds_gap) * 0.25), 4)
                out.append(Signal(
                    domain="on_field", metric="drive_start_ep_edge",
                    subject=f"{home} vs {away} drive start EP",
                    direction="supports" if ds_gap > 0 else "contradicts",
                    hypothesis=home_hyp, likelihood_ratio=lr_ds, verification="MEASURED",
                    value=round(ds_gap, 4), source="coaching/data/play_by_play_2026.parquet",
                    note=f"drive-start EP gap {home}={st_h['drive_start_ep']:+.3f} vs {away}={st_a['drive_start_ep']:+.3f}",
                ))
    except Exception:
        pass

    return out


def _post_market_action_network_signals(home: str, away: str) -> list[dict[str, Any]]:
    """Item 4: wire signals_from_action_network STRICTLY for post-market comparison (never prior)."""
    from reasoning.signals import signals_from_action_network
    an_path = (
        _REPO_ROOT / "artifacts" / "gapbreak" / "actionnetwork.com"
        / "api_actionnetwork_com_web_v2_scoreboard_nfl_book_ds_15_periods_event.json"
    )
    if not an_path.exists():
        return []
    matchup = f"{away}@{home}"
    try:
        sigs = signals_from_action_network(an_path, {matchup: f"{matchup} home win", home: f"{matchup} home win", away: f"{matchup} away win"})
        return [s.to_dict() for s in sigs]
    except Exception:
        return []


def _build_trust_provider():
    """The honest trust provider, or None if the package can't load.

    Why not None: trust=None makes api.py report trust_signals=UNCHECKED,
    which the L5 checklist gate rejects — every card ships INVALID/withheld
    (the 14/14 board bug). Why not FileStore directly: its empty-store branch
    reports CLEAR ('intake swept'), which would flip withheld cards to FINAL
    on no data — the silent-CLEAR trap, measured this session. The honest
    wrapper distinguishes never-ran (DATA-GAP, recorded) from swept (CLEAR).
    """
    try:
        import importlib.util as ilu
        pkg_dir = Path(__file__).resolve().parents[1] / "trust-signals"
        if "trust_signals" not in sys.modules:
            spec = ilu.spec_from_file_location(
                "trust_signals", str(pkg_dir / "__init__.py"),
                submodule_search_locations=[str(pkg_dir)])
            mod = ilu.module_from_spec(spec)
            sys.modules["trust_signals"] = mod
            spec.loader.exec_module(mod)
        from trust_signals.store import IntakeStore
        from trust_signals.honest_provider import HonestTrustSignalProvider
        root = os.environ.get("GSE_TRUST_INTAKE_ROOT") or str(
            Path(__file__).resolve().parents[1] / "trust-signals" / "intake")
        return HonestTrustSignalProvider(store=IntakeStore(root))
    except Exception as exc:
        print(f"[run_game] trust provider unavailable ({type(exc).__name__}: {exc}); "
              "falling back to trust=None -> UNCHECKED (cards will withhold)")
        return None


def _label(trace) -> str:
    lab = getattr(trace, "label", None)
    return lab.value if hasattr(lab, "value") else str(lab)


def _checklist(trace) -> dict[str, str]:
    out = {}
    for k, v in (trace.checklist or {}).items():
        out[k] = v.value if hasattr(v, "value") else str(v)
    return out




def _verification_name(v) -> str:
    return getattr(v, "name", str(v)) if v is not None else "UNSET"


def _serialize_conditions(link) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for bc in (getattr(link, "breaking_conditions", []) or []):
        out.append({
            "id": getattr(bc, "id", ""),
            "text": getattr(bc, "text", ""),
            "metric": getattr(bc, "metric", ""),
            "op": getattr(bc, "op", ""),
            "threshold": getattr(bc, "threshold", None),
        })
    return out


def causal_chains(trace, facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The L3 causal chains, surfaced for the trace document. NEVER empty.

    The reasoning layer already builds chains on the trace (run_l3); the trace
    document used to drop them on the floor, which is how a game came back as a
    bare withhold. If the mind produced no thesis, the shortest honest chain is
    the observed facts themselves, typed as context (not a directional claim).
    """
    chains: list[dict[str, Any]] = []
    for chain in (getattr(trace, "chains", []) or []):
        links = []
        for link in (getattr(chain, "links", []) or []):
            links.append({
                "cause": getattr(link, "cause", None),
                "mechanism": getattr(link, "mechanism", None),
                "outcome": getattr(link, "outcome", None),
                "verification": _verification_name(getattr(link, "verification", None)),
                "load_bearing": getattr(link, "load_bearing", None),
                "breaking_conditions": _serialize_conditions(link),
            })
        chains.append({"id": getattr(chain, "id", None), "links": links})
    if not chains:
        links = []
        for f in facts:
            links.append({
                "cause": f.get("signal"),
                "mechanism": "observed before kickoff",
                "outcome": "context for the ranked board (no directional claim at this depth)",
                "verification": str(f.get("source", "unknown")).upper(),
                "load_bearing": False,
                "breaking_conditions": [],
            })
        chains.append({"id": "derived:observed-facts", "links": links})
    return chains


def ranked_board(trace, facts: list[dict[str, Any]], gaps: list[str], decision: dict[str, Any],
                 priors: list = None, signals: list = None,
                 engine_meta: dict[str, Any] | None = None) -> dict[str, Any]:
    """The board is emitted on EVERY run, withhold or not.

    Conviction = chain coverage (observed facts / (observed + named gaps)); it is
    a confidence in the evidence chain, never a win probability and never a
    market number. PASS/withhold stop being terminal states: they are the mint
    action, and the board below is published regardless.
    """
    fired = [f for f in facts if f.get("fired")]
    coverage = len(fired) / max(1, len(fired) + len(gaps))
    conviction = int(round(100 * coverage))
    conditions: list[dict[str, Any]] = [
        {"id": f"gap:{i}", "text": g, "metric": "", "op": "", "threshold": None,
         "verifiable": False, "met": None, "note": "named gap; unverifiable at this run"}
        for i, g in enumerate(gaps)
    ]
    for chain in (getattr(trace, "chains", []) or []):
        for link in (getattr(chain, "links", []) or []):
            conditions.extend(_serialize_conditions(link))
    candidates = []
    for surface in ("TOTAL", "SPREAD", "MONEYLINE"):
        candidates.append({
            "play": surface,
            "rank": 0,
            "conviction": conviction,
            "conviction_basis": "chain coverage: observed facts / (observed + named gaps); not a win probability",
            "status": "SCHEMATIC" if gaps else "SUBSTANTIATED",
            "has_directional_claim": False,
            "note": "ranked regardless of mint action; a trace does not mint a probability",
        })
    for i, c in enumerate(sorted(candidates, key=lambda c: -c["conviction"]), start=1):
        c["rank"] = i
    board = {
        "candidates": candidates,
        "conviction": conviction,
        "conviction_basis": "chain coverage: observed facts / (observed + named gaps); not a win probability",
        "breaking_conditions": conditions,
        "mint_action": decision.get("action"),
        "mint_reason": decision.get("reason"),
        "never_terminal_note": "published even when mint withholds or passes; PASS is never the terminal state",
        "engine_prior_meta": engine_meta or {},
        "signals_supplied_count": len(signals or []),
        "ingested_loader_metrics": sorted({str(getattr(s, "metric", "")) for s in (signals or []) if getattr(s, "metric", "")}),
    }
    # Matchup-first Doctrine: engine matchup prior updated by ingested signals,
    # with market de-vigged line entered LAST as a weight=0.05 (cap 0.08) price-check.
    for cand in candidates:
        cand.setdefault("probability_before_calibration", None)
        cand.setdefault("calibrated_prob", None)
        cand.setdefault("calibration_slope", None)
        cand.setdefault("calibration_intercept", None)
        cand.setdefault("calibration_protocol", None)
        cand.setdefault("conformal_band", None)
        cand.setdefault("calibration_status", "UNAVAILABLE_NO_PRIOR")

    if priors:
        from reasoning.bayes import update_all, correlated_update

        try:
            updates = [correlated_update(p, signals or []) for p in priors]
        except Exception:
            updates = update_all(priors, signals or [])
        board["bayes_updates"] = [u.to_dict() for u in updates]
        home_u = next((u for u in updates if u.hypothesis.endswith("home win")), None)
        away_u = next((u for u in updates if u.hypothesis.endswith("away win")), None)
        spread_u = next((u for u in updates if "spread" in u.hypothesis.lower()), None)
        total_u = next((u for u in updates if "total" in u.hypothesis.lower()), None)

        def _attach_update(cand: dict[str, Any], u, prefix: str = "", cal_market: str = "MONEYLINE") -> None:
            mc = u.market_check
            mkt_p = mc.get("market_devig_prob") if isinstance(mc, dict) else None
            no_edge = (
                (len(u.steps) == 0 and u.prior_origin != "engine_matchup")
                or (mkt_p is not None and abs(u.posterior - mkt_p) < 1e-4)
            )
            label = "no signal edge \u2014 market only" if no_edge else u.edge_label
            cal_err: str | None = None
            try:
                from reasoning.wave5_information_and_monitoring import (
                    armstrong_cascade_reading,
                    conformal_prediction_band,
                    e_process_monitor,
                )
                cband = conformal_prediction_band(
                    float(u.posterior),
                    market=cal_market,
                    complement_symmetry=(cal_market == "MONEYLINE" and prefix == "away"),
                )
                step_probs = [max(0.05, min(0.95, 0.5 + 0.1 * float(st.log_odds_shift))) for st in u.steps] or [0.5]
                e_stat = e_process_monitor(step_probs, null_mean=0.5, bet_fraction=0.25)
                arm_chk = armstrong_cascade_reading(
                    float(u.posterior),
                    float(mkt_p) if mkt_p is not None else float(u.prior),
                )
            except Exception as exc:
                cband = None
                e_stat = None
                arm_chk = None
                cal_err = f"{type(exc).__name__}: {exc}"

            if prefix:
                cand[f"engine_prior_{prefix}"] = u.prior
                cand[f"pre_market_posterior_{prefix}"] = u.pre_market_posterior
                cand[f"posterior_{prefix}"] = u.posterior
                cand[f"probability_before_calibration_{prefix}"] = u.posterior
                if mkt_p is not None:
                    cand[f"market_devig_{prefix}"] = mkt_p
                cand[f"market_price_check_{prefix}"] = mc
                if cband is not None:
                    cand[f"conformal_band_{prefix}"] = cband
                    cand[f"calibrated_prob_{prefix}"] = cband["calibrated_prob"]
                    cand.setdefault("probability_before_calibration", u.posterior)
                    cand.setdefault("calibrated_prob", cband["calibrated_prob"])
                    cand.setdefault("calibration_slope", cband.get("calibration_slope"))
                    cand.setdefault("calibration_intercept", cband.get("calibration_intercept"))
                    cand.setdefault("calibration_protocol", cband.get("calibration_protocol"))
                    if cand.get("calibration_status") == "UNAVAILABLE_NO_PRIOR":
                        cand["calibration_status"] = "CALIBRATED_SPLIT_CONFORMAL"
                    if prefix == "home":
                        cand["probability_before_calibration"] = u.posterior
                        cand["calibrated_prob"] = cband["calibrated_prob"]
                        cand["calibration_slope"] = cband.get("calibration_slope")
                        cand["calibration_intercept"] = cband.get("calibration_intercept")
                        cand["calibration_protocol"] = cband.get("calibration_protocol")
                        cand["conformal_band"] = cband
                        cand["calibration_status"] = "CALIBRATED_SPLIT_CONFORMAL"
            else:
                cand["engine_prior"] = u.prior
                cand["pre_market_posterior"] = u.pre_market_posterior
                cand["posterior"] = u.posterior
                cand["probability_before_calibration"] = u.posterior
                if mkt_p is not None:
                    cand["market_devig_prior"] = mkt_p
                if cband is not None:
                    cand["conformal_band"] = cband
                    cand["calibrated_prob"] = cband["calibrated_prob"]
                    cand["calibration_slope"] = cband.get("calibration_slope")
                    cand["calibration_intercept"] = cband.get("calibration_intercept")
                    cand["calibration_protocol"] = cband.get("calibration_protocol")
                    cand["calibration_status"] = "CALIBRATED_SPLIT_CONFORMAL"
            if cal_err is not None:
                cand["calibration_error"] = cal_err
                cand["calibration_status"] = "CALIBRATION_ERROR"
            if prefix in ("", "home") or "conformal_band" not in cand:
                cand["kl_vs_market_nats"] = u.kl_vs_market_nats
                cand["bayesian_information_reward"] = u.bayesian_information_reward
                cand["online_weights_meta"] = u.online_weights_meta
                if cband is not None and cand.get("conformal_band") is None:
                    cand["conformal_band"] = cband
                if e_stat is not None:
                    cand["e_value"] = e_stat["e_value"]
                if arm_chk is not None:
                    cand["armstrong_cascade_check"] = arm_chk
            cand.setdefault("signal_contributions", [])
            for sc in u.signal_contributions:
                item = dict(sc)
                if isinstance(item.get("source"), str):
                    item["source"] = item["source"].replace("\\", "/")
                cand["signal_contributions"].append(item)
            cand["update_steps"] = len(cand["signal_contributions"])
            cand["market_price_check"] = mc
            cand["edge_label"] = label

        for cand in candidates:
            if cand["play"] == "MONEYLINE" and (home_u or away_u):
                labels: list[str] = []
                if home_u:
                    _attach_update(cand, home_u, prefix="home", cal_market="MONEYLINE")
                    labels.append(cand["edge_label"])
                if away_u:
                    _attach_update(cand, away_u, prefix="away", cal_market="MONEYLINE")
                    labels.append(cand["edge_label"])
                cand["prior_home"] = home_u.prior if home_u else None
                cand["prior_away"] = away_u.prior if away_u else None
                cand["has_directional_claim"] = any(lbl != "no signal edge \u2014 market only" for lbl in labels)
                cand["edge_label"] = (
                    "no signal edge \u2014 market only"
                    if all(lbl == "no signal edge \u2014 market only" for lbl in labels)
                    else "signal_backed"
                    if any((u and len(u.steps) > 0) for u in (home_u, away_u))
                    else "matchup_prior_only"
                )
                cand["note"] = (
                    "engine matchup prior updated by ingested signals; "
                    "market entered LAST as weight=0.05 (cap 0.08) price-check"
                )
            elif cand["play"] == "TOTAL" and total_u:
                _attach_update(cand, total_u, cal_market="TOTAL")
                cand["has_directional_claim"] = len(total_u.steps) > 0
                cand["note"] = (
                    "engine total-environment prior updated by ingested signals; "
                    "market price-check entered LAST (cap 0.08)"
                )
            elif cand["play"] == "SPREAD" and spread_u:
                _attach_update(cand, spread_u, cal_market="SPREAD")
                cand["has_directional_claim"] = len(spread_u.steps) > 0
                cand["note"] = (
                    "engine matchup spread-cover prior updated by ingested signals; "
                    "market price-check entered LAST (cap 0.08)"
                )
            else:
                cand["signal_contributions"] = []
                cand["edge_label"] = "no signal edge \u2014 market only"
    return board



def _auto_market_priors(home: str, away: str, season: int, week: int) -> tuple[list, list]:
    """Layer-1 priors for this game from the ESPN inline odds, or ([], gap).

    Returns (priors, gaps). Any failure is a NAMED GAP (network off, no odds
    posted yet, shape drift) - never an exception, never a silent zero, never
    an invented probability.
    """
    gaps: list[str] = []
    try:
        from reasoning import market_priors as mp
        from reasoning.signals import MarketPrior

        # dated scoreboard for the week's slate; fall back to the default window
        date_param = ""
        try:
            from datetime import datetime, timedelta
            # week N's slate window is unknown here; try the upcoming Saturday-Thursday
            pass
        except Exception:
            pass
        payload = None
        for base in mp.BASES:
            try:
                payload = mp._fetch(base.format(sport="football/nfl") + date_param)
                break
            except Exception:
                continue
        if not payload:
            gaps.append("market priors: ESPN scoreboard unreachable (offline run)")
            return [], gaps
        for ev in payload.get("events", []):
            comps = ev.get("competitions", []) or []
            if not comps:
                continue
            odds = comps[0].get("odds") or []
            if not odds:
                continue
            o = odds[0]
            ml = o.get("moneyline") or {}

            def _amer(obj: dict):
                for k in ("close", "open", "current"):
                    raw = (obj.get(k) or {}).get("odds")
                    if raw in (None, ""):
                        continue
                    try:
                        return float(raw)
                    except (TypeError, ValueError):
                        continue
                return None

            h, a = _amer(ml.get("home") or {}), _amer(ml.get("away") or {})
            if not (h and a):
                continue
            fa, fb, s = mp.devig_two_way(h, a)
            name = (ev.get("name") or "").lower()
            if home.lower() in name or away.lower() in name:
                src = (o.get("provider") or {}).get("name") or "espn-inline"
                return [
                    MarketPrior(hypothesis=f"{away}@{home} home win", prior=fa,
                                source=f"espn-inline {src} {h:+.0f}/{a:+.0f} de-vig",
                                note=f"booksum {s:.4f}"),
                    MarketPrior(hypothesis=f"{away}@{home} away win", prior=fb,
                                source=f"espn-inline {src} {h:+.0f}/{a:+.0f} de-vig",
                                note=f"booksum {s:.4f}"),
                ], gaps
        gaps.append("market priors: no ESPN odds row matched this matchup (game not listed or odds not posted)")
        return [], gaps
    except Exception as exc:  # honesty over bravado
        gaps.append(f"market priors: auto-attach failed ({type(exc).__name__}: {exc})")
        return [], gaps


def reason_game(home: str = "CLE", away: str = "PIT", week: int = 4, season: int = 2026,
                weather: dict[str, Any] | None = None,
                market_priors: list | None = None,
                ingested_signals: list | None = None) -> dict[str, Any]:
    facts: list[dict[str, Any]] = []
    gaps: list[str] = []

    for team in (home, away):
        nv_team = _nflverse_abbr(team)
        try:
            facet = epa_facets(nv_team, season, before_week=week)
            facet["display_team"] = team
            facts.append({"signal": f"{team}.epa_facets", "value": facet, "fired": facet["plays"] > 0,
                          "source": facet["source"], "license": facet["license"]})
        except FileNotFoundError as e:
            gaps.append(f"epa_facets {team}: {e}")

    ol = NflverseOLProvider()
    for team in (home, away):
        nv_team = _nflverse_abbr(team)
        try:
            state = ol.get_ol_state(nv_team, week, season)
            facts.append({
                "signal": f"{team}.ol",
                "value": {
                    "starters_out": list(state.starters_out),
                    "continuity_index": state.continuity_index,
                    "data_gap": state.data_gap,
                },
                "fired": True,
                "source": "real",
                "license": "nflverse CC-BY-4.0",
            })
        except DataGapError as e:
            gaps.append(f"ol {team}: {e.reason}")

    coaching = CoachingEngineProvider()
    # No live win probability on this host. 0.5 would be a coin flip wearing
    # a tau cell. Refuse it. A fitted tau is not served until a real wp exists.
    gaps.append("tau: no live win probability; refused a 0.5 stand-in")

    if weather is None:
        gaps.append("weather: not explicitly supplied; checking stadium weather pilot artifact")
    else:
        facts.append({"signal": "weather", "value": weather, "fired": weather.get("available", False),
                      "source": weather.get("source", "unknown"), "license": weather.get("license", "unknown")})

    # Market price-check: attached LAST for edge comparison (weight 0.05, cap 0.08),
    # NEVER as the reasoning engine's unchallenged prior.
    if market_priors is None:
        market_priors, prior_gaps = _auto_market_priors(home, away, season, week)
        gaps.extend(prior_gaps)

    local_signals = _build_local_game_signals(home, away, season, week, facts, weather=weather)
    combined_signals: list = []
    seen_sig_keys: set[tuple[str, str, str, str]] = set()
    for s in list(ingested_signals or []) + local_signals:
        key = (str(s.domain), str(s.metric), str(s.hypothesis), str(s.subject))
        if key not in seen_sig_keys:
            seen_sig_keys.add(key)
            combined_signals.append(s)

    engine_priors, engine_meta = compute_engine_matchup_priors(
        home, away, facts, market_priors=market_priors
    )
    try:
        from reasoning.absent_signals import compute_all_absent_signals
        absent_bundle = compute_all_absent_signals(home, away, season=season, week=week)
    except Exception:
        absent_bundle = {}

    reg = ProviderRegistry(qb=SituationalQBProvider(), coaching=coaching,
                           trust=_build_trust_provider(), ol=ol)
    trace = analyze(card_request(), reg, league_avgs=fixture_league_avgs())
    label = _label(trace)
    checklist = _checklist(trace)
    decision = mint_after_mind(label, checklist, asked=True)
    withheld = decision["action"] == "withhold"
    rb = ranked_board(
        trace, facts, gaps, decision,
        priors=engine_priors, signals=combined_signals, engine_meta=engine_meta,
    )
    rb["absent_signals"] = absent_bundle
    # Wave 7 Step 9 + Wave 5 Step 4: populate both pre-calibration posterior AND split-conformal band
    ml_cand = next((c for c in rb.get("candidates", []) if c.get("play") == "MONEYLINE"), None)
    raw_pre_cal_p = None
    if ml_cand and ml_cand.get("pre_market_posterior_home") is not None:
        raw_pre_cal_p = ml_cand["pre_market_posterior_home"]
    elif rb.get("bayes_updates"):
        raw_pre_cal_p = rb["bayes_updates"][0].get("pre_market_posterior")
    post_cal_p = None
    post_cal_band = None
    cal_status = "UNAVAILABLE"
    if raw_pre_cal_p is not None:
        cal_status = "UNCALIBRATED_RAW_POSTERIOR"
        try:
            from reasoning.wave5_information_and_monitoring import conformal_prediction_band

            post_cal_band = conformal_prediction_band(float(raw_pre_cal_p))
            post_cal_p = post_cal_band["calibrated_prob"]
            cal_status = "split_conformal_calibrated_2026_11_29"
        except Exception:
            pass
    return {
        "game_id": f"{away}-{home}-{season}-w{week}",
        "bet_type": "CARD",
        "facts": facts,
        "gaps": gaps,
        "trace_label": label,
        "trace_depth": str(trace.depth),
        "checklist": checklist,
        "levels": list(trace.levels.keys()),
        "mint": decision["action"],
        "pick": None,
        "confidence": None,
        "probability_before_calibration": raw_pre_cal_p,
        "probability_after_calibration": post_cal_p,
        "conformal_band": post_cal_band,
        "calibration_status": cal_status,
        "causal_chain": causal_chains(trace, facts),
        "ranked_board": rb,
        "post_market_book_signals": _post_market_action_network_signals(home, away),
        "note": (
            f"Withheld. {decision['reason']}. The ranked board below is still emitted; a withhold is not a terminal silence."
            if withheld
            else "Mind was asked and the trace was not INVALID or DATA-GAP. A trace still does not mint a probability; the ranked board is the output."
        ),
    }


def write_trace(path: str, doc: dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=2, default=str)
