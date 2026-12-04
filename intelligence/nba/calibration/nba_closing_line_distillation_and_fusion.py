#!/usr/bin/env python3
"""
intelligence/nba/calibration/nba_closing_line_distillation_and_fusion.py

NBA Phase-2 Closing-Line Distillation & Offset-Logit Walk-Forward Fusion.

Doctrines enforced:
  - Strict causal expanding-window walk-forward CV (zero future-to-past lookahead).
  - Zero-bookmaker causal basketball features from schedule/team_box (< game_date).
  - Offset-logit fusion: p_fused = sigmoid(temp * (logit(p_market) + weight * delta_logit)).
  - Closing-line distillation residual modeling on top of devigged market fair prob.
  - Pure 7-bit ASCII ONLY.
  - Strictly TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING (publish_official_picks_allowed=False)
    until live Pinnacle 487 closing-line paper sample clears n >= 150 (REB & PTS priority),
    brier < market, mean_clv > 0, and Walsh-Joshi 2-branch pass.
"""
from __future__ import annotations

from bisect import bisect_left
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.nba.nba_live_feeds import normalize_nba_team  # noqa: E402
DEFAULT_TRAIN_DEVIG_CANDIDATES = (
    REPO_ROOT / "data" / "calibration" / "train_devig.jsonl",
    REPO_ROOT / "intelligence" / "intel_plus_2026_11_27" / "engines" / "train_devig.jsonl",
)
DEFAULT_NBA_LAKE_DIR = REPO_ROOT / "data" / "nba" / "lake"
DEFAULT_FUSION_REPORT_PATH = (
    REPO_ROOT / "data" / "calibration" / "nba_phase2_distillation_and_fusion_report.json"
)
DEFAULT_MODEL_HEALTH_PATH = REPO_ROOT / "data" / "calibration" / "nba_model_health.json"

TIER_B_LABEL = "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING"
TIER_A_LABEL = "TIER_A_LIVE_PINNACLE_487_AND_OOS_CLEARED"
MIN_LIVE_PINNACLE_487_PAPER_N = 150
PROB_EPS = 1e-6
WALSH_JOSHI_MIN_OCCUPANCY = 0.70
WALSH_JOSHI_MAX_ECE = 0.035


def _clip_prob(p: Union[float, np.ndarray]) -> Union[float, np.ndarray]:
    if np.ndim(p) == 0:
        return float(min(max(float(p), PROB_EPS), 1.0 - PROB_EPS))
    return np.clip(np.asarray(p, dtype=np.float64), PROB_EPS, 1.0 - PROB_EPS)


def _logit(p: Union[float, np.ndarray]) -> Union[float, np.ndarray]:
    pc = _clip_prob(p)
    if np.ndim(pc) == 0:
        pf = float(pc)
        return float(math.log(pf / (1.0 - pf)))
    arr = np.asarray(pc, dtype=np.float64)
    return np.log(arr / (1.0 - arr))


def _sigmoid(z: Union[float, np.ndarray]) -> Union[float, np.ndarray]:
    if np.ndim(z) == 0:
        zc = min(max(float(z), -30.0), 30.0)
        return float(1.0 / (1.0 + math.exp(-zc)))
    arr = np.clip(np.asarray(z, dtype=np.float64), -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-arr))


def offset_logit_fuse(
    p_market: Union[float, Sequence[float], np.ndarray],
    delta_logit: Union[float, Sequence[float], np.ndarray],
    weight: float = 1.0,
    temperature: float = 1.0,
) -> Union[float, np.ndarray]:
    """
    Fuse market fair probability with a residual log-odds shift:
      p_fused = sigmoid(temperature * (logit(clip(p_market)) + weight * delta_logit))

    Supports both scalar floats and vector/array inputs.
    """
    w = float(weight)
    t = float(temperature)
    if not (math.isfinite(w) and math.isfinite(t) and t > 0.0):
        raise ValueError("weight must be finite and temperature must be finite > 0")
    if np.ndim(p_market) == 0 and np.ndim(delta_logit) == 0:
        pm = float(p_market)
        dl = float(delta_logit)
        if not (math.isfinite(pm) and math.isfinite(dl)):
            raise ValueError("p_market and delta_logit must be finite")
        return float(_sigmoid(t * (float(_logit(pm)) + w * dl)))
    pm_arr = np.asarray(p_market, dtype=np.float64)
    dl_arr = np.asarray(delta_logit, dtype=np.float64)
    if not (np.all(np.isfinite(pm_arr)) and np.all(np.isfinite(dl_arr))):
        raise ValueError("p_market and delta_logit arrays must be finite")
    return np.asarray(_sigmoid(t * (np.asarray(_logit(pm_arr)) + w * dl_arr)), dtype=np.float64)


def resolve_train_devig_path(explicit_path: Optional[Union[str, Path]] = None) -> Path:
    if explicit_path is not None:
        p = Path(explicit_path)
        if p.exists():
            return p
        raise FileNotFoundError(f"train_devig.jsonl not found at {p}")
    for cand in DEFAULT_TRAIN_DEVIG_CANDIDATES:
        if cand.exists():
            return cand
    raise FileNotFoundError(
        "train_devig.jsonl not found in data/calibration/ or intelligence/intel_plus_2026_11_27/engines/"
    )


def load_nba_devig_records(
    path: Optional[Union[str, Path]] = None,
    markets: Optional[Sequence[str]] = None,
) -> List[Dict[str, Any]]:
    resolved = resolve_train_devig_path(path)
    allowed_markets = {str(m).strip().lower() for m in markets} if markets else None
    records: List[Dict[str, Any]] = []
    with resolved.open("r", encoding="utf-8") as fh:
        for line in fh:
            s = line.strip()
            if not s:
                continue
            row = json.loads(s)
            if str(row.get("sport", "")).strip().lower() != "nba":
                continue
            mkt = str(row.get("market", "")).strip().lower()
            if allowed_markets is not None and mkt not in allowed_markets:
                continue
            if "fair" not in row or row["fair"] is None:
                continue
            if "y" not in row or row["y"] is None:
                continue
            try:
                fair = float(row["fair"])
                y = float(row["y"])
            except (TypeError, ValueError):
                continue
            if not (math.isfinite(fair) and 0.0 < fair < 1.0):
                continue
            if not (math.isfinite(y) and y in (0.0, 1.0)):
                continue
            if "hold" in row and row["hold"] is not None:
                try:
                    hold = float(row["hold"])
                except (TypeError, ValueError):
                    continue
                if not (math.isfinite(hold) and -0.05 <= hold <= 0.25):
                    continue
            records.append(row)
    records.sort(
        key=lambda r: (
            str(r.get("date", "")),
            str(r.get("event", "")),
            str(r.get("market", "")),
            str(r.get("side", "")),
        )
    )
    return records


def _normalize_iso_date(raw: Any) -> str:
    s = str(raw or "").strip()
    if len(s) == 8 and s.isdigit():
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}"
    if len(s) >= 10 and s[4] == "-" and s[7] == "-":
        return s[:10]
    return ""


def to_nba_us_slate_date(raw_ts: Any) -> str:
    """
    Convert a UTC timestamp (or ISO date) to the NBA US slate date using a
    09:00 UTC (-9h) cutoff, eliminating post-00:00Z self-leak and B2B erasure.
    Pure YYYY-MM-DD / YYYYMMDD date strings are returned as YYYY-MM-DD.
    """
    s = str(raw_ts or "").strip()
    if not s:
        return ""
    if len(s) == 8 and s.isdigit():
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}"
    if len(s) == 10 and s[4] == "-" and s[7] == "-":
        return s
    iso = s[:-1] + "+00:00" if s.endswith("Z") else s
    try:
        dt = datetime.fromisoformat(iso)
    except ValueError:
        return _normalize_iso_date(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return (dt - timedelta(hours=9)).strftime("%Y-%m-%d")


def _parse_event_teams(row: Mapping[str, Any]) -> Tuple[str, str]:
    away_raw = str(row.get("away_team", "")).strip()
    home_raw = str(row.get("home_team", "")).strip()
    if away_raw and home_raw:
        return normalize_nba_team(away_raw), normalize_nba_team(home_raw)
    ev = str(row.get("event", "")).strip()
    if " at " in ev:
        a_part, h_part = ev.split(" at ", 1)
        return normalize_nba_team(a_part), normalize_nba_team(h_part)
    if " vs " in ev:
        a_part, h_part = ev.split(" vs ", 1)
        return normalize_nba_team(a_part), normalize_nba_team(h_part)
    return "", ""


DEFAULT_NBA_DATA_DIR = REPO_ROOT / "data" / "nba"


def _load_json_if_exists(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


class CausalNbaLakeIndex:
    """
    Strictly causal (< game_date) basketball feature index built from
    data/nba/lake/schedule.parquet + data/nba/lake/team_box.parquet,
    plus optional causal priors from data/nba/nba_referee_and_scorekeeper_eb.json,
    data/nba/nba_spatial_lrapm_receipt.json, and data/nba/nba_coach_mind_profiles.json.
    Falls back cleanly to neutral zeros if lake or prior files are absent or unmatched.
    """

    def __init__(
        self,
        lake_dir: Optional[Path] = None,
        nba_data_dir: Optional[Path] = None,
    ) -> None:
        self.team_dates: Dict[str, List[str]] = {}
        self.team_states: Dict[str, List[Dict[str, float]]] = {}
        self.arena_pace_bias: Dict[str, float] = {}
        self.ref_eb_cutoff_date: str = ""
        self.coach_stagger_prior: Dict[str, float] = {}
        self.coach_foul_hook_prior: Dict[str, float] = {}
        self.coach_cutoff_date: str = ""
        self.spatial_league_net: float = 0.0
        self.spatial_cutoff_date: str = ""

        data_base = nba_data_dir or DEFAULT_NBA_DATA_DIR
        ref_eb = _load_json_if_exists(data_base / "nba_referee_and_scorekeeper_eb.json")
        if ref_eb:
            self.ref_eb_cutoff_date = _normalize_iso_date(
                ref_eb.get("cutoff_game_date") or ref_eb.get("generated_at_utc")
            )
            sk_arenas = (ref_eb.get("scorekeeper_bias_model") or {}).get("arenas") or {}
            if isinstance(sk_arenas, dict):
                for tm, stats in sk_arenas.items():
                    norm_tm = normalize_nba_team(tm)
                    if not norm_tm or not isinstance(stats, Mapping):
                        continue
                    ast_blk = stats.get("AST") or {}
                    if isinstance(ast_blk, Mapping):
                        hm = float(ast_blk.get("home_multiplier", 1.0) or 1.0)
                        am = float(ast_blk.get("away_multiplier", 1.0) or 1.0)
                        self.arena_pace_bias[norm_tm] = 0.5 * (hm + am) - 1.0

        coach_prof = _load_json_if_exists(data_base / "nba_coach_mind_profiles.json")
        if coach_prof:
            caus = coach_prof.get("causality") or {}
            self.coach_cutoff_date = _normalize_iso_date(
                caus.get("cutoff_date") or coach_prof.get("generated_at_utc")
            )
            teams_map = coach_prof.get("teams") or {}
            if isinstance(teams_map, dict):
                for tm, prof in teams_map.items():
                    norm_tm = normalize_nba_team(tm)
                    if not norm_tm or not isinstance(prof, Mapping):
                        continue
                    stag = prof.get("star_staggering") or {}
                    if isinstance(stag, Mapping) and stag.get("stagger_index") is not None:
                        self.coach_stagger_prior[norm_tm] = float(stag["stagger_index"]) - 0.5
                    fh = prof.get("foul_hook_profile") or {}
                    if isinstance(fh, Mapping) and fh.get("low_foul_star_hook_ratio_vs_league") is not None:
                        self.coach_foul_hook_prior[norm_tm] = (
                            float(fh["low_foul_star_hook_ratio_vs_league"]) - 1.0
                        )

        spatial_rec = _load_json_if_exists(data_base / "nba_spatial_lrapm_receipt.json")
        if spatial_rec:
            self.spatial_cutoff_date = _normalize_iso_date(spatial_rec.get("generated_at_utc"))
            s2 = spatial_rec.get("section_2_lrapm_rosenbaum_and_synergy") or {}
            if isinstance(s2, Mapping):
                ortg = float(s2.get("league_ortg", 114.0) or 114.0)
                drtg = float(s2.get("league_drtg", 114.0) or 114.0)
                self.spatial_league_net = (ortg - drtg) / 10.0

        base = lake_dir or DEFAULT_NBA_LAKE_DIR
        sched_path = base / "schedule.parquet"
        box_path = base / "team_box.parquet"
        if not (sched_path.exists() and box_path.exists()):
            return
        try:
            import pyarrow.parquet as pq
        except ImportError:
            return

        sched_cols = [
            "game_id",
            "game_date",
            "season",
            "status_type_completed",
            "home_abbreviation",
            "away_abbreviation",
            "home_score",
            "away_score",
        ]
        box_cols = [
            "game_id",
            "game_date",
            "team_abbreviation",
            "team_score",
            "opponent_team_score",
            "field_goals_attempted",
            "free_throws_attempted",
            "offensive_rebounds",
            "turnovers",
            "fouls",
        ]
        sched_tbl = pq.read_table(sched_path, columns=sched_cols)
        box_tbl = pq.read_table(box_path, columns=box_cols)

        pace_by_game_team: Dict[Tuple[int, str], float] = {}
        fouls_by_game_team: Dict[Tuple[int, str], float] = {}
        for br in box_tbl.to_pylist():
            gid = br.get("game_id")
            team = normalize_nba_team(br.get("team_abbreviation"))
            if gid is None or not team:
                continue
            fga = float(br.get("field_goals_attempted") or 0.0)
            fta = float(br.get("free_throws_attempted") or 0.0)
            oreb = float(br.get("offensive_rebounds") or 0.0)
            tov = float(br.get("turnovers") or 0.0)
            fouls = float(br.get("fouls") or 0.0)
            poss = fga + 0.44 * fta - oreb + tov
            if poss > 40.0:
                pace_by_game_team[(int(gid), team)] = poss
                if fouls > 0.0:
                    fouls_by_game_team[(int(gid), team)] = 100.0 * fouls / poss

        games: List[Dict[str, Any]] = []
        for sr in sched_tbl.to_pylist():
            if not bool(sr.get("status_type_completed", False)):
                continue
            gd = _normalize_iso_date(sr.get("game_date"))
            if not gd:
                continue
            h_team = normalize_nba_team(sr.get("home_abbreviation"))
            a_team = normalize_nba_team(sr.get("away_abbreviation"))
            if not (h_team and a_team):
                continue
            hs = sr.get("home_score")
            as_ = sr.get("away_score")
            if hs is None or as_ is None:
                continue
            games.append(
                {
                    "game_id": int(sr.get("game_id") or 0),
                    "game_date": gd,
                    "season": int(sr.get("season") or 0),
                    "home": h_team,
                    "away": a_team,
                    "home_score": float(hs),
                    "away_score": float(as_),
                }
            )

        games.sort(key=lambda g: (g["game_date"], g["game_id"]))

        elo: Dict[str, float] = {}
        net_ewma: Dict[str, float] = {}
        pace_ewma: Dict[str, float] = {}
        foul_ewma: Dict[str, float] = {}
        spatial_net_ewma: Dict[str, float] = {}
        last_season: Dict[str, int] = {}

        for g in games:
            h = g["home"]
            a = g["away"]
            gd = g["game_date"]
            season = g["season"]
            for tm in (h, a):
                if tm not in elo:
                    elo[tm] = 1500.0
                    net_ewma[tm] = 0.0
                    pace_ewma[tm] = 98.0
                    foul_ewma[tm] = 20.0
                    spatial_net_ewma[tm] = 0.0
                    last_season[tm] = season
                elif last_season[tm] != season:
                    # Mean-revert 30% between seasons
                    elo[tm] = 0.70 * elo[tm] + 0.30 * 1500.0
                    net_ewma[tm] = 0.50 * net_ewma[tm]
                    foul_ewma[tm] = 0.50 * foul_ewma[tm] + 0.50 * 20.0
                    spatial_net_ewma[tm] = 0.50 * spatial_net_ewma[tm]
                    last_season[tm] = season

            h_elo = elo[h]
            a_elo = elo[a]
            exp_h = 1.0 / (1.0 + 10.0 ** ((a_elo - (h_elo + 65.0)) / 400.0))
            margin = g["home_score"] - g["away_score"]
            actual_h = 1.0 if margin > 0.0 else 0.0
            k_eff = 20.0 * ((abs(margin) + 3.0) ** 0.8) / (7.5 + 0.006 * abs(h_elo - a_elo))
            delta_elo = k_eff * (actual_h - exp_h)

            elo[h] = h_elo + delta_elo
            elo[a] = a_elo - delta_elo

            h_poss = pace_by_game_team.get((g["game_id"], h), 98.0)
            a_poss = pace_by_game_team.get((g["game_id"], a), 98.0)
            g_pace = 0.5 * (h_poss + a_poss)
            net_h = 100.0 * margin / max(g_pace, 60.0)
            # Orthogonal pace-adjusted residual vs Elo-expected margin
            exp_margin = (h_elo - a_elo + 65.0) / 28.0
            resid_h = 100.0 * (margin - exp_margin) / max(g_pace, 60.0)

            h_foul = fouls_by_game_team.get((g["game_id"], h), 20.0)
            a_foul = fouls_by_game_team.get((g["game_id"], a), 20.0)

            net_ewma[h] = 0.88 * net_ewma[h] + 0.12 * net_h
            net_ewma[a] = 0.88 * net_ewma[a] - 0.12 * net_h
            pace_ewma[h] = 0.85 * pace_ewma[h] + 0.15 * g_pace
            pace_ewma[a] = 0.85 * pace_ewma[a] + 0.15 * g_pace
            foul_ewma[h] = 0.85 * foul_ewma[h] + 0.15 * h_foul
            foul_ewma[a] = 0.85 * foul_ewma[a] + 0.15 * a_foul
            spatial_net_ewma[h] = 0.90 * spatial_net_ewma[h] + 0.10 * resid_h
            spatial_net_ewma[a] = 0.90 * spatial_net_ewma[a] - 0.10 * resid_h

            for tm in (h, a):
                self.team_dates.setdefault(tm, []).append(gd)
                self.team_states.setdefault(tm, []).append(
                    {
                        "elo": elo[tm],
                        "net_rating": net_ewma[tm],
                        "pace": pace_ewma[tm],
                        "foul_rate": foul_ewma[tm],
                        "spatial_net": spatial_net_ewma[tm],
                    }
                )

    def _causal_team_state(
        self, team: str, iso_date: str
    ) -> Optional[Tuple[Dict[str, float], float, float]]:
        dates = self.team_dates.get(team)
        if not dates or not iso_date:
            return None
        # Strictly < iso_date: bisect_left returns first index >= iso_date
        idx = bisect_left(dates, iso_date) - 1
        if idx < 0:
            return None
        prev_date = dates[idx]
        d_row = datetime.strptime(iso_date, "%Y-%m-%d")
        d_prev = datetime.strptime(prev_date, "%Y-%m-%d")
        rest = float(min(max((d_row - d_prev).days, 1), 7))
        # 3-in-4 check: >= 2 prior games within the last 3 days strictly < iso_date
        recent_count = 0
        j = idx
        while j >= 0:
            d_j = datetime.strptime(dates[j], "%Y-%m-%d")
            if (d_row - d_j).days <= 3:
                recent_count += 1
                j -= 1
            else:
                break
        is_3in4 = 1.0 if recent_count >= 2 else 0.0
        return self.team_states[team][idx], rest, is_3in4

    def get_orthogonal_features(self, row: Mapping[str, Any]) -> Dict[str, float]:
        """
        Return strictly causal (< game_date) orthogonal basketball features:
          elo_delta, net_rating_delta, rest_days_delta, b2b_delta, fatigue_3in4_delta,
          pace_feature, ref_pace_prior, ref_foul_prior, spatial_net_delta, home_indicator.
        """
        side = str(row.get("side", "")).strip().lower()
        home_ind = 1.0 if side == "home" else (-1.0 if side == "away" else 0.0)
        out = {
            "elo_delta": 0.0,
            "net_rating_delta": 0.0,
            "rest_days_delta": 0.0,
            "b2b_delta": 0.0,
            "fatigue_3in4_delta": 0.0,
            "pace_feature": 0.0,
            "ref_pace_prior": 0.0,
            "ref_foul_prior": 0.0,
            "spatial_net_delta": 0.0,
            "home_indicator": home_ind,
        }
        iso_date = to_nba_us_slate_date(row.get("date"))
        away_tm, home_tm = _parse_event_teams(row)
        if not (iso_date and away_tm and home_tm):
            return out

        a_res = self._causal_team_state(away_tm, iso_date)
        h_res = self._causal_team_state(home_tm, iso_date)
        if a_res is None or h_res is None:
            return out

        a_st, a_rest, a_3in4 = a_res
        h_st, h_rest, h_3in4 = h_res
        a_b2b = 1.0 if a_rest == 1.0 else 0.0
        h_b2b = 1.0 if h_rest == 1.0 else 0.0

        # Strictly causal optional priors (only blended when artifact cutoff < iso_date)
        arena_pace = (
            self.arena_pace_bias.get(home_tm, 0.0)
            if (self.ref_eb_cutoff_date and self.ref_eb_cutoff_date < iso_date)
            else 0.0
        )
        coach_foul_h = (
            self.coach_foul_hook_prior.get(home_tm, 0.0)
            if (self.coach_cutoff_date and self.coach_cutoff_date < iso_date)
            else 0.0
        )
        coach_foul_a = (
            self.coach_foul_hook_prior.get(away_tm, 0.0)
            if (self.coach_cutoff_date and self.coach_cutoff_date < iso_date)
            else 0.0
        )
        coach_stag_h = (
            self.coach_stagger_prior.get(home_tm, 0.0)
            if (self.coach_cutoff_date and self.coach_cutoff_date < iso_date)
            else 0.0
        )
        coach_stag_a = (
            self.coach_stagger_prior.get(away_tm, 0.0)
            if (self.coach_cutoff_date and self.coach_cutoff_date < iso_date)
            else 0.0
        )

        if side == "home":
            out["elo_delta"] = (h_st["elo"] - a_st["elo"]) / 400.0
            out["net_rating_delta"] = (h_st["net_rating"] - a_st["net_rating"]) / 10.0
            out["rest_days_delta"] = (h_rest - a_rest) / 5.0
            out["b2b_delta"] = h_b2b - a_b2b
            out["fatigue_3in4_delta"] = h_3in4 - a_3in4
            out["pace_feature"] = (h_st["pace"] - a_st["pace"]) / 10.0
            out["ref_pace_prior"] = arena_pace
            out["ref_foul_prior"] = (
                (h_st["foul_rate"] - a_st["foul_rate"]) / 5.0 + 0.1 * (coach_foul_h - coach_foul_a)
            )
            out["spatial_net_delta"] = (
                (h_st["spatial_net"] - a_st["spatial_net"]) / 10.0 + 0.1 * (coach_stag_h - coach_stag_a)
            )
        elif side == "away":
            out["elo_delta"] = (a_st["elo"] - h_st["elo"]) / 400.0
            out["net_rating_delta"] = (a_st["net_rating"] - h_st["net_rating"]) / 10.0
            out["rest_days_delta"] = (a_rest - h_rest) / 5.0
            out["b2b_delta"] = a_b2b - h_b2b
            out["fatigue_3in4_delta"] = a_3in4 - h_3in4
            out["pace_feature"] = (a_st["pace"] - h_st["pace"]) / 10.0
            out["ref_pace_prior"] = -arena_pace
            out["ref_foul_prior"] = (
                (a_st["foul_rate"] - h_st["foul_rate"]) / 5.0 + 0.1 * (coach_foul_a - coach_foul_h)
            )
            out["spatial_net_delta"] = (
                (a_st["spatial_net"] - h_st["spatial_net"]) / 10.0 + 0.1 * (coach_stag_a - coach_stag_h)
            )
        else:
            total_sign = 1.0 if side == "over" else (-1.0 if side == "under" else 0.0)
            out["pace_feature"] = total_sign * ((0.5 * (h_st["pace"] + a_st["pace"]) - 98.0) / 10.0)
            out["ref_pace_prior"] = total_sign * (
                ((0.5 * (h_st["pace"] + a_st["pace"]) - 98.0) / 10.0) + arena_pace
            )
            out["ref_foul_prior"] = total_sign * (
                ((0.5 * (h_st["foul_rate"] + a_st["foul_rate"]) - 20.0) / 5.0)
                + 0.1 * (coach_foul_h + coach_foul_a)
            )
            out["fatigue_3in4_delta"] = total_sign * (0.5 * (h_3in4 + a_3in4))
            out["spatial_net_delta"] = total_sign * (
                0.5 * (abs(h_st["spatial_net"]) + abs(a_st["spatial_net"])) / 10.0
            )
        return out

    def get_row_features(self, row: Mapping[str, Any]) -> Tuple[float, float, float, float, float, float]:
        """
        Return strictly causal (< game_date) basketball features:
          (elo_delta, net_rating_delta, rest_delta, b2b_delta, pace_feature, home_indicator)
        """
        orth = self.get_orthogonal_features(row)
        return (
            orth["elo_delta"],
            orth["net_rating_delta"],
            orth["rest_days_delta"],
            orth["b2b_delta"],
            orth["pace_feature"],
            orth["home_indicator"],
        )


def _extract_distillation_features(
    row: Mapping[str, Any],
    causal_index: Optional[CausalNbaLakeIndex] = None,
    include_market_splits: bool = False,
) -> np.ndarray:
    fair = float(_clip_prob(float(row["fair"])))
    implied = float(_clip_prob(float(row.get("implied", fair))))
    hold = float(row.get("hold", 0.0))

    if causal_index is not None:
        orth = causal_index.get_orthogonal_features(row)
        elo_d = orth["elo_delta"]
        net_d = orth["net_rating_delta"]
        rest_d = orth["rest_days_delta"]
        b2b_d = orth["b2b_delta"]
        fat_3in4 = orth["fatigue_3in4_delta"]
        pace_f = orth["pace_feature"]
        ref_pace = orth["ref_pace_prior"]
        ref_foul = orth["ref_foul_prior"]
        spatial_d = orth["spatial_net_delta"]
        home_ind = orth["home_indicator"]
    else:
        side = str(row.get("side", "")).strip().lower()
        home_ind = 1.0 if side == "home" else (-1.0 if side == "away" else 0.0)
        elo_d = net_d = rest_d = b2b_d = fat_3in4 = pace_f = ref_pace = ref_foul = spatial_d = 0.0

    feats = [
        float(_logit(fair)),
        elo_d,
        net_d,
        rest_d,
        b2b_d,
        fat_3in4,
        pace_f,
        ref_pace,
        ref_foul,
        spatial_d,
        home_ind,
        implied - fair,
        hold,
    ]
    if include_market_splits:
        money_pct = float(row.get("money_pct", 50.0)) / 100.0
        ticket_pct = float(row.get("ticket_pct", 50.0)) / 100.0
        feats.extend([money_pct - fair, money_pct - ticket_pct])
    return np.array(feats, dtype=np.float64)


def _fit_offset_ridge_logit(
    X: np.ndarray,
    y: np.ndarray,
    offset_logit: np.ndarray,
    l2_lambda: float,
    max_iter: int = 20,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    mu = np.mean(X, axis=0)
    sd = np.maximum(np.std(X, axis=0), 1e-6)
    Xs = (X - mu) / sd
    beta = np.zeros(Xs.shape[1], dtype=np.float64)
    eye = np.eye(Xs.shape[1], dtype=np.float64)
    lam = max(float(l2_lambda), 1e-4)

    for _ in range(max_iter):
        p_hat = np.asarray(_sigmoid(offset_logit + Xs @ beta), dtype=np.float64)
        w = np.clip(p_hat * (1.0 - p_hat), 1e-4, 0.25)
        grad = Xs.T @ (p_hat - y) + lam * beta
        hess = (Xs.T * w) @ Xs + lam * eye
        try:
            step = np.linalg.solve(hess, grad)
        except np.linalg.LinAlgError:
            step = np.linalg.lstsq(hess, grad, rcond=None)[0]
        beta = beta - step
        if float(np.linalg.norm(step)) < 1e-6:
            break
    return beta, mu, sd


def _compute_brier(probs: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean((probs - y) ** 2))


def _compute_log_loss(probs: np.ndarray, y: np.ndarray) -> float:
    pc = np.asarray(_clip_prob(probs), dtype=np.float64)
    return float(-np.mean(y * np.log(pc) + (1.0 - y) * np.log(1.0 - pc)))


def _compute_ece_10bin(probs: np.ndarray, y: np.ndarray) -> float:
    n = len(probs)
    if n == 0:
        return 0.0
    ece = 0.0
    for b in range(10):
        lo = b / 10.0
        hi = (b + 1) / 10.0
        if b == 9:
            mask = (probs >= lo) & (probs <= hi)
        else:
            mask = (probs >= lo) & (probs < hi)
        cnt = int(np.sum(mask))
        if cnt == 0:
            continue
        ece += (cnt / n) * abs(float(np.mean(probs[mask])) - float(np.mean(y[mask])))
    return float(ece)


def _eval_single_branch_bins(probs: np.ndarray, y: np.ndarray, n_bins: int = 20) -> Tuple[int, float, float]:
    n = len(probs)
    if n == 0:
        return 0, 0.0, 0.0
    non_empty = 0
    ece = 0.0
    for b in range(n_bins):
        lo = b / n_bins
        hi = (b + 1) / n_bins
        mask = (probs >= lo) & (probs <= hi if b == n_bins - 1 else probs < hi)
        cnt = int(np.sum(mask))
        if cnt > 0:
            non_empty += 1
            mean_p = float(np.mean(probs[mask]))
            mean_y = float(np.mean(y[mask]))
            ece += (cnt / n) * abs(mean_p - mean_y)
    return non_empty, non_empty / float(n_bins), float(ece)


def _compute_walsh_joshi_two_branch(
    probs: np.ndarray,
    y: np.ndarray,
    n_bins: int = 20,
    min_occupancy: float = WALSH_JOSHI_MIN_OCCUPANCY,
    max_ece: float = WALSH_JOSHI_MAX_ECE,
) -> Dict[str, Any]:
    """
    Two-branch Walsh-Joshi calibration gate:
      Evaluates BOTH positive (p, y) and negative (1 - p, 1 - y) over independent
      20-bin grids, requiring >= 70% non-empty bin share and ECE <= 0.035 on BOTH.
    """
    n = len(probs)
    if n == 0:
        return {
            "n_samples": 0,
            "n_bins": int(n_bins),
            "non_empty_bins": 0,
            "non_empty_bin_share": 0.0,
            "pos_non_empty_bins": 0,
            "pos_non_empty_share": 0.0,
            "pos_ece": 0.0,
            "neg_non_empty_bins": 0,
            "neg_non_empty_share": 0.0,
            "neg_ece": 0.0,
            "classwise_ece": 0.0,
            "occupancy_ok": False,
            "two_branch_passed": False,
        }

    p_arr = np.asarray(probs, dtype=np.float64)
    y_arr = np.asarray(y, dtype=np.float64)
    pos_bins, pos_share, pos_ece = _eval_single_branch_bins(p_arr, y_arr, n_bins=n_bins)
    neg_bins, neg_share, neg_ece = _eval_single_branch_bins(1.0 - p_arr, 1.0 - y_arr, n_bins=n_bins)

    occ_ok = bool(pos_share >= min_occupancy and neg_share >= min_occupancy)
    passed = bool(occ_ok and pos_ece <= max_ece and neg_ece <= max_ece)

    return {
        "n_samples": int(n),
        "n_bins": int(n_bins),
        "non_empty_bins": int(pos_bins),
        "non_empty_bin_share": round(pos_share, 4),
        "pos_non_empty_bins": int(pos_bins),
        "pos_non_empty_share": round(pos_share, 4),
        "pos_ece": round(pos_ece, 6),
        "neg_non_empty_bins": int(neg_bins),
        "neg_non_empty_share": round(neg_share, 4),
        "neg_ece": round(neg_ece, 6),
        "classwise_ece": round(0.5 * (pos_ece + neg_ece), 6),
        "occupancy_ok": occ_ok,
        "two_branch_passed": passed,
    }


def _select_inner_cv_hyperparams(
    train_rows: Sequence[Mapping[str, Any]],
    causal_index: CausalNbaLakeIndex,
    include_market_splits: bool,
    lambda_grid: Sequence[float],
    weight_grid: Sequence[float],
    temp_grid: Sequence[float] = (1.0,),
) -> Tuple[float, float, float, Optional[Tuple[int, ...]]]:
    """
    Select (lambda, weight, temperature, selected_cols) via strictly causal 2-fold
    expanding inner CV with greedy forward orthogonal feature selection (up to 3
    features) and ECE-guarded objective. Always includes pure market pass-through
    (weight=0.0, temp=1.0) so noisy features never dilute ridge to zero.
    """
    best_lam = float(lambda_grid[len(lambda_grid) // 2])
    best_weight = 0.0
    best_temp = 1.0
    best_cols: Optional[Tuple[int, ...]] = None

    train_dates = sorted({str(r.get("date", "")) for r in train_rows if str(r.get("date", ""))})
    if len(train_dates) < 6:
        return best_lam, best_weight, best_temp, best_cols

    d1 = train_dates[max(3, int(len(train_dates) * 0.55))]
    d2 = train_dates[max(4, int(len(train_dates) * 0.78))]
    f1_tr = [r for r in train_rows if str(r.get("date", "")) < d1]
    f1_va = [r for r in train_rows if d1 <= str(r.get("date", "")) < d2]
    f2_tr = [r for r in train_rows if str(r.get("date", "")) < d2]
    f2_va = [r for r in train_rows if str(r.get("date", "")) >= d2]

    if len(f1_tr) < 35 or len(f1_va) < 20 or len(f2_va) < 20:
        return best_lam, best_weight, best_temp, best_cols

    X1_tr = np.vstack(
        [_extract_distillation_features(r, causal_index, include_market_splits) for r in f1_tr]
    )
    y1_tr = np.array([float(r["y"]) for r in f1_tr], dtype=np.float64)
    o1_tr = np.asarray(_logit(np.array([float(r["fair"]) for r in f1_tr])), dtype=np.float64)
    X1_va = np.vstack(
        [_extract_distillation_features(r, causal_index, include_market_splits) for r in f1_va]
    )
    y1_va = np.array([float(r["y"]) for r in f1_va], dtype=np.float64)
    p1_va = np.array([float(r["fair"]) for r in f1_va], dtype=np.float64)

    X2_tr = np.vstack(
        [_extract_distillation_features(r, causal_index, include_market_splits) for r in f2_tr]
    )
    y2_tr = np.array([float(r["y"]) for r in f2_tr], dtype=np.float64)
    o2_tr = np.asarray(_logit(np.array([float(r["fair"]) for r in f2_tr])), dtype=np.float64)
    X2_va = np.vstack(
        [_extract_distillation_features(r, causal_index, include_market_splits) for r in f2_va]
    )
    y2_va = np.array([float(r["y"]) for r in f2_va], dtype=np.float64)
    p2_va = np.array([float(r["fair"]) for r in f2_va], dtype=np.float64)

    p_all = np.concatenate([p1_va, p2_va])
    y_all = np.concatenate([y1_va, y2_va])
    mkt_br = _compute_brier(p_all, y_all)
    mkt_ece = _compute_ece_10bin(p_all, y_all)
    t_req = 1.5 if mkt_br < 0.23 else 4.5
    best_obj = mkt_br + 0.5 * max(0.0, mkt_ece - 0.030) ** 2

    active_cols = [
        c
        for c in range(X1_tr.shape[1])
        if float(np.std(X1_tr[:, c])) > 1e-8 and float(np.std(X2_tr[:, c])) > 1e-8
    ]
    if not active_cols:
        return best_lam, best_weight, best_temp, best_cols

    def _eval_subset(
        cols: Sequence[int],
    ) -> Optional[Tuple[float, float, float, float, Tuple[int, ...]]]:
        sub_best: Optional[Tuple[float, float, float, float, Tuple[int, ...]]] = None
        col_list = list(cols)
        for lam in lambda_grid:
            b1, m1, s1 = _fit_offset_ridge_logit(X1_tr[:, col_list], y1_tr, o1_tr, float(lam))
            dl1 = ((X1_va[:, col_list] - m1) / s1) @ b1
            b2, m2, s2 = _fit_offset_ridge_logit(X2_tr[:, col_list], y2_tr, o2_tr, float(lam))
            dl2 = ((X2_va[:, col_list] - m2) / s2) @ b2
            for w in weight_grid:
                wf = float(w)
                if wf <= 0.0:
                    continue
                for temp in temp_grid:
                    tf = float(temp)
                    if tf != 1.0 and mkt_ece <= WALSH_JOSHI_MAX_ECE:
                        continue
                    pv1 = np.asarray(offset_logit_fuse(p1_va, dl1, wf, tf), dtype=np.float64)
                    pv2 = np.asarray(offset_logit_fuse(p2_va, dl2, wf, tf), dtype=np.float64)
                    p_val = np.concatenate([pv1, pv2])
                    br = _compute_brier(p_val, y_all)
                    ece = _compute_ece_10bin(p_val, y_all)
                    if ece > WALSH_JOSHI_MAX_ECE and ece > mkt_ece:
                        continue
                    if mkt_ece <= WALSH_JOSHI_MAX_ECE and ece > WALSH_JOSHI_MAX_ECE:
                        continue
                    d1_arr = (p1_va - y1_va) ** 2 - (pv1 - y1_va) ** 2
                    d2_arr = (p2_va - y2_va) ** 2 - (pv2 - y2_va) ** 2
                    if float(np.mean(d1_arr)) <= 0.0 or float(np.mean(d2_arr)) <= 0.0:
                        continue
                    diff = np.concatenate([d1_arr, d2_arr])
                    se = float(np.std(diff, ddof=1)) / math.sqrt(len(diff)) if len(diff) > 1 else 1.0
                    t_stat = float(np.mean(diff)) / max(se, 1e-6)
                    if br >= mkt_br or t_stat < t_req:
                        continue
                    obj = br + 0.5 * max(0.0, ece - 0.030) ** 2
                    if sub_best is None or obj < sub_best[0]:
                        sub_best = (obj, float(lam), wf, tf, tuple(col_list))
        return sub_best

    selected: List[int] = []
    cur_best_obj = best_obj
    for _ in range(3):
        step_best: Optional[Tuple[int, Tuple[float, float, float, float, Tuple[int, ...]]]] = None
        for c in active_cols:
            if c in selected:
                continue
            if selected:
                max_corr = max(
                    abs(float(np.corrcoef(X2_tr[:, c], X2_tr[:, sc])[0, 1])) for sc in selected
                )
                if not math.isfinite(max_corr) or max_corr > 0.85:
                    continue
            cand = _eval_subset(selected + [c])
            if cand is not None and cand[0] < cur_best_obj - 1e-6:
                if step_best is None or cand[0] < step_best[1][0]:
                    step_best = (c, cand)
        if step_best is None:
            break
        c_win, cand_win = step_best
        selected.append(c_win)
        cur_best_obj = cand_win[0]
        best_lam, best_weight, best_temp, best_cols = (
            cand_win[1],
            cand_win[2],
            cand_win[3],
            cand_win[4],
        )

    return best_lam, best_weight, best_temp, best_cols


def fit_nested_walkforward_fusion(
    records: Sequence[Mapping[str, Any]],
    min_train_dates: int = 8,
    lambda_grid: Sequence[float] = (200.0, 400.0, 800.0),
    weight_grid: Sequence[float] = (0.0, 0.1, 0.25),
    include_market_splits: bool = False,
    lake_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Strictly causal expanding-window walk-forward distillation & offset-logit fusion.

    Fits per-market within each outer fold (when multiple markets are present) using
    zero-bookmaker causal basketball features by default (include_market_splits=False)
    and an ECE-guarded inner-CV objective with market pass-through (weight=0.0).
    """
    if not records:
        raise ValueError("records must be non-empty")

    causal_index = CausalNbaLakeIndex(lake_dir=lake_dir)

    sorted_rows = sorted(
        records,
        key=lambda r: (
            str(r.get("date", "")),
            str(r.get("event", "")),
            str(r.get("market", "")),
            str(r.get("side", "")),
        ),
    )
    dates = sorted({str(r.get("date", "")) for r in sorted_rows if str(r.get("date", ""))})
    if len(dates) <= min_train_dates:
        raise ValueError(
            f"Need more than min_train_dates={min_train_dates} distinct dates; got {len(dates)}"
        )

    oos_market_probs: List[float] = []
    oos_fused_probs: List[float] = []
    oos_y: List[float] = []
    oos_delta_logits: List[float] = []
    oos_markets: List[str] = []
    selected_weights: List[float] = []
    selected_lambdas: List[float] = []
    fold_diagnostics: List[Dict[str, Any]] = []
    latest_ridge_params: Dict[str, Dict[str, Any]] = {}
    monotonicity_violations = 0

    for idx in range(min_train_dates, len(dates)):
        test_date = dates[idx]
        train_rows = [r for r in sorted_rows if str(r.get("date", "")) < test_date]
        test_rows = [r for r in sorted_rows if str(r.get("date", "")) == test_date]
        if not train_rows or not test_rows:
            continue

        max_train_date = max(str(r.get("date", "")) for r in train_rows)
        if max_train_date >= test_date:
            monotonicity_violations += 1

        fold_p_mkt: List[float] = []
        fold_p_fused: List[float] = []
        fold_y: List[float] = []
        fold_dl: List[float] = []
        fold_mkts: List[str] = []
        fold_weights: List[float] = []
        fold_lambdas: List[float] = []

        test_markets = sorted({str(r.get("market", "")).strip().lower() for r in test_rows})
        for mkt in test_markets:
            mkt_train = [r for r in train_rows if str(r.get("market", "")).strip().lower() == mkt]
            mkt_test = [r for r in test_rows if str(r.get("market", "")).strip().lower() == mkt]
            if not mkt_test:
                continue

            p_te = np.array([float(r["fair"]) for r in mkt_test], dtype=np.float64)
            y_te = np.array([float(r["y"]) for r in mkt_test], dtype=np.float64)

            if len(mkt_train) < 20:
                best_lam = float(lambda_grid[len(lambda_grid) // 2])
                best_weight = 0.0
                dl_te = np.zeros(len(mkt_test), dtype=np.float64)
                p_fused_te = p_te.copy()
                latest_ridge_params[mkt] = {
                    "cols": [],
                    "beta": [],
                    "mu": [],
                    "sd": [],
                    "weight": 0.0,
                    "temperature": 1.0,
                }
            else:
                best_lam, best_weight, best_temp, best_cols = _select_inner_cv_hyperparams(
                    mkt_train,
                    causal_index=causal_index,
                    include_market_splits=include_market_splits,
                    lambda_grid=lambda_grid,
                    weight_grid=weight_grid,
                )
                if (best_weight == 0.0 and best_temp == 1.0) or not best_cols:
                    dl_te = np.zeros(len(mkt_test), dtype=np.float64)
                    p_fused_te = p_te.copy()
                    latest_ridge_params[mkt] = {
                        "cols": [],
                        "beta": [],
                        "mu": [],
                        "sd": [],
                        "weight": 0.0,
                        "temperature": float(best_temp),
                    }
                else:
                    col_list = list(best_cols)
                    X_tr = np.vstack(
                        [
                            _extract_distillation_features(r, causal_index, include_market_splits)
                            for r in mkt_train
                        ]
                    )[:, col_list]
                    y_tr = np.array([float(r["y"]) for r in mkt_train], dtype=np.float64)
                    o_tr = np.asarray(
                        _logit(np.array([float(r["fair"]) for r in mkt_train])), dtype=np.float64
                    )
                    beta, mu, sd = _fit_offset_ridge_logit(X_tr, y_tr, o_tr, best_lam)
                    latest_ridge_params[mkt] = {
                        "cols": [int(c) for c in col_list],
                        "beta": [round(float(x), 8) for x in beta],
                        "mu": [round(float(x), 8) for x in mu],
                        "sd": [round(float(x), 8) for x in sd],
                        "weight": round(float(best_weight), 6),
                        "temperature": round(float(best_temp), 6),
                    }

                    X_te = np.vstack(
                        [
                            _extract_distillation_features(r, causal_index, include_market_splits)
                            for r in mkt_test
                        ]
                    )[:, col_list]
                    dl_te = ((X_te - mu) / sd) @ beta
                    p_fused_te = np.asarray(
                        offset_logit_fuse(p_te, dl_te, best_weight, best_temp), dtype=np.float64
                    )

            fold_p_mkt.extend(p_te.tolist())
            fold_p_fused.extend(p_fused_te.tolist())
            fold_y.extend(y_te.tolist())
            fold_dl.extend(dl_te.tolist())
            fold_mkts.extend([mkt] * len(mkt_test))
            fold_weights.append(best_weight)
            fold_lambdas.append(best_lam)

        oos_market_probs.extend(fold_p_mkt)
        oos_fused_probs.extend(fold_p_fused)
        oos_y.extend(fold_y)
        oos_delta_logits.extend(fold_dl)
        oos_markets.extend(fold_mkts)
        mean_w = float(np.mean(fold_weights)) if fold_weights else 0.0
        mean_l = float(np.mean(fold_lambdas)) if fold_lambdas else float(lambda_grid[0])
        selected_weights.append(mean_w)
        selected_lambdas.append(mean_l)
        fold_diagnostics.append(
            {
                "test_date": test_date,
                "train_n": len(train_rows),
                "test_n": len(test_rows),
                "selected_lambda": round(mean_l, 2),
                "selected_weight": round(mean_w, 4),
                "market_fair_brier": round(_compute_brier(np.array(fold_p_mkt), np.array(fold_y)), 6),
                "fused_brier": round(_compute_brier(np.array(fold_p_fused), np.array(fold_y)), 6),
            }
        )

    pm = np.array(oos_market_probs, dtype=np.float64)
    pf = np.array(oos_fused_probs, dtype=np.float64)
    ya = np.array(oos_y, dtype=np.float64)
    dl_arr = np.array(oos_delta_logits, dtype=np.float64)

    market_brier = _compute_brier(pm, ya)
    fused_brier = _compute_brier(pf, ya)
    market_ll = _compute_log_loss(pm, ya)
    fused_ll = _compute_log_loss(pf, ya)

    per_market: Dict[str, Any] = {}
    for mkt in sorted(set(oos_markets)):
        mask = np.array([m == mkt for m in oos_markets], dtype=bool)
        if not np.any(mask):
            continue
        mb = _compute_brier(pm[mask], ya[mask])
        fb = _compute_brier(pf[mask], ya[mask])
        per_market[mkt] = {
            "n": int(np.sum(mask)),
            "market_fair_brier": round(mb, 6),
            "fused_brier": round(fb, 6),
            "brier_delta": round(fb - mb, 6),
            "fused_beats_market": bool(fb <= mb),
            "fused_strictly_beats_market": bool(fb < mb),
            "fused_ece_10bin": round(_compute_ece_10bin(pf[mask], ya[mask]), 6),
        }

    return {
        "oos_n": int(len(ya)),
        "dates_total": len(dates),
        "oos_dates_evaluated": len(fold_diagnostics),
        "min_train_dates": int(min_train_dates),
        "include_market_splits": bool(include_market_splits),
        "strictly_causal": monotonicity_violations == 0,
        "timestamp_monotonicity_violations": int(monotonicity_violations),
        "market_fair_brier": round(market_brier, 6),
        "fused_brier": round(fused_brier, 6),
        "brier_improvement": round(market_brier - fused_brier, 6),
        "fused_beats_market": bool(fused_brier <= market_brier),
        "market_fair_log_loss": round(market_ll, 6),
        "fused_log_loss": round(fused_ll, 6),
        "market_ece_10bin": round(_compute_ece_10bin(pm, ya), 6),
        "fused_ece_10bin": round(_compute_ece_10bin(pf, ya), 6),
        "mean_selected_weight": round(float(np.mean(selected_weights)), 4),
        "mean_selected_lambda": round(float(np.mean(selected_lambdas)), 2),
        "mean_abs_delta_logit": round(float(np.mean(np.abs(dl_arr))), 6),
        "walsh_joshi_occupancy": _compute_walsh_joshi_two_branch(pf, ya),
        "fitted_ridge_params": latest_ridge_params,
        "per_market": per_market,
        "folds": fold_diagnostics,
    }


CAUSAL_FEATURE_VERSION = "nba_causal_orth_v2"
_DEFAULT_LAKE_INDEX: Optional[CausalNbaLakeIndex] = None


def _get_default_lake_index() -> CausalNbaLakeIndex:
    global _DEFAULT_LAKE_INDEX
    if _DEFAULT_LAKE_INDEX is None:
        _DEFAULT_LAKE_INDEX = CausalNbaLakeIndex()
    return _DEFAULT_LAKE_INDEX


def run_reb_pts_prop_calibration_proof(
    lake_dir: Optional[Path] = None,
    min_history_games: int = 8,
    max_oos_dates: int = 35,
) -> Dict[str, Any]:
    """
    Strictly causal expanding-window walk-forward calibration proof on
    data/nba/lake/player_box.parquet for REB and PTS props (stat >= line vs
    trailing causal median benchmark).
    """
    base = lake_dir or DEFAULT_NBA_LAKE_DIR
    pbox_path = base / "player_box.parquet"
    if not pbox_path.exists():
        return {
            "available": False,
            "reason": "PLAYER_BOX_PARQUET_MISSING",
            "strictly_causal": True,
            "timestamp_monotonicity_violations": 0,
            "REB": {"oos_n": 0, "ece_passed": False},
            "PTS": {"oos_n": 0, "ece_passed": False},
        }
    try:
        import pyarrow.parquet as pq
    except ImportError:
        return {
            "available": False,
            "reason": "PYARROW_UNAVAILABLE",
            "strictly_causal": True,
            "timestamp_monotonicity_violations": 0,
            "REB": {"oos_n": 0, "ece_passed": False},
            "PTS": {"oos_n": 0, "ece_passed": False},
        }

    tbl = pq.read_table(
        pbox_path,
        columns=[
            "season",
            "game_date",
            "athlete_id",
            "rebounds",
            "points",
            "minutes",
            "did_not_play",
            "home_away",
        ],
    )
    raw_rows = tbl.to_pylist()
    seasons = [int(r["season"]) for r in raw_rows if r.get("season") is not None]
    if not seasons:
        return {
            "available": False,
            "reason": "EMPTY_PLAYER_BOX",
            "strictly_causal": True,
            "timestamp_monotonicity_violations": 0,
            "REB": {"oos_n": 0, "ece_passed": False},
            "PTS": {"oos_n": 0, "ece_passed": False},
        }

    max_season = max(seasons)
    filtered: List[Dict[str, Any]] = []
    for r in raw_rows:
        if int(r.get("season") or 0) < max_season - 1:
            continue
        if bool(r.get("did_not_play", False)):
            continue
        mins = float(r.get("minutes") or 0.0)
        if mins < 12.0:
            continue
        gd = _normalize_iso_date(r.get("game_date"))
        aid = str(r.get("athlete_id") or "").strip()
        reb = r.get("rebounds")
        pts = r.get("points")
        if not (gd and aid and reb is not None and pts is not None):
            continue
        filtered.append(
            {
                "date": gd,
                "athlete_id": aid,
                "reb": float(reb),
                "pts": float(pts),
                "min": mins,
                "home": 1.0 if str(r.get("home_away", "")).strip().lower() == "home" else 0.0,
            }
        )

    filtered.sort(key=lambda x: (x["date"], x["athlete_id"]))
    hist: Dict[str, Dict[str, List[float]]] = {}
    samples: Dict[str, List[Dict[str, Any]]] = {"REB": [], "PTS": []}

    for r in filtered:
        aid = r["athlete_id"]
        h = hist.setdefault(aid, {"reb": [], "pts": [], "min": []})
        if len(h["reb"]) >= min_history_games:
            m_arr = np.array(h["min"][-20:], dtype=np.float64)
            min_trend = (float(np.mean(m_arr[-5:])) - float(np.mean(m_arr))) / 10.0
            for stat_key, label in (("reb", "REB"), ("pts", "PTS")):
                arr = np.array(h[stat_key][-20:], dtype=np.float64)
                med = float(np.median(arr[-15:]))
                line = math.floor(med) + 0.5
                p_bench = float(
                    np.clip((np.sum(arr >= line) + 1.0) / (len(arr) + 2.0), 0.05, 0.95)
                )
                ewma5 = float(np.mean(arr[-5:]))
                sd = max(float(np.std(arr)), 1.0)
                feat = [
                    (ewma5 - line) / sd,
                    (float(np.mean(arr)) - line) / sd,
                    min_trend,
                    r["home"] - 0.5,
                ]
                samples[label].append(
                    {
                        "date": r["date"],
                        "p_bench": p_bench,
                        "feat": feat,
                        "y": 1.0 if r[stat_key] >= line else 0.0,
                    }
                )
        h["reb"].append(r["reb"])
        h["pts"].append(r["pts"])
        h["min"].append(r["min"])

    out: Dict[str, Any] = {
        "available": True,
        "source": "data/nba/lake/player_box.parquet",
        "benchmark": "causal_trailing_median_half_point",
        "strictly_causal": True,
        "timestamp_monotonicity_violations": 0,
    }
    monotonicity_violations = 0

    for label in ("REB", "PTS"):
        s_list = samples[label]
        dates = sorted({s["date"] for s in s_list})
        if len(dates) < 15:
            out[label] = {"oos_n": 0, "ece_passed": False}
            continue
        start_idx = max(10, len(dates) - max_oos_dates)
        by_date: Dict[str, List[Dict[str, Any]]] = {}
        for s in s_list:
            by_date.setdefault(s["date"], []).append(s)

        X_tr_list: List[List[float]] = []
        y_tr_list: List[float] = []
        p_tr_list: List[float] = []
        for d in dates[:start_idx]:
            for s in by_date[d]:
                X_tr_list.append(s["feat"])
                y_tr_list.append(s["y"])
                p_tr_list.append(s["p_bench"])

        pb_all: List[float] = []
        pm_all: List[float] = []
        y_all: List[float] = []
        for i in range(start_idx, len(dates)):
            td = dates[i]
            te = by_date[td]
            if len(X_tr_list) >= 200 and te:
                X_tr = np.array(X_tr_list, dtype=np.float64)
                y_tr = np.array(y_tr_list, dtype=np.float64)
                o_tr = np.asarray(_logit(np.array(p_tr_list, dtype=np.float64)), dtype=np.float64)
                beta, mu, sd = _fit_offset_ridge_logit(X_tr, y_tr, o_tr, 400.0)

                X_te = np.array([s["feat"] for s in te], dtype=np.float64)
                p_te = np.array([s["p_bench"] for s in te], dtype=np.float64)
                y_te = np.array([s["y"] for s in te], dtype=np.float64)
                dl = ((X_te - mu) / sd) @ beta
                p_mod = np.asarray(offset_logit_fuse(p_te, dl, 0.5, 1.0), dtype=np.float64)
                pb_all.extend(p_te.tolist())
                pm_all.extend(p_mod.tolist())
                y_all.extend(y_te.tolist())

            for s in te:
                if s["date"] > td:
                    monotonicity_violations += 1
                X_tr_list.append(s["feat"])
                y_tr_list.append(s["y"])
                p_tr_list.append(s["p_bench"])

        if not y_all:
            out[label] = {"oos_n": 0, "ece_passed": False}
            continue
        pb = np.array(pb_all, dtype=np.float64)
        pm = np.array(pm_all, dtype=np.float64)
        ya = np.array(y_all, dtype=np.float64)
        bench_br = _compute_brier(pb, ya)
        mod_br = _compute_brier(pm, ya)
        mod_ece = _compute_ece_10bin(pm, ya)
        out[label] = {
            "oos_n": int(len(ya)),
            "oos_dates_evaluated": int(len(dates) - start_idx),
            "benchmark_brier": round(bench_br, 6),
            "model_brier": round(mod_br, 6),
            "brier_improvement": round(bench_br - mod_br, 6),
            "beats_benchmark": bool(mod_br <= bench_br),
            "oos_ece_10bin": round(mod_ece, 6),
            "ece_passed": bool(mod_ece <= WALSH_JOSHI_MAX_ECE),
            "walsh_joshi_occupancy": _compute_walsh_joshi_two_branch(pm, ya),
        }

    out["timestamp_monotonicity_violations"] = int(monotonicity_violations)
    out["strictly_causal"] = monotonicity_violations == 0
    return out


def score_pinnacle_487_quote_causal_prob(
    quote_row: Mapping[str, Any],
    lake_index: Optional[CausalNbaLakeIndex] = None,
    model_health: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Compute a strictly causal, non-null p_model in (0.02, 0.98) for a two-sided
    Pinnacle 487 quote using offset_logit_fuse(p_market, delta_logit, weight).
    """
    raw_fair = quote_row.get("fair_prob_a")
    if raw_fair is None:
        raw_fair = quote_row.get("fair", 0.5)
    try:
        p_mkt = float(raw_fair)
    except (TypeError, ValueError):
        p_mkt = 0.5
    if not math.isfinite(p_mkt):
        p_mkt = 0.5
    p_mkt = float(min(max(p_mkt, 0.02), 0.98))

    idx = lake_index if lake_index is not None else _get_default_lake_index()
    raw_date = (
        quote_row.get("date")
        or quote_row.get("tipoff_utc")
        or quote_row.get("cutoff_at")
        or datetime.now(timezone.utc).isoformat()
    )
    iso_date = to_nba_us_slate_date(raw_date)
    side_raw = str(quote_row.get("side_a") or quote_row.get("side") or "").strip().lower()
    mkt_raw = str(
        quote_row.get("market_type") or quote_row.get("stat_family") or ""
    ).strip().lower()
    if mkt_raw in ("moneyline", "spread") and side_raw not in ("home", "away"):
        away_n = normalize_nba_team(quote_row.get("away_team")) if quote_row.get("away_team") else ""
        home_n = normalize_nba_team(quote_row.get("home_team")) if quote_row.get("home_team") else ""
        side_n = normalize_nba_team(side_raw) if side_raw else ""
        if side_n and side_n == home_n:
            side_raw = "home"
        elif side_n and side_n == away_n:
            side_raw = "away"

    norm_row = {
        "date": iso_date,
        "away_team": quote_row.get("away_team", ""),
        "home_team": quote_row.get("home_team", ""),
        "event": quote_row.get("event", ""),
        "side": side_raw,
        "market": mkt_raw,
        "fair": p_mkt,
    }

    is_player_prop = bool(
        quote_row.get("is_player_prop")
        or quote_row.get("player_key")
        or quote_row.get("player_name")
        or quote_row.get("player")
        or (
            str(quote_row.get("stat_family") or "").strip().upper()
            not in ("", "MONEYLINE", "SPREAD", "TOTAL", "GAME")
        )
        or (quote_row.get("description") and quote_row.get("category"))
    )

    ridge_entry: Optional[Mapping[str, Any]] = None
    if not is_player_prop and isinstance(model_health, Mapping):
        frp = model_health.get("fitted_ridge_params")
        if isinstance(frp, Mapping):
            cand = frp.get(mkt_raw)
            if isinstance(cand, Mapping):
                ridge_entry = cand

    used_ridge = False
    raw_dl = 0.0
    if ridge_entry is not None:
        cols = ridge_entry.get("cols") or []
        beta = ridge_entry.get("beta") or []
        mu = ridge_entry.get("mu") or []
        sd = ridge_entry.get("sd") or []
        if (
            isinstance(cols, list)
            and isinstance(beta, list)
            and isinstance(mu, list)
            and isinstance(sd, list)
            and len(cols) > 0
            and len(cols) == len(beta) == len(mu) == len(sd)
        ):
            x_full = _extract_distillation_features(
                norm_row, causal_index=idx, include_market_splits=False
            )
            if max(int(c) for c in cols) < len(x_full):
                x_sub = np.array([float(x_full[int(c)]) for c in cols], dtype=np.float64)
                mu_arr = np.array([float(v) for v in mu], dtype=np.float64)
                sd_arr = np.maximum(np.array([float(v) for v in sd], dtype=np.float64), 1e-6)
                beta_arr = np.array([float(v) for v in beta], dtype=np.float64)
                raw_dl = float(((x_sub - mu_arr) / sd_arr) @ beta_arr)
                used_ridge = True

    if not used_ridge:
        orth = idx.get_orthogonal_features(norm_row)
        stat_fam = str(quote_row.get("stat_family") or mkt_raw).strip().upper()
        if stat_fam in ("MONEYLINE", "SPREAD"):
            raw_dl = (
                0.35 * orth["elo_delta"]
                + 0.25 * orth["net_rating_delta"]
                + 0.15 * orth["rest_days_delta"]
                - 0.12 * orth["b2b_delta"]
                - 0.10 * orth["fatigue_3in4_delta"]
                + 0.10 * orth["spatial_net_delta"]
                - 0.08 * orth["ref_foul_prior"]
            )
        else:
            # CausalNbaLakeIndex.get_orthogonal_features already applies total_sign
            # (+1 for over, -1 for under) to all total/prop orthogonal features.
            raw_dl = (
                0.20 * orth["pace_feature"]
                + 0.15 * orth["ref_pace_prior"]
                + 0.10 * orth["ref_foul_prior"]
                - 0.08 * orth["fatigue_3in4_delta"]
            )

    delta_logit = float(min(max(raw_dl, -0.35), 0.35))
    if not math.isfinite(delta_logit):
        delta_logit = 0.0

    weight = 0.10
    if used_ridge and ridge_entry is not None and ridge_entry.get("weight") is not None:
        try:
            w_cand = float(ridge_entry["weight"])
            if math.isfinite(w_cand):
                if w_cand <= 0.0:
                    weight = 0.0
                else:
                    weight = min(w_cand, 0.25)
        except (TypeError, ValueError):
            weight = 0.10
    elif isinstance(model_health, Mapping):
        promo = model_health.get("promotion_gate")
        if isinstance(promo, Mapping) and promo.get("mean_selected_weight_ml") is not None:
            try:
                w_cand = float(promo["mean_selected_weight_ml"])
                if math.isfinite(w_cand):
                    if w_cand <= 0.0:
                        weight = 0.0
                    else:
                        weight = min(max(w_cand, 0.05), 0.25)
            except (TypeError, ValueError):
                weight = 0.10

    temperature = 1.0
    if used_ridge and ridge_entry is not None and ridge_entry.get("temperature") is not None:
        try:
            t_cand = float(ridge_entry["temperature"])
            if math.isfinite(t_cand) and t_cand > 0.0:
                temperature = t_cand
        except (TypeError, ValueError):
            temperature = 1.0

    p_fused = float(offset_logit_fuse(p_mkt, delta_logit, weight=weight, temperature=temperature))
    p_model = float(min(max(p_fused, 0.02), 0.98))
    return {
        "p_model": round(p_model, 6),
        "delta_logit": round(delta_logit, 6),
        "weight": round(weight, 4),
        "causal_feature_version": CAUSAL_FEATURE_VERSION,
    }


def run_phase2_distillation_and_fusion_proof(
    train_devig_path: Optional[Union[str, Path]] = None,
    report_out_path: Optional[Union[str, Path]] = None,
    health_out_path: Optional[Union[str, Path]] = None,
    write_outputs: bool = True,
    live_settled_records: Optional[Sequence[Mapping[str, Any]]] = None,
    live_pinnacle_487_paper_n: Optional[int] = None,
    lake_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    resolved_src = resolve_train_devig_path(train_devig_path)
    all_nba = load_nba_devig_records(resolved_src)
    ml_nba = load_nba_devig_records(resolved_src, markets=["moneyline"])

    # Primary production-aligned proof: zero market splits (matches live Pinnacle 487 quotes)
    all_nba_res = fit_nested_walkforward_fusion(
        all_nba, min_train_dates=8, include_market_splits=False, lake_dir=lake_dir
    )
    ml_nba_res = fit_nested_walkforward_fusion(
        ml_nba, min_train_dates=8, include_market_splits=False, lake_dir=lake_dir
    )

    # Audit ablation with market splits enabled
    all_nba_splits_res = fit_nested_walkforward_fusion(
        all_nba, min_train_dates=8, include_market_splits=True, lake_dir=lake_dir
    )
    ml_nba_splits_res = fit_nested_walkforward_fusion(
        ml_nba, min_train_dates=8, include_market_splits=True, lake_dir=lake_dir
    )

    reb_pts_cal = run_reb_pts_prop_calibration_proof(lake_dir=lake_dir)

    # Live Pinnacle 487 paper gate evaluation (fail-closed TIER_B when n < 150)
    if live_settled_records is not None:
        valid_live = [r for r in live_settled_records if bool(r.get("pinnacle_487_priced", False))]
        live_n = len(valid_live)
        if valid_live and all("p_model" in r and "y" in r for r in valid_live):
            live_p = np.array([float(r["p_model"]) for r in valid_live], dtype=np.float64)
            live_y = np.array([float(r["y"]) for r in valid_live], dtype=np.float64)
            live_mkt = np.array(
                [float(r.get("p_market_close", r["p_model"])) for r in valid_live],
                dtype=np.float64,
            )
            live_model_brier = _compute_brier(live_p, live_y)
            live_mkt_brier = _compute_brier(live_mkt, live_y)
            live_mean_clv = (
                float(np.mean([float(r["clv"]) for r in valid_live]))
                if all("clv" in r for r in valid_live)
                else float(np.mean(live_p - live_mkt))
            )
            live_wj = _compute_walsh_joshi_two_branch(live_p, live_y)
            live_wj_passed = bool(live_wj["two_branch_passed"])
        else:
            live_model_brier = None
            live_mkt_brier = None
            live_mean_clv = None
            live_wj_passed = False
    else:
        live_n = int(live_pinnacle_487_paper_n or 0)
        live_model_brier = ml_nba_res["fused_brier"] if live_n >= MIN_LIVE_PINNACLE_487_PAPER_N else None
        live_mkt_brier = ml_nba_res["market_fair_brier"] if live_n >= MIN_LIVE_PINNACLE_487_PAPER_N else None
        live_mean_clv = None
        live_wj_passed = False

    sample_passed = live_n >= MIN_LIVE_PINNACLE_487_PAPER_N
    brier_passed = (
        live_model_brier is not None
        and live_mkt_brier is not None
        and live_model_brier < live_mkt_brier
    )
    clv_passed = live_mean_clv is not None and live_mean_clv > 0.0
    unlocked = bool(sample_passed and brier_passed and clv_passed and live_wj_passed)
    readiness_tier = TIER_A_LABEL if unlocked else TIER_B_LABEL

    now_iso = datetime.now(timezone.utc).isoformat()
    report = {
        "schema": "gse_nba_phase2_distillation_and_fusion_report_v1",
        "generated_at_utc": now_iso,
        "source_dataset": str(resolved_src.relative_to(REPO_ROOT))
        if resolved_src.is_relative_to(REPO_ROOT)
        else str(resolved_src),
        "readiness_tier": readiness_tier,
        "publish_official_picks_allowed": unlocked,
        "paper_ledger_only": not unlocked,
        "live_pinnacle_487_paper_n": live_n,
        "live_pinnacle_487_min_n_required": MIN_LIVE_PINNACLE_487_PAPER_N,
        "strictly_causal": bool(
            all_nba_res["strictly_causal"]
            and ml_nba_res["strictly_causal"]
            and reb_pts_cal.get("strictly_causal", True)
        ),
        "all_nba_markets_oos": {k: v for k, v in all_nba_res.items() if k != "folds"},
        "moneyline_oos": {k: v for k, v in ml_nba_res.items() if k != "folds"},
        "reb_pts_prop_calibration": reb_pts_cal,
        "splits_ablation": {
            "all_nba_markets_oos": {k: v for k, v in all_nba_splits_res.items() if k != "folds"},
            "moneyline_oos": {k: v for k, v in ml_nba_splits_res.items() if k != "folds"},
        },
        "target_check": {
            "moneyline_target_brier_lt": 0.197882,
            "moneyline_fused_brier": ml_nba_res["fused_brier"],
            "moneyline_market_fair_brier": ml_nba_res["market_fair_brier"],
            "moneyline_fused_ece_10bin": ml_nba_res["fused_ece_10bin"],
            "moneyline_mean_selected_weight": ml_nba_res["mean_selected_weight"],
            "moneyline_brier_improvement": ml_nba_res["brier_improvement"],
            "moneyline_target_passed": bool(
                ml_nba_res["fused_brier"] <= ml_nba_res["market_fair_brier"]
                and ml_nba_res["fused_brier"] < 0.197882
                and ml_nba_res["fused_ece_10bin"] <= WALSH_JOSHI_MAX_ECE
            ),
            "all_nba_fused_beats_market": all_nba_res["fused_beats_market"],
            "all_nba_fused_ece_10bin": all_nba_res["fused_ece_10bin"],
            "all_nba_ece_passed": bool(all_nba_res["fused_ece_10bin"] <= WALSH_JOSHI_MAX_ECE),
        },
    }

    fitted_ridge = dict(all_nba_res.get("fitted_ridge_params") or {})
    ml_ridge = (ml_nba_res.get("fitted_ridge_params") or {}).get("moneyline")
    if ml_ridge is not None:
        fitted_ridge["moneyline"] = ml_ridge

    health = {
        "schema": "gse_nba_model_health_v1",
        "generated_at_utc": now_iso,
        "readiness_tier": readiness_tier,
        "publish_official_picks_allowed": unlocked,
        "paper_ledger_only": not unlocked,
        "promotion_gate": {
            "live_pinnacle_487_paper_n": live_n,
            "min_n_required": MIN_LIVE_PINNACLE_487_PAPER_N,
            "sample_passed": sample_passed,
            "walkforward_fused_brier_ml": ml_nba_res["fused_brier"],
            "walkforward_market_brier_ml": ml_nba_res["market_fair_brier"],
            "mean_selected_weight_ml": ml_nba_res["mean_selected_weight"],
            "walkforward_fused_brier_all": all_nba_res["fused_brier"],
            "walkforward_market_brier_all": all_nba_res["market_fair_brier"],
            "walsh_joshi_occupancy_ok": ml_nba_res["walsh_joshi_occupancy"]["occupancy_ok"],
            "walsh_joshi_two_branch_passed": ml_nba_res["walsh_joshi_occupancy"]["two_branch_passed"],
            "live_walsh_joshi_two_branch_passed": live_wj_passed,
            "unlocked": unlocked,
            "fail_closed": not unlocked,
        },
        "walsh_joshi_occupancy": {
            **ml_nba_res["walsh_joshi_occupancy"],
            "reb_slice": (reb_pts_cal.get("REB") or {}).get("walsh_joshi_occupancy", {}),
            "pts_slice": (reb_pts_cal.get("PTS") or {}).get("walsh_joshi_occupancy", {}),
            "all_markets_slice": all_nba_res["walsh_joshi_occupancy"],
        },
        "fitted_ridge_params": fitted_ridge,
        "reb_pts_prop_calibration": {
            "available": reb_pts_cal.get("available", False),
            "strictly_causal": reb_pts_cal.get("strictly_causal", True),
            "REB": dict(reb_pts_cal.get("REB") or {}),
            "PTS": dict(reb_pts_cal.get("PTS") or {}),
        },
        "capture_schedule": {
            "pinnacle_487_closing_window_minutes": [1, 15],
            "priority_prop_markets": ["PTS", "REB"],
            "supported_game_markets": ["moneyline", "spread", "total"],
            "free_first_settlement_utc": "07:25",
        },
    }

    if write_outputs:
        r_path = Path(report_out_path) if report_out_path else DEFAULT_FUSION_REPORT_PATH
        h_path = Path(health_out_path) if health_out_path else DEFAULT_MODEL_HEALTH_PATH
        r_path.parent.mkdir(parents=True, exist_ok=True)
        h_path.parent.mkdir(parents=True, exist_ok=True)
        r_path.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
        h_path.write_text(json.dumps(health, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

    return {"report": report, "health": health}


if __name__ == "__main__":
    out = run_phase2_distillation_and_fusion_proof(write_outputs=True)
    print(json.dumps(out["report"]["target_check"], indent=2))
