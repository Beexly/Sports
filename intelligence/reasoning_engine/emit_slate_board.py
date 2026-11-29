"""Slate-level ranked boards: every game on the week's ESPN slate, one call.

Run the two-layer engine per game (Layer 1: ESPN inline de-vigged odds;
Layer 2: ingested signals via bayes.update) and emit one ranked-board document
for the whole slate. This is the default board the doctrine demands: every
game reasoned, every game ranked, withhold/pass as mint actions only.

Usage:
    python intelligence/reasoning_engine/emit_slate_board.py \
        --out intelligence/reasoning_engine/traces/slate-board-<date>.json

Per game, failures degrade to named gaps - a slate never collapses because one
game could not fetch odds or facets.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
INTELLIGENCE = HERE.parent
REPO_ROOT = INTELLIGENCE.parent
for _p in (str(INTELLIGENCE), str(INTELLIGENCE / "qb-behavior" / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from reasoning import market_priors as mp  # noqa: E402
from reasoning.bayes import (  # noqa: E402
    MARKET_CHECK_WEIGHT_CAP,
    MARKET_CHECK_WEIGHT_DEFAULT,
    update,
)
from reasoning.signals import MarketPrior, signals_from_weather  # noqa: E402
from reasoning_engine.run_game import TEAM_TO_VENUE, reason_game  # noqa: E402

try:
    from reasoning.analyst import emit_card  # the analyst layer (Move 1)
except Exception:  # analyst is additive; never block the board over it
    emit_card = None


def _team_from_name(name: str, side: str) -> str:
    """'Dallas Cowboys at Philadelphia Eagles' -> ('DAL','PHI')-ish keys."""
    part = name.split(side)[0] if side in name else name
    return part.strip()


def _nfl_week_to_period(week: int) -> int:
    """NFL week number -> LineStar periodId (the analyst's --week contract).

    The slate registry is keyed by periodId (412 = week 6, 2026). emit_card's
    fixture guard resolves through that registry, so an unmapped week number
    (6) finds no period 6, refuses every real fixture, and stamps REFUSED on
    all cards. Resolution: exact periodId hit wins; else the registry week
    whose `name` carries 'Week <n>'; else the week passes through unchanged
    and the caller's fixture guard degrades to a named gap, not a crash.
    """
    try:
        from reasoning.slate_registry import weeks as _weeks
    except Exception:
        try:
            from slate_registry import weeks as _weeks  # type: ignore
        except Exception:
            return week
    ws = _weeks() or []
    for w in ws:
        if w.get("periodId") == week:
            return week  # already a periodId
    for w in ws:
        name = str(w.get("name") or "").lower()
        if name.startswith(f"week {week}") or name.startswith(f"Week {week}".lower()):
            try:
                return int(w["periodId"])
            except (KeyError, TypeError, ValueError):
                continue
    return week


def slate_games(sport: str = "football/nfl", query: str = "") -> tuple[list[dict], int, int, list[str]]:
    """(games, week, season, byes) — games is (away, home, espn_name, odds_row) per event.

    `query` is a raw ESPN scoreboard query string. Two forms matter:
      * "?week=N&seasontype=2"  -> the FULL week slate (all Thu-Mon games) and the
        payload carries `season` + `week.teamsOnBye`.
      * "?dates=YYYYMMDD"       -> only the games on that date, and the payload has
        NO `season` key at all, so the season must be supplied or it comes back 0.

    The slate's week/season travel with the games. reason_game() defaults to
    week=4, so leaving this unstamped made the board reason a week-4 team state
    (epa_facets before_week=4, ol_state week 4) against whatever slate ESPN
    actually served, and stamped every game_id "w4" regardless of the real week.
    """
    payload = None
    for base in mp.BASES:
        try:
            payload = mp._fetch(base.format(sport=sport) + query)
            break
        except Exception:
            continue
    if payload is None:
        raise RuntimeError("ESPN scoreboard unreachable")
    week = int(((payload.get("week") or {}).get("number")) or 0)
    season = int(((payload.get("season") or {}).get("year")) or 0)
    byes = [
        t.get("abbreviation") or ""
        for t in ((payload.get("week") or {}).get("teamsOnBye") or [])
    ]
    games: list[dict] = []
    for ev in payload.get("events", []):
        comps = ev.get("competitions", []) or []
        if not comps:
            continue
        comp = comps[0]
        o = (comp.get("odds") or [None])[0]
        competitors = comp.get("competitors") or []
        away = home = ""
        for c in competitors:
            if c.get("homeAway") == "home":
                home = (c.get("team") or {}).get("abbreviation") or ""
            else:
                away = (c.get("team") or {}).get("abbreviation") or ""
        games.append({"espn_name": ev.get("name") or "", "away": away, "home": home, "odds": o})
    return games, week, season, byes


def priors_for_game(odds: dict | None, away: str, home: str) -> tuple[list[MarketPrior], list[str]]:
    gaps: list[str] = []
    if not odds:
        return [], ["market priors: no odds row on the slate event"]
    ml = odds.get("moneyline") or {}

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
        return [], ["market priors: odds row lacks moneyline prices"]
    try:
        fa, fb, s = mp.devig_two_way(h, a)
    except ValueError as exc:
        return [], [f"market priors: de-vig failed ({exc})"]
    src = (odds.get("provider") or {}).get("name") or "espn-inline"
    out_priors = [
        MarketPrior(hypothesis=f"{away}@{home} home win", prior=fa,
                    source=f"espn-inline {src} {h:+.0f}/{a:+.0f} de-vig", note=f"booksum {s:.4f}"),
        MarketPrior(hypothesis=f"{away}@{home} away win", prior=fb,
                    source=f"espn-inline {src} {h:+.0f}/{a:+.0f} de-vig", note=f"booksum {s:.4f}"),
    ]
    ps = odds.get("pointSpread") or {}
    sh, sa = _amer(ps.get("home") or {}), _amer(ps.get("away") or {})
    if sh and sa:
        try:
            fsh, _, s_sp = mp.devig_two_way(sh, sa)
            out_priors.append(
                MarketPrior(hypothesis=f"{away}@{home} spread cover", prior=fsh,
                            source=f"espn-inline {src} spread {sh:+.0f}/{sa:+.0f} de-vig", note=f"booksum {s_sp:.4f}")
            )
        except ValueError:
            pass
    ou = odds.get("total") or {}
    ov, un = _amer(ou.get("over") or {}), _amer(ou.get("under") or {})
    if ov and un:
        try:
            fov, _, s_ou = mp.devig_two_way(ov, un)
            out_priors.append(
                MarketPrior(hypothesis=f"{away}@{home} total over", prior=fov,
                            source=f"espn-inline {src} total {ov:+.0f}/{un:+.0f} de-vig", note=f"booksum {s_ou:.4f}")
            )
        except ValueError:
            pass
    return out_priors, gaps


def signals_for_game(away: str, home: str, week: int, season: int) -> list:
    """Gather real slate-level ingested signals for this matchup."""
    sigs: list = []
    venue = TEAM_TO_VENUE.get((home or "").upper())
    total_hyp = f"{away}@{home} total over"
    weather_pilot = REPO_ROOT / "docs" / "data-sources" / "research" / "2026-10-18" / "weather-pilot" / "weather-stadium-pilot.json"
    if weather_pilot.exists() and venue:
        try:
            sigs.extend(signals_from_weather(weather_pilot, {venue: total_hyp}))
        except Exception:
            pass
    return sigs


def run_slate(sport: str = "football/nfl", query: str = "", week: int | None = None,
              season: int | None = None) -> dict:
    games, slate_week, slate_season, byes = slate_games(sport, query)
    # reason_game() defaults to week=4; stamp the slate's real week so the Layer 2
    # facets (epa_facets before_week, ol_state) line up with the odds.
    wk = int(week) if week else slate_week
    gaps: list[str] = []
    if season:
        sn = int(season)
    elif slate_season:
        sn = slate_season
    else:
        sn = 2026
        gaps.append("season: not carried by the ESPN payload; defaulted to 2026")
    now = datetime.now(timezone.utc).isoformat()
    out_games = []
    cards = 0
    games_with_signals = 0
    games_with_engine_priors = 0
    market_only_candidates = 0
    splits_map: dict[tuple[str, str], dict] = {}
    rosters_2026_map: dict[str, dict] = {}
    bm97_doc: dict = {}
    try:
        from intelligence.calibration.betting_market_microstructure_2026 import load_public_betting_splits_2026
        from intelligence.reasoning.book_methods_97files_suite import load_97files_methods_audit
        from intelligence.reasoning.layers.layer_registry import _load_dynamic_tables
        from intelligence.reasoning.wave5_information_and_monitoring import armstrong_cascade_reading as _acr
        splits_map = load_public_betting_splits_2026()
        rosters_2026_map = (_load_dynamic_tables().get("espn_rosters_2026") or {})
        bm97_doc = load_97files_methods_audit()
    except Exception:
        _acr = None
    lrmc_ratings = ((bm97_doc.get("methods") or {}).get("kvam_sokol_lrmc_2026") or {}).get("ratings_by_team") or {}
    for g in games:
        priors, pgaps = priors_for_game(g["odds"], g["away"], g["home"])
        game_signals = signals_for_game(g["away"] or "?", g["home"] or "?", wk, sn)
        doc = reason_game(
            home=g["home"] or "?",
            away=g["away"] or "?",
            week=wk,
            season=sn,
            market_priors=priors or None,
            ingested_signals=game_signals or None,
        )
        rb = doc.get("ranked_board") or {}
        if any(len(u.get("steps") or []) > 0 for u in (rb.get("bayes_updates") or [])):
            games_with_signals += 1
        if (rb.get("engine_prior_meta") or {}).get("origin") == "engine_matchup":
            games_with_engine_priors += 1
        for c in (rb.get("candidates") or []):
            if c.get("edge_label") == "no signal edge \u2014 market only":
                market_only_candidates += 1
        aw_u = (g["away"] or "?").upper()
        hm_u = (g["home"] or "?").upper()
        aw_nv = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}.get(aw_u, aw_u)
        hm_nv = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}.get(hm_u, hm_u)
        sp_entry = splits_map.get((aw_nv, hm_nv))
        if sp_entry is not None and rb:
            rb["public_betting_split_2026"] = sp_entry
            if _acr is not None:
                ml_cand = next((c for c in (rb.get("candidates") or []) if c.get("play") == "MONEYLINE"), None)
                if ml_cand:
                    rb["armstrong_cascade_reading"] = _acr(
                        model_prob=float(ml_cand.get("posterior_home") or 0.5),
                        market_prob=float(ml_cand.get("market_devig_home") or 0.5),
                        ticket_pct=sp_entry.get("ml_home_ticket_pct"),
                        money_pct=sp_entry.get("ml_home_money_pct"),
                    )
        pi_h = float((lrmc_ratings.get(hm_nv) or {}).get("stationary_prob") or 0.0)
        pi_a = float((lrmc_ratings.get(aw_nv) or {}).get("stationary_prob") or 0.0)
        if rb and (pi_h + pi_a) > 0:
            rb["lrmc_markov_prob_home"] = round(pi_h / (pi_h + pi_a), 6)
        rh_d = rosters_2026_map.get(hm_nv)
        ra_d = rosters_2026_map.get(aw_nv)
        if rb and rh_d and ra_d:
            rb["espn_roster_injured_delta"] = int(rh_d.get("injured_players", 0)) - int(ra_d.get("injured_players", 0))
        doc["away"] = g["away"] or "?"
        doc["home"] = g["home"] or "?"
        doc["matchup"] = f"{g['away'] or '?'}@{g['home'] or '?'}"
        doc["gaps"].extend(pgaps)
        if emit_card is not None and g["home"] and g["away"] and g["home"] != "?" and g["away"] != "?":
            try:
                period_id = _nfl_week_to_period(wk)
                card_path, card_meta = emit_card(g["home"], g["away"],
                                                 date=datetime.now(timezone.utc).date().isoformat(),
                                                 week=period_id)
                doc["analyst_card"] = {"path": str(card_path), "thesis": card_meta["thesis"],
                                       "conviction": card_meta["conviction"],
                                       "domains": card_meta["domains"], "facts": card_meta["facts"]}
                cards += 1
            except Exception as exc:
                doc["gaps"].append(f"analyst card: failed ({type(exc).__name__}: {exc})")
        out_games.append(doc)
    cal_proto = None
    cal_diag = None
    online_wt_meta = None
    learned_wt_v2_meta = None
    micro_meta = None
    feed_mart_meta = None
    cs_audit = None
    try:
        from intelligence.calibration.wave6_calibration_suite import FROZEN_ECE_PROTOCOL
        from intelligence.calibration.walkforward_signal_weights_v2 import load_walkforward_weights_v2
        from intelligence.calibration.betting_market_microstructure_2026 import DEFAULT_OUT_PATH as _MICRO_PATH, build_market_microstructure_audit
        from intelligence.reasoning.wave5_information_and_monitoring import (
            DEFAULT_ONLINE_WEIGHTS_PATH,
            build_feed_health_martingales,
            csiszar_shields_evidence_audit,
            fit_online_hedge_signal_weights,
        )

        cal_proto = FROZEN_ECE_PROTOCOL
        cal_audit = REPO_ROOT / "data" / "calibration" / "wave6_calibration_audit_2026_11_28.json"
        if cal_audit.exists():
            aud = json.loads(cal_audit.read_text(encoding="utf-8"))
            cal_diag = {
                "nfl_slope_intercept": aud.get("step4_nfl_slope_intercept"),
                "murphy_nfl": (aud.get("step6_murphy_decomposition") or {}).get("nfl_devig_n5065"),
            }
        if DEFAULT_ONLINE_WEIGHTS_PATH.is_file():
            ow = json.loads(DEFAULT_ONLINE_WEIGHTS_PATH.read_text(encoding="utf-8"))
        else:
            ow = fit_online_hedge_signal_weights(write_artifact=True)
        online_wt_meta = {
            "path": "data/calibration/online_signal_weights_2026_11_29.json",
            "status": ow.get("status"),
            "n_updates": ow.get("n_updates"),
            "training_window": ow.get("training_window"),
            "theoretical_regret_bound_per_round": ow.get("theoretical_regret_bound_per_round"),
        }
        wf2 = load_walkforward_weights_v2()
        hp2 = wf2.get("historical_panel_1999_2025") or {}
        tp2 = wf2.get("historical_totals_panel_1999_2025") or {}
        learned_wt_v2_meta = {
            "path": "data/calibration/walkforward_cv_learned_weights_2026_11_29.json",
            "refit_cadence": wf2.get("refit_cadence"),
            "c_1se_selected": hp2.get("c_1se_selected"),
            "diebold_ch11_ml": hp2.get("diebold_ch11"),
            "diebold_ch11_totals": tp2.get("diebold_ch11"),
            "totals_wind_lr": (wf2.get("signal_lr_map") or {}).get("wind_above_12_mph"),
        }
        maud = json.loads(_MICRO_PATH.read_text(encoding="utf-8")) if _MICRO_PATH.is_file() else build_market_microstructure_audit(write_artifact=True)
        micro_meta = {
            "path": "data/calibration/market_microstructure_wong_buchdahl_2026_11_29.json",
            "refit_cadence": maud.get("refit_cadence"),
            "key_3_freq": ((maud.get("wong_key_numbers") or {}).get("key_numbers") or {}).get("3", {}).get("full_sample_freq"),
            "key_7_freq": ((maud.get("wong_key_numbers") or {}).get("key_numbers") or {}).get("7", {}).get("full_sample_freq"),
            "clv_2026_close_brier": (maud.get("clv_and_buchdahl_2026") or {}).get("close_brier_2026"),
            "splits_2026_matchups": (maud.get("public_splits_2026_summary") or {}).get("unique_nfl_matchups"),
            "vakyr_observations": ((maud.get("clv_and_buchdahl_2026") or {}).get("vakyr_benchmark") or {}).get("total_bin_observations"),
        }
        fh = build_feed_health_martingales()
        feed_mart_meta = {
            "path": "data/ops/feed_health_martingales_2026_11_29.json",
            "loader_count": fh.get("loader_count"),
            "loaders": {k: {"e_value": v["e_value"], "spc_drift_alert": v["spc_drift_alert"]} for k, v in (fh.get("loaders") or {}).items()},
        }
        cs_audit = csiszar_shields_evidence_audit(p_obs=0.58, p_null=0.50, n=5065, k_params=2)
        m97 = bm97_doc.get("methods") or {}
        wj_blk = m97.get("walsh_joshi_2024_model_selection") or {}
        wj_sel = wj_blk.get("selected_by_calibration") or {}
        ka_blk = m97.get("krippendorff_alpha_slate") or {}
        from intelligence.props.nelsen_sgp_copula import price_qb_wr_sgp_copula
        sgp_ref = price_qb_wr_sgp_copula(0.54, 0.52)
        dyn_t = _load_dynamic_tables()
        vakyr_path = REPO_ROOT / "data" / "calibration" / "wiring_v2_cycle_calibration_report_2026_11_29.json"
        vakyr_board = None
        if vakyr_path.is_file():
            vdoc = json.loads(vakyr_path.read_text(encoding="utf-8"))
            vwf = (vdoc.get("markets") or {}).get("nfl_ml_walkforward_oos_2020_2025") or {}
            vakyr_board = {
                "path": "data/calibration/wiring_v2_cycle_calibration_report_2026_11_29.json",
                "protocol_tag": vdoc.get("protocol_tag"),
                "brier_model": vwf.get("brier_model"),
                "brier_constant_base_rate": vwf.get("brier_constant_base_rate"),
                "bin_occupancy_ratio_20": (vwf.get("walsh_joshi_20bin") or {}).get("bin_occupancy_ratio"),
                "known_weaknesses_count": len(vdoc.get("known_weaknesses") or []),
            }
        w7_live_board = None
        w7_p = REPO_ROOT / "data" / "ops" / "wave7_queue_audit_2026_11_28.json"
        if w7_p.is_file():
            w7d = json.loads(w7_p.read_text(encoding="utf-8"))
            w7_live_board = {
                "artifact_path": "data/ops/wave7_queue_audit_2026_11_28.json",
                "bates_granger_weights": w7d.get("step7_bates_granger_weights"),
                "dm_vs_market_p_value": ((w7d.get("step6_forecast_eval_dm_payoff") or {}).get("dm_vs_market") or {}).get("p_value"),
                "judgmental_ledger_net_brier_imp": ((w7d.get("step8_judgmental_ledger") or {}).get("summary") or {}).get("net_brier_improvement"),
                "pcrk_capability": ((w7d.get("step14_ops_reliability") or {}).get("pcrk") or {}).get("pcrk"),
                "van_der_aalst_fitness": ((w7d.get("step15_process_conformance") or {}).get("conformance") or {}).get("token_replay_fitness"),
            }
        am_m_to_af_board = None
        am_m_p = REPO_ROOT / "data" / "calibration" / "amendment_m_accuracy_2026_11_29.json"
        am_n_p = REPO_ROOT / "data" / "calibration" / "amendment_npq_ratings_gates_2026_11_29.json"
        am_r_p = REPO_ROOT / "data" / "calibration" / "amendment_rstu_models_audit_2026_11_29.json"
        if am_m_p.is_file() and am_n_p.is_file() and am_r_p.is_file():
            md = json.loads(am_m_p.read_text(encoding="utf-8"))
            nd = json.loads(am_n_p.read_text(encoding="utf-8"))
            rd = json.loads(am_r_p.read_text(encoding="utf-8"))
            am_m_to_af_board = {
                "artifact_paths": [
                    "data/calibration/amendment_m_accuracy_2026_11_29.json",
                    "data/calibration/amendment_npq_ratings_gates_2026_11_29.json",
                    "data/calibration/amendment_rstu_models_audit_2026_11_29.json",
                ],
                "refit_cadence": md.get("refit_cadence"),
                "m_ij_se": md.get("ij_se"),
                "m_bca_eigenvalue_band": md.get("bca_eigenvalue_band"),
                "o_rejection_counts_raw_holm_bh": (nd.get("item_o_bogey_gate") or {}).get("rejection_counts_raw_holm_bh"),
                "p_schedule_connectivity": (nd.get("item_p_colley_massey_ratings") or {}).get("schedule_connectivity"),
                "q_burke_falls_on_int": ((nd.get("item_q_qb_perturbation_full_grid") or {}).get("burke_romo_int3_regression_fixture") or {}).get("falls_when_int_increases"),
                "r_block_f_statistic": (rd.get("item_r_feature_registration") or {}).get("block_f_statistic"),
                "s_negbin_beats_poisson_wr": ((rd.get("item_s_count_models") or {}).get("dispersion_by_market") or {}).get("wr_te_targets", {}).get("negbin_beats_poisson_aic"),
                "t_gam_dual_model_divergence": (rd.get("item_t_gam_splines") or {}).get("dual_model_divergence"),
                "u_oob_test_gap": (rd.get("item_u_classifier_regimes") or {}).get("oob_test_gap"),
                "aa_winsor_se_reduction_pct": (rd.get("item_aa_cold_start") or {}).get("winsor_se_reduction_pct"),
                "ab_mean_scrimmage_plays": ((rd.get("item_ab_live_state_sim_audit") or {}).get("possession_share_audit") or {}).get("mean_scrimmage_plays_per_game_team"),
                "ae_af_citation_audit_pass": (rd.get("item_ae_af_hygiene_and_assets") or {}).get("citation_audit_pass"),
            }
        vwxad_board = None
        v_p = REPO_ROOT / "data" / "calibration" / "amendment_v_survival_2026_11_29.json"
        wx_p = REPO_ROOT / "data" / "ops" / "amendment_wx_streaming_entity_2026_11_29.json"
        ac_p = REPO_ROOT / "data" / "calibration" / "amendment_ac_ad_audit_2026_11_29.json"
        if v_p.is_file() and wx_p.is_file() and ac_p.is_file():
            vd = json.loads(v_p.read_text(encoding="utf-8"))
            wxd = json.loads(wx_p.read_text(encoding="utf-8"))
            acd = json.loads(ac_p.read_text(encoding="utf-8"))
            iw = wxd.get("item_w_streaming_integrity") or {}
            ix = wxd.get("item_x_entity_resolution_text") or {}
            iac = acd.get("item_ac_player_forest_standards") or {}
            iad = acd.get("item_ad_subscriber_pricing_gate") or {}
            vwxad_board = {
                "artifact_paths": [
                    "data/calibration/amendment_v_survival_2026_11_29.json",
                    "data/ops/amendment_wx_streaming_entity_2026_11_29.json",
                    "data/calibration/amendment_ac_ad_audit_2026_11_29.json",
                ],
                "refit_cadence": vd.get("refit_cadence"),
                "v_c_index_oos_2026": ((vd.get("c_index_comparable_pairs") or {}).get("oos_2026") or {}).get("c_index"),
                "w_window_error_epsilon": iw.get("window_error_epsilon"),
                "w_m2_distinct_moment": iw.get("m2_distinct_moment"),
                "w_query_checklist_covered": (iw.get("query_checklist_coverage") or {}).get("covered_live_count"),
                "x_variant_table_size": ix.get("variant_table_size"),
                "x_near_duplicate_rate": ix.get("near_duplicate_rate"),
                "ac_c_hat_mse": (iac.get("shrinkage_selection_audit") or {}).get("c_hat_next_period_mse"),
                "ac_grid_boundary_flag": iac.get("grid_boundary_flag"),
                "ad_metric_criteria_pass": iad.get("metric_criteria_pass"),
                "ad_open_to_causal_epa_voi_gain": (iad.get("voi_stage_gain") or {}).get("open_to_causal_epa_gain"),
            }
        bm97_meta = {
            "path": "data/calibration/book_methods_97files_wiring_audit_2026_11_29.json",
            "refit_cadence": bm97_doc.get("refit_cadence"),
            "krippendorff_alpha_slate": ka_blk.get("alpha"),
            "krippendorff_thresholds": ka_blk.get("reliability_thresholds"),
            "odonoghue_icc_2_1": (m97.get("odonoghue_epa_reliability") or {}).get("icc_2_1"),
            "stark_woods_mmse_rho1": (m97.get("stark_woods_mmse_2026") or {}).get("wiener_mmse_optimal_recency_weight_rho1"),
            "field_max_vif": (m97.get("field_montgomery_vif_ml") or {}).get("max_vif"),
            "walsh_joshi_doctrine": wj_blk.get("doctrine_verdict"),
            "walsh_joshi_bin_occupancy_20": wj_sel.get("bin_occupancy_ratio_20"),
            "walsh_joshi_classwise_ece_20bin_gated": wj_sel.get("classwise_ece_20bin_gated"),
            "kaunitz_outlier_count": (m97.get("kaunitz_2017_multibook_2026") or {}).get("outlier_count"),
            "espn_rosters_2026_teams_loaded": len(rosters_2026_map),
            "archive2_scheme_teams_loaded": len(dyn_t.get("scheme_teams_2026") or {}),
            "archive2_market_games_teams_loaded": len(dyn_t.get("market_games_2026") or {}),
            "nelsen_copula_2e_ref": {
                "kendall_tau": sgp_ref.get("kendall_tau"),
                "theta_clayton": sgp_ref.get("theta_clayton"),
                "theta_gumbel": sgp_ref.get("theta_gumbel"),
                "tau_rho_consistent": (sgp_ref.get("tau_rho_consistency") or {}).get("consistent"),
            },
            "vakyr_cycle_calibration_report": vakyr_board,
            "wave7_forecasting_and_ops_live": w7_live_board,
            "wiring_v2_amendment_m_to_af": am_m_to_af_board,
            "wiring_v2_amendment_vwxad": vwxad_board,
        }
    except Exception:
        bm97_meta = None
    return {
        "generated_utc": now,
        "sport": sport,
        "week": wk,
        "season": sn,
        "byes": [b for b in byes if b],
        "games_requested": len(games),
        "cards_emitted": cards,
        "games_with_signals": games_with_signals,
        "games_with_engine_priors": games_with_engine_priors,
        "market_only_candidates": market_only_candidates,
        "market_price_check_weight": MARKET_CHECK_WEIGHT_DEFAULT,
        "market_price_check_cap": MARKET_CHECK_WEIGHT_CAP,
        "calibration_protocol": cal_proto,
        "calibration_diagnostics": cal_diag,
        "online_weights_artifact": online_wt_meta,
        "learned_weights_v2_artifact": learned_wt_v2_meta,
        "market_microstructure_artifact": micro_meta,
        "book_methods_97files_artifact": bm97_meta,
        "feed_health_martingale_artifact": feed_mart_meta,
        "csiszar_shields_smoother_audit": cs_audit,
        "games": out_games,
        "gaps": gaps,
        "note": (
            "matchup first, market price-check LAST (weight=0.05, cap=0.08); "
            "every game reasoned and ranked with explicit per-signal contributions"
        ),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sport", default="football/nfl")
    ap.add_argument("--date", default="", help="YYYYMMDD slate date param for ESPN (one day only)")
    ap.add_argument("--week", type=int, default=None,
                    help="week number. Without --date this ALSO drives the fetch "
                         "(?week=N&seasontype=2 -> the full week slate + byes); "
                         "with --date it only stamps the week")
    ap.add_argument("--season", type=int, default=None,
                    help="force the season (default: read from the ESPN payload)")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    if args.date:
        query = f"?dates={args.date}"
    elif args.week:
        query = f"?week={args.week}&seasontype=2"
    else:
        query = ""
    board = run_slate(args.sport, query, week=args.week, season=args.season)
    out_path = args.out or str(HERE / "traces" / f"slate-board-{datetime.now(timezone.utc).date().isoformat()}.json")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(board, f, indent=1, default=str)
    ranked = 0
    posterior = 0
    for g in board["games"]:
        rb = g.get("ranked_board") or {}
        if rb.get("candidates"):
            ranked += 1
        if rb.get("bayes_updates"):
            posterior += 1
    print(f"games: {board['games_requested']} | boards: {ranked} | cards: {board.get('cards_emitted', 0)} | posteriors: {posterior} -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
