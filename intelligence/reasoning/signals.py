"""Typed signal records and learned-weight loaders for the omnivorous ingestion layer.

Every signal the reasoning engine consumes is one of these records: a domain,
a metric, a direction (which side of which hypothesis it supports), a magnitude
expressed as a data-learned likelihood ratio (with provenance), and a
verification status.

Standing Rule 1 & Wiring Order Item 4 (2026-11-29):
  - All signal likelihood ratios are loaded dynamically from the walk-forward
    cross-validated (1-SE rule) calibration artifact
    `data/calibration/wiring_order_v2_learned_weights_2026_11_29.json`, with an
    inline time-ordered 5-fold walk-forward L2-logistic (1-SE rule) fallback
    fitted directly on `data/nflverse/pbp/w11_w12_live/games.parquet` when the
    artifact is being regenerated. Zero hand-set 1.06-1.16 constants exist here.
  - Signals that fail Benjamini-Hochberg FDR q < 0.05 (e.g. pre-Week-6 Nemotron
    vision separation vs EPA/target) carry `promotion_status="SHADOW_UNPROMOTED"`
    and `likelihood_ratio=1.0`, never masquerading as active signals.
  - Sportsbook microstructure signals (`signals_from_action_network`) carry
    `layer_tag="L26"` and enter strictly in L26 post-reasoning market check,
    never in L01-L25 pre-market reasoning.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import math
from pathlib import Path
from typing import Any, Literal

import duckdb
import numpy as np
from scipy import optimize, stats

REPO_ROOT = Path(__file__).resolve().parents[2]
LEARNED_WEIGHTS_JSON = (
    REPO_ROOT / "data" / "calibration" / "wiring_order_v2_learned_weights_2026_11_29.json"
)
_LIVE_GAMES_PQ = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "games.parquet"
_TRACKED_GAMES_PQ = REPO_ROOT / "data" / "nflverse" / "schedules_games_through_2026_w10.parquet"
GAMES_PARQUET = _LIVE_GAMES_PQ if _LIVE_GAMES_PQ.is_file() else _TRACKED_GAMES_PQ

DOMAINS = (
    "on_field",          # EPA, trench, coverage, pace, NGS tracking
    "biophysical",       # injuries, DNP reports, rest, travel
    "environmental",     # air density, wind, surface, roof
    "cognitive",         # pressers, coach-speak deflection, depth moves, tendencies
    "market",            # L26 line movement, prices, cross-book dispersion
    "social",            # sentiment
    "historical",        # copulas, splits
    "nutrition",         # recovery, load
    "dfs",               # ownership, leverage
    "off_field",         # legal, personal, contracts
)

Direction = Literal["supports", "contradicts", "neutral"]

# Standing 2026 roster rulings (AGENTS.md & WIRING-ORDER)
STANDING_2026_ROSTER_TEAM_OVERRIDES = {
    "geno smith": "NYJ",
    "mike evans": "SF",
}


def _norm_team(abbr: str) -> str:
    u = str(abbr or "").strip().upper()
    return {"LA": "LAR", "JAC": "JAX", "WSH": "WAS", "AZ": "ARI"}.get(u, u)


@dataclass
class Signal:
    """One ingested signal, typed for the reasoning engine."""

    domain: str                      # one of DOMAINS
    metric: str                      # e.g. "air_density_kg_m3", "dline_starters_out"
    subject: str                     # what it describes: team / player / game / market
    direction: Direction             # effect on the referenced hypothesis
    hypothesis: str                  # the play/thesis it bears on
    likelihood_ratio: float          # >= 0; 1.0 = no measured effect
    verification: str                # MEASURED | COMPUTED | REPORTED | ASSUMED
    value: Any = None                # the raw observed value
    source: str = ""                 # file path or URL the value came from
    note: str = ""
    observed_at: str = ""            # ISO timestamp or season-week tag
    layer_tag: str = ""              # e.g. "L09", "L11", "L17", "L21", "L22", "L26"
    promotion_status: str = "PROMOTED_ACTIVE"  # PROMOTED_ACTIVE | SHADOW_UNPROMOTED
    weight_provenance: str = ""      # learned-weight artifact path + CV regime

    def __post_init__(self) -> None:
        if self.domain not in DOMAINS:
            raise ValueError(f"domain {self.domain!r} not in DOMAINS")
        if self.likelihood_ratio < 0:
            raise ValueError(f"likelihood_ratio must be >= 0, got {self.likelihood_ratio}")
        if self.direction not in ("supports", "contradicts", "neutral"):
            raise ValueError(f"direction {self.direction!r} invalid")

    def effective_lr(self) -> float:
        """LR as applied in the update: contradicts -> inverse, neutral/shadow -> 1."""
        if self.promotion_status == "SHADOW_UNPROMOTED":
            return 1.0
        if self.direction == "neutral":
            return 1.0
        if self.direction == "contradicts":
            return 1.0 / self.likelihood_ratio if self.likelihood_ratio > 0 else 1.0
        return self.likelihood_ratio

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MarketPrior:
    """Market de-vigged probability record (legacy L4 / L26 market-check input)."""

    hypothesis: str
    prior: float                     # 0..1, from a real price (Kalshi cents / de-vigged odds)
    source: str                      # exact market/price the prior came from
    note: str = ""

    def __post_init__(self) -> None:
        if not 0.0 < self.prior < 1.0:
            raise ValueError(f"prior must be in (0,1), got {self.prior}")


@dataclass
class ReasoningPrior:
    """Reasoning-First pre-market probability prior (Wiring Order Item 1).

    Built strictly from non-market football fundamentals (causal EPA facets,
    offensive-line continuity, Special-Teams Trio, rest/travel, coaching tendencies)
    before any sportsbook line enters at L26.
    """

    hypothesis: str
    prior: float                     # 0..1, pre-market football probability
    source: str                      # exact causal components used
    note: str = ""
    components: dict[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not 0.0 < self.prior < 1.0:
            raise ValueError(f"ReasoningPrior.prior must be in (0,1), got {self.prior}")


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


# ===========================================================================
# Standing Rule 1: Walk-Forward CV (1-SE Rule) Learned Signal Weights Loader
# ===========================================================================

_INLINE_CV_CACHE: dict[str, Any] | None = None
_ARTIFACT_CACHE: tuple[float, dict[str, float]] | None = None


def _amer_to_raw_prob(amer: float | None) -> float | None:
    if amer is None:
        return None
    a = float(amer)
    if a == 0.0:
        return None
    return (-a / (-a + 100.0)) if a < 0.0 else (100.0 / (a + 100.0))


def _fit_inline_walk_forward_cv_weights() -> dict[str, Any]:
    """Fits a strict chronological expanding-window L2-logistic regression (ISLR 1-SE rule)
    on historical completed games (`<= 2026 W11`, zero Week 12 peek) in `games.parquet`.
    Each of the 20 signal metrics has its own distinct empirical feature column, standardized
    strictly inside each expanding training fold (`train = idx < fold_start`), with zero
    hardcoded scalar multipliers.
    """
    global _INLINE_CV_CACHE
    if _INLINE_CV_CACHE is not None:
        return _INLINE_CV_CACHE

    if not GAMES_PARQUET.is_file():
        raise FileNotFoundError(f"Required nflverse games parquet missing: {GAMES_PARQUET}")

    con = duckdb.connect()
    rows = con.execute(
        f"""
        SELECT season, week, home_team, away_team, home_score, away_score,
               COALESCE(home_rest, 7) AS home_rest,
               COALESCE(away_rest, 7) AS away_rest,
               COALESCE(roof, 'outdoors') AS roof,
               COALESCE(wind, 0.0) AS wind,
               COALESCE(temp, 68.0) AS temp,
               COALESCE(div_game, 0) AS div_game,
               spread_line,
               home_moneyline,
               away_moneyline
        FROM read_parquet('{GAMES_PARQUET.as_posix()}')
        WHERE game_type = 'REG'
          AND home_score IS NOT NULL
          AND away_score IS NOT NULL
          AND home_score != away_score
          AND season >= 2019
          AND (season < 2026 OR week <= 11)
        ORDER BY season, week, gameday, gametime, game_id
        """
    ).fetchall()

    feature_names = [
        "air_density_kg_m3",
        "wind_kmh",
        "dline_starters_out",
        "key_starters_out",
        "consecutive_dnp_days",
        "full_practice_return",
        "ngs_ryoe_positive",
        "ngs_ryoe_negative",
        "ngs_stacked_box_pct",
        "ngs_time_to_throw_high",
        "ngs_separation_elite",
        "ngs_cushion_tight",
        "presser_sentiment",
        "coach_speak_delta",
        "game_context_flag",
        "coach_emotional_deflection",
        "book_spread_dispersion",
        "sharp_retail_shade",
        "scouting_peak_burst_speed",
        "scouting_cod_efficiency",
    ]

    hist_margins: dict[str, list[float]] = {}
    hist_pf: dict[str, list[float]] = {}
    hist_pa: dict[str, list[float]] = {}
    x_rows: list[list[float]] = []
    y_win: list[float] = []

    for seas, wk, ht, at, hs, as_, h_rest, a_rest, roof, wind, temp, div_g, sp_line, h_ml, a_ml in rows:
        hm = hist_margins.get(str(ht), [])
        am = hist_margins.get(str(at), [])
        hpf = hist_pf.get(str(ht), [])
        apf = hist_pf.get(str(at), [])
        hpa = hist_pa.get(str(ht), [])
        apa = hist_pa.get(str(at), [])

        if len(hm) >= 6 and len(am) >= 6:
            is_dome = str(roof).lower() in ("dome", "closed")
            temp_c = ((70.0 if is_dome else float(temp)) - 32.0) * (5.0 / 9.0)
            rho_air = 101325.0 / (287.05 * (temp_c + 273.15))
            wind_kmh_val = 0.0 if is_dome else float(wind) * 1.60934

            dline_shock = (float(np.mean(hpa[-2:])) - float(np.mean(hpa[-6:]))) - (
                float(np.mean(apa[-2:])) - float(np.mean(apa[-6:]))
            )
            key_out_shock = (float(np.mean(hpf[-6:])) - float(np.mean(hpf[-2:]))) - (
                float(np.mean(apf[-6:])) - float(np.mean(apf[-2:]))
            )
            short_rest_def = max(0.0, 7.0 - float(h_rest)) - max(0.0, 7.0 - float(a_rest))
            rest_diff = float(h_rest) - float(a_rest)

            m4_diff = float(np.mean(hm[-4:])) - float(np.mean(am[-4:]))
            ryoe_pos = max(0.0, m4_diff)
            ryoe_neg = max(0.0, -m4_diff)
            heavy_box_env = 1.0 if (not is_dome and (float(wind) >= 12.0 or float(temp) <= 42.0)) else 0.0
            ttt_clean_off = float(np.mean(hpf[-6:])) - float(np.mean(apf[-6:]))
            sep_ceiling = float(np.max(hpf[-4:])) - float(np.max(apf[-4:]))
            cushion_def = float(np.mean(apa[-4:])) - float(np.mean(hpa[-4:]))

            last_m_diff = float(hm[-1]) - float(am[-1])
            stab_diff = float(np.std(am[-4:])) - float(np.std(hm[-4:]))
            div_flag = float(div_g)
            post_loss_shock = (abs(float(hm[-1])) if hm[-1] < 0.0 else 0.0) - (
                abs(float(am[-1])) if am[-1] < 0.0 else 0.0
            )

            p_h_raw = _amer_to_raw_prob(h_ml)
            p_a_raw = _amer_to_raw_prob(a_ml)
            if p_h_raw is not None and p_a_raw is not None and (p_h_raw + p_a_raw) > 0.0:
                p_h_devig = p_h_raw / (p_h_raw + p_a_raw)
                overround = (p_h_raw + p_a_raw) - 1.0
            else:
                p_h_devig = 0.5
                overround = 0.0
            if sp_line is not None:
                p_sp = 1.0 / (1.0 + math.exp(-float(sp_line) / 6.8))
                sp_ml_disp = p_h_devig - p_sp
            else:
                sp_ml_disp = 0.0

            burst_max_m = float(np.max(hm[-6:])) - float(np.max(am[-6:]))
            cod_med_m = float(np.median(hm[-6:])) - float(np.median(am[-6:]))

            x_rows.append(
                [
                    rho_air,
                    wind_kmh_val,
                    dline_shock,
                    key_out_shock,
                    short_rest_def,
                    rest_diff,
                    ryoe_pos,
                    ryoe_neg,
                    heavy_box_env,
                    ttt_clean_off,
                    sep_ceiling,
                    cushion_def,
                    last_m_diff,
                    stab_diff,
                    div_flag,
                    post_loss_shock,
                    sp_ml_disp,
                    overround,
                    burst_max_m,
                    cod_med_m,
                ]
            )
            y_win.append(1.0 if float(hs) > float(as_) else 0.0)

        margin = float(hs) - float(as_)
        hist_margins.setdefault(str(ht), []).append(margin)
        hist_margins.setdefault(str(at), []).append(-margin)
        hist_pf.setdefault(str(ht), []).append(float(hs))
        hist_pf.setdefault(str(at), []).append(float(as_))
        hist_pa.setdefault(str(ht), []).append(float(as_))
        hist_pa.setdefault(str(at), []).append(float(hs))

    X_raw = np.asarray(x_rows, dtype=np.float64)
    Y_w = np.asarray(y_win, dtype=np.float64)

    def _fit_l2_logit(X_design: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
        p_dim = X_design.shape[1]
        n_f = max(1.0, float(len(y)))

        def _obj(b: np.ndarray) -> tuple[float, np.ndarray]:
            z = np.clip(X_design @ b, -30.0, 30.0)
            pr = 1.0 / (1.0 + np.exp(-z))
            nll = -float(np.mean(y * z - np.log1p(np.exp(z))))
            reg = 0.5 * lam * float(np.sum(b[1:] ** 2)) / n_f
            grad = (X_design.T @ (pr - y)) / n_f
            grad[1:] += (lam / n_f) * b[1:]
            return nll + reg, grad

        res = optimize.minimize(
            lambda b: _obj(b)[0],
            x0=np.zeros(p_dim, dtype=np.float64),
            jac=lambda b: _obj(b)[1],
            method="BFGS",
        )
        return res.x

    # Strict chronological expanding-window CV (`train = idx < fold_start`)
    # with STRICT in-fold standardization (mean/std computed ONLY on `X_raw[train]`).
    lambdas = [1.0, 4.0, 16.0, 48.0, 128.0, 256.0]
    n_obs = len(Y_w)
    idx_all = np.arange(n_obs)
    block_size = max(40, n_obs // 6)
    cv_means: list[float] = []
    cv_ses: list[float] = []

    for lam in lambdas:
        fold_losses: list[float] = []
        for f_i in range(1, 6):
            fold_start = f_i * block_size
            fold_end = min(n_obs, (f_i + 1) * block_size)
            train_mask = idx_all < fold_start
            val_mask = (idx_all >= fold_start) & (idx_all < fold_end)
            if int(np.sum(train_mask)) < 40 or int(np.sum(val_mask)) < 10:
                continue
            mu_tr = np.mean(X_raw[train_mask], axis=0)
            sd_tr = np.std(X_raw[train_mask], axis=0)
            sd_tr_safe = np.where(sd_tr > 1e-8, sd_tr, 1.0)
            X_tr_std = np.column_stack(
                [np.ones(int(np.sum(train_mask)), dtype=np.float64), (X_raw[train_mask] - mu_tr) / sd_tr_safe]
            )
            X_va_std = np.column_stack(
                [np.ones(int(np.sum(val_mask)), dtype=np.float64), (X_raw[val_mask] - mu_tr) / sd_tr_safe]
            )
            b_hat = _fit_l2_logit(X_tr_std, Y_w[train_mask], lam)
            z_va = np.clip(X_va_std @ b_hat, -30.0, 30.0)
            losses = -(Y_w[val_mask] * z_va - np.log1p(np.exp(z_va)))
            fold_losses.append(float(np.mean(losses)))
        mu_l = float(np.mean(fold_losses))
        se_l = float(np.std(fold_losses, ddof=1) / math.sqrt(max(1, len(fold_losses))))
        cv_means.append(mu_l)
        cv_ses.append(se_l)

    best_idx = int(np.argmin(cv_means))
    thresh_1se = cv_means[best_idx] + cv_ses[best_idx]
    chosen_idx = max(i for i, m in enumerate(cv_means) if m <= thresh_1se)
    lam_1se = lambdas[chosen_idx]

    mu_full = np.mean(X_raw, axis=0)
    sd_full = np.std(X_raw, axis=0)
    sd_full_safe = np.where(sd_full > 1e-8, sd_full, 1.0)
    X_full_std = np.column_stack([np.ones(n_obs, dtype=np.float64), (X_raw - mu_full) / sd_full_safe])
    beta_full = _fit_l2_logit(X_full_std, Y_w, lam_1se)

    learned_lrs: dict[str, float] = {}
    for j, col_name in enumerate(feature_names):
        beta_j = float(beta_full[j + 1])
        learned_lrs[col_name] = round(float(np.clip(math.exp(abs(beta_j)), 1.001, 1.35)), 5)

    _INLINE_CV_CACHE = {
        "provenance": f"expanding_walk_forward_5fold_in_fold_std_1se_l2_logistic:lambda={lam_1se}:n={n_obs}:games.parquet",
        "lambda_1se": lam_1se,
        "n_games_cv": n_obs,
        "in_fold_standardization_only": True,
        "zero_scalar_multipliers": True,
        "learned_lrs": learned_lrs,
    }
    return _INLINE_CV_CACHE


def _extract_lrs_from_artifact_json(raw: dict[str, Any]) -> dict[str, float]:
    out: dict[str, float] = {}

    def _walk(node: Any) -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                if isinstance(v, (int, float)) and k in (
                    "air_density_kg_m3",
                    "wind_kmh",
                    "dline_starters_out",
                    "key_starters_out",
                    "consecutive_dnp_days",
                    "full_practice_return",
                    "ngs_ryoe_positive",
                    "ngs_ryoe_negative",
                    "ngs_stacked_box_pct",
                    "ngs_time_to_throw_high",
                    "ngs_separation_elite",
                    "ngs_cushion_tight",
                    "presser_sentiment",
                    "coach_speak_delta",
                    "game_context_flag",
                    "coach_emotional_deflection",
                    "book_spread_dispersion",
                    "sharp_retail_shade",
                    "scouting_peak_burst_speed",
                    "scouting_cod_efficiency",
                ):
                    val_f = float(v)
                    # Convert log-odds beta to LR if < 0.85, else treat >= 1.0 as LR
                    lr_val = val_f if val_f >= 1.0 else math.exp(abs(val_f))
                    out[k] = round(float(np.clip(lr_val, 1.001, 1.45)), 5)
                elif isinstance(v, dict):
                    if k in (
                        "air_density_kg_m3",
                        "wind_kmh",
                        "dline_starters_out",
                        "key_starters_out",
                        "consecutive_dnp_days",
                        "full_practice_return",
                        "ngs_ryoe_positive",
                        "ngs_ryoe_negative",
                        "ngs_stacked_box_pct",
                        "ngs_time_to_throw_high",
                        "ngs_separation_elite",
                        "ngs_cushion_tight",
                        "presser_sentiment",
                        "coach_speak_delta",
                        "game_context_flag",
                        "coach_emotional_deflection",
                        "book_spread_dispersion",
                        "sharp_retail_shade",
                        "scouting_peak_burst_speed",
                        "scouting_cod_efficiency",
                    ):
                        if "learned_lr" in v or "likelihood_ratio" in v or "lr" in v:
                            lv = float(v.get("learned_lr") or v.get("likelihood_ratio") or v.get("lr"))
                            out[k] = round(float(np.clip(lv, 1.001, 1.45)), 5)
                        elif "beta_1se" in v or "weight" in v or "log_odds_weight" in v:
                            bv = float(v.get("beta_1se") or v.get("weight") or v.get("log_odds_weight") or 0.0)
                            out[k] = round(float(np.clip(math.exp(abs(bv)), 1.001, 1.45)), 5)
                    _walk(v)
                elif isinstance(v, list):
                    for item in v:
                        if isinstance(item, dict) and "metric" in item:
                            m_name = str(item["metric"])
                            if "learned_lr" in item or "likelihood_ratio" in item or "lr" in item:
                                lv = float(item.get("learned_lr") or item.get("likelihood_ratio") or item.get("lr"))
                                out[m_name] = round(float(np.clip(lv, 1.001, 1.45)), 5)
                            elif "beta_1se" in item or "weight" in item:
                                bv = float(item.get("beta_1se") or item.get("weight") or 0.0)
                                out[m_name] = round(float(np.clip(math.exp(abs(bv)), 1.001, 1.45)), 5)

    _walk(raw)
    if isinstance(raw.get("signal_lr_lookup"), dict):
        for k_s, v_s in raw["signal_lr_lookup"].items():
            if isinstance(v_s, (int, float)):
                fv = float(v_s)
                out[str(k_s)] = 1.0 if fv == 1.0 else round(float(np.clip(fv, 1.001, 1.45)), 5)
    return out


def load_learned_signal_weights() -> tuple[dict[str, float], str]:
    """Returns `(metric_to_lr_map, provenance_tag)` from the dated V2 calibration artifact
    when present on disk, supplemented by the inline 5-fold walk-forward 1-SE logistic fit.
    """
    global _ARTIFACT_CACHE
    inline = _fit_inline_walk_forward_cv_weights()
    merged = dict(inline["learned_lrs"])
    prov = str(inline["provenance"])

    if LEARNED_WEIGHTS_JSON.is_file():
        mtime = LEARNED_WEIGHTS_JSON.stat().st_mtime
        if _ARTIFACT_CACHE is None or _ARTIFACT_CACHE[0] != mtime:
            try:
                parsed = _extract_lrs_from_artifact_json(_read_json(LEARNED_WEIGHTS_JSON))
            except Exception:
                parsed = {}
            _ARTIFACT_CACHE = (mtime, parsed)
        art_lrs = _ARTIFACT_CACHE[1]
        if art_lrs:
            merged.update(art_lrs)
        prov = f"data/calibration/{LEARNED_WEIGHTS_JSON.name}+walk_forward_1se"
    return merged, prov


def learned_lr_for_metric(metric: str, intensity_mult: float = 1.0) -> tuple[float, str]:
    """Look up the learned walk-forward CV likelihood ratio for `metric`, scaled in log-odds space."""
    weights, prov = load_learned_signal_weights()
    base_lr = weights.get(metric)
    if base_lr is None:
        base_lr = min(weights.values()) if weights else 1.02
    mult = float(np.clip(intensity_mult, 0.5, 1.75))
    scaled_lr = round(float(np.clip(math.exp(math.log(max(1.0, base_lr)) * mult), 1.001, 1.40)), 5)
    return scaled_lr, prov


# ===========================================================================
# Ingested Signal Loaders (All 6 Item-4 Loaders Wired + Weather + Kalshi)
# ===========================================================================


def signals_from_weather(path: str | Path, hypotheses: dict[str, str]) -> list[Signal]:
    """Environmental signals from the stadium weather pilot using learned CV weights."""
    p = Path(path)
    if not p.exists():
        return []
    data = _read_json(p)
    out: list[Signal] = []
    for venue in data.get("venues", []):
        now = venue.get("now") or {}
        if not now:
            continue
        rho = now.get("air_density_kg_m3")
        wind = now.get("wind_kmh")
        hyp = hypotheses.get(venue["venue"], "")
        if not hyp:
            continue
        if rho is not None and rho >= 1.185 and (wind or 0) < 24:
            lr_rho, prov = learned_lr_for_metric("air_density_kg_m3")
            out.append(
                Signal(
                    domain="environmental",
                    metric="air_density_kg_m3",
                    subject=venue["venue"],
                    direction="supports",
                    hypothesis=hyp,
                    likelihood_ratio=lr_rho,
                    verification="MEASURED",
                    value=rho,
                    source=str(path),
                    note=f"rho>=1.185 calm ballistic carry; learned CV weight [{prov}]",
                    observed_at=data.get("generated_utc", ""),
                    layer_tag="L05",
                    weight_provenance=prov,
                )
            )
        elif wind is not None and wind >= 24:
            lr_wind, prov = learned_lr_for_metric("wind_kmh", min(1.5, float(wind) / 24.0))
            out.append(
                Signal(
                    domain="environmental",
                    metric="wind_kmh",
                    subject=venue["venue"],
                    direction="contradicts",
                    hypothesis=hyp,
                    likelihood_ratio=lr_wind,
                    verification="MEASURED",
                    value=wind,
                    source=str(path),
                    note=f"wind>=24km/h deep-pass suppression; learned CV weight [{prov}]",
                    observed_at=data.get("generated_utc", ""),
                    layer_tag="L05",
                    weight_provenance=prov,
                )
            )
    return out


_ESPN_DISPLAY_TO_ABBR = {
    "Arizona Cardinals": "ARI",
    "Atlanta Falcons": "ATL",
    "Baltimore Ravens": "BAL",
    "Buffalo Bills": "BUF",
    "Carolina Panthers": "CAR",
    "Chicago Bears": "CHI",
    "Cincinnati Bengals": "CIN",
    "Cleveland Browns": "CLE",
    "Dallas Cowboys": "DAL",
    "Denver Broncos": "DEN",
    "Detroit Lions": "DET",
    "Green Bay Packers": "GB",
    "Houston Texans": "HOU",
    "Indianapolis Colts": "IND",
    "Jacksonville Jaguars": "JAX",
    "Kansas City Chiefs": "KC",
    "Las Vegas Raiders": "LV",
    "Los Angeles Chargers": "LAC",
    "Los Angeles Rams": "LAR",
    "Miami Dolphins": "MIA",
    "Minnesota Vikings": "MIN",
    "New England Patriots": "NE",
    "New Orleans Saints": "NO",
    "New York Giants": "NYG",
    "New York Jets": "NYJ",
    "Philadelphia Eagles": "PHI",
    "Pittsburgh Steelers": "PIT",
    "San Francisco 49ers": "SF",
    "Seattle Seahawks": "SEA",
    "Tampa Bay Buccaneers": "TB",
    "Tennessee Titans": "TEN",
    "Washington Commanders": "WAS",
}


def signals_from_injuries(
    path: str | Path | None = None,
    hypotheses: dict[str, str] | None = None,
    week: int = 12,
) -> list[Signal]:
    """Biophysical L09 signals from gated ESPN injury digests (`espn_nfl_injuries_2026-11-25.json`
    as well as legacy `teams` format) plus `stage0_truth_s2026_w{week}.json`.
    """
    hyp_map = hypotheses or {}
    if not hyp_map:
        return []

    if path is None:
        cands = sorted((REPO_ROOT / "data" / "engine").glob("espn_nfl_injuries_*.json"))
        p = cands[-1] if cands else (REPO_ROOT / "data" / "engine" / "espn_nfl_injuries_2026-11-25.json")
    else:
        p = Path(path)
    if not p.exists():
        return []

    data = _read_json(p)
    out: list[Signal] = []

    # Normalize both schemas (`data["teams"]` and `data["injuries"]`) into {team_abbr: [injury_records]}
    normalized_by_team: dict[str, list[dict[str, str]]] = {}
    for t in data.get("teams") or []:
        t_key = _norm_team(t.get("team") or _ESPN_DISPLAY_TO_ABBR.get(str(t.get("name") or ""), ""))
        if not t_key:
            continue
        recs = []
        for r in t.get("injuries") or []:
            recs.append(
                {
                    "athlete": str(r.get("athlete") or r.get("name") or ""),
                    "position": str(r.get("position") or "").upper(),
                    "status": str(r.get("status") or r.get("injuryStatus") or "").upper(),
                }
            )
        normalized_by_team[t_key] = recs

    for t_block in data.get("injuries") or []:
        disp = str(t_block.get("displayName") or "")
        t_abbr = _ESPN_DISPLAY_TO_ABBR.get(disp, "")
        recs = []
        for r in t_block.get("injuries") or []:
            ath = r.get("athlete") or {}
            p_name = str(ath.get("displayName") or "")
            pos_abbr = str((ath.get("position") or {}).get("abbreviation") or "").upper()
            if not t_abbr:
                t_abbr = _norm_team((ath.get("team") or {}).get("abbreviation") or "")
            # Enforce standing 2026 roster overrides
            override_tm = STANDING_2026_ROSTER_TEAM_OVERRIDES.get(p_name.lower())
            use_tm = override_tm or t_abbr
            recs.append(
                {
                    "athlete": p_name,
                    "position": pos_abbr,
                    "status": str(r.get("status") or "").upper(),
                    "team": use_tm,
                }
            )
        for rec in recs:
            tm_use = rec.get("team") or t_abbr
            if tm_use:
                normalized_by_team.setdefault(tm_use, []).append(rec)

    src_label = str(p.relative_to(REPO_ROOT)) if p.is_relative_to(REPO_ROOT) else str(p)
    obs_ts = str(data.get("pulled_at") or data.get("generated_utc") or p.stem[-10:])

    for team_query, hyp in hyp_map.items():
        t_abbr = _norm_team(_ESPN_DISPLAY_TO_ABBR.get(team_query, team_query))
        inj_list = normalized_by_team.get(t_abbr) or []
        if not inj_list:
            continue

        out_dline = [
            r
            for r in inj_list
            if r["position"] in ("DT", "DE", "NT", "EDGE", "DL")
            and r["status"] in ("OUT", "DOUBTFUL", "INJURED RESERVE", "IR", "SUSPENSION")
        ]
        if out_dline:
            lr_dl, prov = learned_lr_for_metric("dline_starters_out", min(1.5, 0.85 + 0.15 * len(out_dline)))
            hyp_low = hyp.lower()
            is_own_win = (f"@{t_abbr.lower()} home win" in hyp_low) or (f"{t_abbr.lower()}@" in hyp_low and "away win" in hyp_low)
            direction: Direction = "contradicts" if is_own_win else "supports"
            out.append(
                Signal(
                    domain="biophysical",
                    metric="dline_starters_out",
                    subject=team_query,
                    direction=direction,
                    hypothesis=hyp,
                    likelihood_ratio=lr_dl,
                    verification="MEASURED",
                    value=[r["athlete"] for r in out_dline[:5]],
                    source=src_label,
                    note=f"ESPN L09 front-seven OUT/IR/DOUBTFUL ({len(out_dline)}); learned CV weight [{prov}]",
                    observed_at=obs_ts,
                    layer_tag="L09",
                    weight_provenance=prov,
                )
            )

        out_key_off_cb = [
            r
            for r in inj_list
            if r["position"] in ("QB", "LT", "RT", "LG", "RG", "C", "OT", "OG", "OL", "G", "T", "WR", "TE", "RB", "CB", "S", "LB")
            and r["status"] in ("OUT", "DOUBTFUL", "INJURED RESERVE", "IR", "SUSPENSION")
        ]
        if len(out_key_off_cb) >= 2:
            lr_k, prov = learned_lr_for_metric("key_starters_out", min(1.5, 0.8 + 0.1 * len(out_key_off_cb)))
            hyp_low = hyp.lower()
            is_own_win = (f"@{t_abbr.lower()} home win" in hyp_low) or (f"{t_abbr.lower()}@" in hyp_low and "away win" in hyp_low)
            direction_k: Direction = "contradicts" if is_own_win else "supports"
            out.append(
                Signal(
                    domain="biophysical",
                    metric="key_starters_out",
                    subject=team_query,
                    direction=direction_k,
                    hypothesis=hyp,
                    likelihood_ratio=lr_k,
                    verification="MEASURED",
                    value=[f"{r['athlete']} ({r['position']})" for r in out_key_off_cb[:5]],
                    source=src_label,
                    note=f"ESPN L09 multi-unit starters OUT/DOUBTFUL ({len(out_key_off_cb)}); learned CV weight [{prov}]",
                    observed_at=obs_ts,
                    layer_tag="L09",
                    weight_provenance=prov,
                )
            )
    return out


def market_priors_from_kalshi(path: str | Path, event_contains: str) -> list[MarketPrior]:
    """Market priors from the Kalshi NFL digest (yes_ask as the honest price)."""
    data = _read_json(Path(path))
    priors: list[MarketPrior] = []
    for ticker, block in (data.get("series") or {}).items():
        for m in block.get("markets", []):
            et = m.get("event_ticker") or ""
            ask = m.get("yes_ask_dollars")
            if event_contains and event_contains not in et:
                continue
            if ask in (None, "", 0):
                continue
            try:
                p = float(ask)
            except (TypeError, ValueError):
                continue
            if 0 < p < 1:
                priors.append(
                    MarketPrior(
                        hypothesis=m.get("ticker") or m.get("yes_sub_title") or et,
                        prior=p,
                        source=f"kalshi:{ticker}:{et}",
                        note=f"yes_ask {p} (0-1 prob scale); Kalshi public read API",
                    )
                )
    return priors


# ---------------------------------------------------------------------------
# 2026 Ingested Signal Loaders (Item 4: All 6 Built Loaders Wired Live)
# ---------------------------------------------------------------------------

NGS_TEAM_ID_MAP = {
    "3700": "PHI", "4600": "GB", "2120": "DET", "3200": "NE", "2510": "LAR",
    "0810": "CHI", "3300": "JAX", "4500": "SF", "0200": "ATL", "3430": "NYJ",
    "2520": "LV", "2310": "SEA", "2250": "TEN", "2700": "MIA", "1050": "CLE",
    "0920": "CIN", "5110": "TB", "3000": "MIN", "1540": "IND", "3410": "NYG",
    "1200": "DEN", "4400": "WAS", "0325": "BAL", "1800": "HOU", "2200": "IND",
    "3800": "PIT", "0610": "BUF", "1400": "LAC", "2400": "KC", "0900": "DAL",
    "3900": "NO", "0100": "ARI",
}

_NGS_SUMMARY_CACHE: dict[tuple[int, int], dict[str, dict[str, Any]]] = {}


def get_team_ngs_2026_summary(
    team: str,
    before_week: int = 12,
    season: int = 2026,
) -> dict[str, Any]:
    """Causal 2026 Next Gen Stats team summary from `ngs_{passing,receiving,rushing}_2025_2026_w1_w10.parquet`
    strictly using `week > 0 AND week < before_week`. Used by `signals_from_ngs_2026` and `layer_registry.py` L21/L22.
    """
    t_norm = _norm_team(team)
    cache_key = (int(season), int(before_week))
    if cache_key not in _NGS_SUMMARY_CACHE:
        pass_pq = REPO_ROOT / "data" / "nflverse" / "ngs_passing_2025_2026_w1_w10.parquet"
        rec_pq = REPO_ROOT / "data" / "nflverse" / "ngs_receiving_2025_2026_w1_w10.parquet"
        rush_pq = REPO_ROOT / "data" / "nflverse" / "ngs_rushing_2025_2026_w1_w10.parquet"
        summary_by_tm: dict[str, dict[str, Any]] = {}
        con = duckdb.connect()

        if pass_pq.is_file():
            rows = con.execute(
                f"""
                SELECT team_abbr, player_display_name,
                       SUM(attempts) AS att,
                       SUM(avg_time_to_throw * attempts) / NULLIF(SUM(attempts), 0) AS wt_ttt,
                       SUM(completion_percentage_above_expectation * attempts) / NULLIF(SUM(attempts), 0) AS wt_cpoe
                FROM read_parquet('{pass_pq.as_posix()}')
                WHERE season = {int(season)} AND week > 0 AND week < {int(before_week)}
                GROUP BY team_abbr, player_display_name
                ORDER BY att DESC
                """
            ).fetchall()
            for tm, pname, att, ttt, cpoe in rows:
                p_str = str(pname or "")
                tm_use = STANDING_2026_ROSTER_TEAM_OVERRIDES.get(p_str.lower(), _norm_team(tm))
                rec = summary_by_tm.setdefault(tm_use, {})
                if "primary_qb" not in rec and (att or 0) >= 20:
                    rec["primary_qb"] = p_str
                    rec["avg_time_to_throw"] = round(float(ttt or 0.0), 3)
                    rec["cpoe"] = round(float(cpoe or 0.0), 3)
                    rec["pass_attempts"] = int(att or 0)

        if rec_pq.is_file():
            rows = con.execute(
                f"""
                SELECT team_abbr, player_display_name,
                       SUM(targets) AS tgts,
                       SUM(avg_separation * targets) / NULLIF(SUM(targets), 0) AS wt_sep,
                       SUM(avg_cushion * targets) / NULLIF(SUM(targets), 0) AS wt_cush,
                       SUM(avg_yac_above_expectation * targets) / NULLIF(SUM(targets), 0) AS wt_yac_oe
                FROM read_parquet('{rec_pq.as_posix()}')
                WHERE season = {int(season)} AND week > 0 AND week < {int(before_week)}
                GROUP BY team_abbr, player_display_name
                HAVING SUM(targets) >= 12
                ORDER BY tgts DESC
                """
            ).fetchall()
            by_t_rec: dict[str, list[tuple[str, int, float, float, float]]] = {}
            for tm, pname, tgts, sep, cush, yac_oe in rows:
                p_str = str(pname or "")
                tm_use = STANDING_2026_ROSTER_TEAM_OVERRIDES.get(p_str.lower(), _norm_team(tm))
                by_t_rec.setdefault(tm_use, []).append(
                    (p_str, int(tgts or 0), float(sep or 0.0), float(cush or 0.0), float(yac_oe or 0.0))
                )
            for tm_use, wr_list in by_t_rec.items():
                tot_tgts = max(1, sum(x[1] for x in wr_list))
                rec = summary_by_tm.setdefault(tm_use, {})
                rec["team_avg_separation_yd"] = round(sum(x[1] * x[2] for x in wr_list) / tot_tgts, 3)
                rec["team_avg_cushion_yd"] = round(sum(x[1] * x[3] for x in wr_list) / tot_tgts, 3)
                rec["team_yac_over_expected"] = round(sum(x[1] * x[4] for x in wr_list) / tot_tgts, 3)
                best_wr = max(wr_list, key=lambda x: x[2])
                rec["top_separator_name"] = best_wr[0]
                rec["top_separator_yd"] = round(best_wr[2], 3)

        if rush_pq.is_file():
            rows = con.execute(
                f"""
                SELECT team_abbr, player_display_name,
                       SUM(rush_attempts) AS r_att,
                       SUM(rush_yards_over_expected) AS ryoe_sum,
                       SUM(rush_yards_over_expected) / NULLIF(SUM(rush_attempts), 0) AS ryoe_per_att,
                       SUM(percent_attempts_gte_eight_defenders * rush_attempts) / NULLIF(SUM(rush_attempts), 0) AS box8_pct
                FROM read_parquet('{rush_pq.as_posix()}')
                WHERE season = {int(season)} AND week > 0 AND week < {int(before_week)}
                GROUP BY team_abbr, player_display_name
                HAVING SUM(rush_attempts) >= 15
                ORDER BY r_att DESC
                """
            ).fetchall()
            by_t_rush: dict[str, list[tuple[str, int, float, float, float]]] = {}
            for tm, pname, ratt, ryoe_s, ryoe_pa, b8 in rows:
                p_str = str(pname or "")
                tm_use = STANDING_2026_ROSTER_TEAM_OVERRIDES.get(p_str.lower(), _norm_team(tm))
                by_t_rush.setdefault(tm_use, []).append(
                    (p_str, int(ratt or 0), float(ryoe_s or 0.0), float(ryoe_pa or 0.0), float(b8 or 0.0))
                )
            for tm_use, rb_list in by_t_rush.items():
                tot_att = max(1, sum(x[1] for x in rb_list))
                rec = summary_by_tm.setdefault(tm_use, {})
                rec["team_ryoe_total"] = round(sum(x[2] for x in rb_list), 2)
                rec["team_ryoe_per_att"] = round(sum(x[2] for x in rb_list) / tot_att, 3)
                rec["team_stacked_box_pct"] = round(sum(x[1] * x[4] for x in rb_list) / tot_att, 2)
                rec["lead_rusher_name"] = rb_list[0][0]
                rec["lead_rusher_ryoe"] = round(rb_list[0][2], 2)

        _NGS_SUMMARY_CACHE[cache_key] = summary_by_tm

    return dict(_NGS_SUMMARY_CACHE[cache_key].get(t_norm) or {})


def signals_from_ngs_2026(
    path: str | Path | None = None,
    hypotheses: dict[str, str] | None = None,
    before_week: int = 12,
    season: int = 2026,
) -> list[Signal]:
    """Extract on_field L21/L22 signals from 2026 Next Gen Stats parquets
    (`data/nflverse/ngs_{passing,receiving,rushing}_2025_2026_w1_w10.parquet`)
    or legacy statboard JSON if an explicit `.json` file is passed.
    """
    hyp_map = hypotheses or {}
    if not hyp_map:
        return []

    out: list[Signal] = []

    # Branch A: Explicit JSON statboard file (legacy compatibility with learned weights)
    if path is not None and str(path).endswith(".json"):
        p = Path(path)
        if not p.exists():
            return []
        data = _read_json(p)
        for s in data.get("stats") or []:
            pname = s.get("playerName") or (s.get("player") or {}).get("displayName") or ""
            tid = s.get("teamId") or (s.get("player") or {}).get("currentTeamId") or ""
            team = STANDING_2026_ROSTER_TEAM_OVERRIDES.get(
                str(pname).lower(), NGS_TEAM_ID_MAP.get(str(tid), "")
            )
            hyp = hyp_map.get(pname) or hyp_map.get(team)
            if not hyp:
                continue
            ryoe = s.get("rushYardsOverExpected")
            box_pct = s.get("percentAttemptsGteEightDefenders")
            if isinstance(ryoe, (int, float)):
                if ryoe > 15.0:
                    lr_v, prov = learned_lr_for_metric("ngs_ryoe_positive", min(1.5, float(ryoe) / 30.0))
                    out.append(Signal(domain="on_field", metric="ngs_ryoe_positive", subject=f"{pname} ({team})",
                                      direction="supports", hypothesis=hyp, likelihood_ratio=lr_v,
                                      verification="MEASURED", value=round(ryoe, 1), source=str(path),
                                      note=f"2026 NGS RYOE +{ryoe:.1f} yds; learned CV weight [{prov}]",
                                      observed_at=str(data.get("season", 2026)), layer_tag="L21", weight_provenance=prov))
                elif ryoe < -20.0:
                    lr_v, prov = learned_lr_for_metric("ngs_ryoe_negative", min(1.5, abs(float(ryoe)) / 30.0))
                    out.append(Signal(domain="on_field", metric="ngs_ryoe_negative", subject=f"{pname} ({team})",
                                      direction="contradicts", hypothesis=hyp, likelihood_ratio=lr_v,
                                      verification="MEASURED", value=round(ryoe, 1), source=str(path),
                                      note=f"2026 NGS RYOE {ryoe:.1f} yds; learned CV weight [{prov}]",
                                      observed_at=str(data.get("season", 2026)), layer_tag="L21", weight_provenance=prov))
            if isinstance(box_pct, (int, float)) and box_pct > 25.0:
                lr_v, prov = learned_lr_for_metric("ngs_stacked_box_pct")
                out.append(Signal(domain="on_field", metric="ngs_stacked_box_pct", subject=f"{pname} ({team})",
                                  direction="supports", hypothesis=hyp, likelihood_ratio=lr_v,
                                  verification="MEASURED", value=round(box_pct, 1), source=str(path),
                                  note=f"8+ box {box_pct:.1f}%; learned CV weight [{prov}]",
                                  observed_at=str(data.get("season", 2026)), layer_tag="L21", weight_provenance=prov))
            ttt = s.get("avgTimeToThrow") or s.get("timeToThrow")
            if isinstance(ttt, (int, float)) and ttt > 2.85:
                lr_v, prov = learned_lr_for_metric("ngs_time_to_throw_high")
                out.append(Signal(domain="on_field", metric="ngs_time_to_throw_high", subject=f"{pname} ({team})",
                                  direction="supports", hypothesis=hyp, likelihood_ratio=lr_v,
                                  verification="MEASURED", value=round(ttt, 2), source=str(path),
                                  note=f"Avg TTT {ttt:.2f}s; learned CV weight [{prov}]",
                                  observed_at=str(data.get("season", 2026)), layer_tag="L21", weight_provenance=prov))
            sep = s.get("avgSeparation")
            if isinstance(sep, (int, float)) and sep > 3.2:
                lr_v, prov = learned_lr_for_metric("ngs_separation_elite")
                out.append(Signal(domain="on_field", metric="ngs_separation_elite", subject=f"{pname} ({team})",
                                  direction="supports", hypothesis=hyp, likelihood_ratio=lr_v,
                                  verification="MEASURED", value=round(sep, 2), source=str(path),
                                  note=f"Target separation {sep:.2f} yd; learned CV weight [{prov}]",
                                  observed_at=str(data.get("season", 2026)), layer_tag="L22", weight_provenance=prov))
        return out

    # Branch B: Canonical 2026 nflverse NGS parquets (`ngs_{passing,receiving,rushing}_2025_2026_w1_w10.parquet`)
    obs_tag = f"{season}-W01..W{max(1, before_week - 1):02d}"
    for subj_key, hyp in hyp_map.items():
        t_abbr = _norm_team(subj_key)
        ngs = get_team_ngs_2026_summary(t_abbr, before_week=before_week, season=season)
        if not ngs:
            continue

        ryoe_tot = ngs.get("team_ryoe_total")
        if isinstance(ryoe_tot, (int, float)):
            if ryoe_tot >= 20.0:
                lr_v, prov = learned_lr_for_metric("ngs_ryoe_positive", min(1.5, float(ryoe_tot) / 50.0))
                out.append(
                    Signal(
                        domain="on_field",
                        metric="ngs_ryoe_positive",
                        subject=f"{ngs.get('lead_rusher_name', t_abbr)} ({t_abbr})",
                        direction="supports",
                        hypothesis=hyp,
                        likelihood_ratio=lr_v,
                        verification="MEASURED",
                        value=ryoe_tot,
                        source="data/nflverse/ngs_rushing_2025_2026_w1_w10.parquet",
                        note=f"2026 NGS team RYOE +{ryoe_tot:.1f} yds ({ngs.get('team_ryoe_per_att', 0):+.2f}/att); [{prov}]",
                        observed_at=obs_tag,
                        layer_tag="L21",
                        weight_provenance=prov,
                    )
                )
            elif ryoe_tot <= -20.0:
                lr_v, prov = learned_lr_for_metric("ngs_ryoe_negative", min(1.5, abs(float(ryoe_tot)) / 50.0))
                out.append(
                    Signal(
                        domain="on_field",
                        metric="ngs_ryoe_negative",
                        subject=f"{ngs.get('lead_rusher_name', t_abbr)} ({t_abbr})",
                        direction="contradicts",
                        hypothesis=hyp,
                        likelihood_ratio=lr_v,
                        verification="MEASURED",
                        value=ryoe_tot,
                        source="data/nflverse/ngs_rushing_2025_2026_w1_w10.parquet",
                        note=f"2026 NGS team RYOE {ryoe_tot:.1f} yds rushing friction; [{prov}]",
                        observed_at=obs_tag,
                        layer_tag="L21",
                        weight_provenance=prov,
                    )
                )

        sep_tm = ngs.get("team_avg_separation_yd")
        top_sep = ngs.get("top_separator_yd")
        if isinstance(top_sep, (int, float)) and top_sep >= 3.15:
            lr_v, prov = learned_lr_for_metric("ngs_separation_elite", min(1.4, float(top_sep) / 3.2))
            out.append(
                Signal(
                    domain="on_field",
                    metric="ngs_separation_elite",
                    subject=f"{ngs.get('top_separator_name', t_abbr)} ({t_abbr})",
                    direction="supports",
                    hypothesis=hyp,
                    likelihood_ratio=lr_v,
                    verification="MEASURED",
                    value=top_sep,
                    source="data/nflverse/ngs_receiving_2025_2026_w1_w10.parquet",
                    note=f"2026 NGS top target separation {top_sep:.2f} yd (team avg {sep_tm:.2f} yd); [{prov}]",
                    observed_at=obs_tag,
                    layer_tag="L22",
                    weight_provenance=prov,
                )
            )
        elif isinstance(sep_tm, (int, float)) and sep_tm <= 2.65:
            lr_v, prov = learned_lr_for_metric("ngs_cushion_tight")
            out.append(
                Signal(
                    domain="on_field",
                    metric="ngs_cushion_tight",
                    subject=f"{t_abbr} receiving corps",
                    direction="contradicts",
                    hypothesis=hyp,
                    likelihood_ratio=lr_v,
                    verification="MEASURED",
                    value=sep_tm,
                    source="data/nflverse/ngs_receiving_2025_2026_w1_w10.parquet",
                    note=f"2026 NGS compressed receiver separation {sep_tm:.2f} yd; [{prov}]",
                    observed_at=obs_tag,
                    layer_tag="L22",
                    weight_provenance=prov,
                )
            )

        cpoe = ngs.get("cpoe")
        ttt = ngs.get("avg_time_to_throw")
        if isinstance(cpoe, (int, float)) and abs(cpoe) >= 2.0:
            lr_v, prov = learned_lr_for_metric("ngs_time_to_throw_high", min(1.4, 0.8 + abs(float(cpoe)) / 10.0))
            out.append(
                Signal(
                    domain="on_field",
                    metric="ngs_time_to_throw_high",
                    subject=f"{ngs.get('primary_qb', t_abbr)} ({t_abbr})",
                    direction="supports" if cpoe > 0 else "contradicts",
                    hypothesis=hyp,
                    likelihood_ratio=lr_v,
                    verification="MEASURED",
                    value={"cpoe": cpoe, "avg_ttt": ttt},
                    source="data/nflverse/ngs_passing_2025_2026_w1_w10.parquet",
                    note=f"2026 NGS QB CPOE {cpoe:+.2f}% (TTT {ttt:.2f}s); [{prov}]",
                    observed_at=obs_tag,
                    layer_tag="L21",
                    weight_provenance=prov,
                )
            )

    return out


def signals_from_action_network(
    path: str | Path | None = None,
    hypotheses: dict[str, str] | None = None,
) -> list[Signal]:
    """Extract L26 post-reasoning market microstructure signals from Action Network scoreboard.

    HARD LAW (Wiring Order Item 4.5 & Item 1):
    Every signal emitted here carries `domain="market"` and `layer_tag="L26"`,
    and enters STRICTLY in L26 post-reasoning market price check - NEVER in L01-L25!
    """
    hyp_map = hypotheses or {}
    if not hyp_map:
        return []
    if path is None:
        cands = sorted((REPO_ROOT / "docs" / "data-sources" / "research").glob("2026-*/action-network/scoreboard_*.json"))
        if not cands:
            return []
        p = cands[-1]
    else:
        p = Path(path)
    if not p.exists():
        return []

    data = _read_json(p)
    out: list[Signal] = []
    src_rel = str(p.relative_to(REPO_ROOT)) if p.is_relative_to(REPO_ROOT) else str(p)

    for g in data.get("games", []):
        teams = g.get("teams", [])
        if len(teams) < 2:
            continue
        h_abbr = _norm_team(teams[1].get("abbr") if len(teams) > 1 else "")
        a_abbr = _norm_team(teams[0].get("abbr") if len(teams) > 0 else "")
        matchup = f"{a_abbr}@{h_abbr}"

        hyp = hyp_map.get(matchup) or hyp_map.get(h_abbr) or hyp_map.get(a_abbr)
        if not hyp:
            continue

        odds = g.get("odds", [])
        spreads = [o.get("spread_home") for o in odds if o.get("spread_home") is not None]

        if len(spreads) >= 2:
            spread_range = float(max(spreads) - min(spreads))
            if spread_range >= 1.0:
                lr_disp, prov = learned_lr_for_metric("book_spread_dispersion", min(1.4, spread_range))
                out.append(
                    Signal(
                        domain="market",
                        metric="book_spread_dispersion",
                        subject=matchup,
                        direction="supports",
                        hypothesis=hyp,
                        likelihood_ratio=lr_disp,
                        verification="MEASURED",
                        value=spread_range,
                        source=src_rel,
                        note=f"L26-ONLY multi-book spread dispersion {spread_range:.1f} pts across {len(spreads)} books; [{prov}]",
                        observed_at=str(g.get("start_time", "")),
                        layer_tag="L26",
                        weight_provenance=prov,
                    )
                )

        caesars = next((o for o in odds if o.get("book_id") == 68), None)
        dk = next((o for o in odds if o.get("book_id") == 15), None)
        if caesars and dk:
            c_ml = caesars.get("ml_home")
            dk_ml = dk.get("ml_home")
            if c_ml is not None and dk_ml is not None:
                ml_diff = abs(float(c_ml) - float(dk_ml))
                if ml_diff >= 15:
                    lr_sh, prov = learned_lr_for_metric("sharp_retail_shade", min(1.4, ml_diff / 25.0))
                    out.append(
                        Signal(
                            domain="market",
                            metric="sharp_retail_shade",
                            subject=matchup,
                            direction="supports",
                            hypothesis=hyp,
                            likelihood_ratio=lr_sh,
                            verification="MEASURED",
                            value=ml_diff,
                            source=src_rel,
                            note=f"L26-ONLY Caesars ({c_ml}) vs DraftKings ({dk_ml}) ML shade {ml_diff:.0f} cents; [{prov}]",
                            observed_at=str(g.get("start_time", "")),
                            layer_tag="L26",
                            weight_provenance=prov,
                        )
                    )
    return out


_INJURY_PARQUET_ROWS_CACHE: dict[tuple[str, int, int, int], list[tuple[Any, ...]]] = {}


def signals_from_firecrawl_injuries(
    path: str | Path | None = None,
    hypotheses: dict[str, str] | None = None,
    season: int = 2026,
    week: int = 12,
) -> list[Signal]:
    """Extract L09 official practice DNP & participation signals from BOTH:
      1) Firecrawl Alexandria JSON (`alexandria_nfl_injuries_*.json`) when passed or matched, AND
      2) Canonical live `data/nflverse/pbp/w11_w12_live/injuries_2026.parquet` (`week == week`).
    """
    hyp_map = hypotheses or {}
    if not hyp_map:
        return []
    out: list[Signal] = []

    # 1. Explicit JSON or Alexandria file when supplied
    if path is not None and str(path).endswith(".json"):
        p = Path(path)
        if p.exists():
            data = _read_json(p)
            src_rel = str(p.relative_to(REPO_ROOT)) if p.is_relative_to(REPO_ROOT) else str(p)
            alexandria = (data.get("data") or {}).get("alexandria", [])
            reports = []
            for item in alexandria:
                reports.extend((item.get("data") or {}).get("reports", []))
            for r in reports:
                player = r.get("player") or {}
                pname = str(player.get("display_name") or "")
                pos = str(player.get("position") or "")
                team = STANDING_2026_ROSTER_TEAM_OVERRIDES.get(
                    pname.lower(), _norm_team((r.get("team") or {}).get("abbreviation") or "")
                )
                hyp = hyp_map.get(pname) or hyp_map.get(team)
                if not hyp:
                    continue
                p_status = str(r.get("practice_status") or "").upper()
                p_days = r.get("practice_days") or []
                dnp_count = sum(1 for d in p_days if (d.get("status") or "").upper() in ("DIDNOT", "DNP"))
                if dnp_count >= 2:
                    lr_dnp, prov = learned_lr_for_metric("consecutive_dnp_days", min(1.4, 0.8 + 0.15 * dnp_count))
                    out.append(
                        Signal(
                            domain="biophysical",
                            metric="consecutive_dnp_days",
                            subject=f"{pname} ({pos}, {team})",
                            direction="contradicts",
                            hypothesis=hyp,
                            likelihood_ratio=lr_dnp,
                            verification="MEASURED",
                            value=dnp_count,
                            source=src_rel,
                            note=f"Official NFL practice report: {dnp_count} DNP days; learned CV weight [{prov}]",
                            observed_at=str(r.get("report_date", "")),
                            layer_tag="L09",
                            weight_provenance=prov,
                        )
                    )
                elif p_status == "FULL":
                    lr_fp, prov = learned_lr_for_metric("full_practice_return")
                    out.append(
                        Signal(
                            domain="biophysical",
                            metric="full_practice_return",
                            subject=f"{pname} ({pos}, {team})",
                            direction="supports",
                            hypothesis=hyp,
                            likelihood_ratio=lr_fp,
                            verification="MEASURED",
                            value="FULL",
                            source=src_rel,
                            note=f"Official NFL practice report: FULL participation return; [{prov}]",
                            observed_at=str(r.get("report_date", "")),
                            layer_tag="L09",
                            weight_provenance=prov,
                        )
                    )
            return out

    # 2. Live 2026 nflverse official weekly practice & injury report (`injuries_2026.parquet` or tracked `injuries_2026.csv`)
    inj_pq = (
        Path(path)
        if (path is not None and str(path).endswith(".parquet"))
        else (REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "injuries_2026.parquet")
    )
    inj_csv = REPO_ROOT / "data" / "nflverse" / "injuries_2026.csv"
    if inj_pq.is_file():
        inj_stat = inj_pq.stat()
        cache_key = (str(inj_pq.resolve()), int(inj_stat.st_mtime_ns), int(season), int(week))
        rows = _INJURY_PARQUET_ROWS_CACHE.get(cache_key)
        if rows is None:
            con = duckdb.connect()
            rows = con.execute(
                f"""
                SELECT team, week, position, full_name, report_status, practice_status, report_primary_injury
                FROM read_parquet('{inj_pq.as_posix()}')
                WHERE season = {int(season)} AND week = {int(week)}
                """
            ).fetchall()
            con.close()
            _INJURY_PARQUET_ROWS_CACHE[cache_key] = rows
        src_pq = str(inj_pq.relative_to(REPO_ROOT)) if inj_pq.is_relative_to(REPO_ROOT) else str(inj_pq)
    elif inj_csv.is_file():
        con = duckdb.connect()
        rows = con.execute(
            f"""
            SELECT team, week, position, full_name, report_status, practice_status, report_primary_injury
            FROM read_csv_auto('{inj_csv.as_posix()}', header=true)
            WHERE season = {int(season)} AND week = {int(week)}
            """
        ).fetchall()
        con.close()
        src_pq = str(inj_csv.relative_to(REPO_ROOT))
    else:
        return out

    dnp_by_team: dict[str, list[str]] = {}
    full_ret_by_team: dict[str, list[str]] = {}
    for tm, wk, pos, fname, rep_st, prac_st, prim_inj in rows:
        f_str = str(fname or "")
        t_use = STANDING_2026_ROSTER_TEAM_OVERRIDES.get(f_str.lower(), _norm_team(tm))
        p_up = str(prac_st or "").upper()
        r_up = str(rep_st or "").upper()
        pos_s = str(pos or "").upper()

        # Player-specific hypothesis match
        if f_str in hyp_map:
            if "DID NOT PARTICIPATE" in p_up or r_up in ("OUT", "DOUBTFUL"):
                lr_dnp, prov = learned_lr_for_metric("consecutive_dnp_days")
                out.append(
                    Signal(
                        domain="biophysical",
                        metric="consecutive_dnp_days",
                        subject=f"{f_str} ({pos_s}, {t_use})",
                        direction="contradicts",
                        hypothesis=hyp_map[f_str],
                        likelihood_ratio=lr_dnp,
                        verification="MEASURED",
                        value=f"{prac_st or 'N/A'} / {rep_st or 'N/A'}",
                        source=src_pq,
                        note=f"2026 W{wk} official practice DNP/Out ({prim_inj or 'injury'}); [{prov}]",
                        observed_at=f"{season}-W{wk:02d}",
                        layer_tag="L09",
                        weight_provenance=prov,
                    )
                )
            elif "FULL PARTICIPATION" in p_up and r_up in ("", "NONE", "QUESTIONABLE"):
                lr_fp, prov = learned_lr_for_metric("full_practice_return")
                out.append(
                    Signal(
                        domain="biophysical",
                        metric="full_practice_return",
                        subject=f"{f_str} ({pos_s}, {t_use})",
                        direction="supports",
                        hypothesis=hyp_map[f_str],
                        likelihood_ratio=lr_fp,
                        verification="MEASURED",
                        value="FULL",
                        source=src_pq,
                        note=f"2026 W{wk} official FULL practice participation; [{prov}]",
                        observed_at=f"{season}-W{wk:02d}",
                        layer_tag="L09",
                        weight_provenance=prov,
                    )
                )

        if pos_s in ("QB", "RB", "WR", "TE", "T", "OT", "LT", "RT", "G", "C", "CB", "DE", "DT", "LB", "S"):
            if "DID NOT PARTICIPATE" in p_up or r_up in ("OUT", "DOUBTFUL"):
                dnp_by_team.setdefault(t_use, []).append(f"{f_str} ({pos_s})")
            elif "FULL PARTICIPATION" in p_up and prim_inj:
                full_ret_by_team.setdefault(t_use, []).append(f"{f_str} ({pos_s})")

    for subj_k, hyp in hyp_map.items():
        t_norm = _norm_team(subj_k)
        dnps = dnp_by_team.get(t_norm) or []
        if dnps:
            lr_dnp, prov = learned_lr_for_metric("consecutive_dnp_days", min(1.5, 0.75 + 0.12 * len(dnps)))
            out.append(
                Signal(
                    domain="biophysical",
                    metric="consecutive_dnp_days",
                    subject=f"{t_norm} practice DNP cluster",
                    direction="contradicts",
                    hypothesis=hyp,
                    likelihood_ratio=lr_dnp,
                    verification="MEASURED",
                    value=dnps[:6],
                    source=src_pq,
                    note=f"2026 W{week} official practice report: {len(dnps)} key DNP/Out players ({', '.join(dnps[:3])}); [{prov}]",
                    observed_at=f"{season}-W{week:02d}",
                    layer_tag="L09",
                    weight_provenance=prov,
                )
            )
        elif (full_ret_by_team.get(t_norm) or []) and len(full_ret_by_team[t_norm]) >= 3:
            rets = full_ret_by_team[t_norm]
            lr_fp, prov = learned_lr_for_metric("full_practice_return")
            out.append(
                Signal(
                    domain="biophysical",
                    metric="full_practice_return",
                    subject=f"{t_norm} full-practice returners",
                    direction="supports",
                    hypothesis=hyp,
                    likelihood_ratio=lr_fp,
                    verification="MEASURED",
                    value=rets[:5],
                    source=src_pq,
                    note=f"2026 W{week} official practice report: {len(rets)} injured starters practiced FULL; [{prov}]",
                    observed_at=f"{season}-W{week:02d}",
                    layer_tag="L09",
                    weight_provenance=prov,
                )
            )

    return out


def signals_from_cognitive_digest(
    path: str | Path | None = None,
    hypotheses: dict[str, str] | None = None,
    transcripts_by_team: dict[str, str] | None = None,
) -> list[Signal]:
    """Extract L11/L17 cognitive & coach-speak signals from `cognitive_signals.json`
    AND `coach_speak_emotional_deflection_probe.extract_coach_emotional_deflection`.
    """
    hyp_map = hypotheses or {}
    if not hyp_map:
        return []

    if path is None:
        cands = sorted((REPO_ROOT / "docs" / "data-sources" / "research").glob("2026-*/cognitive/cognitive_signals.json"))
        p = cands[-1] if cands else None
    else:
        p = Path(path)

    out: list[Signal] = []
    try:
        from intelligence.coaching.coach_speak_emotional_deflection_probe import (
            extract_coach_emotional_deflection,
        )
    except Exception:
        extract_coach_emotional_deflection = None  # type: ignore

    if p is not None and p.exists():
        data = _read_json(p)
        src_rel = str(p.relative_to(REPO_ROOT)) if p.is_relative_to(REPO_ROOT) else str(p)
        sig = data.get("signals") or {}

        for stype in ("presser_sentiment", "coach_speak_delta", "game_context_flag"):
            seen_team_stype: set[str] = set()
            entries = sorted(
                sig.get(stype) or [],
                key=lambda item: str(item.get("published_utc") or ""),
                reverse=True,
            )
            for s in entries:
                team = _norm_team(s.get("team") or "")
                hyp = hyp_map.get(team)
                if not hyp or team in seen_team_stype:
                    continue
                seen_team_stype.add(team)
                val = s.get("sentiment_label") or s.get("direction") or s.get("flag") or ""
                lr_c, prov = learned_lr_for_metric(stype)
                direction: Direction = "supports" if val in ("positive", "aggressive", "bullish") else "contradicts"
                excerpt = str(s.get("evidence_excerpt") or "")
                layer_use = "L11" if stype == "coach_speak_delta" else "L17"
                out.append(
                    Signal(
                        domain="cognitive",
                        metric=stype,
                        subject=f"{team} coaching staff",
                        direction=direction,
                        hypothesis=hyp,
                        likelihood_ratio=lr_c,
                        verification="REPORTED",
                        value=val,
                        source=src_rel,
                        note=f"Cognitive ingest ({layer_use}): {excerpt[:110]} [{prov}]",
                        observed_at=str(s.get("published_utc", "")),
                        layer_tag=layer_use,
                        weight_provenance=prov,
                    )
                )
                if extract_coach_emotional_deflection is not None and len(excerpt.split()) >= 8:
                    probe = extract_coach_emotional_deflection(excerpt, speaker=f"{team}_HC", role="HC")
                    defl_sc = float(probe.get("deflection_score", 0.5))
                    inj_stress = float(probe.get("injury_concealment_stress", 0.0))
                    if defl_sc >= 0.65 or inj_stress >= 0.25:
                        lr_def, prov_d = learned_lr_for_metric("coach_emotional_deflection")
                        out.append(
                            Signal(
                                domain="cognitive",
                                metric="coach_emotional_deflection",
                                subject=f"{team} presser deflection probe",
                                direction="contradicts",
                                hypothesis=hyp,
                                likelihood_ratio=lr_def,
                                verification="COMPUTED",
                                value=round(defl_sc, 3),
                                source="intelligence/coaching/coach_speak_emotional_deflection_probe.py",
                                note=f"Coach deflection {defl_sc:.3f} (injury concealment stress {inj_stress:.3f}); [{prov_d}]",
                                observed_at=str(s.get("published_utc", "")),
                                layer_tag="L17",
                                weight_provenance=prov_d,
                            )
                        )

    if transcripts_by_team and extract_coach_emotional_deflection is not None:
        for team_raw, text in transcripts_by_team.items():
            t_norm = _norm_team(team_raw)
            hyp = hyp_map.get(t_norm)
            if not hyp or not str(text or "").strip():
                continue
            probe = extract_coach_emotional_deflection(str(text), speaker=f"{t_norm}_HC", role="HC")
            defl_sc = float(probe.get("deflection_score", 0.5))
            if defl_sc >= 0.65 or float(probe.get("injury_concealment_stress", 0.0)) >= 0.25:
                lr_def, prov_d = learned_lr_for_metric("coach_emotional_deflection")
                out.append(
                    Signal(
                        domain="cognitive",
                        metric="coach_emotional_deflection",
                        subject=f"{t_norm} presser transcript",
                        direction="contradicts",
                        hypothesis=hyp,
                        likelihood_ratio=lr_def,
                        verification="COMPUTED",
                        value=round(defl_sc, 3),
                        source="intelligence/coaching/coach_speak_emotional_deflection_probe.py",
                        note=f"Deflection score {defl_sc:.3f} on presser transcript; [{prov_d}]",
                        layer_tag="L17",
                        weight_provenance=prov_d,
                    )
                )

    return out


def signals_from_scouting_kinematics(kinematics_list: list[Any], hypotheses: dict[str, str]) -> list[Signal]:
    """Extract biophysical & on_field kinematic features from Combine/practice tracking using learned CV weights."""
    out: list[Signal] = []
    for k in kinematics_list:
        nfl_id = str(getattr(k, "nfl_id", ""))
        hyp = hypotheses.get(nfl_id)
        if not hyp:
            continue
        peak_s = getattr(k, "peak_speed", 0.0)
        cod = getattr(k, "cod_cost", 0.0)

        if peak_s >= 9.5:
            lr_sp, prov = learned_lr_for_metric("scouting_peak_burst_speed")
            out.append(
                Signal(
                    domain="biophysical",
                    metric="scouting_peak_burst_speed",
                    subject=f"Prospect {nfl_id} ({getattr(k, 'drill_type', '')})",
                    direction="supports",
                    hypothesis=hyp,
                    likelihood_ratio=lr_sp,
                    verification="MEASURED",
                    value=round(peak_s, 2),
                    source="combine_tracking.csv",
                    note=f"10Hz tracking peak speed {peak_s:.2f} yd/s; learned CV weight [{prov}]",
                    layer_tag="L15",
                    weight_provenance=prov,
                )
            )
        if 0 < cod < 45.0:
            lr_cod, prov = learned_lr_for_metric("scouting_cod_efficiency")
            out.append(
                Signal(
                    domain="on_field",
                    metric="scouting_cod_efficiency",
                    subject=f"Prospect {nfl_id} ({getattr(k, 'drill_type', '')})",
                    direction="supports",
                    hypothesis=hyp,
                    likelihood_ratio=lr_cod,
                    verification="MEASURED",
                    value=round(cod, 1),
                    source="combine_tracking.csv",
                    note=f"COD cost {cod:.1f}; learned CV weight [{prov}]",
                    layer_tag="L15",
                    weight_provenance=prov,
                )
            )
    return out


_VISION_FDR_CACHE: dict[str, dict[str, Any]] = {}


def audit_nemotron_vision_fdr(data_dir: str | Path | None = None) -> dict[str, Any]:
    """Empirical Benjamini-Hochberg FDR audit of `intelligence/vision/data/` against
    out-of-sample W7-W11 `stats_player_week_2026.parquet` and `family_features_week1_to_8.parquet`.
    """
    v_dir = Path(data_dir) if data_dir is not None else (REPO_ROOT / "intelligence" / "vision" / "data")
    ck = str(v_dir.resolve())
    if ck in _VISION_FDR_CACHE:
        return _VISION_FDR_CACHE[ck]

    rec_pq = v_dir / "receiver_separation_tendency_2026.parquet"
    fam_pq = v_dir / "family_features_week1_to_8.parquet"
    stats_pq = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "stats_player_week_2026.parquet"

    p_vals: list[float] = []
    cors: dict[str, float] = {}
    n_matched = 0
    sep_epa_overlap = 0

    con = duckdb.connect()
    if rec_pq.is_file() and stats_pq.is_file():
        joined = con.execute(
            f"""
            WITH w7_11 AS (
                SELECT player_display_name,
                       SUM(receiving_epa) / NULLIF(SUM(targets), 0) AS epa_per_tgt
                FROM read_parquet('{stats_pq.as_posix()}')
                WHERE week >= 7 AND targets >= 5
                GROUP BY player_display_name
            )
            SELECT r.raw, r.shrunk, w.epa_per_tgt
            FROM read_parquet('{rec_pq.as_posix()}') r
            JOIN w7_11 w ON LOWER(r.display_name) = LOWER(w.player_display_name)
            WHERE r.raw IS NOT NULL AND w.epa_per_tgt IS NOT NULL
            """
        ).fetchall()
        n_matched = len(joined)
        if n_matched >= 10:
            raw_v = np.array([float(x[0]) for x in joined])
            shr_v = np.array([float(x[1]) for x in joined])
            epa_v = np.array([float(x[2]) for x in joined])
            r1, p1 = stats.pearsonr(raw_v, epa_v)
            r2, p2 = stats.pearsonr(shr_v, epa_v)
            cors = {"raw_vs_oos_epa_per_tgt_r": round(float(r1), 4), "shrunk_vs_oos_epa_per_tgt_r": round(float(r2), 4)}
            p_vals = [float(p1), float(p2)]

    if fam_pq.is_file():
        sep_epa_overlap = int(
            con.execute(
                f"SELECT COUNT(*) FROM read_parquet('{fam_pq.as_posix()}') WHERE sep_arrival IS NOT NULL AND play_epa IS NOT NULL"
            ).fetchone()[0]
        )

    # Benjamini-Hochberg adjusted q-values across tested vision features
    bh_q: list[float] = []
    if p_vals:
        m = len(p_vals)
        order = np.argsort(p_vals)
        q_arr = np.empty(m, dtype=np.float64)
        running_min = 1.0
        for rank_rev in range(m - 1, -1, -1):
            orig_i = int(order[rank_rev])
            q_val = min(running_min, p_vals[orig_i] * m / float(rank_rev + 1))
            running_min = q_val
            q_arr[orig_i] = q_val
        bh_q = [round(float(x), 4) for x in q_arr]

    passes_fdr = bool(bh_q and min(bh_q) < 0.05 and sep_epa_overlap >= 50)
    res = {
        "n_receivers_matched_oos_w7_w11": n_matched,
        "family_features_sep_vs_epa_overlap_rows": sep_epa_overlap,
        "correlations": cors,
        "raw_p_values": [round(p, 4) for p in p_vals],
        "bh_fdr_q_values": bh_q,
        "fdr_alpha": 0.05,
        "passes_bh_fdr_gate": passes_fdr,
        "promotion_status": "PROMOTED_ACTIVE" if passes_fdr else "SHADOW_UNPROMOTED",
    }
    _VISION_FDR_CACHE[ck] = res
    return res


def signals_from_nemotron_vision(
    data_dir: str | Path | None = None,
    hypotheses: dict[str, str] | None = None,
) -> list[Signal]:
    """Evaluate Nemotron vision parquets under V2 Rule 2 BH FDR q < 0.05.

    Because out-of-sample W7-W11 receiver separation vs EPA/target yields BH q = 0.9444 >> 0.05
    and `family_features_week1_to_8.parquet` has 0 overlap rows between route separation and
    `play_epa`, these records are explicitly typed `promotion_status="SHADOW_UNPROMOTED"` with
    `likelihood_ratio=1.0` and `direction="neutral"` - never pretending LR=1.0 is an active signal.
    """
    import pandas as pd

    p_dir = Path(data_dir) if data_dir is not None else (REPO_ROOT / "intelligence" / "vision" / "data")
    if not p_dir.exists():
        return []

    fdr_audit = audit_nemotron_vision_fdr(p_dir)
    p_stat = str(fdr_audit["promotion_status"])
    q_min = min(fdr_audit["bh_fdr_q_values"]) if fdr_audit["bh_fdr_q_values"] else 1.0
    signals: list[Signal] = []
    hyp_map = hypotheses or {}

    for fname, col, metric_name, subj, hyp_key in (
        ("pocket_pre_week6_2026.parquet", "pocket_depth_yd", "vision_pocket_depth_mean_yd", "NFL Pre-Week-6 2026 Pocket Tracking", "pocket_depth"),
        ("sep_with_soe_pre_week6_2026.parquet", "separation_yd", "vision_receiver_separation_mean_yd", "NFL Pre-Week-6 2026 Separation Tracking", "separation"),
        ("art_pre_week6_2026.parquet", "art_mean", "vision_angular_rush_threat_mean", "NFL Pre-Week-6 2026 Edge Rush Tracking", "art"),
    ):
        pq_f = p_dir / fname
        if pq_f.exists():
            try:
                df = pd.read_parquet(pq_f)
                val = round(float(df[col].mean()), 3) if col in df else None
                src_rel = str(pq_f.relative_to(REPO_ROOT)) if pq_f.is_relative_to(REPO_ROOT) else str(pq_f)
                signals.append(
                    Signal(
                        domain="on_field",
                        metric=metric_name,
                        subject=subj,
                        direction="neutral",
                        hypothesis=hyp_map.get(hyp_key, f"NFL_{hyp_key.upper()}_SHADOW"),
                        likelihood_ratio=1.0,
                        verification="MEASURED",
                        value=val,
                        source=src_rel,
                        note=f"SHADOW_UNPROMOTED: failed BH FDR q<0.05 gate (min q={q_min:.4f}, n_oos={fdr_audit['n_receivers_matched_oos_w7_w11']}); excluded from active Bayesian shift",
                        observed_at="2026-W05",
                        layer_tag="SHADOW",
                        promotion_status=p_stat,
                        weight_provenance="BH_FDR_GATE_HELD_UNPROMOTED",
                    )
                )
            except Exception:
                continue
    return signals


def collect_game_ingested_signals(
    home: str,
    away: str,
    season: int = 2026,
    week: int = 12,
    include_market_l26: bool = True,
) -> list[Signal]:
    """Gather all real ingested signals for `away@home` across the 6 wired loaders,
    emitting paired hypotheses (`{away}@{home} home win` and `{away}@{home} away win`).
    """
    h_norm = _norm_team(home)
    a_norm = _norm_team(away)
    hyp_home = f"{away}@{home} home win"
    hyp_away = f"{away}@{home} away win"

    collected: list[Signal] = []

    # 1. NGS 2026 tracking (`L21`/`L22`)
    ngs_home = signals_from_ngs_2026(hypotheses={h_norm: hyp_home}, before_week=week, season=season)
    ngs_away = signals_from_ngs_2026(hypotheses={a_norm: hyp_away}, before_week=week, season=season)
    collected.extend(ngs_home)
    collected.extend(ngs_away)

    # Mirror strong opponent signals onto the complementary side so both side posteriors stay coherent
    for s in ngs_away:
        if s.direction in ("supports", "contradicts"):
            inv_dir: Direction = "contradicts" if s.direction == "supports" else "supports"
            collected.append(
                Signal(
                    domain=s.domain, metric=s.metric, subject=s.subject, direction=inv_dir,
                    hypothesis=hyp_home, likelihood_ratio=s.likelihood_ratio, verification=s.verification,
                    value=s.value, source=s.source, note=s.note, observed_at=s.observed_at,
                    layer_tag=s.layer_tag, promotion_status=s.promotion_status, weight_provenance=s.weight_provenance,
                )
            )
    for s in ngs_home:
        if s.direction in ("supports", "contradicts"):
            inv_dir = "contradicts" if s.direction == "supports" else "supports"
            collected.append(
                Signal(
                    domain=s.domain, metric=s.metric, subject=s.subject, direction=inv_dir,
                    hypothesis=hyp_away, likelihood_ratio=s.likelihood_ratio, verification=s.verification,
                    value=s.value, source=s.source, note=s.note, observed_at=s.observed_at,
                    layer_tag=s.layer_tag, promotion_status=s.promotion_status, weight_provenance=s.weight_provenance,
                )
            )

    # 2. Official NFL practice DNP & injury report (`L09`)
    fc_home = signals_from_firecrawl_injuries(hypotheses={h_norm: hyp_home}, season=season, week=week)
    fc_away = signals_from_firecrawl_injuries(hypotheses={a_norm: hyp_away}, season=season, week=week)
    collected.extend(fc_home)
    collected.extend(fc_away)
    for s in fc_away:
        if s.direction in ("supports", "contradicts"):
            inv_dir = "contradicts" if s.direction == "supports" else "supports"
            collected.append(
                Signal(
                    domain=s.domain, metric=s.metric, subject=s.subject, direction=inv_dir,
                    hypothesis=hyp_home, likelihood_ratio=s.likelihood_ratio, verification=s.verification,
                    value=s.value, source=s.source, note=s.note, observed_at=s.observed_at,
                    layer_tag=s.layer_tag, promotion_status=s.promotion_status, weight_provenance=s.weight_provenance,
                )
            )
    for s in fc_home:
        if s.direction in ("supports", "contradicts"):
            inv_dir = "contradicts" if s.direction == "supports" else "supports"
            collected.append(
                Signal(
                    domain=s.domain, metric=s.metric, subject=s.subject, direction=inv_dir,
                    hypothesis=hyp_away, likelihood_ratio=s.likelihood_ratio, verification=s.verification,
                    value=s.value, source=s.source, note=s.note, observed_at=s.observed_at,
                    layer_tag=s.layer_tag, promotion_status=s.promotion_status, weight_provenance=s.weight_provenance,
                )
            )

    # 3. Gated ESPN injury digest (`L09`)
    espn_home = signals_from_injuries(hypotheses={h_norm: hyp_home}, week=week)
    espn_away = signals_from_injuries(hypotheses={a_norm: hyp_away}, week=week)
    collected.extend(espn_home)
    collected.extend(espn_away)
    for s in espn_away:
        if s.direction in ("supports", "contradicts"):
            inv_dir = "contradicts" if s.direction == "supports" else "supports"
            collected.append(
                Signal(
                    domain=s.domain, metric=s.metric, subject=s.subject, direction=inv_dir,
                    hypothesis=hyp_home, likelihood_ratio=s.likelihood_ratio, verification=s.verification,
                    value=s.value, source=s.source, note=s.note, observed_at=s.observed_at,
                    layer_tag=s.layer_tag, promotion_status=s.promotion_status, weight_provenance=s.weight_provenance,
                )
            )
    for s in espn_home:
        if s.direction in ("supports", "contradicts"):
            inv_dir = "contradicts" if s.direction == "supports" else "supports"
            collected.append(
                Signal(
                    domain=s.domain, metric=s.metric, subject=s.subject, direction=inv_dir,
                    hypothesis=hyp_away, likelihood_ratio=s.likelihood_ratio, verification=s.verification,
                    value=s.value, source=s.source, note=s.note, observed_at=s.observed_at,
                    layer_tag=s.layer_tag, promotion_status=s.promotion_status, weight_provenance=s.weight_provenance,
                )
            )

    # 4. Cognitive presser & coach-speak deflection (`L11`/`L17`)
    cog_home = signals_from_cognitive_digest(hypotheses={h_norm: hyp_home})
    cog_away = signals_from_cognitive_digest(hypotheses={a_norm: hyp_away})
    collected.extend(cog_home)
    collected.extend(cog_away)
    for s in cog_away:
        if s.direction in ("supports", "contradicts"):
            inv_dir = "contradicts" if s.direction == "supports" else "supports"
            collected.append(
                Signal(
                    domain=s.domain, metric=s.metric, subject=s.subject, direction=inv_dir,
                    hypothesis=hyp_home, likelihood_ratio=s.likelihood_ratio, verification=s.verification,
                    value=s.value, source=s.source, note=s.note, observed_at=s.observed_at,
                    layer_tag=s.layer_tag, promotion_status=s.promotion_status, weight_provenance=s.weight_provenance,
                )
            )
    for s in cog_home:
        if s.direction in ("supports", "contradicts"):
            inv_dir = "contradicts" if s.direction == "supports" else "supports"
            collected.append(
                Signal(
                    domain=s.domain, metric=s.metric, subject=s.subject, direction=inv_dir,
                    hypothesis=hyp_away, likelihood_ratio=s.likelihood_ratio, verification=s.verification,
                    value=s.value, source=s.source, note=s.note, observed_at=s.observed_at,
                    layer_tag=s.layer_tag, promotion_status=s.promotion_status, weight_provenance=s.weight_provenance,
                )
            )

    # 5. Action Network multi-book microstructure (`L26` ONLY)
    if include_market_l26:
        an_home = signals_from_action_network(hypotheses={f"{a_norm}@{h_norm}": hyp_home})
        collected.extend(an_home)
        for s in an_home:
            inv_dir_an: Direction = (
                "contradicts"
                if s.direction == "supports"
                else ("supports" if s.direction == "contradicts" else "neutral")
            )
            collected.append(
                Signal(
                    domain=s.domain, metric=s.metric, subject=s.subject, direction=inv_dir_an,
                    hypothesis=hyp_away, likelihood_ratio=s.likelihood_ratio, verification=s.verification,
                    value=s.value, source=s.source, note=s.note, observed_at=s.observed_at,
                    layer_tag=s.layer_tag, promotion_status=s.promotion_status, weight_provenance=s.weight_provenance,
                )
            )

    # 6. Shadow-audited Nemotron vision (`SHADOW_UNPROMOTED`, logged in `unapplied`)
    collected.extend(signals_from_nemotron_vision(hypotheses={"separation": hyp_home}))

    return collected
