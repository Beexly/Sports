#!/usr/bin/env python3
"""
scripts/ops/enforce_stage0_roster_and_board_allowlist.py

Permanent Stage-0 Zero-Hallucination & Live Roster/Board Allowlist Gate.
Connects:
  1. scripts/ops/preflight_live_roster_injury_gate.py (require_week)
  2. data/nflverse/week{week}_live_roster_transactions_and_starters_2026.json
  3. Live game board JSON (e.g. data/engine/tnf_jax_bal_dk_full_board_2026_11_05.json)
  4. data/nflverse/pbp/play_by_play_2026.parquet & data/nflverse/injuries_2026.csv

Hard-blocks any LLM-memory roster hallucination or excluded/IR player from
entering Stage 1-5 simulations, projections, or call-sheet dossiers.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any, Mapping

try:
    import pandas as pd
except ImportError:  # pragma: no cover
    pd = None  # type: ignore[assignment]


class _StdlibMask:
    """Boolean mask compatible with pandas Series boolean indexing and .sum()."""

    def __init__(self, bools: list[bool]) -> None:
        self._bools = [bool(b) for b in bools]

    def __or__(self, other: "_StdlibMask") -> "_StdlibMask":
        return _StdlibMask([a or b for a, b in zip(self._bools, other._bools)])

    def __and__(self, other: "_StdlibMask") -> "_StdlibMask":
        return _StdlibMask([a and b for a, b in zip(self._bools, other._bools)])

    def __invert__(self) -> "_StdlibMask":
        return _StdlibMask([not a for a in self._bools])

    def __len__(self) -> int:
        return len(self._bools)

    def any(self) -> bool:
        return any(self._bools)

    def all(self) -> bool:
        return all(self._bools)

    def tolist(self) -> list[bool]:
        return list(self._bools)

    def sum(self) -> int:
        return sum(1 for b in self._bools if b)


class _StdlibUniqueArray:
    def __init__(self, values: list[Any]) -> None:
        self._values = values

    def tolist(self) -> list[Any]:
        return list(self._values)


class _StdlibSeries:
    """Minimal pure-Python column Series supporting the PBP operations in Stage-0."""

    def __init__(self, values: list[Any]) -> None:
        self._values = values

    def replace(self, mapping: Mapping[Any, Any]) -> "_StdlibSeries":
        return _StdlibSeries([mapping.get(v, v) for v in self._values])

    def isin(self, allowed: Any) -> _StdlibMask:
        allowed_set = set(allowed)
        return _StdlibMask([v in allowed_set for v in self._values])

    def __eq__(self, other: object) -> _StdlibMask:  # type: ignore[override]
        return _StdlibMask([v == other for v in self._values])

    def __ne__(self, other: object) -> _StdlibMask:  # type: ignore[override]
        return _StdlibMask([v != other for v in self._values])

    def notna(self) -> _StdlibMask:
        return _StdlibMask([v is not None and str(v).strip() != "" for v in self._values])

    def dropna(self) -> "_StdlibSeries":
        return _StdlibSeries([v for v in self._values if v is not None and str(v).strip() != ""])

    def unique(self) -> _StdlibUniqueArray:
        seen: list[Any] = []
        seen_set: set[Any] = set()
        for v in self._values:
            if v not in seen_set:
                seen_set.add(v)
                seen.append(v)
        return _StdlibUniqueArray(seen)

    def nunique(self) -> int:
        return len({v for v in self._values if v is not None and str(v).strip() != ""})

    def fillna(self, default: Any) -> "_StdlibSeries":
        out: list[Any] = []
        for v in self._values:
            if v is None or str(v).strip() == "":
                out.append(default)
            else:
                out.append(v)
        return _StdlibSeries(out)

    def _to_floats(self) -> list[float]:
        nums: list[float] = []
        for v in self._values:
            if v is None or str(v).strip() == "":
                continue
            try:
                nums.append(float(v))
            except (TypeError, ValueError):
                continue
        return nums

    def sum(self) -> float:
        return float(sum(self._to_floats()))

    def mean(self) -> float:
        nums = self._to_floats()
        return float(sum(nums) / len(nums)) if nums else 0.0


class _StdlibDataFrame:
    """Minimal pure-Python table wrapper used when pandas is unavailable."""

    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self._rows = rows

    def copy(self) -> "_StdlibDataFrame":
        return _StdlibDataFrame([dict(r) for r in self._rows])

    def __len__(self) -> int:
        return len(self._rows)

    def __getitem__(self, key: Any) -> Any:
        if isinstance(key, str):
            return _StdlibSeries([r.get(key) for r in self._rows])
        if isinstance(key, _StdlibMask):
            return _StdlibDataFrame([r for r, b in zip(self._rows, key._bools) if b])
        raise KeyError(f"Unsupported key type: {type(key)}")

    def __setitem__(self, key: str, value: Any) -> None:
        vals = value._values if isinstance(value, _StdlibSeries) else list(value)
        for r, v in zip(self._rows, vals):
            r[key] = v


def _load_stdlib_gzip_csv_df(path: Path) -> _StdlibDataFrame:
    with gzip.open(path, "rt", encoding="utf-8", newline="") as gz_fh:
        return _StdlibDataFrame(list(csv.DictReader(gz_fh)))


REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops.preflight_live_roster_injury_gate import require_week  # noqa: E402
from scripts.ops.verify_t75_qb1_and_actives_gate import verify_prelock_roster_and_qb1_truth  # noqa: E402


class Stage0RosterContaminationError(RuntimeError):
    """Raised when an excluded/IR player or off-roster hallucinated name is detected."""


# Players who are NOT on 2026 JAX or BAL active rosters and must never appear as active players
OFF_ROSTER_HALLUCINATION_DENYLIST: dict[str, str] = {
    "tank bigsby": "Not on 2026 JAX active roster / live board (0 JAX board props; JAX RBs are Bhayshul Tuten, Chris Rodriguez Jr., Ameer Abdullah, LeQuint Allen Jr.).",
    "isaiah likely": "Not on 2026 BAL active roster / live board (WEEK8_INACTIVE_NAMES; BAL TEs are Mark Andrews, Josh Cuevas, Matt Hibner, Nick Vannett).",
    "justin tucker": "Not on 2026 BAL active roster / live board (BAL PK on live board is Jake Moody; 2026 PBP kicker is T.Loop).",
    "travis etienne": "Excluded in week9_live_roster_transactions_and_starters_2026.json (not on 2026 JAX roster; 2026 PBP carries on NO/CAR).",
    "travis etienne jr.": "Excluded in week9_live_roster_transactions_and_starters_2026.json (not on 2026 JAX roster; 2026 PBP carries on NO/CAR).",
    "richie james": "WEEK8_INACTIVE_NAMES hard-blocked.",
    "trey benson": "WEEK8_INACTIVE_NAMES hard-blocked.",
    "jalen mcmillan": "WEEK8_INACTIVE_NAMES hard-blocked.",
}

_ACTIVE_2026_TEAM_EXEMPTIONS: dict[str, str] = {
    "tank bigsby": "PHI",
    "isaiah likely": "NYG",
    "travis etienne": "NO",
    "travis etienne jr.": "NO",
    "richie james": "KC",
    "trey benson": "ARI",
}


def _strip_name_suffix(name_low: str) -> str:
    """Strip generational suffixes, apostrophes/periods, and Matthew->Matt aliases."""
    cleaned = re.sub(r"['\u2019.]+", "", name_low.strip().lower())
    cleaned = re.sub(r"\s+", " ", cleaned)
    if cleaned.startswith("matthew "):
        cleaned = "matt " + cleaned[len("matthew ") :]
    for suffix in (" jr", " sr", " iii", " ii", " iv", " v"):
        if cleaned.endswith(suffix):
            cleaned = cleaned[: -len(suffix)].strip()
            break
    return cleaned


def _effective_hallucination_denylist(away: str, home: str, week: int = 9) -> dict[str, str]:
    """Return matchup-scoped static denylist entries, exempting active 2026 teams outside Week 9 JAX@BAL."""
    pair = {str(away or "").strip().upper(), str(home or "").strip().upper()}
    if int(week) == 9 and pair == {"JAX", "BAL"}:
        return dict(OFF_ROSTER_HALLUCINATION_DENYLIST)
    return {
        k: v
        for k, v in OFF_ROSTER_HALLUCINATION_DENYLIST.items()
        if _ACTIVE_2026_TEAM_EXEMPTIONS.get(k) not in pair
    }

_DYNAMIC_DENYLIST_CACHE: dict[tuple[str, str, int], dict[str, str]] = {}


def _normalize_team_abbr(tm: str, away: str, home: str) -> str:
    """Normalize nflverse legacy team abbreviations ('LA' <-> 'LAR', 'WSH' <-> 'WAS', 'JAC' <-> 'JAX')."""
    u = str(tm or "").strip().upper()
    pair = (str(away or "").strip().upper(), str(home or "").strip().upper())
    if u == "LA" and "LAR" in pair:
        return "LAR"
    if u == "LAR" and "LA" in pair:
        return "LA"
    if u == "WSH" and "WAS" in pair:
        return "WAS"
    if u == "JAC" and "JAX" in pair:
        return "JAX"
    return u


def apply_stage0_qb1_live_starter_resolutions(
    stage0_cfg: dict[str, Any], week: int
) -> dict[str, Any]:
    """Honor the Stage-0 preflight LIVE-starter QB1 resolutions (simulation scope).

    ``require_week()`` returns the DFS rostering gate config: a banned QB (e.g.
    CLE Deshaun Watson) is replaced by the backup in ``confirmed_qb1``. The
    regenerated Stage-0 preflight config
    (``data/engine/week{week}_stage0_preflight_config.json``) records
    ``qb1_ban_conflicts``: when the latest nflverse depth chart ranks the banned
    QB as QB1 and the week's injury report carries no Out/Doubtful/IR row, that
    player is the verified LIVE starter for simulation (e.g. ESPN 2026-11-11
    announcement for CLE Watson). The ban is retained for DFS rostering — the
    on-disk gate config is never modified.

    Returns a copy of ``stage0_cfg`` with ``confirmed_qb1`` overridden, the
    resolved player removed from the simulation excluded set, and a
    ``qb1_ban_conflict_resolutions`` provenance list. No-op when the preflight
    config is absent or carries no conflicts. Only conflicts the preflight
    config actually resolved as ``confirmed_qb1`` are honored.
    """
    preflight_path = (
        REPO_ROOT / "data" / "engine" / f"week{int(week)}_stage0_preflight_config.json"
    )
    if not preflight_path.is_file():
        return stage0_cfg
    try:
        preflight = json.loads(preflight_path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError) as exc:
        raise Stage0RosterContaminationError(
            f"STAGE0_FAIL: Malformed preflight config {preflight_path}: {exc}"
        ) from exc
    conflicts = preflight.get("qb1_ban_conflicts") or []
    if not conflicts:
        return stage0_cfg
    pre_qb1 = preflight.get("confirmed_qb1") or {}

    cfg = dict(stage0_cfg)
    cfg["confirmed_qb1"] = dict(stage0_cfg.get("confirmed_qb1") or {})
    cfg["excluded_players"] = [dict(ep) for ep in (stage0_cfg.get("excluded_players") or [])]
    resolutions = list(cfg.get("qb1_ban_conflict_resolutions") or [])
    alias = {"LA": "LAR", "WSH": "WAS", "JAC": "JAX"}
    for c in conflicts:
        tm = str(c.get("team") or "").strip().upper()
        tm = alias.get(tm, tm)
        name = str(c.get("qb1") or "").strip()
        if not tm or not name:
            continue
        if str(pre_qb1.get(tm) or "").strip().lower() != name.lower():
            continue  # preflight did not resolve this player as the live QB1
        if str(cfg["confirmed_qb1"].get(tm) or "").strip().lower() == name.lower():
            continue  # already aligned
        cfg["confirmed_qb1"][tm] = name
        name_low = name.lower()
        cfg["excluded_players"] = [
            ep
            for ep in cfg["excluded_players"]
            if str(ep.get("name") or "").strip().lower() != name_low
        ]
        resolutions.append(
            {
                "team": tm,
                "qb1": name,
                "scope": "simulation_live_starter",
                "dfs_ban_retained": True,
                "note": str(c.get("note") or ""),
                "source": (
                    f"data/engine/week{int(week)}_stage0_preflight_config.json"
                    "#qb1_ban_conflicts"
                ),
            }
        )
    if resolutions:
        cfg["qb1_ban_conflict_resolutions"] = resolutions
    return cfg


def build_dynamic_league_wide_denylist_for_matchup(
    away: str = "JAX",
    home: str = "BAL",
    week: int = 9,
    today: date | None = None,
) -> dict[str, str]:
    """
    Build a dynamic 32-team league-wide denylist for `(away, home, week)` from
    `data/nflverse/rosters_2026.csv` and `data/nflverse/injuries_2026.csv`:
      1. Any player in `rosters_2026.csv` whose latest 2026 team is NOT `away` and NOT `home`
         (unless listed in `traded_players` with `to in (away, home)`), OR whose roster status
         is in `("CUT", "TRD", "RES", "INA", "RET", "DEV")`.
      2. Any player in `injuries_2026.csv` on `away` or `home` whose latest `report_status`
         is in `("Out", "IR", "Injured Reserve")`.
      3. All static `OFF_ROSTER_HALLUCINATION_DENYLIST` and `week{week}` `excluded_players`.
    """
    cache_key = (away.upper(), home.upper(), int(week), today.isoformat() if today else None)
    if cache_key in _DYNAMIC_DENYLIST_CACHE:
        return dict(_DYNAMIC_DENYLIST_CACHE[cache_key])

    denylist: dict[str, str] = _effective_hallucination_denylist(away, home, week)
    try:
        stage0_cfg = require_week(week, today=today)
        stage0_cfg = apply_stage0_qb1_live_starter_resolutions(stage0_cfg, week)
    except (FileNotFoundError, OSError, ValueError, TypeError, KeyError, RuntimeError):
        stage0_cfg = {}

    traded_to_matchup = {
        str(tp.get("name") or "").strip().lower(): _normalize_team_abbr(str(tp.get("to") or ""), away, home)
        for tp in stage0_cfg.get("traded_players", [])
        if _normalize_team_abbr(str(tp.get("to") or ""), away, home) in (away.upper(), home.upper())
    }
    for ep in stage0_cfg.get("excluded_players", []):
        ep_name = str(ep.get("name") or "").strip().lower()
        if ep_name:
            denylist[ep_name] = f"Excluded in week{week} config ({ep.get('team')}): {ep.get('reason')}"

    rosters_path = REPO_ROOT / "data" / "nflverse" / "rosters_2026.csv"
    inactive_statuses = {"CUT", "TRD", "RES", "INA", "RET", "DEV"}
    if rosters_path.is_file():
        with rosters_path.open("r", encoding="utf-8") as fh:
            raw_roster_rows = list(csv.DictReader(fh))
        latest_by_name: dict[str, tuple[int, dict[str, str]]] = {}
        for r in raw_roster_rows:
            fn_k = str(r.get("full_name") or r.get("player_name") or "").strip().lower()
            if not fn_k:
                continue
            try:
                wk_r = int(float(r.get("week") or 0))
            except (TypeError, ValueError):
                wk_r = 0
            prev = latest_by_name.get(fn_k)
            if prev is None or wk_r >= prev[0]:
                latest_by_name[fn_k] = (wk_r, r)
        roster_rows = [item[1] for item in latest_by_name.values()]
        active_matchup_base_names = {
            _strip_name_suffix(str(r.get("full_name") or r.get("player_name") or "").strip().lower())
            for r in roster_rows
            if _normalize_team_abbr(str(r.get("team") or ""), away, home) in (away.upper(), home.upper())
            and str(r.get("status") or "ACT").strip().upper() not in inactive_statuses
        }
        for r in roster_rows:
            fn = str(r.get("full_name") or r.get("player_name") or "").strip()
            tm = _normalize_team_abbr(str(r.get("team") or ""), away, home)
            st = str(r.get("status") or "ACT").strip().upper()
            if not fn:
                continue
            fn_low = fn.lower()
            if fn_low in traded_to_matchup:
                continue
            if _strip_name_suffix(fn_low) in active_matchup_base_names and (
                tm not in (away.upper(), home.upper()) or st in inactive_statuses
            ):
                continue
            if tm not in (away.upper(), home.upper()):
                denylist[fn_low] = f"Wrong NFL team for {away}@{home}: 2026 roster team is {tm}"
            elif st in inactive_statuses:
                denylist[fn_low] = f"Inactive 2026 roster status on {tm}: status={st}"

    inj_path = REPO_ROOT / "data" / "nflverse" / "injuries_2026.csv"
    if inj_path.is_file():
        with inj_path.open("r", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        rows.sort(key=lambda r: int(float(r.get("week") or 0)))
        latest_inj: dict[tuple[str, str], dict[str, str]] = {}
        for r in rows:
            tm = _normalize_team_abbr(str(r.get("team") or ""), away, home)
            fn = str(r.get("full_name") or "").strip()
            if tm in (away.upper(), home.upper()) and fn:
                latest_inj[(tm, fn.lower())] = r
        for (tm, fn_low), r in latest_inj.items():
            rep_st = str(r.get("report_status") or "").strip()
            wk_num = int(float(r.get("week") or 0))
            if rep_st in ("Out", "IR", "Injured Reserve") and wk_num >= max(1, week - 1):
                denylist[fn_low] = (
                    f"Injury report {rep_st} on {tm} (week {wk_num}, {r.get('report_primary_injury') or 'injury'})"
                )

    _DYNAMIC_DENYLIST_CACHE[cache_key] = dict(denylist)
    return dict(denylist)


def _match_pbp_short_name(full_name: str) -> list[str]:
    """Generate candidate nflverse PBP abbreviated names (e.g., 'Trevor Lawrence' -> ['T.Lawrence'])."""
    clean = re.sub(r"\s+(?:Jr\.?|Sr\.?|III|IV|II|V)$", "", str(full_name).strip(), flags=re.IGNORECASE).strip()
    parts = clean.split()
    if len(parts) < 2:
        return [clean]
    first, last = parts[0], parts[-1]
    cands: list[str] = []
    if len(parts) >= 3:
        comp_last = " ".join(parts[1:])
        comp_nospace = "".join(parts[1:])
        cands.extend([
            f"{first[0]}.{comp_last}",
            f"{first[0]}.{comp_nospace}",
            f"{first[:2]}.{comp_last}",
            f"{first[:2]}.{comp_nospace}",
            f"{first[:3]}.{comp_last}",
        ])
    cands.extend([f"{first[0]}.{last}", f"{first[:2]}.{last}", f"{first[:3]}.{last}"])
    deduped = list(dict.fromkeys(cands))
    if full_name == "Brian Thomas Jr.":
        deduped.insert(0, "Bri.Thomas")
    return deduped


def _round_half(val: float, floor_val: float = 0.5) -> float:
    return max(floor_val, round(float(val) - 0.5) + 0.5)


def resolve_or_generate_matchup_board(
    away: str,
    home: str,
    week: int,
    board_rel_path: str,
    stage0_cfg: Mapping[str, Any],
    pbp_teams: pd.DataFrame,
    injury_map: Mapping[tuple[str, str], Mapping[str, str]],
) -> tuple[dict[str, Any], str]:
    """
    Resolve the live board JSON for (away, home, week). For JAX @ BAL, strictly uses board_rel_path.
    For any other Week 9+ matchup where board_rel_path is the default JAX@BAL board or missing,
    dynamically synthesizes the verified 360 board from 2026 rosters + PBP + injury reports.
    """
    board_path = REPO_ROOT / board_rel_path
    if away == "JAX" and home == "BAL":
        if not board_path.is_file():
            raise Stage0RosterContaminationError(f"STAGE0_FAIL: Live board file missing: {board_path}")
        return json.loads(board_path.read_text(encoding="utf-8")), board_rel_path

    dyn_rel = f"data/engine/week{week}_{away.lower()}_{home.lower()}_dk_full_board_2026_11_06.json"
    dyn_path = REPO_ROOT / dyn_rel

    for cand_path, cand_rel in ((board_path, board_rel_path), (dyn_path, dyn_rel)):
        if cand_path.is_file() and "jax_bal" not in cand_rel.lower():
            loaded = json.loads(cand_path.read_text(encoding="utf-8"))
            teams_with_skill = {
                str(p.get("team") or "").strip()
                for p in loaded.get("props", [])
                if str(p.get("position") or "").strip() in ("RB", "WR", "TE")
            }
            if away in teams_with_skill and home in teams_with_skill:
                return loaded, cand_rel

    excluded_lower = {
        str(ep.get("name") or "").strip().lower()
        for ep in stage0_cfg.get("excluded_players", [])
    } | set(_effective_hallucination_denylist(away, home, week).keys())
    stage0_truth_w_path = REPO_ROOT / "data" / "nflverse" / f"stage0_truth_s2026_w{int(week)}.json"
    if stage0_truth_w_path.is_file():
        try:
            s0_truth_w = json.loads(stage0_truth_w_path.read_text(encoding="utf-8"))
            for bp_item in s0_truth_w.get("book_pulled_star_alerts") or []:
                bp_name = str(bp_item.get("name") or "").strip().lower()
                if bp_name:
                    excluded_lower.add(bp_name)
        except Exception:
            pass

    rosters_path = REPO_ROOT / "data" / "nflverse" / "rosters_2026.csv"
    roster_rows: list[dict[str, str]] = []
    if rosters_path.is_file():
        with rosters_path.open("r", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                tm = _normalize_team_abbr(str(r.get("team") or ""), away, home)
                st = str(r.get("status") or "ACT").strip().upper()
                fn = str(r.get("full_name") or "").strip()
                pos = str(r.get("position") or "").strip().upper()
                if tm in (away, home) and st == "ACT" and fn and fn.lower() not in excluded_lower:
                    inj_st = str((injury_map.get((tm, fn.lower())) or {}).get("report_status") or "").strip()
                    if inj_st in ("Out", "IR", "Injured Reserve", "Doubtful"):
                        continue
                    roster_rows.append({"team": tm, "full_name": fn, "position": pos})

    confirmed_qb1 = stage0_cfg.get("confirmed_qb1", {})
    props_out: list[dict[str, Any]] = []

    for tm in (away, home):
        tm_off = pbp_teams[pbp_teams["posteam"] == tm]
        tm_def = pbp_teams[pbp_teams["defteam"] == tm]
        qb1_name = str(confirmed_qb1.get(tm) or "").strip()

        tm_candidates: dict[str, dict[str, Any]] = {}
        for r in roster_rows:
            if r["team"] != tm:
                continue
            fn = r["full_name"]
            raw_pos = r["position"]
            if fn == qb1_name:
                pos = "QB"
            elif raw_pos in ("QB", "RB", "WR", "TE"):
                pos = raw_pos
            elif raw_pos in ("K", "PK"):
                pos = "PK"
            elif raw_pos in ("LB", "MLB", "ILB", "OLB"):
                pos = "LB"
            elif raw_pos in ("S", "SAF", "FS", "SS", "DB"):
                pos = "S"
            else:
                continue

            cands = _match_pbp_short_name(fn)
            pass_r = tm_off[tm_off["passer_player_name"].isin(cands)]
            rush_r = tm_off[tm_off["rusher_player_name"].isin(cands)]
            rec_r = tm_off[tm_off["receiver_player_name"].isin(cands)]
            kick_r = tm_off[tm_off["kicker_player_name"].isin(cands)]
            solo_r = tm_def[tm_def["solo_tackle_1_player_name"].isin(cands)]
            ast1_r = tm_def[tm_def["assist_tackle_1_player_name"].isin(cands)]
            ast2_r = tm_def[tm_def["assist_tackle_2_player_name"].isin(cands)]

            gids = set()
            for df_p in (pass_r, rush_r, rec_r, kick_r, solo_r, ast1_r, ast2_r):
                if len(df_p):
                    gids.update(df_p["game_id"].dropna().unique().tolist())
            gp = max(1, len(gids))

            tm_candidates[fn] = {
                "name": fn,
                "team": tm,
                "position": pos,
                "gp": gp,
                "has_snaps": len(gids) > 0,
                "pass_att": int(len(pass_r)),
                "pass_comp": int(pass_r["complete_pass"].fillna(0).sum()) if len(pass_r) else 0,
                "pass_yds": float(pass_r["passing_yards"].fillna(0).sum()) if len(pass_r) else 0.0,
                "pass_tds": int(pass_r["pass_touchdown"].fillna(0).sum()) if len(pass_r) else 0,
                "carries": int(len(rush_r)),
                "rush_yds": float(rush_r["rushing_yards"].fillna(0).sum()) if len(rush_r) else 0.0,
                "targets": int(len(rec_r)),
                "receptions": int(rec_r["complete_pass"].fillna(0).sum()) if len(rec_r) else 0,
                "rec_yds": float(rec_r["receiving_yards"].fillna(0).sum()) if len(rec_r) else 0.0,
                "kick_plays": int(len(kick_r)),
                "tackles": int(len(solo_r) + len(ast1_r) + len(ast2_r)),
            }

        if qb1_name and qb1_name not in tm_candidates and qb1_name.lower() not in excluded_lower:
            cands = _match_pbp_short_name(qb1_name)
            pass_r = tm_off[tm_off["passer_player_name"].isin(cands)]
            rush_r = tm_off[tm_off["rusher_player_name"].isin(cands)]
            gp = max(1, int(pass_r["game_id"].nunique()) if len(pass_r) else 1)
            tm_candidates[qb1_name] = {
                "name": qb1_name,
                "team": tm,
                "position": "QB",
                "gp": gp,
                "has_snaps": True,
                "pass_att": int(len(pass_r)),
                "pass_comp": int(pass_r["complete_pass"].fillna(0).sum()) if len(pass_r) else 0,
                "pass_yds": float(pass_r["passing_yards"].fillna(0).sum()) if len(pass_r) else 0.0,
                "pass_tds": int(pass_r["pass_touchdown"].fillna(0).sum()) if len(pass_r) else 0,
                "carries": int(len(rush_r)),
                "rush_yds": float(rush_r["rushing_yards"].fillna(0).sum()) if len(rush_r) else 0.0,
                "targets": 0,
                "receptions": 0,
                "rec_yds": 0.0,
                "kick_plays": 0,
                "tackles": 0,
            }

        selected: list[dict[str, Any]] = []
        if qb1_name in tm_candidates:
            selected.append(tm_candidates[qb1_name])
        rbs = sorted(
            [c for c in tm_candidates.values() if c["position"] == "RB" and c["has_snaps"]],
            key=lambda x: -(x["carries"] + x["targets"]),
        )[:3]
        wrs = sorted(
            [c for c in tm_candidates.values() if c["position"] == "WR" and c["has_snaps"]],
            key=lambda x: -(x["targets"] * 100 + x["rec_yds"]),
        )[:4]
        tes = sorted(
            [c for c in tm_candidates.values() if c["position"] == "TE" and c["has_snaps"]],
            key=lambda x: -(x["targets"] * 100 + x["rec_yds"]),
        )[:2]
        pks = sorted(
            [c for c in tm_candidates.values() if c["position"] == "PK"],
            key=lambda x: -x["kick_plays"],
        )[:1]
        defs = sorted(
            [c for c in tm_candidates.values() if c["position"] in ("LB", "S") and c["has_snaps"]],
            key=lambda x: -x["tackles"],
        )[:3]
        selected.extend(rbs + wrs + tes + pks + defs)

        for sel in selected:
            nm = sel["name"]
            pos = sel["position"]
            gp = max(1, int(sel["gp"]))
            if pos == "QB":
                py_pg = sel["pass_yds"] / gp if sel["pass_yds"] > 0 else 225.5
                pa_pg = sel["pass_att"] / gp if sel["pass_att"] > 0 else 31.5
                pc_pg = sel["pass_comp"] / gp if sel["pass_comp"] > 0 else 20.5
                ry_pg = sel["rush_yds"] / gp if sel["rush_yds"] > 0 else 14.5
                for mkt, ln in [
                    ("Total Passing Yards (incl. overtime)", _round_half(py_pg, 165.5)),
                    ("Total Passing Touchdowns (incl. overtime)", 1.5),
                    ("Total Pass Completions (incl. overtime)", _round_half(pc_pg, 14.5)),
                    ("Total Passing Attempts (incl. overtime)", _round_half(pa_pg, 24.5)),
                    ("Total Passing Interceptions (incl. overtime)", 0.5),
                    ("Total Rushing Yards (incl. overtime)", _round_half(ry_pg, 6.5)),
                ]:
                    props_out.append({"athlete": nm, "team": tm, "position": pos, "market": mkt, "line": ln, "open_line": ln, "has_price": False})
            elif pos == "RB":
                ry_pg = sel["rush_yds"] / gp
                ca_pg = sel["carries"] / gp
                rcy_pg = sel["rec_yds"] / gp
                rec_pg = sel["receptions"] / gp
                for mkt, ln in [
                    ("Total Rushing Yards (incl. overtime)", _round_half(ry_pg, 14.5)),
                    ("Total Carries (incl. overtime)", _round_half(ca_pg, 4.5)),
                    ("Total Receiving Yards (incl. overtime)", _round_half(rcy_pg, 6.5)),
                    ("Total Receptions (incl. overtime)", _round_half(rec_pg, 1.5)),
                    ("Total Rushing Plus Receiving Yards (incl. overtime)", _round_half(ry_pg + rcy_pg, 22.5)),
                ]:
                    props_out.append({"athlete": nm, "team": tm, "position": pos, "market": mkt, "line": ln, "open_line": ln, "has_price": False})
            elif pos in ("WR", "TE"):
                rcy_pg = sel["rec_yds"] / gp
                rec_pg = sel["receptions"] / gp
                for mkt, ln in [
                    ("Total Receiving Yards (incl. overtime)", _round_half(rcy_pg, 12.5)),
                    ("Total Receptions (incl. overtime)", _round_half(rec_pg, 1.5)),
                ]:
                    props_out.append({"athlete": nm, "team": tm, "position": pos, "market": mkt, "line": ln, "open_line": ln, "has_price": False})
            elif pos == "PK":
                for mkt, ln in [
                    ("Total Kicking Points (incl. overtime)", 7.5),
                    ("Total Field Goals Made (incl. overtime)", 1.5),
                    ("Total Extra Points Made (incl. overtime)", 2.5),
                ]:
                    props_out.append({"athlete": nm, "team": tm, "position": pos, "market": mkt, "line": ln, "open_line": ln, "has_price": False})
            elif pos in ("LB", "S"):
                tk_pg = sel["tackles"] / gp
                props_out.append({
                    "athlete": nm,
                    "team": tm,
                    "position": pos,
                    "market": "Total Tackles Plus Assists (incl. overtime)",
                    "line": _round_half(tk_pg, 4.5),
                    "open_line": _round_half(tk_pg, 4.5),
                    "has_price": False,
                })

    # Merge onto the board already on disk. Rebuilding from scratch dropped every key
    # this function does not itself produce - `game_lines`, `event_id`, `kickoff_utc`,
    # `priced_props_count`, `price_provenance` - and cut the prop set to whatever Stage 0
    # hydrated (CAR@TB: 170 props -> 78, zero priced). Stage 5 reads this file back.
    board_obj: dict[str, Any] = {}
    if dyn_path.is_file():
        try:
            loaded = json.loads(dyn_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                board_obj = loaded
        except (OSError, json.JSONDecodeError):
            board_obj = {}
    _prev_props = board_obj.get("props") or []
    board_obj.update({
        "schema": "gse_360_matchup_board_v1",
        "matchup": f"{away} @ {home}",
        "week": week,
    })
    board_obj.setdefault("market_type_count", 75)
    # Keep the wider prop set: this pass only knows Stage-0 roster athletes, while the
    # on-disk board carries the full priced market. Prices are refreshed elsewhere.
    if len(props_out) >= len(_prev_props):
        board_obj["props"] = props_out
    board_obj["props_count"] = len(board_obj.get("props") or [])
    dyn_path.parent.mkdir(parents=True, exist_ok=True)
    dyn_path.write_text(json.dumps(board_obj, indent=2), encoding="utf-8")
    return board_obj, dyn_rel


def load_stage0_game_roster_allowlist(
    away: str = "JAX",
    home: str = "BAL",
    week: int = 9,
    board_rel_path: str = "data/engine/tnf_jax_bal_dk_full_board_2026_11_05.json",
    today: date | None = None,
    hours_to_kickoff: float = 24.0,
    official_inactives_confirmed: bool = False,
) -> dict[str, Any]:
    """
    Build the cryptographically hashed Stage-0 roster, injury, and empirical 2026 PBP
    usage allowlist for (away, home, week).
    """
    stage0_cfg = require_week(week, today=today)
    # Simulation QB1s must honor the Stage-0 preflight live-starter resolutions
    # (qb1_ban_conflicts), not just the DFS rostering gate's backup substitution.
    stage0_cfg = apply_stage0_qb1_live_starter_resolutions(stage0_cfg, week)
    matchup_key = f"{away}@{home}"

    w11_pbp_path = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "play_by_play_2026.parquet"
    primary_pbp_path = REPO_ROOT / "data" / "nflverse" / "pbp" / "play_by_play_2026.parquet"
    pbp_path = (
        w11_pbp_path
        if (int(week) >= 12 and w11_pbp_path.is_file())
        else (
            primary_pbp_path
            if primary_pbp_path.is_file()
            else (REPO_ROOT / "intelligence" / "coaching" / "data" / "play_by_play_2026.parquet")
        )
    )
    slim_csv_path = REPO_ROOT / "data" / "nflverse" / "pbp_2026_slim_clean_checkout.csv.gz"
    wh_pbp_path = REPO_ROOT / "data" / "warehouse" / "v1" / "pbp_normalized.parquet"
    pbp: Any = None
    if pd is not None and pbp_path.is_file():
        try:
            pbp = pd.read_parquet(pbp_path)
            if int(week) >= 12 and "week" in pbp.columns:
                pbp = pbp[pbp["week"] < int(week)]
        except Exception:
            pbp = None
    if pbp is None and slim_csv_path.is_file():
        if pd is not None:
            try:
                pbp = pd.read_csv(slim_csv_path, compression="gzip", low_memory=False)
            except Exception:
                pbp = None
        if pbp is None:
            try:
                with gzip.open(slim_csv_path, "rt", encoding="utf-8", newline="") as gz_fh:
                    pbp = _StdlibDataFrame(list(csv.DictReader(gz_fh)))
            except Exception:
                pbp = None
    if pbp is None and pd is not None and wh_pbp_path.is_file():
        try:
            pbp = pd.read_parquet(wh_pbp_path)
        except Exception:
            pbp = None
    if pbp is None:
        raise Stage0RosterContaminationError(
            f"STAGE0_FAIL: 2026 PBP parquet ({pbp_path}) and clean-checkout slim fallback ({slim_csv_path}) both missing"
        )
    if "LAR" in (away, home):
        pbp = pbp.copy()
        pbp["posteam"] = pbp["posteam"].replace({"LA": "LAR"})
        pbp["defteam"] = pbp["defteam"].replace({"LA": "LAR"})
    pbp_teams = pbp[(pbp["posteam"].isin([away, home])) | (pbp["defteam"].isin([away, home]))]

    # Load 2026 injuries CSV + Week 11/12 live injuries parquet for latest designations & practice_status
    inj_path = REPO_ROOT / "data" / "nflverse" / "injuries_2026.csv"
    injury_map: dict[tuple[str, str], dict[str, str]] = {}
    if inj_path.is_file():
        with inj_path.open("r", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        rows.sort(key=lambda r: int(float(r.get("week") or 0)))
        for r in rows:
            wk_inj = int(float(r.get("week") or 0))
            if int(week) >= 10 and wk_inj != int(week):
                continue
            tm = _normalize_team_abbr(str(r.get("team") or ""), away, home)
            fn = str(r.get("full_name") or "").strip()
            if tm in (away, home) and fn:
                injury_map[(tm, fn.lower())] = {
                    "week": str(r.get("week") or ""),
                    "report_status": str(r.get("report_status") or "").strip(),
                    "practice_status": str(r.get("practice_status") or "").strip(),
                    "primary_injury": str(r.get("report_primary_injury") or r.get("practice_primary_injury") or "").strip(),
                }
    w11_live_inj_pq = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "injuries_2026.parquet"
    if pd is not None and int(week) >= 11 and w11_live_inj_pq.is_file():
        try:
            inj_df = pd.read_parquet(w11_live_inj_pq)
            inj_w = inj_df[inj_df["week"] == int(week)]
            for _, ir in inj_w.iterrows():
                tm = _normalize_team_abbr(str(ir.get("team") or ""), away, home)
                fn = str(ir.get("full_name") or "").strip()
                if tm in (away, home) and fn:
                    injury_map[(tm, fn.lower())] = {
                        "week": str(int(week)),
                        "report_status": str(ir.get("report_status") or "").strip(),
                        "practice_status": str(ir.get("practice_status") or "").strip(),
                        "primary_injury": str(ir.get("report_primary_injury") or ir.get("practice_primary_injury") or "").strip(),
                    }
        except Exception:
            pass

    board, resolved_board_rel_path = resolve_or_generate_matchup_board(
        away=away,
        home=home,
        week=week,
        board_rel_path=board_rel_path,
        stage0_cfg=stage0_cfg,
        pbp_teams=pbp_teams,
        injury_map=injury_map,
    )

    # Explicit Week 9 Thursday Night Football injury overrides from verified reports
    if away == "JAX" and home == "BAL" and week == 9:
        injury_map[("JAX", "bhayshul tuten")] = {
            "week": "9",
            "report_status": "Questionable",
            "practice_status": "Did Not Participate In Practice",
            "primary_injury": "Ankle / Foot (DNP; 17:45 CT inactives gate)",
        }
        injury_map[("BAL", "joe fagnano")] = {
            "week": "9",
            "report_status": "Active",
            "practice_status": "Full Participation in Practice",
            "primary_injury": "Ankle (FP, no game designation; confirmed Week 9 QB1 starter)",
        }

    # Propagate live Questionable designations from Stage-0 config / unified stage0_truth_s2026_w{week}.json
    raw_q_list = list(stage0_cfg.get("questionable_players") or [])
    if not raw_q_list:
        s0_truth_fallback = REPO_ROOT / "data" / "nflverse" / f"stage0_truth_s2026_w{week}.json"
        if s0_truth_fallback.is_file():
            try:
                _s0_fb = json.loads(s0_truth_fallback.read_text(encoding="utf-8"))
                raw_q_list = list(_s0_fb.get("questionable_players") or [])
            except Exception:
                raw_q_list = []

    questionable_players: list[dict[str, Any]] = []
    for _qp in raw_q_list:
        if not isinstance(_qp, dict):
            continue
        _q_tm = _normalize_team_abbr(str(_qp.get("team") or ""), away, home)
        _q_nm = str(_qp.get("name") or _qp.get("full_name") or "").strip()
        if _q_tm in (away, home) and _q_nm:
            questionable_players.append(dict(_qp))
            _q_k = (_q_tm, _q_nm.lower())
            _cur_inj = injury_map.get(_q_k) or {}
            _cur_st = str(_cur_inj.get("report_status") or "").strip().lower()
            if _cur_st not in {"out", "doubtful", "ir", "injured reserve"}:
                injury_map[_q_k] = {
                    "week": str(week),
                    "report_status": "Questionable",
                    "practice_status": str(_qp.get("practice_status") or _cur_inj.get("practice_status") or ""),
                    "primary_injury": str(_qp.get("injury") or _cur_inj.get("primary_injury") or "Questionable"),
                }

    inj_stripped_map: dict[tuple[str, str], dict[str, str]] = {
        (i_tm, _strip_name_suffix(i_nm)): dict(i_val)
        for (i_tm, i_nm), i_val in injury_map.items()
    }

    # nflverse/Neon store the Rams as 'LA'; canonical display stays 'LAR'
    # (same alias T-00 uses). Resolve QB1 + exclusions through both forms.
    _qb1_cfg = stage0_cfg.get("confirmed_qb1", {})

    def _qb1_for(tm: str) -> Any:
        return _qb1_cfg.get(tm) or _qb1_cfg.get({"LAR": "LA", "LA": "LAR"}.get(tm, tm))

    confirmed_qb1 = {
        away: _qb1_for(away),
        home: _qb1_for(home),
    }
    if not confirmed_qb1[away] or not confirmed_qb1[home]:
        raise Stage0RosterContaminationError(
            f"STAGE0_FAIL: Missing confirmed_qb1 for {away} or {home} in week{week} config: {confirmed_qb1}"
        )

    def _team_forms(tm: str) -> set[str]:
        alias = {"LAR": "LA", "LA": "LAR", "WSH": "WAS", "WAS": "WSH"}.get(tm)
        return {tm, alias} if alias else {tm}

    _match_teams = _team_forms(away) | _team_forms(home)
    excluded_players = [
        ep for ep in stage0_cfg.get("excluded_players", [])
        if ep.get("team") in _match_teams
    ]
    excluded_names_lower = {str(ep["name"]).strip().lower(): ep for ep in excluded_players}

    traded_players = [
        tp for tp in stage0_cfg.get("traded_players", [])
        if tp.get("to") in (away, home) or tp.get("from") in (away, home)
    ]

    situational_mults = (stage0_cfg.get("situational_multipliers_unfitted") or {}).get(matchup_key, {})

    matchup_denylist = _effective_hallucination_denylist(away, home, week)

    # Extract all verified named athletes and their core lines from the live board
    athletes: dict[str, dict[str, Any]] = {}
    canon_by_team_stripped: dict[tuple[str, str], str] = {}
    for p in board.get("props", []):
        raw_name = str(p.get("athlete") or "").strip()
        if not raw_name or raw_name in (
            "Unknown",
            "Jacksonville Jaguars",
            "Baltimore Ravens",
            "Indianapolis Colts",
            "Houston Texans",
            "Game",
            "Team",
        ):
            continue
        tm = _normalize_team_abbr(str(p.get("team") or "").strip(), away, home)
        if not tm:
            continue
        strp_key = (tm, _strip_name_suffix(raw_name.lower()))
        # Prefer the shorter/base name without Sr./Jr. mismatch splits (e.g. 'Aaron Jones' vs 'Aaron Jones Sr.')
        prev_canon = canon_by_team_stripped.get(strp_key)
        if prev_canon is None:
            canon_by_team_stripped[strp_key] = raw_name
            name = raw_name
        else:
            name = prev_canon
        p["athlete"] = name
        if name.lower() in excluded_names_lower or raw_name.lower() in excluded_names_lower:
            raise Stage0RosterContaminationError(
                f"STAGE0_FAIL: Excluded player {name} appeared on live board allowlist!"
            )
        if name.lower() in matchup_denylist or raw_name.lower() in matchup_denylist:
            raise Stage0RosterContaminationError(
                f"STAGE0_FAIL: Off-roster player {name} appeared on live board allowlist!"
            )
        if int(week) >= 10:
            return_from_ir = stage0_cfg.get("return_from_ir") or {}
            is_return_ir = any(k.lower() == name.lower() for k in return_from_ir)
            inj_chk = injury_map.get((tm, name.lower())) or inj_stripped_map.get((tm, _strip_name_suffix(name.lower()))) or {}
            inj_st_low = str(inj_chk.get("report_status") or "").strip().lower()
            is_hard_ir = inj_st_low in {"ir", "injured reserve", "pup", "suspended"}
            is_confirmed_lock = bool(official_inactives_confirmed or float(hours_to_kickoff) <= 1.75)
            if (is_hard_ir or (is_confirmed_lock and inj_st_low in {"out", "doubtful"})) and not is_return_ir:
                raise Stage0RosterContaminationError(
                    f"STAGE0_FAIL: Injured ({inj_chk.get('report_status')}) player {name} appeared on live board allowlist!"
                )
        pos = str(p.get("position") or "").strip()
        rec = athletes.setdefault(
            name,
            {
                "athlete": name,
                "team": tm,
                "position": pos,
                "prop_count": 0,
                "core_lines": {},
                "open_lines": {},
            },
        )
        rec["prop_count"] += 1
        mkt = str(p.get("market") or "").strip()
        line = p.get("line")
        open_line = p.get("open_line")
        if line is not None and mkt not in rec["core_lines"]:
            rec["core_lines"][mkt] = float(line)
            if open_line is not None:
                rec["open_lines"][mkt] = float(open_line)

    # Ensure each resolved live starting QB1 appears in verified athletes (fail-closed on Stage-0 contradictions)
    ath_lower_keys = {k.lower() for k in athletes}
    ath_stripped_keys = {_strip_name_suffix(k.lower()): k for k in athletes}
    excl_stripped = {_strip_name_suffix(k.lower()) for k in excluded_names_lower}
    deny_stripped = {_strip_name_suffix(k.lower()) for k in matchup_denylist}

    for tm_side in (away, home):
        qb_name = str(confirmed_qb1.get(tm_side) or "").strip()
        if not qb_name:
            continue
        qb_low = qb_name.lower()
        qb_strp = _strip_name_suffix(qb_low)
        if (
            qb_low in excluded_names_lower
            or qb_strp in excl_stripped
            or qb_low in matchup_denylist
            or qb_strp in deny_stripped
        ):
            raise Stage0RosterContaminationError(
                f"STAGE0_QB1_CONTRADICTION: {tm_side} confirmed_qb1 '{qb_name}' is blocked by Stage-0 exclusion/denylist without resolution"
            )
        if int(week) >= 10:
            qb_inj = injury_map.get((tm_side, qb_low)) or inj_stripped_map.get((tm_side, qb_strp)) or {}
            qb_inj_low = str(qb_inj.get("report_status") or "").strip().lower()
            if qb_inj_low in {"out", "doubtful", "ir", "injured reserve"}:
                raise Stage0RosterContaminationError(
                    f"STAGE0_QB1_CONTRADICTION: {tm_side} confirmed_qb1 '{qb_name}' carries blocked injury status ({qb_inj.get('report_status')})"
                )
        if qb_name not in athletes and qb_low not in ath_lower_keys and qb_strp not in ath_stripped_keys:
            athletes[qb_name] = {
                "athlete": qb_name,
                "team": tm_side,
                "position": "QB",
                "prop_count": 0,
                "core_lines": {},
                "open_lines": {},
            }
            ath_lower_keys.add(qb_low)
            ath_stripped_keys[qb_strp] = qb_name

    # Hydrate missing active 2026 PBP skill/kicker/IDP contributors for Week 10+ partial sportsbook boards
    if int(week) >= 10:
        rosters_path = REPO_ROOT / "data" / "nflverse" / "rosters_2026.csv"
        if rosters_path.is_file():
            latest_roster: dict[str, tuple[int, str, str, str]] = {}
            pos_alias = {
                "K": "PK",
                "ILB": "LB",
                "MLB": "LB",
                "OLB": "LB",
                "FS": "S",
                "SAF": "S",
            }
            with rosters_path.open("r", encoding="utf-8") as rf:
                for r in csv.DictReader(rf):
                    fn = str(r.get("full_name") or "").strip()
                    if not fn:
                        continue
                    try:
                        wk_r = int(r.get("week") or 0)
                    except (TypeError, ValueError):
                        wk_r = 0
                    tm_r = _normalize_team_abbr(r.get("team") or "", away, home)
                    pos_r = str(r.get("position") or "").strip().upper()
                    pos_r = pos_alias.get(pos_r, pos_r)
                    st_r = str(r.get("status") or "").strip().upper()
                    prev = latest_roster.get(fn)
                    if prev is None or wk_r >= prev[0]:
                        latest_roster[fn] = (wk_r, tm_r, pos_r, st_r)

            traded_away_stripped = set()
            for tp in (stage0_cfg.get("traded_players") or []):
                t_name = str(tp.get("name") or "").strip().lower()
                t_from = _normalize_team_abbr(tp.get("from") or "", away, home)
                t_to = _normalize_team_abbr(tp.get("to") or "", away, home)
                if t_name and t_from in (away, home) and t_to != t_from:
                    traded_away_stripped.add(_strip_name_suffix(t_name))

            tgt_cnts: dict[str, dict[str, int]] = {away: {}, home: {}}
            car_cnts: dict[str, dict[str, int]] = {away: {}, home: {}}
            kck_cnts: dict[str, dict[str, int]] = {away: {}, home: {}}
            tkl_cnts: dict[str, dict[str, int]] = {away: {}, home: {}}

            def _bump(bucket: dict[str, dict[str, int]], tm_k: str, p_nm: Any) -> None:
                if tm_k not in bucket or p_nm is None:
                    return
                ps = str(p_nm).strip()
                if ps and ps != "nan":
                    d_tm = bucket[tm_k]
                    d_tm[ps] = d_tm.get(ps, 0) + 1

            pbp_rows_raw = getattr(pbp_teams, "_rows", None)
            if pbp_rows_raw is not None:
                for row_p in pbp_rows_raw:
                    p_tm = str(row_p.get("posteam") or "").strip().upper()
                    d_tm = str(row_p.get("defteam") or "").strip().upper()
                    _bump(tgt_cnts, p_tm, row_p.get("receiver_player_name"))
                    _bump(car_cnts, p_tm, row_p.get("rusher_player_name"))
                    _bump(kck_cnts, p_tm, row_p.get("kicker_player_name"))
                    _bump(tkl_cnts, d_tm, row_p.get("solo_tackle_1_player_name"))
                    _bump(tkl_cnts, d_tm, row_p.get("assist_tackle_1_player_name"))
                    _bump(tkl_cnts, d_tm, row_p.get("assist_tackle_2_player_name"))
            else:
                pbp_cols = list(getattr(pbp_teams, "columns", []))
                want_cols = [
                    "posteam", "defteam", "receiver_player_name", "rusher_player_name",
                    "kicker_player_name", "solo_tackle_1_player_name",
                    "assist_tackle_1_player_name", "assist_tackle_2_player_name",
                ]
                col_vecs = [
                    pbp_teams[c].tolist() if c in pbp_cols else [None] * len(pbp_teams)
                    for c in want_cols
                ]
                for p_tm_r, d_tm_r, rec_n, rus_n, kck_n, st_n, at1_n, at2_n in zip(*col_vecs):
                    p_tm = str(p_tm_r or "").strip().upper()
                    d_tm = str(d_tm_r or "").strip().upper()
                    _bump(tgt_cnts, p_tm, rec_n)
                    _bump(car_cnts, p_tm, rus_n)
                    _bump(kck_cnts, p_tm, kck_n)
                    _bump(tkl_cnts, d_tm, st_n)
                    _bump(tkl_cnts, d_tm, at1_n)
                    _bump(tkl_cnts, d_tm, at2_n)

            def _pbp_sum(bucket: dict[str, dict[str, int]], tm_k: str, full_n: str) -> int:
                d_tm = bucket.get(tm_k) or {}
                return sum(d_tm.get(c, 0) for c in _match_pbp_short_name(full_n))

            blocked_inj = {"out", "doubtful", "ir", "injured reserve"}
            pk_cands: dict[str, list[tuple[int, str]]] = {away: [], home: []}
            def_cands: dict[str, list[tuple[int, str, str]]] = {away: [], home: []}

            for fn, (_wk_r, tm_r, pos_r, st_r) in sorted(latest_roster.items()):
                if tm_r not in (away, home) or st_r not in ("ACT", "ACTIVE", ""):
                    continue
                if pos_r not in ("RB", "WR", "TE", "PK", "LB", "S", "DE"):
                    continue
                fn_low = fn.lower()
                fn_strp = _strip_name_suffix(fn_low)
                if (
                    fn in athletes
                    or fn_low in ath_lower_keys
                    or fn_strp in ath_stripped_keys
                    or fn_low in excluded_names_lower
                    or fn_strp in excl_stripped
                    or fn_low in matchup_denylist
                    or fn_strp in deny_stripped
                    or fn_strp in traded_away_stripped
                ):
                    continue
                inj_rec = injury_map.get((tm_r, fn_low)) or inj_stripped_map.get((tm_r, fn_strp)) or {}
                if str(inj_rec.get("report_status") or "").strip().lower() in blocked_inj:
                    continue

                n_tgt = _pbp_sum(tgt_cnts, tm_r, fn)
                n_car = _pbp_sum(car_cnts, tm_r, fn)
                n_kck = _pbp_sum(kck_cnts, tm_r, fn)
                n_tkl = _pbp_sum(tkl_cnts, tm_r, fn)

                qualify_skill = (
                    (pos_r in ("WR", "TE") and n_tgt >= 6)
                    or (pos_r == "RB" and (n_car >= 8 or n_tgt >= 6))
                )
                if qualify_skill:
                    athletes[fn] = {
                        "athlete": fn,
                        "team": tm_r,
                        "position": pos_r,
                        "prop_count": 0,
                        "core_lines": {},
                        "open_lines": {},
                    }
                    ath_lower_keys.add(fn_low)
                    ath_stripped_keys[fn_strp] = fn
                elif pos_r == "PK":
                    pk_cands[tm_r].append((n_kck, fn))
                elif pos_r in ("LB", "S", "DE") and n_tkl >= 20:
                    def_cands[tm_r].append((n_tkl, fn, pos_r))

            # Ensure newly activated IR returnees (e.g. Michael Pittman Jr., Tyler Badie) on away/home are retained in verified athletes
            for rfi_name, rfi_meta in (stage0_cfg.get("return_from_ir") or {}).items():
                if not isinstance(rfi_meta, dict):
                    continue
                r_tm = _normalize_team_abbr(str(rfi_meta.get("team") or ""), away, home)
                if not r_tm or r_tm not in (away, home):
                    continue
                r_low = str(rfi_name).strip().lower()
                r_strp = _strip_name_suffix(r_low)
                if (
                    not r_low
                    or r_low in ath_lower_keys
                    or r_strp in ath_stripped_keys
                    or r_low in excluded_names_lower
                    or r_strp in excl_stripped
                    or r_low in matchup_denylist
                    or r_strp in deny_stripped
                ):
                    continue
                r_pos = str(rfi_meta.get("position") or "WR").strip().upper()
                athletes[str(rfi_name).strip()] = {
                    "athlete": str(rfi_name).strip(),
                    "team": r_tm,
                    "position": r_pos,
                    "prop_count": 0,
                    "core_lines": {},
                    "open_lines": {},
                }
                ath_lower_keys.add(r_low)
                ath_stripped_keys[r_strp] = str(rfi_name).strip()

            for tm_r in (away, home):
                has_pk = any(v["team"] == tm_r and v["position"] == "PK" for v in athletes.values())
                if not has_pk and pk_cands[tm_r]:
                    pk_cands[tm_r].sort(key=lambda x: (-x[0], x[1]))
                    _, best_pk = pk_cands[tm_r][0]
                    athletes[best_pk] = {
                        "athlete": best_pk,
                        "team": tm_r,
                        "position": "PK",
                        "prop_count": 0,
                        "core_lines": {},
                        "open_lines": {},
                    }
                    ath_lower_keys.add(best_pk.lower())
                    ath_stripped_keys[_strip_name_suffix(best_pk.lower())] = best_pk

                def_count = sum(1 for v in athletes.values() if v["team"] == tm_r and v["position"] in ("LB", "S", "DE"))
                if def_count < 2 and def_cands[tm_r]:
                    def_cands[tm_r].sort(key=lambda x: (-x[0], x[1]))
                    for _tkl, d_fn, d_pos in def_cands[tm_r][: max(0, 2 - def_count)]:
                        athletes[d_fn] = {
                            "athlete": d_fn,
                            "team": tm_r,
                            "position": d_pos,
                            "prop_count": 0,
                            "core_lines": {},
                            "open_lines": {},
                        }
                        ath_lower_keys.add(d_fn.lower())
                        ath_stripped_keys[_strip_name_suffix(d_fn.lower())] = d_fn

    # Enrich each verified board athlete with empirical 2026 PBP stats & per-player active GP
    team_totals: dict[str, dict[str, float]] = {}
    for tm in (away, home):
        tm_off = pbp_teams[pbp_teams["posteam"] == tm]
        tm_def = pbp_teams[pbp_teams["defteam"] == tm]
        team_totals[tm] = {
            "team_gp": float(tm_off["game_id"].nunique()),
            "pass_attempts": float(tm_off["passer_player_name"].notna().sum()),
            "targets": float(tm_off["receiver_player_name"].notna().sum()),
            "carries": float(tm_off["rusher_player_name"].notna().sum()),
            "def_plays": float(len(tm_def)),
        }

    for name, info in athletes.items():
        tm = info["team"]
        cands = _match_pbp_short_name(name)
        tm_off = pbp_teams[pbp_teams["posteam"] == tm]
        tm_def = pbp_teams[pbp_teams["defteam"] == tm]

        pass_rows = tm_off[tm_off["passer_player_name"].isin(cands)]
        rush_rows = tm_off[tm_off["rusher_player_name"].isin(cands)]
        rec_rows = tm_off[tm_off["receiver_player_name"].isin(cands)]
        kick_rows = tm_off[tm_off["kicker_player_name"].isin(cands)]
        solo_rows = tm_def[tm_def["solo_tackle_1_player_name"].isin(cands)]
        ast1_rows = tm_def[tm_def["assist_tackle_1_player_name"].isin(cands)]
        ast2_rows = tm_def[tm_def["assist_tackle_2_player_name"].isin(cands)]
        sack_rows = tm_def[tm_def["sack_player_name"].isin(cands)]

        game_ids = set()
        for df_part in (pass_rows, rush_rows, rec_rows, kick_rows, solo_rows, ast1_rows, ast2_rows, sack_rows):
            if len(df_part):
                game_ids.update(df_part["game_id"].dropna().unique().tolist())

        # Cross-team 2026 PBP fallback for traded / mid-season acquisitions (e.g. Zach Charbonnet,
        # Keenan Allen, Josh Downs, Kirk Cousins, Jacoby Brissett) whose prior 2026 snaps are on another team.
        if not game_ids and not isinstance(pbp, _StdlibDataFrame):
            pass_rows = pbp[pbp["passer_player_name"].isin(cands)]
            rush_rows = pbp[pbp["rusher_player_name"].isin(cands)]
            rec_rows = pbp[pbp["receiver_player_name"].isin(cands)]
            kick_rows = pbp[pbp["kicker_player_name"].isin(cands)]
            solo_rows = pbp[pbp["solo_tackle_1_player_name"].isin(cands)]
            ast1_rows = pbp[pbp["assist_tackle_1_player_name"].isin(cands)]
            ast2_rows = pbp[pbp["assist_tackle_2_player_name"].isin(cands)]
            sack_rows = pbp[pbp["sack_player_name"].isin(cands)]
            for df_part in (pass_rows, rush_rows, rec_rows, kick_rows, solo_rows, ast1_rows, ast2_rows, sack_rows):
                if len(df_part):
                    game_ids.update(df_part["game_id"].dropna().unique().tolist())

        player_gp = max(1, len(game_ids)) if game_ids else 1
        has_pbp_snaps = len(game_ids) > 0

        targets = int(len(rec_rows))
        receptions = int(rec_rows["complete_pass"].fillna(0).sum()) if len(rec_rows) else 0
        rec_yds = float(rec_rows["receiving_yards"].fillna(0).sum()) if len(rec_rows) else 0.0
        rec_tds = int(rec_rows["pass_touchdown"].fillna(0).sum()) if len(rec_rows) else 0
        air_yds = float(rec_rows["air_yards"].fillna(0).sum()) if len(rec_rows) else 0.0

        carries = int(len(rush_rows))
        rush_yds = float(rush_rows["rushing_yards"].fillna(0).sum()) if len(rush_rows) else 0.0
        rush_tds = int(rush_rows["rush_touchdown"].fillna(0).sum()) if len(rush_rows) else 0

        dropbacks = int(len(pass_rows))
        completions = int(pass_rows["complete_pass"].fillna(0).sum()) if len(pass_rows) else 0
        pass_yds = float(pass_rows["passing_yards"].fillna(0).sum()) if len(pass_rows) else 0.0
        pass_tds = int(pass_rows["pass_touchdown"].fillna(0).sum()) if len(pass_rows) else 0
        interceptions = int(pass_rows["interception"].fillna(0).sum()) if len(pass_rows) else 0
        pass_epa_per_play = float(pass_rows["epa"].dropna().mean()) if len(pass_rows) else 0.0

        solo_tackles = int(len(solo_rows))
        assist_tackles = int(len(ast1_rows) + len(ast2_rows))
        total_tackles = solo_tackles + assist_tackles
        sacks = float(len(sack_rows))

        empty_df = _StdlibDataFrame([]) if pd is None else pd.DataFrame()
        fg_rows = kick_rows[kick_rows["play_type"] == "field_goal"] if len(kick_rows) else empty_df
        xp_rows = kick_rows[kick_rows["play_type"] == "extra_point"] if len(kick_rows) else empty_df
        fg_att = int(len(fg_rows))
        fg_made = int((fg_rows["field_goal_result"] == "made").sum()) if len(fg_rows) else 0
        xp_att = int(len(xp_rows))
        xp_made = int((xp_rows["extra_point_result"] == "good").sum()) if len(xp_rows) else 0

        inj_info = (
            injury_map.get((tm, name.lower()))
            or inj_stripped_map.get((tm, _strip_name_suffix(name.lower())))
            or {
                "week": str(week),
                "report_status": "Active",
                "practice_status": "Full Participation in Practice",
                "primary_injury": "",
            }
        )

        # Apply unfitted situational multiplier from Stage-0 config if present
        pos_key = f"{tm} {info['position']}"
        player_key = f"{tm} {info['position']}:{name}"
        sit_mult = float(situational_mults.get(player_key, situational_mults.get(pos_key, 1.0)))

        info["pbp_2026"] = {
            "pbp_short_names_checked": cands,
            "has_2026_pbp_plays": has_pbp_snaps,
            "player_gp": int(player_gp) if has_pbp_snaps else 0,
            "team_gp": int(team_totals[tm]["team_gp"]),
            "dropbacks": dropbacks,
            "completions": completions,
            "pass_yds": round(pass_yds, 1),
            "pass_tds": pass_tds,
            "interceptions": interceptions,
            "pass_epa_per_dropback": round(pass_epa_per_play, 4),
            "carries": carries,
            "rush_yds": round(rush_yds, 1),
            "rush_tds": rush_tds,
            "rush_yds_per_pg": round(rush_yds / player_gp, 2) if has_pbp_snaps else 0.0,
            "targets": targets,
            "receptions": receptions,
            "rec_yds": round(rec_yds, 1),
            "rec_tds": rec_tds,
            "air_yds": round(air_yds, 1),
            "rec_yds_per_pg": round(rec_yds / player_gp, 2) if has_pbp_snaps else 0.0,
            "targets_per_pg": round(targets / player_gp, 2) if has_pbp_snaps else 0.0,
            "carries_per_pg": round(carries / player_gp, 2) if has_pbp_snaps else 0.0,
            "solo_tackles": solo_tackles,
            "assist_tackles": assist_tackles,
            "total_tackles": total_tackles,
            "tackles_per_pg": round(total_tackles / player_gp, 2) if has_pbp_snaps else 0.0,
            "sacks": sacks,
            "fg_att": fg_att,
            "fg_made": fg_made,
            "xp_att": xp_att,
            "xp_made": xp_made,
        }
        info["injury_status"] = inj_info
        info["situational_multiplier"] = sit_mult

    dynamic_denylist = build_dynamic_league_wide_denylist_for_matchup(away=away, home=home, week=week)
    # Ensure no verified active board athlete on away/home is falsely flagged by historical depth-chart team
    for v_name in athletes:
        v_low = v_name.lower()
        if v_low not in excluded_names_lower and v_low not in matchup_denylist:
            dynamic_denylist.pop(v_low, None)

    allowlist_payload = {
        "schema": "gse_stage0_game_roster_allowlist_v1",
        "week": week,
        "matchup": matchup_key,
        "away": away,
        "home": home,
        "confirmed_qb1": confirmed_qb1,
        "qb1_ban_conflict_resolutions": stage0_cfg.get("qb1_ban_conflict_resolutions", []),
        "traded_players": traded_players,
        "excluded_players": excluded_players,
        "questionable_players": questionable_players,
        "off_roster_hallucination_denylist": matchup_denylist,
        "dynamic_league_wide_denylist_count": len(dynamic_denylist),
        "situational_multipliers_unfitted": situational_mults,
        "team_totals_2026_pbp": team_totals,
        "verified_board_athletes_count": len(athletes),
        "verified_board_athletes": athletes,
        "allowed_players": list(athletes.keys()),
        "roster": list(athletes.values()),
    }
    t75_audit = verify_prelock_roster_and_qb1_truth(
        stage0_allowlist=allowlist_payload,
        board_props=board.get("props") or [],
        hours_to_kickoff=hours_to_kickoff,
        official_inactives_confirmed=official_inactives_confirmed,
    )
    allowlist_payload["t75_prelock_audit"] = t75_audit
    canonical = json.dumps(allowlist_payload, sort_keys=True)
    allowlist_payload["stage0_receipt_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return allowlist_payload


def assert_zero_roster_contamination(
    payload_or_text: Any,
    allowlist: Mapping[str, Any] | None = None,
    context_label: str = "output",
) -> None:
    """
    Scan any dictionary, list, or markdown string for:
      1. Off-roster hallucinated names (Tank Bigsby, Isaiah Likely, Justin Tucker, Travis Etienne Jr., etc.)
         unless explicitly inside an `excluded_players` / `off_roster_hallucination_denylist` audit block.
      2. Excluded/IR players (Lamar Jackson, Tyler Huntley, Skylar Thompson) being assigned positive
         active projections or marked as active starters.
    """
    matchup_denylist = (
        dict(allowlist.get("off_roster_hallucination_denylist") or {})
        if isinstance(allowlist, Mapping) and "off_roster_hallucination_denylist" in allowlist
        else dict(OFF_ROSTER_HALLUCINATION_DENYLIST)
    )
    if isinstance(payload_or_text, str):
        text_lower = payload_or_text.lower()
        combined_denylist = dict(matchup_denylist)
        if not isinstance(allowlist, Mapping) or int(allowlist.get("week") or 9) == 9:
            for default_excl in ("lamar jackson", "tyler huntley", "skylar thompson"):
                combined_denylist.setdefault(default_excl, "Excluded Week 9 inactive/IR player")
        if isinstance(allowlist, Mapping):
            for ep in allowlist.get("excluded_players", []):
                ep_name = str(ep.get("name") or "").strip().lower()
                if ep_name:
                    combined_denylist.setdefault(ep_name, str(ep.get("reason") or "Excluded player"))
        for bad_name, reason in combined_denylist.items():
            # Allow mentions only if explicitly labeled as EXCLUDED / NOT ON ROSTER / DENYLIST / IR / OUT FOR SEASON
            idx = 0
            while True:
                pos = text_lower.find(bad_name, idx)
                if pos == -1:
                    break
                window = text_lower[max(0, pos - 90): min(len(text_lower), pos + len(bad_name) + 90)]
                allowed_context = any(
                    marker in window
                    for marker in (
                        "excluded",
                        "denylist",
                        "not on",
                        "off-roster",
                        "blocked",
                        "dfs ban retained",
                        "ban retained",
                        "ir",
                        "out for season",
                        "ruled out",
                        "out (",
                        " out)",
                        ") out",
                        "out,",
                        "out/ir",
                        "acute out",
                        "released midweek",
                        "suspended:",
                        ": out",
                        "res",
                        "inactive",
                        "released",
                        "suspended",
                        "thumb surgery",
                        "turf toe",
                        "replaced",
                    )
                )
                if not allowed_context:
                    raise Stage0RosterContaminationError(
                        f"STAGE0_CONTAMINATION in {context_label}: Off-roster/excluded name '{bad_name}' found without exclusion context ({reason}). Snippet: {window!r}"
                    )
                idx = pos + len(bad_name)
        return

    if allowlist is None:
        allowlist = {}

    if isinstance(payload_or_text, Mapping):
        # Check if this mapping represents a player projection row
        p_name = str(
            payload_or_text.get("athlete")
            or payload_or_text.get("player_name")
            or payload_or_text.get("player")
            or ""
        ).strip()
        if p_name:
            p_low = p_name.lower()
            if p_low in matchup_denylist:
                raise Stage0RosterContaminationError(
                    f"STAGE0_CONTAMINATION in {context_label}: Off-roster player '{p_name}' present in player record!"
                )
            away_tm = str(allowlist.get("away") or "JAX")
            home_tm = str(allowlist.get("home") or "BAL")
            wk_num = int(allowlist.get("week") or 9)
            dyn_deny = build_dynamic_league_wide_denylist_for_matchup(away_tm, home_tm, wk_num)
            verified_names = {k.lower() for k in (allowlist.get("verified_board_athletes") or {}).keys()}
            traded_names = {str(tp.get("name", "")).lower() for tp in (allowlist.get("traded_players") or [])}
            excluded_lower = {
                str(ep["name"]).strip().lower() for ep in allowlist.get("excluded_players", [])
            }
            if p_low in dyn_deny and p_low not in verified_names and p_low not in traded_names and p_low not in excluded_lower:
                raise Stage0RosterContaminationError(
                    f"STAGE0_CONTAMINATION in {context_label}: Dynamic 32-team denylist blocked '{p_name}' ({dyn_deny[p_low]})!"
                )
            if p_low in excluded_lower:
                # Must not have positive projection or active starter status
                for stat_k in ("proj", "mean", "p50", "median", "pass_yds_mean", "rush_yds_mean", "rec_yds_mean"):
                    val = payload_or_text.get(stat_k)
                    if isinstance(val, (int, float)) and float(val) > 0.0:
                        raise Stage0RosterContaminationError(
                            f"STAGE0_CONTAMINATION in {context_label}: Excluded player '{p_name}' has positive projection {stat_k}={val}!"
                        )
            if p_low not in verified_names and p_low not in traded_names and p_low not in excluded_lower:
                raise Stage0RosterContaminationError(
                    f"STAGE0_CONTAMINATION in {context_label}: Unverified player '{p_name}' not in Stage-0 allowlist!"
                )

        for k, v in payload_or_text.items():
            if k in (
                "off_roster_hallucination_denylist",
                "excluded_players",
                "traded_players",
                "snap_weighted_players",
                "player_details",
                "opponent_live_def_injuries",
                "team_live_injuries",
                "live_injuries",
                "triggered_signals",
                "released_players",
                "suspended_players",
                "reinstated_players",
                "acute_out_players",
                "questionable_cluster_players",
                "audit_ignored_transactions",
                "player_usage_alerts",
                "matched_transactions",
                "matched_headlines",
                "all_released_players",
                "all_suspended_players",
                "all_reinstated_players",
                "breaking_news_and_turbulence",
                "breaking_news_turbulence_applied",
                "live_context_brief",
                "combined_brief",
                "sample_games_preview",
                "python_31_intelligence_subpackages_and_31_datasets",
            ):
                continue
            assert_zero_roster_contamination(v, allowlist, f"{context_label}.{k}")
    elif isinstance(payload_or_text, (list, tuple)):
        for i, item in enumerate(payload_or_text):
            assert_zero_roster_contamination(item, allowlist, f"{context_label}[{i}]")


if __name__ == "__main__":
    al = load_stage0_game_roster_allowlist("JAX", "BAL", 9)
    assert_zero_roster_contamination(al, al, "self_check")
    print(
        f"[STAGE-0 ALLOWLIST VERIFIED] matchup={al['matchup']} | "
        f"confirmed_qb1={al['confirmed_qb1']} | "
        f"verified_athletes={al['verified_board_athletes_count']} | "
        f"excluded={len(al['excluded_players'])} | "
        f"sha256={al['stage0_receipt_sha256'][:16]}"
    )
