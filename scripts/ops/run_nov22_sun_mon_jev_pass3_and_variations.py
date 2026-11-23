#!/usr/bin/env python3
"""Pass 3 Deepened JEV Simulation, Sensitivity Branches & 360 Pinnacle Stage 5 Gate.

Integrates Layer 1-6 reasoning package, cached 1,719 Pass-1 JEV snaps, Pass-2 overlays,
and newly ingested Motif sweep signals (docs/data-sources/research/2026-11-14/sweep-ingestion).
Queries jevkit.client.ask (~typesafe/jev-latest) for Pass 3 period & trench overlays,
simulates 10,000 conserved worlds (tracking 1Q, 1H, Full-Game scores and full player stat
vectors), executes Mike Evans & Baker Mayfield counterfactual sensitivity branches, and
LAST evaluates all Full/1H/1Q/Team-Total/Player-Prop markets against live Pinnacle 360
Class B de-vigged fair lines.
"""
from __future__ import annotations

import concurrent.futures
import csv
import json
import math
import pathlib
import re
import sys
import time
import unicodedata
from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
HERMES_JEV_PATH = pathlib.Path(r"C:\Users\Garrett\hermes-jev-skills")
for p in (str(HERMES_JEV_PATH), str(REPO_ROOT), str(REPO_ROOT / "scripts" / "ops")):
    if p not in sys.path:
        sys.path.insert(0, p)

from jevkit import client as jev_client  # noqa: E402
from scripts.ops.gse_coach_mind_simulator import sinkhorn_reallocate_weights  # noqa: E402

COST_MATRIX_5X5 = (
    (0.05, 0.35, 0.55, 0.75, 0.90),
    (0.35, 0.05, 0.28, 0.50, 0.75),
    (0.55, 0.28, 0.05, 0.42, 0.65),
    (0.75, 0.50, 0.42, 0.05, 0.48),
    (0.90, 0.75, 0.65, 0.48, 0.05),
)

N_WORLDS = 10_000
# Cycle 17.1 publishable prop markets. pass_yds / pass_att stay research-only: W11 full-board hit rates
# were 28.6% and 38.1% (n=21 each), so the evidence does not support publishing them yet.
PUBLISHABLE_PROP_MARKETS = {"rush_yds", "rush_att", "receptions", "rec_yds", "pass_comp", "pass_tds", "ints", "fg_made", "anytime_td"}
# Cycle 17.1 generative Dirichlet concentrations (dispersion is produced natively, no post-sim affine hack)
TARGET_CONC_GENERATIVE = 28.0
RUSH_CONC_GENERATIVE = 26.0


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _norm_player(name: str) -> str:
    s = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode("ascii").lower()
    s = s.replace(".", "").replace("'", "").replace("-", " ")
    toks = [t for t in s.split() if t not in {"jr", "sr", "ii", "iii", "iv", "v"}]
    return "".join(toks)


_FG_DRIVE_CACHE: dict[str, Any] | None = None


def _load_pbp_fg_and_drive_priors() -> dict[str, Any]:
    """Fit 2026 W1-10 PBP hierarchical FG logistic curve, per-kicker EB offsets, and team drive FGA rates."""
    global _FG_DRIVE_CACHE
    if _FG_DRIVE_CACHE is not None:
        return _FG_DRIVE_CACHE

    pbp_path = REPO_ROOT / "data" / "nflverse" / "pbp_2026_w1_w10.parquet"
    rosters_path = REPO_ROOT / "data" / "nflverse" / "rosters_2026.csv"
    w = np.array([2.0236, -1.0248, -0.0500, 0.2120], dtype=np.float64)
    team_eb_fga: dict[str, float] = {}
    team_eb_dist: dict[str, float] = {}
    kicker_eb_logit: dict[str, float] = {}
    kicker_gp: dict[str, int] = {}
    kicker_teams: dict[str, str] = {}
    team_kicker_norm: dict[str, str] = {}

    if pbp_path.exists():
        df = pd.read_parquet(
            pbp_path,
            columns=[
                "game_id", "week", "posteam", "field_goal_attempt",
                "field_goal_result", "kick_distance", "kicker_player_name",
                "wind", "roof",
            ],
        )
        tgames = df[["game_id", "posteam"]].dropna().drop_duplicates()
        tm_gp = tgames.groupby("posteam").size().to_dict()
        fg = df[df["field_goal_attempt"] == 1].copy()
        if len(fg) >= 50:
            fg["made"] = (fg["field_goal_result"] == "made").astype(float)
            fg["wind_clean"] = fg["wind"].fillna(0.0).where(~fg["roof"].isin(["dome", "closed"]), 0.0)
            fg["outdoor"] = (~fg["roof"].isin(["dome", "closed"])).astype(float)
            fg["dist_c"] = (fg["kick_distance"].fillna(40.0) - 40.0) / 10.0
            X = np.column_stack([
                np.ones(len(fg)),
                fg["dist_c"].to_numpy(),
                (fg["wind_clean"] / 10.0).to_numpy(),
                fg["outdoor"].to_numpy(),
            ])
            y = fg["made"].to_numpy()
            w_fit = np.zeros(4, dtype=np.float64)
            for _ in range(25):
                z = np.clip(X @ w_fit, -10.0, 10.0)
                p_fit = 1.0 / (1.0 + np.exp(-z))
                W = np.maximum(1e-6, p_fit * (1.0 - p_fit))
                grad = X.T @ (p_fit - y) + 1e-3 * w_fit
                H = (X.T * W) @ X + 1e-3 * np.eye(4)
                w_fit -= np.linalg.solve(H, grad)
            w = w_fit
            fg["p_hat"] = 1.0 / (1.0 + np.exp(-np.clip(X @ w, -10.0, 10.0)))
            league_fga = float(len(fg)) / max(1, len(tgames))
            for tm, sub_tm in fg.groupby("posteam"):
                n_g = int(tm_gp.get(str(tm), 9))
                team_eb_fga[str(tm)] = (len(sub_tm) + 4.0 * league_fga) / float(n_g + 4.0)
                team_eb_dist[str(tm)] = (float(sub_tm["kick_distance"].sum()) + 4.0 * 40.8) / float(len(sub_tm) + 4.0)
                latest_k = str(sub_tm.sort_values("week").iloc[-1]["kicker_player_name"] or "")
                if latest_k:
                    team_kicker_norm[str(tm)] = _norm_player(latest_k)
            for k_raw, sub_k in fg.groupby("kicker_player_name"):
                att_k = float(len(sub_k))
                made_k = float(sub_k["made"].sum())
                exp_k = float(sub_k["p_hat"].sum())
                var_k = float((sub_k["p_hat"] * (1.0 - sub_k["p_hat"])).sum())
                shrunk_lo = (made_k - exp_k) / max(2.5, var_k + 6.0)
                kicker_eb_logit[_norm_player(str(k_raw))] = float(np.clip(shrunk_lo, -0.45, 0.45))
                kicker_gp[_norm_player(str(k_raw))] = int(sub_k["game_id"].nunique())

    if rosters_path.exists():
        with rosters_path.open("r", encoding="utf-8", errors="replace") as f:
            for row in csv.DictReader(f):
                if row.get("position") == "K" or row.get("depth_chart_position") == "K":
                    nk = _norm_player(row.get("full_name") or "")
                    tm = str(row.get("team") or "").strip().upper()
                    if nk and tm:
                        kicker_teams[nk] = tm
                        # Link full-name kicker to PBP initial-surname kicker stats if available
                        parts = (row.get("full_name") or "").split()
                        if len(parts) >= 2:
                            init_key = _norm_player(f"{parts[0][0]}.{parts[-1]}")
                            if init_key in kicker_eb_logit and nk not in kicker_eb_logit:
                                kicker_eb_logit[nk] = kicker_eb_logit[init_key]
                                kicker_gp[nk] = kicker_gp.get(init_key, 6)

    _FG_DRIVE_CACHE = {
        "weights": w,
        "team_eb_fga": team_eb_fga,
        "team_eb_dist": team_eb_dist,
        "kicker_eb_logit": kicker_eb_logit,
        "kicker_gp": kicker_gp,
        "kicker_teams": kicker_teams,
        "team_kicker_norm": team_kicker_norm,
    }
    return _FG_DRIVE_CACHE


def _ask_jev_with_retry(state: dict[str, Any], questions: dict[str, Any], retries: int = 3) -> dict[str, Any]:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            resp = jev_client.ask(state, questions)
            return resp["answers"]
        except Exception as exc:
            last_err = exc
            time.sleep(0.4 * (attempt + 1))
    raise RuntimeError(f"JEV API failure after {retries} attempts: {last_err}")


def run_pass3_motif_jev_overlay(
    game: dict[str, Any],
    pass1_spine: dict[str, Any],
    pass2_overlay: dict[str, Any],
    motif_signals: dict[str, Any],
    spine_dir: pathlib.Path,
) -> dict[str, Any]:
    m = game["matchup"]
    aw, hm = game["away"], game["home"]
    out_path = spine_dir / f"{aw.lower()}_{hm.lower()}_pass3_motif_jev.json"
    if out_path.exists():
        cached = json.loads(out_path.read_text(encoding="utf-8"))
        if cached.get("schema") == "gse_nov22_jev_pass3_overlay_v1":
            return cached

    aw_ctx, hm_ctx = pass1_spine["away_ctx"], pass1_spine["home_ctx"]
    team_sig = motif_signals.get("team_signals") or {}
    aw_ms = team_sig.get(aw, {})
    hm_ms = team_sig.get(hm, {})

    state = {
        "matchup": m,
        "venue": game["venue"],
        "weather": game["weather"],
        "away_ctx": {
            "team": aw,
            "qb1": aw_ctx["qb1"],
            "srs": aw_ctx["srs"],
            "proe": aw_ctx["proe"],
            "motif_highlights": [h.get("title") for h in aw_ms.get("recent_nov19_21_highlights", [])[:4]],
            "pass2_deltas": pass2_overlay["team_pass2_deltas"][aw],
        },
        "home_ctx": {
            "team": hm,
            "qb1": hm_ctx["qb1"],
            "srs": hm_ctx["srs"],
            "proe": hm_ctx["proe"],
            "motif_highlights": [h.get("title") for h in hm_ms.get("recent_nov19_21_highlights", [])[:4]],
            "pass2_deltas": pass2_overlay["team_pass2_deltas"][hm],
        },
    }
    qs = {
        "q1_opening_script_tempo": jev_client.choice(
            f"1st-Quarter opening 15-script pace & efficiency for {m}",
            {"slow_conservative": "Methodical / punt-heavy Q1", "balanced": "League-average Q1 flow", "fast_explosive": "Scripted explosive Q1 scoring"},
        ),
        "half1_vs_half2_skew": jev_client.choice(
            f"First-half vs Second-half scoring distribution in {m}",
            {"first_half_heavy": "Front-loaded 1H scoring", "even_split": "Balanced 1H/2H", "second_half_surge": "2H adjustment / fatigue surge"},
        ),
        "away_trench_advantage": jev_client.noul(f"{aw} wins line-of-scrimmage trench & pressure matchup against {hm}"),
        "home_trench_advantage": jev_client.noul(f"{hm} wins line-of-scrimmage trench & pressure matchup against {aw}"),
        "motif_signal_conviction": jev_client.noul(f"Recent Nov 19-21 coaching/scheme/OL/pressure intelligence shifts baseline expectation in {m}"),
    }
    ans = _ask_jev_with_retry(state, qs)

    q1_fast = float(ans["q1_opening_script_tempo"]["probabilities"].get("fast_explosive", 0.3))
    q1_slow = float(ans["q1_opening_script_tempo"]["probabilities"].get("slow_conservative", 0.3))
    h1_heavy = float(ans["half1_vs_half2_skew"]["probabilities"].get("first_half_heavy", 0.3))
    h2_heavy = float(ans["half1_vs_half2_skew"]["probabilities"].get("second_half_surge", 0.3))
    aw_tr = float(ans["away_trench_advantage"]["noul"])
    hm_tr = float(ans["home_trench_advantage"]["noul"])
    conv = float(ans["motif_signal_conviction"]["noul"])

    out = {
        "schema": "gse_nov22_jev_pass3_overlay_v1",
        "generated_at_utc": _utc_now(),
        "matchup": m,
        "q1_scoring_share_shift": round(0.03 * (q1_fast - q1_slow), 5),
        "h1_scoring_share_shift": round(0.035 * (h1_heavy - h2_heavy), 5),
        "away_pass3_pts_delta": round((aw_tr - 0.48) * 2.2 * (0.65 + 0.5 * conv), 4),
        "home_pass3_pts_delta": round((hm_tr - 0.48) * 2.2 * (0.65 + 0.5 * conv), 4),
        "motif_conviction_noul": round(conv, 4),
        "raw_answers": ans,
    }
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return out


def simulate_pass3_worlds(
    pkg: dict[str, Any],
    spines_by_matchup: dict[str, dict[str, Any]],
    pass2_by_matchup: dict[str, dict[str, Any]],
    pass3_by_matchup: dict[str, dict[str, Any]],
    evans_override: float | None = None,
    mayfield_override: float | None = None,
    seed: int = 20261123,
) -> dict[str, Any]:
    """Run 10,000 correlated worlds tracking period scores, DK points, and player stats."""
    rng = np.random.default_rng(seed)
    pool = list(pkg["active_pool"])
    games = list(pkg["games"])
    n_players = len(pool)

    worlds_dk = np.zeros((N_WORLDS, n_players), dtype=np.float32)
    pass_yds = np.zeros((N_WORLDS, n_players), dtype=np.float32)
    pass_att = np.zeros((N_WORLDS, n_players), dtype=np.float32)
    pass_comp = np.zeros((N_WORLDS, n_players), dtype=np.float32)
    pass_tds = np.zeros((N_WORLDS, n_players), dtype=np.float32)
    ints_arr = np.zeros((N_WORLDS, n_players), dtype=np.float32)
    rush_yds = np.zeros((N_WORLDS, n_players), dtype=np.float32)
    rush_att = np.zeros((N_WORLDS, n_players), dtype=np.float32)
    rec_yds = np.zeros((N_WORLDS, n_players), dtype=np.float32)
    receptions = np.zeros((N_WORLDS, n_players), dtype=np.float32)
    any_tds = np.zeros((N_WORLDS, n_players), dtype=np.float32)

    player_idx_by_team: dict[str, list[int]] = {}
    for idx, p in enumerate(pool):
        player_idx_by_team.setdefault(p["team"], []).append(idx)

    from intelligence.models.period_and_total_engine import (
        compute_layered_game_expectation,
        simulate_discrete_period_scores,
    )
    from intelligence.models.prop_distribution_calibrator import (
        fit_walkforward_dispersion_params,
        simulate_drive_stall_field_goals,
    )

    disp_cfg = {**fit_walkforward_dispersion_params(), "target_conc": TARGET_CONC_GENERATIVE, "rush_conc": RUSH_CONC_GENERATIVE}
    game_summaries: dict[str, Any] = {}
    game_period_worlds: dict[str, dict[str, np.ndarray]] = {}
    team_fg_made: dict[str, np.ndarray] = {}
    fg_priors = _load_pbp_fg_and_drive_priors()
    max_conservation_residual = 0.0

    for g in games:
        m = g["matchup"]
        aw, hm = g["away"], g["home"]
        sp = spines_by_matchup[m]
        p2 = pass2_by_matchup[m]
        p3 = pass3_by_matchup[m]
        aw_ctx, hm_ctx = sp["away_ctx"], sp["home_ctx"]
        aw_j, hm_j = sp["team_jev_agg"][aw], sp["team_jev_agg"][hm]

        wx = g["weather"]
        wind = float(wx.get("wind_mph", 5.0))
        wind_pen = -0.08 * max(0.0, wind - 12.0) if not wx.get("indoor", False) else 0.0
        elev_boost = 0.25 if float(wx.get("elev_ft", 0.0)) >= 5000 else 0.0

        def _team_raw_and_sit(
            off_c: dict[str, Any],
            def_c: dict[str, Any],
            off_j: dict[str, Any],
            tm_p2: dict[str, Any],
            p3_delta: float,
            off_comp: dict[str, Any],
            def_comp: dict[str, Any],
            is_home: bool,
        ) -> tuple[float, float, float, float]:
            o_ppg = float((off_comp.get("offense_pg") or {}).get("pf_pg") or off_c.get("off_ppg") or 22.2)
            d_ppg = float((def_comp.get("defense_pg") or {}).get("pa_pg") or def_c.get("def_ppg_allowed") or 22.2)
            base = 0.52 * o_ppg + 0.48 * d_ppg
            base += 0.22 * (off_c["srs"] - def_c["srs"])
            base += (off_c["off_epa"] - def_c["def_epa"]) * 5.5
            sit = 1.00 if is_home else -1.00
            sit += (off_j["jev_coach_edge_noul"] - 0.5) * 3.8 + (off_j["jev_explosive_rate"] - 0.13) * 12.0
            sit -= (off_j["jev_turnover_rate"] - 0.025) * 24.0
            sit += wind_pen + elev_boost
            sit += tm_p2["net_pass_efficiency_tilt"] * 2.2
            sit -= (tm_p2["trench_pressure_risk_noul"] - 0.45) * 2.6
            sit += (tm_p2["ground_dominance_noul"] - 0.45) * 1.6
            sit -= tm_p2["altitude_2h_fatigue_boost"] * 10.0
            sit += p3_delta
            if mayfield_override == 0.0 and off_c["team"] == "TB":
                sit -= 2.45
            if evans_override == 0.0 and off_c["team"] == "SF":
                sit -= 0.75
            elif evans_override == 1.0 and off_c["team"] == "SF":
                sit += 0.45
            return (base + sit, sit, o_ppg, d_ppg)

        aw_p2, hm_p2 = p2["team_pass2_deltas"][aw], p2["team_pass2_deltas"][hm]
        aw_comp, hm_comp = g.get("away_compendium") or {}, g.get("home_compendium") or {}
        raw_aw, sit_aw, aw_o_ppg, aw_d_ppg = _team_raw_and_sit(aw_ctx, hm_ctx, aw_j, aw_p2, p3["away_pass3_pts_delta"], aw_comp, hm_comp, is_home=False)
        raw_hm, sit_hm, hm_o_ppg, hm_d_ppg = _team_raw_and_sit(hm_ctx, aw_ctx, hm_j, hm_p2, p3["home_pass3_pts_delta"], hm_comp, aw_comp, is_home=True)
        # Layer 1 Market anchor (if supplied) + Layer 2 indoor/RZ preservation without 44.4 compression
        exp_tot = float(np.clip(raw_aw + raw_hm, 28.0, 74.0))
        net_ppg_diff = (hm_o_ppg - hm_d_ppg) - (aw_o_ppg - aw_d_ppg)
        srs_diff = float(hm_ctx["srs"] - aw_ctx["srs"])
        net_epa_diff = float((hm_ctx["off_epa"] - hm_ctx["def_epa"]) - (aw_ctx["off_epa"] - aw_ctx["def_epa"]))
        exp_margin = 1.85 + 0.24 * net_ppg_diff + 0.25 * srs_diff + 4.0 * net_epa_diff + 0.65 * (sit_hm - sit_aw)
        mkt_l1 = g.get("market_layer1") or {"total": exp_tot, "home_spread": -exp_margin}
        layered = compute_layered_game_expectation(
            {
                "indoor": bool(wx.get("indoor", False)),
                "wind_mph": wind,
                "off_rz_td_aw": float(aw_ctx.get("rz_td_pct", 0.56)),
                "off_rz_td_hm": float(hm_ctx.get("rz_td_pct", 0.56)),
                "db_out_count": len(aw_ctx.get("db_out", [])) + len(hm_ctx.get("db_out", [])),
                "pace_sec": float(aw_ctx.get("pace_sec", 27.5) or 27.5),
            },
            market_layer1=mkt_l1,
            residual_bundle=g.get("residual_bundle"),
            mode="layered_stack",
        )
        mu_aw = float(np.clip(0.80 * layered["mu_aw"] + 0.20 * (0.5 * (exp_tot - exp_margin)), 9.5, 42.0))
        mu_hm = float(np.clip(0.80 * layered["mu_hm"] + 0.20 * (0.5 * (exp_tot + exp_margin)), 9.5, 42.0))

        t_raw = rng.standard_t(df=4.0, size=(N_WORLDS, 3))
        z_env = t_raw[:, 0] / math.sqrt(2.0)
        z_aw = 0.55 * z_env + 0.835 * (t_raw[:, 1] / math.sqrt(2.0))
        z_hm = 0.55 * z_env + 0.835 * (t_raw[:, 2] / math.sqrt(2.0))
        per_discrete = simulate_discrete_period_scores(
            mu_aw,
            mu_hm,
            q1_share_shift=float(p3["q1_scoring_share_shift"]),
            h1_share_shift=float(p3["h1_scoring_share_shift"]),
            n_worlds=N_WORLDS,
            rng=rng,
        )
        pts_aw, pts_hm = per_discrete["pts_aw"].astype(np.float64), per_discrete["pts_hm"].astype(np.float64)
        q1_aw, q1_hm = per_discrete["q1_aw"].astype(np.float64), per_discrete["q1_hm"].astype(np.float64)
        h1_aw, h1_hm = per_discrete["h1_aw"].astype(np.float64), per_discrete["h1_hm"].astype(np.float64)

        game_period_worlds[m] = {
            "pts_aw": pts_aw, "pts_hm": pts_hm,
            "h1_aw": h1_aw, "h1_hm": h1_hm,
            "q1_aw": q1_aw, "q1_hm": q1_hm,
        }
        game_summaries[m] = {
            "away": aw, "home": hm,
            "sim_away_mean": round(float(np.mean(pts_aw)), 2),
            "sim_home_mean": round(float(np.mean(pts_hm)), 2),
            "sim_total_mean": round(float(np.mean(pts_aw + pts_hm)), 2),
            "sim_home_spread_mean": round(float(np.mean(pts_hm - pts_aw)), 2),
            "home_win_prob": round(float(np.mean(pts_hm > pts_aw)), 4),
            "away_win_prob": round(float(np.mean(pts_aw > pts_hm)), 4),
            "sim_1h_total_mean": round(float(np.mean(h1_aw + h1_hm)), 2),
            "sim_1h_home_spread_mean": round(float(np.mean(h1_hm - h1_aw)), 2),
            "home_1h_win_prob": round(float(np.mean(h1_hm > h1_aw)), 4),
            "sim_1q_total_mean": round(float(np.mean(q1_aw + q1_hm)), 2),
            "sim_1q_home_spread_mean": round(float(np.mean(q1_hm - q1_aw)), 2),
            "home_1q_win_prob": round(float(np.mean(q1_hm > q1_aw)), 4),
        }
        exp_off_tds_game = 0.0

        for tm, opp_tm, team_pts, opp_pts, tm_ctx, tm_j, tm_p2, off_comp, opp_comp, z_tm, z_opp in (
            (aw, hm, pts_aw, pts_hm, aw_ctx, aw_j, aw_p2, aw_comp, hm_comp, z_aw, z_hm),
            (hm, aw, pts_hm, pts_aw, hm_ctx, hm_j, hm_p2, hm_comp, aw_comp, z_hm, z_aw),
        ):
            idxs = player_idx_by_team.get(tm, [])
            if not idxs:
                continue

            qbs = [i for i in idxs if pool[i]["position"] == "QB"]
            rbs = [i for i in idxs if pool[i]["position"] == "RB"]
            wrs_tes = [i for i in idxs if pool[i]["position"] in ("WR", "TE")]
            dsts = [i for i in idxs if pool[i]["position"] == "DST"]
            qbs.sort(key=lambda i: (0 if pool[i]["name"] == tm_ctx["qb1"] else 1, -pool[i]["salary"], -pool[i]["pbp_dk_pg"]))
            starter_qb = pool[qbs[0]] if qbs else None
            off_pbp_tm = (g.get("away_pbp_team") if tm == aw else g.get("home_pbp_team")) or {}
            def_pbp_tm = (g.get("home_pbp_team") if tm == aw else g.get("away_pbp_team")) or {}
            off_pass_ypg = float((off_comp.get("offense_pg") or {}).get("pass_y_pg") or 220.0)
            def_pass_ypg = float((opp_comp.get("defense_pg") or {}).get("pass_y_pg") or 220.0)
            off_rush_ypg = float((off_comp.get("offense_pg") or {}).get("rush_y_pg") or 112.0)
            def_rush_ypg = float((opp_comp.get("defense_pg") or {}).get("rush_y_pg") or 112.0)
            off_pass_gross = off_pass_ypg + 9.5
            def_pass_gross = def_pass_ypg + 9.5
            qb_pbp_py = off_pass_gross
            if starter_qb:
                q_sal = float(starter_qb.get("salary") or 0.0)
                qgp = int(starter_qb.get("healthy_gp") or starter_qb.get("player_gp") or 0)
                if q_sal <= 5000.0 and qgp < 3:
                    # Low-salary spot starter / backup QB must NOT inherit 100% of QB1's full-season team volume
                    obs_bak = float((starter_qb.get("pbp_usage") or {}).get("pass_yds", 0.0)) / max(1, qgp) if qgp > 0 else 182.0
                    qb_pbp_py = 0.72 * (0.65 * 185.0 + 0.35 * obs_bak) + 0.28 * off_pass_gross
                elif starter_qb.get("pbp_usage") and qgp > 0:
                    w_qb = qgp / (qgp + 3.0)
                    qb_pbp_py = w_qb * (float(starter_qb["pbp_usage"].get("pass_yds", 0.0)) / qgp) + (1.0 - w_qb) * off_pass_gross
            anchor_pass = 0.50 * qb_pbp_py + 0.25 * off_pass_gross + 0.25 * def_pass_gross
            anchor_rush = 0.55 * off_rush_ypg + 0.45 * def_rush_ypg

            # Hierarchical PBP Field Goal + Drive-Outcome Kicking Layer (unbiased drive stalls, ZERO 0.92*0.84 deflator)
            tm_eb_fga = float(fg_priors["team_eb_fga"].get(tm, 2.09))
            tm_avg_k_dist = float(fg_priors["team_eb_dist"].get(tm, 40.8))
            is_outdoor_fg = 0.0 if wx.get("indoor", False) else 1.0
            wind_fg_pen = -0.05 * (wind / 10.0) if (is_outdoor_fg > 0.5 and wind >= 8.0) else float(fg_priors["weights"][2]) * (0.0 if is_outdoor_fg < 0.5 else wind / 10.0)
            elev_fg_boost = 0.14 if float(wx.get("elev_ft", 0.0)) >= 5000 else 0.0
            k_norm_tm = fg_priors["team_kicker_norm"].get(tm, "")
            k_eb_lo = float(fg_priors["kicker_eb_logit"].get(k_norm_tm, 0.0))
            logit_fg = (
                float(fg_priors["weights"][0])
                + float(fg_priors["weights"][1]) * ((tm_avg_k_dist - 40.0) / 10.0)
                + wind_fg_pen
                + float(fg_priors["weights"][3]) * is_outdoor_fg
                + elev_fg_boost
                + k_eb_lo
            )
            p_fg_make = float(np.clip(1.0 / (1.0 + math.exp(-float(np.clip(logit_fg, -6.0, 6.0)))), 0.62, 0.94))
            fg_made_w = simulate_drive_stall_field_goals(
                team_pts=team_pts,
                opp_pts=opp_pts,
                is_q4_trailing_9plus=((opp_pts - team_pts) >= 13.0),
                rz_conv_prob=float(tm_ctx.get("rz_td_pct", 0.56)),
                fg_priors={"team_eb_fga": tm_eb_fga, "p_fg_make": p_fg_make},
                rng=rng,
            )
            team_fg_made[tm] = fg_made_w.astype(np.float32)
            mean_fg_pts = 3.0 * float(np.mean(fg_made_w))

            team_off_tds = np.maximum(0.35, (team_pts - (0.50 * 5.6 + 0.50 * (mean_fg_pts + 0.15))) / 6.98)
            exp_off_tds_game += float(np.mean(team_off_tds))
            pass_share = float(np.clip(
                0.55 * tm_j["jev_pass_rate"] + 0.45 * tm_ctx["early_down_pass_rate"] + 0.04 * tm_p2["net_pass_efficiency_tilt"],
                0.34, 0.72,
            ))
            wp_world = 1.0 / (1.0 + np.exp(-np.clip((team_pts - opp_pts) / 7.5, -6.0, 6.0)))
            wp_pass_shift = np.where(wp_world < 0.20, 0.048, np.where(wp_world < 0.30, 0.025, np.where(wp_world > 0.72, -0.095, -0.055 * (wp_world - 0.50))))
            script_pass_w = np.clip(pass_share + 0.0045 * (opp_pts - team_pts) + wp_pass_shift, 0.34, 0.78)
            mu_tm_pts = float(np.mean(team_pts))
            team_pass_yds = np.clip(anchor_pass + (team_pts - mu_tm_pts) * 4.2 + (script_pass_w - pass_share) * 145.0 + 28.0 * z_tm, 105.0, 455.0)
            team_rush_yds = np.clip(anchor_rush + (team_pts - mu_tm_pts) * 2.1 - (script_pass_w - pass_share) * 105.0 + 18.0 * z_tm, 42.0, 265.0)
            pass_td_share = np.clip(script_pass_w * 1.08, 0.42, 0.78)
            team_pass_tds = np.clip(team_off_tds * pass_td_share, 0.25, 5.2)
            team_total_rush_tds = np.maximum(0.12, team_off_tds - team_pass_tds)
            tm_ypc_off = float(off_pbp_tm.get("off_yds_per_comp_w10") or 11.15)
            eb_ypcomp = 0.55 * tm_ypc_off + 0.45 * 11.15
            if starter_qb and starter_qb.get("pbp_usage") and float(starter_qb["pbp_usage"].get("completions", 0.0)) >= 10.0:
                q_cp = float(starter_qb["pbp_usage"]["completions"])
                q_ypcomp = float(np.clip(float(starter_qb["pbp_usage"].get("pass_yds", 0.0)) / q_cp, 8.6, 13.8))
                w_qypc = q_cp / (q_cp + 65.0)
                eb_ypcomp = float(np.clip(w_qypc * q_ypcomp + (1.0 - w_qypc) * eb_ypcomp, 8.8, 13.4))
            team_comps = np.clip(team_pass_yds / (eb_ypcomp * 0.985), 12.0, 38.0)

            def _eb_comp_weight(pl: dict[str, Any]) -> float:
                gp = max(0, int(pl.get("healthy_gp") or pl.get("player_gp") or 0))
                dk_avg = float(pl["dk_avg_ppg"])
                sal_prior = max(0.0, (float(pl["salary"]) - 2800.0) / 360.0)
                if gp == 0 and dk_avg <= 0.1:
                    return 0.004
                pos_p = pl["position"]
                role_prior = (
                    (0.58 * dk_avg + 0.24 * sal_prior)
                    if pos_p in ("WR", "TE")
                    else float(np.clip(0.14 * dk_avg + 0.06 * sal_prior, 0.35, 3.00))
                )
                u = (pl.get("healthy_pbp_usage") or pl.get("pbp_usage"))
                if u and gp > 0:
                    rec_cnt = float(u.get("receptions", 0.0))
                    tgt_cnt = float(u.get("targets", 0.0))
                    rec_pg_s = rec_cnt / gp
                    ewma_rec_pg = float(u.get("ewma_receptions_pg", rec_pg_s))
                    l4_gp_r = int(u.get("l4_gp") or 0)
                    if l4_gp_r >= 1:
                        l4_rec_pg = float(u.get("l4_receptions", 0.0)) / float(l4_gp_r)
                        w_l4_r = l4_gp_r / (l4_gp_r + 1.5)
                        rec_rate = w_l4_r * l4_rec_pg + (1.0 - w_l4_r) * (0.50 * ewma_rec_pg + 0.50 * rec_pg_s)
                    else:
                        rec_rate = 0.78 * ewma_rec_pg
                    pos_cr_prior = 0.78 if pos_p == "RB" else (0.75 if pos_p == "TE" else 0.62)
                    eb_cr = float(np.clip((rec_cnt + 3.0 * pos_cr_prior) / (tgt_cnt + 3.0), 0.50, 0.85))
                    tgt_rate = tgt_cnt / gp
                    pos_rec_mult = 1.08 if pos_p == "RB" else (1.06 if pos_p == "TE" else 1.0)
                    pbp_comp_val = (rec_rate * 1.12 + (tgt_rate * eb_cr) * 0.42) * pos_rec_mult
                    w_pbp = gp / (gp + (1.8 if pos_p == "RB" else 2.5))
                    return max(0.015, w_pbp * pbp_comp_val + (1.0 - w_pbp) * role_prior)
                return max(0.015, role_prior)

            def _eb_ypr(pl: dict[str, Any]) -> float:
                pos_prior = {"WR": 12.5, "TE": 10.1, "RB": 6.2}.get(pl["position"], 10.5)
                u = (pl.get("healthy_pbp_usage") or pl.get("pbp_usage")) or {}
                rec_cnt = float(u.get("receptions", 0.0))
                if rec_cnt >= 3.0:
                    obs_ypr = float(np.clip(float(u.get("rec_yds", 0.0)) / rec_cnt, 3.8, 22.0))
                    w_ypr = rec_cnt / (rec_cnt + 14.0)
                    return float(np.clip(w_ypr * obs_ypr + (1.0 - w_ypr) * pos_prior, 4.4, 19.5))
                return pos_prior

            def _eb_rz_td_weight(pl: dict[str, Any]) -> float:
                gp = max(0, int(pl.get("healthy_gp") or pl.get("player_gp") or 0))
                base_c = _eb_comp_weight(pl) * (1.15 if pl["position"] in ("WR", "TE") else 0.65)
                u = (pl.get("healthy_pbp_usage") or pl.get("pbp_usage"))
                if u and gp > 0:
                    pbp_rz = (
                        float(u.get("rz_targets", 0.0)) * 0.55
                        + float(u.get("rec_tds", 0.0)) * 2.2
                        + float(u.get("receptions", 0.0)) * 0.12
                    ) / gp
                    w_pbp = gp / (gp + 4.0)
                    return max(0.05, w_pbp * pbp_rz + (1.0 - w_pbp) * base_c)
                return max(0.05, base_c)

            max_tm_rb_sal = max((float(pool[i]["salary"]) for i in rbs), default=4000.0)

            def _eb_rush_weight(pl: dict[str, Any]) -> float:
                gp = max(0, int(pl.get("healthy_gp") or pl.get("player_gp") or 0))
                dk_avg = float(pl["dk_avg_ppg"])
                sal = float(pl["salary"])
                sal_prior = max(0.0, (sal - 3500.0) / 310.0)
                if sal <= 4050.0 and dk_avg < 1.5 and gp < 4:
                    return 0.02
                if gp == 0 and dk_avg <= 0.1:
                    return 0.02
                role_prior = max(0.20, 0.30 * dk_avg + 0.55 * sal_prior)
                u = (pl.get("healthy_pbp_usage") or pl.get("pbp_usage"))
                if u and gp >= 2:
                    ewma_ra = float(u.get("ewma_rush_att_pg", float(u.get("rush_att", 0.0)) / gp))
                    ewma_ry = float(u.get("ewma_rush_yds_pg", float(u.get("rush_yds", 0.0)) / gp))
                    l4_gp = int(u.get("l4_gp") or 0)
                    if l4_gp >= 1:
                        l4_ra_pg = float(u.get("l4_rush_att", 0.0)) / float(l4_gp)
                        l4_ry_pg = float(u.get("l4_rush_yds", 0.0)) / float(l4_gp)
                        w_l4 = l4_gp / (l4_gp + (2.5 if sal < 4500.0 else 1.5))
                        rec_ra = w_l4 * l4_ra_pg + (1.0 - w_l4) * ewma_ra
                        rec_ry = w_l4 * l4_ry_pg + (1.0 - w_l4) * ewma_ry
                    else:
                        rec_ra = 0.65 * ewma_ra
                        rec_ry = 0.60 * ewma_ry
                    pbp_rush_val = rec_ry * 0.10 + rec_ra * 0.48 + (float(u.get("rush_tds", 0.0)) / gp) * 1.1
                    w_pbp = gp / (gp + (2.4 if sal >= 5200.0 else 3.5))
                    if l4_gp == 0 and max_tm_rb_sal - sal >= 1200.0 and dk_avg < 6.0:
                        w_pbp = min(w_pbp, 0.35)
                    w_val = max(0.04, w_pbp * pbp_rush_val + (1.0 - w_pbp) * role_prior)
                else:
                    l4_gp = 0
                    w_val = max(0.04, role_prior)
                if max_tm_rb_sal >= 5400.0 and ((sal <= 4150.0 and gp <= 3 and dk_avg < 4.5) or (sal <= 4400.0 and l4_gp == 0 and dk_avg < 5.0)):
                    w_val *= 0.40
                elif max_tm_rb_sal >= 5200.0 and sal <= 4250.0 and gp >= 2 and dk_avg < 4.0:
                    w_val *= 0.65
                return w_val

            def _eb_ypc(pl: dict[str, Any]) -> float:
                u = (pl.get("healthy_pbp_usage") or pl.get("pbp_usage")) or {}
                att = float(u.get("rush_att", 0.0))
                if att >= 8.0:
                    obs_ypc = float(np.clip(float(u.get("rush_yds", 0.0)) / att, 2.5, 6.2))
                    w_y = att / (att + 65.0)
                    return float(np.clip(w_y * obs_ypc + (1.0 - w_y) * 4.00, 3.05, 5.35))
                return 4.00

            all_rec_sorted = sorted(wrs_tes + rbs[:4], key=lambda i: (-_eb_comp_weight(pool[i]), -pool[i]["salary"]))
            rec_candidates = [i for i in all_rec_sorted if _eb_comp_weight(pool[i]) >= 0.04 or float(pool[i]["salary"]) >= 3500.0]
            if len(rec_candidates) < 3:
                rec_candidates = all_rec_sorted[:max(3, len(all_rec_sorted))]
            comp_shares = np.zeros((N_WORLDS, len(rec_candidates)), dtype=np.float64)
            yds_shares = np.zeros((N_WORLDS, len(rec_candidates)), dtype=np.float64)
            rec_td_shares = np.zeros((N_WORLDS, len(rec_candidates)), dtype=np.float64)
            eb_ypr_vec = np.array([_eb_ypr(pool[i]) for i in rec_candidates], dtype=np.float64) if rec_candidates else np.zeros(0, dtype=np.float64)
            team_w_ypr = np.ones(N_WORLDS, dtype=np.float64) * 10.9
            if rec_candidates:
                raw_w = np.array([_eb_comp_weight(pool[i]) for i in rec_candidates], dtype=np.float64)
                rz_w = np.array([_eb_rz_td_weight(pool[i]) for i in rec_candidates], dtype=np.float64)
                rz_prior_vec = rz_w / max(1e-9, rz_w.sum())
                for ex in tm_ctx["excluded_players"]:
                    if ex.get("position") in ("WR", "TE") and float(ex.get("dk_avg_ppg", 0)) >= 9.0:
                        sinkhorn_reallocate_weights(COST_MATRIX_5X5, np.array([0.30, 0.22, 0.14, 0.18, 0.16]), [], eps=0.002)
                        break

                q_active = np.ones((N_WORLDS, len(rec_candidates)), dtype=np.float64)
                for col_j, p_i in enumerate(rec_candidates):
                    nm_l = pool[p_i]["name"].lower()
                    if "mike evans" in nm_l and evans_override is not None:
                        q_active[:, col_j] = float(evans_override)
                    # Active-only prop conditioning (0% DNP zero injection on Q tags — props VOID on DNP)

                # Conserved completion, yardage (position/aDOT YPR), and red-zone receiving TD shares (calibrated dispersion)
                alpha_vec = np.maximum(0.01, (raw_w / max(1e-9, raw_w.sum())) * float(disp_cfg["target_conc"]))
                dir_draws = rng.gamma(alpha_vec, 1.0, size=(N_WORLDS, len(rec_candidates))) * q_active
                comp_shares = dir_draws / np.maximum(1e-9, dir_draws.sum(axis=1, keepdims=True))
                yds_raw = comp_shares * eb_ypr_vec[None, :]
                team_w_ypr = np.maximum(1e-6, yds_raw.sum(axis=1))
                yds_shares = yds_raw / team_w_ypr[:, None]
                rz_raw = (0.72 * comp_shares + 0.28 * rz_prior_vec[None, :]) * q_active
                rec_td_shares = rz_raw / np.maximum(1e-9, rz_raw.sum(axis=1, keepdims=True))
                max_conservation_residual = max(
                    max_conservation_residual,
                    float(np.max(np.abs(comp_shares.sum(axis=1) - 1.0))),
                    float(np.max(np.abs(yds_shares.sum(axis=1) - 1.0))),
                    float(np.max(np.abs(rec_td_shares.sum(axis=1) - 1.0))),
                )

            qb_rush_expectation = 14.0
            qb_rush_att_exp = 3.5
            qb_r_td_lam_team = 0.0
            qbs.sort(key=lambda i: (0 if pool[i]["name"] == tm_ctx["qb1"] else 1, -pool[i]["salary"], -pool[i]["pbp_dk_pg"]))
            for rank_q, qb_i in enumerate(qbs):
                is_daniels = "jalon daniels" in pool[qb_i]["name"].lower()
                is_mayfield = "baker mayfield" in pool[qb_i]["name"].lower()
                if (mayfield_override == 0.0 and is_mayfield) or (mayfield_override != 0.0 and rank_q > 0):
                    worlds_dk[:, qb_i] = 0.0
                    continue
                if mayfield_override == 0.0 and tm == "TB" and not is_daniels:
                    worlds_dk[:, qb_i] = 0.0
                    continue
                if rank_q == 0 or (mayfield_override == 0.0 and is_daniels):
                    nm_q = pool[qb_i]["name"].lower()
                    q_u = pool[qb_i].get("pbp_usage")
                    q_gp = max(0, int(pool[qb_i].get("player_gp") or 0))
                    if q_u and q_gp > 0:
                        pbp_qrush_s = float(q_u.get("rush_yds", 0.0)) / q_gp
                        pbp_qrush_e = float(q_u.get("ewma_rush_yds_pg", pbp_qrush_s))
                        pbp_qrush = 0.55 * pbp_qrush_e + 0.45 * pbp_qrush_s
                        pbp_qatt_s = float(q_u.get("rush_att", 0.0)) / q_gp
                        pbp_qatt_e = float(q_u.get("ewma_rush_att_pg", pbp_qatt_s))
                        pbp_qatt = 0.55 * pbp_qatt_e + 0.45 * pbp_qatt_s
                    else:
                        pbp_qrush = 0.0
                        pbp_qatt = 0.0

                    if (
                        (q_u and q_gp >= 2 and (pbp_qatt >= 6.5 or pbp_qrush >= 35.0))
                        or (q_u and q_gp == 1 and float(q_u.get("rush_yds", 0.0)) >= 40.0 and float(q_u.get("rush_att", 0.0)) >= 6.0)
                        or any(x in nm_q for x in ("allen", "jayden daniels", "jackson"))
                    ):
                        prior_rush = 30.0 if (q_gp <= 1 and not any(x in nm_q for x in ("allen", "jayden daniels", "jackson"))) else 32.5
                    elif (
                        (q_u and q_gp >= 2 and (pbp_qrush >= 15.0 or pbp_qatt >= 3.5))
                        or (q_u and q_gp == 1 and float(q_u.get("rush_yds", 0.0)) >= 22.0)
                        or any(x in nm_q for x in ("mahomes", "nix", "herbert", "williams", "lawrence", "mayfield", "ward", "mccarthy", "purdy", "shough"))
                    ):
                        prior_rush = 14.2
                    else:
                        prior_rush = 4.3

                    if q_u and q_gp > 0:
                        w_q = q_gp / (q_gp + (2.0 if q_gp >= 2 else 3.5))
                        qb_rush_base = w_q * pbp_qrush + (1.0 - w_q) * prior_rush
                        w_qi = q_gp / (q_gp + 3.0)
                        pbp_qint = float(q_u.get("ints", 0.0)) / q_gp
                        qb_int_lambda = float(np.clip(w_qi * pbp_qint + (1.0 - w_qi) * (0.55 + tm_j["jev_turnover_rate"] * 8.5), 0.25, 1.45))
                    else:
                        w_q = 0.0
                        qb_rush_base = prior_rush
                        qb_int_lambda = float(np.clip(0.55 + tm_j["jev_turnover_rate"] * 8.5, 0.25, 1.45))

                    qb_rush_expectation = float(np.clip(qb_rush_base, 2.6, 52.0))
                    kneels = rng.poisson(np.where(team_pts > opp_pts + 3.0, 1.30, 0.22), size=N_WORLDS)
                    kneel_yds = -1.0 * kneels.astype(np.float64)
                    mean_kneels = float(np.mean(kneels))
                    active_run_yds_mu = max(1.0, qb_rush_base + 0.85 * mean_kneels)
                    if q_u and q_gp > 0 and float(q_u.get("rush_att", 0.0)) >= 4.0:
                        est_active_att = max(1.0, float(q_u["rush_att"]) - 0.75 * q_gp)
                        obs_qypc = float(np.clip((float(q_u.get("rush_yds", 0.0)) + 0.75 * q_gp) / est_active_att, 3.6, 9.2))
                        eb_qb_ypc = float(np.clip((est_active_att * obs_qypc + 20.0 * 5.8) / (est_active_att + 20.0), 3.6, 9.2))
                    else:
                        eb_qb_ypc = 5.8
                    run_att_from_yds = active_run_yds_mu / eb_qb_ypc
                    if q_u and q_gp > 0:
                        pbp_active_att = max(0.25, pbp_qatt - mean_kneels)
                        run_att_lam = float(np.clip(0.55 * run_att_from_yds + 0.45 * (w_q * pbp_active_att + (1.0 - w_q) * run_att_from_yds), 0.22, 10.5))
                    else:
                        run_att_lam = float(np.clip(run_att_from_yds, 0.22, 10.5))
                    eff_qb_ypc = float(np.clip(active_run_yds_mu / max(0.20, run_att_lam), 3.2, 9.8))
                    n_runs = rng.poisson(np.maximum(0.05, run_att_lam * rng.gamma(6.5, 1.0 / 6.5, size=N_WORLDS)))
                    k_q = np.maximum(1.3, 1.35 * n_runs)
                    run_yds = np.where(n_runs > 0, n_runs * eff_qb_ypc * rng.gamma(k_q, 1.0 / k_q), 0.0)
                    qb_r_yds = np.clip(run_yds + kneel_yds, -3.0, 105.0)
                    qb_r_att = np.clip(n_runs + kneels, 0, 18).astype(np.float64)
                    qb_rush_att_exp = float(np.mean(qb_r_att))

                    prior_qrtd = float(np.clip(0.03 + 0.007 * qb_rush_base, 0.03, 0.36))
                    if q_u and q_gp > 0:
                        w_qt = q_gp / (q_gp + 4.0)
                        raw_qrtd = w_qt * (float(q_u.get("rush_tds", 0.0)) / q_gp) + (1.0 - w_qt) * prior_qrtd
                    else:
                        raw_qrtd = prior_qrtd
                    qb_r_td_lam = float(np.clip(raw_qrtd, 0.02, min(0.75, 0.55 * float(np.mean(team_total_rush_tds)))))
                    qb_r_td_lam_team = qb_r_td_lam
                    qb_r_td = rng.poisson(qb_r_td_lam, size=N_WORLDS).astype(np.float64)
                    qb_int = rng.poisson(qb_int_lambda, size=N_WORLDS)
                    qb_ptd = rng.poisson(np.clip(team_pass_tds, 0.2, 5.5))
                    qb_pass_w = np.clip(team_pass_yds + rng.normal(0.0, 26.0, size=N_WORLDS), 85.0, 470.0)
                    if q_u and float(q_u.get("pass_att", 0.0)) >= 10.0:
                        q_pa = float(q_u["pass_att"])
                        obs_cr = float(np.clip(float(q_u.get("completions", 0.0)) / q_pa, 0.52, 0.76))
                        w_cr = q_pa / (q_pa + 80.0)
                        base_cr = w_cr * obs_cr + (1.0 - w_cr) * 0.636
                    else:
                        base_cr = 0.636
                    qb_comp_rate_w = np.clip(
                        base_cr
                        + 0.03 * tm_p2["net_pass_efficiency_tilt"]
                        + np.where(wp_world < 0.20, -0.018, np.where(wp_world < 0.30, -0.008, np.where(wp_world > 0.72, 0.008, 0.0))),
                        0.55, 0.74,
                    )
                    qb_comp_w = np.clip(team_comps + rng.normal(0.0, 3.1, size=N_WORLDS), 8.0, 44.0)
                    qb_att_w = np.clip(qb_comp_w / qb_comp_rate_w + rng.normal(0.0, 2.0, size=N_WORLDS), 14.0, 56.0)
                    qb_pts = (
                        qb_pass_w * 0.04
                        + qb_ptd * 4.0
                        - qb_int * 1.0
                        + qb_r_yds * 0.1
                        + qb_r_td * 6.0
                        + np.where(qb_pass_w >= 300.0, 3.0, 0.0)
                    )
                    if pool[qb_i]["status"] == "Q" and mayfield_override is None:
                        qb_pts = qb_pts * np.where(rng.random(N_WORLDS) < 0.85, 1.0, 0.35)
                    worlds_dk[:, qb_i] = np.clip(qb_pts, -2.0, 52.0).astype(np.float32)
                    pass_yds[:, qb_i] = qb_pass_w.astype(np.float32)
                    pass_att[:, qb_i] = qb_att_w.astype(np.float32)
                    pass_comp[:, qb_i] = qb_comp_w.astype(np.float32)
                    pass_tds[:, qb_i] = qb_ptd.astype(np.float32)
                    ints_arr[:, qb_i] = qb_int.astype(np.float32)
                    rush_yds[:, qb_i] = qb_r_yds.astype(np.float32)
                    any_tds[:, qb_i] += qb_r_td.astype(np.float32)
                    rush_att[:, qb_i] = qb_r_att.astype(np.float32)

            # Precompute active WR/TE jet-sweep carry, yardage, and TD expectations so QB + WR + RB rushing conserves team totals
            wr_sweep_td_lams: dict[int, float] = {}
            wr_sweep_att_exp = 0.0
            wr_sweep_yds_exp = 0.0
            for w_i in wrs_tes:
                w_u = pool[w_i].get("pbp_usage")
                w_gp = max(0, int(pool[w_i].get("player_gp") or 0))
                if w_u and w_gp >= 2 and float(w_u.get("rush_yds", 0.0)) > 0.0:
                    w_eb = w_gp / (w_gp + 3.0)
                    wr_att_mu = float(np.clip((float(w_u.get("rush_att", 0.0)) / w_gp) * w_eb, 0.2, 4.5))
                    obs_w_att = max(1.0, float(w_u.get("rush_att", 1.0)))
                    obs_w_ypc = float(np.clip(float(w_u["rush_yds"]) / obs_w_att, 2.5, 14.0))
                    eb_wr_ypc = float(np.clip((obs_w_att * obs_w_ypc + 12.0 * 6.8) / (obs_w_att + 12.0), 4.0, 10.5))
                    wr_sweep_att_exp += wr_att_mu
                    wr_sweep_yds_exp += wr_att_mu * eb_wr_ypc
                if w_u and w_gp >= 2 and float(w_u.get("rush_tds", 0.0)) > 0.0:
                    w_eb = w_gp / (w_gp + 3.0)
                    wr_sweep_td_lams[w_i] = float(np.clip((float(w_u["rush_tds"]) / w_gp) * w_eb, 0.01, 0.25))
            team_rb_rush_tds = np.maximum(0.08, team_total_rush_tds - qb_r_td_lam_team - sum(wr_sweep_td_lams.values()))

            # Anchor RB rushing pool from conserved team total rush plays minus QB/WR carries + Sinkhorn RB1-OUT vacancy
            rb_out_vacated = False
            for ex in tm_ctx["excluded_players"]:
                if ex.get("position") == "RB" and (float(ex.get("dk_avg_ppg", 0.0)) >= 9.0 or float(ex.get("salary", 0.0)) >= 5500.0):
                    sinkhorn_reallocate_weights(COST_MATRIX_5X5, np.array([0.55, 0.25, 0.12, 0.05, 0.03]), [], eps=0.002)
                    rb_out_vacated = True
                    break

            rbs.sort(key=lambda i: (-_eb_rush_weight(pool[i]), -pool[i]["salary"]))
            active_rbs = rbs[:4]
            off_ra_pbp = 0.55 * float(off_pbp_tm.get("off_rush_att_pg_l4") or 0.0) + 0.45 * float(off_pbp_tm.get("off_rush_att_pg_w10") or 0.0)
            def_ra_pbp = 0.50 * float(def_pbp_tm.get("def_rush_att_allowed_pg_l4") or 0.0) + 0.50 * float(def_pbp_tm.get("def_rush_att_allowed_pg_w10") or 0.0)
            if off_ra_pbp > 5.0 and def_ra_pbp > 5.0:
                anchor_rush_att = 0.58 * off_ra_pbp + 0.42 * def_ra_pbp
            else:
                anchor_rush_att = anchor_rush / 4.05
            team_all_rush_att = np.clip(
                anchor_rush_att + (team_pts - mu_tm_pts) * 0.35 - (script_pass_w - pass_share) * 24.0 + 3.2 * z_tm,
                12.0, 48.0,
            )
            raw_rb_rush_att = np.maximum(10.0, team_all_rush_att - qb_rush_att_exp - wr_sweep_att_exp)
            team_rb_rush_att = np.clip(raw_rb_rush_att, 10.0, 38.0)

            rb_att_shares = np.zeros((N_WORLDS, len(active_rbs)), dtype=np.float64)
            rb_yds_shares = np.zeros((N_WORLDS, len(active_rbs)), dtype=np.float64)
            eb_ypc_vec = np.array([_eb_ypc(pool[i]) for i in active_rbs], dtype=np.float64) if active_rbs else np.zeros(0, dtype=np.float64)
            team_rb_w_ypc = np.full(N_WORLDS, 4.00, dtype=np.float64)
            if active_rbs:
                rb_raw = np.power(np.array([_eb_rush_weight(pool[i]) for i in active_rbs], dtype=np.float64), 1.08)
                if rb_out_vacated:
                    rb_raw[0] *= 1.45
                rb_alpha = np.maximum(0.04, (rb_raw / max(1e-9, rb_raw.sum())) * float(disp_cfg["rush_conc"]))
                rb_draws = rng.gamma(rb_alpha, 1.0, size=(N_WORLDS, len(active_rbs)))
                rb_att_shares = rb_draws / np.maximum(1e-9, rb_draws.sum(axis=1, keepdims=True))
                if len(active_rbs) >= 2:
                    # True 4Q garbage-time fraction (~25% of game snaps): transfer up to 26% of 4Q (~6.5% full-game) carries when wp_world > 0.78
                    blowout_shift = np.clip((wp_world - 0.78) / 0.22, 0.0, 1.0) * 0.065
                    take_rb1 = rb_att_shares[:, 0] * blowout_shift
                    rb_att_shares[:, 0] -= take_rb1
                    if len(active_rbs) >= 3:
                        rb_att_shares[:, 1] += 0.75 * take_rb1
                        rb_att_shares[:, 2] += 0.25 * take_rb1
                    else:
                        rb_att_shares[:, 1] += take_rb1
                rb_yds_raw = rb_att_shares * eb_ypc_vec[None, :]
                team_rb_w_ypc = np.maximum(2.5, rb_yds_raw.sum(axis=1))
                rb_yds_shares = rb_yds_raw / team_rb_w_ypc[:, None]
                max_conservation_residual = max(
                    max_conservation_residual,
                    float(np.max(np.abs(rb_att_shares.sum(axis=1) - 1.0))),
                    float(np.max(np.abs(rb_yds_shares.sum(axis=1) - 1.0))),
                )
            team_rb_yds_from_total = np.maximum(36.0, team_rush_yds - qb_rush_expectation - wr_sweep_yds_exp)
            matchup_rb_ypc = np.clip(team_rb_yds_from_total / np.maximum(1.0, raw_rb_rush_att), 3.05, 5.15)
            team_rb_ypc_eff = 0.50 * matchup_rb_ypc + 0.50 * team_rb_w_ypc
            team_rb_rush_yds = np.clip(team_rb_rush_att * team_rb_ypc_eff, 36.0, 215.0)

            rec_pts_by_idx: dict[int, np.ndarray] = {}
            for col_j, p_i in enumerate(rec_candidates):
                sh_c = comp_shares[:, col_j]
                sh_td = rec_td_shares[:, col_j]
                p_rc = rng.poisson(np.where(sh_c > 1e-6, team_comps * sh_c, 0.0)).astype(np.float64)
                player_ypr_w = np.clip((team_pass_yds / np.maximum(1.0, team_comps)) * (eb_ypr_vec[col_j] / team_w_ypr), 3.0, 28.0)
                k_ypr = np.maximum(4.0, float(disp_cfg["ypr_shape"]) * p_rc)
                ypr_shock = rng.gamma(k_ypr, 1.0 / k_ypr)
                p_ry = p_rc * player_ypr_w * ypr_shock
                p_rtd = rng.poisson(np.clip(team_pass_tds * sh_td, 0.0, 3.5))
                rec_yds[:, p_i] = p_ry.astype(np.float32)
                receptions[:, p_i] = p_rc.astype(np.float32)
                any_tds[:, p_i] += p_rtd.astype(np.float32)
                rec_pts_by_idx[p_i] = p_rc * 1.0 + p_ry * 0.1 + p_rtd * 6.0 + np.where(p_ry >= 100.0, 3.0, 0.0)

            for col_r, r_i in enumerate(active_rbs):
                sh_r = rb_att_shares[:, col_r]
                att_shock = rng.gamma(18.0, 1.0 / 18.0, size=N_WORLDS)
                p_ru_att = rng.poisson(np.maximum(0.04, team_rb_rush_att * sh_r * att_shock)).astype(np.float64)
                player_ypc_w = np.clip(team_rb_ypc_eff * (eb_ypc_vec[col_r] / team_rb_w_ypc), 2.5, 6.8)
                k_ypc = np.maximum(2.5, 2.4 * p_ru_att)
                p_ru = p_ru_att * player_ypc_w * rng.gamma(k_ypc, 1.0 / k_ypc)
                p_rutd = rng.poisson(np.clip(team_rb_rush_tds * sh_r * rng.gamma(8.0, 1.0 / 8.0, size=N_WORLDS), 0.0, 3.0))
                rush_yds[:, r_i] = p_ru.astype(np.float32)
                rush_att[:, r_i] = p_ru_att.astype(np.float32)
                any_tds[:, r_i] += p_rutd.astype(np.float32)
                rush_pts = p_ru * 0.1 + p_rutd * 6.0 + np.where(p_ru >= 100.0, 3.0, 0.0)
                worlds_dk[:, r_i] = np.clip(rush_pts + rec_pts_by_idx.get(r_i, 0.0), 0.0, 52.0).astype(np.float32)
            for r_zero in rbs[4:]:
                worlds_dk[:, r_zero] = np.clip(rec_pts_by_idx.get(r_zero, 0.0), 0.0, 52.0).astype(np.float32)

            for w_i in wrs_tes:
                wr_tot = rec_pts_by_idx.get(w_i, np.zeros(N_WORLDS))
                w_u = pool[w_i].get("pbp_usage")
                w_gp = max(0, int(pool[w_i].get("player_gp") or 0))
                if w_u and w_gp >= 2 and float(w_u.get("rush_yds", 0.0)) > 0.0:
                    w_eb = w_gp / (w_gp + 3.0)
                    wr_att_mu = float(np.clip((float(w_u.get("rush_att", 0.0)) / w_gp) * w_eb, 0.2, 4.5))
                    wr_att = rng.poisson(wr_att_mu, size=N_WORLDS).astype(np.float64)
                    obs_w_att = max(1.0, float(w_u.get("rush_att", 1.0)))
                    obs_w_ypc = float(np.clip(float(w_u["rush_yds"]) / obs_w_att, 2.5, 14.0))
                    eb_wr_ypc = float(np.clip((obs_w_att * obs_w_ypc + 12.0 * 6.8) / (obs_w_att + 12.0), 4.0, 10.5))
                    k_wr = np.maximum(1.4, 1.5 * wr_att)
                    wr_ry = np.where(wr_att > 0, wr_att * eb_wr_ypc * rng.gamma(k_wr, 1.0 / k_wr), 0.0)
                    rush_yds[:, w_i] = wr_ry.astype(np.float32)
                    rush_att[:, w_i] = wr_att.astype(np.float32)
                    wr_tot = wr_tot + wr_ry * 0.1
                if w_i in wr_sweep_td_lams:
                    wr_rtd = rng.poisson(wr_sweep_td_lams[w_i], size=N_WORLDS)
                    any_tds[:, w_i] += wr_rtd.astype(np.float32)
                    wr_tot = wr_tot + wr_rtd * 6.0
                worlds_dk[:, w_i] = np.clip(wr_tot, 0.0, 52.0).astype(np.float32)

            for d_i in dsts:
                pa_pts = np.where(opp_pts < 1, 10.0,
                         np.where(opp_pts < 7, 7.0,
                         np.where(opp_pts < 14, 4.0,
                         np.where(opp_pts < 21, 1.0,
                         np.where(opp_pts < 28, 0.0,
                         np.where(opp_pts < 35, -1.0, -4.0))))))
                opp_j = sp["team_jev_agg"][hm if tm == aw else aw]
                sacks = rng.poisson(np.clip(2.3 + (tm_j["jev_pressure_noul"] - 0.35) * 3.0, 0.8, 5.5), size=N_WORLDS)
                tov_d = rng.poisson(np.clip(1.1 + (opp_j["jev_turnover_rate"] - 0.025) * 18.0, 0.4, 3.2), size=N_WORLDS)
                dst_td = (rng.random(N_WORLDS) < 0.11).astype(np.float64) * 6.0
                worlds_dk[:, d_i] = np.clip(pa_pts + sacks * 1.0 + tov_d * 2.0 + dst_td, -4.0, 32.0).astype(np.float32)

        game_summaries[m]["expected_off_tds"] = round(exp_off_tds_game, 3)

    player_summaries = []
    for idx, p in enumerate(pool):
        w_vec = worlds_dk[:, idx].astype(np.float64)
        mean_v = float(np.mean(w_vec))
        med_v = float(np.median(w_vec))
        sorted_w = np.sort(w_vec)
        cvar20 = float(np.mean(sorted_w[: max(1, int(0.20 * N_WORLDS))]))
        sal_k = max(1.0, p["salary"] / 1000.0)
        boom_thresh = 3.0 * sal_k if p["position"] != "DST" else 12.0
        player_summaries.append({
            **{k: p[k] for k in ("dk_id", "name_plus_id", "name", "position", "roster_position", "salary", "team", "opponent", "matchup", "kickoff_utc", "status", "player_gp", "pbp_dk_pg", "dk_avg_ppg")},
            "sim_mean": round(mean_v, 3),
            "sim_median": round(med_v, 3),
            "sim_std": round(float(np.std(w_vec)), 3),
            "sim_p10": round(float(np.percentile(w_vec, 10)), 3),
            "sim_p90": round(float(np.percentile(w_vec, 90)), 3),
            "sim_p99": round(float(np.percentile(w_vec, 99)), 3),
            "sim_cvar20": round(cvar20, 3),
            "boom_prob": round(float(np.mean(w_vec >= boom_thresh)), 4),
            "pts_per_1k": round(mean_v / sal_k, 3),
        })

    return {
        "worlds_dk": worlds_dk,
        "pass_yds": pass_yds,
        "pass_att": pass_att,
        "pass_comp": pass_comp,
        "pass_tds": pass_tds,
        "ints": ints_arr,
        "rush_yds": rush_yds,
        "rush_att": rush_att,
        "rec_yds": rec_yds,
        "receptions": receptions,
        "any_tds": any_tds,
        "max_conservation_residual": max_conservation_residual,
        "game_summaries": game_summaries,
        "game_period_worlds": game_period_worlds,
        "team_fg_made": team_fg_made,
        "kicker_roster_teams": fg_priors["kicker_teams"],
        "kicker_gp_map": fg_priors["kicker_gp"],
        "player_summaries": player_summaries,
    }


def evaluate_360_stage5_gate(
    sim: dict[str, Any],
    pinnacle_360: dict[str, Any],
    pool: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Compare Pass 3 distributions LAST against Pinnacle 360 markets via Stage-5 OOF Sniper Gate."""
    assert pinnacle_360.get("used_in_simulation_features") is False
    from intelligence.gates.sniper_stage5_conjunction_gate import (
        build_sniper_and_research_cards,
        calibrate_stage5_probability,
        detect_unexplained_market_divergence,
        wilson_lower_bound,
    )

    idx_by_name = {_norm_player(p["name"]): idx for idx, p in enumerate(pool)}
    period_verdicts: dict[str, Any] = {}
    prop_verdicts: list[dict[str, Any]] = []
    period_cands: list[dict[str, Any]] = []
    prop_cands: list[dict[str, Any]] = []
    hit_vectors: dict[str, np.ndarray] = {}

    for m, pw in sorted(sim["game_period_worlds"].items()):
        pin_g = (pinnacle_360.get("games") or {}).get(m, {})
        pin_pers = pin_g.get("periods") or {}
        m_res: dict[str, Any] = {}
        aw_g, hm_g = m.split("@")

        period_vecs = {
            "full_game": (pw["pts_aw"], pw["pts_hm"]),
            "1H": (pw["h1_aw"], pw["h1_hm"]),
            "1Q": (pw["q1_aw"], pw["q1_hm"]),
        }
        for per_name, (aw_v, hm_v) in period_vecs.items():
            pm = pin_pers.get(per_name) or {}
            per_out: dict[str, Any] = {}
            if "moneyline" in pm:
                ml = pm["moneyline"]
                fh, fa = ml.get("fair_home_prob"), ml.get("fair_away_prob")
                if fh and fa:
                    mh = float(np.mean(hm_v > aw_v))
                    ma = float(np.mean(aw_v > hm_v))
                    pick_home = (mh - fh) >= (ma - fa)
                    raw_p = mh if pick_home else ma
                    fair_p = float(fh if pick_home else fa)
                    cal_p, conf = calibrate_stage5_probability(raw_p, "period_ml", healthy_gp=8, market_fair_prob=fair_p, market_blend_weight=0.58)
                    edge_cal = cal_p - fair_p
                    side_pick = f"{hm_g} ML" if pick_home else f"{aw_g} ML"
                    cid = f"{m}|{per_name}|moneyline"
                    hit_vectors[cid] = (hm_v > aw_v).astype(np.float64) if pick_home else (aw_v > hm_v).astype(np.float64)
                    qual = (edge_cal >= 0.018) and (fair_p >= 0.36)
                    obj = {
                        "id": cid,
                        "matchup": m,
                        "period": per_name,
                        "market_family": "moneyline",
                        "direction": "ML",
                        "side": side_pick if qual else "PASS",
                        "raw_model_prob": round(raw_p, 4),
                        "calibrated_prob": cal_p,
                        "model_prob": cal_p,
                        "fair_prob": round(fair_p, 4),
                        "market_fair_prob": round(fair_p, 4),
                        "wilson_lower_90": round(wilson_lower_bound(cal_p), 4),
                        "edge": round(edge_cal, 4),
                        "edge_vs_market": round(edge_cal, 4),
                        "confidence": f"{conf}/100",
                        "units": "0.5u" if qual else "0.0u",
                        "publishAllowed": qual,
                    }
                    per_out["moneyline"] = obj
                    period_cands.append(obj)
            if "spread" in pm:
                sp = pm["spread"]
                hl = sp.get("home_line")
                fh, fa = sp.get("fair_home_cover_prob"), sp.get("fair_away_cover_prob")
                if hl is not None and fh and fa:
                    mh = float(np.mean((hm_v - aw_v + float(hl)) > 0))
                    ma = float(np.mean((aw_v - hm_v - float(hl)) > 0))
                    pick_home = (mh - fh) >= (ma - fa)
                    raw_p = mh if pick_home else ma
                    fair_p = float(fh if pick_home else fa)
                    cal_p, conf = calibrate_stage5_probability(raw_p, "period_spread", healthy_gp=8, market_fair_prob=fair_p, market_blend_weight=0.58)
                    edge_cal = cal_p - fair_p
                    side_lbl = f"{hm_g} {hl:+g}" if pick_home else f"{aw_g} {-float(hl):+g}"
                    cid = f"{m}|{per_name}|spread"
                    hit_vectors[cid] = ((hm_v - aw_v + float(hl)) > 0).astype(np.float64) if pick_home else ((aw_v - hm_v - float(hl)) > 0).astype(np.float64)
                    qual = edge_cal >= 0.018
                    obj = {
                        "id": cid,
                        "matchup": m,
                        "period": per_name,
                        "market_family": "spread",
                        "direction": "SPREAD",
                        "side": side_lbl if qual else "PASS",
                        "raw_model_prob": round(raw_p, 4),
                        "calibrated_prob": cal_p,
                        "model_prob": cal_p,
                        "fair_prob": round(fair_p, 4),
                        "market_fair_prob": round(fair_p, 4),
                        "wilson_lower_90": round(wilson_lower_bound(cal_p), 4),
                        "edge": round(edge_cal, 4),
                        "edge_vs_market": round(edge_cal, 4),
                        "confidence": f"{conf}/100",
                        "units": "0.5u" if qual else "0.0u",
                        "publishAllowed": qual,
                    }
                    per_out["spread"] = obj
                    period_cands.append(obj)
            if "total" in pm:
                tot = pm["total"]
                ln = tot.get("line")
                fo, fu = tot.get("fair_over_prob"), tot.get("fair_under_prob")
                if ln is not None and fo and fu:
                    g_tot = hm_v + aw_v
                    mo = float(np.mean(g_tot > float(ln)))
                    mu = float(np.mean(g_tot < float(ln)))
                    pick_over = (mo - fo) >= (mu - fu)
                    raw_p = mo if pick_over else mu
                    fair_p = float(fo if pick_over else fu)
                    cal_p, conf = calibrate_stage5_probability(raw_p, "period_total", healthy_gp=8, market_fair_prob=fair_p, market_blend_weight=0.58)
                    edge_cal = cal_p - fair_p
                    side_lbl = f"OVER {ln}" if pick_over else f"UNDER {ln}"
                    cid = f"{m}|{per_name}|total"
                    hit_vectors[cid] = (g_tot > float(ln)).astype(np.float64) if pick_over else (g_tot < float(ln)).astype(np.float64)
                    qual = edge_cal >= 0.018
                    obj = {
                        "id": cid,
                        "matchup": m,
                        "period": per_name,
                        "market_family": "total",
                        "direction": "OVER" if pick_over else "UNDER",
                        "side": side_lbl if qual else "PASS",
                        "sim_mean_total": round(float(np.mean(g_tot)), 2),
                        "sim_mean": round(float(np.mean(g_tot)), 2),
                        "line": float(ln),
                        "market_line": ln,
                        "raw_model_prob": round(raw_p, 4),
                        "calibrated_prob": cal_p,
                        "model_prob": cal_p,
                        "fair_prob": round(fair_p, 4),
                        "market_fair_prob": round(fair_p, 4),
                        "wilson_lower_90": round(wilson_lower_bound(cal_p), 4),
                        "edge": round(edge_cal, 4),
                        "edge_vs_market": round(edge_cal, 4),
                        "confidence": f"{conf}/100",
                        "units": "0.5u" if qual else "0.0u",
                        "publishAllowed": qual,
                    }
                    per_out["total"] = obj
                    period_cands.append(obj)
            m_res[per_name] = per_out
        period_verdicts[m] = m_res

        stat_arrays = {
            "pass_yds": sim["pass_yds"],
            "pass_att": sim["pass_att"],
            "pass_comp": sim["pass_comp"],
            "pass_tds": sim["pass_tds"],
            "ints": sim["ints"],
            "rush_yds": sim["rush_yds"],
            "rush_att": sim["rush_att"],
            "rec_yds": sim["rec_yds"],
            "receptions": sim["receptions"],
            "anytime_td": sim["any_tds"],
        }
        k_roster_teams = sim.get("kicker_roster_teams") or {}
        k_gp_map = sim.get("kicker_gp_map") or {}
        team_fg_map = sim.get("team_fg_made") or {}
        known_k_teams = {
            k_roster_teams[_norm_player(pp["player"])]
            for pp in (pin_g.get("player_props") or [])
            if pp.get("market") == "fg_made" and k_roster_teams.get(_norm_player(pp["player"])) in (aw_g, hm_g)
        }
        other_k_team = next(iter({aw_g, hm_g} - known_k_teams), None)

        for pp in pin_g.get("player_props") or []:
            mkt = pp.get("market")
            if pp.get("line") is None:
                continue
            has_catalyst = False
            if mkt == "fg_made":
                nk_p = _norm_player(pp["player"])
                k_tm = k_roster_teams.get(nk_p)
                if k_tm not in (aw_g, hm_g):
                    k_tm = other_k_team
                if not k_tm or k_tm not in team_fg_map:
                    continue
                gp = int(k_gp_map.get(nk_p, 6))
                pos_p, status_p, p_team = "K", "ACTIVE", k_tm
                arr = team_fg_map[k_tm].astype(np.float64)
            elif mkt in stat_arrays:
                p_idx = idx_by_name.get(_norm_player(pp["player"]))
                if p_idx is None:
                    continue
                gp = int(pool[p_idx].get("healthy_gp") or pool[p_idx].get("player_gp") or 0)
                pos_p = pool[p_idx]["position"]
                status_p = pool[p_idx]["status"]
                p_team = pool[p_idx]["team"]
                arr = stat_arrays[mkt][:, p_idx].astype(np.float64)
                has_catalyst = bool(pool[p_idx].get("has_verified_catalyst") or status_p == "Q")
            else:
                continue

            line_v = float(pp["line"])
            mo = float(np.mean(arr > line_v))
            mu = float(np.mean(arr < line_v))
            fo, fu = pp.get("fair_over_prob"), pp.get("fair_under_prob")
            if not fo or not fu:
                continue
            pick_over = (mo - fo) >= (mu - fu)
            raw_p = mo if pick_over else mu
            fair_p = float(fo if pick_over else fu)
            cal_p, conf = calibrate_stage5_probability(
                raw_p,
                f"prop_{mkt}",
                healthy_gp=gp,
                market_fair_prob=fair_p,
                market_blend_weight=0.32,
            )
            edge_cal = cal_p - fair_p
            side = "OVER" if pick_over else "UNDER"
            arr_mean = float(np.mean(arr))
            arr_sd = max(0.5, float(np.std(arr)))
            div_check = detect_unexplained_market_divergence(
                sim_mean=arr_mean,
                market_line=line_v,
                empirical_sd=arr_sd,
                has_verified_catalyst=has_catalyst,
                sd_thresh=1.35,
            )
            qual = (
                (gp >= 4)
                and (status_p != "Q")
                and (mkt in PUBLISHABLE_PROP_MARKETS)
                and (edge_cal >= 0.018)
                and (arr_mean > 0.1)
                and bool(div_check["publishAllowed"])
            )
            cid = f"{m}|{pp['player']}|{mkt}"
            hit_vectors[cid] = (arr > line_v).astype(np.float64) if pick_over else (arr < line_v).astype(np.float64)
            pv_obj = {
                "id": cid,
                "matchup": m,
                "player": pp["player"],
                "athlete": pp["player"],
                "team": p_team,
                "position": pos_p,
                "player_gp": gp,
                "status": status_p,
                "market": mkt,
                "line": line_v,
                "sim_mean": round(arr_mean, 2),
                "recommended": f"{side} {line_v}" if qual else "PASS",
                "raw_model_prob": round(raw_p, 4),
                "calibrated_prob": cal_p,
                "model_prob": cal_p,
                "fair_prob": round(fair_p, 4),
                "market_fair_prob": round(fair_p, 4),
                "wilson_lower_90": round(wilson_lower_bound(cal_p), 4),
                "edge": round(edge_cal, 4),
                "edge_vs_market": round(edge_cal, 4),
                "confidence": f"{conf}/100",
                "units": "0.5u" if qual else "0.0u",
                "publishAllowed": qual,
                "decision": div_check["decision"] if not div_check["publishAllowed"] else ("QUALIFY" if qual else "PASS"),
            }
            _gs = sim["game_summaries"].get(m, {})
            _hm_margin = float(_gs.get("sim_home_spread_mean", 0.0))
            pv_obj["direction"] = side
            pv_obj["healthy_gp"] = gp
            pv_obj["projected_team_margin"] = round(_hm_margin if p_team == hm_g else -_hm_margin, 2)
            prop_verdicts.append(pv_obj)
            prop_cands.append(pv_obj)

    # Joint de-correlation (|rho| <= 0.35) + max 1 side/ML period bet per game
    card_bundle = build_sniper_and_research_cards(
        period_cands=period_cands,
        prop_cands=prop_cands,
        hit_vectors=hit_vectors,
        conformal_advisories={},
        max_sniper=15,
        max_abs_rho=0.35,
    )
    approved_by_id = {x["id"]: x for x in (card_bundle["sniper_card"] + card_bundle["standard_card"])}
    for c in period_cands:
        upd = approved_by_id.get(c["id"])
        if upd:
            c["tier"] = upd["tier"]
            c["units"] = upd["units"]
        else:
            c["publishAllowed"] = False
            c["side"] = "PASS"
            c["units"] = "0.0u"
    for pv in prop_verdicts:
        upd = approved_by_id.get(pv["id"])
        if upd:
            pv["tier"] = upd["tier"]
            pv["units"] = upd["units"]
        else:
            pv["publishAllowed"] = False
            pv["recommended"] = "PASS"
            pv["units"] = "0.0u"

    prop_verdicts.sort(key=lambda x: (-int(x["publishAllowed"]), -x["edge"]))
    return period_verdicts, prop_verdicts


def main() -> int:
    pkg = json.loads((REPO_ROOT / "data" / "engine" / "nov22_sun_mon_presim_reasoning_package_2026_11_21.json").read_text(encoding="utf-8"))
    motif = json.loads((REPO_ROOT / "data" / "engine" / "motif_sweep_week11_structured_signals_2026_11_21.json").read_text(encoding="utf-8"))
    pin360 = json.loads((REPO_ROOT / "data" / "engine" / "nov22_sun_mon_pinnacle_360_pricecheck_2026_11_21.json").read_text(encoding="utf-8"))
    cmp12 = json.loads((REPO_ROOT / "data" / "engine" / "nov22_sun_mon_jev_pass1_vs_pass2_comparison_2026_11_21.json").read_text(encoding="utf-8"))
    spine_dir = REPO_ROOT / "data" / "engine" / "jev_spines_nov22_sun_mon"

    spines_by_matchup = {}
    pass2_by_matchup = {}
    for g in pkg["games"]:
        m, aw, hm = g["matchup"], g["away"].lower(), g["home"].lower()
        spines_by_matchup[m] = json.loads((spine_dir / f"{aw}_{hm}_pass1_jev_spine.json").read_text(encoding="utf-8"))
        pass2_by_matchup[m] = json.loads((spine_dir / f"{aw}_{hm}_pass2_deepened_jev.json").read_text(encoding="utf-8"))

    print("[PASS 3 JEV] Querying JEV overlays over Motif + Pass 1/2 context across 12 games...", flush=True)
    pass3_by_matchup: dict[str, dict[str, Any]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = {
            ex.submit(run_pass3_motif_jev_overlay, g, spines_by_matchup[g["matchup"]], pass2_by_matchup[g["matchup"]], motif, spine_dir): g["matchup"]
            for g in pkg["games"]
        }
        for fut in concurrent.futures.as_completed(futs):
            m = futs[fut]
            pass3_by_matchup[m] = fut.result()

    print("[PASS 3 SIM] Running 10,000 conserved baseline worlds + Evans/Mayfield counterfactual branches...", flush=True)
    sim_base = simulate_pass3_worlds(pkg, spines_by_matchup, pass2_by_matchup, pass3_by_matchup, seed=20261123)
    sim_evans_in = simulate_pass3_worlds(pkg, spines_by_matchup, pass2_by_matchup, pass3_by_matchup, evans_override=1.0, seed=20261124)
    sim_evans_out = simulate_pass3_worlds(pkg, spines_by_matchup, pass2_by_matchup, pass3_by_matchup, evans_override=0.0, seed=20261125)
    sim_baker_out = simulate_pass3_worlds(pkg, spines_by_matchup, pass2_by_matchup, pass3_by_matchup, mayfield_override=0.0, seed=20261126)

    assert sim_base["max_conservation_residual"] < 1e-6

    npz_path = REPO_ROOT / "data" / "engine" / "nov22_sun_mon_jev_pass3_worlds_2026_11_21.npz"
    np.savez_compressed(
        npz_path,
        worlds_dk=sim_base["worlds_dk"],
        worlds_evans_active=sim_evans_in["worlds_dk"],
        worlds_evans_out=sim_evans_out["worlds_dk"],
        worlds_baker_out=sim_baker_out["worlds_dk"],
        pass_yds=sim_base["pass_yds"],
        pass_att=sim_base["pass_att"],
        pass_comp=sim_base["pass_comp"],
        pass_tds=sim_base["pass_tds"],
        ints=sim_base["ints"],
        rush_yds=sim_base["rush_yds"],
        rush_att=sim_base["rush_att"],
        rec_yds=sim_base["rec_yds"],
        receptions=sim_base["receptions"],
        any_tds=sim_base["any_tds"],
    )

    sum_path = REPO_ROOT / "data" / "engine" / "nov22_sun_mon_jev_pass3_summary_2026_11_21.json"
    sum_path.write_text(json.dumps({
        "schema": "gse_nov22_pass3_summary_v1",
        "generated_at_utc": _utc_now(),
        "n_worlds": N_WORLDS,
        "n_players": len(pkg["active_pool"]),
        "max_conservation_residual": sim_base["max_conservation_residual"],
        "games": sim_base["game_summaries"],
        "players_baseline": sim_base["player_summaries"],
        "players_evans_100pct_active": sim_evans_in["player_summaries"],
        "players_evans_0pct_out": sim_evans_out["player_summaries"],
        "players_baker_0pct_out": sim_baker_out["player_summaries"],
    }, indent=2) + "\n", encoding="utf-8")

    # Sensitivity & Pass 1 -> 2 -> 3 comparison
    sf_idx = [i for i, p in enumerate(pkg["active_pool"]) if p["team"] == "SF" and p["position"] in ("WR", "TE")]
    sf_ry_in = sim_evans_in["rec_yds"][:, sf_idx] if sf_idx else np.zeros((N_WORLDS, 0))
    sf_ry_out = sim_evans_out["rec_yds"][:, sf_idx] if sf_idx else np.zeros((N_WORLDS, 0))
    sf_rc_in = sim_evans_in["receptions"][:, sf_idx] if sf_idx else np.zeros((N_WORLDS, 0))
    sf_rc_out = sim_evans_out["receptions"][:, sf_idx] if sf_idx else np.zeros((N_WORLDS, 0))
    sf_tot_rc_in = np.maximum(1e-6, sf_rc_in.sum(axis=1)) if sf_idx else np.ones(N_WORLDS)
    sf_tot_rc_out = np.maximum(1e-6, sf_rc_out.sum(axis=1)) if sf_idx else np.ones(N_WORLDS)
    sf_lead_in = np.argmax(sf_ry_in, axis=1) if sf_idx else np.zeros(N_WORLDS, dtype=int)
    sf_lead_out = np.argmax(sf_ry_out, axis=1) if sf_idx else np.zeros(N_WORLDS, dtype=int)
    tb_qbs = [i for i, p in enumerate(pkg["active_pool"]) if p["team"] == "TB" and p["position"] == "QB"]
    comp_out = {
        "schema": "gse_nov22_pass1_2_3_comparison_v1",
        "generated_at_utc": _utc_now(),
        "games": {
            m: {
                "pass1_total": cmp12["games_comparison"][m]["pass1_total_mean"],
                "pass2_total": cmp12["games_comparison"][m]["pass2_total_mean"],
                "pass3_total": sim_base["game_summaries"][m]["sim_total_mean"],
                "delta_p2_to_p3": round(sim_base["game_summaries"][m]["sim_total_mean"] - cmp12["games_comparison"][m]["pass2_total_mean"], 2),
                "pass3_1h_total": sim_base["game_summaries"][m]["sim_1h_total_mean"],
                "pass3_1q_total": sim_base["game_summaries"][m]["sim_1q_total_mean"],
                "pass3_spread": sim_base["game_summaries"][m]["sim_home_spread_mean"],
            }
            for m in sorted(sim_base["game_summaries"].keys())
        },
        "sensitivity_branches": {
            "min_sf_mike_evans_100_vs_0_pass_catchers": [
                {
                    "name": pkg["active_pool"][i]["name"],
                    "mean_evans_in": sim_evans_in["player_summaries"][i]["sim_mean"],
                    "mean_evans_out": sim_evans_out["player_summaries"][i]["sim_mean"],
                    "delta": round(sim_evans_out["player_summaries"][i]["sim_mean"] - sim_evans_in["player_summaries"][i]["sim_mean"], 2),
                    "mean_rec_in": round(float(np.mean(sf_rc_in[:, k_sf])), 2),
                    "mean_rec_out": round(float(np.mean(sf_rc_out[:, k_sf])), 2),
                    "mean_rec_yds_in": round(float(np.mean(sf_ry_in[:, k_sf])), 2),
                    "mean_rec_yds_out": round(float(np.mean(sf_ry_out[:, k_sf])), 2),
                    "p50_rec_yds_out": round(float(np.percentile(sf_ry_out[:, k_sf], 50)), 1),
                    "p90_rec_yds_out": round(float(np.percentile(sf_ry_out[:, k_sf], 90)), 1),
                    "rec_share_pct_in": round(100.0 * float(np.mean(sf_rc_in[:, k_sf] / sf_tot_rc_in)), 2),
                    "rec_share_pct_out": round(100.0 * float(np.mean(sf_rc_out[:, k_sf] / sf_tot_rc_out)), 2),
                    "lead_team_rec_yds_prob_in": round(float(np.mean(sf_lead_in == k_sf)), 4),
                    "lead_team_rec_yds_prob_out": round(float(np.mean(sf_lead_out == k_sf)), 4),
                }
                for k_sf, i in enumerate(sf_idx)
            ],
            "tb_det_baker_out_qb_shift": [
                {
                    "name": pkg["active_pool"][i]["name"],
                    "mean_base": sim_base["player_summaries"][i]["sim_mean"],
                    "mean_baker_out": sim_baker_out["player_summaries"][i]["sim_mean"],
                }
                for i in tb_qbs
            ],
        },
    }
    (REPO_ROOT / "data" / "engine" / "nov22_sun_mon_pass1_pass2_pass3_comparison_2026_11_21.json").write_text(
        json.dumps(comp_out, indent=2) + "\n", encoding="utf-8"
    )

    period_verdicts, prop_verdicts = evaluate_360_stage5_gate(sim_base, pin360, pkg["active_pool"])
    qual_props = [x for x in prop_verdicts if x["publishAllowed"]]

    # Cycle 3-11 Post-Sim Stage 4 Calibration Diagnostics vs Pinnacle Fair Lines (ZERO leakage into sim!)
    by_mkt_diag: dict[str, list[dict[str, float]]] = {}
    by_pos_mkt_diffs: dict[str, list[float]] = {}
    for x in prop_verdicts:
        diff_v = float(x["sim_mean"]) - float(x["line"])
        by_mkt_diag.setdefault(x["market"], []).append({
            "diff": diff_v,
            "abs_diff": abs(diff_v),
            "brier_vs_fair": (float(x["model_prob"]) - float(x["fair_prob"])) ** 2,
            "abs_prob_gap": abs(float(x["model_prob"]) - float(x["fair_prob"])),
        })
        if x["market"] in ("anytime_td", "rec_yds", "receptions", "rush_att", "rush_yds"):
            pos_k = f"{x['market']}:{x.get('position', '?')}"
            by_pos_mkt_diffs.setdefault(pos_k, []).append(diff_v)

    by_position_market_bias = {
        pm_k: {
            "n": len(vals),
            "median_signed_diff": round(float(np.median(vals)), 3),
            "mean_signed_diff": round(float(np.mean(vals)), 3),
        }
        for pm_k, vals in sorted(by_pos_mkt_diffs.items())
    }

    per_game_td_cons: dict[str, dict[str, float]] = {}
    for m, gs in sorted(sim_base["game_summaries"].items()):
        sim_tds_m = sum(
            float(np.mean(sim_base["any_tds"][:, i]))
            for i, p in enumerate(pkg["active_pool"])
            if p["matchup"] == m
        )
        exp_tds_m = float(gs.get("expected_off_tds") or 0.0)
        per_game_td_cons[m] = {
            "sim_player_any_tds_sum": round(sim_tds_m, 3),
            "expected_off_tds": round(exp_tds_m, 3),
            "abs_diff": round(abs(sim_tds_m - exp_tds_m), 4),
        }
    td_conservation_audit = {
        "games_audited": len(per_game_td_cons),
        "max_abs_td_diff": round(max((v["abs_diff"] for v in per_game_td_cons.values()), default=0.0), 4),
        "per_game": per_game_td_cons,
    }

    # Period & Game-Level Stage 4 Calibration Diagnostics vs Pinnacle Fair Lines (Evaluation Only)
    tot_errs, spr_errs, h1_errs, q1_errs = [], [], [], []
    h1_spr_errs, q1_spr_errs, ml_briers, h1_ml_briers, q1_ml_briers, spr_briers, tot_briers = [], [], [], [], [], [], []
    per_game_audit: dict[str, dict[str, float | None]] = {}
    for m, pv in period_verdicts.items():
        fg = pv.get("full_game") or {}
        pin_pers = (pin360.get("games") or {}).get(m, {}).get("periods") or {}
        pin_tot = (fg.get("total") or {}).get("market_line")
        sim_tot = float(sim_base["game_summaries"][m]["sim_total_mean"])
        if fg.get("total") and pin_tot is not None:
            tot_errs.append(abs(float(fg["total"]["sim_mean_total"]) - float(pin_tot)))
            if fg["total"].get("model_prob") is not None and fg["total"].get("fair_prob") is not None:
                tot_briers.append((float(fg["total"]["model_prob"]) - float(fg["total"]["fair_prob"])) ** 2)
        pin_spr = (pin_pers.get("full_game") or {}).get("spread") or {}
        pin_home_spr = -float(pin_spr["home_line"]) if pin_spr.get("home_line") is not None else None
        sim_home_spr = float(sim_base["game_summaries"][m]["sim_home_spread_mean"])
        if pin_home_spr is not None:
            spr_errs.append(abs(sim_home_spr - pin_home_spr))
        per_game_audit[m] = {
            "sim_total": round(sim_tot, 2),
            "pin_total": float(pin_tot) if pin_tot is not None else None,
            "total_err": round(sim_tot - float(pin_tot), 2) if pin_tot is not None else None,
            "sim_home_spread": round(sim_home_spr, 2),
            "pin_home_spread": round(pin_home_spr, 2) if pin_home_spr is not None else None,
            "spread_err": round(sim_home_spr - pin_home_spr, 2) if pin_home_spr is not None else None,
        }
        if fg.get("spread") and fg["spread"].get("model_prob") is not None:
            spr_briers.append((float(fg["spread"]["model_prob"]) - float(fg["spread"]["fair_prob"])) ** 2)
        if (pv.get("1H") or {}).get("total") and pv["1H"]["total"].get("market_line") is not None:
            h1_errs.append(abs(float(pv["1H"]["total"]["sim_mean_total"]) - float(pv["1H"]["total"]["market_line"])))
        pin_h1_spr = (pin_pers.get("1H") or {}).get("spread") or {}
        if pin_h1_spr.get("home_line") is not None:
            h1_spr_errs.append(abs(float(sim_base["game_summaries"][m]["sim_1h_home_spread_mean"]) - (-float(pin_h1_spr["home_line"]))))
        if (pv.get("1Q") or {}).get("total") and pv["1Q"]["total"].get("market_line") is not None:
            q1_errs.append(abs(float(pv["1Q"]["total"]["sim_mean_total"]) - float(pv["1Q"]["total"]["market_line"])))
        pin_q1_spr = (pin_pers.get("1Q") or {}).get("spread") or {}
        if pin_q1_spr.get("home_line") is not None:
            q1_spr_errs.append(abs(float(sim_base["game_summaries"][m]["sim_1q_home_spread_mean"]) - (-float(pin_q1_spr["home_line"]))))
        if fg.get("moneyline"):
            ml_briers.append((float(fg["moneyline"]["model_prob"]) - float(fg["moneyline"]["fair_prob"])) ** 2)
        if (pv.get("1H") or {}).get("moneyline"):
            h1_ml_briers.append((float(pv["1H"]["moneyline"]["model_prob"]) - float(pv["1H"]["moneyline"]["fair_prob"])) ** 2)
        if (pv.get("1Q") or {}).get("moneyline"):
            q1_ml_briers.append((float(pv["1Q"]["moneyline"]["model_prob"]) - float(pv["1Q"]["moneyline"]["fair_prob"])) ** 2)

    # Reliability / Selectivity Breakdown across Qualified Signals (Evaluation Only)
    buckets: dict[str, list[float]] = {"50-59": [], "60-69": [], "70-79": [], "80+": []}
    for pv in period_verdicts.values():
        for per_d in pv.values():
            for mkt_d in per_d.values():
                if not isinstance(mkt_d, dict) or not mkt_d.get("publishAllowed"):
                    continue
                cf = int(str(mkt_d.get("confidence", "50/100")).split("/")[0])
                bkey = "80+" if cf >= 80 else ("70-79" if cf >= 70 else ("60-69" if cf >= 60 else "50-59"))
                buckets[bkey].append(float(mkt_d.get("edge", 0.0)))
    for pp in qual_props:
        cf = int(str(pp.get("confidence", "50/100")).split("/")[0])
        bkey = "80+" if cf >= 80 else ("70-79" if cf >= 70 else ("60-69" if cf >= 60 else "50-59"))
        buckets[bkey].append(float(pp.get("edge", 0.0)))

    # 4-Bin Probability ECE across all matched props vs Pinnacle Fair Probabilities (Evaluation Only)
    ece_edges = [("<0.60", 0.0, 0.60), ("0.60-0.70", 0.60, 0.70), ("0.70-0.80", 0.70, 0.80), ("0.80-1.00", 0.80, 1.01)]
    ece_bins: list[dict[str, Any]] = []
    prop_ece_num = 0.0
    for lbl, lo_e, hi_e in ece_edges:
        in_bin = [r for r in prop_verdicts if lo_e <= float(r["model_prob"]) < hi_e]
        if in_bin:
            mp = float(np.mean([float(r["model_prob"]) for r in in_bin]))
            fp = float(np.mean([float(r["fair_prob"]) for r in in_bin]))
            gap = abs(mp - fp)
            prop_ece_num += len(in_bin) * gap
            ece_bins.append({"bin": lbl, "n": len(in_bin), "mean_model_prob": round(mp, 4), "mean_fair_prob": round(fp, 4), "abs_gap": round(gap, 4)})
        else:
            ece_bins.append({"bin": lbl, "n": 0, "mean_model_prob": None, "mean_fair_prob": None, "abs_gap": 0.0})
    prop_ece_4bin = round(prop_ece_num / max(1, len(prop_verdicts)), 5)

    murphy_edges = [("<0.55", 0.0, 0.55), ("0.55-0.65", 0.55, 0.65), ("0.65-0.75", 0.65, 0.75), ("0.75-0.85", 0.75, 0.85), ("0.85+", 0.85, 1.01)]

    def _murphy_decomp(rows: list[dict[str, Any]]) -> dict[str, float | int]:
        n_r = len(rows)
        if n_r == 0:
            return {"n": 0, "reliability": 0.0, "resolution": 0.0, "uncertainty": 0.0, "expected_binary_brier": 0.0, "brier_vs_fair": 0.0}
        o_bar = float(np.mean([float(r["fair_prob"]) for r in rows]))
        rel_sum, res_sum = 0.0, 0.0
        for _, lo_m, hi_m in murphy_edges:
            sub_m = [r for r in rows if lo_m <= float(r["model_prob"]) < hi_m]
            if not sub_m:
                continue
            p_k = float(np.mean([float(r["model_prob"]) for r in sub_m]))
            o_k = float(np.mean([float(r["fair_prob"]) for r in sub_m]))
            rel_sum += len(sub_m) * ((p_k - o_k) ** 2)
            res_sum += len(sub_m) * ((o_k - o_bar) ** 2)
        rel = rel_sum / n_r
        res = res_sum / n_r
        unc = o_bar * (1.0 - o_bar)
        b_fair = float(np.mean([(float(r["model_prob"]) - float(r["fair_prob"])) ** 2 for r in rows]))
        return {
            "n": n_r,
            "reliability": round(rel, 5),
            "resolution": round(res, 5),
            "uncertainty": round(unc, 5),
            "expected_binary_brier": round(rel - res + unc, 5),
            "brier_vs_fair": round(b_fair, 5),
        }

    murphy_brier_decomposition = {
        "overall": _murphy_decomp(prop_verdicts),
        "by_market": {
            mkt: _murphy_decomp([r for r in prop_verdicts if r["market"] == mkt])
            for mkt in sorted(by_mkt_diag.keys())
        },
    }

    cal_summary = {
        "period_calibration_vs_pinnacle": {
            "full_total_mae": round(float(np.mean(tot_errs)), 3) if tot_errs else None,
            "full_spread_mae": round(float(np.mean(spr_errs)), 3) if spr_errs else None,
            "h1_total_mae": round(float(np.mean(h1_errs)), 3) if h1_errs else None,
            "h1_spread_mae": round(float(np.mean(h1_spr_errs)), 3) if h1_spr_errs else None,
            "q1_total_mae": round(float(np.mean(q1_errs)), 3) if q1_errs else None,
            "q1_spread_mae": round(float(np.mean(q1_spr_errs)), 3) if q1_spr_errs else None,
            "full_ml_brier_vs_fair": round(float(np.mean(ml_briers)), 5) if ml_briers else None,
            "h1_ml_brier_vs_fair": round(float(np.mean(h1_ml_briers)), 5) if h1_ml_briers else None,
            "q1_ml_brier_vs_fair": round(float(np.mean(q1_ml_briers)), 5) if q1_ml_briers else None,
            "full_spread_brier_vs_fair": round(float(np.mean(spr_briers)), 5) if spr_briers else None,
            "full_total_brier_vs_fair": round(float(np.mean(tot_briers)), 5) if tot_briers else None,
        },
        "per_game_spread_total_audit": per_game_audit,
        "td_conservation_audit": td_conservation_audit,
        "by_position_market_bias": by_position_market_bias,
        "gate_selectivity_buckets": {
            bk: {"count": len(vals), "mean_edge": round(float(np.mean(vals)), 4) if vals else 0.0}
            for bk, vals in buckets.items()
        },
        "prop_ece_4bin": prop_ece_4bin,
        "ece_bins": ece_bins,
        "murphy_brier_decomposition": murphy_brier_decomposition,
        "overall_prop_brier_vs_fair": round(float(np.mean([r["brier_vs_fair"] for lst in by_mkt_diag.values() for r in lst])), 5),
        "overall_prop_mae_vs_line": round(float(np.mean([r["abs_diff"] for lst in by_mkt_diag.values() for r in lst])), 3),
        "overall_mean_abs_prob_gap": round(float(np.mean([r["abs_prob_gap"] for lst in by_mkt_diag.values() for r in lst])), 4),
        "by_market": {
            mkt: {
                "n": len(lst),
                "mae_vs_line": round(float(np.mean([r["abs_diff"] for r in lst])), 3),
                "median_signed_diff": round(float(np.median([r["diff"] for r in lst])), 3),
                "brier_vs_fair": round(float(np.mean([r["brier_vs_fair"] for r in lst])), 5),
            }
            for mkt, lst in sorted(by_mkt_diag.items())
        },
    }

    stage5_json = {
        "schema": "gse_nov22_360_stage5_verdicts_v1",
        "generated_at_utc": _utc_now(),
        "used_pinnacle_in_simulation_features": False,
        "calibration_diagnostics_vs_pinnacle": cal_summary,
        "period_verdicts": period_verdicts,
        "player_props_evaluated": len(prop_verdicts),
        "player_props_qualified": len(qual_props),
        "player_prop_verdicts": prop_verdicts,
    }
    (REPO_ROOT / "data" / "engine" / "nov22_sun_mon_360_stage5_verdicts_2026_11_21.json").write_text(
        json.dumps(stage5_json, indent=2) + "\n", encoding="utf-8"
    )

    # Render private Stage 5 Pinnacle 360 review markdown
    md = [
        "# Week 11 (Nov 22-23, 2026) Pass 3 JEV vs. Live Pinnacle 360 Stage 5 Private Review",
        "",
        "> **PRIVATE PAYWALLED REVIEW:** Pinnacle prices used STRICTLY LAST (`used_in_simulation_features: false`). Stake units normalized at `1u = $5`.",
        "",
        "## 1. Full-Game, 1H & 1Q Conjunction Gate vs. Pinnacle Arcadia",
        "| Matchup | Full Total (Sim/Mkt) | Full Edge Verdict | 1H Verdict | 1Q Verdict |",
        "|---|---:|---|---|---|",
    ]
    for m, pv in sorted(period_verdicts.items()):
        fg_t = (pv.get("full_game") or {}).get("total") or {}
        fg_ml = (pv.get("full_game") or {}).get("moneyline") or {}
        h1_ml = (pv.get("1H") or {}).get("moneyline") or {}
        q1_ml = (pv.get("1Q") or {}).get("moneyline") or {}
        md.append(
            f"| `{m}` | {fg_t.get('sim_mean_total', '-')} / {fg_t.get('market_line', '-')} "
            f"| {fg_ml.get('side', 'PASS')} ({fg_ml.get('confidence', '50/100')}, {fg_ml.get('units', '0.0u')}) "
            f"| {h1_ml.get('side', 'PASS')} ({h1_ml.get('confidence', '50/100')}) "
            f"| {q1_ml.get('side', 'PASS')} ({q1_ml.get('confidence', '50/100')}) |"
        )
    per_cal = cal_summary["period_calibration_vs_pinnacle"]
    md += [
        "",
        f"## 2. Cycle 14 Stage 4 Calibration Diagnostics vs. Pinnacle Fair Lines (Evaluation Only)",
        f"- **Game/Period vs. Pinnacle (`12` games):** Full Total MAE `{per_cal['full_total_mae']}` | Spread MAE `{per_cal['full_spread_mae']}` | 1H Total/Spread MAE `{per_cal['h1_total_mae']}` / `{per_cal['h1_spread_mae']}` | 1Q Total/Spread MAE `{per_cal['q1_total_mae']}` / `{per_cal['q1_spread_mae']}`",
        f"- **Game/Period Briers vs Fair:** Full ML `{per_cal['full_ml_brier_vs_fair']}` | 1H ML `{per_cal['h1_ml_brier_vs_fair']}` | 1Q ML `{per_cal['q1_ml_brier_vs_fair']}` | Spread `{per_cal['full_spread_brier_vs_fair']}` | Total `{per_cal['full_total_brier_vs_fair']}`",
        f"- **Overall Prop Brier vs Fair:** `{cal_summary['overall_prop_brier_vs_fair']}` | **Murphy (Rel / Res / Unc):** `{murphy_brier_decomposition['overall']['reliability']}` / `{murphy_brier_decomposition['overall']['resolution']}` / `{murphy_brier_decomposition['overall']['uncertainty']}` | **Prop 4-Bin ECE:** `{cal_summary['prop_ece_4bin']}` | **Prop MAE vs Line:** `{cal_summary['overall_prop_mae_vs_line']}` | **Mean |Prob Gap|:** `{cal_summary['overall_mean_abs_prob_gap']}`",
        f"- **TD Conservation (`12` games):** max_abs_td_diff `{td_conservation_audit['max_abs_td_diff']}` | **Positional Bias (med):** `anytime_td:RB` `{by_position_market_bias.get('anytime_td:RB', {}).get('median_signed_diff', 0.0):+.3f}` | `rec_yds:RB` `{by_position_market_bias.get('rec_yds:RB', {}).get('median_signed_diff', 0.0):+.3f}` | `rec_yds:WR` `{by_position_market_bias.get('rec_yds:WR', {}).get('median_signed_diff', 0.0):+.3f}` | `receptions:RB` `{by_position_market_bias.get('receptions:RB', {}).get('median_signed_diff', 0.0):+.3f}`",
        "- **Gate Selectivity Buckets (n / mean edge):** " + " | ".join(
            f"`{bk}`: {bd['count']} ({bd['mean_edge']:+.4f})" for bk, bd in cal_summary["gate_selectivity_buckets"].items()
        ),
        "",
        "| Market | Count | MAE vs Line | Median Signed Diff | Brier vs Fair |",
        "|---|---:|---:|---:|---:|",
    ]
    for mkt, row in cal_summary["by_market"].items():
        md.append(f"| `{mkt}` | {row['n']} | {row['mae_vs_line']} | {row['median_signed_diff']:+.3f} | {row['brier_vs_fair']} |")
    md += [
        "",
        f"## 3. Two-Sided Player Props Evaluated (`{len(prop_verdicts)}` matched, `{len(qual_props)}` qualified `gp >= 3`, non-Q)",
        "| Matchup | Player (GP) | Market | Line | Sim Mean | Verdict | Conf | Units |",
        "|---|---|---|---:|---:|---|---|---|",
    ]
    for pp in prop_verdicts[:25]:
        md.append(
            f"| `{pp['matchup']}` | {pp['player']} ({pp['player_gp']}) | {pp['market']} | {pp['line']} | {pp['sim_mean']} | {pp['recommended']} | {pp['confidence']} | {pp['units']} |"
        )
    (REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-21" / "nov22-sun-mon-360-pinnacle-stage5-private-review.md").write_text(
        "\n".join(md) + "\n", encoding="utf-8"
    )

    print(
        f"[PASS 3 COMPLETE] max_residual={sim_base['max_conservation_residual']:.2e} "
        f"| props_matched={len(prop_verdicts)} | props_qualified={len(qual_props)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
