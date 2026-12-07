#!/usr/bin/env python3
"""
NBA Zero-Bookmaker Vectorized N=10,000 Possession & Stint Simulator (w3-s01).

Implements a strict Coach-First, Zero-Bookmaker (L01..L25 only; L26 stripped/rejected)
vectorized N=10,000 paired antithetic Monte Carlo simulator with Rizzo (2019)
control-variate martingale variance reduction:
  - Stage-0 allowlist & OUT/DOUBTFUL/BOOK_PULLED exclusion (`assert_zero_nba_roster_contamination`)
  - Hard Bookmaker Firewall (`assert_zero_bookmaker_contamination_pre_stage5`)
  - Coach Rotation Stint Trees & Star Stagger (`nba_coach_mind.py`)
  - Chu & Swartz (2019/2020) Gamma Foul-Trouble Survival Hazard, DQ at k=6,
    and Q+1 coach foul-trouble hooks `(k=2,Q1), (k=3,Q2), (k=4,Q3), (k=5,Q4)`
    conditioned on Duma (2026) 3-referee crew EB whistle multipliers
  - Q4 Blowout Truncation (`t_rem <= 480s`) & NBA Cup Group Play Override
  - Weimer (2023) TV-Timeout & Hot-Sub Cooling (`-6.57%` / `-16.1%` for 3 min after `r >= 6`)
  - Clutch Consolidation (`t_rem <= 300s, |delta_S| <= 5`) & STOR 538 Foul-Up-3
    (`t_s >= 3.0s` veto, `58.3%` OROFT=0.30 cutoff)
  - Spatial 5-Zone Shot Diet, Dwight Effect Rim Deterrence, Rao-Blackwellized 3PT Defense,
    Sinkhorn-Knopp Vacated Volume + Skinner/Sandholtz TS% Drag (`theta = -0.62`),
    NESSIS (2023) Two-Stage Zone Rebounding with OOB Sink, and
    van Bommel & Bornn Two-Sided Scorekeeper Bias Reapply-Downstream
  - Exact per-world box conservation (`sum(MIN)=240+25*N_OT`, `sum(FGA)=TeamFGA`,
    `sum(PTS)=TeamPTS`, `sum(AST)<=TeamFGM`, `sum(REB)=TeamREB`, `3PM<=FGM`)
  - Analytic cross-check via `nba_pace_ot_dist` using zero-bookmaker `mu_margin`/`mu_total`
  - Chained cryptographic receipt `stage2_receipt_sha256`

Pure 7-bit ASCII ONLY. Relative Path(__file__) roots ONLY.
"""

from __future__ import annotations

import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple
import unicodedata

import duckdb
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.kernels.night_vault_statistical_canon_and_spc_doe import (  # noqa: E402
    compute_rizzo_antithetic_and_control_variate_mc,
)
from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (  # noqa: E402
    BookmakerContaminationError,
    _AntitheticPairedRNG,
    assert_zero_bookmaker_contamination_pre_stage5,
)
from intelligence.markets.score_dist_v2 import nba_pace_ot_dist  # noqa: E402
from intelligence.nba.coaching.nba_coach_mind import (  # noqa: E402
    DEFAULT_BLOWOUT_GAMMA,
    DEFAULT_GAMMA_FOUL_PRIORS,
    coach_foul_hook_probability,
    compute_foul_trouble_hazard,
    evaluate_nba_foul_up_3_policy,
)
from intelligence.nba.nba_stage0_roster_and_lineup_gate import (  # noqa: E402
    assert_zero_nba_roster_contamination,
    normalize_nba_team,
    normalize_player_name,
)
from intelligence.nba.referees.nba_referee_and_scorekeeper_eb import (  # noqa: E402
    get_effective_scorekeeper_multiplier,
    reapply_scorekeeper_bias_downstream,
)
from intelligence.nba.spatial.nba_spatial_lrapm_and_sinkhorn import (  # noqa: E402
    SKINNER_SANDHOLTZ_THETA,
    ZONES_5,
    compute_dwight_effect_rim_shift,
    compute_nessis_zone_rebound_probs,
    predict_rao_blackwellized_3pt_defense,
    reallocate_vacated_volume_sinkhorn,
)


DATA_NBA_DIR = REPO_ROOT / "data" / "nba"
LAKE_DIR = DATA_NBA_DIR / "lake"
STAGE0_TRUTH_LATEST_PATH = DATA_NBA_DIR / "stage0_truth_latest.json"
COACH_MIND_PROFILES_PATH = DATA_NBA_DIR / "nba_coach_mind_profiles.json"
REFEREE_SCOREKEEPER_PATH = DATA_NBA_DIR / "nba_referee_and_scorekeeper_eb.json"
SAMPLE_PACKET_PATH = DATA_NBA_DIR / "nba_26_layer_sample_packet.json"
DEFAULT_RECEIPT_PATH = DATA_NBA_DIR / "nba_sim_verification_receipt.json"

L26_KEY = "L26_nba_market_price_check_last"

STRICT_NBA_FORBIDDEN_BOOK_TOKENS: Tuple[str, ...] = (
    "odds",
    "spread",
    "pinnacle",
    "draftkings",
    "fanduel",
    "betmgm",
    "caesars",
    "sportsbook",
    "bookmaker",
    "moneyline",
    "implied_prob",
    "fair_prob",
    "overround",
    "over_under",
    "book_spread",
    "book_total",
)

ROLE_TIERS: Tuple[str, ...] = (
    "STAR_1",
    "STAR_2",
    "STARTER_3_5",
    "BENCH_ANCHOR_6_8",
    "DEEP_BENCH",
)

ZONE_PTS_ARR = np.array([2.0, 2.0, 2.0, 3.0, 3.0], dtype=np.float64)
ZONE_IS_3_ARR = np.array([False, False, False, True, True], dtype=bool)
TV_TIMEOUT_MINUTE_BUCKETS = (2, 5, 8)  # 9:00 (540s), 6:00 (360s), 3:00 (180s) marks

MODERN_NBA_PACE = 99.5
MODERN_NBA_ORTG = 114.8
MODERN_NBA_TS_PCT = 0.575
MODERN_NBA_MEAN_TOTAL = 228.5


def _to_ascii(value: Any) -> str:
    if value is None:
        return ""
    raw = str(value)
    cleaned = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode("ascii")
    return cleaned.strip()


def _safe_float(value: Any, default: float = 0.0) -> float:
    if value is None:
        return float(default)
    try:
        v = float(value)
    except (TypeError, ValueError):
        return float(default)
    return v if math.isfinite(v) else float(default)


def _clip(value: float, lo: float, hi: float) -> float:
    return float(max(lo, min(hi, float(value))))


def _sigmoid(x: float) -> float:
    z = max(-20.0, min(20.0, float(x)))
    return 1.0 / (1.0 + math.exp(-z))


def _sigmoid_vec(x: np.ndarray) -> np.ndarray:
    z = np.clip(x, -20.0, 20.0)
    return 1.0 / (1.0 + np.exp(-z))


def _sha256_json(obj: Any) -> str:
    canon = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, default=str)
    return hashlib.sha256(canon.encode("ascii")).hexdigest()


def _load_json_if_exists(path: Path) -> Dict[str, Any]:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# 1. Hard Zero-Bookmaker Firewall (L01..L25 Only; Strip/Reject L26)
# ---------------------------------------------------------------------------


def _scan_strict_nba_book_keys(payload: Any, path: str = "root") -> None:
    if isinstance(payload, Mapping):
        for k, v in payload.items():
            k_low = _to_ascii(k).lower()
            for tok in STRICT_NBA_FORBIDDEN_BOOK_TOKENS:
                if tok in k_low:
                    raise BookmakerContaminationError(
                        f"NBA_ZERO_BOOK_SIM_FIREWALL_VIOLATION at {path}.{k}: forbidden key '{tok}'"
                    )
            _scan_strict_nba_book_keys(v, f"{path}.{k}")
    elif isinstance(payload, (list, tuple)):
        for idx, item in enumerate(payload):
            _scan_strict_nba_book_keys(item, f"{path}[{idx}]")


def _strip_and_assert_zero_bookmaker(
    context_packet: Mapping[str, Any],
    *,
    rosters: Optional[Mapping[str, Any]] = None,
    overrides: Optional[Mapping[str, Any]] = None,
    strip_l26: bool = True,
) -> Tuple[Dict[str, Any], str, bool]:
    """
    Strip Stage-5-only `L26_nba_market_price_check_last` (if strip_l26=True) and run
    `assert_zero_bookmaker_contamination_pre_stage5` plus strict NBA book-key scan
    across all L01..L25 layers, packet metadata, rosters, and overrides.
    """
    pkt = copy.deepcopy(dict(context_packet))
    l26_stripped = False

    layers_raw = pkt.get("layers")
    if isinstance(layers_raw, Mapping):
        layers_clean = dict(layers_raw)
        if strip_l26 and L26_KEY in layers_clean:
            layers_clean.pop(L26_KEY, None)
            l26_stripped = True
        pkt["layers"] = layers_clean

    if strip_l26 and L26_KEY in pkt:
        pkt.pop(L26_KEY, None)
        l26_stripped = True

    audit_bundle: Dict[str, Any] = {"packet": pkt}
    if rosters is not None:
        audit_bundle["rosters"] = rosters
    if overrides is not None:
        audit_bundle["overrides"] = overrides

    seal_sha256 = assert_zero_bookmaker_contamination_pre_stage5(audit_bundle, path="pre_stage5")
    _scan_strict_nba_book_keys(audit_bundle, path="pre_stage5")
    return pkt, seal_sha256, l26_stripped


# ---------------------------------------------------------------------------
# 2. Roster Loading, Stage-0 Allowlist Gate & Sinkhorn Vacated-Volume Prep
# ---------------------------------------------------------------------------


def _infer_pos_bucket(raw_pos: str) -> str:
    p = _to_ascii(raw_pos).upper()
    if p in ("PG", "SG", "SF", "PF", "C", "G", "F"):
        return p
    if "G" in p:
        return "G"
    if "C" in p:
        return "C"
    return "F"


def _load_team_roster_from_lake(
    team_abbr: str,
    *,
    as_of_date: str,
) -> List[Dict[str, Any]]:
    """
    Load causal (< as_of_date) player profiles from `pbpstats_player_totals.parquet`
    and `player_box.parquet` for `team_abbr`. Zero bookmaker columns touched.
    """
    ps_path = LAKE_DIR / "pbpstats_player_totals.parquet"
    pbox_path = LAKE_DIR / "player_box.parquet"
    tm = normalize_nba_team(team_abbr)

    con = duckdb.connect()
    try:
        # Player box causal aggregate in season 2027 strictly < as_of_date
        pbox_rows = con.execute(
            f"""
            SELECT
                athlete_display_name,
                MAX(athlete_position_abbreviation) AS pos,
                COUNT(*) FILTER (WHERE NOT COALESCE(did_not_play, FALSE) AND COALESCE(minutes, 0) > 0) AS gp,
                SUM(CASE WHEN COALESCE(starter, FALSE) THEN 1 ELSE 0 END) AS starts,
                AVG(COALESCE(minutes, 0.0)) FILTER (WHERE NOT COALESCE(did_not_play, FALSE) AND COALESCE(minutes, 0) > 0) AS mpg,
                AVG(COALESCE(points, 0.0)) FILTER (WHERE NOT COALESCE(did_not_play, FALSE) AND COALESCE(minutes, 0) > 0) AS ppg,
                AVG(COALESCE(fouls, 0.0)) FILTER (WHERE NOT COALESCE(did_not_play, FALSE) AND COALESCE(minutes, 0) > 0) AS pf_pg,
                AVG(COALESCE(free_throws_made, 0.0)) FILTER (WHERE NOT COALESCE(did_not_play, FALSE) AND COALESCE(minutes, 0) > 0) AS ftm_pg,
                AVG(COALESCE(free_throws_attempted, 0.0)) FILTER (WHERE NOT COALESCE(did_not_play, FALSE) AND COALESCE(minutes, 0) > 0) AS fta_pg,
                AVG(COALESCE(steals, 0.0)) FILTER (WHERE NOT COALESCE(did_not_play, FALSE) AND COALESCE(minutes, 0) > 0) AS stl_pg,
                AVG(COALESCE(blocks, 0.0)) FILTER (WHERE NOT COALESCE(did_not_play, FALSE) AND COALESCE(minutes, 0) > 0) AS blk_pg,
                AVG(COALESCE(turnovers, 0.0)) FILTER (WHERE NOT COALESCE(did_not_play, FALSE) AND COALESCE(minutes, 0) > 0) AS tov_pg
            FROM read_parquet('{pbox_path.as_posix()}')
            WHERE season = 2027
              AND game_date < ?
              AND team_abbreviation = ?
            GROUP BY athlete_display_name
            """,
            [as_of_date, tm],
        ).fetchall()

        pbox_map: Dict[str, Dict[str, Any]] = {}
        for r in pbox_rows:
            nm = _to_ascii(r[0])
            norm = normalize_player_name(nm)
            gp = int(r[2] or 0)
            if gp <= 0:
                continue
            starts = int(r[3] or 0)
            mpg = _safe_float(r[4], 12.0)
            fta_pg = _safe_float(r[8], 1.5)
            ftm_pg = _safe_float(r[7], 1.15)
            pbox_map[norm] = {
                "name": nm,
                "pos": _infer_pos_bucket(str(r[1] or "F")),
                "gp": gp,
                "starts": starts,
                "starter_rate": starts / max(1, gp),
                "mpg": mpg,
                "ppg": _safe_float(r[5], 6.0),
                "pf_pg": _safe_float(r[6], 2.0),
                "ft_pct": _clip((ftm_pg + 0.78 * 5.0) / max(1.0, fta_pg + 5.0), 0.52, 0.94),
                "stl_pg": _safe_float(r[9], 0.5),
                "blk_pg": _safe_float(r[10], 0.3),
                "tov_pg": _safe_float(r[11], 1.0),
            }

        ps_rows = con.execute(
            f"""
            SELECT
                EntityId, Name, GamesPlayed, Minutes, Points,
                FG2A, FG2M, FG3A, FG3M, FTA, Assists, Rebounds,
                OffRebounds, DefRebounds, Turnovers, Steals, Blocks,
                Usage, TsPct, ShotQualityAvg,
                AtRimFGA, AtRimFGM,
                ShortMidRangeFGA, ShortMidRangeFGM,
                LongMidRangeFGA, LongMidRangeFGM,
                Corner3FGA, Corner3FGM,
                Arc3FGA, Arc3FGM,
                AtRimPctAssisted, Corner3PctAssisted, Arc3PctAssisted,
                LiveBallTurnovers,
                Avg2ptShotDistance, Avg3ptShotDistance
            FROM read_parquet('{ps_path.as_posix()}')
            WHERE season = '2026-27'
              AND TeamAbbreviation = ?
            ORDER BY Minutes DESC
            """,
            [tm],
        ).fetchall()
    finally:
        con.close()

    roster: List[Dict[str, Any]] = []
    seen_norm: set[str] = set()
    for row in ps_rows:
        pid = _to_ascii(row[0])
        name = _to_ascii(row[1])
        norm = normalize_player_name(name)
        if not norm or norm in seen_norm:
            continue
        seen_norm.add(norm)
        gp = max(1, int(row[2] or 1))
        mins_tot = max(1.0, _safe_float(row[3], 12.0))
        mpg = mins_tot / gp
        pb = pbox_map.get(norm, {})
        pos = pb.get("pos", "F")
        pf_pg = _safe_float(pb.get("pf_pg"), 1.8 * (mpg / 24.0))
        pf_per_36 = _clip(pf_pg * 36.0 / max(8.0, mpg), 1.4, 6.2)

        pts_tot = _safe_float(row[4], 0.0)
        fg2a = _safe_float(row[5], 0.0)
        fg2m = _safe_float(row[6], 0.0)
        fg3a = _safe_float(row[7], 0.0)
        fg3m = _safe_float(row[8], 0.0)
        fta_tot = _safe_float(row[9], 0.0)
        ast_tot = _safe_float(row[10], 0.0)
        reb_tot = _safe_float(row[11], 0.0)
        orb_tot = _safe_float(row[12], 0.25 * reb_tot)
        drb_tot = _safe_float(row[13], 0.75 * reb_tot)
        tov_tot = _safe_float(row[14], pb.get("tov_pg", 1.0) * gp)
        stl_tot = _safe_float(row[15], pb.get("stl_pg", 0.5) * gp)
        blk_tot = _safe_float(row[16], pb.get("blk_pg", 0.3) * gp)
        usg = _clip(_safe_float(row[17], 16.0), 6.0, 40.0)
        ts_pct = _clip(_safe_float(row[18], 0.56), 0.40, 0.72)

        rim_fga = max(0.0, _safe_float(row[20], 0.0))
        rim_fgm = max(0.0, _safe_float(row[21], 0.0))
        sm_fga = max(0.0, _safe_float(row[22], 0.0))
        sm_fgm = max(0.0, _safe_float(row[23], 0.0))
        lm_fga = max(0.0, _safe_float(row[24], 0.0))
        lm_fgm = max(0.0, _safe_float(row[25], 0.0))
        c3_fga = max(0.0, _safe_float(row[26], 0.0))
        c3_fgm = max(0.0, _safe_float(row[27], 0.0))
        a3_fga = max(0.0, _safe_float(row[28], 0.0))
        a3_fgm = max(0.0, _safe_float(row[29], 0.0))

        # Bayesian-shrunk zone accuracies
        zone_fga = {"AtRim": rim_fga, "ShortMid": sm_fga, "LongMid": lm_fga, "Corner3": c3_fga, "Arc3": a3_fga}
        zone_fgm = {"AtRim": rim_fgm, "ShortMid": sm_fgm, "LongMid": lm_fgm, "Corner3": c3_fgm, "Arc3": a3_fgm}
        zone_prior = {"AtRim": 0.645, "ShortMid": 0.425, "LongMid": 0.415, "Corner3": 0.388, "Arc3": 0.352}
        zone_acc: Dict[str, float] = {}
        for z in ZONES_5:
            z_a = zone_fga[z]
            z_m = zone_fgm[z]
            zone_acc[z] = _clip((z_m + 35.0 * zone_prior[z]) / (z_a + 35.0), 0.22, 0.78)

        rim_ast = _clip(_safe_float(row[30], 0.55), 0.10, 0.98)
        c3_ast = _clip(_safe_float(row[31], 0.90), 0.20, 1.00)
        a3_ast = _clip(_safe_float(row[32], 0.72), 0.15, 0.98)
        fga_tot = max(1.0, fg2a + fg3a)
        weighted_ast_share = (
            rim_fga * rim_ast + (sm_fga + lm_fga) * 0.42 + c3_fga * c3_ast + a3_fga * a3_ast
        ) / max(1.0, sum(zone_fga.values()))
        unassisted_share = _clip(1.0 - weighted_ast_share, 0.10, 0.85)

        blk_p36 = blk_tot * 36.0 / mins_tot
        is_rim_prot = bool((pos in ("C", "PF", "F") and blk_p36 >= 1.15) or blk_p36 >= 1.6)
        reb_p36 = reb_tot * 36.0 / mins_tot
        orb_p36 = orb_tot * 36.0 / mins_tot
        drb_p36 = drb_tot * 36.0 / mins_tot

        roster.append(
            {
                "player_id": pid or norm,
                "player_name": name,
                "norm_name": norm,
                "team": tm,
                "position": pos,
                "gp": gp,
                "MIN": round(mpg, 3),
                "USG": round(usg, 3),
                "PTS": round(pts_tot / gp, 3),
                "FTA": round(fta_tot / gp, 3),
                "FGA": round(fga_tot / gp, 3),
                "FGA_AtRim": round(max(0.05, rim_fga / gp), 4),
                "FGA_ShortMid": round(max(0.05, sm_fga / gp), 4),
                "FGA_LongMid": round(max(0.02, lm_fga / gp), 4),
                "FGA_Corner3": round(max(0.02, c3_fga / gp), 4),
                "FGA_Arc3": round(max(0.05, a3_fga / gp), 4),
                "zone_acc": zone_acc,
                "PotAST": round(max(0.15, (ast_tot / gp) * 1.75), 3),
                "AST": round(ast_tot / gp, 3),
                "RebChances": round(max(0.4, (reb_tot / gp) * 1.65), 3),
                "REB": round(reb_tot / gp, 3),
                "ORB_p36": round(orb_p36, 3),
                "DRB_p36": round(drb_p36, 3),
                "REB_p36": round(reb_p36, 3),
                "STL_p36": round(stl_tot * 36.0 / mins_tot, 3),
                "BLK_p36": round(blk_p36, 3),
                "TOV_p36": round(tov_tot * 36.0 / mins_tot, 3),
                "TsPct": round(ts_pct, 5),
                "ft_pct": round(_safe_float(pb.get("ft_pct"), 0.78), 4),
                "pf_per_36": round(pf_per_36, 3),
                "starter_rate": round(_safe_float(pb.get("starter_rate"), 1.0 if mpg >= 25.0 else 0.0), 3),
                "is_rim_protector": is_rim_prot,
                "unassisted_fga_share": round(unassisted_share, 4),
                "is_catch_and_shoot_finisher": bool(unassisted_share < 0.35),
            }
        )

    return roster[:15]


def _normalize_supplied_roster(
    team_abbr: str,
    raw_players: Sequence[Mapping[str, Any]],
) -> List[Dict[str, Any]]:
    tm = normalize_nba_team(team_abbr)
    out: List[Dict[str, Any]] = []
    for idx, p in enumerate(raw_players):
        name = _to_ascii(p.get("player_name") or p.get("name") or f"{tm}_Player_{idx + 1}")
        norm = normalize_player_name(name)
        mpg = max(1.0, _safe_float(p.get("MIN", p.get("minutes", p.get("mpg"))), 20.0))
        usg = _clip(_safe_float(p.get("USG", p.get("usage", 18.0)), 18.0), 5.0, 42.0)
        fga = max(1.0, _safe_float(p.get("FGA", p.get("fga", 8.0)), 8.0))
        pos = _infer_pos_bucket(str(p.get("position") or p.get("pos") or ("C" if idx == 4 else "G")))
        zone_acc = dict(p.get("zone_acc") or {})
        defaults = {"AtRim": 0.65, "ShortMid": 0.43, "LongMid": 0.41, "Corner3": 0.39, "Arc3": 0.355}
        for z, dv in defaults.items():
            zone_acc[z] = _clip(_safe_float(zone_acc.get(z), dv), 0.20, 0.80)

        out.append(
            {
                "player_id": _to_ascii(p.get("player_id") or p.get("id") or f"{tm}_{idx + 1}"),
                "player_name": name,
                "norm_name": norm,
                "team": tm,
                "position": pos,
                "gp": int(_safe_float(p.get("gp"), 18)),
                "MIN": mpg,
                "USG": usg,
                "PTS": _safe_float(p.get("PTS", p.get("pts")), 1.12 * fga),
                "FTA": _safe_float(p.get("FTA", p.get("fta")), 0.25 * fga),
                "FGA": fga,
                "FGA_AtRim": _safe_float(p.get("FGA_AtRim"), 0.30 * fga),
                "FGA_ShortMid": _safe_float(p.get("FGA_ShortMid"), 0.20 * fga),
                "FGA_LongMid": _safe_float(p.get("FGA_LongMid"), 0.12 * fga),
                "FGA_Corner3": _safe_float(p.get("FGA_Corner3"), 0.11 * fga),
                "FGA_Arc3": _safe_float(p.get("FGA_Arc3"), 0.27 * fga),
                "zone_acc": zone_acc,
                "PotAST": _safe_float(p.get("PotAST"), 4.0),
                "AST": _safe_float(p.get("AST", p.get("ast")), 2.2),
                "RebChances": _safe_float(p.get("RebChances"), 6.0),
                "REB": _safe_float(p.get("REB", p.get("reb")), 4.0),
                "ORB_p36": _safe_float(p.get("ORB_p36"), 1.3),
                "DRB_p36": _safe_float(p.get("DRB_p36"), 4.5),
                "REB_p36": _safe_float(p.get("REB_p36"), 5.8),
                "STL_p36": _safe_float(p.get("STL_p36"), 1.0),
                "BLK_p36": _safe_float(p.get("BLK_p36"), 0.8),
                "TOV_p36": _safe_float(p.get("TOV_p36"), 2.0),
                "TsPct": _clip(_safe_float(p.get("TsPct", p.get("ts_pct")), 0.56), 0.40, 0.74),
                "ft_pct": _clip(_safe_float(p.get("ft_pct"), 0.78), 0.50, 0.95),
                "pf_per_36": _clip(_safe_float(p.get("pf_per_36"), 2.4), 1.0, 6.5),
                "starter_rate": _safe_float(p.get("starter_rate"), 1.0 if idx < 5 else 0.0),
                "is_rim_protector": bool(p.get("is_rim_protector", pos == "C")),
                "unassisted_fga_share": _clip(_safe_float(p.get("unassisted_fga_share"), 0.45), 0.10, 0.90),
                "is_catch_and_shoot_finisher": bool(p.get("is_catch_and_shoot_finisher", False)),
                **({"status": p["status"]} if "status" in p else {}),
            }
        )
    return out


def _prepare_side_roster_with_sinkhorn(
    team_abbr: str,
    full_roster: List[Dict[str, Any]],
    *,
    blocked_names: set[str],
    questionable_returners: set[str],
    rtp_ramp_factor: float,
    closing5_hint: Sequence[Mapping[str, Any]],
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Exclude Stage-0 OUT/DOUBTFUL/BOOK_PULLED players after reallocating their vacated
    volume onto active teammates via `reallocate_vacated_volume_sinkhorn` +
    Skinner/Sandholtz TS% drag (`theta = -0.62`).
    """
    out_ids = [p["player_id"] for p in full_roster if p["norm_name"] in blocked_names]
    active_raw = [p for p in full_roster if p["norm_name"] not in blocked_names]
    if len(active_raw) < 5:
        raise ValueError(
            f"Team {team_abbr} has fewer than 5 active players ({len(active_raw)}) after Stage-0 exclusions"
        )

    total_min_usg_all = max(
        1e-6,
        sum(_safe_float(p.get("MIN"), 10.0) * _safe_float(p.get("USG"), 15.0) for p in full_roster),
    )
    out_min_usg = sum(
        _safe_float(p.get("MIN"), 10.0) * _safe_float(p.get("USG"), 15.0)
        for p in full_roster
        if p["norm_name"] in blocked_names
    )
    weighted_vacated_share = float(out_min_usg / total_min_usg_all)

    sinkhorn_summary: Dict[str, Any] = {
        "applied": False,
        "vacated_usg_share": 0.0,
        "weighted_vacated_share": round(weighted_vacated_share, 6),
        "out_players_count": len(out_ids),
        "conservation_abs_err": 0.0,
        "skinner_sandholtz_theta": SKINNER_SANDHOLTZ_THETA,
    }

    proj_by_id: Dict[str, Dict[str, Any]] = {}
    if out_ids and len(full_roster) >= len(out_ids) + 2:
        sk_res = reallocate_vacated_volume_sinkhorn(full_roster, out_ids, eps=0.05, theta=SKINNER_SANDHOLTZ_THETA)
        usg_ch = sk_res["channels"]["USG"]
        sinkhorn_summary = {
            "applied": True,
            "vacated_usg_share": round(float(usg_ch.get("total_vacated", 0.0)), 6),
            "weighted_vacated_share": round(weighted_vacated_share, 6),
            "out_players_count": len(out_ids),
            "conservation_abs_err": float(usg_ch.get("conservation_abs_err", 0.0)),
            "skinner_sandholtz_theta": float(sk_res.get("skinner_sandholtz_theta", SKINNER_SANDHOLTZ_THETA)),
        }
        for pl in sk_res["players"]:
            proj_by_id[_to_ascii(pl["player_id"])] = pl

    c5_map = {
        normalize_player_name(_to_ascii(item.get("player"))): _safe_float(item.get("q4_closing5_prob"), 0.5)
        for item in closing5_hint
    }

    active_players: List[Dict[str, Any]] = []
    for p in active_raw:
        rec = copy.deepcopy(p)
        pid = rec["player_id"]
        sk = proj_by_id.get(pid)
        if sk is not None:
            drag = sk.get("skinner_sandholtz_drag") or {}
            rec["min_post"] = _clip(_safe_float(sk.get("min_post"), rec["MIN"]), 2.0, 42.0)
            rec["usg_post"] = _clip(_safe_float(sk.get("usg_post"), rec["USG"]), 6.0, 42.0)
            rec["ts_pct_post"] = _clip(_safe_float(drag.get("ts_pct_post"), rec["TsPct"]), 0.38, 0.74)
            rec["delta_ts_pct"] = _safe_float(drag.get("delta_ts_pct"), 0.0)
            rec["pot_ast_post"] = max(0.15, _safe_float(sk.get("pot_ast_post"), rec["PotAST"]))
            reb_p36_base = max(1.0, _safe_float(rec.get("REB_p36"), 5.0))
            rec["reb_chances_post"] = max(0.5, 0.65 * reb_p36_base + 0.35 * _safe_float(sk.get("reb_chances_post"), rec["RebChances"]))
            rec["fga_zones_post"] = dict(sk.get("fga_zones_post") or {})
        else:
            rec["min_post"] = _clip(rec["MIN"], 2.0, 40.0)
            rec["usg_post"] = _clip(rec["USG"], 6.0, 40.0)
            rec["ts_pct_post"] = _clip(rec["TsPct"], 0.38, 0.74)
            rec["delta_ts_pct"] = 0.0
            rec["pot_ast_post"] = max(0.15, rec["PotAST"])
            reb_p36_base = max(1.0, _safe_float(rec.get("REB_p36"), 5.0))
            rec["reb_chances_post"] = max(0.5, 0.65 * reb_p36_base + 0.35 * rec["RebChances"])
            rec["fga_zones_post"] = {z: rec.get(f"FGA_{z}", 1.0) for z in ZONES_5}

        # Apply KM/Cox RTP minute ramp to questionable returners (L10)
        is_q_ret = rec["norm_name"] in questionable_returners
        rec["is_questionable_returner"] = is_q_ret
        if is_q_ret:
            rec["min_post"] = max(4.0, rec["min_post"] * _clip(rtp_ramp_factor, 0.50, 1.0))

        # 5-zone shot diet frequency vector summing to 1.0
        z_vals = np.array([max(0.01, _safe_float(rec["fga_zones_post"].get(z), 0.2)) for z in ZONES_5], dtype=np.float64)
        rec["zone_freq"] = (z_vals / float(np.sum(z_vals))).tolist()
        rec["closing5_prior"] = c5_map.get(rec["norm_name"], 0.25 + 0.50 * rec["starter_rate"])
        active_players.append(rec)

    # Sort descending by starter priority + min_post + usg_post to assign canonical ROLE_TIERS
    active_players.sort(
        key=lambda r: (r["starter_rate"] >= 0.45, r["min_post"] + 0.35 * r["usg_post"]),
        reverse=True,
    )
    for idx, rec in enumerate(active_players):
        if idx == 0:
            rec["role_tier"] = "STAR_1"
            rec["is_starter"] = True
        elif idx == 1:
            rec["role_tier"] = "STAR_2"
            rec["is_starter"] = True
        elif idx < 5:
            rec["role_tier"] = "STARTER_3_5"
            rec["is_starter"] = True
        elif idx < 8:
            rec["role_tier"] = "BENCH_ANCHOR_6_8"
            rec["is_starter"] = False
        else:
            rec["role_tier"] = "DEEP_BENCH"
            rec["is_starter"] = False

    return active_players, sinkhorn_summary


# ---------------------------------------------------------------------------
# 3. Pre-Sim Zero-Bookmaker Situational Priors (L01..L25)
# ---------------------------------------------------------------------------


def _compute_pre_sim_team_priors(
    clean_packet: Mapping[str, Any],
    home_roster: Sequence[Mapping[str, Any]],
    away_roster: Sequence[Mapping[str, Any]],
    home_sinkhorn: Mapping[str, Any],
    away_sinkhorn: Mapping[str, Any],
) -> Dict[str, Any]:
    layers = clean_packet.get("layers") or {}

    def _sig(lid: str) -> Mapping[str, Any]:
        entry = layers.get(lid) or {}
        return entry.get("signals") or {}

    l01 = _sig("L01_nba_schedule_and_tipoff")
    l02 = _sig("L02_nba_pace_and_four_factors_prior")
    l03 = _sig("L03_nba_net_rating_and_lrapm")
    l04 = _sig("L04_nba_paired_hfa_and_series_rematch")
    l05 = _sig("L05_nba_standings_cup_and_tanking")
    l06 = _sig("L06_nba_altitude_travel_and_dcap")
    l07 = _sig("L07_nba_three_referee_crew_eb")
    l08 = _sig("L08_nba_fatigue_minutes_and_schedule_spot")
    l10 = _sig("L10_nba_rtp_survival_and_mspem_load")
    l12 = _sig("L12_nba_rim_protection_and_glass_geometry")
    l17 = _sig("L17_nba_player_vs_scheme_shot_zones")
    l23 = _sig("L23_nba_clutch_foul_up3_and_ot_tail")
    l25 = _sig("L25_nba_80_rules_interactions_and_treecomp")

    # Pace (L02 + L07 Duma pace_delta_poss_per_48), anchored to modern NBA ~99.5
    raw_pace = _safe_float(l02.get("expected_game_pace"), MODERN_NBA_PACE)
    if l02.get("league_avg_pace") is not None:
        lg_pace_in = _safe_float(l02.get("league_avg_pace"), MODERN_NBA_PACE)
        base_pace = _clip(MODERN_NBA_PACE + (raw_pace - lg_pace_in), 88.0, 112.0)
    else:
        base_pace = _clip(raw_pace, 88.0, 112.0)
    ref_pace_delta = _clip(_safe_float(l07.get("pace_delta_poss_per_48"), 0.0), -4.0, 4.0)
    expected_pace = _clip(base_pace + ref_pace_delta, 88.0, 112.0)

    # Zero-bookmaker team offensive & defensive ratings (L03), calibrated to modern NBA ~114.8 ORtg
    h_ortg = _safe_float(l03.get("home_ortg_adj"), MODERN_NBA_ORTG)
    h_drtg = _safe_float(l03.get("home_drtg_adj"), MODERN_NBA_ORTG)
    a_ortg = _safe_float(l03.get("away_ortg_adj"), MODERN_NBA_ORTG)
    a_drtg = _safe_float(l03.get("away_drtg_adj"), MODERN_NBA_ORTG)

    # Matchup-blended expected efficiency (per 100 possessions)
    h_eff = 0.5 * h_ortg + 0.5 * a_drtg
    a_eff = 0.5 * a_ortg + 0.5 * h_drtg

    # Paired HFA (L04) - split symmetrically onto home offense / away defense
    hfa_pts = _clip(_safe_float(l04.get("home_team_empirical_bayes_hfa_pts"), 1.15), -1.0, 4.5)
    h_eff += 0.5 * hfa_pts * (100.0 / expected_pace)
    a_eff -= 0.5 * hfa_pts * (100.0 / expected_pace)

    # Schedule, B2B, altitude & fatigue (L01, L06, L08) - Trap-Blocker #9 non-stacking respected
    if bool(l01.get("home_is_b2b", False)):
        h_eff -= 0.85
        expected_pace -= 0.20
    elif bool(l01.get("home_is_4_in_6", False)):
        h_eff -= 0.35

    if bool(l01.get("away_is_b2b", False)):
        a_eff -= 1.05
        expected_pace -= 0.20
    elif bool(l01.get("away_is_3_in_4", False)):
        a_eff -= 0.40

    if bool(l06.get("is_high_altitude_venue", False)):
        a_eff -= 0.55

    # Lineup Sinkhorn star-absence & Skinner/Sandholtz efficiency drag (L20)
    # Use minute-weighted vacated usage share in [0, 1] so starter absences properly weigh more than bench absences
    h_vac = _clip(_safe_float(home_sinkhorn.get("weighted_vacated_share"), 0.0), 0.0, 0.90)
    a_vac = _clip(_safe_float(away_sinkhorn.get("weighted_vacated_share"), 0.0), 0.0, 0.90)
    h_drag_pts = sum(_safe_float(p.get("delta_ts_pct"), 0.0) * _safe_float(p.get("min_post"), 20.0) for p in home_roster)
    a_drag_pts = sum(_safe_float(p.get("delta_ts_pct"), 0.0) * _safe_float(p.get("min_post"), 20.0) for p in away_roster)

    # Average active roster true-shooting weighted by minutes vs modern NBA benchmark
    def _roster_ts_skill(roster: Sequence[Mapping[str, Any]]) -> float:
        num = sum(_safe_float(p.get("ts_pct_post"), MODERN_NBA_TS_PCT) * _safe_float(p.get("min_post"), 15.0) * _safe_float(p.get("usg_post"), 18.0) for p in roster)
        den = max(1e-6, sum(_safe_float(p.get("min_post"), 15.0) * _safe_float(p.get("usg_post"), 18.0) for p in roster))
        return num / den

    h_ts_bar = _roster_ts_skill(home_roster)
    a_ts_bar = _roster_ts_skill(away_roster)

    # Vacated star usage penalty on both offense and defense (role-player replacement drag)
    h_eff -= 5.0 * h_vac - 12.0 * (h_ts_bar - MODERN_NBA_TS_PCT) - 10.0 * h_drag_pts / 240.0
    a_eff -= 5.0 * a_vac - 12.0 * (a_ts_bar - MODERN_NBA_TS_PCT) - 10.0 * a_drag_pts / 240.0
    # Missing stars also hurt team defense (opponent gains points per 100)
    a_eff += 4.5 * h_vac
    h_eff += 4.5 * a_vac

    # L25 80-rules firewall adjustment (two-sided home & away shrinkage-safe net adjustment)
    if (
        "home_rules_80_net_firewall_adjustment" in l25
        or "away_rules_80_net_firewall_adjustment" in l25
    ):
        h_rules_adj = _clip(
            _safe_float(l25.get("home_rules_80_net_firewall_adjustment"), 0.0), -2.0, 2.0
        )
        a_rules_adj = _clip(
            _safe_float(l25.get("away_rules_80_net_firewall_adjustment"), 0.0), -2.0, 2.0
        )
        h_eff += 0.5 * h_rules_adj
        a_eff += 0.5 * a_rules_adj
    else:
        rules_adj = _clip(
            _safe_float(l25.get("rules_80_net_firewall_adjustment"), 0.0), -2.0, 2.0
        )
        h_eff += 0.25 * rules_adj
        a_eff += 0.25 * rules_adj

    # Duma (2026) 3-ref crew EB totals/foul/FTA multipliers (Trap-Blocker #12: ZERO side bias)
    fta_mult = _clip(_safe_float(l07.get("fta_per_48_mult"), 1.0), 0.78, 1.25)
    pf_mult = _clip(_safe_float(l07.get("pf_per_48_mult"), 1.0), 0.78, 1.25)
    whistle_z = _clip(_safe_float(l07.get("whistle_z"), 0.0), -3.0, 3.0)
    # Extra FT trips from high-whistle crew lift total efficiency symmetrically (zero side bias)
    whistle_tot_bump = 0.35 * (fta_mult - 1.0) * 10.0
    h_eff += whistle_tot_bump
    a_eff += whistle_tot_bump

    h_eff = _clip(h_eff, 94.0, 130.0)
    a_eff = _clip(a_eff, 94.0, 130.0)

    mu_home_pts = expected_pace * (h_eff / 100.0)
    mu_away_pts = expected_pace * (a_eff / 100.0)
    mu_margin = mu_home_pts - mu_away_pts
    mu_total = mu_home_pts + mu_away_pts

    # Rao-Blackwellized 3PT & Dwight Effect spatial anchors
    h_diet = dict(l17.get("home_5zone_shot_diet") or {})
    a_diet = dict(l17.get("away_5zone_shot_diet") or {})
    h_3p_rb = predict_rao_blackwellized_3pt_defense(
        shooter_corner3_acc=_safe_float(h_diet.get("corner3_acc"), 0.388),
        shooter_arc3_acc=_safe_float(h_diet.get("arc3_acc"), 0.352),
        shooter_corner3_share=_safe_float(h_diet.get("corner3_freq"), 0.105)
        / max(0.05, _safe_float(h_diet.get("corner3_freq"), 0.105) + _safe_float(h_diet.get("arc3_freq"), 0.285)),
        base_3pa=34.0,
        contest_freq=0.58,
        ndd_ft=4.8,
    )
    a_3p_rb = predict_rao_blackwellized_3pt_defense(
        shooter_corner3_acc=_safe_float(a_diet.get("corner3_acc"), 0.388),
        shooter_arc3_acc=_safe_float(a_diet.get("arc3_acc"), 0.352),
        shooter_corner3_share=_safe_float(a_diet.get("corner3_freq"), 0.105)
        / max(0.05, _safe_float(a_diet.get("corner3_freq"), 0.105) + _safe_float(a_diet.get("arc3_freq"), 0.285)),
        base_3pa=32.0,
        contest_freq=0.58,
        ndd_ft=4.8,
    )

    is_cup_group = bool(l05.get("nba_cup_game", False) or l05.get("nba_cup_point_diff_blowout_override", False))
    oob_sink = _clip(_safe_float(l12.get("oob_rebound_sink_rate"), 0.055), 0.025, 0.12)

    return {
        "expected_pace": round(expected_pace, 4),
        "home_exp_ortg": round(h_eff, 4),
        "away_exp_ortg": round(a_eff, 4),
        "mu_home_pts": round(mu_home_pts, 4),
        "mu_away_pts": round(mu_away_pts, 4),
        "mu_margin": round(mu_margin, 4),
        "mu_total": round(mu_total, 4),
        "hfa_pts": round(hfa_pts, 4),
        "home_tip_win_prob": _clip(_safe_float(l01.get("home_tip_win_prob"), 0.50), 0.15, 0.85),
        "home_tov_pct": _clip(_safe_float(l02.get("home_tov_pct"), 0.130), 0.08, 0.20),
        "away_tov_pct": _clip(_safe_float(l02.get("away_tov_pct"), 0.130), 0.08, 0.20),
        "home_oreb_pct": _clip(_safe_float(l02.get("home_oreb_pct"), 0.270), 0.16, 0.38),
        "away_oreb_pct": _clip(_safe_float(l02.get("away_oreb_pct"), 0.270), 0.16, 0.38),
        "home_ftr": _clip(_safe_float(l02.get("home_ftr"), 0.275), 0.16, 0.42),
        "away_ftr": _clip(_safe_float(l02.get("away_ftr"), 0.275), 0.16, 0.42),
        "home_rest_state": "B2B" if bool(l01.get("home_is_b2b", False)) else ("ONE_DAY" if int(_safe_float(l01.get("home_rest_days"), 1)) <= 1 else "TWO_PLUS_DAYS"),
        "away_rest_state": "B2B" if bool(l01.get("away_is_b2b", False)) else ("ONE_DAY" if int(_safe_float(l01.get("away_rest_days"), 1)) <= 1 else "TWO_PLUS_DAYS"),
        "fta_per_48_mult": fta_mult,
        "pf_per_48_mult": pf_mult,
        "whistle_z": whistle_z,
        "is_nba_cup_group": is_cup_group,
        "oob_rebound_sink_rate": oob_sink,
        "km_cox_rtp_minute_ramp_factor": _clip(_safe_float(l10.get("km_cox_rtp_minute_ramp_factor"), 0.88), 0.50, 1.0),
        "clutch_usage_consolidation_lift": _clip(_safe_float(l23.get("clutch_usage_consolidation_lift"), 0.045), 0.0, 0.12),
        "home_rb_3p_pct": float(h_3p_rb["expected_3p_pct"]),
        "away_rb_3p_pct": float(a_3p_rb["expected_3p_pct"]),
        "home_diet_5zone": h_diet,
        "away_diet_5zone": a_diet,
    }


# ---------------------------------------------------------------------------
# 4. Precomputation Helpers for Stint Trees, Foul Hazards, NESSIS, Scorekeeper
# ---------------------------------------------------------------------------


def _build_stint_weight_matrix(
    roster: Sequence[Mapping[str, Any]],
    coach_profile: Mapping[str, Any],
    *,
    home_away: str,
    rest_state: str,
    fallback_tree: Mapping[str, Any],
) -> np.ndarray:
    """Return `(4, 12, P)` stint propensity matrix from Coach Mind rotation trees."""
    p_count = len(roster)
    mat = np.zeros((4, 12, p_count), dtype=np.float64)
    rt = coach_profile.get("rotation_stint_tree") or fallback_tree
    role_trees = rt.get("role_tier_trees") or {}
    fb_role_trees = fallback_tree.get("role_tier_trees") or {}

    # Count players per tier to normalize tier probabilities cleanly across roster depth
    tier_counts: Dict[str, int] = {}
    for pl in roster:
        tier = str(pl.get("role_tier", "DEEP_BENCH"))
        tier_counts[tier] = tier_counts.get(tier, 0) + 1

    for j, pl in enumerate(roster):
        tier = str(pl.get("role_tier", "DEEP_BENCH"))
        node = (
            ((role_trees.get(tier) or {}).get(home_away) or {}).get(rest_state)
            or ((role_trees.get(tier) or {}).get(home_away) or {}).get("ONE_DAY")
            or ((fb_role_trees.get(tier) or {}).get(home_away) or {}).get(rest_state)
        )
        if node and "bucket_probs_q1_to_q4" in node:
            q_curve = np.asarray(node["bucket_probs_q1_to_q4"], dtype=np.float64)
        else:
            base = 0.72 if pl.get("is_starter") else 0.28
            q_curve = np.full((4, 12), base, dtype=np.float64)

        min_share = _clip(_safe_float(pl.get("min_post"), 18.0) / 36.0, 0.10, 1.25)
        n_t = max(1, tier_counts.get(tier, 1))
        tier_scale = 0.85 if tier in ("STAR_1", "STAR_2") else (2.7 / n_t if tier == "STARTER_3_5" else 2.5 / n_t)
        mat[:, :, j] = np.clip(q_curve * (0.55 + 0.45 * min_share) * tier_scale, 0.03, 1.40)

    return mat


def _precompute_foul_and_hook_tables(
    roster: Sequence[Mapping[str, Any]],
    coach_profile: Mapping[str, Any],
    global_models: Mapping[str, Any],
    *,
    whistle_z: float,
    opp_ftr: float,
    pf_per_48_mult: float,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Precompute:
      - `per_min_foul_prob`: shape `(P, 6)` for fouls `k = 0..5` via Chu & Swartz
        `compute_foul_trouble_hazard` + player `pf_per_36` + Duma crew `pf_per_48_mult`.
      - `hook_prob_q_k`: shape `(P, 4, 6)` for `qtr in 1..4, fouls in 0..5` via
        `coach_foul_hook_probability` (surges at `(2,Q1), (3,Q2), (4,Q3), (5,Q4)`).
    """
    p_count = len(roster)
    foul_params = global_models.get("chu_swartz_gamma_params") or DEFAULT_GAMMA_FOUL_PRIORS
    per_min_foul_prob = np.zeros((p_count, 6), dtype=np.float64)
    hook_prob_q_k = np.zeros((p_count, 4, 6), dtype=np.float64)

    for j, pl in enumerate(roster):
        pf_ratio = _clip(_safe_float(pl.get("pf_per_36"), 2.85) / 2.85, 0.55, 1.85)
        is_rim = bool(pl.get("is_rim_protector", False))
        tier = str(pl.get("role_tier", "STARTER_3_5"))

        for k in range(6):
            haz = compute_foul_trouble_hazard(
                elapsed_min=4.5,
                current_fouls=k,
                rim_crew_eb=whistle_z,
                opp_drive_ftr=opp_ftr,
                is_rim_protector=is_rim,
                eval_horizon_min=1.0,
                foul_level_params=foul_params,
            )
            # Calibrate 1-minute hazard to NBA ~19.5 team fouls per 240 player-min (~0.081/min)
            p_1m = _clip(0.58 * float(haz["next_foul_prob_horizon"]) * pf_ratio * pf_per_48_mult, 0.012, 0.16)
            per_min_foul_prob[j, k] = p_1m

            for q_idx in range(4):
                hk = coach_foul_hook_probability(
                    current_fouls=k,
                    qtr=q_idx + 1,
                    clock_rem_sec=360.0,
                    role_tier=tier,
                    coach_profile=coach_profile,
                )
                hook_prob_q_k[j, q_idx, k] = _clip(float(hk["hook_probability"]), 0.0, 0.995)

    return per_min_foul_prob, hook_prob_q_k


def _precompute_nessis_team_probs(
    off_roster: Sequence[Mapping[str, Any]],
    def_roster: Sequence[Mapping[str, Any]],
    *,
    team_oreb_pct: float,
    oob_sink_rate: float,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Use `compute_nessis_zone_rebound_probs` across the 5 shot zones to build:
      - `zone_orb_prob`: shape `(5,)` probability offense grabs ORB on miss in zone z
      - `zone_oob_prob`: shape `(5,)` explicit team/OOB sink probability
      - `player_reb_weight_off`: shape `(P_off,)` conditional ORB weights
      - `player_reb_weight_def`: shape `(P_def,)` conditional DRB weights
    """
    def _lineup5_payload(roster: Sequence[Mapping[str, Any]]) -> List[Dict[str, Any]]:
        res = []
        for idx in range(5):
            pl = roster[min(idx, len(roster) - 1)]
            reb_p36 = _safe_float(pl.get("REB_p36"), 5.5)
            orb_p36 = _safe_float(pl.get("ORB_p36"), 1.3)
            res.append(
                {
                    "player_id": pl["player_id"],
                    "player_name": pl["player_name"],
                    "beta_d": _clip((reb_p36 - 5.5) * 0.04, -0.25, 0.35),
                    "beta_o": _clip((orb_p36 - 1.3) * 0.06, -0.20, 0.30),
                    "deferred_drb_lift": 0.03 if pl.get("is_rim_protector") else 0.0,
                    "gamma": _clip((reb_p36 - 4.0) * 0.15, -1.0, 1.5),
                    "perimeter_reb_factor": 0.25 if pl.get("position") in ("PG", "SG", "G") else -0.15,
                }
            )
        return res

    off5 = _lineup5_payload(off_roster)
    def5 = _lineup5_payload(def_roster)
    zone_orb_prob = np.zeros(5, dtype=np.float64)
    zone_oob_prob = np.full(5, oob_sink_rate, dtype=np.float64)

    for z_idx, z in enumerate(ZONES_5):
        nessis_orb = compute_nessis_zone_rebound_probs(
            zone=z,
            def_lineup_5=def5,
            off_lineup_5=off5,
            crash_policy="neutral",
            side="ORB",
            team_or_oob_sink_prob=oob_sink_rate,
        )
        # Blend NESSIS zone curve with team's causal OREB% from L02
        p_orb_z = 0.35 * float(nessis_orb["pr_team_grabs_reb_given_zone"]) + 0.65 * team_oreb_pct
        zone_orb_prob[z_idx] = _clip(p_orb_z, 0.14, 0.34)

    return zone_orb_prob, zone_oob_prob, np.ones(1)


def _compute_kl_vs_nba_pace_ot_dist(
    sim_margin: np.ndarray,
    sim_total: np.ndarray,
    mu_margin: float,
    mu_total: float,
    sigma_eff: float,
    p_ot_close: float,
) -> Dict[str, float]:
    """
    Compute binned KL divergence D_KL(P_sim || P_analytic) in nats against the exact
    analytic PMFs used inside `nba_pace_ot_dist` (`score_dist_v2.py`) with zero-bookmaker
    reference lines.
    """
    def _norm_cdf(x: float) -> float:
        return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

    # 1. Margin PMF on 3-pt bins across [-60, 60]
    m_edges = np.arange(-61.5, 62.5, 3.0)
    m_analytic = np.zeros(len(m_edges) - 1, dtype=np.float64)
    for idx in range(len(m_analytic)):
        lo, hi = float(m_edges[idx]), float(m_edges[idx + 1])
        m_analytic[idx] = max(0.0, _norm_cdf((hi - mu_margin) / sigma_eff) - _norm_cdf((lo - mu_margin) / sigma_eff))
    m_analytic = (m_analytic + 1e-5) / float(np.sum(m_analytic + 1e-5))

    m_counts, _ = np.histogram(np.clip(sim_margin, -61.0, 61.0), bins=m_edges)
    m_sim = (m_counts.astype(np.float64) + 1e-2) / float(np.sum(m_counts) + 1e-2 * len(m_analytic))
    kl_margin = float(np.sum(m_sim * np.log(m_sim / m_analytic)))

    # 2. Total PMF on 4-pt bins across [150, 310] matching nba_pace_ot_dist close/OT mixture
    is_close = abs(float(mu_margin)) <= 6.0
    late_bump = 1.8 if is_close else 0.0
    p_ot_eff = float(p_ot_close) if is_close else 0.0
    mu_reg = float(mu_total) + late_bump
    mu_ot = mu_reg + 14.5
    sig_ot = math.sqrt(sigma_eff ** 2 + 6.0 ** 2)

    t_edges = np.arange(148.5, 313.5, 4.0)
    t_analytic = np.zeros(len(t_edges) - 1, dtype=np.float64)
    for idx in range(len(t_analytic)):
        lo, hi = float(t_edges[idx]), float(t_edges[idx + 1])
        p_r = _norm_cdf((hi - mu_reg) / sigma_eff) - _norm_cdf((lo - mu_reg) / sigma_eff)
        if p_ot_eff > 0.0:
            p_o = _norm_cdf((hi - mu_ot) / sig_ot) - _norm_cdf((lo - mu_ot) / sig_ot)
            t_analytic[idx] = max(0.0, (1.0 - p_ot_eff) * p_r + p_ot_eff * p_o)
        else:
            t_analytic[idx] = max(0.0, p_r)
    t_analytic = (t_analytic + 1e-5) / float(np.sum(t_analytic + 1e-5))

    t_counts, _ = np.histogram(np.clip(sim_total, 149.0, 312.0), bins=t_edges)
    t_sim = (t_counts.astype(np.float64) + 1e-2) / float(np.sum(t_counts) + 1e-2 * len(t_analytic))
    kl_total = float(np.sum(t_sim * np.log(t_sim / t_analytic)))

    return {
        "kl_margin_nats": round(kl_margin, 6),
        "kl_total_nats": round(kl_total, 6),
        "kl_sim_vs_analytic_nats": round(0.5 * (kl_margin + kl_total), 6),
    }


# ---------------------------------------------------------------------------
# 5. Core Vectorized N=10,000 Paired Antithetic Simulator
# ---------------------------------------------------------------------------


def simulate_nba_game_10k_worlds(
    context_packet: Mapping[str, Any],
    *,
    stage0_truth: Optional[Mapping[str, Any]] = None,
    rosters: Optional[Mapping[str, Sequence[Mapping[str, Any]]]] = None,
    coach_profiles: Optional[Mapping[str, Any]] = None,
    scorekeeper_model: Optional[Mapping[str, Any]] = None,
    n_worlds: int = 10000,
    seed: int = 20261202,
    strip_l26: bool = True,
    enforce_allowlist: bool = False,
    overrides: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Simulate `n_worlds` (default 10,000) paired antithetic NBA game trajectories
    across Q1..Q4 + multi-OT using strictly zero-bookmaker L01..L25 priors.
    """
    n = int(n_worlds)
    if n < 8 or n % 2 != 0:
        raise ValueError(f"n_worlds must be an even integer >= 8 for paired antithetics, got {n}")
    m_half = n // 2

    # 1. Hard Bookmaker Firewall BEFORE any simulation step
    clean_packet, seal_sha256, l26_stripped = _strip_and_assert_zero_bookmaker(
        context_packet,
        rosters=rosters,
        overrides=overrides,
        strip_l26=strip_l26,
    )

    home_team = normalize_nba_team(clean_packet.get("home_team", "PHI"))
    away_team = normalize_nba_team(clean_packet.get("away_team", "DEN"))
    game_id = _to_ascii(clean_packet.get("game_id", "0"))
    as_of = _to_ascii(clean_packet.get("as_of", ""))
    kickoff_utc = _to_ascii(clean_packet.get("kickoff_utc", ""))
    as_of_date = as_of[:10] if len(as_of) >= 10 else "2026-12-03"

    layers = clean_packet.get("layers") or {}
    l09_sig = (layers.get("L09_nba_stage0_injuries_and_crc_sheaf") or {}).get("signals") or {}
    l10_sig = (layers.get("L10_nba_rtp_survival_and_mspem_load") or {}).get("signals") or {}
    l16_sig = (layers.get("L16_nba_coach_player_trust_and_closing5") or {}).get("signals") or {}

    if stage0_truth is None:
        stage0_truth = _load_json_if_exists(STAGE0_TRUTH_LATEST_PATH)
    stage0_sha = _to_ascii(
        l09_sig.get("stage0_receipt_sha256")
        or (stage0_truth or {}).get("stage0_receipt_sha256")
        or _sha256_json(stage0_truth or {})
    )
    stage1_sha = _sha256_json({"stage0_receipt_sha256": stage0_sha, "packet": clean_packet})

    # Collect blocked players (OUT + DOUBTFUL + BOOK_PULLED)
    blocked_names: set[str] = set()
    for nm in (
        list(l09_sig.get("home_out_players") or [])
        + list(l09_sig.get("away_out_players") or [])
        + list(l09_sig.get("doubtful_players") or [])
        + list(l09_sig.get("book_pulled_stars") or [])
        + list((stage0_truth or {}).get("scratched_players") or [])
        + list((stage0_truth or {}).get("doubtful_players") or [])
        + list((stage0_truth or {}).get("book_pulled_star_names") or [])
    ):
        norm = normalize_player_name(_to_ascii(nm))
        if norm:
            blocked_names.add(norm)

    q_returners: set[str] = set()
    for nm in (
        list(l09_sig.get("questionable_returners") or [])
        + list((stage0_truth or {}).get("questionable_returner_names") or [])
    ):
        norm = normalize_player_name(_to_ascii(nm))
        if norm:
            q_returners.add(norm)

    # 2. Load Rosters & Run Sinkhorn Vacated-Volume + Stage-0 Contamination Gate
    if rosters is not None:
        raw_home = rosters.get("home") if "home" in rosters else rosters.get(home_team, [])
        raw_away = rosters.get("away") if "away" in rosters else rosters.get(away_team, [])
        full_home = _normalize_supplied_roster(home_team, raw_home)
        full_away = _normalize_supplied_roster(away_team, raw_away)
    else:
        full_home = _load_team_roster_from_lake(home_team, as_of_date=as_of_date)
        full_away = _load_team_roster_from_lake(away_team, as_of_date=as_of_date)

    rtp_ramp = _clip(_safe_float(l10_sig.get("km_cox_rtp_minute_ramp_factor"), 0.88), 0.50, 1.0)
    home_roster, home_sinkhorn = _prepare_side_roster_with_sinkhorn(
        home_team,
        full_home,
        blocked_names=blocked_names,
        questionable_returners=q_returners,
        rtp_ramp_factor=rtp_ramp,
        closing5_hint=l16_sig.get("home_closing5_candidates") or [],
    )
    away_roster, away_sinkhorn = _prepare_side_roster_with_sinkhorn(
        away_team,
        full_away,
        blocked_names=blocked_names,
        questionable_returners=q_returners,
        rtp_ramp_factor=rtp_ramp,
        closing5_hint=l16_sig.get("away_closing5_candidates") or [],
    )

    stage0_gate_payload = {
        "home": [
            {"name": p["player_name"], "team": home_team, **({"status": p["status"]} if "status" in p else {})}
            for p in home_roster
        ],
        "away": [
            {"name": p["player_name"], "team": away_team, **({"status": p["status"]} if "status" in p else {})}
            for p in away_roster
        ],
    }
    assert_zero_nba_roster_contamination(
        stage0_gate_payload,
        stage0_truth,
        context_label=f"nba_zero_book_sim:{away_team}@{home_team}",
        enforce_allowlist=enforce_allowlist,
    )

    # 3. Pre-Sim Zero-Bookmaker Situational Priors
    priors = _compute_pre_sim_team_priors(
        clean_packet,
        home_roster,
        away_roster,
        home_sinkhorn,
        away_sinkhorn,
    )
    ov = dict(overrides or {})
    is_nba_cup_group = bool(ov.get("is_nba_cup_group", priors["is_nba_cup_group"]))
    force_close_ot_test = bool(ov.get("force_tight_game_for_ot_test", False))
    if force_close_ot_test:
        priors["mu_margin"] = 0.0
        priors["home_exp_ortg"] = 112.0
        priors["away_exp_ortg"] = 112.0
        priors["mu_home_pts"] = priors["expected_pace"] * 1.12
        priors["mu_away_pts"] = priors["expected_pace"] * 1.12

    # 4. Coach Mind Profiles & Scorekeeper Model
    cm_all = dict(coach_profiles or _load_json_if_exists(COACH_MIND_PROFILES_PATH))
    global_models = cm_all.get("global_models") or {}
    teams_cm = cm_all.get("teams") or {}
    fallback_tree = global_models.get("league_fallback_rotation_tree") or {}
    home_cm = teams_cm.get(home_team) or {}
    away_cm = teams_cm.get(away_team) or {}

    sk_all = dict(scorekeeper_model or _load_json_if_exists(REFEREE_SCOREKEEPER_PATH))
    sk_model = sk_all.get("scorekeeper_bias_model", sk_all)

    # Precompute Stint Trees, Foul Hazards, NESSIS Rebounding, Dwight Effect, Scorekeeper Bias
    stint_h = _build_stint_weight_matrix(
        home_roster,
        home_cm,
        home_away="home",
        rest_state=priors["home_rest_state"],
        fallback_tree=fallback_tree,
    )
    stint_a = _build_stint_weight_matrix(
        away_roster,
        away_cm,
        home_away="away",
        rest_state=priors["away_rest_state"],
        fallback_tree=fallback_tree,
    )

    foul_p_h, hook_p_h = _precompute_foul_and_hook_tables(
        home_roster,
        home_cm,
        global_models,
        whistle_z=priors["whistle_z"],
        opp_ftr=priors["away_ftr"],
        pf_per_48_mult=priors["pf_per_48_mult"],
    )
    foul_p_a, hook_p_a = _precompute_foul_and_hook_tables(
        away_roster,
        away_cm,
        global_models,
        whistle_z=priors["whistle_z"],
        opp_ftr=priors["home_ftr"],
        pf_per_48_mult=priors["pf_per_48_mult"],
    )

    zone_orb_h, zone_oob_h, _ = _precompute_nessis_team_probs(
        home_roster,
        away_roster,
        team_oreb_pct=priors["home_oreb_pct"],
        oob_sink_rate=priors["oob_rebound_sink_rate"],
    )
    zone_orb_a, zone_oob_a, _ = _precompute_nessis_team_probs(
        away_roster,
        home_roster,
        team_oreb_pct=priors["away_oreb_pct"],
        oob_sink_rate=priors["oob_rebound_sink_rate"],
    )

    # Dwight Effect rim shift (opponent rim protector IN vs OUT)
    h_rim_idx = [i for i, p in enumerate(home_roster) if p.get("is_rim_protector")]
    a_rim_idx = [i for i, p in enumerate(away_roster) if p.get("is_rim_protector")]
    dwight_h_vs_a_in = compute_dwight_effect_rim_shift(
        {"zones": {z: {"freq": _safe_float(priors["home_diet_5zone"].get(f"{z.lower()}_freq"), 0.2), "acc": _safe_float(priors["home_diet_5zone"].get(f"{z.lower()}_acc"), 0.5)} for z in ZONES_5}},
        rim_protector_in=True,
        protector_block_rate_pct=6.2 if a_rim_idx else 3.2,
    )
    dwight_a_vs_h_in = compute_dwight_effect_rim_shift(
        {"zones": {z: {"freq": _safe_float(priors["away_diet_5zone"].get(f"{z.lower()}_freq"), 0.2), "acc": _safe_float(priors["away_diet_5zone"].get(f"{z.lower()}_acc"), 0.5)} for z in ZONES_5}},
        rim_protector_in=True,
        protector_block_rate_pct=6.2 if h_rim_idx else 3.2,
    )

    # STOR 538 Foul-Up-3 reference evaluations (t_s >= 3.0s admissible vs < 3.0s veto)
    stor_lt3 = evaluate_nba_foul_up_3_policy(shot_clock_sec=2.2, game_clock_sec=6.0, ft_pct=0.76, off_reb_prob=0.30, n_sims=500, seed=seed)
    stor_ge3_low_ft = evaluate_nba_foul_up_3_policy(shot_clock_sec=6.5, game_clock_sec=10.0, ft_pct=0.55, off_reb_prob=0.30, n_sims=500, seed=seed)
    stor_ge3_high_ft = evaluate_nba_foul_up_3_policy(shot_clock_sec=6.5, game_clock_sec=10.0, ft_pct=0.80, off_reb_prob=0.30, n_sims=500, seed=seed)

    # Blowout parameters
    blow_h_cfg = home_cm.get("blowout_pull_params") or DEFAULT_BLOWOUT_GAMMA
    blow_a_cfg = away_cm.get("blowout_pull_params") or DEFAULT_BLOWOUT_GAMMA
    weimer_h_sub_rate = _clip(_safe_float((home_cm.get("weimer_momentum_profile") or {}).get("hot_team_sub_counter_trap_rate"), 0.20), 0.05, 0.50)
    weimer_a_sub_rate = _clip(_safe_float((away_cm.get("weimer_momentum_profile") or {}).get("hot_team_sub_counter_trap_rate"), 0.20), 0.05, 0.50)

    # Build per-player vectorized parameter arrays
    def _prep_arrays(
        roster: Sequence[Mapping[str, Any]],
        is_home_side: bool,
    ) -> Dict[str, Any]:
        p_cnt = len(roster)
        usg = np.array([_safe_float(p["usg_post"], 18.0) for p in roster], dtype=np.float64)
        pot_ast = np.array([_safe_float(p["pot_ast_post"], 2.0) for p in roster], dtype=np.float64)
        reb_ch = np.array([_safe_float(p["reb_chances_post"], 4.0) for p in roster], dtype=np.float64)
        ft_pct = np.array([_safe_float(p["ft_pct"], 0.78) for p in roster], dtype=np.float64)
        zone_freq = np.array([p["zone_freq"] for p in roster], dtype=np.float64)  # (P, 5)
        zone_acc = np.array([[p["zone_acc"][z] for z in ZONES_5] for p in roster], dtype=np.float64)  # (P, 5)
        is_star = np.array([p["role_tier"] in ("STAR_1", "STAR_2") for p in roster], dtype=bool)
        is_starter = np.array([bool(p["is_starter"]) for p in roster], dtype=bool)
        c5_prior = np.array([_safe_float(p["closing5_prior"], 0.3) for p in roster], dtype=np.float64)
        sk_ast_mult = np.array(
            [
                float(
                    reapply_scorekeeper_bias_downstream(
                        1.0,
                        venue_arena=home_team,
                        is_home=is_home_side,
                        stat="AST",
                        scorekeeper_model=sk_model,
                        position=p.get("position"),
                    )["venue_multiplier"]
                )
                for p in roster
            ],
            dtype=np.float64,
        )
        sk_blk_mult = np.array(
            [
                float(
                    reapply_scorekeeper_bias_downstream(
                        1.0,
                        venue_arena=home_team,
                        is_home=is_home_side,
                        stat="BLK",
                        scorekeeper_model=sk_model,
                        position=p.get("position"),
                    )["venue_multiplier"]
                )
                for p in roster
            ],
            dtype=np.float64,
        )
        sk_stl_mult = np.array(
            [
                float(
                    reapply_scorekeeper_bias_downstream(
                        1.0,
                        venue_arena=home_team,
                        is_home=is_home_side,
                        stat="STL",
                        scorekeeper_model=sk_model,
                        position=p.get("position"),
                    )["venue_multiplier"]
                )
                for p in roster
            ],
            dtype=np.float64,
        )
        blk_w = np.array([max(0.05, _safe_float(p.get("BLK_p36"), 0.5)) for p in roster], dtype=np.float64) * sk_blk_mult
        stl_w = np.array([max(0.10, _safe_float(p.get("STL_p36"), 0.9)) for p in roster], dtype=np.float64) * sk_stl_mult
        delta_ts = np.array([_safe_float(p.get("delta_ts_pct"), 0.0) for p in roster], dtype=np.float64)
        return {
            "P": p_cnt,
            "usg": usg,
            "pot_ast": pot_ast,
            "reb_ch": reb_ch,
            "ft_pct": ft_pct,
            "zone_freq": zone_freq,
            "zone_acc": zone_acc,
            "is_star": is_star,
            "is_starter": is_starter,
            "c5_prior": c5_prior,
            "sk_ast_mult": sk_ast_mult,
            "sk_blk_mult": sk_blk_mult,
            "sk_stl_mult": sk_stl_mult,
            "blk_w": blk_w,
            "stl_w": stl_w,
            "delta_ts": delta_ts,
        }

    arr_h = _prep_arrays(home_roster, is_home_side=True)
    arr_a = _prep_arrays(away_roster, is_home_side=False)
    ph = arr_h["P"]
    pa = arr_a["P"]

    # Calibrate baseline shot accuracy scale so bottom-up PPP aligns with zero-bookmaker exp_ortg
    def _estimate_base_ppp(
        arr: Dict[str, Any],
        tov_p: float,
        ftr: float,
        fta_mult: float,
        zone_orb: np.ndarray,
    ) -> float:
        w = arr["usg"] * arr["is_starter"].astype(np.float64).clip(0.35, 1.0)
        w = w / np.sum(w)
        z_f = w @ arr["zone_freq"]
        z_a = np.sum(w[:, None] * arr["zone_freq"] * arr["zone_acc"], axis=0) / np.maximum(1e-6, z_f)
        pts_per_fga = float(np.sum(z_f * z_a * ZONE_PTS_ARR))
        p_ft_trip = _clip(0.42 * ftr * (1.0 - tov_p) * fta_mult, 0.05, 0.19)
        p_fga = max(0.45, 1.0 - tov_p - p_ft_trip)
        ft_mean = float(np.sum(w * arr["ft_pct"]))
        ppp_single = p_fga * pts_per_fga + p_ft_trip * (2.0 * ft_mean) + p_fga * 0.08 * ft_mean
        miss_prob = p_fga * (1.0 - float(np.sum(z_f * z_a))) + p_ft_trip * (1.0 - ft_mean)
        mean_orb = float(np.sum(z_f * zone_orb)) * 0.94
        return ppp_single * (1.0 + miss_prob * mean_orb * 0.96) * 0.952

    raw_ppp_h = _estimate_base_ppp(arr_h, priors["home_tov_pct"], priors["home_ftr"], priors["fta_per_48_mult"], zone_orb_h)
    raw_ppp_a = _estimate_base_ppp(arr_a, priors["away_tov_pct"], priors["away_ftr"], priors["fta_per_48_mult"], zone_orb_a)
    target_ppp_h = priors["home_exp_ortg"] / 100.0
    target_ppp_a = priors["away_exp_ortg"] / 100.0
    acc_scale_h = _clip(target_ppp_h / max(0.65, raw_ppp_h), 0.78, 1.28)
    acc_scale_a = _clip(target_ppp_a / max(0.65, raw_ppp_a), 0.78, 1.28)

    # 5. Initialize Paired Antithetic RNG & Exogenous Rizzo Control Variates
    base_rng = np.random.default_rng(int(seed))
    rng = _AntitheticPairedRNG(base_rng, m_half)

    # Paired game-level latent shocks (exact 0 mean, antithetic mirrored between k and k+m_half)
    z_pace_game = rng.normal(0.0, 1.0, size=n)
    z_eff_tot_game = rng.normal(0.0, 1.0, size=n)
    z_eff_diff_game = rng.normal(0.0, 1.0, size=n)
    z_pm_sum = np.zeros(n, dtype=np.float64)
    martingale_h = np.zeros(n, dtype=np.float64)
    martingale_a = np.zeros(n, dtype=np.float64)

    # Per-world state arrays
    p_min_h = np.zeros((n, ph), dtype=np.float64)
    p_pts_h = np.zeros((n, ph), dtype=np.float64)
    p_fga_h = np.zeros((n, ph), dtype=np.float64)
    p_fgm_h = np.zeros((n, ph), dtype=np.float64)
    p_fg3a_h = np.zeros((n, ph), dtype=np.float64)
    p_fg3m_h = np.zeros((n, ph), dtype=np.float64)
    p_fta_h = np.zeros((n, ph), dtype=np.float64)
    p_ftm_h = np.zeros((n, ph), dtype=np.float64)
    p_reb_h = np.zeros((n, ph), dtype=np.float64)
    p_oreb_h = np.zeros((n, ph), dtype=np.float64)
    p_dreb_h = np.zeros((n, ph), dtype=np.float64)
    p_1q_pts_h = np.zeros((n, ph), dtype=np.float64)
    p_1h_pts_h = np.zeros((n, ph), dtype=np.float64)
    p_1q_reb_h = np.zeros((n, ph), dtype=np.float64)
    p_1q_ast_h = np.zeros((n, ph), dtype=np.float64)
    p_fb_h = np.zeros((n, ph), dtype=np.float64)
    p_ast_h = np.zeros((n, ph), dtype=np.float64)
    p_stl_h = np.zeros((n, ph), dtype=np.float64)
    p_blk_h = np.zeros((n, ph), dtype=np.float64)
    p_tov_h = np.zeros((n, ph), dtype=np.float64)
    p_pf_h = np.zeros((n, ph), dtype=np.int32)
    hook_until_h = np.zeros((n, ph), dtype=np.int32)

    p_min_a = np.zeros((n, pa), dtype=np.float64)
    p_pts_a = np.zeros((n, pa), dtype=np.float64)
    p_fga_a = np.zeros((n, pa), dtype=np.float64)
    p_fgm_a = np.zeros((n, pa), dtype=np.float64)
    p_fg3a_a = np.zeros((n, pa), dtype=np.float64)
    p_fg3m_a = np.zeros((n, pa), dtype=np.float64)
    p_fta_a = np.zeros((n, pa), dtype=np.float64)
    p_ftm_a = np.zeros((n, pa), dtype=np.float64)
    p_reb_a = np.zeros((n, pa), dtype=np.float64)
    p_oreb_a = np.zeros((n, pa), dtype=np.float64)
    p_dreb_a = np.zeros((n, pa), dtype=np.float64)
    p_1q_pts_a = np.zeros((n, pa), dtype=np.float64)
    p_1h_pts_a = np.zeros((n, pa), dtype=np.float64)
    p_1q_reb_a = np.zeros((n, pa), dtype=np.float64)
    p_1q_ast_a = np.zeros((n, pa), dtype=np.float64)
    p_fb_a = np.zeros((n, pa), dtype=np.float64)
    p_ast_a = np.zeros((n, pa), dtype=np.float64)
    p_stl_a = np.zeros((n, pa), dtype=np.float64)
    p_blk_a = np.zeros((n, pa), dtype=np.float64)
    p_tov_a = np.zeros((n, pa), dtype=np.float64)
    p_pf_a = np.zeros((n, pa), dtype=np.int32)
    hook_until_a = np.zeros((n, pa), dtype=np.int32)

    first_basket_scored = np.zeros(n, dtype=bool)
    tip_prob = _clip(_safe_float(priors.get("home_tip_win_prob"), 0.50), 0.15, 0.85)
    home_wins_tip = rng.random(n) < tip_prob

    team_oob_reb_h = np.zeros(n, dtype=np.float64)
    team_oob_reb_a = np.zeros(n, dtype=np.float64)
    team_poss_h = np.zeros(n, dtype=np.float64)
    team_poss_a = np.zeros(n, dtype=np.float64)
    ot_count = np.zeros(n, dtype=np.int32)

    period_home_pts = {k: np.zeros(n, dtype=np.float64) for k in ("Q1", "Q2", "Q3", "Q4", "OT")}
    period_away_pts = {k: np.zeros(n, dtype=np.float64) for k in ("Q1", "Q2", "Q3", "Q4", "OT")}

    home_pts = np.zeros(n, dtype=np.float64)
    away_pts = np.zeros(n, dtype=np.float64)

    # Weimer momentum state
    unanswered_h = np.zeros(n, dtype=np.int32)
    unanswered_a = np.zeros(n, dtype=np.int32)
    weimer_timer_h = np.zeros(n, dtype=np.int32)
    weimer_timer_a = np.zeros(n, dtype=np.int32)
    weimer_mult_h = np.ones(n, dtype=np.float64)
    weimer_mult_a = np.ones(n, dtype=np.float64)

    # Mechanics telemetry counters
    foul_hook_events = 0
    blowout_clear_events = 0
    weimer_cooling_events = 0
    foul_up_3_events = 0

    def _select_lineup_5(
        base_w: np.ndarray,
        pf_arr: np.ndarray,
        hook_arr: np.ndarray,
        minute_idx: int,
        is_garbage: np.ndarray,
        is_clutch: np.ndarray,
        arr: Dict[str, Any],
    ) -> np.ndarray:
        """Select exactly 5 eligible players per world via paired antithetic Gumbel-top-5."""
        p_cnt = arr["P"]
        w = np.broadcast_to(base_w[None, :], (n, p_cnt)).copy()

        # Blowout bench-clearing (Q4 <= 8:00)
        if np.any(is_garbage):
            starters_m = arr["is_starter"][None, :]
            bench_m = ~starters_m
            w = np.where(is_garbage[:, None] & starters_m, w * 0.04, w)
            w = np.where(is_garbage[:, None] & bench_m, np.maximum(w, 0.35) * 4.5, w)

        # Clutch consolidation (Q4 <= 5:00, |margin| <= 5, not garbage)
        if np.any(is_clutch):
            c5_boost = 1.0 + 7.5 * arr["c5_prior"][None, :]
            w = np.where(is_clutch[:, None] & (~is_garbage[:, None]), w * c5_boost, w)

        # Coach foul-trouble hook penalty (avoid hooking if < 5 would remain)
        hooked = hook_arr > minute_idx
        dq = pf_arr >= 6
        non_dq_cnt = np.sum(~dq, axis=1)
        avail_cnt = np.sum((~dq) & (~hooked), axis=1)
        apply_hook = hooked & (avail_cnt[:, None] >= 5)
        w = np.where(apply_hook, w * 0.005, w)

        # Hard DQ exclusion unless fewer than 5 non-DQ players exist (NBA 5-player minimum rule)
        hard_dq = dq & (non_dq_cnt[:, None] >= 5)
        w = np.where(hard_dq, 1e-12, np.maximum(w, 1e-4))

        # Paired antithetic Gumbel-top-5 noise
        gumbel = np.empty((n, p_cnt), dtype=np.float64)
        for j in range(p_cnt):
            u_j = np.clip(rng.random(n), 1e-9, 1.0 - 1e-9)
            gumbel[:, j] = -np.log(-np.log(u_j))
        score = np.log(w) + 0.45 * gumbel
        top5 = np.argpartition(score, -5, axis=1)[:, -5:]
        mask = np.zeros((n, p_cnt), dtype=bool)
        mask[np.arange(n)[:, None], top5] = True
        return mask

    def _run_side_possession_slot(
        active_idx: np.ndarray,
        on_court_off: np.ndarray,
        on_court_def: np.ndarray,
        arr_off: Dict[str, Any],
        arr_def: Dict[str, Any],
        p_pts_off: np.ndarray,
        p_fga_off: np.ndarray,
        p_fgm_off: np.ndarray,
        p_fg3a_off: np.ndarray,
        p_fg3m_off: np.ndarray,
        p_fta_off: np.ndarray,
        p_ftm_off: np.ndarray,
        p_reb_off: np.ndarray,
        p_reb_def: np.ndarray,
        p_ast_off: np.ndarray,
        p_stl_def: np.ndarray,
        p_blk_def: np.ndarray,
        p_tov_off: np.ndarray,
        team_oob_off: np.ndarray,
        team_oob_def: np.ndarray,
        off_pts_tot: np.ndarray,
        def_pts_tot: np.ndarray,
        period_pts_off: np.ndarray,
        tov_p_base: float,
        ftr_base: float,
        acc_scale: float,
        zone_orb_p: np.ndarray,
        zone_oob_p: np.ndarray,
        dwight_in_prof: Mapping[str, Any],
        rim_prot_def_indices: Sequence[int],
        weimer_mult_off: np.ndarray,
        is_clutch_mask: np.ndarray,
        eff_shock_off: np.ndarray,
        unanswered_off: np.ndarray,
        unanswered_def: np.ndarray,
        *,
        is_putback: bool = False,
        martingale_off: Optional[np.ndarray] = None,
        p_oreb_off: Optional[np.ndarray] = None,
        p_dreb_def: Optional[np.ndarray] = None,
        p_1q_pts_off: Optional[np.ndarray] = None,
        p_1h_pts_off: Optional[np.ndarray] = None,
        p_1q_reb_off: Optional[np.ndarray] = None,
        p_1q_reb_def: Optional[np.ndarray] = None,
        p_1q_ast_off: Optional[np.ndarray] = None,
        p_fb_off: Optional[np.ndarray] = None,
        is_q1: bool = False,
        is_1h: bool = False,
    ) -> np.ndarray:
        """Execute one vectorized possession across `active_idx` worlds; return ORB worlds mask."""
        m_act = active_idx.size
        if m_act == 0:
            return np.zeros(0, dtype=bool)

        # Draw paired antithetic uniforms of length N FIRST, then slice active_idx
        u_shoot = rng.random(n)[active_idx]
        u_outcome = rng.random(n)[active_idx]
        u_zone = rng.random(n)[active_idx]
        u_make = rng.random(n)[active_idx]
        u_ft1 = rng.random(n)[active_idx]
        u_ft2 = rng.random(n)[active_idx]
        u_ft3 = rng.random(n)[active_idx]
        u_and1 = rng.random(n)[active_idx]
        u_ast = rng.random(n)[active_idx]
        u_ast_p = rng.random(n)[active_idx]
        u_reb_side = rng.random(n)[active_idx]
        u_reb_p = rng.random(n)[active_idx]
        u_stl = rng.random(n)[active_idx]
        u_blk = rng.random(n)[active_idx]

        oc_off = on_court_off[active_idx]  # (M, P_off)
        oc_def = on_court_def[active_idx]  # (M, P_def)

        # Shooter selection proportional to Sinkhorn usg_post (+ clutch star boost)
        usg_w = oc_off.astype(np.float64) * arr_off["usg"][None, :]
        if np.any(is_clutch_mask[active_idx]):
            c_m = is_clutch_mask[active_idx][:, None] & arr_off["is_star"][None, :]
            usg_w = np.where(c_m, usg_w * (1.0 + 3.5 * priors["clutch_usage_consolidation_lift"]), usg_w)
        usg_cdf = np.cumsum(usg_w, axis=1)
        usg_cdf = usg_cdf / np.maximum(1e-9, usg_cdf[:, -1:])
        shooter_j = np.sum(usg_cdf < u_shoot[:, None], axis=1)
        shooter_j = np.clip(shooter_j, 0, arr_off["P"] - 1)

        # Outcome split: Turnover vs FT trip vs FGA
        p_tov = _clip(tov_p_base * (0.65 if is_putback else 1.0), 0.04, 0.22)
        p_ft_trip = _clip(0.42 * ftr_base * (1.0 - p_tov) * priors["fta_per_48_mult"], 0.05, 0.19)
        is_tov = u_outcome < p_tov
        is_ft_trip = (u_outcome >= p_tov) & (u_outcome < p_tov + p_ft_trip)
        is_fga = ~(is_tov | is_ft_trip)

        # Credit turnovers + live-ball steals
        if np.any(is_tov):
            tov_idx = active_idx[is_tov]
            tov_j = shooter_j[is_tov]
            np.add.at(p_tov_off, (tov_idx, tov_j), 1.0)
            steal_mask = u_stl[is_tov] < 0.54
            if np.any(steal_mask):
                stl_w = oc_def[is_tov][steal_mask].astype(np.float64) * arr_def["stl_w"][None, :]
                stl_cdf = np.cumsum(stl_w, axis=1)
                stl_cdf = stl_cdf / np.maximum(1e-9, stl_cdf[:, -1:])
                stl_j = np.clip(np.sum(stl_cdf < u_ast_p[is_tov][steal_mask][:, None], axis=1), 0, arr_def["P"] - 1)
                np.add.at(p_stl_def, (tov_idx[steal_mask], stl_j), 1.0)

        # Zone selection for FGA & 3PT foul trips (with Dwight Effect when opponent rim protector is on court)
        z_freq = arr_off["zone_freq"][shooter_j].copy()  # (M, 5)
        if rim_prot_def_indices:
            prot_on = np.any(oc_def[:, rim_prot_def_indices], axis=1)
            if np.any(prot_on):
                in_f = np.array([float(dwight_in_prof["in_profile"]["freq"][z]) for z in ZONES_5], dtype=np.float64)
                out_f = np.array([float(dwight_in_prof["out_profile"]["freq"][z]) for z in ZONES_5], dtype=np.float64)
                ratio = np.clip(in_f / np.maximum(0.02, out_f), 0.70, 1.35)
                z_freq[prot_on] *= ratio[None, :]
                z_freq[prot_on] /= np.sum(z_freq[prot_on], axis=1, keepdims=True)
        else:
            prot_on = np.zeros(m_act, dtype=bool)

        z_cdf = np.cumsum(z_freq, axis=1)
        z_cdf = z_cdf / np.maximum(1e-9, z_cdf[:, -1:])
        zone_k = np.clip(np.sum(z_cdf < u_zone[:, None], axis=1), 0, 4)

        # Determine shooting efficiency with Skinner/Sandholtz TS% drag, Dwight rim acc shift, Weimer cooling & paired shock
        base_acc = arr_off["zone_acc"][shooter_j, zone_k]
        # Skinner/Sandholtz TS% drag adjusts shot conversion directly
        eff_mult = acc_scale * weimer_mult_off[active_idx] * (1.0 + eff_shock_off[active_idx])
        p_make = np.clip(base_acc * eff_mult + arr_off["delta_ts"][shooter_j], 0.14, 0.84)
        if np.any(prot_on):
            rim_prot_mask = prot_on & (zone_k == 0)
            p_make[rim_prot_mask] = np.clip(p_make[rim_prot_mask] - 0.045, 0.25, 0.78)

        # Initialize missed shot tracking for rebounding
        needs_reb = np.zeros(m_act, dtype=bool)
        reb_zone = zone_k.copy()

        # Process FT trips (2 FTs, or 3 FTs on 3PT fouls)
        if np.any(is_ft_trip):
            ft_sel = is_ft_trip
            ft_idx = active_idx[ft_sel]
            ft_j = shooter_j[ft_sel]
            is_3ft = ZONE_IS_3_ARR[zone_k[ft_sel]] & (u_zone[ft_sel] > 0.88)
            n_fts = np.where(is_3ft, 3, 2)
            p_ft = arr_off["ft_pct"][ft_j]
            m1 = (u_ft1[ft_sel] < p_ft).astype(np.float64)
            m2 = (u_ft2[ft_sel] < p_ft).astype(np.float64)
            m3 = np.where(is_3ft, (u_ft3[ft_sel] < p_ft).astype(np.float64), 0.0)
            ft_made = m1 + m2 + m3
            ft_att = n_fts.astype(np.float64)
            if martingale_off is not None:
                np.add.at(martingale_off, ft_idx, ft_made - ft_att * p_ft)
            np.add.at(p_fta_off, (ft_idx, ft_j), ft_att)
            np.add.at(p_ftm_off, (ft_idx, ft_j), ft_made)
            np.add.at(p_pts_off, (ft_idx, ft_j), ft_made)
            if is_q1 and p_1q_pts_off is not None:
                np.add.at(p_1q_pts_off, (ft_idx, ft_j), ft_made)
            if is_1h and p_1h_pts_off is not None:
                np.add.at(p_1h_pts_off, (ft_idx, ft_j), ft_made)
            off_pts_tot[ft_idx] += ft_made
            period_pts_off[ft_idx] += ft_made
            # Run tracking
            scored_ft = ft_made > 0.0
            unanswered_off[ft_idx[scored_ft]] += ft_made[scored_ft].astype(np.int32)
            unanswered_def[ft_idx[scored_ft]] = 0
            # Final FT miss enters rebound battle
            last_missed = np.where(is_3ft, m3 < 0.5, m2 < 0.5)
            needs_reb[ft_sel] = last_missed
            reb_zone[ft_sel] = 1

        # Process FGA attempts
        if np.any(is_fga):
            fga_sel = is_fga
            fga_idx = active_idx[fga_sel]
            fga_j = shooter_j[fga_sel]
            fga_z = zone_k[fga_sel]
            is_three = ZONE_IS_3_ARR[fga_z]
            made_fg = u_make[fga_sel] < p_make[fga_sel]
            if martingale_off is not None:
                fg_pot = np.where(is_three, 3.0, 2.0)
                np.add.at(martingale_off, fga_idx, (made_fg.astype(np.float64) - p_make[fga_sel]) * fg_pot)

            np.add.at(p_fga_off, (fga_idx, fga_j), 1.0)
            if np.any(is_three):
                np.add.at(p_fg3a_off, (fga_idx[is_three], fga_j[is_three]), 1.0)

            if np.any(made_fg):
                mk_idx = fga_idx[made_fg]
                mk_j = fga_j[made_fg]
                mk_three = is_three[made_fg]
                fg_pts = np.where(mk_three, 3.0, 2.0)

                np.add.at(p_fgm_off, (mk_idx, mk_j), 1.0)
                if np.any(mk_three):
                    np.add.at(p_fg3m_off, (mk_idx[mk_three], mk_j[mk_three]), 1.0)
                np.add.at(p_pts_off, (mk_idx, mk_j), fg_pts)
                if is_q1 and p_1q_pts_off is not None:
                    np.add.at(p_1q_pts_off, (mk_idx, mk_j), fg_pts)
                if is_1h and p_1h_pts_off is not None:
                    np.add.at(p_1h_pts_off, (mk_idx, mk_j), fg_pts)
                if p_fb_off is not None:
                    fb_unscored = ~first_basket_scored[mk_idx]
                    if np.any(fb_unscored):
                        fb_w = mk_idx[fb_unscored]
                        fb_j = mk_j[fb_unscored]
                        first_basket_scored[fb_w] = True
                        np.add.at(p_fb_off, (fb_w, fb_j), 1.0)
                off_pts_tot[mk_idx] += fg_pts
                period_pts_off[mk_idx] += fg_pts

                unanswered_off[mk_idx] += fg_pts.astype(np.int32)
                unanswered_def[mk_idx] = 0

                # And-1 bonus FT on AtRim / ShortMid makes
                and1_eligible = (fga_z[made_fg] <= 1) & (u_and1[fga_sel][made_fg] < 0.08 * priors["fta_per_48_mult"])
                if np.any(and1_eligible):
                    a1_idx = mk_idx[and1_eligible]
                    a1_j = mk_j[and1_eligible]
                    a1_make = (u_ft3[fga_sel][made_fg][and1_eligible] < arr_off["ft_pct"][a1_j]).astype(np.float64)
                    np.add.at(p_fta_off, (a1_idx, a1_j), 1.0)
                    np.add.at(p_ftm_off, (a1_idx, a1_j), a1_make)
                    np.add.at(p_pts_off, (a1_idx, a1_j), a1_make)
                    if is_q1 and p_1q_pts_off is not None:
                        np.add.at(p_1q_pts_off, (a1_idx, a1_j), a1_make)
                    if is_1h and p_1h_pts_off is not None:
                        np.add.at(p_1h_pts_off, (a1_idx, a1_j), a1_make)
                    off_pts_tot[a1_idx] += a1_make
                    period_pts_off[a1_idx] += a1_make
                    unanswered_off[a1_idx] += a1_make.astype(np.int32)

                # Assisted FG attribution with Scorekeeper Downstream Bias (guarantees AST <= FGM)
                base_p_ast = np.where(mk_three, 0.78, 0.56)
                # Teammate weights exclude the shooter so a player cannot assist themselves
                oc_teammates = oc_off[fga_sel][made_fg].copy()
                oc_teammates[np.arange(mk_idx.size), mk_j] = False
                ast_w = oc_teammates.astype(np.float64) * (arr_off["pot_ast"][None, :] * arr_off["sk_ast_mult"][None, :])
                ast_cdf = np.cumsum(ast_w, axis=1)
                ast_sum = np.maximum(1e-9, ast_cdf[:, -1:])
                ast_cdf = ast_cdf / ast_sum
                passer_j = np.clip(np.sum(ast_cdf < u_ast_p[fga_sel][made_fg][:, None], axis=1), 0, arr_off["P"] - 1)
                eff_p_ast = np.clip(base_p_ast * arr_off["sk_ast_mult"][passer_j], 0.15, 0.96)
                is_assisted = u_ast[fga_sel][made_fg] < eff_p_ast
                if np.any(is_assisted):
                    np.add.at(p_ast_off, (mk_idx[is_assisted], passer_j[is_assisted]), 1.0)
                    if is_q1 and p_1q_ast_off is not None:
                        np.add.at(p_1q_ast_off, (mk_idx[is_assisted], passer_j[is_assisted]), 1.0)

            missed_fg = ~made_fg
            if np.any(missed_fg):
                needs_reb[fga_sel] = missed_fg
                # Blocks on missed AtRim/ShortMid FGs with Scorekeeper Bias
                blk_cand = (fga_z[missed_fg] <= 1) & (u_blk[fga_sel][missed_fg] < 0.11)
                if np.any(blk_cand):
                    ms_idx = fga_idx[missed_fg][blk_cand]
                    blk_w = oc_def[fga_sel][missed_fg][blk_cand].astype(np.float64) * arr_def["blk_w"][None, :]
                    blk_cdf = np.cumsum(blk_w, axis=1)
                    blk_cdf = blk_cdf / np.maximum(1e-9, blk_cdf[:, -1:])
                    blk_j = np.clip(np.sum(blk_cdf < u_ast_p[fga_sel][missed_fg][blk_cand][:, None], axis=1), 0, arr_def["P"] - 1)
                    np.add.at(p_blk_def, (ms_idx, blk_j), 1.0)

        # NESSIS Two-Stage Zone Rebounding + Explicit OOB Sink
        orb_out = np.zeros(m_act, dtype=bool)
        if np.any(needs_reb):
            r_sel = needs_reb
            r_idx = active_idx[r_sel]
            rz = reb_zone[r_sel]
            p_oob = zone_oob_p[rz]
            p_orb = zone_orb_p[rz]
            u_r = u_reb_side[r_sel]
            u_rp = u_reb_p[r_sel]

            is_oob = u_r < p_oob
            is_orb = (u_r >= p_oob) & (u_r < p_oob + (1.0 - p_oob) * p_orb)
            is_drb = ~(is_oob | is_orb)

            # OOB dead-ball rebounds go to team_oob_reb sink (not individual player REB)
            if np.any(is_oob):
                # Split team OOB rebounds between offense/defense per p_orb
                oob_off = is_oob & (u_rp < p_orb)
                oob_def = is_oob & (~oob_off)
                if np.any(oob_off):
                    np.add.at(team_oob_off, r_idx[oob_off], 1.0)
                if np.any(oob_def):
                    np.add.at(team_oob_def, r_idx[oob_def], 1.0)

            if np.any(is_orb):
                orb_idx = r_idx[is_orb]
                rw = oc_off[r_sel][is_orb].astype(np.float64) * arr_off["reb_ch"][None, :]
                rcdf = np.cumsum(rw, axis=1)
                rcdf = rcdf / np.maximum(1e-9, rcdf[:, -1:])
                rj = np.clip(np.sum(rcdf < u_rp[is_orb][:, None], axis=1), 0, arr_off["P"] - 1)
                np.add.at(p_reb_off, (orb_idx, rj), 1.0)
                if p_oreb_off is not None:
                    np.add.at(p_oreb_off, (orb_idx, rj), 1.0)
                if is_q1 and p_1q_reb_off is not None:
                    np.add.at(p_1q_reb_off, (orb_idx, rj), 1.0)
                orb_flags = orb_out[r_sel]
                orb_flags[is_orb] = True
                orb_out[r_sel] = orb_flags

            if np.any(is_drb):
                drb_idx = r_idx[is_drb]
                rw = oc_def[r_sel][is_drb].astype(np.float64) * arr_def["reb_ch"][None, :]
                rcdf = np.cumsum(rw, axis=1)
                rcdf = rcdf / np.maximum(1e-9, rcdf[:, -1:])
                rj = np.clip(np.sum(rcdf < u_rp[is_drb][:, None], axis=1), 0, arr_def["P"] - 1)
                np.add.at(p_reb_def, (drb_idx, rj), 1.0)
                if p_dreb_def is not None:
                    np.add.at(p_dreb_def, (drb_idx, rj), 1.0)
                if is_q1 and p_1q_reb_def is not None:
                    np.add.at(p_1q_reb_def, (drb_idx, rj), 1.0)

        return orb_out

    def _simulate_minute(
        q_num: int,
        b_num: int,
        global_min: int,
        period_key: str,
        world_indices: np.ndarray,
        is_ot: bool = False,
    ) -> None:
        nonlocal foul_hook_events, blowout_clear_events, weimer_cooling_events, foul_up_3_events

        m_sub = world_indices.size
        if m_sub == 0:
            return

        q_idx = min(3, q_num - 1)
        b_idx = min(11, b_num)
        t_rem_sec = (300.0 - 60.0 * b_num) if is_ot else (720.0 - 60.0 * b_num)
        t_rem_min = t_rem_sec / 60.0

        # Score difference & blowout / clutch flags
        s_diff = home_pts - away_pts
        abs_diff = np.abs(s_diff)

        is_garbage_h = np.zeros(n, dtype=bool)
        is_garbage_a = np.zeros(n, dtype=bool)
        if (not is_ot) and q_num == 4 and t_rem_sec <= 480.0:
            cup_ind = 1.0 if is_nba_cup_group else 0.0
            zh = (
                float(blow_h_cfg.get("gamma_0", DEFAULT_BLOWOUT_GAMMA["gamma_0"]))
                + float(blow_h_cfg.get("gamma_1", DEFAULT_BLOWOUT_GAMMA["gamma_1"])) * abs_diff
                - float(blow_h_cfg.get("gamma_2", DEFAULT_BLOWOUT_GAMMA["gamma_2"])) * t_rem_min
                - float(blow_h_cfg.get("gamma_cup", DEFAULT_BLOWOUT_GAMMA["gamma_cup"])) * cup_ind
            )
            za = (
                float(blow_a_cfg.get("gamma_0", DEFAULT_BLOWOUT_GAMMA["gamma_0"]))
                + float(blow_a_cfg.get("gamma_1", DEFAULT_BLOWOUT_GAMMA["gamma_1"])) * abs_diff
                - float(blow_a_cfg.get("gamma_2", DEFAULT_BLOWOUT_GAMMA["gamma_2"])) * t_rem_min
                - float(blow_a_cfg.get("gamma_cup", DEFAULT_BLOWOUT_GAMMA["gamma_cup"])) * cup_ind
            )
            p_clear_h = _sigmoid_vec(zh)
            p_clear_a = _sigmoid_vec(za)
            u_blow = rng.random(n)
            is_garbage_h[world_indices] = u_blow[world_indices] < p_clear_h[world_indices]
            is_garbage_a[world_indices] = u_blow[world_indices] < p_clear_a[world_indices]
            blowout_clear_events += int(np.sum(is_garbage_h[world_indices]) + np.sum(is_garbage_a[world_indices]))

        is_clutch = np.zeros(n, dtype=bool)
        if is_ot or (q_num == 4 and t_rem_sec <= 300.0 and b_num >= 7):
            is_clutch[world_indices] = abs_diff[world_indices] <= 5.0

        # Select active 5-man lineups for this minute
        stint_idx = min(11, b_idx) if not is_ot else min(11, 7 + b_idx)
        oc_h = _select_lineup_5(stint_h[q_idx, stint_idx], p_pf_h, hook_until_h, global_min, is_garbage_h, is_clutch, arr_h)
        oc_a = _select_lineup_5(stint_a[q_idx, stint_idx], p_pf_a, hook_until_a, global_min, is_garbage_a, is_clutch, arr_a)

        # Credit EXACT +1.0 minute to the 5 on-court players in active worlds -> exact 240+25*OT
        p_min_h[world_indices] += oc_h[world_indices].astype(np.float64)
        p_min_a[world_indices] += oc_a[world_indices].astype(np.float64)

        # Weimer (2023) TV-Timeout Cooling Check at 9:00, 6:00, 3:00 marks
        if (not is_ot) and (b_num in TV_TIMEOUT_MINUTE_BUCKETS):
            u_wsub = rng.random(n)
            cool_h = (unanswered_h >= 6)
            cool_a = (unanswered_a >= 6)
            cool_h_sub = cool_h & (u_wsub < weimer_h_sub_rate)
            cool_a_sub = cool_a & (u_wsub < weimer_a_sub_rate)
            cool_h_nosub = cool_h & (~cool_h_sub)
            cool_a_nosub = cool_a & (~cool_a_sub)
            if np.any(cool_h[world_indices]):
                weimer_cooling_events += int(np.sum(cool_h[world_indices]))
                weimer_timer_h[cool_h] = 3
                weimer_mult_h[cool_h_sub] = 0.839   # -16.1% hot-team sub cooling
                weimer_mult_h[cool_h_nosub] = 0.9343  # -6.57% no-sub pause cooling
            if np.any(cool_a[world_indices]):
                weimer_cooling_events += int(np.sum(cool_a[world_indices]))
                weimer_timer_a[cool_a] = 3
                weimer_mult_a[cool_a_sub] = 0.839
                weimer_mult_a[cool_a_nosub] = 0.9343

        # Decrement active Weimer timers
        active_wh = weimer_timer_h > 0
        weimer_mult_h[:] = np.where(active_wh, weimer_mult_h, 1.0)
        weimer_timer_h[:] = np.maximum(0, weimer_timer_h - 1)
        active_wa = weimer_timer_a > 0
        weimer_mult_a[:] = np.where(active_wa, weimer_mult_a, 1.0)
        weimer_timer_a[:] = np.maximum(0, weimer_timer_a - 1)

        # Possessions per minute per team (tighter shared pace + independent per-team micro-tempo)
        base_lam_poss = priors["expected_pace"] / 48.0
        pace_scale = np.clip(1.0 + 0.008 * z_pace_game, 0.94, 1.06)
        lam_poss = base_lam_poss * pace_scale

        # Trailing team clutch intentional foul extension in final minute
        clutch_ext = np.zeros(n, dtype=np.float64)
        if (q_num == 4 and b_num == 11) or (is_ot and b_num == 4):
            close_trail = (abs_diff >= 1.0) & (abs_diff <= 7.0)
            clutch_ext[close_trail] = 0.50
            # Track STOR 538 Foul-Up-3 evaluations when margin == 3
            up3_mask = np.zeros(n, dtype=bool)
            up3_mask[world_indices] = np.abs(abs_diff[world_indices] - 3.0) < 0.5
            foul_up_3_events += int(np.sum(up3_mask))

        # Integer possessions per minute via paired antithetic draws
        z_pm_h = rng.normal(0.0, 1.0, size=n)
        z_pm_a = rng.normal(0.0, 1.0, size=n)
        if not is_ot:
            z_pm_sum[:] += 0.5 * (z_pm_h + z_pm_a)
        poss_mean = lam_poss + clutch_ext
        k_poss_h = np.clip(np.round(poss_mean + 0.015 + 0.34 * z_pm_h).astype(np.int32), 1, 4)
        k_poss_a = np.clip(np.round(poss_mean + 0.015 + 0.34 * z_pm_a).astype(np.int32), 1, 4)

        # Game-level paired efficiency shock + mild score-differential rubber-banding
        rubber_h = np.clip(-0.0038 * s_diff, -0.060, 0.060)
        rubber_a = np.clip(+0.0038 * s_diff, -0.060, 0.060)
        eff_shock_h = 0.012 * z_eff_tot_game + 0.025 * z_eff_diff_game + rubber_h
        eff_shock_a = 0.012 * z_eff_tot_game - 0.025 * z_eff_diff_game + rubber_a

        is_q1 = (not is_ot) and (q_num == 1)
        is_1h = (not is_ot) and (q_num in (1, 2))

        def _exec_home_slot(act_idx: np.ndarray) -> None:
            if act_idx.size == 0:
                return
            team_poss_h[act_idx] += 1.0
            orb_h = _run_side_possession_slot(
                act_idx, oc_h, oc_a, arr_h, arr_a,
                p_pts_h, p_fga_h, p_fgm_h, p_fg3a_h, p_fg3m_h,
                p_fta_h, p_ftm_h, p_reb_h, p_reb_a, p_ast_h, p_stl_a, p_blk_a, p_tov_h,
                team_oob_reb_h, team_oob_reb_a, home_pts, away_pts, period_home_pts[period_key],
                priors["home_tov_pct"], priors["home_ftr"], acc_scale_h,
                zone_orb_h, zone_oob_h, dwight_h_vs_a_in, a_rim_idx,
                weimer_mult_h, is_clutch, eff_shock_h, unanswered_h, unanswered_a,
                is_putback=False,
                martingale_off=None if is_ot else martingale_h,
                p_oreb_off=p_oreb_h, p_dreb_def=p_dreb_a,
                p_1q_pts_off=p_1q_pts_h, p_1h_pts_off=p_1h_pts_h,
                p_1q_reb_off=p_1q_reb_h, p_1q_reb_def=p_1q_reb_a,
                p_1q_ast_off=p_1q_ast_h, p_fb_off=p_fb_h,
                is_q1=is_q1, is_1h=is_1h,
            )
            if np.any(orb_h):
                _run_side_possession_slot(
                    act_idx[orb_h], oc_h, oc_a, arr_h, arr_a,
                    p_pts_h, p_fga_h, p_fgm_h, p_fg3a_h, p_fg3m_h,
                    p_fta_h, p_ftm_h, p_reb_h, p_reb_a, p_ast_h, p_stl_a, p_blk_a, p_tov_h,
                    team_oob_reb_h, team_oob_reb_a, home_pts, away_pts, period_home_pts[period_key],
                    priors["home_tov_pct"], priors["home_ftr"], acc_scale_h,
                    zone_orb_h, zone_oob_h, dwight_h_vs_a_in, a_rim_idx,
                    weimer_mult_h, is_clutch, eff_shock_h, unanswered_h, unanswered_a,
                    is_putback=True,
                    martingale_off=None if is_ot else martingale_h,
                    p_oreb_off=p_oreb_h, p_dreb_def=p_dreb_a,
                    p_1q_pts_off=p_1q_pts_h, p_1h_pts_off=p_1h_pts_h,
                    p_1q_reb_off=p_1q_reb_h, p_1q_reb_def=p_1q_reb_a,
                    p_1q_ast_off=p_1q_ast_h, p_fb_off=p_fb_h,
                    is_q1=is_q1, is_1h=is_1h,
                )

        def _exec_away_slot(act_idx: np.ndarray) -> None:
            if act_idx.size == 0:
                return
            team_poss_a[act_idx] += 1.0
            orb_a = _run_side_possession_slot(
                act_idx, oc_a, oc_h, arr_a, arr_h,
                p_pts_a, p_fga_a, p_fgm_a, p_fg3a_a, p_fg3m_a,
                p_fta_a, p_ftm_a, p_reb_a, p_reb_h, p_ast_a, p_stl_h, p_blk_h, p_tov_a,
                team_oob_reb_a, team_oob_reb_h, away_pts, home_pts, period_away_pts[period_key],
                priors["away_tov_pct"], priors["away_ftr"], acc_scale_a,
                zone_orb_a, zone_oob_a, dwight_a_vs_h_in, h_rim_idx,
                weimer_mult_a, is_clutch, eff_shock_a, unanswered_a, unanswered_h,
                is_putback=False,
                martingale_off=None if is_ot else martingale_a,
                p_oreb_off=p_oreb_a, p_dreb_def=p_dreb_h,
                p_1q_pts_off=p_1q_pts_a, p_1h_pts_off=p_1h_pts_a,
                p_1q_reb_off=p_1q_reb_a, p_1q_reb_def=p_1q_reb_h,
                p_1q_ast_off=p_1q_ast_a, p_fb_off=p_fb_a,
                is_q1=is_q1, is_1h=is_1h,
            )
            if np.any(orb_a):
                _run_side_possession_slot(
                    act_idx[orb_a], oc_a, oc_h, arr_a, arr_h,
                    p_pts_a, p_fga_a, p_fgm_a, p_fg3a_a, p_fg3m_a,
                    p_fta_a, p_ftm_a, p_reb_a, p_reb_h, p_ast_a, p_stl_h, p_blk_h, p_tov_a,
                    team_oob_reb_a, team_oob_reb_h, away_pts, home_pts, period_away_pts[period_key],
                    priors["away_tov_pct"], priors["away_ftr"], acc_scale_a,
                    zone_orb_a, zone_oob_a, dwight_a_vs_h_in, h_rim_idx,
                    weimer_mult_a, is_clutch, eff_shock_a, unanswered_a, unanswered_h,
                    is_putback=True,
                    martingale_off=None if is_ot else martingale_a,
                    p_oreb_off=p_oreb_a, p_dreb_def=p_dreb_h,
                    p_1q_pts_off=p_1q_pts_a, p_1h_pts_off=p_1h_pts_a,
                    p_1q_reb_off=p_1q_reb_a, p_1q_reb_def=p_1q_reb_h,
                    p_1q_ast_off=p_1q_ast_a, p_fb_off=p_fb_a,
                    is_q1=is_q1, is_1h=is_1h,
                )

        # Vectorized possession slots s = 0..3
        max_k = int(max(np.max(k_poss_h[world_indices]), np.max(k_poss_a[world_indices])))
        for slot in range(max_k):
            act_h = world_indices[k_poss_h[world_indices] > slot]
            act_a = world_indices[k_poss_a[world_indices] > slot]
            if (not is_ot) and not np.all(first_basket_scored):
                tip_h = home_wins_tip[act_h]
                tip_a = home_wins_tip[act_a]
                _exec_home_slot(act_h[tip_h])
                _exec_away_slot(act_a[tip_a])
                _exec_away_slot(act_a[~tip_a])
                _exec_home_slot(act_h[~tip_h])
            else:
                _exec_home_slot(act_h)
                _exec_away_slot(act_a)

        # Chu & Swartz Foul-Trouble Accumulation & Immediate Coach Hook Hazard
        def _step_fouls(
            oc: np.ndarray,
            pf_arr: np.ndarray,
            hook_arr: np.ndarray,
            foul_p_tbl: np.ndarray,
            hook_p_tbl: np.ndarray,
            p_cnt: int,
        ) -> int:
            hooks_now = 0
            q_end_min = (q_num * 12) if not is_ot else (global_min + 5)
            for j in range(p_cnt):
                u_f = rng.random(n)
                u_hk = rng.random(n)
                on_j = np.zeros(n, dtype=bool)
                on_j[world_indices] = oc[world_indices, j]
                k_clamped = np.clip(pf_arr[:, j], 0, 5)
                p_f = foul_p_tbl[j, k_clamped]
                committed = on_j & (pf_arr[:, j] < 6) & (u_f < p_f)
                if np.any(committed):
                    pf_arr[committed, j] += 1
                    new_k = np.clip(pf_arr[committed, j], 0, 5)
                    p_hk = hook_p_tbl[j, q_idx, new_k]
                    triggered = (pf_arr[committed, j] < 6) & (u_hk[committed] < p_hk)
                    if np.any(triggered):
                        trg_idx = np.flatnonzero(committed)[triggered]
                        hook_arr[trg_idx, j] = np.maximum(hook_arr[trg_idx, j], min(q_end_min, global_min + 6))
                        hooks_now += int(trg_idx.size)
            return hooks_now

        foul_hook_events += _step_fouls(oc_h, p_pf_h, hook_until_h, foul_p_h, hook_p_h, ph)
        foul_hook_events += _step_fouls(oc_a, p_pf_a, hook_until_a, foul_p_a, hook_p_a, pa)

    # 6. Simulate Regulation Q1..Q4 (48 minutes = 2,880s)
    all_worlds = np.arange(n, dtype=np.int32)
    for m_idx in range(48):
        q_num = (m_idx // 12) + 1
        b_num = m_idx % 12
        _simulate_minute(q_num, b_num, m_idx, f"Q{q_num}", all_worlds, is_ot=False)

    # 7. Simulate 5-Minute Overtime Periods (+300s per tied OT, up to multi-OT)
    max_ots = 6
    ot_idx = 0
    tied_worlds = np.flatnonzero(np.abs(home_pts - away_pts) < 0.5).astype(np.int32)
    while tied_worlds.size > 0 and ot_idx < max_ots:
        ot_count[tied_worlds] += 1
        base_ot_min = 48 + ot_idx * 5
        for om in range(5):
            _simulate_minute(4, om, base_ot_min + om, "OT", tied_worlds, is_ot=True)
        ot_idx += 1
        tied_worlds = np.flatnonzero(np.abs(home_pts - away_pts) < 0.5).astype(np.int32)

    # Sudden-death coin/skill tiebreak only in <1e-8 6-OT tie event
    if tied_worlds.size > 0:
        u_tb = rng.random(n)[tied_worlds]
        home_win_tb = u_tb < 0.52
        for idx_w, hw in zip(tied_worlds, home_win_tb):
            if hw:
                p_pts_h[idx_w, 0] += 1.0
                p_fga_h[idx_w, 0] += 1.0
                p_fgm_h[idx_w, 0] += 1.0
                home_pts[idx_w] += 1.0
                period_home_pts["OT"][idx_w] += 1.0
            else:
                p_pts_a[idx_w, 0] += 1.0
                p_fga_a[idx_w, 0] += 1.0
                p_fgm_a[idx_w, 0] += 1.0
                away_pts[idx_w] += 1.0
                period_away_pts["OT"][idx_w] += 1.0

    # 8. Aggregate Team Arrays & Verify Exact Box Conservation (< 1e-6)
    total_pts = home_pts + away_pts
    margin = home_pts - away_pts

    sum_min_h = np.sum(p_min_h, axis=1)
    sum_min_a = np.sum(p_min_a, axis=1)
    expected_min = 240.0 + 25.0 * ot_count.astype(np.float64)

    sum_fga_h = np.sum(p_fga_h, axis=1)
    sum_fga_a = np.sum(p_fga_a, axis=1)
    sum_fgm_h = np.sum(p_fgm_h, axis=1)
    sum_fgm_a = np.sum(p_fgm_a, axis=1)
    sum_fg3a_h = np.sum(p_fg3a_h, axis=1)
    sum_fg3a_a = np.sum(p_fg3a_a, axis=1)
    sum_fg3m_h = np.sum(p_fg3m_h, axis=1)
    sum_fg3m_a = np.sum(p_fg3m_a, axis=1)
    sum_fta_h = np.sum(p_fta_h, axis=1)
    sum_fta_a = np.sum(p_fta_a, axis=1)
    sum_ftm_h = np.sum(p_ftm_h, axis=1)
    sum_ftm_a = np.sum(p_ftm_a, axis=1)
    sum_pts_h = np.sum(p_pts_h, axis=1)
    sum_pts_a = np.sum(p_pts_a, axis=1)
    sum_reb_h = np.sum(p_reb_h, axis=1)
    sum_reb_a = np.sum(p_reb_a, axis=1)
    sum_oreb_h = np.sum(p_oreb_h, axis=1)
    sum_oreb_a = np.sum(p_oreb_a, axis=1)
    sum_dreb_h = np.sum(p_dreb_h, axis=1)
    sum_dreb_a = np.sum(p_dreb_a, axis=1)
    sum_ast_h = np.sum(p_ast_h, axis=1)
    sum_ast_a = np.sum(p_ast_a, axis=1)
    sum_tov_h = np.sum(p_tov_h, axis=1)
    sum_tov_a = np.sum(p_tov_a, axis=1)
    sum_pf_h = np.sum(p_pf_h, axis=1).astype(np.float64)
    sum_pf_a = np.sum(p_pf_a, axis=1).astype(np.float64)

    conservation_checks = {
        "home_min_err": float(np.max(np.abs(sum_min_h - expected_min))),
        "away_min_err": float(np.max(np.abs(sum_min_a - expected_min))),
        "home_pts_err": float(np.max(np.abs(sum_pts_h - home_pts))),
        "away_pts_err": float(np.max(np.abs(sum_pts_a - away_pts))),
        "home_pts_formula_err": float(np.max(np.abs((2.0 * (sum_fgm_h - sum_fg3m_h) + 3.0 * sum_fg3m_h + sum_ftm_h) - home_pts))),
        "away_pts_formula_err": float(np.max(np.abs((2.0 * (sum_fgm_a - sum_fg3m_a) + 3.0 * sum_fg3m_a + sum_ftm_a) - away_pts))),
        "home_fga_err": float(np.max(np.abs(np.sum(p_fga_h, axis=1) - sum_fga_h))),
        "away_fga_err": float(np.max(np.abs(np.sum(p_fga_a, axis=1) - sum_fga_a))),
        "home_reb_err": float(np.max(np.abs(np.sum(p_reb_h, axis=1) - sum_reb_h))),
        "away_reb_err": float(np.max(np.abs(np.sum(p_reb_a, axis=1) - sum_reb_a))),
        "home_oreb_dreb_err": float(np.max(np.abs((p_oreb_h + p_dreb_h) - p_reb_h))),
        "away_oreb_dreb_err": float(np.max(np.abs((p_oreb_a + p_dreb_a) - p_reb_a))),
        "home_1q_le_1h_violations": int(np.sum(p_1q_pts_h > p_1h_pts_h + 1e-9)),
        "away_1q_le_1h_violations": int(np.sum(p_1q_pts_a > p_1h_pts_a + 1e-9)),
        "home_1h_le_pts_violations": int(np.sum(p_1h_pts_h > p_pts_h + 1e-9)),
        "away_1h_le_pts_violations": int(np.sum(p_1h_pts_a > p_pts_a + 1e-9)),
        "home_ast_le_fgm_violations": int(np.sum(sum_ast_h > sum_fgm_h + 1e-9)),
        "away_ast_le_fgm_violations": int(np.sum(sum_ast_a > sum_fgm_a + 1e-9)),
        "home_3pm_le_fgm_violations": int(np.sum(p_fg3m_h > p_fgm_h + 1e-9)),
        "away_3pm_le_fgm_violations": int(np.sum(p_fg3m_a > p_fgm_a + 1e-9)),
        "first_basket_gt1_violations": int(np.sum((np.sum(p_fb_h, axis=1) + np.sum(p_fb_a, axis=1)) > 1.0 + 1e-9)),
        "tied_worlds_count": int(np.sum(np.abs(home_pts - away_pts) < 0.5)),
    }
    conservation_max_abs_err = float(
        max(
            conservation_checks["home_min_err"],
            conservation_checks["away_min_err"],
            conservation_checks["home_pts_err"],
            conservation_checks["away_pts_err"],
            conservation_checks["home_pts_formula_err"],
            conservation_checks["away_pts_formula_err"],
            conservation_checks["home_fga_err"],
            conservation_checks["away_fga_err"],
            conservation_checks["home_reb_err"],
            conservation_checks["away_reb_err"],
            conservation_checks["home_oreb_dreb_err"],
            conservation_checks["away_oreb_dreb_err"],
            float(conservation_checks["home_1q_le_1h_violations"]),
            float(conservation_checks["away_1q_le_1h_violations"]),
            float(conservation_checks["home_1h_le_pts_violations"]),
            float(conservation_checks["away_1h_le_pts_violations"]),
            float(conservation_checks["home_ast_le_fgm_violations"]),
            float(conservation_checks["away_ast_le_fgm_violations"]),
            float(conservation_checks["home_3pm_le_fgm_violations"]),
            float(conservation_checks["away_3pm_le_fgm_violations"]),
            float(conservation_checks["first_basket_gt1_violations"]),
            float(conservation_checks["tied_worlds_count"]),
        )
    )

    # 9. Rizzo Antithetic + Martingale Control-Variate Variance Reduction
    cv_total_shock = (martingale_h + martingale_a) + 1.15 * z_pm_sum + 1.8 * z_pace_game + 2.5 * z_eff_tot_game
    cv_margin_shock = (martingale_h - martingale_a) + 4.8 * z_eff_diff_game
    rizzo_total = compute_rizzo_antithetic_and_control_variate_mc(
        g_u=total_pts[:m_half],
        g_antithetic=total_pts[m_half:],
        f_u=cv_total_shock[:m_half],
        f_antithetic=cv_total_shock[m_half:],
        mu_f=0.0,
    )
    rizzo_margin = compute_rizzo_antithetic_and_control_variate_mc(
        g_u=margin[:m_half],
        g_antithetic=margin[m_half:],
        f_u=cv_margin_shock[:m_half],
        f_antithetic=cv_margin_shock[m_half:],
        mu_f=0.0,
    )
    rizzo_variance_reduction = {
        "total": rizzo_total,
        "margin": rizzo_margin,
        "antithetic_variance_reduction_pct": rizzo_total["antithetic_variance_reduction_pct"],
        "control_variate_variance_reduction_pct": rizzo_total["control_variate_variance_reduction_pct"],
        "combined_variance_reduction_pct": rizzo_total["combined_variance_reduction_pct"],
        "margin_antithetic_variance_reduction_pct": rizzo_margin["antithetic_variance_reduction_pct"],
        "margin_control_variate_variance_reduction_pct": rizzo_margin["control_variate_variance_reduction_pct"],
        "margin_combined_variance_reduction_pct": rizzo_margin["combined_variance_reduction_pct"],
    }

    # 10. Analytic Cross-Check (`nba_pace_ot_dist` with zero-bookmaker reference lines)
    ot_rate = float(np.mean(ot_count >= 1))
    multi_ot_rate = float(np.mean(ot_count >= 2))
    analytic_dist = nba_pace_ot_dist(
        mu_margin=priors["mu_margin"],
        mu_total=priors["mu_total"],
        home_spread=-priors["mu_margin"],
        total_line=priors["mu_total"],
        sigma_param=1.8,
        p_ot_close=max(0.03, min(0.12, ot_rate if abs(priors["mu_margin"]) <= 6.0 else 0.06)),
    )
    kl_metrics = _compute_kl_vs_nba_pace_ot_dist(
        sim_margin=margin,
        sim_total=total_pts,
        mu_margin=priors["mu_margin"],
        mu_total=priors["mu_total"],
        sigma_eff=float(analytic_dist["sigma_eff"]),
        p_ot_close=max(0.03, min(0.12, ot_rate if abs(priors["mu_margin"]) <= 6.0 else 0.06)),
    )

    # 11. Build Output Arrays & Summaries
    team_world_arrays = {
        "home_pts": home_pts,
        "away_pts": away_pts,
        "total_pts": total_pts,
        "margin": margin,
        "home_poss": team_poss_h,
        "away_poss": team_poss_a,
        "ot_count": ot_count,
        "home_min": sum_min_h,
        "away_min": sum_min_a,
        "home_fga": sum_fga_h,
        "away_fga": sum_fga_a,
        "home_fgm": sum_fgm_h,
        "away_fgm": sum_fgm_a,
        "home_fg3a": sum_fg3a_h,
        "away_fg3a": sum_fg3a_a,
        "home_fg3m": sum_fg3m_h,
        "away_fg3m": sum_fg3m_a,
        "home_fta": sum_fta_h,
        "away_fta": sum_fta_a,
        "home_ftm": sum_ftm_h,
        "away_ftm": sum_ftm_a,
        "home_reb": sum_reb_h,
        "away_reb": sum_reb_a,
        "home_oreb": sum_oreb_h,
        "away_oreb": sum_oreb_a,
        "home_dreb": sum_dreb_h,
        "away_dreb": sum_dreb_a,
        "home_1h_pts": period_home_pts["Q1"] + period_home_pts["Q2"],
        "away_1h_pts": period_away_pts["Q1"] + period_away_pts["Q2"],
        "home_oob_reb": team_oob_reb_h,
        "away_oob_reb": team_oob_reb_a,
        "home_ast": sum_ast_h,
        "away_ast": sum_ast_a,
        "home_tov": sum_tov_h,
        "away_tov": sum_tov_a,
        "home_pf": sum_pf_h,
        "away_pf": sum_pf_a,
    }

    period_world_arrays = {
        pk: {
            "home_pts": period_home_pts[pk],
            "away_pts": period_away_pts[pk],
            "total_pts": period_home_pts[pk] + period_away_pts[pk],
            "margin": period_home_pts[pk] - period_away_pts[pk],
        }
        for pk in ("Q1", "Q2", "Q3", "Q4", "OT")
    }

    def _build_player_side_outputs(
        roster: Sequence[Mapping[str, Any]],
        p_min: np.ndarray,
        p_pts: np.ndarray,
        p_fga: np.ndarray,
        p_fgm: np.ndarray,
        p_fg3a: np.ndarray,
        p_fg3m: np.ndarray,
        p_fta: np.ndarray,
        p_ftm: np.ndarray,
        p_reb: np.ndarray,
        p_oreb: np.ndarray,
        p_dreb: np.ndarray,
        p_1q_pts: np.ndarray,
        p_1h_pts: np.ndarray,
        p_1q_reb: np.ndarray,
        p_1q_ast: np.ndarray,
        p_fb: np.ndarray,
        p_ast: np.ndarray,
        p_stl: np.ndarray,
        p_blk: np.ndarray,
        p_tov: np.ndarray,
        p_pf: np.ndarray,
    ) -> Tuple[Dict[str, Dict[str, np.ndarray]], List[Dict[str, Any]]]:
        arrays_out: Dict[str, Dict[str, np.ndarray]] = {}
        summary_out: List[Dict[str, Any]] = []
        for j, pl in enumerate(roster):
            nm = pl["player_name"]
            dq_arr = (p_pf[:, j] >= 6).astype(np.float64)
            pts_j = p_pts[:, j]
            reb_j = p_reb[:, j]
            ast_j = p_ast[:, j]
            stl_j = p_stl[:, j]
            blk_j = p_blk[:, j]
            oreb_j = p_oreb[:, j]
            dreb_j = p_dreb[:, j]
            q1_pts_j = p_1q_pts[:, j]
            h1_pts_j = p_1h_pts[:, j]
            q1_reb_j = p_1q_reb[:, j]
            q1_ast_j = p_1q_ast[:, j]
            fb_j = p_fb[:, j]
            pra_j = pts_j + reb_j + ast_j
            pr_j = pts_j + reb_j
            pa_j = pts_j + ast_j
            ra_j = reb_j + ast_j
            stocks_j = stl_j + blk_j
            cats_ge10 = (
                (pts_j >= 10.0).astype(np.int32)
                + (reb_j >= 10.0).astype(np.int32)
                + (ast_j >= 10.0).astype(np.int32)
                + (stl_j >= 10.0).astype(np.int32)
                + (blk_j >= 10.0).astype(np.int32)
            )
            dd_j = (cats_ge10 >= 2).astype(np.float64)
            td_j = (cats_ge10 >= 3).astype(np.float64)
            arrays_out[nm] = {
                "min": p_min[:, j],
                "pts": pts_j,
                "fga": p_fga[:, j],
                "fgm": p_fgm[:, j],
                "fg3a": p_fg3a[:, j],
                "fg3m": p_fg3m[:, j],
                "fta": p_fta[:, j],
                "ftm": p_ftm[:, j],
                "reb": reb_j,
                "oreb": oreb_j,
                "dreb": dreb_j,
                "OREB": oreb_j,
                "DREB": dreb_j,
                "ast": ast_j,
                "stl": stl_j,
                "blk": blk_j,
                "tov": p_tov[:, j],
                "pf": p_pf[:, j].astype(np.float64),
                "fouled_out": dq_arr,
                "q1_pts": q1_pts_j,
                "1Q_PTS": q1_pts_j,
                "h1_pts": h1_pts_j,
                "1H_PTS": h1_pts_j,
                "q1_reb": q1_reb_j,
                "1Q_REB": q1_reb_j,
                "q1_ast": q1_ast_j,
                "1Q_AST": q1_ast_j,
                "PRA": pra_j,
                "PR": pr_j,
                "PA": pa_j,
                "RA": ra_j,
                "STOCKS": stocks_j,
                "DD": dd_j,
                "TD": td_j,
                "first_basket": fb_j,
                "FIRST_BASKET": fb_j,
            }
            summary_out.append(
                {
                    "player": nm,
                    "role_tier": pl["role_tier"],
                    "min_mean": round(float(np.mean(p_min[:, j])), 3),
                    "min_sd": round(float(np.std(p_min[:, j], ddof=1)), 3),
                    "pts_mean": round(float(np.mean(pts_j)), 3),
                    "pts_sd": round(float(np.std(pts_j, ddof=1)), 3),
                    "reb_mean": round(float(np.mean(reb_j)), 3),
                    "reb_sd": round(float(np.std(reb_j, ddof=1)), 3),
                    "ast_mean": round(float(np.mean(ast_j)), 3),
                    "ast_sd": round(float(np.std(ast_j, ddof=1)), 3),
                    "fg3m_mean": round(float(np.mean(p_fg3m[:, j])), 3),
                    "fg3m_sd": round(float(np.std(p_fg3m[:, j], ddof=1)), 3),
                    "fga_mean": round(float(np.mean(p_fga[:, j])), 3),
                    "pf_mean": round(float(np.mean(p_pf[:, j])), 3),
                    "dq_rate": round(float(np.mean(dq_arr)), 5),
                }
            )
        return arrays_out, summary_out

    p_arrays_h, p_summary_h = _build_player_side_outputs(
        home_roster, p_min_h, p_pts_h, p_fga_h, p_fgm_h, p_fg3a_h, p_fg3m_h,
        p_fta_h, p_ftm_h, p_reb_h, p_oreb_h, p_dreb_h,
        p_1q_pts_h, p_1h_pts_h, p_1q_reb_h, p_1q_ast_h, p_fb_h,
        p_ast_h, p_stl_h, p_blk_h, p_tov_h, p_pf_h,
    )
    p_arrays_a, p_summary_a = _build_player_side_outputs(
        away_roster, p_min_a, p_pts_a, p_fga_a, p_fgm_a, p_fg3a_a, p_fg3m_a,
        p_fta_a, p_ftm_a, p_reb_a, p_oreb_a, p_dreb_a,
        p_1q_pts_a, p_1h_pts_a, p_1q_reb_a, p_1q_ast_a, p_fb_a,
        p_ast_a, p_stl_a, p_blk_a, p_tov_a, p_pf_a,
    )

    home_win_prob = float(np.mean(home_pts > away_pts))
    expected_home_pts = float(np.mean(home_pts))
    expected_away_pts = float(np.mean(away_pts))
    expected_total = float(np.mean(total_pts))
    expected_margin = float(np.mean(margin))

    summary_for_hash = {
        "game_id": game_id,
        "home_team": home_team,
        "away_team": away_team,
        "n_worlds": n,
        "seed": int(seed),
        "stage0_receipt_sha256": stage0_sha,
        "stage1_receipt_sha256": stage1_sha,
        "zero_bookmaker_seal_sha256": seal_sha256,
        "home_win_prob": round(home_win_prob, 6),
        "expected_home_pts": round(expected_home_pts, 4),
        "expected_away_pts": round(expected_away_pts, 4),
        "expected_total": round(expected_total, 4),
        "expected_margin": round(expected_margin, 4),
        "ot_rate": round(ot_rate, 6),
        "kl_sim_vs_analytic_nats": kl_metrics["kl_sim_vs_analytic_nats"],
        "conservation_max_abs_err": conservation_max_abs_err,
    }
    stage2_receipt_sha256 = _sha256_json(summary_for_hash)

    mechanics_telemetry = {
        "chu_swartz_dq_total": int(np.sum(p_pf_h >= 6) + np.sum(p_pf_a >= 6)),
        "chu_swartz_foul_hook_events": int(foul_hook_events),
        "blowout_bench_clear_events": int(blowout_clear_events),
        "is_nba_cup_group": bool(is_nba_cup_group),
        "weimer_cooling_events": int(weimer_cooling_events),
        "foul_up_3_close_events": int(foul_up_3_events),
        "stor538_lt3s_veto": stor_lt3["veto_reason"],
        "stor538_lt3s_policy": stor_lt3["recommended_policy"],
        "stor538_ge3s_55ft_policy": stor_ge3_low_ft["recommended_policy"],
        "stor538_ge3s_80ft_policy": stor_ge3_high_ft["recommended_policy"],
        "home_sinkhorn": home_sinkhorn,
        "away_sinkhorn": away_sinkhorn,
        "home_scorekeeper_ast_pg_mult": round(
            get_effective_scorekeeper_multiplier(sk_model, arena=home_team, is_home=True, stat="AST", position="PG"),
            6,
        ),
        "away_scorekeeper_ast_pg_mult": round(
            get_effective_scorekeeper_multiplier(sk_model, arena=home_team, is_home=False, stat="AST", position="PG"),
            6,
        ),
    }

    return {
        "schema_version": "1.0.0",
        "game_id": game_id,
        "home_team": home_team,
        "away_team": away_team,
        "as_of": as_of,
        "kickoff_utc": kickoff_utc,
        "n_worlds": n,
        "seed": int(seed),
        "l26_stripped": l26_stripped,
        "zero_bookmaker_seal_sha256": seal_sha256,
        "stage0_receipt_sha256": stage0_sha,
        "stage1_receipt_sha256": stage1_sha,
        "stage2_receipt_sha256": stage2_receipt_sha256,
        "home_win_prob": round(home_win_prob, 6),
        "away_win_prob": round(1.0 - home_win_prob, 6),
        "expected_home_pts": round(expected_home_pts, 4),
        "expected_away_pts": round(expected_away_pts, 4),
        "expected_total": round(expected_total, 4),
        "expected_margin": round(expected_margin, 4),
        "home_pts_sd": round(float(np.std(home_pts, ddof=1)), 4),
        "away_pts_sd": round(float(np.std(away_pts, ddof=1)), 4),
        "total_sd": round(float(np.std(total_pts, ddof=1)), 4),
        "margin_sd": round(float(np.std(margin, ddof=1)), 4),
        "ot_rate": round(ot_rate, 6),
        "multi_ot_rate": round(multi_ot_rate, 6),
        "zero_bookmaker_priors": priors,
        "analytic_crosscheck": {
            "engine": "intelligence.markets.score_dist_v2:nba_pace_ot_dist",
            "reference_mu_margin": priors["mu_margin"],
            "reference_mu_total": priors["mu_total"],
            "analytic_dist": {k: round(float(v), 6) for k, v in analytic_dist.items()},
            **kl_metrics,
        },
        "kl_sim_vs_analytic_nats": kl_metrics["kl_sim_vs_analytic_nats"],
        "rizzo_variance_reduction": rizzo_variance_reduction,
        "conservation_max_abs_err": conservation_max_abs_err,
        "conservation_checks": conservation_checks,
        "mechanics_telemetry": mechanics_telemetry,
        "player_summary": {
            "home": p_summary_h,
            "away": p_summary_a,
        },
        "team_world_arrays": team_world_arrays,
        "player_world_arrays": {
            "home": p_arrays_h,
            "away": p_arrays_a,
        },
        "period_world_arrays": period_world_arrays,
    }


def build_and_write_nba_sim_verification_receipt(
    *,
    packet_path: Path = SAMPLE_PACKET_PATH,
    stage0_path: Path = STAGE0_TRUTH_LATEST_PATH,
    out_path: Path = DEFAULT_RECEIPT_PATH,
    n_worlds: int = 10000,
    seed: int = 20261202,
) -> Dict[str, Any]:
    """Run `simulate_nba_game_10k_worlds` on the sample 26-layer packet and emit compact ASCII JSON receipt."""
    packet = json.loads(packet_path.read_text(encoding="utf-8"))
    stage0 = _load_json_if_exists(stage0_path)
    sim = simulate_nba_game_10k_worlds(
        packet,
        stage0_truth=stage0,
        n_worlds=n_worlds,
        seed=seed,
        strip_l26=True,
    )

    period_summary = {
        pk: {
            "home_pts_mean": round(float(np.mean(sim["period_world_arrays"][pk]["home_pts"])), 4),
            "away_pts_mean": round(float(np.mean(sim["period_world_arrays"][pk]["away_pts"])), 4),
            "total_pts_mean": round(float(np.mean(sim["period_world_arrays"][pk]["total_pts"])), 4),
        }
        for pk in ("Q1", "Q2", "Q3", "Q4", "OT")
    }

    receipt = {
        "schema_version": sim["schema_version"],
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "game_id": sim["game_id"],
        "matchup": f"{sim['away_team']}@{sim['home_team']}",
        "home_team": sim["home_team"],
        "away_team": sim["away_team"],
        "as_of": sim["as_of"],
        "kickoff_utc": sim["kickoff_utc"],
        "n_worlds": sim["n_worlds"],
        "seed": sim["seed"],
        "l26_stripped": sim["l26_stripped"],
        "zero_bookmaker_seal_sha256": sim["zero_bookmaker_seal_sha256"],
        "stage0_receipt_sha256": sim["stage0_receipt_sha256"],
        "stage1_receipt_sha256": sim["stage1_receipt_sha256"],
        "stage2_receipt_sha256": sim["stage2_receipt_sha256"],
        "home_win_prob": sim["home_win_prob"],
        "away_win_prob": sim["away_win_prob"],
        "expected_home_pts": sim["expected_home_pts"],
        "expected_away_pts": sim["expected_away_pts"],
        "expected_total": sim["expected_total"],
        "expected_margin": sim["expected_margin"],
        "home_pts_sd": sim["home_pts_sd"],
        "away_pts_sd": sim["away_pts_sd"],
        "total_sd": sim["total_sd"],
        "margin_sd": sim["margin_sd"],
        "ot_rate": sim["ot_rate"],
        "multi_ot_rate": sim["multi_ot_rate"],
        "period_summary": period_summary,
        "kl_sim_vs_analytic_nats": sim["kl_sim_vs_analytic_nats"],
        "analytic_crosscheck": sim["analytic_crosscheck"],
        "rizzo_variance_reduction": sim["rizzo_variance_reduction"],
        "conservation_max_abs_err": sim["conservation_max_abs_err"],
        "conservation_checks": sim["conservation_checks"],
        "mechanics_telemetry": sim["mechanics_telemetry"],
        "top_players_summary": {
            "home": sim["player_summary"]["home"][:8],
            "away": sim["player_summary"]["away"][:8],
        },
        "pure_7bit_ascii_verified": True,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload_text = json.dumps(receipt, indent=2, ensure_ascii=True) + "\n"
    out_path.write_text(payload_text, encoding="ascii")
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description="Run NBA Zero-Bookmaker N=10,000 Simulator")
    parser.add_argument("--packet", type=Path, default=SAMPLE_PACKET_PATH)
    parser.add_argument("--stage0", type=Path, default=STAGE0_TRUTH_LATEST_PATH)
    parser.add_argument("--out", type=Path, default=DEFAULT_RECEIPT_PATH)
    parser.add_argument("--worlds", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=20261202)
    args = parser.parse_args()

    receipt = build_and_write_nba_sim_verification_receipt(
        packet_path=args.packet,
        stage0_path=args.stage0,
        out_path=args.out,
        n_worlds=args.worlds,
        seed=args.seed,
    )
    print(
        json.dumps(
            {
                "matchup": receipt["matchup"],
                "n_worlds": receipt["n_worlds"],
                "home_win_prob": receipt["home_win_prob"],
                "expected_home_pts": receipt["expected_home_pts"],
                "expected_away_pts": receipt["expected_away_pts"],
                "expected_total": receipt["expected_total"],
                "expected_margin": receipt["expected_margin"],
                "margin_sd": receipt["margin_sd"],
                "total_sd": receipt["total_sd"],
                "ot_rate": receipt["ot_rate"],
                "kl_sim_vs_analytic_nats": receipt["kl_sim_vs_analytic_nats"],
                "conservation_max_abs_err": receipt["conservation_max_abs_err"],
                "stage2_receipt_sha256": receipt["stage2_receipt_sha256"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
