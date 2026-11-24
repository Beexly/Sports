"""
Week 12 Thanksgiving 5-Game Causal Engine, Wave H Equations & Live JEV Card Builder.

Evaluates the 5 Thanksgiving-window NFL games (Nov 25-27: GB@LA, CHI@DET, PHI@DAL,
KC@BUF, DEN@PIT) using:
  1. Full 2026 Weeks 1-11 causal states from `data/nflverse/pbp_2026_w1_w11.parquet`
     (`CompactHMNNSequentialFilter`, `VariationalDropConnectHMNN` 15-feature ELBO,
     causal L2-logistic + 40-draw bootstrap ensemble, and split-env Beta-smoothed
     centered-logit calibration).
  2. Wave H equations: opponent-adjusted pass-rush Ridge, aerodynamic drag &
     kicking difficulty weather index, Prony rest/fatigue decay, and Ghost YAC/CPOE.
  3. Live ESPN Week 12 odds, kickoffs, venues & injury reports + Open-Meteo weather.
  4. Live TypeSafe Jev situational synthesis (`jevkit.client.ask`) bounded within +/-0.08 logit.
  5. Conjunction gate (`evaluate_sniper_candidate`) + paywall-safe Stage-5 receipt merge
     into `data/published/active_sniper_card.json` (never leaks pick selections).
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional, Tuple
import urllib.request

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from intelligence.models.hmnn_sequential_filter import (
    CompactHMNNSequentialFilter,
    VariationalDropConnectHMNN,
    sigmoid,
)
from intelligence.models.ocr_extracted_physics_and_trench_equations import (
    aerodynamic_drag_and_weather_suppression,
    buffer_free_continual_gate,
    conformal_mahalanobis_whitening,
    fit_opponent_adjusted_pass_rush_ridge,
    ghost_yac_and_coverage_disguise_delta,
    short_week_prony_fatigue_decay,
)
from scripts.ops.commit_sniper_slate_to_neon_and_r2 import write_commitment_bundle
from scripts.ops.gse_sniper_card import (
    ACTIVE_CARD_PATH,
    SniperCandidate,
    evaluate_sniper_candidate,
)
from scripts.ops.verify_sniper_walkforward_2026 import (
    PBP_2026_PATH,
    REPORT_OUT_PATH as WALKFORWARD_REPORT_PATH,
    _build_game_table,
)

W12_CARD_OUT_PATH = REPO_ROOT / "data" / "engine" / "week12_thanksgiving_calibrated_sniper_card_2026_11_26.json"
W12_PACK_OUT_PATH = REPO_ROOT / "data" / "engine" / "week12_thanksgiving_pack_2026_11_26.json"
W12_MERKLE_OUT_PATH = REPO_ROOT / "data" / "engine" / "week12_thanksgiving_merkle_commitment.json"
DEFAULT_DOWNLOADS_CSV_PATH = Path(r"C:\Users\Garrett\Downloads\WEEK12_THANKSGIVING_5GAME_SNIPER_2026_11_26.csv")

ESPN_TO_NFLVERSE = {"LAR": "LA", "WSH": "WAS"}
INDOOR_DOME_TEAMS = {"LA", "DET", "DAL", "ARI", "ATL", "HOU", "IND", "LV", "MIN", "NO"}

OUTDOOR_COORDS: Dict[str, Tuple[float, float]] = {
    "BUF": (42.7738, -78.7870),
    "PIT": (40.4468, -80.0158),
}

FALLBACK_W12_GAMES: List[Dict[str, Any]] = [
    {
        "event_id": "401873079",
        "game_id": "2026_12_GB_LA",
        "away_team": "GB",
        "home_team": "LA",
        "matchup": "GB@LA",
        "commence_time_utc": "2026-11-26T01:00:00Z",
        "gameday": "2026-11-25",
        "weekday": "Wednesday",
        "roof": "dome",
        "spread_line": 2.5,
        "total_line": 44.5,
        "div_game": 0,
        "injuries": {"GB": [], "LA": []},
    },
    {
        "event_id": "401873081",
        "game_id": "2026_12_CHI_DET",
        "away_team": "CHI",
        "home_team": "DET",
        "matchup": "CHI@DET",
        "commence_time_utc": "2026-11-26T18:00:00Z",
        "gameday": "2026-11-26",
        "weekday": "Thursday",
        "roof": "dome",
        "spread_line": -2.5,
        "total_line": 55.5,
        "div_game": 1,
        "injuries": {"CHI": [], "DET": []},
    },
    {
        "event_id": "401873080",
        "game_id": "2026_12_PHI_DAL",
        "away_team": "PHI",
        "home_team": "DAL",
        "matchup": "PHI@DAL",
        "commence_time_utc": "2026-11-26T21:30:00Z",
        "gameday": "2026-11-26",
        "weekday": "Thursday",
        "roof": "dome",
        "spread_line": 8.5,
        "total_line": 48.5,
        "div_game": 1,
        "injuries": {"PHI": [], "DAL": []},
    },
    {
        "event_id": "401873082",
        "game_id": "2026_12_KC_BUF",
        "away_team": "KC",
        "home_team": "BUF",
        "matchup": "KC@BUF",
        "commence_time_utc": "2026-11-27T01:20:00Z",
        "gameday": "2026-11-26",
        "weekday": "Thursday",
        "roof": "outdoors",
        "spread_line": 3.0,
        "total_line": 48.5,
        "div_game": 0,
        "injuries": {"KC": [], "BUF": []},
    },
    {
        "event_id": "401873083",
        "game_id": "2026_12_DEN_PIT",
        "away_team": "DEN",
        "home_team": "PIT",
        "matchup": "DEN@PIT",
        "commence_time_utc": "2026-11-27T20:00:00Z",
        "gameday": "2026-11-27",
        "weekday": "Friday",
        "roof": "outdoors",
        "spread_line": -3.0,
        "total_line": 38.5,
        "div_game": 0,
        "injuries": {"DEN": [], "PIT": []},
    },
]

DIVISIONAL_PAIRS = {
    frozenset({"CHI", "DET"}),
    frozenset({"PHI", "DAL"}),
}


def _norm_team(abbr: str) -> str:
    clean = str(abbr or "").strip().upper()
    return ESPN_TO_NFLVERSE.get(clean, clean)


def _logit(pv: float) -> float:
    c = float(np.clip(pv, 0.05, 0.95))
    return math.log(c / (1.0 - c))


def _parse_espn_home_spread(details: str, home_team: str, away_team: str, default_spread: float) -> float:
    """Convert ESPN `odds.details` ('LAR -2.5', 'CHI -2.5') to nflverse home_spread_line (+ = home favored)."""
    raw = str(details or "").strip().upper()
    if not raw or raw in {"EVEN", "PK", "PICK"}:
        return 0.0 if raw in {"EVEN", "PK", "PICK"} else default_spread
    m = re.match(r"^([A-Z]{2,4})\s+([+-]?\d+(?:\.\d+)?)$", raw)
    if not m:
        return default_spread
    fav_team = _norm_team(m.group(1))
    val = float(m.group(2))
    # ESPN syntax '<TEAM> -2.5' uses negative numbers for favorite; nflverse uses +points for home favorite
    mag = abs(val)
    if fav_team == home_team:
        return mag if val <= 0 else -mag
    if fav_team == away_team:
        return -mag if val <= 0 else mag
    return default_spread


def _normalize_iso_utc(raw_dt: str) -> str:
    s = str(raw_dt or "").strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fetch_live_w12_thanksgiving_slate() -> List[Dict[str, Any]]:
    """Fetch live Week 12 Thanksgiving-window slate & injury summaries from ESPN, failing open to snapshot defaults."""
    by_matchup: Dict[str, Dict[str, Any]] = {g["matchup"]: json.loads(json.dumps(g)) for g in FALLBACK_W12_GAMES}
    try:
        sb_url = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?week=12&seasontype=2"
        req = urllib.request.Request(sb_url, headers={"User-Agent": "Mozilla/5.0 GSE-Thanksgiving/1.0"})
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            doc = json.loads(resp.read().decode("utf-8", errors="ignore"))
        for ev in doc.get("events") or []:
            raw_date = str(ev.get("date") or "")
            if raw_date[:10] not in ("2026-11-25", "2026-11-26", "2026-11-27", "2026-11-28"):
                continue
            comp = (ev.get("competitions") or [{}])[0]
            competitors = comp.get("competitors") or []
            home_comp = next((c for c in competitors if c.get("homeAway") == "home"), {})
            away_comp = next((c for c in competitors if c.get("homeAway") == "away"), {})
            ht = _norm_team((home_comp.get("team") or {}).get("abbreviation", ""))
            at = _norm_team((away_comp.get("team") or {}).get("abbreviation", ""))
            if not ht or not at:
                continue
            matchup = f"{at}@{ht}"
            if matchup not in by_matchup:
                continue
            row = by_matchup[matchup]
            row["event_id"] = str(ev.get("id") or row["event_id"])
            row["commence_time_utc"] = _normalize_iso_utc(raw_date)
            odds = (comp.get("odds") or [{}])[0]
            row["spread_line"] = _parse_espn_home_spread(
                str(odds.get("details") or ""),
                ht,
                at,
                float(row["spread_line"]),
            )
            if odds.get("overUnder") is not None:
                row["total_line"] = float(odds["overUnder"])
            venue_indoor = bool((comp.get("venue") or {}).get("indoor"))
            row["roof"] = "dome" if (venue_indoor or ht in INDOOR_DOME_TEAMS) else "outdoors"
            row["div_game"] = 1 if frozenset({ht, at}) in DIVISIONAL_PAIRS else 0

            # Pull injury list per game
            try:
                s_url = f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={row['event_id']}"
                req2 = urllib.request.Request(s_url, headers={"User-Agent": "Mozilla/5.0 GSE-Thanksgiving/1.0"})
                with urllib.request.urlopen(req2, timeout=6.0) as r2:
                    summ = json.loads(r2.read().decode("utf-8", errors="ignore"))
                inj_map: Dict[str, List[str]] = {at: [], ht: []}
                for blk in summ.get("injuries") or []:
                    tm_abbr = _norm_team((blk.get("team") or {}).get("abbreviation", ""))
                    for item in blk.get("injuries") or []:
                        st = str(item.get("status") or "").strip()
                        if st.upper() in {"ACTIVE", "PROBABLE"}:
                            continue
                        ath = item.get("athlete") or {}
                        pos = (ath.get("position") or {}).get("abbreviation", "")
                        nm = ath.get("displayName", "")
                        if nm:
                            inj_map.setdefault(tm_abbr, []).append(f"{nm} ({pos}): {st}")
                row["injuries"] = inj_map
            except Exception:
                pass
    except Exception:
        pass
    return list(by_matchup.values())


def fetch_outdoor_weather_for_team(home_team: str, commence_time_utc: str) -> Tuple[float, float]:
    """Fetch live Open-Meteo temperature (F) and wind speed (mph) at kickoff hour for outdoor stadiums."""
    coords = OUTDOOR_COORDS.get(home_team.upper())
    if not coords:
        return 70.0, 0.0
    lat, lon = coords
    try:
        target_day = commence_time_utc[:10]
        target_hr = int(commence_time_utc[11:13])
        url = (
            f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
            "&hourly=temperature_2m,wind_speed_10m&temperature_unit=fahrenheit"
            f"&wind_speed_unit=mph&timezone=UTC&start_date={target_day}&end_date={target_day}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 GSE-Weather/1.0"})
        with urllib.request.urlopen(req, timeout=6.0) as resp:
            doc = json.loads(resp.read().decode("utf-8", errors="ignore"))
        hourly = doc.get("hourly") or {}
        times = hourly.get("time") or []
        temps = hourly.get("temperature_2m") or []
        winds = hourly.get("wind_speed_10m") or []
        best_idx = 0
        for idx, t in enumerate(times):
            if str(t).endswith(f"T{target_hr:02d}:00"):
                best_idx = idx
                break
        if temps and winds:
            return float(temps[best_idx]), float(winds[best_idx])
    except Exception:
        pass
    return 40.0, 10.0


def _run_jev_thanksgiving_synthesis(game_state: Dict[str, Any], fetch_live: bool) -> Dict[str, Any]:
    fallback = {
        "status": "fallback_neutral",
        "home_cover_situational_tilt": {"choice": "neutral", "probabilities": {"away": 0.25, "neutral": 0.50, "home": 0.25}},
        "scoring_tempo_tilt": {"choice": "neutral", "probabilities": {"lower": 0.25, "neutral": 0.50, "higher": 0.25}},
        "short_week_upset_risk": {"noul": 0.50},
    }
    if not fetch_live:
        return fallback
    jev_root = Path(r"C:\Users\Garrett\hermes-jev-skills")
    if jev_root.is_dir() and str(jev_root) not in sys.path:
        sys.path.insert(0, str(jev_root))
    try:
        from jevkit.client import ask as jev_ask, choice as jev_choice, noul as jev_noul

        qs = {
            "home_cover_situational_tilt": jev_choice(
                "Given live injuries, rest differential, trench pass-rush ratings, indoor/outdoor weather, and market spread, which ATS side receives the clearest situational boost?",
                {
                    "away": "Road team benefits from matchup/rest/dome situational edge",
                    "neutral": "Situational factors balanced relative to spread",
                    "home": "Home team benefits from matchup/rest/home situational edge",
                },
            ),
            "scoring_tempo_tilt": jev_choice(
                "Relative to the posted market total and stadium weather/roof, does scoring environment tilt lower, neutral, or higher?",
                {
                    "lower": "Wind/fatigue/pass suppression pulls scoring below posted total",
                    "neutral": "Balanced scoring pace around posted total",
                    "higher": "Dome speed or coverage injuries elevate scoring pace",
                },
            ),
            "short_week_upset_risk": jev_noul(
                "Does Thanksgiving short-week fatigue or key injury concentration create elevated ATS upset variance against the favorite?"
            ),
        }
        resp = jev_ask(state=game_state, questions=qs, timeout=10.0, retries=1)
        if isinstance(resp, dict) and isinstance(resp.get("answers"), dict):
            ans = resp["answers"]
            return {
                "status": "live_jev_w12",
                **ans,
            }
    except Exception:
        pass
    return fallback


def build_week12_thanksgiving_sniper_card(
    pbp_path: Path = PBP_2026_PATH,
    walkforward_report_path: Path = WALKFORWARD_REPORT_PATH,
    card_out_path: Path = W12_CARD_OUT_PATH,
    pack_out_path: Path = W12_PACK_OUT_PATH,
    merkle_out_path: Path = W12_MERKLE_OUT_PATH,
    active_card_path: Path = ACTIVE_CARD_PATH,
    downloads_csv_path: Optional[Path] = DEFAULT_DOWNLOADS_CSV_PATH,
    fetch_live: bool = True,
    now_utc: Optional[datetime] = None,
) -> Dict[str, Any]:
    now = now_utc or datetime.now(timezone.utc)
    wf_doc = json.loads(walkforward_report_path.read_text(encoding="utf-8")) if walkforward_report_path.is_file() else {}
    wf_sniper = wf_doc.get("sniper5_filtered") or {}
    walkforward_verified = bool(wf_sniper.get("walkforward_verified_positive"))

    cols = [
        "game_id", "week", "game_date", "div_game", "home_team", "away_team", "home_score", "away_score",
        "spread_line", "total_line", "roof", "wind", "temp", "play_type", "posteam",
        "down", "yardline_100", "epa", "air_epa", "yac_epa", "xyac_epa", "cpoe",
        "sack", "qb_hit", "interception", "fumble_lost", "success", "third_down_converted",
        "touchdown",
    ]
    df = pd.read_parquet(pbp_path, columns=cols)
    games = _build_game_table(df)

    hmnn = CompactHMNNSequentialFilter()
    elbo_hmnn = VariationalDropConnectHMNN(n_features=15, gamma=0.78, phi=0.25, alpha=0.88, sigma=0.22, c=4.0)
    team_hist_metrics: Dict[str, Dict[str, List[float]]] = {}
    team_last_game_date: Dict[str, pd.Timestamp] = {}
    trench_matchups_seen: List[Tuple[str, str, float]] = []

    def _tm_avg(team: str, key: str, default: float) -> float:
        vals = (team_hist_metrics.get(team.upper()) or {}).get(key) or []
        if not vals:
            return default
        w = np.array([0.82 ** i for i in range(len(vals) - 1, -1, -1)], dtype=np.float64)
        return float(np.sum(np.array(vals, dtype=np.float64) * w) / np.sum(w))

    raw_feat_history: List[np.ndarray] = []
    lr_feat_history: List[np.ndarray] = []
    lr_y_history: List[int] = []
    env_cal_history: Dict[str, List[Tuple[float, int]]] = {"indoor_dome": [], "outdoor": []}

    for week in sorted(games["week"].unique()):
        wk_df = games[games["week"] == week]
        trench_ratings = fit_opponent_adjusted_pass_rush_ridge(trench_matchups_seen, l2_alpha=4.0)
        wk_rows: List[Tuple[Any, np.ndarray, np.ndarray, Dict[str, Any]]] = []
        for idx, row in wk_df.iterrows():
            ht = str(row["home_team"]).upper()
            at = str(row["away_team"]).upper()
            spread = float(row["spread_line"])
            roof = str(row["roof"])
            wind_mph = float(row["wind"])
            temp_f = float(row["temp"])

            h_prot, h_rush = trench_ratings.get(ht, (0.0, 0.0))
            a_prot, a_rush = trench_ratings.get(at, (0.0, 0.0))
            trench_diff = (h_prot - a_rush) - (a_prot - h_rush)
            luck_diff = (_tm_avg(ht, "off_luck_epa", 0.0) - _tm_avg(at, "def_luck_epa", 0.0)) - (
                _tm_avg(at, "off_luck_epa", 0.0) - _tm_avg(ht, "def_luck_epa", 0.0)
            )
            epa_resid = luck_diff - (spread / 32.0)
            h_ghost = ghost_yac_and_coverage_disguise_delta(_tm_avg(ht, "yac_over_exp", 0.0), 0.0, _tm_avg(ht, "cpoe", 0.0))
            a_ghost = ghost_yac_and_coverage_disguise_delta(_tm_avg(at, "yac_over_exp", 0.0), 0.0, _tm_avg(at, "cpoe", 0.0))
            air_diff = _tm_avg(ht, "air_epa", 0.0) - _tm_avg(at, "air_epa", 0.0)
            ed_diff = _tm_avg(ht, "early_down_succ", 0.45) - _tm_avg(at, "early_down_succ", 0.45)
            td3_diff = _tm_avg(ht, "third_down_conv", 0.38) - _tm_avg(at, "third_down_conv", 0.38)
            rz_diff = _tm_avg(ht, "rz_td_rate", 0.22) - _tm_avg(at, "rz_td_rate", 0.22)
            wx = aerodynamic_drag_and_weather_suppression(temp_f=temp_f, wind_mph=wind_mph, roof=roof)
            cur_dt = pd.to_datetime(row["game_date"], errors="coerce")

            def _rest_days(tm: str) -> float:
                prev_dt = team_last_game_date.get(tm)
                if pd.isna(cur_dt) or prev_dt is None or pd.isna(prev_dt):
                    return 7.0
                return float(max(3.0, min(14.0, (cur_dt - prev_dt).days)))

            prony = short_week_prony_fatigue_decay(_rest_days(ht), _rest_days(at), bool(float(row["div_game"] or 0) > 0))
            base_feats, env = hmnn.build_matchup_features(home_team=ht, away_team=at, spread_line=spread, roof=roof, wind_mph=wind_mph)
            key_num_prox = 1.0 if min(abs(abs(spread) - 3.0), abs(abs(spread) - 7.0)) <= 0.5 else 0.0
            feat14 = np.concatenate(
                [
                    base_feats,
                    np.array(
                        [
                            trench_diff,
                            luck_diff,
                            h_ghost - a_ghost,
                            air_diff,
                            ed_diff,
                            td3_diff + 0.5 * rz_diff,
                            wx["passing_suppression_index"],
                            key_num_prox,
                            prony["rest_fatigue_edge"],
                        ],
                        dtype=np.float64,
                    ),
                ]
            )
            ats_diff = hmnn.get_state(ht).ats_margin_ewma - hmnn.get_state(at).ats_margin_ewma
            feat11_lr = np.array(
                [
                    1.0 if env == "indoor_dome" else 0.0,
                    spread / 14.0,
                    epa_resid,
                    ed_diff,
                    td3_diff,
                    rz_diff,
                    trench_diff,
                    ats_diff / 10.0,
                    float(row["div_game"] or 0),
                    prony["rest_fatigue_edge"],
                    wx["passing_suppression_index"],
                ],
                dtype=np.float64,
            )
            bp = hmnn.predict_ats_home_posterior(
                home_team=ht, away_team=at, spread_line=spread, roof=roof, wind_mph=wind_mph,
                n_samples=60, seed=202600 + int(week) * 100 + int(idx),
            )
            wk_rows.append((row, feat14, feat11_lr, bp))

        X_cur = np.stack([item[1] for item in wk_rows], axis=0)
        X_cur_lr = np.stack([item[2] for item in wk_rows], axis=0)
        Z_cur = conformal_mahalanobis_whitening(np.stack(raw_feat_history, axis=0), X_cur, gamma=0.05)[1] if len(raw_feat_history) >= 16 else X_cur
        elbo_preds = elbo_hmnn.predict_posterior(Z_cur, n_samples=150, seed=2026 + int(week))

        has_causal_lr = len(lr_feat_history) >= 24 and len(set(lr_y_history)) >= 2
        if has_causal_lr and len(wk_rows) > 0:
            sc_tmp = StandardScaler()
            X_h_s = sc_tmp.fit_transform(np.vstack(lr_feat_history))
            clf_tmp = LogisticRegression(C=0.15, max_iter=500).fit(X_h_s, np.array(lr_y_history, dtype=np.int64))
            lr_mean = clf_tmp.predict_proba(sc_tmp.transform(X_cur_lr))[:, 1]
        else:
            lr_mean = np.array([float(x[3]["p_home_cover"]) for x in wk_rows], dtype=np.float64)

        wk_raw_X: List[np.ndarray] = []
        wk_lr_X: List[np.ndarray] = []
        wk_y: List[int] = []
        for i_row, (row, feat14, feat11_lr, base_pred) in enumerate(wk_rows):
            mvs = float(row["home_vs_spread"])
            if abs(mvs) >= 1e-6:
                hc = 1 if mvs > 0 else 0
                env = str(base_pred["environment"])
                raw_blend = 0.80 * float(lr_mean[i_row]) + 0.20 * float(elbo_preds["p_mean"][i_row]) if int(week) >= 4 else float(base_pred["p_home_cover"])
                wk_raw_X.append(feat14)
                wk_lr_X.append(feat11_lr)
                wk_y.append(hc)
                env_cal_history.setdefault(env, []).append((raw_blend, hc))

        if wk_raw_X:
            _, Z_wk = conformal_mahalanobis_whitening(np.stack(raw_feat_history + wk_raw_X, axis=0), np.stack(wk_raw_X, axis=0), gamma=0.05)
            prev_m = elbo_hmnn.m.copy()
            elbo_hmnn.fit_step_elbo(Z_wk, np.array(wk_y, dtype=np.float64), epochs=15, lr=0.03, kl_weight=0.35, seed=2026 + int(week))
            elbo_hmnn.m = buffer_free_continual_gate(prev_m, elbo_hmnn.m, gate_strength=0.55)
            raw_feat_history.extend(wk_raw_X)
            lr_feat_history.extend(wk_lr_X)
            lr_y_history.extend(wk_y)

        for _, row in wk_df.iterrows():
            ht = str(row["home_team"]).upper()
            at = str(row["away_team"]).upper()
            hmnn.update_from_settled_game(
                home_team=ht, away_team=at,
                home_off_epa=float(row["home_luck_neutral_epa"]), away_off_epa=float(row["away_luck_neutral_epa"]),
                home_margin_vs_spread=float(row["home_vs_spread"]),
                home_plays=float(row["home_n_plays"]), away_plays=float(row["away_n_plays"]),
            )
            trench_matchups_seen.append((ht, at, float(row["home_pressure_rate"])))
            trench_matchups_seen.append((at, ht, float(row["away_pressure_rate"])))
            for tm_off, pfx_off, pfx_def in ((ht, "home", "away"), (at, "away", "home")):
                bucket = team_hist_metrics.setdefault(tm_off, {})
                bucket.setdefault("off_luck_epa", []).append(float(row[f"{pfx_off}_luck_neutral_epa"]))
                bucket.setdefault("def_luck_epa", []).append(-float(row[f"{pfx_def}_luck_neutral_epa"]))
                for mkey in ("yac_over_exp", "cpoe", "air_epa", "early_down_succ", "third_down_conv", "rz_td_rate"):
                    bucket.setdefault(mkey, []).append(float(row[f"{pfx_off}_{mkey}"]))
            cur_dt = pd.to_datetime(row["game_date"], errors="coerce")
            if not pd.isna(cur_dt):
                team_last_game_date[ht] = cur_dt
                team_last_game_date[at] = cur_dt

    # Fit full causal W1-11 L2-Logistic + 40-draw bootstrap ensemble BEFORE Week 12 evaluation
    trench_w11 = fit_opponent_adjusted_pass_rush_ridge(trench_matchups_seen, l2_alpha=4.0)
    scaler_full = StandardScaler()
    X_hist_lr_s = scaler_full.fit_transform(np.vstack(lr_feat_history))
    y_hist_arr = np.array(lr_y_history, dtype=np.int64)
    clf_full = LogisticRegression(C=0.15, max_iter=500).fit(X_hist_lr_s, y_hist_arr)

    rng_boot = np.random.default_rng(202612)
    boot_models: List[LogisticRegression] = []
    for _ in range(40):
        b_idx = rng_boot.integers(0, len(y_hist_arr), size=len(y_hist_arr))
        if len(np.unique(y_hist_arr[b_idx])) < 2:
            continue
        boot_models.append(LogisticRegression(C=0.15, max_iter=300).fit(X_hist_lr_s[b_idx], y_hist_arr[b_idx]))

    # Evaluate the 5 Thanksgiving Week 12 games
    w12_slate = fetch_live_w12_thanksgiving_slate() if fetch_live else [json.loads(json.dumps(g)) for g in FALLBACK_W12_GAMES]
    evaluations: List[Dict[str, Any]] = []
    approved_candidates: List[Tuple[SniperCandidate, Dict[str, Any]]] = []
    pack_games: List[Dict[str, Any]] = []

    X_raw_hist_mat = np.stack(raw_feat_history, axis=0)
    for idx_g, g in enumerate(w12_slate):
        ht = str(g["home_team"]).upper()
        at = str(g["away_team"]).upper()
        spread = float(g["spread_line"])
        total_line = float(g["total_line"])
        roof = str(g["roof"]).lower()
        commence_utc = str(g["commence_time_utc"])
        temp_f, wind_mph = fetch_outdoor_weather_for_team(ht, commence_utc) if (fetch_live and roof == "outdoors") else ((70.0, 0.0) if roof == "dome" else (40.0, 10.0))

        h_prot, h_rush = trench_w11.get(ht, (0.0, 0.0))
        a_prot, a_rush = trench_w11.get(at, (0.0, 0.0))
        trench_diff = (h_prot - a_rush) - (a_prot - h_rush)
        luck_diff = (_tm_avg(ht, "off_luck_epa", 0.0) - _tm_avg(at, "def_luck_epa", 0.0)) - (
            _tm_avg(at, "off_luck_epa", 0.0) - _tm_avg(ht, "def_luck_epa", 0.0)
        )
        epa_resid = luck_diff - (spread / 32.0)
        h_ghost = ghost_yac_and_coverage_disguise_delta(_tm_avg(ht, "yac_over_exp", 0.0), 0.0, _tm_avg(ht, "cpoe", 0.0))
        a_ghost = ghost_yac_and_coverage_disguise_delta(_tm_avg(at, "yac_over_exp", 0.0), 0.0, _tm_avg(at, "cpoe", 0.0))
        air_diff = _tm_avg(ht, "air_epa", 0.0) - _tm_avg(at, "air_epa", 0.0)
        ed_diff = _tm_avg(ht, "early_down_succ", 0.45) - _tm_avg(at, "early_down_succ", 0.45)
        td3_diff = _tm_avg(ht, "third_down_conv", 0.38) - _tm_avg(at, "third_down_conv", 0.38)
        rz_diff = _tm_avg(ht, "rz_td_rate", 0.22) - _tm_avg(at, "rz_td_rate", 0.22)
        wx = aerodynamic_drag_and_weather_suppression(temp_f=temp_f, wind_mph=wind_mph, roof=roof)

        kick_dt = pd.to_datetime(commence_utc[:10], errors="coerce")

        def _rest_w12(tm: str) -> float:
            prev_dt = team_last_game_date.get(tm)
            if pd.isna(kick_dt) or prev_dt is None or pd.isna(prev_dt):
                return 7.0
            return float(max(3.0, min(14.0, (kick_dt - prev_dt).days)))

        rest_home_d = _rest_w12(ht)
        rest_away_d = _rest_w12(at)
        prony = short_week_prony_fatigue_decay(rest_home_d, rest_away_d, bool(g.get("div_game", 0)))
        base_feats, env = hmnn.build_matchup_features(home_team=ht, away_team=at, spread_line=spread, roof=roof, wind_mph=wind_mph)
        key_num_prox = 1.0 if min(abs(abs(spread) - 3.0), abs(abs(spread) - 7.0)) <= 0.5 else 0.0

        feat14 = np.concatenate(
            [
                base_feats,
                np.array(
                    [
                        trench_diff,
                        luck_diff,
                        h_ghost - a_ghost,
                        air_diff,
                        ed_diff,
                        td3_diff + 0.5 * rz_diff,
                        wx["passing_suppression_index"],
                        key_num_prox,
                        prony["rest_fatigue_edge"],
                    ],
                    dtype=np.float64,
                ),
            ]
        )
        ats_diff = hmnn.get_state(ht).ats_margin_ewma - hmnn.get_state(at).ats_margin_ewma
        feat11_lr = np.array(
            [
                1.0 if env == "indoor_dome" else 0.0,
                spread / 14.0,
                epa_resid,
                ed_diff,
                td3_diff,
                rz_diff,
                trench_diff,
                ats_diff / 10.0,
                float(g.get("div_game", 0)),
                prony["rest_fatigue_edge"],
                wx["passing_suppression_index"],
            ],
            dtype=np.float64,
        )

        _, Z_g = conformal_mahalanobis_whitening(X_raw_hist_mat, feat14.reshape(1, -1), gamma=0.05)
        ep = elbo_hmnn.predict_posterior(Z_g, n_samples=150, seed=20261200 + idx_g)
        X_g_s = scaler_full.transform(feat11_lr.reshape(1, -1))
        raw_lr_p = float(clf_full.predict_proba(X_g_s)[0, 1])
        boot_probs = [float(bm.predict_proba(X_g_s)[0, 1]) for bm in boot_models] or [raw_lr_p]
        raw_lr_lo = float(np.quantile(boot_probs, 0.10))
        raw_lr_hi = float(np.quantile(boot_probs, 0.90))

        ehist = env_cal_history.get(env, [])
        alpha_env = 4.0 if env == "indoor_dome" else 8.0
        slope_env = 0.10 if env == "indoor_dome" else 0.55
        base_p_env = (sum(y for _, y in ehist) + alpha_env * 0.5) / (len(ehist) + alpha_env)
        base_logit_env = _logit(base_p_env)
        mean_raw_logit_env = float(np.mean([_logit(p) for p, _ in ehist])) if ehist else 0.0

        def _apply_env_cal(pv: float) -> float:
            return float(np.clip(sigmoid(base_logit_env + slope_env * (_logit(pv) - mean_raw_logit_env)), 0.08, 0.92))

        raw_blend_p = 0.80 * raw_lr_p + 0.20 * float(ep["p_mean"][0])
        raw_blend_lo = 0.80 * raw_lr_lo + 0.20 * float(ep["p_low_90"][0])
        raw_blend_hi = 0.80 * raw_lr_hi + 0.20 * float(ep["p_high_90"][0])

        jev_state = {
            "matchup": g["matchup"],
            "commence_time_utc": commence_utc,
            "environment": env,
            "roof": roof,
            "market": {"home_team": ht, "home_spread_fav": spread, "total": total_line},
            "weather": {"temp_f": round(temp_f, 1), "wind_mph": round(wind_mph, 1), **wx},
            "rest": {"away_days": rest_away_d, "home_days": rest_home_d, **prony},
            "trench": {
                at: {"pass_prot": round(a_prot, 4), "pass_rush": round(a_rush, 4)},
                ht: {"pass_prot": round(h_prot, 4), "pass_rush": round(h_rush, 4)},
            },
            "injuries": g.get("injuries") or {},
        }
        jev_ans = _run_jev_thanksgiving_synthesis(jev_state, fetch_live=fetch_live)
        hc_probs = (jev_ans.get("home_cover_situational_tilt") or {}).get("probabilities") or {}
        upset_noul = float((jev_ans.get("short_week_upset_risk") or {}).get("noul") or 0.50)
        fav_sign = 1.0 if spread > 0 else (-1.0 if spread < 0 else 0.0)
        upset_home_nudge = -0.35 * fav_sign * (upset_noul - 0.50)
        jev_logit_nudge = float(
            np.clip(0.08 * ((float(hc_probs.get("home", 0.25)) - float(hc_probs.get("away", 0.25))) + upset_home_nudge), -0.08, 0.08)
        )

        p_home = float(np.clip(sigmoid(_logit(_apply_env_cal(raw_blend_p)) + jev_logit_nudge), 0.08, 0.92))
        p_away = 1.0 - p_home
        p_home_lo90 = float(np.clip(sigmoid(_logit(_apply_env_cal(raw_blend_lo)) + jev_logit_nudge), 0.04, p_home))
        p_home_hi90 = float(np.clip(sigmoid(_logit(_apply_env_cal(raw_blend_hi)) + jev_logit_nudge), p_home, 0.96))
        p_away_lo90 = float(np.clip(1.0 - p_home_hi90, 0.04, p_away))
        p_away_hi90 = float(np.clip(1.0 - p_home_lo90, p_away, 0.96))

        home_line_label = f"{-spread:+g}"
        away_line_label = f"{spread:+g}"
        side_checks = []
        game_approved: Optional[Tuple[SniperCandidate, Dict[str, Any]]] = None
        for side_lbl, tm_lbl, ln_lbl, line_val, p_m, p_lo, p_hi in (
            ("HOME", ht, home_line_label, -spread, p_home, p_home_lo90, p_home_hi90),
            ("AWAY", at, away_line_label, spread, p_away, p_away_lo90, p_away_hi90),
        ):
            cand = SniperCandidate(
                game_id=str(g["game_id"]),
                matchup=str(g["matchup"]),
                market="SPREAD",
                selection=f"{tm_lbl} {ln_lbl}",
                american_odds=-110.0,
                p_mean=round(p_m, 4),
                p_low_90=round(p_lo, 4),
                p_high_90=round(p_hi, 4),
                market_fair_prob=0.50,
                environment=env,
            )
            verdict = evaluate_sniper_candidate(cand, max_claimed_edge=0.25, min_low_ci_edge=0.015)
            side_checks.append({"side": side_lbl, "selection": cand.selection, "line": line_val, "p_mean": cand.p_mean, "p_low_90": cand.p_low_90, "p_high_90": cand.p_high_90, **verdict})
            if verdict["approved"]:
                if game_approved is None or cand.p_low_90 > game_approved[0].p_low_90:
                    game_approved = (cand, {"line": line_val, "commence_time_utc": commence_utc, "environment": env, "jev_status": jev_ans.get("status")})

        if game_approved is not None:
            approved_candidates.append(game_approved)

        # Projected score anchor using market total + weather drag + rest edge + spread mean shift
        tot_probs = (jev_ans.get("scoring_tempo_tilt") or {}).get("probabilities") or {}
        jev_tot_delta = 0.65 * (float(tot_probs.get("higher", 0.25)) - float(tot_probs.get("lower", 0.25)))
        proj_total = round(total_line + float(wx["expected_total_drop_pts"]) + jev_tot_delta, 2)
        prob_shift_pts = (p_home - 0.50) * 13.5
        proj_home_margin = round(spread + prob_shift_pts, 2)

        evaluations.append({
            "game_id": g["game_id"],
            "event_id": g["event_id"],
            "matchup": g["matchup"],
            "commence_time_utc": commence_utc,
            "gameday": g["gameday"],
            "weekday": g["weekday"],
            "environment": env,
            "market_home_spread_fav": spread,
            "market_total": total_line,
            "weather": {"temp_f": round(temp_f, 1), "wind_mph": round(wind_mph, 1), **wx},
            "rest": {"away_days": rest_away_d, "home_days": rest_home_d, **prony},
            "trench_ridge": {at: [round(a_prot, 5), round(a_rush, 5)], ht: [round(h_prot, 5), round(h_rush, 5)]},
            "injuries": g.get("injuries") or {},
            "jev_synthesis": jev_ans,
            "jev_logit_nudge": round(jev_logit_nudge, 5),
            "p_home_cover": round(p_home, 4),
            "p_home_ci90": [round(p_home_lo90, 4), round(p_home_hi90, 4)],
            "projected_total": proj_total,
            "projected_home_margin": proj_home_margin,
            "side_evaluations": side_checks,
            "approved_selection": game_approved[0].selection if game_approved else "PASS",
        })
        pack_games.append({
            "game_id": str(g["game_id"]),
            "gameday": str(g["gameday"]),
            "weekday": str(g["weekday"]),
            "matchup": str(g["matchup"]),
            "indoor": env == "indoor_dome",
            "market_total": total_line,
            "market_home_spread": -spread,
            "projected_total": proj_total,
            "projected_home_margin": proj_home_margin,
            "p_home_cover": round(p_home, 4),
            "approved_side": game_approved[0].selection if game_approved else "PASS",
        })

    # Rank strictly by posterior lower-90 bound, max 1 per game, max 5 total
    approved_candidates.sort(key=lambda pair: pair[0].p_low_90, reverse=True)
    selected: List[Tuple[SniperCandidate, Dict[str, Any]]] = approved_candidates[:5]

    sniper_card_items: List[Dict[str, Any]] = []
    for cand, meta in selected:
        edge = round(cand.p_mean - cand.market_fair_prob, 4)
        tier = "SNIPER_TIER_A" if cand.p_low_90 >= 0.65 else "STANDARD_TIER_B"
        grade = "ELITE_PLAY" if tier == "SNIPER_TIER_A" else "STRONG_PLAY"
        units = "0.75u" if tier == "SNIPER_TIER_A" else "0.5u"
        conf_int = int(round(cand.p_mean * 100.0))
        sniper_card_items.append({
            "pickId": f"w12_tday_{cand.game_id.lower()}_spread",
            "gameId": cand.game_id,
            "matchup": cand.matchup,
            "market": "SPREAD",
            "selection": cand.selection,
            "line": meta["line"],
            "american_odds": -110,
            "grade": grade,
            "tier": tier,
            "confidence": f"{conf_int}/100",
            "p_mean": cand.p_mean,
            "p_low_90": cand.p_low_90,
            "p_high_90": cand.p_high_90,
            "edge": edge,
            "units": units,
            "environment": meta["environment"],
            "kickoff_utc": meta["commence_time_utc"],
        })

    frozen_at_utc = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if sniper_card_items:
        merkle_out_path.parent.mkdir(parents=True, exist_ok=True)
        write_commitment_bundle(
            sniper_card_items,
            frozen_at_utc=frozen_at_utc,
            out_path=merkle_out_path,
            slate_key="w12_thanksgiving_5game_sniper",
        )

    card_doc = {
        "schema": "gse_week12_thanksgiving_calibrated_card_v1",
        "generated_at_utc": frozen_at_utc,
        "walkforward_verified_positive": walkforward_verified,
        "walkforward_record": f"{wf_sniper.get('wins', 0)}-{wf_sniper.get('losses', 0)}-{wf_sniper.get('pushes', 0)}",
        "sniper_card": sniper_card_items,
        "games": evaluations,
    }
    card_out_path.parent.mkdir(parents=True, exist_ok=True)
    card_out_path.write_text(json.dumps(card_doc, indent=2) + "\n", encoding="utf-8")

    pack_doc = {
        "schema": "gse_week12_thanksgiving_pack_v1",
        "generated_at_utc": frozen_at_utc,
        "sku": "week-12-thanksgiving-slate",
        "price_usd": 14,
        "games": pack_games,
    }
    pack_out_path.parent.mkdir(parents=True, exist_ok=True)
    pack_out_path.write_text(json.dumps(pack_doc, indent=2) + "\n", encoding="utf-8")

    if downloads_csv_path is not None:
        downloads_csv_path.parent.mkdir(parents=True, exist_ok=True)
        with downloads_csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["GAME_ID", "MATCHUP", "ENV", "PLAY", "CONFIDENCE", "CI_90", "EDGE", "TIER", "UNITS", "KICKOFF_UTC"])
            for sp_item in sniper_card_items:
                writer.writerow([
                    sp_item["gameId"],
                    sp_item["matchup"],
                    sp_item["environment"],
                    sp_item["selection"],
                    sp_item["confidence"],
                    f"[{sp_item['p_low_90']:.3f}, {sp_item['p_high_90']:.3f}]",
                    f"{sp_item['edge']:+.4f}",
                    sp_item["tier"],
                    sp_item["units"],
                    sp_item["kickoff_utc"],
                ])

    # Merge strictly paywall-safe Stage-5 receipt stubs into active_sniper_card.json (ZERO selection leakage)
    if walkforward_verified and sniper_card_items:
        existing_doc = json.loads(active_card_path.read_text(encoding="utf-8")) if active_card_path.is_file() else {}
        kept_plays: List[Dict[str, Any]] = []
        seen_ids = set()
        for p in existing_doc.get("plays") or []:
            ct = str(p.get("commenceTime") or "").strip()
            pid = str(p.get("id") or "")
            if not ct or not pid:
                continue
            try:
                ct_dt = datetime.fromisoformat(ct.replace("Z", "+00:00"))
                if ct_dt > now:
                    kept_plays.append({
                        "id": pid,
                        "gameId": p.get("gameId"),
                        "market": p.get("market"),
                        "isPublished": bool(p.get("isPublished", True)),
                        "result": p.get("result", "PENDING"),
                        "commenceTime": ct,
                        "fiveStageReceipt": p.get("fiveStageReceipt"),
                    })
                    seen_ids.add(pid)
            except Exception:
                continue

        for sp_item in sniper_card_items:
            if sp_item["pickId"] in seen_ids:
                continue
            kept_plays.append({
                "id": sp_item["pickId"],
                "gameId": sp_item["gameId"],
                "market": sp_item["market"],
                "isPublished": True,
                "result": "PENDING",
                "commenceTime": sp_item["kickoff_utc"],
                "fiveStageReceipt": {
                    "schemaVersion": "2026-11-13-v1",
                    "gatePassed": True,
                    "walkforwardVerified": True,
                    "merkleCommittedAt": frozen_at_utc,
                },
            })
            seen_ids.add(sp_item["pickId"])

        env_m = wf_doc.get("environment_metrics") or {}
        active_payload = {
            "schema": "gse.sniper_card.v1",
            "generated_at_utc": now.astimezone(timezone.utc).isoformat(),
            "status": "ACTIVE",
            "unlocked": True,
            "max_plays_per_week": 5,
            "walkforward_summary": {
                "oos_weeks": wf_doc.get("oos_weeks_evaluated", "4-11"),
                "record": f"{wf_sniper.get('wins', 0)}-{wf_sniper.get('losses', 0)}-{wf_sniper.get('pushes', 0)}",
                "win_rate": wf_sniper.get("win_rate"),
                "net_units": wf_sniper.get("net_units_at_minus_110"),
                "roi": wf_sniper.get("roi"),
                "indoor_dome_ece": (env_m.get("indoor_dome") or {}).get("ece"),
                "outdoor_ece": (env_m.get("outdoor") or {}).get("ece"),
                "verified_positive": True,
            },
            "plays": kept_plays,
        }
        active_card_path.parent.mkdir(parents=True, exist_ok=True)
        active_card_path.write_text(json.dumps(active_payload, indent=2) + "\n", encoding="utf-8")

    return card_doc


if __name__ == "__main__":
    doc = build_week12_thanksgiving_sniper_card(fetch_live=True)
    print(json.dumps({
        "generated_at_utc": doc["generated_at_utc"],
        "walkforward_verified_positive": doc["walkforward_verified_positive"],
        "thanksgiving_sniper_count": len(doc["sniper_card"]),
        "sniper_card": doc["sniper_card"],
    }, indent=2))
