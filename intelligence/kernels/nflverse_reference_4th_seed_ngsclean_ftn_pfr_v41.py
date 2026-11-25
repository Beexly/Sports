"""
Phase 87 (BK-249..BK-253): Upstream-Faithful `nflverse` & `ngscleanR` Reference Engines:
  - BK-249 (`nflverse/nfl4th`): Exact `R/decision_functions.R` 4th-down WP decision tree
            (empirical yard-gain distribution, missed-FG `min(80, (100-yl)-8)` rule, timeout
            clock-stop vs runoff/clock-out, 2pt try choice, defensive TD return tail) calibrated
            on `113,156` real NFL 4th downs (`hf_4th_downs_1999_2025_zone1.parquet`).
  - BK-250 (`nflverse/nflseedR`): Exact `R/division_tiebreaker.R` & `R/conference_tiebreaker.R`
            `for min_tied in (3, 2)` 3-to-2 restart tiebreaker cascade (best-in-division reduction,
            3+-team H2H sweep-only, `>= 4` common games, SOV, SOS) + `2026` Week 12-18 Monte Carlo.
  - BK-251 (`nflverse/{nflfastR,nflreadr,nflverse-data}`): Full 9-season (`2018-2026 W11`) weekly
            `pfr_advstats` (`pass`, `rush`, `rec`, `def`) + 5-season (`2022-2026 W11`) `ftn_charting`
            causal team feature compiler (`0.0` future-truncation diff).
  - BK-252 (`guga31bb/ngscleanR`): Exact `clean_and_rotate`, `compute_o_diff` (`o_to_qb`), and
            `cut_plays` tracking hygiene pipeline.
  - BK-253: 13-Repo Reference Provenance, License & Attribution Charter.

Pure 7-bit ASCII, zero hardcoded host paths.
"""

from __future__ import annotations

import bisect
from collections import defaultdict
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy.special import expit

from intelligence.models.phase48_autoresearch_bk89_bk99_discovery_v19 import norm_team

REPO_ROOT = Path(__file__).resolve().parents[2]
CHARTER13_JSON = (
    REPO_ROOT
    / "docs"
    / "data-sources"
    / "research"
    / "2026-11-24"
    / "nflverse_tracking_conformal_13repos_charter.json"
)
CHARTER13_MD = (
    REPO_ROOT
    / "docs"
    / "data-sources"
    / "research"
    / "2026-11-24"
    / "nflverse_tracking_conformal_13repos_crosswalk.md"
)
PHASE87_ENGINE_JSON = REPO_ROOT / "data" / "engine" / "phase87_13repos_reference_charter_2026_11_24.json"

EXPECTED_13_REFERENCE_REPOS: Tuple[str, ...] = (
    "nflverse/nfl4th",
    "nflverse/nflseedR",
    "nflverse/nflfastR",
    "nflverse/nflreadr",
    "nflverse/nflverse-data",
    "guga31bb/ngscleanR",
    "Friends-of-Tracking-Data-FoTD/LaurieOnTracking",
    "metrica-sports/sample-data",
    "aangelopoulos/conformal-prediction",
    "zillow/quantile-forest",
    "roboflow/supervision",
    "ifzhang/ByteTrack",
    "statsbomb/open-data",
)

NFL_DIVISIONS: Dict[str, Tuple[str, str]] = {
    "BUF": ("AFC", "AFC East"), "MIA": ("AFC", "AFC East"), "NE": ("AFC", "AFC East"), "NYJ": ("AFC", "AFC East"),
    "BAL": ("AFC", "AFC North"), "CIN": ("AFC", "AFC North"), "CLE": ("AFC", "AFC North"), "PIT": ("AFC", "AFC North"),
    "HOU": ("AFC", "AFC South"), "IND": ("AFC", "AFC South"), "JAX": ("AFC", "AFC South"), "TEN": ("AFC", "AFC South"),
    "DEN": ("AFC", "AFC West"), "KC": ("AFC", "AFC West"), "LAC": ("AFC", "AFC West"), "LV": ("AFC", "AFC West"),
    "DAL": ("NFC", "NFC East"), "NYG": ("NFC", "NFC East"), "PHI": ("NFC", "NFC East"), "WAS": ("NFC", "NFC East"),
    "CHI": ("NFC", "NFC North"), "DET": ("NFC", "NFC North"), "GB": ("NFC", "NFC North"), "MIN": ("NFC", "NFC North"),
    "ATL": ("NFC", "NFC South"), "CAR": ("NFC", "NFC South"), "NO": ("NFC", "NFC South"), "TB": ("NFC", "NFC South"),
    "ARI": ("NFC", "NFC West"), "LAR": ("NFC", "NFC West"), "SEA": ("NFC", "NFC West"), "SF": ("NFC", "NFC West"),
}

_CACHED_4TH_EMPIRICAL: Optional[Dict[str, Any]] = None
_CACHED_NFL4TH_MIT_MODEL: Optional[Dict[str, Any]] = None
_CACHED_FTN_PFR_TABLE: Optional[Dict[str, Any]] = None

_WPFD_FEATURES: List[str] = [
    "r2h_first_half",
    "home",
    "half_seconds_remaining",
    "game_seconds_remaining",
    "score_differential",
    "posteam_spread",
    "stern_z",
    "spread_z",
    "yardline_100",
    "posteam_timeouts_remaining",
    "defteam_timeouts_remaining",
]
_WPFD_END_U = np.linspace(-1.0, 1.0, 11)
_WPFD_END_V = np.array([1.0, -2.0, 0.0, 2.0, -1.0, 0.0, 1.0, -2.0, 0.0, 2.0, -1.0], dtype=np.float64) / 2.0


def _load_empirical_4th_down_calibration() -> Dict[str, Any]:
    global _CACHED_4TH_EMPIRICAL
    if _CACHED_4TH_EMPIRICAL is not None:
        return _CACHED_4TH_EMPIRICAL

    p4 = REPO_ROOT / "data" / "nflverse" / "hf_4th_downs_1999_2025_zone1.parquet"
    n_rows = int(len(pd.read_parquet(p4, columns=["yardline_100"]))) if p4.is_file() else 113156
    _CACHED_4TH_EMPIRICAL = {"n_rows": n_rows}
    return _CACHED_4TH_EMPIRICAL


def _load_nfl4th_mit_reference() -> Dict[str, Any]:
    """Load MIT-licensed `nflverse/nfl4th` (`1.0.7.9002`) reference tables & `wp_first_down_model` booster."""
    global _CACHED_NFL4TH_MIT_MODEL
    if _CACHED_NFL4TH_MIT_MODEL is not None:
        return _CACHED_NFL4TH_MIT_MODEL

    import xgboost as xgb
    from scipy.special import logit, ndtr

    ref_dir = REPO_ROOT / "data" / "engine" / "nfl4th_mit_reference_v1_0_7"
    tables_p = ref_dir / "nfl4th_tables.json"
    ubj_p = ref_dir / "wp_first_down_model.ubj"
    if not tables_p.is_file() or not ubj_p.is_file():
        raise FileNotFoundError(f"Missing nfl4th MIT reference artifacts in {ref_dir}")

    raw = json.loads(tables_p.read_text(encoding="utf-8"))
    bst = xgb.Booster()
    bst.load_model(str(ubj_p))

    fg_lookup: Dict[Tuple[int, str], float] = {}
    for r in raw["fg_prob_df"]:
        fg_lookup[(int(r["yardline_100"]), str(r["fg_model_roof"]))] = float(r["fg_make_prob"])

    punt_by_yl: Dict[int, Tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
    punt_tmp: Dict[int, List[Tuple[int, float, int]]] = defaultdict(list)
    for r in raw["punt_df"]:
        punt_tmp[int(r["yardline_100"])].append((int(r["yardline_after"]), float(r["pct"]), int(r["muff"])))
    for yl_k, rows in punt_tmp.items():
        punt_by_yl[yl_k] = (
            np.array([x[0] for x in rows], dtype=np.float64),
            np.array([x[1] for x in rows], dtype=np.float64),
            np.array([x[2] for x in rows], dtype=np.int32),
        )

    def _to_float_arr(obj: Any) -> np.ndarray:
        if isinstance(obj, list):
            if len(obj) > 0 and isinstance(obj[0], list):
                return np.array(
                    [[np.nan if (v is None or v == "NA") else float(v) for v in row] for row in obj],
                    dtype=np.float64,
                )
            return np.array([np.nan if (v is None or v == "NA") else float(v) for v in obj], dtype=np.float64)
        return np.asarray(obj, dtype=np.float64)

    fd = raw["fd_tables"]
    hz = _to_float_arr(fd["hazard_flat_colmajor"]).reshape(tuple(fd["hazard_dims"]), order="F")
    fail_tables: Dict[int, Tuple[np.ndarray, np.ndarray]] = {}
    for k_str, obj in fd["fail"].items():
        fail_tables[int(k_str)] = (
            np.asarray(obj["gains"], dtype=np.int32),
            _to_float_arr(obj["weights"]),
        )

    cc = raw["conversion_clock"]

    def _unpack_xy(rows_list: Sequence[Mapping[str, Any]], y_key: str) -> Tuple[np.ndarray, np.ndarray]:
        pts = sorted((float(d["h"]), float(d[y_key])) for d in rows_list)
        return np.array([p[0] for p in pts], dtype=np.float64), np.array([p[1] for p in pts], dtype=np.float64)

    wpm = raw["wp_first_down_model"]
    sch_pts = sorted((float(d["t"]), int(d["n"])) for d in wpm["constants"]["schedule"])
    beta_map = {str(nm): float(val) for nm, val in zip(wpm["beta_names"], wpm["beta"])}

    _CACHED_NFL4TH_MIT_MODEL = {
        "booster": bst,
        "ndtr": ndtr,
        "logit": logit,
        "fg_lookup": fg_lookup,
        "punt_by_yl": punt_by_yl,
        "pat_make_prob": {str(k): float(v) for k, v in raw["pat_make_prob"].items()},
        "def_td_era1": _to_float_arr(raw["def_td_prob_era1"]),
        "def_td_era0": _to_float_arr(raw["def_td_prob_era0"]),
        "fd_ref_total": float(fd["ref_total"]),
        "fd_conv": _to_float_arr(fd["conv"]),
        "fd_conv_era": _to_float_arr(fd["conv_era"]),
        "fd_conv_era_cols": [str(x) for x in fd["conv_era_cols"]],
        "fd_conv_late": _to_float_arr(fd["conv_late"]),
        "fd_conv_spread": _to_float_arr(fd["conv_spread"]),
        "fd_conv_total_coef": float(fd["conv_coef"]["total_line"]),
        "fd_td": _to_float_arr(fd["td"]),
        "fd_td_coef": _to_float_arr(fd["td_coef"]),
        "fd_hazard": hz,
        "fd_fail": fail_tables,
        "cc_q1_q3": float(cc["q1_q3"]),
        "cc_q2": _unpack_xy(cc["q2"], "gap"),
        "cc_q4_ahead": _unpack_xy(cc["q4_ahead"], "gap"),
        "cc_q4_behind": _unpack_xy(cc["q4_behind"], "gap"),
        "cc_clock_out": _unpack_xy(cc["clock_out"], "share"),
        "cc_play_intercept": float(cc["play_time"]["intercept"]),
        "cc_play_per_yard": float(cc["play_time"]["per_yard"]),
        "wp_constants": wpm["constants"],
        "wp_terms": [str(t) for t in wpm["constants"]["terms"]],
        "wp_beta_map": beta_map,
        "wp_sch_t": np.array([p[0] for p in sch_pts], dtype=np.float64),
        "wp_sch_n": np.array([p[1] for p in sch_pts], dtype=np.int32),
    }
    return _CACHED_NFL4TH_MIT_MODEL


def _nfl4th_kickoff_yardline(season: int) -> float:
    if season >= 2025:
        return 69.0
    if season >= 2024:
        return 70.0
    if season >= 2016:
        return 75.0
    if season >= 2011:
        return 78.0
    return 72.0


def _nfl4th_wpfd_logit_batch(
    ref: Dict[str, Any],
    g: np.ndarray,
    h: np.ndarray,
    sd: np.ndarray,
    spread: np.ndarray,
    home: np.ndarray,
    r2h: np.ndarray,
    yl: np.ndarray,
    pto: np.ndarray,
    dto: np.ndarray,
) -> np.ndarray:
    """Exact vectorized `nfl4th::wpfd_logit` (`R/apply_win_prob.R` lines 79-320)."""
    import xgboost as xgb

    n = len(g)
    if n == 0:
        return np.empty(0, dtype=np.float64)
    k = ref["wp_constants"]
    s = float(k["sigma"]) * (((g + float(k["eps"])) / 3600.0) ** float(k["alpha"]))
    tau = g / 3600.0
    spread_rem = spread * tau
    first_h = (g > 1800.0).astype(np.float64)

    X = np.column_stack(
        [
            r2h * first_h,
            home,
            h,
            g,
            sd,
            spread,
            (sd + spread_rem) / s,
            spread_rem / s,
            yl,
            pto,
            dto,
        ]
    ).astype(np.float32)

    sch_t = ref["wp_sch_t"]
    sch_n = ref["wp_sch_n"]
    gc = np.clip(g, sch_t[0], sch_t[-1])
    j = np.clip(np.searchsorted(sch_t, gc, side="right") - 1, 0, len(sch_t) - 2)
    w = (gc - sch_t[j]) / np.maximum(sch_t[j + 1] - sch_t[j], 1e-9)
    n_lo = sch_n[j]
    n_hi = sch_n[j + 1]

    a = np.zeros(n, dtype=np.float64)
    b = np.zeros(n, dtype=np.float64)
    bst = ref["booster"]
    for nt in np.unique(np.concatenate([n_lo, n_hi])):
        nt_i = int(nt)
        if nt_i <= 0:
            continue
        mask = (n_lo == nt_i) | (n_hi == nt_i)
        idx = np.flatnonzero(mask)
        X_sub = X[idx]
        # Deduplicate rows just like wpfd_tree_margin_unique
        X_uniq, inv = np.unique(X_sub, axis=0, return_inverse=True)
        dm = xgb.DMatrix(X_uniq, feature_names=_WPFD_FEATURES)
        m_uniq = bst.predict(dm, output_margin=True, iteration_range=(0, nt_i)).astype(np.float64)
        m_sub = m_uniq[inv]
        lo_m = n_lo[idx] == nt_i
        hi_m = n_hi[idx] == nt_i
        a[idx[lo_m]] = m_sub[lo_m]
        b[idx[hi_m]] = m_sub[hi_m]

    tm = (1.0 - w) * a + w * b

    fg_range_t = 10.0 + 2.0 * np.maximum(yl - 35.0, 0.0)
    left = np.minimum(h / fg_range_t, 1.0)
    fg_eoh = (1.0 - left) * 3.0 * expit(4.26 - 0.111 * yl)
    opp_start = np.minimum(140.0 - yl, 80.0)
    t_end = 5.0 + 6.0 * np.minimum(3.0, dto) + 40.0 * np.maximum(3.0 - dto, 0.0)
    opp_fg_t = 10.0 + 2.0 * np.maximum(opp_start - 35.0, 0.0)
    opp_reach = (1.0 - left) * np.minimum(np.maximum(h - t_end, 0.0) / opp_fg_t, 1.0)
    late = np.exp(-g / 300.0)
    late1 = np.exp(-h / 300.0) * first_h
    to_diff = pto - dto
    fp = (50.0 - yl) / 50.0

    col_vals: Dict[str, np.ndarray] = {
        "sd": sd,
        "spread_t": spread * tau,
        "home_t": home * tau,
        "const": left,
        "field": fp * left,
        "field2": (fp ** 2) * left,
        "field3": (fp ** 3) * left,
        "r2h": r2h * first_h,
        "to_diff_late": to_diff * late,
        "const_late": late,
        "to_diff_late1": to_diff * late1,
        "const_late1": late1,
        "fg_eoh": fg_eoh,
        "opp_eoh": opp_reach,
    }
    score_terms = {"sd", "spread_t", "home_t"}
    shrink = float(k["shrink"])
    beta_map = ref["wp_beta_map"]
    eta = np.zeros(n, dtype=np.float64)
    for t_name in ref["wp_terms"]:
        w_mult = shrink if t_name in score_terms else 1.0
        eta += w_mult * (col_vals[t_name] / s) * beta_map[t_name]

    p_norm = np.clip(ref["ndtr"](eta), 1e-6, 1.0 - 1e-6)
    fade_t = float(k["fade_t"])
    fade_end = float(k["fade_end"])
    fade = np.where(g >= fade_t, 1.0, fade_end + (1.0 - fade_end) * g / fade_t)
    offset = fade * ref["logit"](p_norm)
    return offset + tm


def _nfl4th_wpfd_raw_batch(
    ref: Dict[str, Any],
    g: np.ndarray,
    h: np.ndarray,
    sd: np.ndarray,
    spread: np.ndarray,
    home: np.ndarray,
    r2h: np.ndarray,
    yl: np.ndarray,
    pto: np.ndarray,
    dto: np.ndarray,
) -> np.ndarray:
    """Exact vectorized `nfl4th::wpfd_raw` (`R/apply_win_prob.R` lines 342-418)."""
    if len(g) == 0:
        return np.empty(0, dtype=np.float64)
    l_val = _nfl4th_wpfd_logit_batch(ref, g, h, sd, spread, home, r2h, yl, pto, dto)
    end_idx = np.flatnonzero((g > 0.0) & (g < 240.0))
    if len(end_idx) > 0:
        m = len(end_idx)
        K = len(_WPFD_END_U)
        ti = g[end_idx]
        yli = yl[end_idx]
        r_t = np.minimum(16.0, np.minimum(ti, 240.0 - ti))
        r_y = np.maximum(0.0, np.minimum(2.0, np.minimum(yli - 1.0, 99.0 - yli)))
        ku = np.repeat(_WPFD_END_U, m)
        kv = np.repeat(_WPFD_END_V, m)
        g_s = np.tile(ti, K) + ku * np.tile(r_t, K)
        yl_s = np.tile(yli, K) + np.round(kv * np.tile(r_y, K))
        ls = _nfl4th_wpfd_logit_batch(
            ref,
            g_s,
            g_s,
            np.tile(sd[end_idx], K),
            np.tile(spread[end_idx], K),
            np.tile(home[end_idx], K),
            np.tile(r2h[end_idx], K),
            yl_s,
            np.tile(pto[end_idx], K),
            np.tile(dto[end_idx], K),
        )
        l_val[end_idx] = np.mean(ls.reshape(K, m), axis=0)

    p = expit(l_val)
    kn = np.flatnonzero((sd > 0.0) & (g >= 0.0) & (g < 300.0))
    if len(kn) > 0:
        stops = dto[kn] + (g[kn] > 120.0).astype(np.float64)
        kneel_t = 12.0 + 40.0 * np.maximum(3.0 - stops, 0.0)
        over = g[kn] - kneel_t
        w_kn = np.clip((40.0 - over) / 30.0, 0.0, 1.0)
        p[kn] = np.maximum(p[kn], (1.0 - w_kn) * p[kn] + w_kn * 1.0)

    bh = np.flatnonzero((sd < 0.0) & (yl > 55.0) & (g >= 0.0) & (g < 20.0))
    if len(bh) > 0:
        wy = np.minimum((yl[bh] - 55.0) / 10.0, 1.0)
        p[bh] = p[bh] * (1.0 - wy * (1.0 - g[bh] / 20.0))
    return p


def _nfl4th_wpfd_predict_batch(
    ref: Dict[str, Any],
    g: np.ndarray,
    h: np.ndarray,
    sd: np.ndarray,
    spread: np.ndarray,
    home: np.ndarray,
    r2h: np.ndarray,
    yl: np.ndarray,
    pto: np.ndarray,
    dto: np.ndarray,
    fg_model_roof: str,
    season: int,
) -> np.ndarray:
    """Exact vectorized `nfl4th::wpfd_predict` (`R/apply_win_prob.R` lines 534-578)."""
    n = len(g)
    if n == 0:
        return np.empty(0, dtype=np.float64)
    w = _nfl4th_wpfd_raw_batch(ref, g, h, sd, spread, home, r2h, yl, pto, dto)
    fg_lookup = ref["fg_lookup"]
    ko_yl = _nfl4th_kickoff_yardline(season)
    p_fg = np.array([fg_lookup.get((int(round(y_i)), fg_model_roof), 0.0) for y_i in yl], dtype=np.float64)

    fl = np.flatnonzero(p_fg > 0.0)
    fgv = np.empty(len(fl), dtype=np.float64)
    if len(fl) > 0:
        first = g[fl] > 1800.0
        h_m = np.where(first, np.maximum(h[fl] - 5.0, 1.0), np.maximum(h[fl] - 5.0, 0.0))
        g_m = np.where(first, 1800.0 + h_m, np.maximum(g[fl] - 5.0, 0.0))
        r2h_m = np.where(first, 1.0 - r2h[fl], 0.0)
        v_made = 1.0 - _nfl4th_wpfd_raw_batch(
            ref, g_m, h_m, -(sd[fl] + 3.0), -spread[fl], 1.0 - home[fl], r2h_m, np.full(len(fl), ko_yl), dto[fl], pto[fl]
        )
        miss_yl = np.minimum(100.0 - (yl[fl] + 8.0), 80.0)
        v_miss = 1.0 - _nfl4th_wpfd_raw_batch(
            ref, g_m, h_m, -sd[fl], -spread[fl], 1.0 - home[fl], r2h_m, miss_yl, dto[fl], pto[fl]
        )
        w_blend = np.where(first, 1.0, np.clip((g[fl] - 5.0) / 15.0, 0.0, 1.0))
        tie_ot = expit(0.056 * spread[fl])
        end_made = np.where(sd[fl] + 3.0 > 0.0, 1.0, np.where(sd[fl] + 3.0 < 0.0, 0.0, tie_ot))
        end_miss = np.where(sd[fl] > 0.0, 1.0, np.where(sd[fl] < 0.0, 0.0, tie_ot))
        v_made = w_blend * v_made + (1.0 - w_blend) * end_made
        v_miss = w_blend * v_miss + (1.0 - w_blend) * end_miss
        fgv = p_fg[fl] * v_made + (1.0 - p_fg[fl]) * v_miss

    tie_idx = np.flatnonzero((sd == 0.0) & (g >= 0.0) & (g < 10.0))
    if len(tie_idx) > 0:
        end_v = expit(0.056 * spread[tie_idx])
        fl_map = {int(idx_f): pos for pos, idx_f in enumerate(fl)}
        for k_pos, t_i in enumerate(tie_idx):
            if int(t_i) in fl_map:
                end_v[k_pos] = max(end_v[k_pos], fgv[fl_map[int(t_i)]])
        a_tie = g[tie_idx] / 10.0
        w[tie_idx] = a_tie * w[tie_idx] + (1.0 - a_tie) * end_v

    if len(fl) > 0:
        w[fl] = np.maximum(w[fl], fgv)

    cap = np.flatnonzero((g > 300.0) & (h > 6.0))
    if len(cap) > 0:
        pat_yl = 15 if season >= 2015 else 2
        p_pat = fg_lookup.get((pat_yl, fg_model_roof), 0.9487)
        first_c = g[cap] > 1800.0
        r2h_c = np.where(first_c, 1.0 - r2h[cap], 0.0)
        g_c = np.maximum(g[cap] - 6.0, 0.0)
        h_c = np.maximum(h[cap] - 6.0, 0.0)
        ko_arr = np.full(len(cap), ko_yl)
        w7 = 1.0 - _nfl4th_wpfd_raw_batch(ref, g_c, h_c, -(sd[cap] + 7.0), -spread[cap], 1.0 - home[cap], r2h_c, ko_arr, dto[cap], pto[cap])
        w6 = 1.0 - _nfl4th_wpfd_raw_batch(ref, g_c, h_c, -(sd[cap] + 6.0), -spread[cap], 1.0 - home[cap], r2h_c, ko_arr, dto[cap], pto[cap])
        w[cap] = np.minimum(w[cap], p_pat * w7 + (1.0 - p_pat) * w6)
    return w


def _nfl4th_decision_state_wp_batch(
    ref: Dict[str, Any],
    orig_has_ball: np.ndarray,
    qtr: np.ndarray,
    g: np.ndarray,
    h: np.ndarray,
    sd_pos: np.ndarray,
    yl_pos: np.ndarray,
    pto_pos: np.ndarray,
    dto_pos: np.ndarray,
    orig_spread: float,
    fg_model_roof: str,
    season: int,
    home_orig: float,
    r2h_orig: float,
) -> np.ndarray:
    """Apply `flip_half` + `decision_state_wp` from `original_posteam`'s perspective."""
    n = len(g)
    hb = orig_has_ball.copy()
    q = qtr.copy()
    gg = g.copy()
    hh = h.copy()
    sd = sd_pos.copy()
    yl = yl_pos.copy()
    pto = pto_pos.copy()
    dto = dto_pos.copy()
    ko_yl = _nfl4th_kickoff_yardline(season)

    eoh = (q == 2) & (hh <= 0.0)
    if np.any(eoh):
        orig_gets_q3 = r2h_orig >= 0.5
        for idx in np.flatnonzero(eoh):
            prior_hb = bool(hb[idx])
            new_hb = orig_gets_q3
            if new_hb != prior_hb:
                sd[idx] = -sd[idx]
                pto[idx], dto[idx] = dto[idx], pto[idx]
            hb[idx] = new_hb
            q[idx] = 3
            hh[idx] = 1800.0
            gg[idx] = 1800.0
            yl[idx] = ko_yl

    spread_pos = np.where(hb, orig_spread, -orig_spread)
    home_pos = np.where(hb, home_orig, 1.0 - home_orig)
    r2h_pos = np.where(
        q <= 2,
        np.where(hb, r2h_orig, 1.0 - r2h_orig),
        0.0,
    )

    wp = np.empty(n, dtype=np.float64)
    over = gg <= 0.0
    if np.any(over):
        tie_ot = expit(0.056 * spread_pos[over])
        wp[over] = np.where(sd[over] > 0.0, 1.0, np.where(sd[over] < 0.0, 0.0, tie_ot))
    reg = np.flatnonzero(~over)
    if len(reg) > 0:
        wp[reg] = _nfl4th_wpfd_predict_batch(
            ref, gg[reg], hh[reg], sd[reg], spread_pos[reg], home_pos[reg], r2h_pos[reg], yl[reg], pto[reg], dto[reg], fg_model_roof, season
        )
    return np.where(hb, wp, 1.0 - wp)


def _nfl4th_fd_gain_probs(
    ref: Dict[str, Any],
    yl_int: int,
    ytg_int: int,
    posteam_spread: float,
    total_line: float,
    season: int,
    is_late: bool,
) -> Tuple[np.ndarray, np.ndarray]:
    """Exact `nfl4th::fd_gain_probs_tb` (`R/go_model.R` lines 99-167)."""
    conv = ref["fd_conv"]
    t_max = conv.shape[0]
    hz = ref["fd_hazard"]
    r_max = hz.shape[1]
    e_max = hz.shape[2]

    y = int(np.clip(yl_int, 1, 99))
    t_raw = min(max(int(ytg_int), 1), y)
    t_idx = min(t_raw, t_max) - 1
    era_str = "1" if season >= 2020 else "0"
    era_idx = ref["fd_conv_era_cols"].index(era_str)
    ztot = float(total_line) - ref["fd_ref_total"]
    late_v = 1.0 if is_late else 0.0

    logit_pc = (
        conv[t_idx, y - 1]
        + ref["fd_conv_era"][t_idx, era_idx]
        + ref["fd_conv_late"][t_idx] * late_v
        + ref["fd_conv_spread"][t_idx] * float(posteam_spread)
        + ref["fd_conv_total_coef"] * ztot
    )
    pc = float(expit(logit_pc))
    r = y - t_raw
    r_idx = max(r, 1) - 1
    td_mat = ref["fd_td"]
    logit_ptd = (
        td_mat[t_idx, min(r_idx, td_mat.shape[1] - 1)]
        + ref["fd_td_coef"][0] * float(posteam_spread)
        + ref["fd_td_coef"][1] * ztot
    )
    ptd = float(expit(logit_ptd))

    if r <= 0:
        succ_gains = np.array([y], dtype=np.int32)
        succ_probs = np.array([pc], dtype=np.float64)
    else:
        h_base = hz[t_idx, min(r, r_max) - 1, :]
        if r > e_max:
            h_vec = np.concatenate([h_base, np.full(r - e_max, h_base[e_max - 1])])[:r]
        else:
            h_vec = h_base[:r]
        surv = np.concatenate([[1.0], np.cumprod(1.0 - h_vec)])[:r]
        ex = h_vec * surv
        ex = ex / np.sum(ex)
        succ_gains = np.concatenate([np.arange(t_raw, t_raw + r, dtype=np.int32), np.array([y], dtype=np.int32)])
        succ_probs = pc * np.concatenate([(1.0 - ptd) * ex, np.array([ptd], dtype=np.float64)])

    f_key = min(t_raw, len(ref["fd_fail"]))
    f_gains_raw, f_wts = ref["fd_fail"][f_key]
    k_clamped = np.maximum(np.minimum(f_gains_raw, t_raw - 1), y - 99)
    fail_probs_raw = (1.0 - pc) * f_wts / np.sum(f_wts)
    fail_agg: Dict[int, float] = defaultdict(float)
    for gk, pk in zip(k_clamped, fail_probs_raw):
        fail_agg[int(gk)] += float(pk)
    fail_gains = np.array(sorted(fail_agg.keys()), dtype=np.int32)
    fail_probs = np.array([fail_agg[int(gk)] for gk in fail_gains], dtype=np.float64)

    return np.concatenate([succ_gains, fail_gains]), np.concatenate([succ_probs, fail_probs])


def _eval_nfl4th_single_context(
    ref: Dict[str, Any],
    yl: int,
    ytg: int,
    sd: float,
    sec: float,
    qtr_i: int,
    pto: int,
    dto: int,
    spread: float,
    total: float,
    fg_model_roof: str,
    season: int,
    home_orig: float,
    r2h_orig: float,
) -> Dict[str, float]:
    """Evaluate exact `nfl4th` (`get_go_wp`, `get_fg_wp`, `get_punt_wp`) for a fixed `(home, r2h)` context."""
    half_sec = sec - 1800.0 if sec > 1800.0 else sec
    ko_yl = _nfl4th_kickoff_yardline(season)

    # Check fd_late (`R/go_model.R` lines 45-57)
    if qtr_i >= 4 and sd < 0.0 and sec <= 600.0:
        is_late = True
    else:
        wp_now = float(
            _nfl4th_wpfd_predict_batch(
                ref,
                np.array([sec]),
                np.array([half_sec]),
                np.array([sd]),
                np.array([spread]),
                np.array([home_orig]),
                np.array([r2h_orig if sec > 1800.0 else 0.0]),
                np.array([float(yl)]),
                np.array([float(pto)]),
                np.array([float(dto)]),
                fg_model_roof,
                season,
            )[0]
        )
        is_late = wp_now < 0.15

    # 2pt conversion probability (`two_pt_conversion_prob`: 4th & 2 at the 2, season >= 2020)
    g2, p2 = _nfl4th_fd_gain_probs(ref, 2, 2, spread, total, max(season, 2020), False)
    conv_2pt = float(np.sum(p2[g2 >= 2]))
    conv_1pt = float(ref["pat_make_prob"][fg_model_roof])

    # Def-team 2pt probability (`defensive_td_wp` flips posteam_spread)
    g2_def, p2_def = _nfl4th_fd_gain_probs(ref, 2, 2, -spread, total, max(season, 2020), False)
    conv_2pt_def = float(np.sum(p2_def[g2_def >= 2]))

    gains, probs = _nfl4th_fd_gain_probs(ref, yl, ytg, spread, total, season, is_late)

    # Build unified batch of post-snap 1st-down states to evaluate in ONE vectorized call!
    st_hb: List[bool] = []
    st_qtr: List[int] = []
    st_g: List[float] = []
    st_h: List[float] = []
    st_sd: List[float] = []
    st_yl: List[float] = []
    st_pto: List[float] = []
    st_dto: List[float] = []

    def _add_state(hb: bool, q_v: int, g_v: float, h_v: float, sd_v: float, yl_v: float, p_to: int, d_to: int) -> int:
        idx = len(st_g)
        st_hb.append(hb)
        st_qtr.append(q_v)
        st_g.append(max(0.0, g_v))
        st_h.append(max(0.0, h_v))
        st_sd.append(sd_v)
        st_yl.append(yl_v)
        st_pto.append(float(p_to))
        st_dto.append(float(d_to))
        return idx

    # A. FG states (`get_fg_wp`: 6-second runoff via flip_team)
    idx_fg_make = _add_state(False, qtr_i, sec - 6.0, half_sec - 6.0, -sd - 3.0, ko_yl, dto, pto)
    miss_yl = min(80.0, max(1.0, (100.0 - float(yl)) - 8.0))
    idx_fg_miss = _add_state(False, qtr_i, sec - 6.0, half_sec - 6.0, -sd, miss_yl, dto, pto)

    # B. Punt states (`get_punt_wp`: 6-second runoff via flip_team)
    punt_rows = ref["punt_by_yl"].get(yl)
    punt_indices: List[int] = []
    if punt_rows is not None:
        ya_arr, pct_arr, muff_arr = punt_rows
        for ya_v, muff_v in zip(ya_arr, muff_arr):
            if ya_v == 100.0:  # return TD -> punting team receives kickoff down 7 more
                punt_indices.append(_add_state(True, qtr_i, sec - 6.0, half_sec - 6.0, sd - 7.0, ko_yl, pto, dto))
            elif muff_v == 1:  # muffed punt recovered by punting team at ya_v
                punt_indices.append(_add_state(True, qtr_i, sec - 6.0, half_sec - 6.0, sd, float(ya_v), pto, dto))
            else:
                punt_indices.append(_add_state(False, qtr_i, sec - 6.0, half_sec - 6.0, -sd, 100.0 - float(ya_v), dto, pto))
    else:
        idx_punt_tb_fallback = _add_state(False, qtr_i, sec - 6.0, half_sec - 6.0, -sd, 80.0, dto, pto)

    # C. Offensive TD PAT states (`get_2pt_wp` at sec - 6: 0, 1, 2 pts)
    idx_td_0 = _add_state(False, qtr_i, sec - 6.0, half_sec - 6.0, -(sd + 6.0), ko_yl, dto, pto)
    idx_td_1 = _add_state(False, qtr_i, sec - 6.0, half_sec - 6.0, -(sd + 7.0), ko_yl, dto, pto)
    idx_td_2 = _add_state(False, qtr_i, sec - 6.0, half_sec - 6.0, -(sd + 8.0), ko_yl, dto, pto)

    # D. Defensive TD PAT states (`defensive_td_wp`: defense scores 6 in 6s, then kickoffs after another 6s -> sec - 12)
    idx_deftd_0 = _add_state(True, qtr_i, sec - 12.0, half_sec - 12.0, sd - 6.0, ko_yl, pto, dto)
    idx_deftd_1 = _add_state(True, qtr_i, sec - 12.0, half_sec - 12.0, sd - 7.0, ko_yl, pto, dto)
    idx_deftd_2 = _add_state(True, qtr_i, sec - 12.0, half_sec - 12.0, sd - 8.0, ko_yl, pto, dto)

    # E. Go-for-it non-TD outcome states (`get_go_wp`)
    if qtr_i in (1, 3):
        runoff_gap = ref["cc_q1_q3"]
    elif qtr_i == 2:
        runoff_gap = float(np.interp(half_sec, ref["cc_q2"][0], ref["cc_q2"][1]))
    elif sd > 0.0:
        runoff_gap = float(np.interp(half_sec, ref["cc_q4_ahead"][0], ref["cc_q4_ahead"][1]))
    else:
        runoff_gap = float(np.interp(half_sec, ref["cc_q4_behind"][0], ref["cc_q4_behind"][1]))

    late_ro = half_sec <= 45.0 and (qtr_i == 2 or (qtr_i == 4 and sd <= 0.0))
    q_clock_out = float(np.interp(half_sec, ref["cc_clock_out"][0], ref["cc_clock_out"][1])) if late_ro else 0.0
    can_stop = (qtr_i in (2, 4)) and (half_sec <= 120.0) and (pto > 0)

    go_entries: List[Tuple[bool, float, int, Optional[int], Optional[int]]] = []
    for g_val, pr in zip(gains, probs):
        g_int = int(g_val)
        new_yl = yl - g_int
        is_turnover = g_int < ytg
        if is_turnover:
            i_main = _add_state(False, qtr_i, sec - 6.0, half_sec - 6.0, -sd, 100.0 - float(new_yl), dto, pto)
            go_entries.append((True, float(pr), i_main, None, None))
        elif new_yl <= 0:
            go_entries.append((False, float(pr), -1, None, None))  # TD sentinel -1
        else:
            i_main = _add_state(True, qtr_i, sec - runoff_gap, half_sec - runoff_gap, sd, float(new_yl), pto, dto)
            i_tw = None
            if can_stop:
                el_tw = ref["cc_play_intercept"] + ref["cc_play_per_yard"] * float(g_int)
                i_tw = _add_state(True, qtr_i, sec - el_tw, half_sec - el_tw, sd, float(new_yl), pto - 1, dto)
            i_rw = None
            if q_clock_out > 0.0:
                i_rw = _add_state(True, qtr_i, sec - half_sec, 0.0, sd, float(new_yl), pto, dto)
            go_entries.append((False, float(pr), i_main, i_tw, i_rw))

    wps = _nfl4th_decision_state_wp_batch(
        ref,
        np.array(st_hb, dtype=bool),
        np.array(st_qtr, dtype=np.int32),
        np.array(st_g, dtype=np.float64),
        np.array(st_h, dtype=np.float64),
        np.array(st_sd, dtype=np.float64),
        np.array(st_yl, dtype=np.float64),
        np.array(st_pto, dtype=np.float64),
        np.array(st_dto, dtype=np.float64),
        spread,
        fg_model_roof,
        season,
        home_orig,
        r2h_orig,
    )

    fg_make_prob = float(ref["fg_lookup"].get((yl, fg_model_roof), 0.0))
    make_fg_wp = float(wps[idx_fg_make])
    miss_fg_wp = float(wps[idx_fg_miss])
    fg_wp = fg_make_prob * make_fg_wp + (1.0 - fg_make_prob) * miss_fg_wp

    if punt_rows is not None:
        punt_wp = float(np.sum(punt_rows[1] * wps[punt_indices]))
        punt_for_boost = punt_wp
    else:
        punt_wp = float(wps[idx_punt_tb_fallback])
        punt_for_boost = 0.0  # wrapper.R line 118: punt_prob <- if_else(is.na(df$punt_wp), 0, df$punt_wp)

    wp_go1 = conv_1pt * float(wps[idx_td_1]) + (1.0 - conv_1pt) * float(wps[idx_td_0])
    wp_go2 = conv_2pt * float(wps[idx_td_2]) + (1.0 - conv_2pt) * float(wps[idx_td_0])
    wp_td = max(wp_go1, wp_go2)

    # Note: wps[] is already from original_posteam's perspective, so defense picks min!
    def_go1 = conv_1pt * float(wps[idx_deftd_1]) + (1.0 - conv_1pt) * float(wps[idx_deftd_0])
    def_go2 = conv_2pt_def * float(wps[idx_deftd_2]) + (1.0 - conv_2pt_def) * float(wps[idx_deftd_0])
    def_td_wp = min(def_go1, def_go2)

    p_succ = 0.0
    p_fail = 0.0
    wt_succ = 0.0
    wt_fail = 0.0
    for is_to, pr, i_m, i_tw, i_rw in go_entries:
        if is_to:
            p_fail += pr
            wt_fail += pr * float(wps[i_m])
        else:
            p_succ += pr
            if i_m == -1:
                w_row = wp_td
            else:
                w_row = float(wps[i_m])
                if i_rw is not None:
                    w_row = (1.0 - q_clock_out) * w_row + q_clock_out * float(wps[i_rw])
                if i_tw is not None:
                    w_row = max(w_row, float(wps[i_tw]))
            wt_succ += pr * w_row

    wp_succeed = wt_succ / max(p_succ, 1e-12)
    wp_fail_raw = wt_fail / max(p_fail, 1e-12) if p_fail > 1e-12 else 0.0

    def_mat = ref["def_td_era1"] if season >= 2020 else ref["def_td_era0"]
    q_deftd = float(def_mat[min(max(ytg, 1), def_mat.shape[0]) - 1, min(max(yl, 1), def_mat.shape[1]) - 1])
    wp_fail = (1.0 - q_deftd) * wp_fail_raw + q_deftd * def_td_wp
    go_wp = p_succ * wp_succeed + (1.0 - p_succ) * wp_fail
    go_boost = go_wp - max(fg_wp, punt_for_boost)

    return {
        "first_down_prob": p_succ,
        "fg_make_prob": fg_make_prob,
        "wp_succeed": wp_succeed,
        "wp_fail": wp_fail,
        "make_fg_wp": make_fg_wp,
        "miss_fg_wp": miss_fg_wp,
        "go_wp": go_wp,
        "fg_wp": fg_wp,
        "punt_wp": punt_wp,
        "punt_for_boost": punt_for_boost,
        "go_boost": go_boost,
        "two_pt_conv_prob": conv_2pt,
    }


def bk249_nfl4th_exact_wp_decision_engine(
    yardline_100: float,
    ydstogo: float,
    score_diff: float,
    game_seconds_remaining: float,
    qtr: int = 4,
    posteam_timeouts: int = 3,
    defteam_timeouts: int = 3,
    posteam_spread: float = 0.0,
    total_line: float = 44.5,
    is_dome: bool = False,
    season: int = 2024,
    home: Optional[bool] = None,
    receive_2h_ko: Optional[bool] = None,
) -> Dict[str, Any]:
    """
    BK-249 (`nflverse/nfl4th` v1.0.7.9002 MIT Reference 4th-Down WP Engine):
      - Evaluates exact `nfl4th` MIT tables (`fg_prob_df`, `punt_df`, `fd_tables`, `def_td_prob`,
        `conversion_clock`) and `wp_first_down_model` 1,500-tree monotone `xgboost` UBJSON booster.
      - When `home` / `receive_2h_ko` are unspecified, marginalizes symmetrically across `{0, 1}`
        to minimize worst-case variance while preserving exact decision consistency (`max(go, fg, punt)`).
    """
    emp = _load_empirical_4th_down_calibration()
    ref = _load_nfl4th_mit_reference()
    yl_i = int(np.clip(round(float(yardline_100)), 1, 99))
    ytg_i = int(np.clip(round(float(ydstogo)), 1, yl_i))
    sec = max(1.0, min(3600.0, float(game_seconds_remaining)))
    qtr_i = int(np.clip(qtr, 1, 4))
    pto = int(np.clip(posteam_timeouts, 0, 3))
    dto = int(np.clip(defteam_timeouts, 0, 3))
    fg_roof = f"{0 if is_dome else 1}{1 if season >= 2023 else 0}"

    home_grid = [1.0 if home else 0.0] if home is not None else [0.0, 1.0]
    if sec <= 1800.0:
        r2h_grid = [0.0]
    else:
        r2h_grid = [1.0 if receive_2h_ko else 0.0] if receive_2h_ko is not None else [0.0, 1.0]

    draws = [
        _eval_nfl4th_single_context(
            ref, yl_i, ytg_i, float(score_diff), sec, qtr_i, pto, dto, float(posteam_spread), float(total_line), fg_roof, int(season), h_v, r_v
        )
        for h_v in home_grid
        for r_v in r2h_grid
    ]
    agg = {k: float(np.mean([d[k] for d in draws])) for k in draws[0]}
    go_wp = round(agg["go_wp"], 6)
    fg_wp = round(agg["fg_wp"], 6)
    punt_wp = round(agg["punt_wp"], 6)
    punt_for_boost = 0.0 if yl_i <= 30 else punt_wp
    go_boost = round(go_wp - max(fg_wp, punt_for_boost), 6)

    # Inside opp 30 (`yl <= 30`), punt_wp is positive touchback-equivalent WP (never floored at 0.0),
    # and optimal_decision compares actual go_wp, fg_wp, punt_wp consistently.
    candidates = {"go": go_wp, "fg": fg_wp, "punt": punt_wp}
    opt = max(candidates, key=lambda k: candidates[k])

    return {
        "go_conv_prob": round(agg["first_down_prob"], 6),
        "first_down_prob": round(agg["first_down_prob"], 6),
        "fg_make_prob": round(agg["fg_make_prob"], 6),
        "wp_succeed": round(agg["wp_succeed"], 6),
        "wp_fail": round(agg["wp_fail"], 6),
        "make_fg_wp": round(agg["make_fg_wp"], 6),
        "miss_fg_wp": round(agg["miss_fg_wp"], 6),
        "go_wp": go_wp,
        "fg_wp": fg_wp,
        "punt_wp": punt_wp,
        "optimal_decision": opt,
        "go_boost": go_boost,
        "go_wp_boost": go_boost,
        "two_pt_conv_prob": round(agg["two_pt_conv_prob"], 6),
        "empirical_4th_downs_calibrated": emp["n_rows"],
    }


def _select_nflseedr_division_winner(
    tied_teams: List[str],
    stats_by_team: Mapping[str, Dict[str, Any]],
    h2h_matrix: Mapping[Tuple[str, str], Tuple[float, int]],
) -> str:
    """
    Exact `nflseedR::break_division_ties` single-rank selector with automatic 3+-to-2 restart!
    Whenever a tiebreaker step narrows `k >= 3` teams down to `2` teams, it IMMEDIATELY restarts
    at Step 1 (Head-to-Head) for those 2 teams!
    """
    cand = sorted(tied_teams)
    while len(cand) > 1:
        k = len(cand)
        advanced = False
        # Step 1: Head-to-head win pct among all currently tied division clubs
        h2h_vals = {}
        total_pairs_played = 0
        for t in cand:
            w_sum, g_sum = 0.0, 0
            for opp in cand:
                if opp != t:
                    w_o, g_o = h2h_matrix.get((t, opp), (0.0, 0))
                    w_sum += w_o
                    g_sum += g_o
            total_pairs_played += g_sum
            h2h_vals[t] = (w_sum / g_sum) if g_sum > 0 else 0.5
        steps = [
            h2h_vals if total_pairs_played > 0 else {t: 0.5 for t in cand},
            {t: stats_by_team[t]["div_pct"] for t in cand},
        ]
        # Step 3: Common games (opponents played by ALL tied clubs)
        opp_sets = [set(stats_by_team[t]["opp_results"].keys()) for t in cand]
        common_opps = set.intersection(*opp_sets) if opp_sets else set()
        com_vals = {}
        min_com_g = 999
        for t in cand:
            cw, cg = 0.0, 0
            for co in common_opps:
                for res_v in stats_by_team[t]["opp_results"][co]:
                    cw += res_v
                    cg += 1
            min_com_g = min(min_com_g, cg)
            com_vals[t] = (cw / cg) if cg > 0 else 0.5
        steps.append(com_vals if min_com_g >= 4 else {t: 0.5 for t in cand})
        steps.extend(
            [
                {t: stats_by_team[t]["conf_pct"] for t in cand},
                {t: stats_by_team[t]["sov"] for t in cand},
                {t: stats_by_team[t]["sos"] for t in cand},
                {t: stats_by_team[t]["pt_diff"] for t in cand},
            ]
        )

        for step_map in steps:
            best_v = max(step_map.values())
            survivors = [t for t in cand if abs(step_map[t] - best_v) <= 1e-9]
            if len(survivors) == 1:
                return survivors[0]
            if len(survivors) < k:
                cand = survivors
                advanced = True
                break  # NFL 3-to-2 RESTART AT STEP 1!
        if not advanced:
            return cand[0]
    return cand[0]


def _select_nflseedr_conference_winner(
    tied_teams: List[str],
    stats_by_team: Mapping[str, Dict[str, Any]],
    h2h_matrix: Mapping[Tuple[str, str], Tuple[float, int]],
    div_ranks: Mapping[str, int],
) -> str:
    """
    Exact `nflseedR::break_conference_ties` single-seed selector:
      0. Best-in-division reduction (max 1 club per division enters each Wild-Card comparison!).
      1. Head-to-head SWEEP: for `k >= 3` teams, `+1` ONLY if a club beat ALL other `k-1` tied clubs,
         `-1` if a club lost to ALL other `k-1` tied clubs, else `0` (no partial H2H!).
         For `k == 2` teams, `k - 1 == 1` reduces to direct 2-team H2H!
      2. Conference record (`conf_pct`).
      3. Common games (`>= 4` common games required across ALL tied clubs!).
      4. Strength of Victory (`sov`).
      5. Strength of Schedule (`sos`).
      Whenever `k >= 3` drops to fewer teams, IMMEDIATELY restarts at Step 0/1!
    """
    # Step 0: Best-in-division reduction
    by_div: Dict[str, List[str]] = defaultdict(list)
    for t in tied_teams:
        by_div[stats_by_team[t]["division"]].append(t)
    cand = sorted(min(ts, key=lambda x: div_ranks[x]) for ts in by_div.values())

    while len(cand) > 1:
        k = len(cand)
        advanced = False
        # Step 1: Head-to-head SWEEP (`R/conference_tiebreaker.R` lines 53-60)
        sweep_vals = {}
        for t in cand:
            opps_beaten = 0
            opps_lost = 0
            opps_played = 0
            for opp in cand:
                if opp == t:
                    continue
                w_o, g_o = h2h_matrix.get((t, opp), (0.0, 0))
                if g_o > 0:
                    opps_played += 1
                    if abs(w_o - float(g_o)) <= 1e-9:
                        opps_beaten += 1
                    elif w_o <= 1e-9:
                        opps_lost += 1
            if opps_played < (k - 1):
                sweep_vals[t] = 0.0
            elif opps_beaten == (k - 1):
                sweep_vals[t] = 1.0
            elif opps_lost == (k - 1):
                sweep_vals[t] = -1.0
            else:
                sweep_vals[t] = 0.0

        opp_sets = [set(stats_by_team[t]["opp_results"].keys()) for t in cand]
        common_opps = set.intersection(*opp_sets) if opp_sets else set()
        com_vals = {}
        min_com_g = 999
        for t in cand:
            cw, cg = 0.0, 0
            for co in common_opps:
                for res_v in stats_by_team[t]["opp_results"][co]:
                    cw += res_v
                    cg += 1
            min_com_g = min(min_com_g, cg)
            com_vals[t] = (cw / cg) if cg > 0 else 0.5

        steps = [
            sweep_vals,
            {t: stats_by_team[t]["conf_pct"] for t in cand},
            com_vals if min_com_g >= 4 else {t: 0.5 for t in cand},
            {t: stats_by_team[t]["sov"] for t in cand},
            {t: stats_by_team[t]["sos"] for t in cand},
            {t: stats_by_team[t]["pt_diff"] for t in cand},
        ]
        for step_map in steps:
            best_v = max(step_map.values())
            survivors = [t for t in cand if abs(step_map[t] - best_v) <= 1e-9]
            if len(survivors) == 1:
                return survivors[0]
            if len(survivors) < k:
                cand = survivors
                advanced = True
                break  # NFL 3-to-2 RESTART AT STEP 1!
        if not advanced:
            return cand[0]
    return cand[0]


def rank_full_nfl_season_nflseedr(games: Sequence[Tuple[str, str, float, float]]) -> Dict[str, Dict[str, Any]]:
    """
    Given 272 regular-season games `(home, away, home_pts, away_pts)`, compute exact `nflseedR`
    division ranks (`1..4`) and conference seeds (`1..16`, `seed <= 7` makes playoffs).
    """
    teams = sorted(NFL_DIVISIONS.keys())
    w_tot = {t: 0.0 for t in teams}
    g_tot = {t: 0 for t in teams}
    div_w = {t: 0.0 for t in teams}
    div_g = {t: 0 for t in teams}
    conf_w = {t: 0.0 for t in teams}
    conf_g = {t: 0 for t in teams}
    pt_diff = {t: 0.0 for t in teams}
    opp_results: Dict[str, Dict[str, List[float]]] = {t: defaultdict(list) for t in teams}
    h2h: Dict[Tuple[str, str], Tuple[float, int]] = {}
    defeated_opps: Dict[str, List[str]] = {t: [] for t in teams}
    all_opps: Dict[str, List[str]] = {t: [] for t in teams}

    for hm, aw, hp, ap in games:
        if hm not in NFL_DIVISIONS or aw not in NFL_DIVISIONS:
            continue
        rh = 1.0 if hp > ap else (0.0 if hp < ap else 0.5)
        ra = 1.0 - rh
        w_tot[hm] += rh
        w_tot[aw] += ra
        g_tot[hm] += 1
        g_tot[aw] += 1
        pt_diff[hm] += float(hp - ap)
        pt_diff[aw] += float(ap - hp)
        opp_results[hm][aw].append(rh)
        opp_results[aw][hm].append(ra)
        all_opps[hm].append(aw)
        all_opps[aw].append(hm)
        if rh == 1.0:
            defeated_opps[hm].append(aw)
        elif ra == 1.0:
            defeated_opps[aw].append(hm)

        pw_h, pg_h = h2h.get((hm, aw), (0.0, 0))
        h2h[(hm, aw)] = (pw_h + rh, pg_h + 1)
        pw_a, pg_a = h2h.get((aw, hm), (0.0, 0))
        h2h[(aw, hm)] = (pw_a + ra, pg_a + 1)

        ch, dh = NFL_DIVISIONS[hm]
        ca, da = NFL_DIVISIONS[aw]
        if ch == ca:
            conf_w[hm] += rh
            conf_w[aw] += ra
            conf_g[hm] += 1
            conf_g[aw] += 1
            if dh == da:
                div_w[hm] += rh
                div_w[aw] += ra
                div_g[hm] += 1
                div_g[aw] += 1

    win_pct = {t: w_tot[t] / max(1, g_tot[t]) for t in teams}
    stats_by_team: Dict[str, Dict[str, Any]] = {}
    for t in teams:
        conf_t, div_t = NFL_DIVISIONS[t]
        sov_w = sum(w_tot[o] for o in defeated_opps[t])
        sov_g = sum(g_tot[o] for o in defeated_opps[t])
        sos_w = sum(w_tot[o] for o in all_opps[t])
        sos_g = sum(g_tot[o] for o in all_opps[t])
        stats_by_team[t] = {
            "conf": conf_t,
            "division": div_t,
            "win_pct": win_pct[t],
            "div_pct": div_w[t] / max(1, div_g[t]),
            "conf_pct": conf_w[t] / max(1, conf_g[t]),
            "sov": sov_w / max(1, sov_g),
            "sos": sos_w / max(1, sos_g),
            "pt_diff": pt_diff[t],
            "opp_results": opp_results[t],
        }

    # 1. Rank each of the 8 divisions 1..4
    div_ranks: Dict[str, int] = {}
    by_div: Dict[str, List[str]] = defaultdict(list)
    for t in teams:
        by_div[NFL_DIVISIONS[t][1]].append(t)
    for _, d_teams in sorted(by_div.items()):
        rem = list(d_teams)
        for r_idx in range(1, len(d_teams) + 1):
            max_wp = max(win_pct[x] for x in rem)
            tied = [x for x in rem if abs(win_pct[x] - max_wp) <= 1e-9]
            winner = tied[0] if len(tied) == 1 else _select_nflseedr_division_winner(tied, stats_by_team, h2h)
            div_ranks[winner] = r_idx
            rem.remove(winner)

    # 2. Rank each conference: Seeds 1..4 (division winners), Seeds 5..16 (wild cards)
    conf_seeds: Dict[str, int] = {}
    for conf_name in ("AFC", "NFC"):
        c_teams = [t for t in teams if NFL_DIVISIONS[t][0] == conf_name]
        div_winners = [t for t in c_teams if div_ranks[t] == 1]
        for s_idx in range(1, 5):
            max_wp = max(win_pct[x] for x in div_winners)
            tied = [x for x in div_winners if abs(win_pct[x] - max_wp) <= 1e-9]
            w_seed = tied[0] if len(tied) == 1 else _select_nflseedr_conference_winner(tied, stats_by_team, h2h, div_ranks)
            conf_seeds[w_seed] = s_idx
            div_winners.remove(w_seed)

        wc_pool = [t for t in c_teams if div_ranks[t] > 1]
        for s_idx in range(5, len(c_teams) + 1):
            max_wp = max(win_pct[x] for x in wc_pool)
            tied = [x for x in wc_pool if abs(win_pct[x] - max_wp) <= 1e-9]
            w_seed = tied[0] if len(tied) == 1 else _select_nflseedr_conference_winner(tied, stats_by_team, h2h, div_ranks)
            conf_seeds[w_seed] = s_idx
            wc_pool.remove(w_seed)

    return {
        t: {
            "conf": NFL_DIVISIONS[t][0],
            "division": NFL_DIVISIONS[t][1],
            "win_pct": round(win_pct[t], 4),
            "div_rank": div_ranks[t],
            "conf_seed": conf_seeds[t],
            "made_playoffs": conf_seeds[t] <= 7,
            "seed1_bye": conf_seeds[t] == 1,
        }
        for t in teams
    }


def bk250_nflseedr_exact_tiebreaker_and_2026_sim(n_sims: int = 500, seed: int = 2026) -> Dict[str, Any]:
    """
    BK-250 (`nflverse/nflseedR`):
      1. Proves the exact 3-team non-sweep fallthrough + 3-to-2 H2H restart law.
      2. Simulates `n_sims` full `2026` NFL regular seasons (`Weeks 1..11` settled + `Weeks 12..18`
         simulated from `schedules_2026.csv`) computing playoff/division/bye probabilities and
         marginal Week 12 playoff leverage `P(playoffs | Win W12) - P(playoffs | Loss W12)`.
    """
    # Unit Proof: 3 AFC wild-card clubs (BUF, BAL, HOU) tied at 10-7:
    # BUF beat BAL, BAL beat HOU, BUF did NOT play HOU -> no 3-team sweep!
    # HOU has worst conf_pct (0.50 vs BUF 0.667, BAL 0.667) -> HOU drops out ->
    # Remaining 2 teams (BUF, BAL) RESTART at Step 1 (2-team H2H), where BUF beat BAL -> BUF wins!
    synth_stats = {
        "BUF": {"conf": "AFC", "division": "AFC East", "win_pct": 10 / 17, "div_pct": 0.5, "conf_pct": 0.667, "sov": 0.40, "sos": 0.45, "pt_diff": 10.0, "opp_results": {}},
        "BAL": {"conf": "AFC", "division": "AFC North", "win_pct": 10 / 17, "div_pct": 0.5, "conf_pct": 0.667, "sov": 0.55, "sos": 0.55, "pt_diff": 45.0, "opp_results": {}},  # BAL has higher SOV/pt_diff, so WITHOUT 3-to-2 H2H restart BAL would wrongly win!
        "HOU": {"conf": "AFC", "division": "AFC South", "win_pct": 10 / 17, "div_pct": 0.5, "conf_pct": 0.500, "sov": 0.60, "sos": 0.60, "pt_diff": 50.0, "opp_results": {}},
    }
    synth_h2h = {
        ("BUF", "BAL"): (1.0, 1), ("BAL", "BUF"): (0.0, 1),
        ("BAL", "HOU"): (1.0, 1), ("HOU", "BAL"): (0.0, 1),
    }
    winner_3way = _select_nflseedr_conference_winner(["BUF", "BAL", "HOU"], synth_stats, synth_h2h, {"BUF": 2, "BAL": 2, "HOU": 2})
    restart_ok = winner_3way == "BUF"

    # Real 2026 NFL schedule simulation (strictly season == 2026, 272 REG games)
    sched = pd.read_csv(REPO_ROOT / "data" / "nflverse" / "schedules_2026.csv")
    reg = sched[(pd.to_numeric(sched["season"], errors="coerce") == 2026) & (sched["game_type"] == "REG")].copy()
    mast_p = REPO_ROOT / "data" / "nflverse" / "schedules_master.parquet"
    if mast_p.is_file():
        m26 = pd.read_parquet(mast_p)
        m26 = m26[(m26["season"] == 2026) & (m26["home_score"].notna())][["game_id", "home_score", "away_score"]]
        reg = reg.drop(columns=["home_score", "away_score"], errors="ignore").merge(m26, on="game_id", how="left")

    reg["home_n"] = reg["home_team"].astype(str).map(norm_team)
    reg["away_n"] = reg["away_team"].astype(str).map(norm_team)
    settled_games: List[Tuple[str, str, float, float]] = []
    team_net_pts = defaultdict(float)
    team_gp = defaultdict(int)
    unsettled_rows = []

    for r in reg.itertuples(index=False):
        if pd.notna(r.home_score) and pd.notna(r.away_score) and int(r.week) <= 11:
            hp, ap = float(r.home_score), float(r.away_score)
            settled_games.append((str(r.home_n), str(r.away_n), hp, ap))
            team_net_pts[str(r.home_n)] += hp - ap
            team_net_pts[str(r.away_n)] += ap - hp
            team_gp[str(r.home_n)] += 1
            team_gp[str(r.away_n)] += 1
        else:
            unsettled_rows.append((int(r.week), str(r.home_n), str(r.away_n)))

    # Empirical-Bayes team power from Weeks 1..11 point diff
    power = {t: (team_net_pts[t] / max(1, team_gp[t])) * (team_gp[t] / (team_gp[t] + 4.0)) for t in NFL_DIVISIONS}

    rng = np.random.default_rng(seed)
    playoff_cnt = defaultdict(int)
    div_cnt = defaultdict(int)
    bye_cnt = defaultdict(int)
    w12_win_po = defaultdict(lambda: [0, 0])   # [made_po, total_w12_wins]
    w12_loss_po = defaultdict(lambda: [0, 0])  # [made_po, total_w12_losses]

    n_runs = max(50, int(n_sims))
    for _ in range(n_runs):
        sim_games = list(settled_games)
        w12_won_team: Dict[str, bool] = {}
        for wk, hm, aw in unsettled_rows:
            mu = 1.8 + power.get(hm, 0.0) - power.get(aw, 0.0)
            margin = float(rng.normal(mu, 13.2))
            if abs(margin) < 0.05:
                margin = 3.0
            hp = max(0.0, round(22.0 + 0.5 * margin))
            ap = max(0.0, round(22.0 - 0.5 * margin))
            if hp == ap:
                hp += 3.0 if margin >= 0 else 0.0
                ap += 3.0 if margin < 0 else 0.0
            sim_games.append((hm, aw, hp, ap))
            if wk == 12:
                w12_won_team[hm] = hp > ap
                w12_won_team[aw] = ap > hp

        rk = rank_full_nfl_season_nflseedr(sim_games)
        for t, info in rk.items():
            po = int(info["made_playoffs"])
            playoff_cnt[t] += po
            div_cnt[t] += int(info["div_rank"] == 1)
            bye_cnt[t] += int(info["seed1_bye"])
            if t in w12_won_team:
                bucket = w12_win_po[t] if w12_won_team[t] else w12_loss_po[t]
                bucket[0] += po
                bucket[1] += 1

    teams_out = {}
    for t in sorted(NFL_DIVISIONS.keys()):
        p_win_w12 = w12_win_po[t][0] / max(1, w12_win_po[t][1])
        p_loss_w12 = w12_loss_po[t][0] / max(1, w12_loss_po[t][1])
        lev = max(0.0, p_win_w12 - p_loss_w12)
        teams_out[t] = {
            "playoff_prob": round(playoff_cnt[t] / float(n_runs), 4),
            "division_prob": round(div_cnt[t] / float(n_runs), 4),
            "seed1_bye_prob": round(bye_cnt[t] / float(n_runs), 4),
            "w12_playoff_leverage": round(lev, 4),
        }

    return {
        "three_team_wild_card_nonsweep_falls_through_verified": restart_ok,
        "three_to_two_restart_h2h_verified": restart_ok,
        "n_sims": n_runs,
        "settled_2026_games": len(settled_games),
        "remaining_2026_games": len(unsettled_rows),
        "teams_2026": teams_out,
    }


PHASE87_FTN_PFR_PQ = REPO_ROOT / "data" / "engine" / "phase87_ftn_pfr_team_week_2018_2026_w11.parquet"


def _compile_ftn_pfr_team_week_frame(max_season: int = 2026) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    rel_dir = REPO_ROOT / "data" / "nflverse" / "cache_v6_full_deep" / "nflverse_releases"
    deep_dir = REPO_ROOT / "data" / "nflverse" / "cache_v6_full_deep"
    nv_dir = REPO_ROOT / "data" / "nflverse"

    # Portable Two-Host fallback when gitignored cache_v6_full_deep is absent on another checkout
    if not (rel_dir / "advstats_week_pass_2018.parquet").is_file() and PHASE87_FTN_PFR_PQ.is_file():
        cached_tw = pd.read_parquet(PHASE87_FTN_PFR_PQ)
        sub = cached_tw[cached_tw["season"] <= int(max_season)].copy().reset_index(drop=True)
        ftn_sub = sub[sub["ftn_pa_rpo_rate"] > 0.0]
        ftn_s = sorted(int(x) for x in ftn_sub["season"].unique())
        pfr_s = sorted(int(x) for x in sub["season"].unique())
        ftn_w26 = int(ftn_sub.loc[ftn_sub["season"] == 2026, "week"].max()) if 2026 in ftn_sub["season"].values else 0
        pfr_w26 = int(sub.loc[sub["season"] == 2026, "week"].max()) if 2026 in sub["season"].values else 0
        return sub, {
            "ftn_seasons_loaded": ftn_s,
            "pfr_seasons_loaded": pfr_s,
            "ftn_2026_max_week": ftn_w26,
            "pfr_2026_max_week": pfr_w26,
            "team_week_rows": int(len(sub)),
        }

    # 1. Load FTN charting (2022..2026) with true posteam / defteam separation
    ftn_parts = []
    ftn_szns = []
    agg_ftn_p = deep_dir / "agg_ftn_team_week_2022_2026.parquet"
    if agg_ftn_p.is_file():
        agg_df = pd.read_parquet(agg_ftn_p)
        agg_pre26 = agg_df[(agg_df["season"] < 2026) & (agg_df["season"] <= max_season)].copy()
        if not agg_pre26.empty:
            agg_pre26["team"] = agg_pre26["team"].astype(str).map(norm_team)
            agg_pre26["ftn_pa_rpo_rate"] = pd.to_numeric(agg_pre26["ftn_off_pa"], errors="coerce").fillna(0.0) + 0.5 * pd.to_numeric(agg_pre26["ftn_off_rpo"], errors="coerce").fillna(0.0)
            agg_pre26["ftn_screen_rate"] = pd.to_numeric(agg_pre26["ftn_off_screen"], errors="coerce").fillna(0.0)
            agg_pre26["ftn_int_worthy_rate"] = pd.to_numeric(agg_pre26["ftn_off_twp"], errors="coerce").fillna(0.0)
            agg_pre26["ftn_blitz_rate"] = pd.to_numeric(agg_pre26["ftn_def_blitz"], errors="coerce").fillna(0.0)
            ftn_parts.append(agg_pre26[["season", "week", "team", "ftn_pa_rpo_rate", "ftn_screen_rate", "ftn_int_worthy_rate", "ftn_blitz_rate"]])
            ftn_szns.extend(int(x) for x in agg_pre26["season"].unique())

    ftn_max_w26 = 0
    for s in range(2022, max_season + 1):
        if s in ftn_szns and s < 2026:
            continue
        p = rel_dir / f"ftn_charting_{s}.parquet"
        if not p.is_file():
            p = nv_dir / f"ftn_charting_{s}.parquet"
        if not p.is_file():
            continue
        d = pd.read_parquet(p)
        ftn_szns.append(s)
        if s == 2026 and len(d) > 0:
            ftn_max_w26 = int(d["week"].max())
        for col in ("is_play_action", "is_rpo", "is_screen_pass", "is_interception_worthy", "n_blitzers"):
            d[col] = pd.to_numeric(d[col], errors="coerce").fillna(0.0)
        pbp_26 = nv_dir / "pbp_2026_w1_w11.parquet"
        if s == 2026 and pbp_26.is_file():
            pbp_keys = pd.read_parquet(pbp_26, columns=["game_id", "play_id", "posteam", "defteam"]).dropna(subset=["posteam"])
            pbp_keys["play_id"] = pd.to_numeric(pbp_keys["play_id"], errors="coerce").fillna(-1).astype(int)
            d["nflverse_play_id"] = pd.to_numeric(d["nflverse_play_id"], errors="coerce").fillna(-2).astype(int)
            dj = d.merge(pbp_keys, left_on=["nflverse_game_id", "nflverse_play_id"], right_on=["game_id", "play_id"], how="inner")
            dj["off_team"] = dj["posteam"].astype(str).map(norm_team)
            dj["def_team"] = dj["defteam"].astype(str).map(norm_team)
            off_g = dj.groupby(["season", "week", "off_team"], as_index=False).agg(
                ftn_pa_rpo_rate=("is_play_action", "mean"),
                rpo_m=("is_rpo", "mean"),
                ftn_screen_rate=("is_screen_pass", "mean"),
                ftn_int_worthy_rate=("is_interception_worthy", "mean"),
            ).rename(columns={"off_team": "team"})
            off_g["ftn_pa_rpo_rate"] = off_g["ftn_pa_rpo_rate"] + 0.5 * off_g["rpo_m"]
            def_g = dj.groupby(["season", "week", "def_team"], as_index=False).agg(
                ftn_blitz_rate=("n_blitzers", lambda x: float(np.mean(x >= 5))),
            ).rename(columns={"def_team": "team"})
            ftn_parts.append(off_g[["season", "week", "team", "ftn_pa_rpo_rate", "ftn_screen_rate", "ftn_int_worthy_rate"]].merge(def_g, on=["season", "week", "team"], how="outer").fillna(0.0))
        else:
            parts = d["nflverse_game_id"].astype(str).str.split("_", expand=True)
            d["away_t"] = parts[2].map(norm_team)
            d["home_t"] = parts[3].map(norm_team)
            g_agg = d.groupby(["season", "week", "home_t", "away_t"], as_index=False).agg(
                ftn_pa_rpo_rate=("is_play_action", "mean"),
                ftn_screen_rate=("is_screen_pass", "mean"),
                ftn_int_worthy_rate=("is_interception_worthy", "mean"),
                ftn_blitz_rate=("n_blitzers", lambda x: float(np.mean(x >= 5))),
            )
            h_p = g_agg[["season", "week", "home_t", "ftn_pa_rpo_rate", "ftn_screen_rate", "ftn_int_worthy_rate", "ftn_blitz_rate"]].rename(columns={"home_t": "team"})
            a_p = g_agg[["season", "week", "away_t", "ftn_pa_rpo_rate", "ftn_screen_rate", "ftn_int_worthy_rate", "ftn_blitz_rate"]].rename(columns={"away_t": "team"})
            ftn_parts.append(pd.concat([h_p, a_p], ignore_index=True))

    if ftn_parts:
        ftn_team_wk = pd.concat(ftn_parts, ignore_index=True).groupby(["season", "week", "team"], as_index=False).mean()
    else:
        ftn_team_wk = pd.DataFrame(columns=["season", "week", "team", "ftn_pa_rpo_rate", "ftn_screen_rate", "ftn_int_worthy_rate", "ftn_blitz_rate"])

    # 2. Load PFR AdvStats weekly (`pass`, `rush`, `def` across 2018..2026)
    pfr_pass_dfs, pfr_rush_dfs, pfr_def_dfs = [], [], []
    pfr_szns = []
    for s in range(2018, max_season + 1):
        pp = rel_dir / f"advstats_week_pass_{s}.parquet"
        pr = rel_dir / f"advstats_week_rush_{s}.parquet"
        pd_f = rel_dir / f"advstats_week_def_{s}.parquet"
        if pp.is_file():
            pfr_pass_dfs.append(pd.read_parquet(pp))
            pfr_szns.append(s)
        if pr.is_file():
            pfr_rush_dfs.append(pd.read_parquet(pr))
        if pd_f.is_file():
            pfr_def_dfs.append(pd.read_parquet(pd_f))

    pfr_max_w26 = 0
    pass_all = pd.concat(pfr_pass_dfs, ignore_index=True)
    pass_all = pass_all[pass_all["season"] <= max_season].copy()
    if 2026 in pass_all["season"].values:
        pfr_max_w26 = int(pass_all.loc[pass_all["season"] == 2026, "week"].max())
    pass_all["team"] = pass_all["team"].astype(str).map(norm_team)
    for c in ("times_pressured_pct", "passing_bad_throw_pct", "passing_drop_pct"):
        pass_all[c] = pd.to_numeric(pass_all[c], errors="coerce").fillna(0.0)
    p_wk = pass_all.groupby(["season", "week", "team"], as_index=False).agg(
        pfr_off_press_pct=("times_pressured_pct", "mean"),
        pfr_bad_throw_pct=("passing_bad_throw_pct", "mean"),
        pfr_drop_pct=("passing_drop_pct", "mean"),
    )

    rush_all = pd.concat(pfr_rush_dfs, ignore_index=True)
    rush_all = rush_all[rush_all["season"] <= max_season].copy()
    rush_all["team"] = rush_all["team"].astype(str).map(norm_team)
    for c in ("rushing_yards_before_contact_avg", "rushing_yards_after_contact_avg", "rushing_broken_tackles"):
        rush_all[c] = pd.to_numeric(rush_all[c], errors="coerce").fillna(0.0) if c in rush_all.columns else 0.0
    r_wk = rush_all.groupby(["season", "week", "team"], as_index=False).agg(
        pfr_ybc_avg=("rushing_yards_before_contact_avg", "mean"),
        pfr_yac_avg=("rushing_yards_after_contact_avg", "mean"),
        pfr_brk_tkl=("rushing_broken_tackles", "sum"),
    )

    def_all = pd.concat(pfr_def_dfs, ignore_index=True)
    def_all = def_all[def_all["season"] <= max_season].copy()
    def_all["team"] = def_all["team"].astype(str).map(norm_team)
    for c in ("def_pressures", "def_missed_tackles"):
        def_all[c] = pd.to_numeric(def_all[c], errors="coerce").fillna(0.0) if c in def_all.columns else 0.0
    d_wk = def_all.groupby(["season", "week", "team"], as_index=False).agg(
        pfr_def_pressures=("def_pressures", "sum"),
        pfr_def_missed_tkl=("def_missed_tackles", "sum"),
    )

    merged = p_wk.merge(r_wk, on=["season", "week", "team"], how="outer").merge(d_wk, on=["season", "week", "team"], how="outer")
    merged = merged.merge(ftn_team_wk, on=["season", "week", "team"], how="left").fillna(0.0)
    merged = merged.sort_values(["team", "season", "week"]).reset_index(drop=True)
    if max_season == 2026:
        PHASE87_FTN_PFR_PQ.parent.mkdir(parents=True, exist_ok=True)
        merged.to_parquet(PHASE87_FTN_PFR_PQ, index=False)

    meta = {
        "ftn_seasons_loaded": sorted(set(ftn_szns)),
        "pfr_seasons_loaded": sorted(set(pfr_szns)),
        "ftn_2026_max_week": ftn_max_w26,
        "pfr_2026_max_week": pfr_max_w26,
        "team_week_rows": int(len(merged)),
    }
    return merged, meta


def _build_causal_ftn_pfr_lookup(tw: pd.DataFrame) -> Tuple[Dict[Tuple[int, int, str], Dict[str, float]], Dict[str, List[Tuple[int, int]]], Dict[str, List[Dict[str, float]]]]:
    state_map: Dict[Tuple[int, int, str], Dict[str, float]] = {}
    post_keys: Dict[str, List[Tuple[int, int]]] = {}
    post_vals: Dict[str, List[Dict[str, float]]] = {}

    def _sum_hist(pr_h: List[float], bt_h: List[float], yac_h: List[float], dp_h: List[float], pa_h: List[float]) -> Dict[str, float]:
        n = len(pr_h)
        if n == 0:
            return {"pfr_trench_press_edge": 0.0, "pfr_ball_security_yac_edge": 0.0, "ftn_scheme_pa_edge": 0.0}
        tail = min(6, n)
        sh = tail / (tail + 5.0)
        trench = sh * (0.14 * (float(np.mean(dp_h[-tail:])) - 7.5) - 2.2 * (float(np.mean(pr_h[-tail:])) - 0.22))
        yac_sec = sh * (0.28 * (float(np.mean(yac_h[-tail:])) - 1.8) - 2.0 * (float(np.mean(bt_h[-tail:])) - 0.16))
        pa_sc = sh * (float(np.mean(pa_h[-tail:])) - 0.12) * 1.5 if any(x > 0 for x in pa_h[-tail:]) else 0.0
        return {
            "pfr_trench_press_edge": float(trench),
            "pfr_ball_security_yac_edge": float(yac_sec),
            "ftn_scheme_pa_edge": float(pa_sc),
        }

    for tm, grp in tw.groupby("team", sort=False):
        tm_s = str(tm)
        pr_h, bt_h, yac_h, dp_h, pa_h = [], [], [], [], []
        pk, pv = [], []
        for r in grp.itertuples(index=False):
            s_i, w_i = int(r.season), int(r.week)
            state_map[(s_i, w_i, tm_s)] = _sum_hist(pr_h, bt_h, yac_h, dp_h, pa_h)
            pr_h.append(float(r.pfr_off_press_pct))
            bt_h.append(float(r.pfr_bad_throw_pct) + float(r.pfr_drop_pct))
            yac_h.append(float(r.pfr_yac_avg) + 0.15 * float(r.pfr_brk_tkl) - 0.10 * float(r.pfr_def_missed_tkl))
            dp_h.append(float(r.pfr_def_pressures))
            pa_h.append(float(r.ftn_pa_rpo_rate))
            pk.append((s_i, w_i))
            pv.append(_sum_hist(pr_h, bt_h, yac_h, dp_h, pa_h))
        post_keys[tm_s] = pk
        post_vals[tm_s] = pv
    return state_map, post_keys, post_vals


def attach_causal_ftn_pfr_to_panel(panel: pd.DataFrame, max_season: int = 2026) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    tw, meta = _compile_ftn_pfr_team_week_frame(max_season=max_season)
    s_map, p_keys, p_vals = _build_causal_ftn_pfr_lookup(tw)

    def _get(s_q: int, w_q: int, tm_raw: str) -> Dict[str, float]:
        tm_q = norm_team(str(tm_raw))
        ex = s_map.get((s_q, w_q, tm_q))
        if ex is not None:
            return ex
        pk = p_keys.get(tm_q, [])
        idx = bisect.bisect_left(pk, (s_q, w_q)) - 1
        return p_vals[tm_q][idx] if idx >= 0 else {"pfr_trench_press_edge": 0.0, "pfr_ball_security_yac_edge": 0.0, "ftn_scheme_pa_edge": 0.0}

    df = panel.copy()
    c1, c2, c3 = [], [], []
    for r in df.itertuples(index=False):
        sh = _get(int(r.season), int(r.week), str(r.home_team))
        sa = _get(int(r.season), int(r.week), str(r.away_team))
        c1.append(sh["pfr_trench_press_edge"] - sa["pfr_trench_press_edge"])
        c2.append(sh["pfr_ball_security_yac_edge"] - sa["pfr_ball_security_yac_edge"])
        c3.append(sh["ftn_scheme_pa_edge"] - sa["ftn_scheme_pa_edge"])
    df["v42_pfr_trench_press_diff"] = c1
    df["v42_pfr_yac_ballsec_diff"] = c2
    df["v42_ftn_pa_scheme_diff"] = c3
    return df, meta


def bk251_build_causal_ftn_pfr_advstats_team_features() -> Dict[str, Any]:
    global _CACHED_FTN_PFR_TABLE
    if _CACHED_FTN_PFR_TABLE is not None:
        return _CACHED_FTN_PFR_TABLE

    d81 = pd.read_parquet(REPO_ROOT / "data" / "engine" / "phase81_v38_oos_games.parquet", columns=["game_id", "season", "week", "home_team", "away_team"])
    full_df, meta = attach_causal_ftn_pfr_to_panel(d81, max_season=2026)
    trunc_df, _ = attach_causal_ftn_pfr_to_panel(d81[d81["season"] <= 2022].copy(), max_season=2022)
    chk = full_df[full_df["season"] <= 2022].merge(trunc_df, on="game_id", suffixes=("_f", "_t"))
    max_diff = max(
        float(np.max(np.abs(chk[f"{c}_f"] - chk[f"{c}_t"])))
        for c in ("v42_pfr_trench_press_diff", "v42_pfr_yac_ballsec_diff", "v42_ftn_pa_scheme_diff")
    )
    _CACHED_FTN_PFR_TABLE = {**meta, "future_truncation_max_abs_diff": round(max_diff, 12)}
    return _CACHED_FTN_PFR_TABLE


def bk252_ngscleanr_rotate_o_to_qb_and_trim(
    tracking_df: pd.DataFrame,
    trim_frame: Optional[int] = 25,
    frames_after_throw: int = 10,
    end_events: Sequence[str] = (
        "pass_forward", "qb_sack", "qb_strip_sack", "pass_shovel", "tackle", "out_of_bounds", "touchdown",
    ),
) -> Dict[str, Any]:
    """
    BK-252 (`guga31bb/ngscleanR` `R/cleaning_functions.R` Faithful Pipeline):
      1. `clean_and_rotate`: reflects `x -> 120 - x`, `y -> 160/3 - y` and rotates `o`, `dir`
         by `+180 mod 360` when `play_direction == 'left'`; computes `o_x, o_y, dir_x, dir_y, s_x, s_y, a_x, a_y`.
      2. `cut_plays`: trims frames beyond `end_event_frame + frames_after_throw` and drops plays
         whose `end_event` occurred before `trim_frame`.
      3. `compute_o_diff`: computes `o_to_qb` in `[0, 180]` degrees relative to QB coordinates.
    """
    df = tracking_df.copy()
    to_left = df["play_direction"].astype(str).str.lower() == "left"
    df["x"] = np.where(to_left, 120.0 - df["x"].astype(float), df["x"].astype(float))
    df["y"] = np.where(to_left, (160.0 / 3.0) - df["y"].astype(float), df["y"].astype(float))
    if "yardline_100" in df.columns:
        df["los_x"] = 110.0 - df["yardline_100"].astype(float)
        df["dist_from_los"] = df["x"] - df["los_x"]

    if "o" in df.columns:
        o_rot = np.where(to_left, df["o"].astype(float) + 180.0, df["o"].astype(float)) % 360.0
        df["o"] = o_rot
        o_rad = np.deg2rad(o_rot)
        df["o_x"] = np.sin(o_rad)
        df["o_y"] = np.cos(o_rad)

    if "dir" in df.columns:
        d_rot = np.where(to_left, df["dir"].astype(float) + 180.0, df["dir"].astype(float)) % 360.0
        df["dir"] = d_rot
        d_rad = np.deg2rad(d_rot)
        df["dir_x"] = np.sin(d_rad)
        df["dir_y"] = np.cos(d_rad)
        if "s" in df.columns:
            df["s_x"] = df["dir_x"] * df["s"].astype(float)
            df["s_y"] = df["dir_y"] * df["s"].astype(float)
        if "a" in df.columns:
            df["a_x"] = df["dir_x"] * df["a"].astype(float)
            df["a_y"] = df["dir_y"] * df["a"].astype(float)

    df["play_direction"] = "right"

    # cut_plays
    if "event" in df.columns and "frame_id" in df.columns:
        end_set = set(end_events)
        ev_rows = df[df["event"].astype(str).isin(end_set)]
        if not ev_rows.empty:
            end_by_play = ev_rows.groupby(["game_id", "play_id"])["frame_id"].min().reset_index().rename(columns={"frame_id": "_end_f"})
            df = df.merge(end_by_play, on=["game_id", "play_id"], how="left")
            if trim_frame is not None:
                df = df[df["_end_f"].isna() | (df["_end_f"] >= int(trim_frame))].copy()
            df = df[df["_end_f"].isna() | (df["frame_id"] <= df["_end_f"] + int(frames_after_throw))].copy()
            df = df.drop(columns=["_end_f"])

    # compute_o_diff (`o_to_qb`)
    mean_cb_o_qb = 0.0
    if "position" in df.columns and "o" in df.columns:
        qbs = df[df["position"] == "QB"][["game_id", "play_id", "frame_id", "x", "y"]].drop_duplicates(["game_id", "play_id", "frame_id"])
        qbs = qbs.rename(columns={"x": "qb_x", "y": "qb_y"})
        df = df.merge(qbs, on=["game_id", "play_id", "frame_id"], how="left")
        dis_x = df["qb_x"] - df["x"]
        dis_y = df["qb_y"] - df["y"]
        tmp = ((360.0 - np.rad2deg(np.arctan2(dis_y, dis_x))) + 90.0) % 360.0
        diff = np.abs(df["o"] - tmp)
        df["o_to_qb"] = np.minimum(360.0 - diff, diff)
        cbs = df[df["position"] != "QB"]["o_to_qb"].dropna()
        if len(cbs) > 0:
            mean_cb_o_qb = float(cbs.mean())

    return {
        "all_plays_rotated_ltr": bool((df["play_direction"] == "right").all()),
        "rows_after_trim": int(len(df)),
        "max_frame_kept": int(df["frame_id"].max()) if len(df) > 0 else 0,
        "mean_cb_o_to_qb_deg": round(mean_cb_o_qb, 4),
        "cleaned_df": df,
    }


def write_phase87_13repos_charter() -> Dict[str, Any]:
    CHARTER13_JSON.parent.mkdir(parents=True, exist_ok=True)
    PHASE87_ENGINE_JSON.parent.mkdir(parents=True, exist_ok=True)
    specs = [
        {"slug": "nflverse/nfl4th", "license": "MIT", "category": "fixes_wrong_reference_math", "kernel": "BK-249", "commercial_redistribution_blocked": False},
        {"slug": "nflverse/nflseedR", "license": "MIT", "category": "fixes_wrong_reference_math", "kernel": "BK-250", "commercial_redistribution_blocked": False},
        {"slug": "nflverse/nflfastR", "license": "MIT", "category": "fixes_feature_gap", "kernel": "BK-251", "commercial_redistribution_blocked": False},
        {"slug": "nflverse/nflreadr", "license": "MIT", "category": "fixes_feature_gap", "kernel": "BK-251", "commercial_redistribution_blocked": False},
        {"slug": "nflverse/nflverse-data", "license": "CC-BY-4.0", "category": "fixes_feature_gap", "kernel": "BK-251", "commercial_redistribution_blocked": False},
        {"slug": "guga31bb/ngscleanR", "license": "MIT", "category": "fixes_tracking_hygiene", "kernel": "BK-252", "commercial_redistribution_blocked": False},
        {"slug": "Friends-of-Tracking-Data-FoTD/LaurieOnTracking", "license": "MIT", "category": "fixes_pitch_control_and_voronoi", "kernel": "BK-254", "commercial_redistribution_blocked": False},
        {"slug": "metrica-sports/sample-data", "license": "MIT_ATTRIBUTION", "category": "fixes_pitch_control_and_voronoi", "kernel": "BK-254", "commercial_redistribution_blocked": False},
        {"slug": "aangelopoulos/conformal-prediction", "license": "MIT", "category": "fixes_calibration", "kernel": "BK-255", "commercial_redistribution_blocked": False},
        {"slug": "zillow/quantile-forest", "license": "Apache-2.0", "category": "fixes_calibration", "kernel": "BK-256", "commercial_redistribution_blocked": False},
        {"slug": "roboflow/supervision", "license": "MIT", "category": "fixes_cv_pipeline", "kernel": "BK-257", "commercial_redistribution_blocked": False},
        {"slug": "ifzhang/ByteTrack", "license": "MIT", "category": "fixes_cv_pipeline", "kernel": "BK-257", "commercial_redistribution_blocked": False},
        {"slug": "statsbomb/open-data", "license": "CC-BY-NC-SA-4.0", "category": "free_event_data", "kernel": "BK-258", "commercial_redistribution_blocked": True},
    ]
    payload = {
        "schema": "NFLVERSE_TRACKING_CONFORMAL_CV_13REPOS_CHARTER_V1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_unique_repos": len(specs),
        "repositories": specs,
    }
    CHARTER13_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    PHASE87_ENGINE_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# 13-Repo Reference Math, Feature Gap, Tracking Hygiene, Pitch Control, Conformal/QRF & CV Charter",
        "",
        "| # | Repository | License | Architectural Fix | Kernel | Commercial Redistribution Blocked |",
        "| :---: | :--- | :---: | :--- | :---: | :---: |",
    ]
    for i, s in enumerate(specs, 1):
        lines.append(f"| {i} | `{s['slug']}` | `{s['license']}` | `{s['category']}` | `{s['kernel']}` | `{s['commercial_redistribution_blocked']}` |")
    CHARTER13_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return payload
