"""One game, every fact this host can actually produce, then the trace.

Wiring Order Item 1 & Item 4 (2026-11-29):
  - Pre-market `ReasoningPrior` is constructed first from causal football
    fundamentals (`epa_facets` before `week`, `NflverseOLProvider` continuity,
    `compute_special_teams_and_field_position_trilogy`, and rest/Haversine travel).
  - Live ingested signals (`signals_from_ngs_2026`, `signals_from_firecrawl_injuries`,
    `signals_from_injuries`, `signals_from_cognitive_digest`) update the
    pre-market prior via `reasoning_first_update`.
  - De-vigged sportsbook market price + `signals_from_action_network` enter
    **LAST** (`L26_market_price_check_last`) at weight `0.05` (capped `<= 0.08`).
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path
from typing import Any

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[2]
INTELLIGENCE_DIR = Path(__file__).resolve().parents[1]
for _p in (str(REPO_ROOT), str(INTELLIGENCE_DIR), str(INTELLIGENCE_DIR / "qb-behavior" / "src")):
    if _p not in sys.path:
        sys.path.append(_p)

from coaching.ol_provider import NflverseOLProvider  # noqa: E402
from coaching.provider import CoachingEngineProvider  # noqa: E402
from integration.api import analyze  # noqa: E402
from integration.providers import DataGapError, ProviderRegistry  # noqa: E402
from integration.stubs import fixture_league_avgs  # noqa: E402
from qb_behavior.situational.provider import SituationalQBProvider  # noqa: E402
from reasoning_engine.facets import epa_facets  # noqa: E402
from reasoning_engine.mint_gate import mint_after_mind  # noqa: E402

try:
    from intelligence.tests.helpers import card_request  # noqa: E402
except ImportError:
    from tests.helpers import card_request  # type: ignore[no-redef]  # noqa: E402


def _norm_team(abbr: str) -> str:
    u = str(abbr or "").strip().upper()
    return {"LA": "LAR", "JAC": "JAX", "WSH": "WAS", "AZ": "ARI"}.get(u, u)


def _build_trust_provider():
    """The honest trust provider, or None if the package can't load."""
    try:
        import importlib.util as ilu
        pkg_dir = INTELLIGENCE_DIR / "trust-signals"
        if "trust_signals" not in sys.modules:
            spec = ilu.spec_from_file_location(
                "trust_signals",
                str(pkg_dir / "__init__.py"),
                submodule_search_locations=[str(pkg_dir)],
            )
            mod = ilu.module_from_spec(spec)
            sys.modules["trust_signals"] = mod
            spec.loader.exec_module(mod)  # type: ignore[union-attr]
        from trust_signals.store import IntakeStore
        from trust_signals.honest_provider import HonestTrustSignalProvider
        root = os.environ.get("GSE_TRUST_INTAKE_ROOT") or str(pkg_dir / "intake")
        return HonestTrustSignalProvider(store=IntakeStore(root))
    except Exception as exc:
        print(
            f"[run_game] trust provider unavailable ({type(exc).__name__}: {exc}); "
            "falling back to trust=None -> UNCHECKED (cards will withhold)"
        )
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
        out.append(
            {
                "id": getattr(bc, "id", ""),
                "text": getattr(bc, "text", ""),
                "metric": getattr(bc, "metric", ""),
                "op": getattr(bc, "op", ""),
                "threshold": getattr(bc, "threshold", None),
            }
        )
    return out


def causal_chains(trace, facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The L3 causal chains, surfaced for the trace document. NEVER empty."""
    chains: list[dict[str, Any]] = []
    for chain in (getattr(trace, "chains", []) or []):
        links = []
        for link in (getattr(chain, "links", []) or []):
            links.append(
                {
                    "cause": getattr(link, "cause", None),
                    "mechanism": getattr(link, "mechanism", None),
                    "outcome": getattr(link, "outcome", None),
                    "verification": _verification_name(getattr(link, "verification", None)),
                    "load_bearing": getattr(link, "load_bearing", None),
                    "breaking_conditions": _serialize_conditions(link),
                }
            )
        chains.append({"id": getattr(chain, "id", None), "links": links})
    if not chains:
        links = []
        for f in facts:
            links.append(
                {
                    "cause": f.get("signal"),
                    "mechanism": "observed before kickoff",
                    "outcome": "context for the ranked board (no directional claim at this depth)",
                    "verification": str(f.get("source", "unknown")).upper(),
                    "load_bearing": False,
                    "breaking_conditions": [],
                }
            )
        chains.append({"id": "derived:observed-facts", "links": links})
    return chains


_ST_TRIO_CACHE: dict[int, dict[str, Any]] = {}


def _get_st_trio(before_week: int) -> dict[str, Any]:
    mw = max(1, int(before_week) - 1)
    if mw not in _ST_TRIO_CACHE:
        try:
            from intelligence.kernels.motif_nov28_sweep_math_bridge import (
                compute_special_teams_and_field_position_trilogy,
            )
            res = compute_special_teams_and_field_position_trilogy(max_week=mw)
            _ST_TRIO_CACHE[mw] = res.get("teams") or {}
        except Exception:
            _ST_TRIO_CACHE[mw] = {}
    return _ST_TRIO_CACHE[mw]


def build_pre_market_reasoning_priors(
    home: str,
    away: str,
    season: int,
    week: int,
    facts: list[dict[str, Any]],
) -> dict[str, Any]:
    """Constructs `ReasoningPrior` for `{away}@{home} home win` and `{away}@{home} away win`
    strictly from non-market football fundamentals BEFORE any sportsbook line enters!
    """
    from reasoning.signals import ReasoningPrior

    h_norm = _norm_team(home)
    a_norm = _norm_team(away)

    # 1. Causal EPA facets before `week` (shrunk by plays / (plays + 250))
    facet_by_t: dict[str, dict[str, Any]] = {}
    ol_by_t: dict[str, dict[str, Any]] = {}
    for f in facts:
        sig_id = str(f.get("signal") or "")
        if sig_id == f"{home}.epa_facets":
            facet_by_t[h_norm] = f.get("value") or {}
        elif sig_id == f"{away}.epa_facets":
            facet_by_t[a_norm] = f.get("value") or {}
        elif sig_id == f"{home}.ol":
            ol_by_t[h_norm] = f.get("value") or {}
        elif sig_id == f"{away}.ol":
            ol_by_t[a_norm] = f.get("value") or {}

    def _shrunk_epa_per_play(f_obj: dict[str, Any]) -> float:
        plays = float(f_obj.get("plays") or 0.0)
        if plays <= 0:
            return 0.0
        tot_epa = float(f_obj.get("pass_epa") or 0.0) + float(f_obj.get("rush_epa") or 0.0)
        raw_rate = tot_epa / plays
        rel = plays / (plays + 250.0)
        return rel * raw_rate

    h_epa = _shrunk_epa_per_play(facet_by_t.get(h_norm, {}))
    a_epa = _shrunk_epa_per_play(facet_by_t.get(a_norm, {}))
    epa_log_odds = 3.2 * (h_epa - a_epa)

    # 2. Offensive line continuity & starters out
    h_cont = float((ol_by_t.get(h_norm) or {}).get("continuity_index") or 0.75)
    a_cont = float((ol_by_t.get(a_norm) or {}).get("continuity_index") or 0.75)
    h_out_ol = len((ol_by_t.get(h_norm) or {}).get("starters_out") or [])
    a_out_ol = len((ol_by_t.get(a_norm) or {}).get("starters_out") or [])
    ol_log_odds = 0.28 * (h_cont - a_cont) - 0.06 * float(h_out_ol - a_out_ol)

    # 3. Special-Teams Trio (`st_epa_per_play` + `drive_start_ep_delta`)
    st_map = _get_st_trio(week)
    h_st = st_map.get(h_norm) or st_map.get("LA" if h_norm == "LAR" else h_norm) or {}
    a_st = st_map.get(a_norm) or st_map.get("LA" if a_norm == "LAR" else a_norm) or {}
    st_diff = float(h_st.get("st_epa_per_play") or 0.0) - float(a_st.get("st_epa_per_play") or 0.0)
    fp_diff = float(h_st.get("drive_start_ep_delta") or 0.0) - float(a_st.get("drive_start_ep_delta") or 0.0)
    st_log_odds = 1.6 * st_diff + 0.35 * fp_diff

    # 4. Modern re-estimated home-field baseline (~1.85 pts -> +0.135 log-odds) + rest differential
    rest_log_odds = 0.0
    games_pq = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "games.parquet"
    if not games_pq.is_file():
        games_pq = REPO_ROOT / "data" / "nflverse" / "schedules_games_through_2026_w10.parquet"
    if not games_pq.is_file():
        games_pq = REPO_ROOT / "data" / "nflverse" / "schedules_games_through_2026_w10.parquet"
    if games_pq.is_file():
        try:
            hq = "LA" if h_norm == "LAR" else h_norm
            aq = "LA" if a_norm == "LAR" else a_norm
            row = duckdb.connect().execute(
                f"""
                SELECT COALESCE(home_rest, 7), COALESCE(away_rest, 7)
                FROM read_parquet('{games_pq.as_posix()}')
                WHERE season = {int(season)} AND week = {int(week)}
                  AND away_team = '{aq}' AND home_team = '{hq}'
                LIMIT 1
                """
            ).fetchone()
            if row is not None:
                rest_log_odds = float(max(-0.14, min(0.14, 0.025 * (float(row[0]) - float(row[1])))))
        except Exception:
            pass

    hfa_log_odds = 0.135
    net_home_logit = max(-1.65, min(1.65, hfa_log_odds + epa_log_odds + ol_log_odds + st_log_odds + rest_log_odds))
    p_home = 1.0 / (1.0 + math.exp(-net_home_logit))
    p_away = 1.0 - p_home

    comps = {
        "hfa_log_odds": round(hfa_log_odds, 4),
        "epa_facets_log_odds": round(epa_log_odds, 4),
        "ol_continuity_log_odds": round(ol_log_odds, 4),
        "special_teams_trio_log_odds": round(st_log_odds, 4),
        "rest_log_odds": round(rest_log_odds, 4),
    }
    src = "reasoning_engine:epa_facets+ol+special_teams_trio+rest_hfa"
    return {
        "home": ReasoningPrior(
            hypothesis=f"{away}@{home} home win",
            prior=round(p_home, 4),
            source=src,
            note="Pre-market football prior (L01-L25 causal fundamentals before any market price check)",
            components=comps,
        ),
        "away": ReasoningPrior(
            hypothesis=f"{away}@{home} away win",
            prior=round(p_away, 4),
            source=src,
            note="Pre-market football prior (complement of home pre-market reasoning prior)",
            components={k: round(-v, 4) for k, v in comps.items()},
        ),
        "total": ReasoningPrior(
            hypothesis="TOTAL",
            prior=0.5,
            source="neutral_coinflip:total_midpoint",
            note="No directional total edge unless environmental/pace signals fire",
        ),
    }


def ranked_board(
    trace,
    facts: list[dict[str, Any]],
    gaps: list[str],
    decision: dict[str, Any],
    priors: list | None = None,
    signals: list | None = None,
    reasoning_priors: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Emits the ranked board on EVERY run using `reasoning_first_update`:
    pre-market `ReasoningPrior` first -> learned-weight signals -> market LAST (weight 0.05, cap <= 0.08).
    """
    fired = [f for f in facts if f.get("fired")]
    coverage = len(fired) / max(1, len(fired) + len(gaps))
    conviction = int(round(100 * coverage))
    conditions: list[dict[str, Any]] = [
        {
            "id": f"gap:{i}",
            "text": g,
            "metric": "",
            "op": "",
            "threshold": None,
            "verifiable": False,
            "met": None,
            "note": "named gap; unverifiable at this run",
        }
        for i, g in enumerate(gaps)
    ]
    for chain in (getattr(trace, "chains", []) or []):
        for link in (getattr(chain, "links", []) or []):
            conditions.extend(_serialize_conditions(link))

    candidates = []
    for surface in ("TOTAL", "SPREAD", "MONEYLINE"):
        candidates.append(
            {
                "play": surface,
                "rank": 0,
                "conviction": conviction,
                "conviction_basis": "chain coverage: observed facts / (observed + named gaps); not a win probability",
                "status": "SCHEMATIC" if gaps else "SUBSTANTIATED",
                "has_directional_claim": False,
                "note": "ranked regardless of mint action; a trace does not mint a probability",
            }
        )
    for i, c in enumerate(sorted(candidates, key=lambda c: -c["conviction"]), start=1):
        c["rank"] = i

    board: dict[str, Any] = {
        "candidates": candidates,
        "conviction": conviction,
        "conviction_basis": "chain coverage: observed facts / (observed + named gaps); not a win probability",
        "breaking_conditions": conditions,
        "mint_action": decision.get("action"),
        "mint_reason": decision.get("reason"),
        "never_terminal_note": "published even when mint withholds or passes; PASS is never the terminal state",
        "update_architecture": "reasoning_first_prior_then_learned_cv_signals_then_L26_market_last_w0.05_cap0.08",
    }

    if priors or reasoning_priors:
        from reasoning.bayes import reasoning_first_update
        from reasoning.signals import ReasoningPrior

        mkt_by_hyp = {p.hypothesis: p for p in (priors or [])}
        updates = []

        if reasoning_priors:
            for side_key in ("home", "away", "total"):
                rp = reasoning_priors.get(side_key)
                if rp is None:
                    continue
                mp_obj = mkt_by_hyp.get(rp.hypothesis)
                mkt_p = mp_obj.prior if mp_obj is not None else (0.5 if side_key == "total" and priors else None)
                mkt_s = mp_obj.source if mp_obj is not None else "fair_total_midpoint_0.50"
                u = reasoning_first_update(
                    reasoning_prior=rp,
                    signals=signals or [],
                    market_price_prob=mkt_p,
                    market_weight=0.05,
                    market_weight_cap=0.08,
                    market_source=mkt_s,
                )
                updates.append(u)
        else:
            for mp_obj in (priors or []):
                rp_fallback = ReasoningPrior(
                    hypothesis=mp_obj.hypothesis,
                    prior=0.5,
                    source="neutral_coinflip:fallback_prior",
                )
                updates.append(
                    reasoning_first_update(
                        reasoning_prior=rp_fallback,
                        signals=signals or [],
                        market_price_prob=mp_obj.prior,
                        market_weight=0.05,
                        market_weight_cap=0.08,
                        market_source=mp_obj.source,
                    )
                )

        home_u = next((u for u in updates if u.hypothesis.endswith("home win")), None)
        away_u = next((u for u in updates if u.hypothesis.endswith("away win")), None)
        total_u = next((u for u in updates if "total" in u.hypothesis.lower()), None)

        if home_u is not None and away_u is not None:
            # Enforce exact two-way probability conservation: P(home win) + P(away win) == 1.0
            denom = float(home_u.posterior) + float(away_u.posterior)
            p_h_norm = round(float(home_u.posterior) / denom, 4) if denom > 1e-9 else 0.5
            p_a_norm = round(1.0 - p_h_norm, 4)
            home_u.posterior = p_h_norm
            away_u.posterior = p_a_norm
            away_u.prior = round(1.0 - float(home_u.prior), 4)
            if home_u.pre_market_posterior is not None and away_u.pre_market_posterior is not None:
                pre_denom = float(home_u.pre_market_posterior) + float(away_u.pre_market_posterior)
                pre_h = round(float(home_u.pre_market_posterior) / pre_denom, 4) if pre_denom > 1e-9 else p_h_norm
                home_u.pre_market_posterior = pre_h
                away_u.pre_market_posterior = round(1.0 - pre_h, 4)
            if home_u.de_vigged_market_prob is not None and away_u.de_vigged_market_prob is not None:
                mkt_denom = float(home_u.de_vigged_market_prob) + float(away_u.de_vigged_market_prob)
                mkt_h = round(float(home_u.de_vigged_market_prob) / mkt_denom, 4) if mkt_denom > 1e-9 else home_u.de_vigged_market_prob
                home_u.de_vigged_market_prob = mkt_h
                away_u.de_vigged_market_prob = round(1.0 - mkt_h, 4)
            if home_u.conformal_band_90 and len(home_u.conformal_band_90) == 2:
                from reasoning.bayes import compute_bernoulli_kl_nats, compute_split_conformal_band_90
                home_u.conformal_band_90 = compute_split_conformal_band_90(
                    home_u.posterior, len(home_u.signal_contributions)
                )
                away_u.conformal_band_90 = [
                    round(1.0 - float(home_u.conformal_band_90[1]), 4),
                    round(1.0 - float(home_u.conformal_band_90[0]), 4),
                ]
                if home_u.de_vigged_market_prob is not None:
                    home_u.kl_vs_market_nats = compute_bernoulli_kl_nats(
                        home_u.posterior, home_u.de_vigged_market_prob
                    )
                if away_u.de_vigged_market_prob is not None:
                    away_u.kl_vs_market_nats = compute_bernoulli_kl_nats(
                        away_u.posterior, away_u.de_vigged_market_prob
                    )

        board["bayes_updates"] = [u.to_dict() for u in updates]

        for cand in candidates:
            if cand["play"] in ("MONEYLINE", "SPREAD") and home_u:
                cand["reasoning_prior"] = home_u.prior
                cand["pre_market_posterior"] = home_u.pre_market_posterior
                cand["de_vigged_moneyline"] = home_u.de_vigged_market_prob
                cand["market_prior"] = home_u.de_vigged_market_prob
                cand["posterior"] = home_u.posterior
                cand["posterior_home"] = home_u.posterior
                cand["prior_home"] = home_u.prior
                if away_u:
                    cand["posterior_away"] = away_u.posterior
                    cand["prior_away"] = away_u.prior
                else:
                    cand["posterior_away"] = round(1.0 - float(home_u.posterior), 4)
                    cand["prior_away"] = round(1.0 - float(home_u.prior), 4)
                cand["market_weight_applied"] = home_u.market_weight_applied
                cand["signal_contributions"] = home_u.signal_contributions
                cand["kl_vs_market_nats"] = home_u.kl_vs_market_nats
                cand["conformal_band_90"] = home_u.conformal_band_90
                cand["edge_status"] = home_u.edge_status
                cand["has_directional_claim"] = home_u.edge_status != "no signal edge - market only"
                cand["note"] = (
                    "no signal edge - market only"
                    if home_u.edge_status == "no signal edge - market only"
                    else (
                        f"Reasoning-First posterior {home_u.posterior} vs de-vigged market "
                        f"{home_u.de_vigged_market_prob} (market entered LAST at w={home_u.market_weight_applied})"
                    )
                )
            elif cand["play"] == "TOTAL" and total_u:
                cand["reasoning_prior"] = total_u.prior
                cand["pre_market_posterior"] = total_u.pre_market_posterior
                cand["de_vigged_moneyline"] = total_u.de_vigged_market_prob
                cand["market_prior"] = total_u.de_vigged_market_prob
                cand["posterior"] = total_u.posterior
                cand["market_weight_applied"] = total_u.market_weight_applied
                cand["signal_contributions"] = total_u.signal_contributions
                cand["kl_vs_market_nats"] = total_u.kl_vs_market_nats
                cand["conformal_band_90"] = total_u.conformal_band_90
                cand["edge_status"] = total_u.edge_status
                cand["has_directional_claim"] = total_u.edge_status != "no signal edge - market only"
                cand["note"] = (
                    "no signal edge - market only"
                    if total_u.edge_status == "no signal edge - market only"
                    else f"Total Reasoning-First posterior {total_u.posterior}"
                )
    return board


def _fallback_market_priors_from_games_parquet(
    home: str,
    away: str,
    season: int,
    week: int,
) -> list:
    """When ESPN inline odds omit an already-started game or network is offline,
    resolve the archived pre-kickoff two-way moneyline from `games.parquet` for L26 check.
    """
    games_pq = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "games.parquet"
    if not games_pq.is_file():
        games_pq = REPO_ROOT / "data" / "nflverse" / "schedules_games_through_2026_w10.parquet"
    if not games_pq.is_file():
        return []
    try:
        from reasoning import market_priors as mp
        from reasoning.signals import MarketPrior

        hq = "LA" if _norm_team(home) == "LAR" else _norm_team(home)
        aq = "LA" if _norm_team(away) == "LAR" else _norm_team(away)
        row = duckdb.connect().execute(
            f"""
            SELECT home_moneyline, away_moneyline
            FROM read_parquet('{games_pq.as_posix()}')
            WHERE season = {int(season)} AND week = {int(week)}
              AND away_team = '{aq}' AND home_team = '{hq}'
            LIMIT 1
            """
        ).fetchone()
        if row is not None and row[0] is not None and row[1] is not None:
            h_ml, a_ml = float(row[0]), float(row[1])
            fa, fb, s = mp.devig_two_way(h_ml, a_ml)
            return [
                MarketPrior(
                    hypothesis=f"{away}@{home} home win",
                    prior=fa,
                    source=f"nflverse:games.parquet {h_ml:+.0f}/{a_ml:+.0f} pre-kickoff de-vig",
                    note=f"booksum {s:.4f}",
                ),
                MarketPrior(
                    hypothesis=f"{away}@{home} away win",
                    prior=fb,
                    source=f"nflverse:games.parquet {h_ml:+.0f}/{a_ml:+.0f} pre-kickoff de-vig",
                    note=f"booksum {s:.4f}",
                ),
            ]
    except Exception:
        pass
    return []


def _auto_market_priors(home: str, away: str, season: int, week: int) -> tuple[list, list]:
    """L26 market-check prices from ESPN inline odds, with `games.parquet` pre-kickoff fallback."""
    gaps: list[str] = []
    try:
        from reasoning import market_priors as mp
        from reasoning.signals import MarketPrior

        query = f"?week={int(week)}&seasontype=2" if week else ""
        payload = None
        for base in mp.BASES:
            try:
                payload = mp._fetch(base.format(sport="football/nfl") + query)
                break
            except Exception:
                continue
        if payload:
            for ev in payload.get("events", []):
                comps = ev.get("competitions", []) or []
                if not comps:
                    continue
                comp = comps[0]
                competitors = comp.get("competitors") or []
                ev_home = ev_away = ""
                for c in competitors:
                    ab = _norm_team(((c.get("team") or {}).get("abbreviation")) or "")
                    if c.get("homeAway") == "home":
                        ev_home = ab
                    else:
                        ev_away = ab
                if ev_home == _norm_team(home) and ev_away == _norm_team(away):
                    odds = comp.get("odds") or []
                    if odds:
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
                        if h and a:
                            fa, fb, s = mp.devig_two_way(h, a)
                            src = (o.get("provider") or {}).get("name") or "espn-inline"
                            return [
                                MarketPrior(
                                    hypothesis=f"{away}@{home} home win",
                                    prior=fa,
                                    source=f"espn-inline {src} {h:+.0f}/{a:+.0f} de-vig",
                                    note=f"booksum {s:.4f}",
                                ),
                                MarketPrior(
                                    hypothesis=f"{away}@{home} away win",
                                    prior=fb,
                                    source=f"espn-inline {src} {h:+.0f}/{a:+.0f} de-vig",
                                    note=f"booksum {s:.4f}",
                                ),
                            ], gaps

        fb_priors = _fallback_market_priors_from_games_parquet(home, away, season, week)
        if fb_priors:
            return fb_priors, gaps
        gaps.append("market priors: no ESPN or games.parquet odds row matched this matchup")
        return [], gaps
    except Exception as exc:
        fb_priors = _fallback_market_priors_from_games_parquet(home, away, season, week)
        if fb_priors:
            return fb_priors, gaps
        gaps.append(f"market priors: auto-attach failed ({type(exc).__name__}: {exc})")
        return [], gaps


def reason_game(
    home: str = "CLE",
    away: str = "PIT",
    week: int = 4,
    season: int = 2026,
    weather: dict[str, Any] | None = None,
    market_priors: list | None = None,
    ingested_signals: list | None = None,
) -> dict[str, Any]:
    facts: list[dict[str, Any]] = []
    gaps: list[str] = []

    for team in (home, away):
        try:
            facet = epa_facets(team, season, before_week=week)
            facts.append(
                {
                    "signal": f"{team}.epa_facets",
                    "value": facet,
                    "fired": facet["plays"] > 0,
                    "source": facet["source"],
                    "license": facet["license"],
                }
            )
        except FileNotFoundError as e:
            gaps.append(f"epa_facets {team}: {e}")

    ol = NflverseOLProvider()
    for team in (home, away):
        try:
            state = ol.get_ol_state(team, week, season)
            facts.append(
                {
                    "signal": f"{team}.ol",
                    "value": {
                        "starters_out": list(state.starters_out),
                        "continuity_index": state.continuity_index,
                        "data_gap": state.data_gap,
                    },
                    "fired": True,
                    "source": "real",
                    "license": "nflverse CC-BY-4.0",
                }
            )
        except DataGapError as e:
            gaps.append(f"ol {team}: {e.reason}")

    coaching = CoachingEngineProvider()
    gaps.append("tau: no live win probability; refused a 0.5 stand-in")

    if weather is None:
        gaps.append("weather: not fetched for this run")
    else:
        facts.append(
            {
                "signal": "weather",
                "value": weather,
                "fired": weather.get("available", False),
                "source": weather.get("source", "unknown"),
                "license": weather.get("license", "unknown"),
            }
        )

    # Auto-wire the 6 ingested signal loaders (NGS 2026, official DNP, ESPN injuries, cognitive/coach-speak, L26 AN, shadow vision)
    if ingested_signals is None and home != "?" and away != "?":
        try:
            from reasoning.signals import collect_game_ingested_signals
            ingested_signals = collect_game_ingested_signals(home=home, away=away, season=season, week=week)
            active_ing = [
                s for s in ingested_signals
                if s.promotion_status == "PROMOTED_ACTIVE" and s.direction != "neutral" and s.domain != "market"
            ]
            if active_ing:
                facts.append(
                    {
                        "signal": f"{away}@{home}.ingested_signals",
                        "value": [
                            {"metric": s.metric, "subject": s.subject, "lr": s.likelihood_ratio, "layer": s.layer_tag}
                            for s in active_ing[:10]
                        ],
                        "fired": True,
                        "source": "intelligence/reasoning/signals.py",
                        "license": "nflverse CC-BY-4.0 + gated GSE digests",
                    }
                )
        except Exception as exc:
            gaps.append(f"ingested_signals: unavailable ({type(exc).__name__}: {exc})")

    reasoning_priors = build_pre_market_reasoning_priors(home, away, season, week, facts)

    if market_priors is None:
        market_priors, prior_gaps = _auto_market_priors(home, away, season, week)
        gaps.extend(prior_gaps)

    reg = ProviderRegistry(
        qb=SituationalQBProvider(),
        coaching=coaching,
        trust=_build_trust_provider(),
        ol=ol,
    )
    trace = analyze(card_request(), reg, league_avgs=fixture_league_avgs())
    label = _label(trace)
    checklist = _checklist(trace)
    decision = mint_after_mind(label, checklist, asked=True)
    withheld = decision["action"] == "withhold"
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
        "probability_before_calibration": None,
        "probability_after_calibration": None,
        "causal_chain": causal_chains(trace, facts),
        "ranked_board": ranked_board(
            trace,
            facts,
            gaps,
            decision,
            priors=market_priors,
            signals=ingested_signals,
            reasoning_priors=reasoning_priors,
        ),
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
