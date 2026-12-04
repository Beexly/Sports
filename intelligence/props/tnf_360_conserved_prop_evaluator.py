"""Conserved 10,000-World 360-Degree Evaluator, D-Vine SGPs & Portfolio Kelly.

Clean-room post-simulation evaluator connecting:
1. Real Weeks 1-12 nflverse player game logs & snap counts via DuckDB
2. POT Sinkhorn reallocation of vacated targets across OUT/IR players (double-WR IR vacuum)
3. Team-to-player conserved 10,000-world distribution modulated by live 2026 NGS metrics
4. Evaluation of ALL matched DraftKings Nash v1 two-sided markets (~360+ markets across
   Game Lines, 1Q-4Q, 1H/2H, Team Totals, Passing, Rushing, Receiving, Kicking, Defense/IDP,
   Fantasy, and H2H) with Shin de-vig, Bayesian shrinkage, +-0.20 market clamp, and Class B gates
5. pyvinecopulib D-vine correlated SGP analysis + SLSQP Simultaneous Portfolio Kelly sizing
"""
from __future__ import annotations

import math
from pathlib import Path
import re
from typing import Any, Sequence

import duckdb
import numpy as np

from intelligence.models.vine_copula_and_ot_engine import (
    DVinePropDistributionModel,
    joint_sgp_tail_probability,
    pot_sinkhorn_reallocate,
)
from intelligence.props.correlated_portfolio_kelly import (
    optimize_correlated_portfolio_kelly,
)
from intelligence.props.gse_prop_composite_and_edge_engine import (
    compute_composite_prop_rating,
    power_devig,
    shin_devig_pair,
)


def _american_to_decimal(american: int) -> float:
    return 1.0 + (float(american) / 100.0 if american > 0 else 100.0 / abs(float(american)))


def _normalize_player_name(raw: str) -> str:
    cleaned = re.sub(r"\s*\([A-Z]{2,4}\)\s*$", "", str(raw or "").strip())
    return re.sub(r"\s+", " ", cleaned).strip().lower()


def _dirichlet_shares(
    rng: np.random.Generator,
    weights: Sequence[float],
    n_worlds: int,
    concentration: float = 28.0,
) -> np.ndarray:
    """Sample positive conserved shares `(N_worlds, K)` summing strictly to 1.0 per world."""
    w = np.asarray(weights, dtype=np.float64)
    w = np.maximum(1e-4, w)
    w = w / np.sum(w)
    alpha = np.maximum(0.5, w * float(concentration))
    draws = rng.gamma(alpha, 1.0, size=(n_worlds, len(w)))
    return draws / np.maximum(1e-12, np.sum(draws, axis=1, keepdims=True))


def _load_nflverse_player_logs(
    stats_parquet: Path,
    away: str,
    home: str,
) -> dict[str, dict[str, Any]]:
    """Load real Weeks 1-12 per-player logs from local stats_player_week_2026.parquet."""
    con = duckdb.connect()
    aliases_a = ("LA", "LAR") if away.upper() in ("LA", "LAR") else (away.upper(),)
    aliases_h = ("LA", "LAR") if home.upper() in ("LA", "LAR") else (home.upper(),)
    in_sql = ", ".join(f"'{t}'" for t in sorted(set(aliases_a + aliases_h)))
    rows = con.execute(
        f"""
        SELECT player_display_name, team, position, week,
               COALESCE(passing_yards, 0), COALESCE(passing_tds, 0),
               COALESCE(passing_interceptions, 0), COALESCE(attempts, 0),
               COALESCE(completions, 0), COALESCE(rushing_yards, 0),
               COALESCE(carries, 0), COALESCE(rushing_tds, 0),
               COALESCE(receiving_yards, 0), COALESCE(receptions, 0),
               COALESCE(targets, 0), COALESCE(receiving_tds, 0),
               COALESCE(fg_made, 0), COALESCE(pat_made, 0),
               COALESCE(def_sacks, 0),
               COALESCE(def_tackles_solo, 0), COALESCE(def_tackle_assists, 0)
        FROM read_parquet('{stats_parquet.as_posix()}')
        WHERE team IN ({in_sql}) AND season_type = 'REG'
        ORDER BY player_display_name, week
        """
    ).fetchall()
    con.close()

    by_player: dict[str, dict[str, Any]] = {}
    for row in rows:
        nm, tm, pos = str(row[0]), ("LA" if str(row[1]).upper() == "LAR" else str(row[1]).upper()), str(row[2])
        key = _normalize_player_name(nm)
        rec = by_player.setdefault(
            key,
            {
                "name": nm,
                "team": tm,
                "pos": pos,
                "weeks": [],
                "pass_yds": [],
                "pass_tds": [],
                "ints": [],
                "pass_att": [],
                "pass_comp": [],
                "rush_yds": [],
                "carries": [],
                "rush_tds": [],
                "rec_yds": [],
                "rec": [],
                "targets": [],
                "rec_tds": [],
                "fgm": [],
                "pat": [],
                "sacks": [],
                "solo_tkl": [],
                "ast_tkl": [],
                "tot_tkl": [],
                "fantasy_pts": [],
            },
        )
        rec["weeks"].append(int(row[3]))
        rec["pass_yds"].append(float(row[4]))
        rec["pass_tds"].append(float(row[5]))
        rec["ints"].append(float(row[6]))
        rec["pass_att"].append(float(row[7]))
        rec["pass_comp"].append(float(row[8]))
        rec["rush_yds"].append(float(row[9]))
        rec["carries"].append(float(row[10]))
        rec["rush_tds"].append(float(row[11]))
        rec["rec_yds"].append(float(row[12]))
        rec["rec"].append(float(row[13]))
        rec["targets"].append(float(row[14]))
        rec["rec_tds"].append(float(row[15]))
        rec["fgm"].append(float(row[16]))
        rec["pat"].append(float(row[17]))
        rec["sacks"].append(float(row[18]))
        rec["solo_tkl"].append(float(row[19]))
        rec["ast_tkl"].append(float(row[20]))
        rec["tot_tkl"].append(float(row[19]) + float(row[20]))
        p_yds, p_tds, p_int = float(row[4]), float(row[5]), float(row[6])
        ru_yds, ru_tds = float(row[9]), float(row[11])
        rc_yds, rc_cnt, rc_tds = float(row[12]), float(row[13]), float(row[15])
        dk_fp = (
            p_yds * 0.04
            + p_tds * 4.0
            - p_int * 1.0
            + ru_yds * 0.10
            + ru_tds * 6.0
            + rc_yds * 0.10
            + rc_cnt * 1.0
            + rc_tds * 6.0
            + (3.0 if p_yds >= 300.0 else 0.0)
            + (3.0 if ru_yds >= 100.0 else 0.0)
            + (3.0 if rc_yds >= 100.0 else 0.0)
        )
        rec["fantasy_pts"].append(round(dk_fp, 2))
    return by_player


def _build_la_double_wr_vacuum_shares(
    out_ir_names: Sequence[str],
    ngs_by_name: dict[str, Any],
) -> tuple[dict[str, float], dict[str, Any]]:
    """Use POT Sinkhorn to reallocate LA vacated target pool anchored to actual W10-W12 post-Puka usage."""
    # Pre-injury LA role share template anchored to post-Puka W10-12 reality (Mumpfield WR1, Tutu field-stretcher,
    # Higbee secondary TE checkdown at ~43% catch rate in W8-12, Xavier Smith + Max Klare depth).
    roles = [
        ("Puka Nacua", 0.25, 0.0),
        ("Davante Adams", 0.16, 0.08),
        ("Konata Mumpfield", 0.14, 0.18),
        ("Kyren Williams", 0.11, 0.76),
        ("Tutu Atwell", 0.10, 0.28),
        ("Tyler Higbee", 0.08, 0.50),
        ("Colby Parkinson", 0.06, 0.56),
        ("Blake Corum", 0.04, 0.85),
        ("Xavier Smith", 0.03, 0.34),
        ("CJ Daniels", 0.02, 0.42),
        ("Max Klare", 0.01, 0.62),
    ]
    n = len(roles)
    # Role substitution transport cost in slot-archetype space
    feats = np.array([r[2] for r in roles], dtype=np.float64)
    cost_mat = np.abs(feats[:, None] - feats[None, :])
    for i in range(n):
        cost_mat[i, i] = 0.0
    base_shares = [r[1] for r in roles]
    out_low = {s.lower() for s in out_ir_names}
    vacated_idx = [
        i
        for i, (nm, _, _) in enumerate(roles)
        if nm.lower() in out_low or nm in ("Puka Nacua", "Davante Adams")
    ]
    post_shares, mass_moved, backend = pot_sinkhorn_reallocate(
        cost_mat.tolist(),
        base_shares,
        vacated_idx,
        reg=0.14,
    )
    active_map: dict[str, float] = {}
    for (nm, _, _), sh in zip(roles, post_shares):
        if sh > 1e-6:
            # Mild NGS separation tilt capped tightly +-5% relative
            ngs_rec = (ngs_by_name.get(nm.lower()) or {}).get("receiving") or {}
            sep = ngs_rec.get("avg_separation")
            mult = 1.0 + float(np.clip((float(sep) - 2.9) * 0.03, -0.05, 0.05)) if sep is not None else 1.0
            active_map[nm.lower()] = float(sh) * mult
    tot = sum(active_map.values())
    active_map = {k: round(v / max(1e-12, tot), 5) for k, v in active_map.items()}
    return active_map, {
        "backend": backend,
        "vacated_players": [roles[i][0] for i in vacated_idx],
        "mass_moved": round(mass_moved, 4),
        "post_shares": active_map,
    }


def _weighted_quantile_1d(vals: np.ndarray, weights: np.ndarray, q: float) -> float:
    order = np.argsort(vals)
    vs = vals[order]
    ws = weights[order]
    cdf = np.cumsum(ws) / max(1e-12, float(np.sum(ws)))
    return float(np.interp(q, cdf, vs))


def _prob_ge_or_gt(vec: np.ndarray, weights: np.ndarray, threshold: float, strict_gt: bool = True) -> float:
    if strict_gt:
        over_w = float(np.sum(weights[vec > threshold]))
        tie_w = 0.5 * float(np.sum(weights[vec == threshold]))
        return float(np.clip(over_w + tie_w, 0.001, 0.999))
    over_w = float(np.sum(weights[vec >= threshold]))
    return float(np.clip(over_w, 0.001, 0.999))


def _simulate_period_hurdle(
    rng: np.random.Generator,
    full_yds: np.ndarray,
    full_events: np.ndarray,
    period_frac: np.ndarray,
) -> np.ndarray:
    """Apply discrete Poisson catch/carry zero-hurdle for 1Q/1H yards props."""
    lam = np.maximum(0.02, full_events * period_frac)
    ev_p = rng.poisson(lam).astype(np.float64)
    yds_per_ev = np.clip(full_yds / np.maximum(0.5, full_events), 0.5, 45.0)
    return np.where(ev_p <= 0.0, 0.0, np.maximum(1.0, ev_p * yds_per_ev * rng.gamma(4.0, 0.25, size=full_yds.shape)))


def build_conserved_player_vectors_and_evaluate_360(
    *,
    away: str,
    home: str,
    mc: dict[str, Any],
    dk_board: dict[str, Any],
    an_splits: dict[str, Any],
    ngs_profiles: dict[str, Any],
    health: dict[str, Any],
    stats_parquet: Path,
    kc_def_rank_vs_pos: int = 12,
    la_def_rank_vs_pos: int = 8,
    seed: int = 20261203,
) -> dict[str, Any]:
    """Allocate team 10k simulation vectors to all active players & price all live 2-sided DK markets."""
    rng = np.random.default_rng(seed)
    vecs = mc["arrays"]
    ew = np.asarray(mc["entropic_weights"], dtype=np.float64)
    ew = ew / max(1e-12, float(np.sum(ew)))
    n_worlds = int(ew.shape[0])

    logs = _load_nflverse_player_logs(stats_parquet, away, home)
    ngs_map = ngs_profiles.get("players_by_lower_name") or {}

    la_out_names = [
        str(x.get("name") or "")
        for x in (health.get("espn_summary_injuries", {}).get(home) or [])
        if str(x.get("status") or "") in ("Out", "Injured Reserve")
    ]
    la_share_map, la_vacuum_meta = _build_la_double_wr_vacuum_shares(la_out_names, ngs_map)

    # Team scalar vectors
    aw_pass_yds = np.asarray(vecs["away_pass_yds"], dtype=np.float64)
    aw_pass_comp = np.asarray(vecs["away_pass_comp"], dtype=np.float64)
    aw_pass_att = np.asarray(vecs["away_pass_att"], dtype=np.float64)
    aw_pass_tds = np.asarray(vecs["away_pass_tds"], dtype=np.float64)
    aw_ints = np.asarray(vecs["away_ints"], dtype=np.float64)
    aw_rush_yds = np.asarray(vecs["away_rush_yds"], dtype=np.float64)
    aw_rush_att = np.asarray(vecs["away_rush_att"], dtype=np.float64)
    aw_qb_rush = np.asarray(vecs["away_qb_rush_yds"], dtype=np.float64)
    aw_score = np.asarray(vecs["away_score"], dtype=np.float64)
    aw_1q = np.asarray(vecs["away_1q_score"], dtype=np.float64)
    aw_1h = np.asarray(vecs["away_1h_score"], dtype=np.float64)
    aw_2h = np.maximum(0.0, aw_score - aw_1h)
    aw_fg = np.asarray(vecs["away_fg_made"], dtype=np.float64)
    aw_kpts = np.asarray(vecs["away_kicking_pts"], dtype=np.float64)
    aw_sacks_allowed = np.asarray(vecs["away_sacks"], dtype=np.float64)

    hm_pass_yds = np.asarray(vecs["home_pass_yds"], dtype=np.float64)
    hm_pass_comp = np.asarray(vecs["home_pass_comp"], dtype=np.float64)
    hm_pass_att = np.asarray(vecs["home_pass_att"], dtype=np.float64)
    hm_pass_tds = np.asarray(vecs["home_pass_tds"], dtype=np.float64)
    hm_ints = np.asarray(vecs["home_ints"], dtype=np.float64)
    hm_rush_yds = np.asarray(vecs["home_rush_yds"], dtype=np.float64)
    hm_rush_att = np.asarray(vecs["home_rush_att"], dtype=np.float64)
    hm_qb_rush = np.asarray(vecs["home_qb_rush_yds"], dtype=np.float64)
    hm_score = np.asarray(vecs["home_score"], dtype=np.float64)
    hm_1q = np.asarray(vecs["home_1q_score"], dtype=np.float64)
    hm_1h = np.asarray(vecs["home_1h_score"], dtype=np.float64)
    hm_2h = np.maximum(0.0, hm_score - hm_1h)
    hm_fg = np.asarray(vecs["home_fg_made"], dtype=np.float64)
    hm_kpts = np.asarray(vecs["home_kicking_pts"], dtype=np.float64)
    hm_sacks_allowed = np.asarray(vecs["home_sacks"], dtype=np.float64)

    tot_pts = aw_score + hm_score
    aw_tds_est = np.round(np.maximum(0.0, (aw_score - aw_fg * 3.0) / 7.0))
    hm_tds_est = np.round(np.maximum(0.0, (hm_score - hm_fg * 3.0) / 7.0))
    tot_tds = aw_tds_est + hm_tds_est

    # Conserved DISCRETE NFL quarter/half scoring from realized team TDs & FGs
    # Avoids continuous fractional points that make `score > 0` artificially ~99% in Q1-Q4.
    def _split_quarters_discrete(td_vec: np.ndarray, fg_vec: np.ndarray) -> tuple[list[np.ndarray], list[np.ndarray], list[np.ndarray]]:
        td_i = np.maximum(0, td_vec.astype(int))
        fg_i = np.maximum(0, fg_vec.astype(int))
        tq1 = rng.binomial(td_i, 0.21)
        tq2 = rng.binomial(td_i - tq1, 0.30 / 0.79)
        tq3 = rng.binomial(td_i - tq1 - tq2, 0.22 / 0.49)
        tq4 = td_i - tq1 - tq2 - tq3
        fq1 = rng.binomial(fg_i, 0.22)
        fq2 = rng.binomial(fg_i - fq1, 0.30 / 0.78)
        fq3 = rng.binomial(fg_i - fq1 - fq2, 0.23 / 0.48)
        fq4 = fg_i - fq1 - fq2 - fq3
        q_tds = [t.astype(np.float64) for t in (tq1, tq2, tq3, tq4)]
        q_fgs = [f.astype(np.float64) for f in (fq1, fq2, fq3, fq4)]
        q_pts = [7.0 * qt + 3.0 * qf for qt, qf in zip(q_tds, q_fgs)]
        return q_pts, q_tds, q_fgs

    aw_q_pts, aw_q_tds, _ = _split_quarters_discrete(aw_tds_est, aw_fg)
    hm_q_pts, hm_q_tds, _ = _split_quarters_discrete(hm_tds_est, hm_fg)
    aw_1q, aw_2q, aw_3q, aw_4q = aw_q_pts
    hm_1q, hm_2q, hm_3q, hm_4q = hm_q_pts
    aw_1h = aw_1q + aw_2q
    aw_2h = aw_3q + aw_4q
    hm_1h = hm_1q + hm_2q
    hm_2h = hm_3q + hm_4q
    tot_1q = aw_1q + hm_1q
    tot_1h = aw_1h + hm_1h
    tot_2h = aw_2h + hm_2h
    tds_1h_vec = aw_q_tds[0] + aw_q_tds[1] + hm_q_tds[0] + hm_q_tds[1]
    tds_2h_vec = aw_q_tds[2] + aw_q_tds[3] + hm_q_tds[2] + hm_q_tds[3]

    # Conserved per-world 1Q & 1H ratio factors calibrated around empirical 24% 1Q / 48% 1H volume splits
    aw_1q_frac = 0.55 * 0.24 + 0.45 * np.clip(aw_1q / np.maximum(7.0, aw_score), 0.05, 0.42)
    aw_1h_frac = 0.55 * 0.48 + 0.45 * np.clip(aw_1h / np.maximum(10.0, aw_score), 0.25, 0.70)
    hm_1q_frac = 0.55 * 0.24 + 0.45 * np.clip(hm_1q / np.maximum(7.0, hm_score), 0.05, 0.42)
    hm_1h_frac = 0.55 * 0.48 + 0.45 * np.clip(hm_1h / np.maximum(10.0, hm_score), 0.25, 0.70)

    # Conserved KC receiving allocation across verified active roster
    kc_rec_specs = [
        ("travis kelce", 0.23, 0.22),
        ("rashee rice", 0.23, 0.22),
        ("xavier worthy", 0.14, 0.15),
        ("josh downs", 0.13, 0.13),
        ("emmett johnson", 0.11, 0.11),
        ("kenneth walker iii", 0.08, 0.09),
        ("noah gray", 0.05, 0.05),
        ("cyrus allen", 0.03, 0.03),
    ]
    kc_rec_yds_sh = _dirichlet_shares(rng, [x[1] for x in kc_rec_specs], n_worlds, concentration=32.0)
    kc_rec_cnt_sh = _dirichlet_shares(rng, [x[2] for x in kc_rec_specs], n_worlds, concentration=34.0)

    # Conserved LA receiving allocation from Sinkhorn double-WR vacuum post-shares
    la_rec_order = [
        "konata mumpfield",
        "tyler higbee",
        "tutu atwell",
        "kyren williams",
        "colby parkinson",
        "blake corum",
        "xavier smith",
        "cj daniels",
        "max klare",
    ]
    la_base_w = [la_share_map.get(nm, 0.02) for nm in la_rec_order]
    la_rec_yds_sh = _dirichlet_shares(rng, la_base_w, n_worlds, concentration=22.0)
    # Use realistic catch-rate adjustments (Higbee 6/14 = 43% in W8-12 -> 0.90; Parkinson/RBs -> 1.12)
    la_cnt_w = [
        la_base_w[i]
        * (
            1.12
            if nm in ("kyren williams", "blake corum", "colby parkinson")
            else (0.90 if nm == "tyler higbee" else 0.96)
        )
        for i, nm in enumerate(la_rec_order)
    ]
    la_rec_cnt_sh = _dirichlet_shares(rng, la_cnt_w, n_worlds, concentration=24.0)

    # Conserved RB rushing allocation (subtract QB scrambles cleanly; >= 0)
    kc_rb_rush_pool = np.maximum(0.0, aw_rush_yds - aw_qb_rush)
    kc_rb_att_pool = np.maximum(2.0, aw_rush_att - 2.5)
    # Kenneth Walker III returns alongside Emmett Johnson (~64/33 split)
    kc_rush_sh = _dirichlet_shares(rng, [0.65, 0.32, 0.03], n_worlds, concentration=24.0)
    kc_att_sh = _dirichlet_shares(rng, [0.64, 0.33, 0.03], n_worlds, concentration=26.0)

    hm_rb_rush_pool = np.maximum(0.0, hm_rush_yds - hm_qb_rush)
    hm_rb_att_pool = np.maximum(2.0, hm_rush_att - 1.5)
    # Anchored to W10 & W12 actual usage: Blake Corum (17 & 32 att) ahead of Kyren Williams (12 & 12 att)
    la_rush_sh = _dirichlet_shares(rng, [0.62, 0.34, 0.04], n_worlds, concentration=24.0)
    la_att_sh = _dirichlet_shares(rng, [0.60, 0.36, 0.04], n_worlds, concentration=26.0)

    # Build unified per-player conserved world vectors dictionary
    pvecs: dict[str, dict[str, np.ndarray]] = {}

    # Quarterbacks
    pvecs["patrick mahomes"] = {
        "team": away,
        "pos": "QB",
        "pass_yds": aw_pass_yds,
        "pass_yds_1q": aw_pass_yds * aw_1q_frac,
        "pass_yds_1h": aw_pass_yds * aw_1h_frac,
        "pass_att": aw_pass_att,
        "pass_comp": aw_pass_comp,
        "pass_tds": aw_pass_tds,
        "ints": aw_ints,
        "rush_yds": aw_qb_rush,
        "pass_rush_yds": aw_pass_yds + aw_qb_rush,
        "longest_pass": np.maximum(14.0, np.asarray(vecs["away_wr1_longest_rec"], dtype=np.float64) * 1.15),
        "fantasy_pts": aw_pass_yds * 0.04 + aw_pass_tds * 4.0 - aw_ints * 1.0 + aw_qb_rush * 0.10 + 3.0 * (aw_pass_yds >= 300.0),
    }
    pvecs["matthew stafford"] = {
        "team": home,
        "pos": "QB",
        "pass_yds": hm_pass_yds,
        "pass_yds_1q": hm_pass_yds * hm_1q_frac,
        "pass_yds_1h": hm_pass_yds * hm_1h_frac,
        "pass_att": hm_pass_att,
        "pass_comp": hm_pass_comp,
        "pass_tds": hm_pass_tds,
        "ints": hm_ints,
        "rush_yds": hm_qb_rush,
        "pass_rush_yds": hm_pass_yds + hm_qb_rush,
        "longest_pass": np.maximum(12.0, np.asarray(vecs["home_wr1_longest_rec"], dtype=np.float64) * 1.12),
        "fantasy_pts": hm_pass_yds * 0.04 + hm_pass_tds * 4.0 - hm_ints * 1.0 + hm_qb_rush * 0.10 + 3.0 * (hm_pass_yds >= 300.0),
    }

    # Skill receivers (conserved team receiving totals)
    kc_td_prob = np.clip(aw_pass_tds / 6.0, 0.0, 0.85)
    for idx, (nm, _, _) in enumerate(kc_rec_specs):
        ry = aw_pass_yds * kc_rec_yds_sh[:, idx]
        rc = aw_pass_comp * kc_rec_cnt_sh[:, idx]
        avg_adot = 11.5 if nm in ("rashee rice", "xavier worthy", "tyquan thornton", "cyrus allen") else 7.8
        # Extreme-value sample for longest reception tied to realized yardage & catches
        lng = np.clip((ry / np.maximum(1.0, rc)) * rng.gamma(2.4, 0.52, size=n_worlds) + min(5.0, avg_adot * 0.25), 0.0, 65.0)
        lng = np.where(rc < 0.5, 0.0, lng)
        entry = pvecs.setdefault(nm, {"team": away, "pos": "WR/TE"})
        entry["rec_yds"] = ry
        entry["rec_yds_1q"] = _simulate_period_hurdle(rng, ry, rc, aw_1q_frac)
        entry["rec_yds_1h"] = _simulate_period_hurdle(rng, ry, rc, aw_1h_frac)
        entry["receptions"] = rc
        entry["longest_rec"] = lng
        td_draw = rng.binomial(1, np.clip(kc_td_prob * kc_rec_cnt_sh[:, idx] * 1.5, 0.0, 0.95))
        entry["rec_tds_est"] = td_draw.astype(np.float64)

    la_td_prob = np.clip(hm_pass_tds / 6.0, 0.0, 0.85)
    for idx, nm in enumerate(la_rec_order):
        ry = hm_pass_yds * la_rec_yds_sh[:, idx]
        rc = hm_pass_comp * la_rec_cnt_sh[:, idx]
        avg_adot = 12.2 if nm in ("konata mumpfield", "tutu atwell", "cj daniels") else 7.0
        lng = np.clip((ry / np.maximum(1.0, rc)) * rng.gamma(2.4, 0.52, size=n_worlds) + min(5.0, avg_adot * 0.25), 0.0, 65.0)
        lng = np.where(rc < 0.5, 0.0, lng)
        entry = pvecs.setdefault(nm, {"team": home, "pos": "WR/TE"})
        entry["rec_yds"] = ry
        entry["rec_yds_1q"] = _simulate_period_hurdle(rng, ry, rc, hm_1q_frac)
        entry["rec_yds_1h"] = _simulate_period_hurdle(rng, ry, rc, hm_1h_frac)
        entry["receptions"] = rc
        entry["longest_rec"] = lng
        td_draw = rng.binomial(1, np.clip(la_td_prob * la_rec_cnt_sh[:, idx] * 1.5, 0.0, 0.95))
        entry["rec_tds_est"] = td_draw.astype(np.float64)

    # Running backs (conserved team rushing + merge receiving)
    for idx, nm in enumerate(("kenneth walker iii", "emmett johnson")):
        ry = kc_rb_rush_pool * kc_rush_sh[:, idx]
        att = kc_rb_att_pool * kc_att_sh[:, idx]
        lng_r = np.clip((ry / np.maximum(1.0, att)) * rng.gamma(2.5, 0.85, size=n_worlds) + 2.5, 0.0, 58.0)
        lng_r = np.where(att < 0.5, 0.0, lng_r)
        entry = pvecs.setdefault(nm, {"team": away, "pos": "RB"})
        entry["pos"] = "RB"
        entry["rush_yds"] = ry
        entry["rush_yds_1q"] = _simulate_period_hurdle(rng, ry, att, aw_1q_frac)
        entry["rush_yds_1h"] = _simulate_period_hurdle(rng, ry, att, aw_1h_frac)
        entry["rush_att"] = att
        entry["longest_rush"] = lng_r
        rec_y = entry.get("rec_yds", np.zeros(n_worlds))
        rec_c = entry.get("rec_c", entry.get("receptions", np.zeros(n_worlds)))
        entry["rush_rec_yds"] = ry + rec_y
        rb_td = rng.binomial(1, np.clip(aw_tds_est * (0.34 if idx == 0 else 0.16) / np.maximum(1.0, aw_tds_est + 1.0), 0.0, 0.85)).astype(np.float64)
        entry["fantasy_pts"] = (ry + rec_y) * 0.10 + rec_c * 1.0 + (rb_td + entry.get("rec_tds_est", 0.0)) * 6.0 + 3.0 * (ry >= 100.0)

    for idx, nm in enumerate(("blake corum", "kyren williams")):
        ry = hm_rb_rush_pool * la_rush_sh[:, idx]
        att = hm_rb_att_pool * la_att_sh[:, idx]
        lng_r = np.clip((ry / np.maximum(1.0, att)) * rng.gamma(2.5, 0.85, size=n_worlds) + 2.5, 0.0, 58.0)
        lng_r = np.where(att < 0.5, 0.0, lng_r)
        entry = pvecs.setdefault(nm, {"team": home, "pos": "RB"})
        entry["pos"] = "RB"
        entry["rush_yds"] = ry
        entry["rush_yds_1q"] = _simulate_period_hurdle(rng, ry, att, hm_1q_frac)
        entry["rush_yds_1h"] = _simulate_period_hurdle(rng, ry, att, hm_1h_frac)
        entry["rush_att"] = att
        entry["longest_rush"] = lng_r
        rec_y = entry.get("rec_yds", np.zeros(n_worlds))
        rec_c = entry.get("receptions", np.zeros(n_worlds))
        entry["rush_rec_yds"] = ry + rec_y
        rb_td = rng.binomial(1, np.clip(hm_tds_est * (0.30 if idx == 0 else 0.28) / np.maximum(1.0, hm_tds_est + 1.0), 0.0, 0.85)).astype(np.float64)
        entry["fantasy_pts"] = (ry + rec_y) * 0.10 + rec_c * 1.0 + (rb_td + entry.get("rec_tds_est", 0.0)) * 6.0 + 3.0 * (ry >= 100.0)

    # Complete fantasy_pts for non-RB KC & LA pass-catchers & total TD estimates
    for nm, entry in pvecs.items():
        if "fantasy_pts" not in entry and "rec_yds" in entry:
            ry = entry["rec_yds"]
            rc = entry["receptions"]
            entry["fantasy_pts"] = ry * 0.10 + rc * 1.0 + entry.get("rec_tds_est", 0.0) * 6.0 + 3.0 * (ry >= 100.0)
        entry["tot_tds_est"] = entry.get("rec_tds_est", np.zeros(n_worlds)) + (
            np.clip(entry.get("rush_att", np.zeros(n_worlds)) * 0.03, 0.0, 0.65) if entry.get("pos") == "RB" else 0.0
        )

    # Fix QB longest_pass: true maximum over ALL team receivers' longest completions (eliminates 14.9y bug)
    kc_longest_list = [pvecs[nm]["longest_rec"] for nm, _, _ in kc_rec_specs if nm in pvecs]
    la_longest_list = [pvecs[nm]["longest_rec"] for nm in la_rec_order if nm in pvecs]
    if kc_longest_list:
        pvecs["patrick mahomes"]["longest_pass"] = np.clip(np.maximum.reduce(kc_longest_list), 14.0, 75.0)
    if la_longest_list:
        pvecs["matthew stafford"]["longest_pass"] = np.clip(np.maximum.reduce(la_longest_list), 14.0, 75.0)

    # Kickers (KC starting elevated Justin Tucker vs LA Brandon McManus) & derived special teams vectors
    aw_pat = rng.binomial(aw_tds_est.astype(int), 0.97).astype(np.float64)
    hm_pat = rng.binomial(hm_tds_est.astype(int), 0.97).astype(np.float64)
    pvecs["justin tucker"] = {"team": away, "pos": "K", "fgm": aw_fg, "pat": aw_pat, "kicking_pts": aw_fg * 3.0 + aw_pat}
    pvecs["brandon mcmanus"] = {"team": home, "pos": "K", "fgm": hm_fg, "pat": hm_pat, "kicking_pts": hm_fg * 3.0 + hm_pat}
    tot_fg = aw_fg + hm_fg
    fg_1h_count = rng.binomial(tot_fg.astype(int), 0.48).astype(np.float64)
    fg_2h_count = np.maximum(0.0, tot_fg - fg_1h_count)
    # Sample per-kick distances (37y mu, 9.5y std inside indoor dome) for longest/shortest/total FG yards
    fg_max_k = int(min(8, np.max(tot_fg)))
    fg_dists = np.clip(rng.normal(38.0, 9.5, size=(n_worlds, max(1, fg_max_k))), 19.0, 62.0)
    fg_mask = np.arange(max(1, fg_max_k))[None, :] < tot_fg[:, None]
    longest_fg_vec = np.where(tot_fg >= 1, np.max(np.where(fg_mask, fg_dists, 0.0), axis=1), 0.0)
    shortest_fg_vec = np.where(tot_fg >= 1, np.min(np.where(fg_mask, fg_dists, 99.0), axis=1), 0.0)
    total_fg_yds_vec = np.sum(np.where(fg_mask, fg_dists, 0.0), axis=1)
    punts_vec = np.maximum(1.0, rng.poisson(np.maximum(3.5, 9.8 - 0.55 * tot_tds - 0.35 * tot_fg)).astype(np.float64))
    turnovers_vec = aw_ints + hm_ints + rng.binomial(2, 0.34, size=n_worlds).astype(np.float64)

    # Defense / IDP sacks & tackles tied directly to realized sacks & opponent plays in each world
    kc_opp_plays = hm_rush_att + hm_pass_comp + 0.25 * hm_sacks_allowed
    la_opp_plays = aw_rush_att + aw_pass_comp + 0.25 * aw_sacks_allowed
    idp_specs = [
        # (name, team, team_plays_vec, exp_solo, exp_ast, exp_sacks_base, team_sacks_allowed_opp_vec)
        ("nick bolton", away, kc_opp_plays, 5.4, 4.2, 0.09, hm_sacks_allowed),
        ("drue tranquill", away, kc_opp_plays, 4.6, 3.6, 0.04, hm_sacks_allowed),
        ("chamarri conner", away, kc_opp_plays, 2.2, 3.0, 0.02, hm_sacks_allowed),
        ("alohi gilman", away, kc_opp_plays, 2.5, 1.5, 0.00, hm_sacks_allowed),
        ("nohl williams", away, kc_opp_plays, 2.3, 1.5, 0.00, hm_sacks_allowed),
        ("chris jones", away, kc_opp_plays, 1.5, 0.9, 0.42, hm_sacks_allowed),
        ("george karlaftis", away, kc_opp_plays, 2.2, 1.3, 0.65, hm_sacks_allowed),
        ("myles garrett", home, la_opp_plays, 1.6, 0.7, 0.92, aw_sacks_allowed),
        ("byron young", home, la_opp_plays, 2.2, 1.6, 0.58, aw_sacks_allowed),
        ("nate landman", home, la_opp_plays, 4.2, 2.9, 0.05, aw_sacks_allowed),
        ("omar speights", home, la_opp_plays, 2.7, 1.8, 0.18, aw_sacks_allowed),
        ("quentin lake", home, la_opp_plays, 3.8, 2.5, 0.04, aw_sacks_allowed),
        ("trent mcduffie", home, la_opp_plays, 2.6, 1.5, 0.02, aw_sacks_allowed),
        ("mansoor delane", home, la_opp_plays, 2.5, 1.5, 0.00, aw_sacks_allowed),
        ("kamren curl", home, la_opp_plays, 2.9, 1.6, 0.00, aw_sacks_allowed),
        ("kamren kinchens", home, la_opp_plays, 2.8, 1.8, 0.05, aw_sacks_allowed),
    ]
    mean_kc_plays = max(30.0, float(np.mean(kc_opp_plays)))
    mean_la_plays = max(30.0, float(np.mean(la_opp_plays)))
    mean_aw_sacks = max(1.0, float(np.mean(aw_sacks_allowed)))
    mean_hm_sacks = max(1.0, float(np.mean(hm_sacks_allowed)))
    for nm, tm, pl_vec, e_solo, e_ast, e_sck, opp_sck_vec in idp_specs:
        base_pl = mean_kc_plays if tm == away else mean_la_plays
        base_sk = mean_hm_sacks if tm == away else mean_aw_sacks
        lam_solo = np.maximum(0.1, e_solo * (pl_vec / base_pl))
        lam_ast = np.maximum(0.1, e_ast * (pl_vec / base_pl))
        solo_v = rng.poisson(lam_solo).astype(np.float64)
        ast_v = rng.poisson(lam_ast).astype(np.float64)
        # Sacks: each sack event has probability share of player; include rare half-sack 0.5 outcomes
        full_sck = rng.poisson(np.maximum(0.02, e_sck * 0.85 * (opp_sck_vec / base_sk))).astype(np.float64)
        half_sck = 0.5 * rng.binomial(1, np.clip(e_sck * 0.30 * (opp_sck_vec / base_sk), 0.0, 0.5)).astype(np.float64)
        pvecs[nm] = {
            "team": tm,
            "pos": "IDP",
            "solo_tkl": solo_v,
            "ast_tkl": ast_v,
            "tot_tkl": solo_v + ast_v,
            "sacks": full_sck + half_sck,
        }

    # --- Market Matching Helpers ---
    def _lookup_stat_vector(mkt: dict[str, Any]) -> tuple[np.ndarray, np.ndarray | None, str, str] | None:
        """Map live DK two-sided market to `(vec_or_diff, alt_score_vec, stat_family, player_key)`.

        Returns `(primary_vec, None, family, pkey)` when thresholding against `mkt['line']`,
        OR `(win_indicator_vec, None, family, '')` when already binary indicator (0/1).
        """
        mname = mkt["market_name"]
        cat = mkt["category_name"]
        p_raw = mkt.get("player_name") or ""
        pkey = _normalize_player_name(p_raw)

        # 1. Core Game / Half / Quarter Lines
        if mname == "Moneyline":
            return (aw_score - hm_score > 0.0).astype(np.float64) + 0.5 * (aw_score == hm_score), None, "game_ml", ""
        if mname == "Spread":
            return (aw_score + float(mkt.get("side_a_points") or -1.5) - hm_score), None, "game_spread", ""
        if mname == "Total":
            return tot_pts, None, "game_total", ""
        if mname == "Moneyline 1st Half":
            return (aw_1h > hm_1h).astype(np.float64) + 0.5 * (aw_1h == hm_1h), None, "1h_ml", ""
        if mname == "Spread 1st Half":
            sp = float(mkt.get("side_a_points") or -0.5)
            return (aw_1h + sp - hm_1h), None, "1h_spread", ""
        if mname == "Total 1st Half":
            return tot_1h, None, "1h_total", ""
        if mname == "Moneyline 2nd Half":
            return (aw_2h > hm_2h).astype(np.float64) + 0.5 * (aw_2h == hm_2h), None, "2h_ml", ""
        if mname == "Spread 2nd Half":
            sp = float(mkt.get("side_a_points") or -1.5)
            return (aw_2h + sp - hm_2h), None, "2h_spread", ""
        if mname == "Total 2nd Half":
            return tot_2h, None, "2h_total", ""
        if mname == "Total Touchdowns - 1st Half":
            return tds_1h_vec, None, "1h_tds", ""
        if mname == "Total Touchdowns - 2nd Half":
            return tds_2h_vec, None, "2h_tds", ""
        if mname == "KC Chiefs: Team Total Points - 1st Half":
            return aw_1h, None, "1h_team_total", ""
        if mname == "LA Rams: Team Total Points - 1st Half":
            return hm_1h, None, "1h_team_total", ""
        if mname == "KC Chiefs: Team Total Points - 2nd Half":
            return aw_2h, None, "2h_team_total", ""
        if mname == "LA Rams: Team Total Points - 2nd Half":
            return hm_2h, None, "2h_team_total", ""
        if mname == "KC Chiefs to Score in Both Halves":
            return ((aw_1h > 0) & (aw_2h > 0)).astype(np.float64), None, "game_prop", ""
        if mname == "LA Rams to Score in Both Halves":
            return ((hm_1h > 0) & (hm_2h > 0)).astype(np.float64), None, "game_prop", ""
        if mname == "KC Chiefs to Win Both Halves":
            return ((aw_1h > hm_1h) & (aw_2h > hm_2h)).astype(np.float64), None, "game_prop", ""
        if mname == "LA Rams to Win Both Halves":
            return ((hm_1h > aw_1h) & (hm_2h > aw_2h)).astype(np.float64), None, "game_prop", ""
        if mname == "Each Team to Score 1+ Touchdown in Each Half":
            return ((aw_1h >= 7) & (hm_1h >= 7) & (aw_2h >= 7) & (hm_2h >= 7)).astype(np.float64), None, "game_prop", ""
        if mname == "Total Points Odd/Even - 1st Half":
            return (np.round(tot_1h).astype(int) % 2 == 1).astype(np.float64), None, "game_prop", ""
        if mname == "Total Points Odd/Even - 2nd Half":
            return (np.round(tot_2h).astype(int) % 2 == 1).astype(np.float64), None, "game_prop", ""

        q_vecs = {
            "1st Quarter": (aw_1q, hm_1q),
            "2nd Quarter": (aw_2q, hm_2q),
            "3rd Quarter": (aw_3q, hm_3q),
            "4th Quarter": (aw_4q, hm_4q),
        }
        for q_lbl, (aq_v, hq_v) in q_vecs.items():
            if mname == f"Moneyline {q_lbl}":
                return (aq_v > hq_v).astype(np.float64) + 0.5 * (aq_v == hq_v), None, "1q_ml", ""
            if mname == f"Spread {q_lbl}":
                sp = float(mkt.get("side_a_points") or 0.0)
                return (aq_v + sp - hq_v), None, "1q_spread", ""
            if mname == f"Total {q_lbl}":
                return aq_v + hq_v, None, "1q_total", ""
            if mname == f"KC Chiefs: Team Total Points - {q_lbl}":
                return aq_v, None, "1q_team_total", ""
            if mname == f"LA Rams: Team Total Points - {q_lbl}":
                return hq_v, None, "1q_team_total", ""
            if mname == f"Both Teams to Score - {q_lbl}":
                return ((aq_v > 0) & (hq_v > 0)).astype(np.float64), None, "game_prop", ""
            if mname == f"KC Chiefs Win With Shutout - {q_lbl}":
                return ((aq_v > 0) & (hq_v == 0)).astype(np.float64), None, "game_prop", ""
            if mname == f"LA Rams Win With Shutout - {q_lbl}":
                return ((hq_v > 0) & (aq_v == 0)).astype(np.float64), None, "game_prop", ""

        if mname == "Any Quarter to End Scoreless":
            any_zero = ((aw_1q + hm_1q) == 0) | ((aw_2q + hm_2q) == 0) | ((aw_3q + hm_3q) == 0) | ((aw_4q + hm_4q) == 0)
            return any_zero.astype(np.float64), None, "game_prop", ""
        if mname == "Both Teams to Score in Every Quarter":
            all_b = (aw_1q > 0) & (hm_1q > 0) & (aw_2q > 0) & (hm_2q > 0) & (aw_3q > 0) & (hm_3q > 0) & (aw_4q > 0) & (hm_4q > 0)
            return all_b.astype(np.float64), None, "game_prop", ""
        if mname == "KC Chiefs to Score in Every Quarter":
            return ((aw_1q > 0) & (aw_2q > 0) & (aw_3q > 0) & (aw_4q > 0)).astype(np.float64), None, "game_prop", ""
        if mname == "LA Rams to Score in Every Quarter":
            return ((hm_1q > 0) & (hm_2q > 0) & (hm_3q > 0) & (hm_4q > 0)).astype(np.float64), None, "game_prop", ""
        if mname == "KC Chiefs: Team Total Points":
            return aw_score, None, "team_total", ""
        if mname == "LA Rams: Team Total Points":
            return hm_score, None, "team_total", ""
        if mname == "KC Chiefs: Team Total Touchdowns":
            return aw_tds_est, None, "team_tds", ""
        if mname == "LA Rams: Team Total Touchdowns":
            return hm_tds_est, None, "team_tds", ""
        if mname == "Total Touchdowns":
            return tot_tds, None, "game_tds", ""
        if mname == "Total Turnovers":
            return turnovers_vec, None, "team_prop_tov", ""
        if mname == "Total Field Goals Made":
            return tot_fg, None, "game_fgs", ""
        if mname == "Total Field Goals - 1st Half":
            return fg_1h_count, None, "kicking", ""
        if mname == "Total Field Goals - 2nd Half":
            return fg_2h_count, None, "kicking", ""
        if mname == "Longest Field Goal Made Yards":
            return longest_fg_vec, None, "kicking_yds", ""
        if mname == "Shortest Field Goal Made Yards":
            return shortest_fg_vec, None, "kicking_yds", ""
        if mname == "Total Field Goal Yards":
            return total_fg_yds_vec, None, "kicking_yds", ""
        if mname == "Total Punts":
            return punts_vec, None, "special_punts", ""
        if mname == "Will Both Teams Make 33 Yard or Longer Field Goal?":
            # Each FG attempt inside dome has ~0.68 conditional probability of >= 33 yds
            p_aw_33 = np.where(aw_fg >= 1, 1.0 - (0.32 ** np.maximum(1.0, aw_fg)), 0.0)
            p_hm_33 = np.where(hm_fg >= 1, 1.0 - (0.32 ** np.maximum(1.0, hm_fg)), 0.0)
            return rng.binomial(1, np.clip(p_aw_33 * p_hm_33, 0.0, 1.0)).astype(np.float64), None, "game_prop", ""
        if mname == "Each Team to Score 1+ Touchdown in the 1st Half and 1+ Field Goal in the 1st Half":
            return ((aw_1h >= 10) & (hm_1h >= 10)).astype(np.float64), None, "game_prop", ""
        if mname.startswith("Both Teams to Score ") and mname.endswith("+ Points"):
            pts_req = float(re.search(r"Score (\d+)\+", mname).group(1))
            return ((aw_score >= pts_req) & (hm_score >= pts_req)).astype(np.float64), None, "game_prop", ""
        if mname.startswith("Any Team to Score ") and mname.endswith("+ Points"):
            pts_req = float(re.search(r"Score (\d+)\+", mname).group(1))
            return ((aw_score >= pts_req) | (hm_score >= pts_req)).astype(np.float64), None, "game_prop", ""
        if mname == "Each Team to Score 1+ Touchdown and 1+ Field Goal":
            return ((aw_tds_est >= 1) & (hm_tds_est >= 1) & (aw_fg >= 1) & (hm_fg >= 1)).astype(np.float64), None, "game_prop", ""
        if mname == "Total Points Odd/Even":
            return (np.round(tot_pts).astype(int) % 2 == 1).astype(np.float64), None, "game_prop", ""
        if mname == "Overtime":
            p_ot = np.clip((aw_score == hm_score).astype(np.float64) * 0.55 + 0.04, 0.01, 0.70)
            return rng.binomial(1, p_ot).astype(np.float64), None, "game_prop", ""
        if mname == "1st to Score":
            aw_1st_prob = np.clip(0.50 + 0.25 * np.tanh((aw_1q - hm_1q) / 7.0), 0.15, 0.85)
            return rng.binomial(1, aw_1st_prob).astype(np.float64), None, "game_prop", ""
        if mname == "1st Team to Get a 1st Down":
            return rng.binomial(1, np.full(n_worlds, 0.515, dtype=np.float64)).astype(np.float64), None, "game_prop", ""
        if cat == "TD Scorers" and "Either Player to Score 1st TD" in mname:
            # Estimate combined 1st-TD share from per-world conserved TD probabilities
            pair_str = mname.split(" - ", 1)[0]
            parts = [p.strip() for p in pair_str.split(" or ")]
            if len(parts) == 2:
                pa = _normalize_player_name(parts[0])
                pb = _normalize_player_name(parts[1])
                all_td_sum = np.maximum(
                    1.0,
                    sum(float(np.mean(pv_i.get("tot_tds_est", 0.0))) for pv_i in pvecs.values() if "tot_tds_est" in pv_i),
                )
                va_td = pvecs.get(pa, {}).get("tot_tds_est", np.zeros(n_worlds))
                vb_td = pvecs.get(pb, {}).get("tot_tds_est", np.zeros(n_worlds))
                first_td_yes = np.clip((va_td + vb_td) / all_td_sum, 0.01, 0.65)
                return rng.binomial(1, first_td_yes).astype(np.float64), None, "game_prop", f"{pa}|{pb}"
        if cat == "1st Drive" and mname == "1st Drive - Field Goal Made":
            p_fg_1d = np.clip(0.11 + 0.012 * (aw_fg + hm_fg), 0.05, 0.28)
            return rng.binomial(1, p_fg_1d).astype(np.float64), None, "game_prop", ""
        if cat == "1st Drive" and mname.endswith("Drive Result Grouped"):
            tm_is_kc = "KC Chiefs" in mname
            tm_sc = aw_score if tm_is_kc else hm_score
            p_score_d = np.clip(0.26 + 0.008 * tm_sc, 0.18, 0.58)
            return rng.binomial(1, p_score_d).astype(np.float64), None, "game_prop", ""
        if cat == "1st Drive" and "Achieve a 1st Down" in mname:
            tm_is_kc = "KC Chiefs" in mname
            tm_off = aw_pass_yds + aw_rush_yds if tm_is_kc else hm_pass_yds + hm_rush_yds
            p_fd = np.clip(0.60 + 0.0004 * tm_off, 0.50, 0.86)
            return rng.binomial(1, p_fd).astype(np.float64), None, "game_prop", ""

        # 2. H2H Player Props
        if cat == "H2H Player Props" and (" & " in mname or " v " in mname):
            sep_tok = " & " if " & " in mname else " v "
            lhs, rest = mname.split(sep_tok, 1)
            rhs = rest.split(" - ", 1)[0].strip()
            pk_a = _normalize_player_name(lhs)
            pk_b = _normalize_player_name(rhs)
            if pk_a in pvecs and pk_b in pvecs:
                skey = None
                if "Passing Yards" in mname:
                    skey = "pass_yds"
                elif "Rushing Yards" in mname:
                    skey = "rush_yds"
                elif "Receiving Yards" in mname:
                    skey = "rec_yds"
                elif "Receptions" in mname:
                    skey = "receptions"
                if skey and skey in pvecs[pk_a] and skey in pvecs[pk_b]:
                    va, vb = pvecs[pk_a][skey], pvecs[pk_b][skey]
                    if "Total" in mname and mkt["line"] is not None:
                        return va + vb, None, "h2h_total", f"{pk_a}+{pk_b}"
                    if "Moneyline" in mname:
                        sa_nm = _normalize_player_name(mkt["side_a_label"])
                        v_first = pvecs[sa_nm][skey] if sa_nm in pvecs else va
                        v_other = vb if sa_nm == pk_a else va
                        return (v_first > v_other).astype(np.float64) + 0.5 * (v_first == v_other), None, "h2h_ml", sa_nm
                    if "Spread" in mname and mkt.get("side_a_points") is not None:
                        sa_nm = _normalize_player_name(mkt["side_a_label"])
                        v_first = pvecs[sa_nm][skey] if sa_nm in pvecs else va
                        v_other = vb if sa_nm == pk_a else va
                        return (v_first + float(mkt["side_a_points"]) - v_other), None, "h2h_spread", sa_nm

        # 3. Single-Player Props (Full Game, 1H, 1Q, Longest, Fantasy, Kicking, IDP)
        if pkey not in pvecs or mkt["line"] is None:
            return None
        pv = pvecs[pkey]
        stat_map = [
            ("Passing + Rushing Yards O/U", "pass_rush_yds", "pass_rush"),
            ("Passing Yards O/U - 1st Half", "pass_yds_1h", "1h_pass"),
            ("Passing Yards O/U - 1st Quarter", "pass_yds_1q", "1q_pass"),
            ("Passing Yards O/U", "pass_yds", "pass_yds"),
            ("Passing Touchdowns O/U", "pass_tds", "pass_tds"),
            ("Passing Attempts O/U", "pass_att", "pass_att"),
            ("Passing Completions O/U", "pass_comp", "pass_comp"),
            ("Interceptions Thrown O/U", "ints", "ints"),
            ("Longest Passing Completion O/U", "longest_pass", "longest_pass"),
            ("Rushing + Receiving Yards O/U", "rush_rec_yds", "rush_rec"),
            ("Rushing Yards O/U - 1st Half", "rush_yds_1h", "1h_rush"),
            ("Rushing Yards O/U - 1st Quarter", "rush_yds_1q", "1q_rush"),
            ("Rushing Yards O/U", "rush_yds", "rush_yds"),
            ("Rushing Attempts O/U", "rush_att", "rush_att"),
            ("Longest Rush O/U", "longest_rush", "longest_rush"),
            ("Receiving Yards O/U - 1st Half", "rec_yds_1h", "1h_rec"),
            ("Receiving Yards O/U - 1st Quarter", "rec_yds_1q", "1q_rec"),
            ("Receiving Yards O/U", "rec_yds", "rec_yds"),
            ("Receptions O/U", "receptions", "receptions"),
            ("Longest Reception O/U", "longest_rec", "longest_rec"),
            ("Fantasy Points O/U", "fantasy_pts", "fantasy_pts"),
            ("Field Goals Made O/U", "fgm", "kicking"),
            ("Extra Points Made O/U", "pat", "kicking"),
            ("Kicking Points O/U", "kicking_pts", "kicking"),
            ("Total Sacks O/U", "sacks", "idp_sacks"),
            ("Tackles + Assists O/U", "tot_tkl", "idp_tackles"),
            ("Tackles O/U", "solo_tkl", "idp_tackles"),
            ("Assists O/U", "ast_tkl", "idp_tackles"),
        ]
        for suffix, vec_key, fam in stat_map:
            if mname.endswith(suffix) and vec_key in pv:
                return pv[vec_key], None, fam, pkey
        return None

    # Pre-fit fast D-vine player models cache
    dvine_cache: dict[str, dict[str, Any]] = {}
    high_var_cats = {"Quarters", "Defensive Props", "Special Teams Props", "Kicking Props", "Game Props", "1st Drive", "1st of Game"}
    evaluated: list[dict[str, Any]] = []
    play_records_for_kelly: list[tuple[dict[str, Any], np.ndarray]] = []

    for mkt in dk_board.get("two_sided_markets") or []:
        mapped = _lookup_stat_vector(mkt)
        if mapped is None:
            continue
        vec, _, fam, pkey = mapped
        cat = mkt["category_name"]
        o_a = int(mkt["side_a_odds"])
        o_b = int(mkt["side_b_odds"])
        fair_a, fair_b = shin_devig_pair(o_a, o_b)
        pwr_a, pwr_b = power_devig(o_a, o_b)
        overround_z = round((1.0 / _american_to_decimal(o_a)) + (1.0 / _american_to_decimal(o_b)) - 1.0, 5)

        # Threshold vs binary event probability
        line = mkt["line"]
        if fam in ("game_ml", "1h_ml", "2h_ml", "1q_ml", "game_prop", "h2h_ml"):
            p_a_raw = float(np.clip(np.sum(ew * vec), 0.001, 0.999))
            p_b_raw = 1.0 - p_a_raw
            win_a = vec >= 0.999
            push_mask = np.isclose(vec, 0.5)
        elif fam in ("game_spread", "1h_spread", "2h_spread", "1q_spread", "h2h_spread"):
            p_a_raw = float(np.clip(np.sum(ew[vec > 0.0]) + 0.5 * np.sum(ew[vec == 0.0]), 0.001, 0.999))
            p_b_raw = 1.0 - p_a_raw
            win_a = vec > 0.0
            push_mask = vec == 0.0
        else:
            thr = float(line)
            p_a_raw = _prob_ge_or_gt(vec, ew, thr, strict_gt=True)
            p_b_raw = 1.0 - p_a_raw
            win_a = vec > thr
            push_mask = vec == thr

        # Hierarchical empirical-Bayes shrinkage toward market fair price + +-0.18 clamp
        alpha_model = 0.78 if cat in ("Game Lines", "Halves", "Quarters", "Team Props") else 0.58
        p_a_clamped = float(np.clip(alpha_model * p_a_raw + (1.0 - alpha_model) * fair_a, max(0.01, fair_a - 0.18), min(0.99, fair_a + 0.18)))
        p_b_clamped = float(np.clip(alpha_model * p_b_raw + (1.0 - alpha_model) * fair_b, max(0.01, fair_b - 0.18), min(0.99, fair_b + 0.18)))

        # Evaluate preferred side
        ev_a = p_a_clamped * _american_to_decimal(o_a) - 1.0
        ev_b = p_b_clamped * _american_to_decimal(o_b) - 1.0
        if ev_a >= ev_b:
            best_side = mkt["side_a_label"]
            best_side_pts = mkt.get("side_a_points")
            best_odds = o_a
            best_opp_odds = o_b
            best_p_raw = p_a_raw
            best_p_clamped = p_a_clamped
            best_fair = fair_a
            best_pwr_fair = pwr_a
            best_ev = ev_a
            side_win = win_a
        else:
            best_side = mkt["side_b_label"]
            best_side_pts = mkt.get("side_b_points")
            best_odds = o_b
            best_opp_odds = o_a
            best_p_raw = p_b_raw
            best_p_clamped = p_b_clamped
            best_fair = fair_b
            best_pwr_fair = pwr_b
            best_ev = ev_b
            side_win = (~win_a) & (~push_mask)

        edge_clamped = round(best_p_clamped - best_fair, 4)
        edge_raw = round(best_p_raw - best_fair, 4)
        min_edge = 0.045 if cat in high_var_cats else 0.035

        # Composite Prop Rating using real Week 1-12 stats when applicable
        comp_score = None
        if pkey and pkey in logs and line is not None:
            lrec = logs[pkey]
            log_col_map = {
                "pass_yds": "pass_yds",
                "rush_yds": "rush_yds",
                "rec_yds": "rec_yds",
                "receptions": "rec",
                "pass_att": "pass_att",
                "pass_comp": "pass_comp",
                "rush_att": "carries",
                "fantasy_pts": "fantasy_pts",
                "idp_tackles": "tot_tkl",
                "idp_sacks": "sacks",
            }
            col_k = log_col_map.get(fam)
            if col_k and lrec.get(col_k):
                hist = [float(v) for v in lrec[col_k]]
                l5 = hist[-5:] if len(hist) >= 5 else hist
                s_avg = float(np.mean(hist))
                l5_avg = float(np.mean(l5))
                if best_side.lower().startswith("under"):
                    s_hit = 100.0 * sum(1 for v in hist if v < float(line)) / len(hist)
                    l5_hit = 100.0 * sum(1 for v in l5 if v < float(line)) / len(l5)
                    c_side = "under"
                else:
                    s_hit = 100.0 * sum(1 for v in hist if v > float(line)) / len(hist)
                    l5_hit = 100.0 * sum(1 for v in l5 if v > float(line)) / len(l5)
                    c_side = "over"
                mrank = kc_def_rank_vs_pos if pvecs[pkey]["team"] == home else la_def_rank_vs_pos
                comp_score = compute_composite_prop_rating(
                    game_total=43.5,
                    matchup_rank=mrank,
                    l5_hit_pct=l5_hit,
                    season_hit_pct=s_hit,
                    season_avg=s_avg,
                    l5_avg=l5_avg,
                    line=float(line),
                    side=c_side,
                )["composite_rating"]

        # Non-parametric world distribution summary + conditional D-vine fit for continuous player props
        proj_mean = round(float(np.sum(ew * vec)), 2)
        proj_q10 = round(_weighted_quantile_1d(vec, ew, 0.10), 1)
        proj_q50 = round(_weighted_quantile_1d(vec, ew, 0.50), 1)
        proj_q90 = round(_weighted_quantile_1d(vec, ew, 0.90), 1)

        dvine_band = None
        if pkey and fam in ("pass_yds", "rush_yds", "rec_yds", "receptions", "rush_rec", "pass_rush") and pkey in pvecs:
            dkey = f"{pkey}:{fam}"
            if dkey not in dvine_cache:
                tm_code = pvecs[pkey]["team"]
                tm_sc = aw_score if tm_code == away else hm_score
                opp_sc = hm_score if tm_code == away else aw_score
                X_sub = np.column_stack([tm_sc[:1500], opp_sc[:1500], tot_pts[:1500]])
                dv = DVinePropDistributionModel().fit(X_sub, vec[:1500])
                x_eval = [float(np.sum(ew * tm_sc)), float(np.sum(ew * opp_sc)), float(np.sum(ew * tot_pts))]
                dvine_cache[dkey] = dv.predict_conditional_quantiles(x_eval, line=float(line or proj_q50), n_draws=600)
            dvine_band = dvine_cache[dkey]

        passed_gate = bool(
            edge_clamped >= min_edge
            and best_ev > 0.0
            and edge_raw > 0.0
        )
        conf_100 = f"{int(round(float(np.clip(best_p_clamped * 100.0, 1, 99))))}/100"

        dec_o = _american_to_decimal(best_odds)
        payoff_col = np.where(side_win, dec_o - 1.0, np.where(push_mask, 0.0, -1.0)).astype(np.float64)

        if "Spread" in mkt["market_name"] and best_side_pts is not None:
            pick_label = f"{best_side} {float(best_side_pts):+.1f}"
        elif line is None:
            pick_label = best_side
        else:
            pick_label = f"{best_side} {line}"

        rec_out = {
            "category": cat,
            "market": mkt["market_name"],
            "player": mkt["player_name"] or ("KC/LA" if cat in ("Game Lines", "Halves", "Quarters", "Game Props") else ""),
            "pick": pick_label,
            "line": line,
            "odds": best_odds,
            "opp_odds": best_opp_odds,
            "proj_mean": proj_mean,
            "floor_q10": proj_q10,
            "median_q50": proj_q50,
            "ceil_q90": proj_q90,
            "model_p_raw": round(best_p_raw, 4),
            "model_p": round(best_p_clamped, 4),
            "fair_p_shin": round(best_fair, 4),
            "fair_p_power": round(best_pwr_fair, 4),
            "shin_z": overround_z,
            "edge": edge_clamped,
            "raw_edge": edge_raw,
            "ev_pct": round(best_ev * 100.0, 2),
            "confidence_100": conf_100,
            "composite_rating": comp_score,
            "dvine_band": dvine_band,
            "decision": "PLAY" if passed_gate else "PASS",
            "reason": "CLEARED_360_CLASS_B_GATE" if passed_gate else f"BELOW_GATE ({edge_clamped:+.4f} < {min_edge:.3f})",
        }
        evaluated.append(rec_out)
        if passed_gate:
            play_records_for_kelly.append((rec_out, payoff_col))

    # Rank PLAYs cleanly by clamped EV & keep top diverse core (cap 14 legs so portfolio stays realistic & concentrated)
    plays = [r for r in evaluated if r["decision"] == "PLAY"]
    plays.sort(key=lambda r: (r["ev_pct"], r["edge"]), reverse=True)

    # Build diversified liquid core portfolio (main lines, halves, full-game props, K/IDP; no 1Q/1H micro-props or +400 longshots)
    def _is_liquid_core(r: dict[str, Any]) -> bool:
        m = str(r["market"])
        if any(tok in m for tok in ("1st Quarter", "1st Half", "Longest ")):
            return False
        return int(r["odds"]) <= 350

    bucket_caps = [
        ("Game Lines", 3),
        ("Halves", 1),
        ("Team Props", 1),
        ("Passing Props", 2),
        ("Rushing Props", 2),
        ("Receiving Props", 3),
        ("Special Teams Props", 1),
        ("Defensive Props", 1),
    ]
    ranked_play_pairs = sorted(play_records_for_kelly, key=lambda x: (x[0]["ev_pct"], x[0]["edge"]), reverse=True)
    selected_ids: set[int] = set()
    kelly_candidates: list[tuple[dict[str, Any], np.ndarray]] = []
    for b_cat, b_cap in bucket_caps:
        taken = 0
        for idx_p, (r_item, p_col) in enumerate(ranked_play_pairs):
            if idx_p in selected_ids or r_item["category"] != b_cat or not _is_liquid_core(r_item):
                continue
            selected_ids.add(idx_p)
            kelly_candidates.append((r_item, p_col))
            taken += 1
            if taken >= b_cap:
                break
    if len(kelly_candidates) < 2:
        kelly_candidates = ranked_play_pairs[:12]
    if kelly_candidates:
        R_mat = np.column_stack([col for _, col in kelly_candidates])
        k_labels = [f"{r['market']} :: {r['pick']} ({r['odds']:+d})" for r, _ in kelly_candidates]
        portfolio_kelly = optimize_correlated_portfolio_kelly(
            R_mat,
            ew,
            kelly_fraction=0.25,
            max_single_bet=0.015,
            max_total_game_exposure=0.08,
            bet_labels=k_labels,
        )
        for alloc, (r_item, _) in zip(portfolio_kelly["allocations"], kelly_candidates):
            r_item["uncorrelated_units"] = alloc["uncorrelated_units"]
            r_item["recommended_units"] = alloc["correlated_units"]
            r_item["correlation_haircut_pct"] = alloc["correlation_haircut_pct"]
    else:
        portfolio_kelly = optimize_correlated_portfolio_kelly(np.zeros((n_worlds, 0)), ew)

    # Evaluate Correlated SGP Bundles using pyvinecopulib D-vine + 10k world joint probability
    sgp_candidates: list[dict[str, Any]] = []
    sgp_recipes = [
        (
            "Chiefs Control + Kelce Chain-Mover Script",
            [
                ("patrick mahomes", "pass_yds", ">", 246.5, "Mahomes OVER 246.5 Pass Yds"),
                ("travis kelce", "rec_yds", ">", 48.5, "Kelce OVER 48.5 Rec Yds"),
                ("game", "kc_ml", ">", 0.5, "Chiefs ML"),
            ],
        ),
        (
            "Rams Underdog Script + Corum Ground Control + Under",
            [
                ("blake corum", "rush_yds", ">", 70.5, "Blake Corum OVER 70.5 Rush Yds"),
                ("game", "under_43_5", ">", 0.5, "Under 43.5 Total Pts"),
                ("game", "la_plus_1_5", ">", 0.5, "Rams +1.5"),
            ],
        ),
        (
            "Trench Warfare Under Script (Myles Garrett Pressure + Low 1H)",
            [
                ("myles garrett", "sacks", ">", 0.75, "Myles Garrett OVER 0.75 Sacks"),
                ("game", "under_1h_20_5", ">", 0.5, "1H Under 20.5"),
                ("game", "under_43_5", ">", 0.5, "Full Game Under 43.5"),
            ],
        ),
    ]
    vec_helpers = {
        ("game", "kc_ml"): (aw_score > hm_score).astype(np.float64),
        ("game", "under_43_5"): (tot_pts < 43.5).astype(np.float64),
        ("game", "la_plus_1_5"): (hm_score + 1.5 > aw_score).astype(np.float64),
        ("game", "under_1h_20_5"): (tot_1h < 20.5).astype(np.float64),
    }
    for sgp_name, legs in sgp_recipes:
        leg_series: dict[str, np.ndarray] = {}
        conds: list[tuple[str, str, float]] = []
        joint_mask = np.ones(n_worlds, dtype=bool)
        indep_p = 1.0
        leg_labels: list[str] = []
        valid = True
        for pk, sk, op, thr, lbl in legs:
            if (pk, sk) in vec_helpers:
                arr = vec_helpers[(pk, sk)]
            elif pk in pvecs and sk in pvecs[pk]:
                arr = pvecs[pk][sk]
            else:
                valid = False
                break
            tag = f"{pk}_{sk}"
            leg_series[tag] = arr[:1500]
            conds.append((tag, op, thr))
            m = arr > thr if op == ">" else arr < thr
            joint_mask &= m
            p_l = float(np.sum(ew[m]))
            indep_p *= max(1e-4, p_l)
            leg_labels.append(f"{lbl} ({p_l:.3f})")
        if not valid:
            continue
        emp_joint = float(np.sum(ew[joint_mask]))
        dv_joint = joint_sgp_tail_probability(leg_series, conds, n_draws=2000, seed=seed)
        # Fair break-even American odds corresponding to empirical joint probability
        p_j = float(np.clip(0.65 * emp_joint + 0.35 * dv_joint["joint_prob"], 0.02, 0.95))
        fair_dec = 1.0 / p_j
        fair_amer = int(round((fair_dec - 1.0) * 100.0)) if fair_dec >= 2.0 else int(round(-100.0 / (fair_dec - 1.0)))
        req_amer = int(round(fair_amer * 1.12)) if fair_amer > 0 else fair_amer
        sgp_candidates.append(
            {
                "name": sgp_name,
                "legs": leg_labels,
                "empirical_10k_joint_p": round(emp_joint, 4),
                "dvine_copula_joint_p": round(dv_joint["joint_prob"], 4),
                "blended_joint_p": round(p_j, 4),
                "independence_baseline_p": round(indep_p, 4),
                "correlation_lift_mult": round(emp_joint / max(1e-4, indep_p), 3),
                "fair_american_odds": fair_amer,
                "min_bettable_odds_plus_5pct_edge": req_amer,
                "backend": dv_joint["backend"],
            }
        )

    return {
        "schema": "gse_tnf_360_conserved_prop_eval_v1",
        "two_sided_dk_markets_total": len(dk_board.get("two_sided_markets") or []),
        "one_sided_milestones_logged": int(dk_board.get("one_sided_or_multi_count") or 0),
        "markets_matched_to_conserved_vectors": len(evaluated),
        "plays_count": len(plays),
        "pass_count": len(evaluated) - len(plays),
        "la_double_wr_vacuum_sinkhorn": la_vacuum_meta,
        "action_network_splits_summary": {
            "books_count": an_splits.get("books_count"),
            "line_movement": an_splits.get("line_movement"),
            "consensus": an_splits.get("consensus"),
        },
        "top_plays": plays[:25],
        "correlated_portfolio_kelly": portfolio_kelly,
        "sgp_copula_candidates": sgp_candidates,
        "evaluated_by_category_summary": {
            cat: {
                "matched": sum(1 for r in evaluated if r["category"] == cat),
                "plays": sum(1 for r in evaluated if r["category"] == cat and r["decision"] == "PLAY"),
                "best_candidate": max(
                    (r for r in evaluated if r["category"] == cat),
                    key=lambda x: x["ev_pct"],
                    default=None,
                ),
            }
            for cat in sorted({r["category"] for r in evaluated})
        },
        "all_evaluated_markets": evaluated,
    }
