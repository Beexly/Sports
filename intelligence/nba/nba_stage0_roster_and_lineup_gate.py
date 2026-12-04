#!/usr/bin/env python3
"""
NBA Stage-0 Roster, Official Injury PDF, Prop-Board & T-30m Lineup Gate.

Enforces fail-closed Stage-0 truth for NBA projections, props, and lineups using:
  1. Vendored Project-Tree CRC Sheaf Integrity (`entity_integrity_report`,
     `temporal_relative_report`, `crc_connection`) over 2D availability/role stalks:
     OUT=[0.0, 0.0], DOUBTFUL=[0.25, 0.25], QUESTIONABLE=[0.50, 0.65],
     PROBABLE=[0.85, 0.90], ACTIVE=[1.0, 1.0].
  2. NBA Book-Pulled Star Detector (`detect_nba_book_pulled_stars`) catching
     top-usage / expected starters with 0 props on active PrizePicks/Underdog
     team boards (>= 3 teammate props).
  3. Returning Questionable/Probable/Active Guard (`guard_nba_questionable_returners`)
     preventing zero-prior-game returners from silent exclusion.
  4. T-30m Confirmed Starting-5 & Zero-Contamination Gate
     (`assert_nba_t30m_starting5_and_allowlist`, `assert_zero_nba_roster_contamination`).
  5. Live/Offline Stage-0 Truth Builder (`build_and_write_stage0_truth`) writing
     `data/nba/stage0_truth_<YYYY-MM-DD>.json` and `data/nba/stage0_truth_latest.json`.

Pure 7-bit ASCII. Relative Path(__file__) roots only.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Any, Mapping, Sequence
import unicodedata

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
SHEAF_CORE_DIR = REPO_ROOT / "intelligence" / "sheaf_integrity" / "core"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(SHEAF_CORE_DIR) not in sys.path:
    sys.path.insert(0, str(SHEAF_CORE_DIR))

from crc import EdgeMap, crc_connection  # type: ignore[import-not-found]  # noqa: E402
from product_modes import (  # type: ignore[import-not-found]  # noqa: E402
    _priority as _crc_priority,
    entity_integrity_report,
    temporal_relative_report,
)


class Stage0NbaRosterContaminationError(RuntimeError):
    """Raised fail-closed when an OUT/DOUBTFUL/G-League/Two-Way-Out/BOOK_PULLED player
    or missing/contradicted T-30m starting-5 enters an active NBA projection or card."""


class NbaRosterFreshnessError(RuntimeError):
    """Raised fail-closed when live NBA roster/injury feeds cannot be imported or are stale."""


FEATURE_COLS: tuple[str, str] = ("availability_score", "starter_role_score")
SOT_SYSTEM: str = "nba_official_injury_pdf"
SECONDARY_SYSTEMS: tuple[str, ...] = (
    "espn_injuries",
    "prizepicks_board",
    "underdog_board",
)

STATUS_STALK_MAP: dict[str, tuple[float, float]] = {
    "OUT": (0.0, 0.0),
    "DOUBTFUL": (0.25, 0.25),
    "QUESTIONABLE": (0.50, 0.65),
    "PROBABLE": (0.85, 0.90),
    "ACTIVE": (1.0, 1.0),
}

SCRATCHED_CANONICAL_STATUSES: frozenset[str] = frozenset(
    {
        "OUT",
        "G_LEAGUE_OUT",
        "TWO_WAY_OUT",
        "INACTIVE",
        "SUSPENDED",
        "IR",
        "BOOK_PULLED_LIKELY_OUT",
    }
)
DOUBTFUL_CANONICAL_STATUSES: frozenset[str] = frozenset({"DOUBTFUL"})
BLOCKED_CANONICAL_STATUSES: frozenset[str] = (
    SCRATCHED_CANONICAL_STATUSES | DOUBTFUL_CANONICAL_STATUSES
)
ALLOWED_RETURN_STATUSES: frozenset[str] = frozenset(
    {"QUESTIONABLE", "PROBABLE", "ACTIVE"}
)

_NBA_TEAM_ALIASES: dict[str, str] = {
    "ATL": "ATL",
    "BOS": "BOS",
    "BKN": "BKN",
    "BRK": "BKN",
    "NJ": "BKN",
    "NJN": "BKN",
    "CHA": "CHA",
    "CHO": "CHA",
    "CHH": "CHA",
    "CHI": "CHI",
    "CLE": "CLE",
    "DAL": "DAL",
    "DEN": "DEN",
    "DET": "DET",
    "GS": "GSW",
    "GSW": "GSW",
    "HOU": "HOU",
    "IND": "IND",
    "LAC": "LAC",
    "LAL": "LAL",
    "MEM": "MEM",
    "MIA": "MIA",
    "MIL": "MIL",
    "MIN": "MIN",
    "NO": "NOP",
    "NOK": "NOP",
    "NOP": "NOP",
    "NY": "NYK",
    "NYK": "NYK",
    "OKC": "OKC",
    "ORL": "ORL",
    "PHI": "PHI",
    "PHO": "PHX",
    "PHX": "PHX",
    "POR": "POR",
    "SA": "SAS",
    "SAS": "SAS",
    "SAC": "SAC",
    "TOR": "TOR",
    "UTA": "UTA",
    "UTAH": "UTA",
    "WAS": "WAS",
    "WSH": "WAS",
}

_AUDIT_CONTAINER_KEYS: frozenset[str] = frozenset(
    {
        "scratched_players",
        "scratched_player_records",
        "doubtful_players",
        "doubtful_player_records",
        "book_pulled_stars",
        "book_pulled_star_names",
        "excluded_players",
        "quarantined_players",
        "denylist",
        "off_roster_hallucination_denylist",
        "sheaf_audit",
        "fraud_candidates",
        "mismatched_candidates",
        "questionable_returners",
        "questionable_returner_names",
        "feed_status",
        "raw_entity_integrity_report",
        "full_graph",
    }
)


def _strip_accents_ascii(text: str) -> str:
    norm = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(ch for ch in norm if ord(ch) < 128)


def _fallback_normalize_nba_team(abbr: str) -> str:
    clean = str(abbr or "").strip().upper()
    return _NBA_TEAM_ALIASES.get(clean, clean)


_SUFFIX_ONLY_RE = re.compile(r"^(jr|sr|ii|iii|iv|v)\.?$", re.IGNORECASE)


def _fallback_normalize_player_name(name: str) -> str:
    ascii_text = _strip_accents_ascii(name).strip()
    if "," in ascii_text:
        left, right = [part.strip() for part in ascii_text.split(",", 1)]
        if left and right:
            if _SUFFIX_ONLY_RE.match(right):
                ascii_text = f"{left} {right}"
            else:
                ascii_text = f"{right} {left}"
    ascii_text = ascii_text.lower()
    ascii_text = re.sub(r"['\".`]+", "", ascii_text)
    ascii_text = re.sub(r"[^a-z0-9\s-]+", " ", ascii_text)
    ascii_text = ascii_text.replace("-", " ")
    return " ".join(ascii_text.split())


def _canonical_match_key(name: str) -> str:
    base = _fallback_normalize_player_name(name)
    for suffix in (" jr", " sr", " iii", " ii", " iv", " v"):
        if base.endswith(suffix):
            base = base[: -len(suffix)].strip()
            break
    return base


def _get_live_feeds_module() -> Any:
    try:
        import importlib

        return importlib.import_module("intelligence.nba.nba_live_feeds")
    except Exception as exc:
        raise NbaRosterFreshnessError(
            f"intelligence.nba.nba_live_feeds unavailable: {exc}"
        ) from exc


def normalize_nba_team(abbr: str) -> str:
    try:
        mod = _get_live_feeds_module()
    except NbaRosterFreshnessError:
        mod = None
    if mod is not None and hasattr(mod, "normalize_nba_team"):
        try:
            res = str(mod.normalize_nba_team(abbr) or "").strip().upper()
            if res:
                return _NBA_TEAM_ALIASES.get(res, res)
        except Exception:
            pass
    return _fallback_normalize_nba_team(abbr)


def normalize_player_name(name: str) -> str:
    try:
        mod = _get_live_feeds_module()
    except NbaRosterFreshnessError:
        mod = None
    if mod is not None and hasattr(mod, "normalize_player_name"):
        try:
            res = str(mod.normalize_player_name(name) or "").strip()
            if res:
                return _fallback_normalize_player_name(res)
        except Exception:
            pass
    return _fallback_normalize_player_name(name)


def classify_nba_injury_status(raw_status: Any, raw_reason: Any = "") -> str:
    """Map raw injury/availability text to canonical NBA Stage-0 status."""
    st = _strip_accents_ascii(str(raw_status or "")).strip().upper()
    rsn = _strip_accents_ascii(str(raw_reason or "")).strip().upper()
    combined = f"{st} {rsn}".strip()

    if "BOOK_PULLED" in combined:
        return "BOOK_PULLED_LIKELY_OUT"
    if "G LEAGUE" in combined or "G-LEAGUE" in combined or "GLEAGUE" in combined:
        if "AVAILABLE" in st or st == "ACTIVE":
            return "ACTIVE"
        return "G_LEAGUE_OUT"
    if "TWO-WAY" in combined or "TWO WAY" in combined or "TWO_WAY" in combined:
        if "AVAILABLE" in st or st == "ACTIVE":
            return "ACTIVE"
        return "TWO_WAY_OUT"
    if "SUSP" in combined:
        return "SUSPENDED"
    if st in {"IR", "INJURED RESERVE"} or "INJURED RESERVE" in st:
        return "IR"
    if st in {"INACTIVE", "NWT", "NOT WITH TEAM"}:
        return "INACTIVE"
    if st in {"O", "OUT", "DNP"} or st.startswith("OUT ") or st.startswith("OUT-") or "RULED OUT" in st:
        return "OUT"
    if st in {"D", "DOUBTFUL"} or "DOUBTFUL" in st:
        return "DOUBTFUL"
    if (
        st in {"Q", "GTD", "QUESTIONABLE", "DAY-TO-DAY", "DAY TO DAY", "DTD"}
        or "QUESTIONABLE" in st
        or "DAY-TO-DAY" in st
        or "DAY TO DAY" in st
        or "GAME TIME DECISION" in st
        or "GAME-TIME DECISION" in st
    ):
        return "QUESTIONABLE"
    if st in {"P", "PROBABLE"} or "PROBABLE" in st:
        return "PROBABLE"
    if st in {"A", "ACTIVE", "AVAILABLE", "HEALTHY", "PLAYING", "PRE_GAME", ""}:
        return "ACTIVE"
    if "OUT" in st:
        return "OUT"
    return "ACTIVE"


def canonical_to_stalk_bucket(canonical_status: str) -> str:
    """Map detailed canonical status to one of the 5 2D stalk buckets."""
    if canonical_status in SCRATCHED_CANONICAL_STATUSES:
        return "OUT"
    if canonical_status in DOUBTFUL_CANONICAL_STATUSES:
        return "DOUBTFUL"
    if canonical_status in STATUS_STALK_MAP:
        return canonical_status
    return "ACTIVE"


def status_to_stalk(raw_status: Any, raw_reason: Any = "") -> tuple[float, float]:
    """Encode status into 2D stalk (availability_score, starter_role_score)."""
    canonical = classify_nba_injury_status(raw_status, raw_reason)
    bucket = canonical_to_stalk_bucket(canonical)
    return STATUS_STALK_MAP[bucket]


def _extract_player_name(row: Mapping[str, Any]) -> str:
    for k in ("player_name", "full_name", "display_name", "athlete", "player", "name", "norm_player"):
        v = row.get(k)
        if isinstance(v, Mapping):
            v = v.get("displayName") or v.get("fullName") or v.get("name")
        if v and str(v).strip():
            return str(v).strip()
    return ""


def _extract_team_abbr(row: Mapping[str, Any]) -> str:
    for k in ("norm_team", "team", "team_abbr", "tricode", "team_abbreviation", "abbreviation"):
        v = row.get(k)
        if isinstance(v, Mapping):
            v = v.get("abbreviation") or v.get("tricode")
        if v and str(v).strip():
            return normalize_nba_team(str(v))
    return ""


def _extract_rows_from_official_report(
    report: dict[str, Any] | list[dict[str, Any]] | None,
) -> tuple[list[dict[str, Any]], bool]:
    if report is None:
        return [], False
    if isinstance(report, list):
        return [dict(r) for r in report if isinstance(r, Mapping)], len(report) > 0
    if not isinstance(report, Mapping):
        return [], False

    parsed_ok = bool(
        report.get("ok", False)
        or str(report.get("status", "")).lower() in {"ok", "success", "parsed"}
        or (bool(report.get("report_url")) and not report.get("error"))
    )
    rows: list[dict[str, Any]] = []
    for key in ("records", "players", "injuries", "rows", "entries", "report", "data"):
        val = report.get(key)
        if isinstance(val, list):
            for item in val:
                if isinstance(item, Mapping):
                    rows.append(dict(item))
            if rows:
                parsed_ok = True
            break

    if not rows and isinstance(report.get("teams"), Mapping):
        for tm_key, tm_val in report["teams"].items():
            if isinstance(tm_val, list):
                for item in tm_val:
                    if isinstance(item, Mapping):
                        row = dict(item)
                        row.setdefault("team", tm_key)
                        rows.append(row)
        if rows:
            parsed_ok = True

    return rows, parsed_ok


def build_crc_tables_from_feeds(
    *,
    official_injury_report: dict[str, Any] | list[dict[str, Any]] | None = None,
    espn_injuries: list[dict[str, Any]] | None = None,
    prizepicks_lines: list[dict[str, Any]] | None = None,
    underdog_lines: list[dict[str, Any]] | None = None,
    include_implicit_active_official: bool = True,
    slate_teams: Sequence[str] | set[str] | frozenset[str] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Build 4-system stalk tables for CRC Sheaf Integrity audit."""
    official_rows_raw, official_ok = _extract_rows_from_official_report(
        official_injury_report
    )
    not_yet_submitted_teams: set[str] = set()
    if isinstance(official_injury_report, Mapping):
        for nys in official_injury_report.get("not_yet_submitted") or []:
            if isinstance(nys, Mapping):
                tm_u = _extract_team_abbr(nys)
                if tm_u:
                    not_yet_submitted_teams.add(tm_u)

    def _make_row(
        entity_id: str,
        raw_status: Any,
        raw_reason: Any = "",
        team: str = "",
        display_name: str = "",
    ) -> dict[str, Any]:
        avail, role = status_to_stalk(raw_status, raw_reason)
        canonical = classify_nba_injury_status(raw_status, raw_reason)
        return {
            "entity_id": entity_id,
            "display_name": display_name or entity_id,
            "team": normalize_nba_team(team),
            "canonical_status": canonical,
            "raw_status": str(raw_status or canonical),
            "availability_score": avail,
            "starter_role_score": role,
        }

    official_by_eid: dict[str, dict[str, Any]] = {}
    for row in official_rows_raw:
        nm = _extract_player_name(row)
        eid = normalize_player_name(nm)
        if not eid:
            continue
        raw_st = row.get("status") or row.get("current_status") or row.get("injury_status") or row.get("report_status") or "OUT"
        raw_rsn = row.get("reason") or row.get("injury") or row.get("comment") or ""
        official_by_eid[eid] = _make_row(
            eid, raw_st, raw_rsn, _extract_team_abbr(row), nm
        )

    espn_by_eid: dict[str, dict[str, Any]] = {}
    for row in espn_injuries or []:
        if not isinstance(row, Mapping):
            continue
        nm = _extract_player_name(row)
        eid = normalize_player_name(nm)
        if not eid:
            continue
        raw_st = row.get("status") or row.get("report_status") or row.get("injury_status") or "ACTIVE"
        raw_rsn = (
            row.get("reason")
            or row.get("short_comment")
            or row.get("long_comment")
            or row.get("shortComment")
            or row.get("longComment")
            or row.get("comment")
            or ""
        )
        espn_by_eid[eid] = _make_row(
            eid, raw_st, raw_rsn, _extract_team_abbr(row), nm
        )

    pp_by_eid: dict[str, dict[str, Any]] = {}
    for row in prizepicks_lines or []:
        if not isinstance(row, Mapping) or bool(row.get("is_combo")):
            continue
        nm = _extract_player_name(row)
        eid = normalize_player_name(nm)
        if not eid:
            continue
        raw_st = row.get("status") or ("OUT" if row.get("is_active") is False else "ACTIVE")
        candidate = _make_row(eid, raw_st, "", _extract_team_abbr(row), nm)
        prev = pp_by_eid.get(eid)
        if prev is None or candidate["availability_score"] > prev["availability_score"]:
            pp_by_eid[eid] = candidate

    ud_by_eid: dict[str, dict[str, Any]] = {}
    for row in underdog_lines or []:
        if not isinstance(row, Mapping) or bool(row.get("is_combo")):
            continue
        nm = _extract_player_name(row)
        eid = normalize_player_name(nm)
        if not eid:
            continue
        raw_st = row.get("status") or ("OUT" if row.get("is_active") is False else "ACTIVE")
        candidate = _make_row(eid, raw_st, "", _extract_team_abbr(row), nm)
        prev = ud_by_eid.get(eid)
        if prev is None or candidate["availability_score"] > prev["availability_score"]:
            ud_by_eid[eid] = candidate

    allowed_slate_teams = (
        {normalize_nba_team(str(t)) for t in slate_teams if str(t).strip()}
        if slate_teams
        else None
    )
    if include_implicit_active_official and official_ok:
        all_sec_eids = set(espn_by_eid) | set(pp_by_eid) | set(ud_by_eid)
        for eid in sorted(all_sec_eids):
            if eid not in official_by_eid:
                sample = (
                    espn_by_eid.get(eid)
                    or pp_by_eid.get(eid)
                    or ud_by_eid.get(eid)
                    or {}
                )
                sample_tm = str(sample.get("team") or "")
                if sample_tm and sample_tm in not_yet_submitted_teams:
                    continue
                if allowed_slate_teams is not None and (not sample_tm or sample_tm not in allowed_slate_teams):
                    continue
                official_by_eid[eid] = _make_row(
                    eid,
                    "ACTIVE",
                    "Not listed on parsed NBA official injury report",
                    sample_tm,
                    str(sample.get("display_name") or eid),
                )

    return {
        SOT_SYSTEM: [official_by_eid[k] for k in sorted(official_by_eid)],
        "espn_injuries": [espn_by_eid[k] for k in sorted(espn_by_eid)],
        "prizepicks_board": [pp_by_eid[k] for k in sorted(pp_by_eid)],
        "underdog_board": [ud_by_eid[k] for k in sorted(ud_by_eid)],
    }


def _coerce_table_rows(
    tables: Mapping[str, Sequence[Mapping[str, Any]]],
    feature_cols: tuple[str, ...],
) -> tuple[dict[str, list[dict[str, str]]], dict[str, dict[str, np.ndarray]]]:
    """Convert raw/mixed tables into string tables for product_modes AND float stalk maps."""
    str_tables: dict[str, list[dict[str, str]]] = {}
    stalks: dict[str, dict[str, np.ndarray]] = {}

    for sys_name, rows in tables.items():
        str_rows: list[dict[str, str]] = []
        sys_stalks: dict[str, np.ndarray] = {}
        for row in rows:
            eid = str(row.get("entity_id") or row.get("id") or "").strip()
            if not eid:
                nm = _extract_player_name(row)
                eid = normalize_player_name(nm)
            if not eid:
                continue

            if all(col in row and row[col] is not None for col in feature_cols):
                vec = np.array([float(row[col]) for col in feature_cols], dtype=float)
            else:
                avail, role = status_to_stalk(
                    row.get("status") or row.get("canonical_status") or "ACTIVE",
                    row.get("reason") or "",
                )
                vec = np.array([avail, role], dtype=float)

            sys_stalks[eid] = vec
            srow: dict[str, str] = {"entity_id": eid}
            for idx, col in enumerate(feature_cols):
                srow[col] = f"{float(vec[idx]):.6f}"
            if row.get("team"):
                srow["team"] = str(row["team"])
            if row.get("canonical_status"):
                srow["canonical_status"] = str(row["canonical_status"])
            str_rows.append(srow)

        str_tables[sys_name] = str_rows
        stalks[sys_name] = sys_stalks

    return str_tables, stalks


def run_nba_crc_sheaf_audit(
    tables: Mapping[str, Sequence[Mapping[str, Any]]] | None = None,
    *,
    official_injury_report: dict[str, Any] | list[dict[str, Any]] | None = None,
    espn_injuries: list[dict[str, Any]] | None = None,
    prizepicks_lines: list[dict[str, Any]] | None = None,
    underdog_lines: list[dict[str, Any]] | None = None,
    sot_system: str = SOT_SYSTEM,
    feature_cols: tuple[str, ...] = FEATURE_COLS,
    include_implicit_active_official: bool = True,
    slate_teams: Sequence[str] | set[str] | frozenset[str] | None = None,
) -> dict[str, Any]:
    """
    Run CRC Sheaf Integrity audit over multi-source NBA roster/availability tables.

    Calls `product_modes.entity_integrity_report` on the 4-source tables and pairs
    it with external-SoT `crc_connection` across secondary feeds so coordinated
    secondary agreement contradicting the NBA Official Injury PDF surfaces as
    `self_consistent_wrong_vs_ledger` (priority 100), while partial disagreement
    surfaces as `inconsistent_and_mismatched` (priority 40).
    """
    if tables is None:
        tables = build_crc_tables_from_feeds(
            official_injury_report=official_injury_report,
            espn_injuries=espn_injuries,
            prizepicks_lines=prizepicks_lines,
            underdog_lines=underdog_lines,
            include_implicit_active_official=include_implicit_active_official,
            slate_teams=slate_teams,
        )

    str_tables, stalks = _coerce_table_rows(tables, feature_cols)
    sot_stalks = stalks.get(sot_system, {})
    secondary_names = [s for s in str_tables if s != sot_system]

    if sot_stalks:
        eir_tables: dict[str, list[dict[str, str]]] = {
            sys_name: [row for row in rows if row.get("entity_id") in sot_stalks]
            for sys_name, rows in str_tables.items()
        }
    else:
        eir_tables = str_tables

    raw_report = entity_integrity_report(
        eir_tables,
        sot_system=sot_system,
        feature_cols=feature_cols,
    )

    raw_by_eid = {e["entity_id"]: dict(e) for e in raw_report.get("entities", [])}

    all_eids = sorted(
        set(raw_by_eid)
        | set(sot_stalks)
        | {eid for s in secondary_names for eid in stalks.get(s, {})}
    )

    entities: list[dict[str, Any]] = []
    for eid in all_eids:
        raw_entry = raw_by_eid.get(
            eid,
            {
                "entity_id": eid,
                "repair_class": "consistent",
                "relative": None,
                "energy": 0.0,
                "n_systems": 0,
                "priority": 0,
            },
        )
        sec_present = [s for s in secondary_names if eid in stalks.get(s, {})]
        sot_vec = sot_stalks.get(eid)

        if sot_vec is not None and len(sec_present) >= 2:
            sec_nodes = [f"{s}:{eid}" for s in sec_present]
            sec_feats = {f"{s}:{eid}": stalks[s][eid].copy() for s in sec_present}
            sec_maps = [
                EdgeMap(sec_nodes[i], sec_nodes[j], "same_person", 0.0)
                for i in range(len(sec_nodes))
                for j in range(i + 1, len(sec_nodes))
            ]
            sec_ref = {n: sot_vec.copy() for n in sec_nodes}
            sec_crc = crc_connection(sec_nodes, sec_maps, sec_feats, reference=sec_ref)
            rel_status = (sec_crc.relative or {}).get("status")
            energy = float(sec_crc.energy)
            repair_class = sec_crc.repair_class
            grounding_mismatch = float((sec_crc.relative or {}).get("grounding_mismatch", 0.0))
            priority = _crc_priority(rel_status, energy)
            n_systems = len(sec_present) + 1
        elif sot_vec is not None and len(sec_present) == 1:
            sec_vec = stalks[sec_present[0]][eid]
            mismatch = float(np.sum((sec_vec - sot_vec) ** 2))
            if mismatch > 1e-4:
                rel_status = "inconsistent_and_mismatched"
                repair_class = "statistical"
                energy = mismatch
                grounding_mismatch = mismatch
                priority = _crc_priority(rel_status, energy)
            else:
                rel_status = "aligned_with_reference"
                repair_class = "consistent"
                energy = 0.0
                grounding_mismatch = 0.0
                priority = 0
            n_systems = 2
        elif sot_vec is None and len(sec_present) >= 2:
            sec_nodes = [f"{s}:{eid}" for s in sec_present]
            sec_feats = {f"{s}:{eid}": stalks[s][eid].copy() for s in sec_present}
            sec_maps = [
                EdgeMap(sec_nodes[i], sec_nodes[j], "same_person", 0.0)
                for i in range(len(sec_nodes))
                for j in range(i + 1, len(sec_nodes))
            ]
            sec_crc = crc_connection(sec_nodes, sec_maps, sec_feats, reference=None)
            rel_status = "no_sot_available"
            energy = float(sec_crc.energy)
            repair_class = sec_crc.repair_class
            grounding_mismatch = 0.0
            priority = _crc_priority(None, energy)
            n_systems = len(sec_present)
        else:
            rel_status = raw_entry.get("relative") or ("no_sot_available" if sot_vec is None else "aligned_with_reference")
            repair_class = raw_entry.get("repair_class", "consistent")
            energy = float(raw_entry.get("energy", 0.0))
            grounding_mismatch = 0.0
            priority = int(raw_entry.get("priority", 0))
            n_systems = int(raw_entry.get("n_systems", len(sec_present) + (1 if sot_vec is not None else 0)))

        system_stalks: dict[str, list[float]] = {}
        if sot_vec is not None:
            system_stalks[sot_system] = [round(float(v), 4) for v in sot_vec]
        for s in sec_present:
            system_stalks[s] = [round(float(v), 4) for v in stalks[s][eid]]

        entities.append(
            {
                "entity_id": eid,
                "repair_class": repair_class,
                "relative": rel_status,
                "energy": round(float(energy), 6),
                "grounding_mismatch": round(float(grounding_mismatch), 6),
                "n_systems": n_systems,
                "priority": int(priority),
                "system_stalks": system_stalks,
            }
        )

    entities.sort(key=lambda e: (-e["priority"], -e["grounding_mismatch"], -e["energy"], e["entity_id"]))
    fraud = [e for e in entities if e["relative"] == "self_consistent_wrong_vs_ledger"]
    mismatched = [e for e in entities if e["relative"] == "inconsistent_and_mismatched"]
    clean = [e for e in entities if e["relative"] == "aligned_with_reference"]

    return {
        "mode": "entity_integrity",
        "sot_system": sot_system,
        "feature_cols": list(feature_cols),
        "summary": {
            "n_entities": len(entities),
            "n_fraud_flagged": len(fraud),
            "n_self_consistent_wrong_vs_ledger": len(fraud),
            "n_inconsistent_and_mismatched": len(mismatched),
            "n_noise": len(mismatched),
            "n_clean": len(clean),
        },
        "fraud_candidates": fraud,
        "mismatched_candidates": mismatched,
        "entities": entities,
        "by_entity": {e["entity_id"]: e for e in entities},
        "raw_entity_integrity_report": raw_report,
        "full_graph": raw_report.get("full_graph", {}),
    }


def run_nba_temporal_sheaf_audit(windows: list[dict[str, Any]]) -> dict[str, Any]:
    """Run windowed CRC temporal relative audit via vendored `temporal_relative_report`."""
    return temporal_relative_report(windows)


def detect_nba_book_pulled_stars(
    expected_starters: Mapping[str, Sequence[Any]] | Sequence[Mapping[str, Any]],
    prizepicks_lines: Sequence[Mapping[str, Any]] | None = None,
    underdog_lines: Sequence[Mapping[str, Any]] | None = None,
    *,
    excluded_players: Sequence[Any] | set[str] | None = None,
    min_team_props: int = 3,
    board_props: Sequence[Mapping[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """
    Flag any top-usage starter / expected starter with 0 props across PrizePicks
    and Underdog when teammates have >= `min_team_props` (default 3) props on board.
    """
    excluded_keys: set[str] = set()
    if excluded_players:
        for item in excluded_players:
            if isinstance(item, Mapping):
                nm = _extract_player_name(item)
            else:
                nm = str(item or "")
            norm = normalize_player_name(nm)
            if norm:
                excluded_keys.add(norm)
                excluded_keys.add(_canonical_match_key(norm))

    team_prop_counts: dict[str, int] = {}
    board_players: set[str] = set()
    board_match_keys: set[str] = set()
    board_players_by_team: dict[str, set[str]] = {}

    combined_props: list[Mapping[str, Any]] = []
    for src in (prizepicks_lines, underdog_lines, board_props):
        if src:
            combined_props.extend(src)

    for prop in combined_props:
        if not isinstance(prop, Mapping) or bool(prop.get("is_combo")):
            continue
        raw_st = str(prop.get("status") or "").strip().upper()
        if raw_st in {"OUT", "INACTIVE", "SUSPENDED"} or prop.get("is_active") is False:
            continue
        tm = _extract_team_abbr(prop)
        nm = _extract_player_name(prop)
        norm_nm = normalize_player_name(nm)
        if tm:
            team_prop_counts[tm] = team_prop_counts.get(tm, 0) + 1
        if norm_nm:
            board_players.add(norm_nm)
            board_match_keys.add(_canonical_match_key(norm_nm))
            if tm:
                board_players_by_team.setdefault(tm, set()).add(_canonical_match_key(norm_nm))

    starter_candidates: list[dict[str, Any]] = []
    if isinstance(expected_starters, Mapping):
        for tm_key, plist in expected_starters.items():
            tm_u = normalize_nba_team(str(tm_key))
            for item in plist or []:
                if isinstance(item, Mapping):
                    rec = dict(item)
                    rec.setdefault("team", tm_u)
                    starter_candidates.append(rec)
                else:
                    nm_str = str(item or "").strip()
                    if nm_str:
                        starter_candidates.append({"name": nm_str, "team": tm_u, "is_starter": True})
    else:
        for item in expected_starters or []:
            if isinstance(item, Mapping):
                starter_candidates.append(dict(item))

    flagged: list[dict[str, Any]] = []
    seen_norm: set[str] = set()

    for cand in starter_candidates:
        is_starter_flag = cand.get("is_starter", cand.get("starter"))
        if is_starter_flag is False:
            continue
        usage_rank = cand.get("usage_rank", cand.get("pos_rank"))
        if usage_rank is not None:
            try:
                if float(usage_rank) > 5.0 and not bool(cand.get("top_usage", False)):
                    continue
            except (TypeError, ValueError):
                pass

        raw_name = _extract_player_name(cand)
        norm_nm = normalize_player_name(raw_name)
        mkey = _canonical_match_key(norm_nm)
        tm = _extract_team_abbr(cand)
        if not norm_nm or not tm:
            continue
        if norm_nm in seen_norm:
            continue
        if norm_nm in excluded_keys or mkey in excluded_keys:
            continue

        tm_count = team_prop_counts.get(tm, 0)
        if tm_count < int(min_team_props):
            continue

        on_team_board = mkey in board_players_by_team.get(tm, set())
        on_any_board = norm_nm in board_players or mkey in board_match_keys
        if on_team_board or on_any_board:
            continue

        seen_norm.add(norm_nm)
        flagged.append(
            {
                "name": raw_name,
                "normalized_name": norm_nm,
                "team": tm,
                "position": str(cand.get("position") or cand.get("pos") or ""),
                "status": "BOOK_PULLED_LIKELY_OUT",
                "team_board_prop_count": tm_count,
                "reason": (
                    f"0 props across PrizePicks/Underdog on active {tm} board "
                    f"({tm_count} teammate props >= {int(min_team_props)})"
                ),
            }
        )

    flagged.sort(key=lambda r: (r["team"], r["normalized_name"]))
    return flagged


def _is_zero_appearance_exclusion_only(entry: Mapping[str, Any]) -> bool:
    reason = _strip_accents_ascii(
        str(entry.get("reason") or entry.get("exclusion_reason") or entry.get("injury") or "")
    ).lower()
    raw_st = classify_nba_injury_status(
        entry.get("status") or entry.get("report_status") or "",
        reason,
    )
    if raw_st in BLOCKED_CANONICAL_STATUSES and "0" not in reason and "zero" not in reason:
        return False

    zero_markers = (
        "0 games",
        "0 prior",
        "0 recent",
        "0 appearances",
        "0 minutes",
        "0 mins",
        "0 snaps",
        "zero games",
        "zero prior",
        "zero appearances",
        "no recent games",
        "no prior games",
    )
    if any(marker in reason for marker in zero_markers):
        return True
    for k in ("prior_games", "recent_games", "games_played", "gp_recent"):
        if k in entry and entry[k] is not None:
            try:
                if int(entry[k]) == 0 and raw_st not in BLOCKED_CANONICAL_STATUSES:
                    return True
            except (TypeError, ValueError):
                pass
    return False


def guard_nba_questionable_returners(
    excluded_players: Sequence[Mapping[str, Any]],
    live_statuses: Sequence[Mapping[str, Any]] | Mapping[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Returning-Star / Micah Parsons Rule for NBA:
    Never exclude a live QUESTIONABLE / PROBABLE / ACTIVE player purely for
    0 prior-week / recent-game appearances.
    Returns `(cleaned_excluded_players, restored_questionable_returners)`.
    """
    live_by_key: dict[str, tuple[str, str]] = {}
    if isinstance(live_statuses, Mapping):
        for k, v in live_statuses.items():
            norm = normalize_player_name(str(k))
            if not norm:
                continue
            if isinstance(v, Mapping):
                st_raw = v.get("status") or v.get("report_status") or v.get("injury_status") or ""
                rsn = v.get("reason") or ""
            else:
                st_raw = str(v or "")
                rsn = ""
            canon = classify_nba_injury_status(st_raw, rsn)
            live_by_key[norm] = (canon, str(st_raw))
            live_by_key[_canonical_match_key(norm)] = (canon, str(st_raw))
    else:
        for row in live_statuses or []:
            if not isinstance(row, Mapping):
                continue
            nm = _extract_player_name(row)
            norm = normalize_player_name(nm)
            if not norm:
                continue
            st_raw = row.get("status") or row.get("report_status") or row.get("injury_status") or ""
            rsn = row.get("reason") or row.get("comment") or ""
            canon = classify_nba_injury_status(st_raw, rsn)
            live_by_key[norm] = (canon, str(st_raw))
            live_by_key[_canonical_match_key(norm)] = (canon, str(st_raw))

    kept: list[dict[str, Any]] = []
    restored: list[dict[str, Any]] = []

    for ep in excluded_players or []:
        if not isinstance(ep, Mapping):
            continue
        nm = _extract_player_name(ep)
        norm = normalize_player_name(nm)
        mkey = _canonical_match_key(norm)
        live_hit = live_by_key.get(norm) or live_by_key.get(mkey)
        if live_hit is not None:
            live_canon, live_raw = live_hit
        else:
            live_canon = classify_nba_injury_status(
                ep.get("live_status") or ep.get("status") or "",
                ep.get("reason") or "",
            )
            live_raw = str(ep.get("live_status") or ep.get("status") or live_canon)

        if _is_zero_appearance_exclusion_only(ep) and live_canon in ALLOWED_RETURN_STATUSES:
            restored.append(
                {
                    **dict(ep),
                    "name": nm or norm,
                    "normalized_name": norm,
                    "team": _extract_team_abbr(ep),
                    "restored_live_status": live_canon,
                    "raw_live_status": live_raw,
                    "rule": "guard_nba_questionable_returners",
                }
            )
        else:
            kept.append(dict(ep))

    return kept, restored


def _collect_blocked_names(truth: Mapping[str, Any] | None) -> dict[str, str]:
    blocked: dict[str, str] = {}
    if not truth:
        return blocked

    def _add(name_val: Any, tag: str) -> None:
        if isinstance(name_val, Mapping):
            nm = _extract_player_name(name_val)
            st = str(name_val.get("status") or name_val.get("canonical_status") or tag)
        else:
            nm = str(name_val or "")
            st = tag
        norm = normalize_player_name(nm)
        if norm:
            blocked.setdefault(norm, st)
            blocked.setdefault(_canonical_match_key(norm), st)

    for item in truth.get("scratched_players") or []:
        _add(item, "SCRATCHED")
    for item in truth.get("scratched_player_records") or []:
        _add(item, "SCRATCHED")
    for item in truth.get("doubtful_players") or []:
        _add(item, "DOUBTFUL")
    for item in truth.get("doubtful_player_records") or []:
        _add(item, "DOUBTFUL")
    for item in truth.get("book_pulled_stars") or []:
        _add(item, "BOOK_PULLED_LIKELY_OUT")
    for item in truth.get("book_pulled_star_names") or []:
        _add(item, "BOOK_PULLED_LIKELY_OUT")
    for item in truth.get("excluded_players") or []:
        _add(item, "EXCLUDED")

    sheaf = truth.get("sheaf_audit") or {}
    if isinstance(sheaf, Mapping):
        for cand in sheaf.get("fraud_candidates") or []:
            if not isinstance(cand, Mapping):
                continue
            eid = str(cand.get("entity_id") or "")
            stalks = cand.get("system_stalks") or {}
            sot_vec = stalks.get(SOT_SYSTEM)
            if eid and isinstance(sot_vec, Sequence) and len(sot_vec) >= 1:
                if float(sot_vec[0]) <= 0.26:
                    _add(eid, "SHEAF_SOT_BLOCKED")

    return blocked


def _build_allowlist_lookup(truth: Mapping[str, Any] | None) -> dict[str, set[str]]:
    lookup: dict[str, set[str]] = {}
    if not truth:
        return lookup
    raw_map = truth.get("team_allowlists") or {}
    if not isinstance(raw_map, Mapping):
        return lookup
    for tm, plist in raw_map.items():
        tm_u = normalize_nba_team(str(tm))
        allowed_set: set[str] = set()
        for item in plist or []:
            nm = _extract_player_name(item) if isinstance(item, Mapping) else str(item or "")
            norm = normalize_player_name(nm)
            if norm:
                allowed_set.add(norm)
                allowed_set.add(_canonical_match_key(norm))
        if allowed_set:
            lookup[tm_u] = allowed_set
    return lookup


def assert_zero_nba_roster_contamination(
    payload: Any,
    truth: Mapping[str, Any] | None = None,
    *,
    context_label: str = "nba_stage0",
    enforce_allowlist: bool = True,
) -> dict[str, Any]:
    """
    Fail-closed scan verifying zero OUT/DOUBTFUL/G-League/Two-Way-Out/BOOK_PULLED
    contamination in any projection, card, allowlist, lineup, or text payload.
    """
    blocked = _collect_blocked_names(truth)
    allowlists = _build_allowlist_lookup(truth) if enforce_allowlist else {}
    checked_players: list[str] = []

    def _check_player_record(rec: Mapping[str, Any], path: str) -> None:
        raw_nm = _extract_player_name(rec)
        if not raw_nm:
            return
        norm = normalize_player_name(raw_nm)
        mkey = _canonical_match_key(norm)
        checked_players.append(norm)

        row_status_raw = (
            rec.get("status")
            or rec.get("injury_status")
            or rec.get("report_status")
            or rec.get("canonical_status")
            or ""
        )
        if row_status_raw:
            row_canon = classify_nba_injury_status(row_status_raw, rec.get("reason") or "")
            if row_canon in BLOCKED_CANONICAL_STATUSES:
                raise Stage0NbaRosterContaminationError(
                    f"STAGE0_NBA_CONTAMINATION [{context_label}] at {path}: "
                    f"player '{raw_nm}' carries blocked status '{row_canon}'"
                )

        if norm in blocked or mkey in blocked:
            reason_tag = blocked.get(norm) or blocked.get(mkey) or "BLOCKED"
            raise Stage0NbaRosterContaminationError(
                f"STAGE0_NBA_CONTAMINATION [{context_label}] at {path}: "
                f"blocked player '{raw_nm}' ({reason_tag}) present in active payload"
            )

        tm = _extract_team_abbr(rec)
        if enforce_allowlist and tm and tm in allowlists:
            tm_allowed = allowlists[tm]
            if norm not in tm_allowed and mkey not in tm_allowed:
                raise Stage0NbaRosterContaminationError(
                    f"STAGE0_NBA_CONTAMINATION [{context_label}] at {path}: "
                    f"player '{raw_nm}' is not in {tm} Stage-0 allowlist"
                )

    def _check_text(text: str, path: str) -> None:
        low = _fallback_normalize_player_name(text)
        allowed_markers = (
            "excluded",
            "scratched",
            "ruled out",
            "out ",
            " out",
            "doubtful",
            "book_pulled_likely_out",
            "book pulled",
            "quarantined",
            "g league",
            "two way",
            "inactive",
            "dnp",
            "suspended",
        )
        for bad_name, reason in blocked.items():
            if not bad_name or len(bad_name) < 4:
                continue
            pattern = re.compile(rf"\b{re.escape(bad_name)}\b")
            for m in pattern.finditer(low):
                win = low[max(0, m.start() - 80) : min(len(low), m.end() + 80)]
                if not any(mk in win for mk in allowed_markers):
                    raise Stage0NbaRosterContaminationError(
                        f"STAGE0_NBA_CONTAMINATION [{context_label}] at {path}: "
                        f"blocked player '{bad_name}' ({reason}) referenced without exclusion context"
                    )

    def _walk(obj: Any, path: str) -> None:
        if isinstance(obj, str):
            _check_text(obj, path)
            return
        if isinstance(obj, Mapping):
            _check_player_record(obj, path)
            for k, v in obj.items():
                k_str = str(k)
                if k_str in _AUDIT_CONTAINER_KEYS:
                    continue
                if k_str in {"allowlist", "team_allowlists"} and isinstance(v, Mapping):
                    for tm_k, plist in v.items():
                        tm_u = normalize_nba_team(str(tm_k))
                        if isinstance(plist, Sequence) and not isinstance(plist, (str, bytes)):
                            for idx, item in enumerate(plist):
                                if isinstance(item, Mapping):
                                    rec = dict(item)
                                    rec.setdefault("team", tm_u)
                                    _check_player_record(rec, f"{path}.{k_str}.{tm_u}[{idx}]")
                                else:
                                    _check_player_record(
                                        {"name": str(item), "team": tm_u},
                                        f"{path}.{k_str}.{tm_u}[{idx}]",
                                    )
                    continue
                if k_str in {"starters", "lineup", "active_players"} and isinstance(
                    v, Sequence
                ) and not isinstance(v, (str, bytes)):
                    parent_tm = _extract_team_abbr(obj)
                    for idx, item in enumerate(v):
                        if isinstance(item, Mapping):
                            rec = dict(item)
                            if parent_tm and not _extract_team_abbr(rec):
                                rec["team"] = parent_tm
                            _walk(rec, f"{path}.{k_str}[{idx}]")
                        elif isinstance(item, str):
                            _check_player_record(
                                {"name": item, "team": parent_tm},
                                f"{path}.{k_str}[{idx}]",
                            )
                    continue
                _walk(v, f"{path}.{k_str}")
            return
        if isinstance(obj, Sequence) and not isinstance(obj, (bytes, bytearray)):
            for idx, item in enumerate(obj):
                _walk(item, f"{path}[{idx}]")

    _walk(payload, "root")
    return {
        "passed": True,
        "context_label": context_label,
        "checked_players": checked_players,
        "blocked_count": len(blocked),
    }


def extract_confirmed_starters_from_espn_summary(
    summary: Mapping[str, Any] | None,
) -> dict[str, dict[str, Any]]:
    """
    Parse confirmed starters and active rosters per team from an ESPN NBA game summary.
    Returns `{team_abbr: {"starters": [...], "roster": [...], "event_id": ..., "tipoff_utc": ...}}`.
    """
    if not isinstance(summary, Mapping):
        return {}

    header = summary.get("header") or {}
    event_id = str(header.get("id") or summary.get("id") or "")
    comps = header.get("competitions") or []
    comp0 = comps[0] if comps and isinstance(comps[0], Mapping) else {}
    tipoff_utc = str(comp0.get("date") or summary.get("date") or "")

    teams_out: dict[str, dict[str, Any]] = {}

    def _ensure_team(tm_abbr: str) -> dict[str, Any]:
        tm_u = normalize_nba_team(tm_abbr)
        return teams_out.setdefault(
            tm_u,
            {
                "team": tm_u,
                "event_id": event_id,
                "tipoff_utc": tipoff_utc,
                "starters": [],
                "roster": [],
            },
        )

    boxscore = summary.get("boxscore") or {}
    for team_blk in boxscore.get("players") or []:
        if not isinstance(team_blk, Mapping):
            continue
        tm_obj = team_blk.get("team") or {}
        tm_abbr = str(tm_obj.get("abbreviation") or "")
        if not tm_abbr:
            continue
        bucket = _ensure_team(tm_abbr)
        seen_roster: set[str] = {normalize_player_name(x) for x in bucket["roster"]}
        seen_starters: set[str] = {normalize_player_name(x) for x in bucket["starters"]}

        for stat_blk in team_blk.get("statistics") or []:
            if not isinstance(stat_blk, Mapping):
                continue
            for ath_entry in stat_blk.get("athletes") or []:
                if not isinstance(ath_entry, Mapping):
                    continue
                ath = ath_entry.get("athlete") or {}
                nm = str(
                    ath.get("displayName")
                    or ath.get("fullName")
                    or ath.get("shortName")
                    or ath_entry.get("name")
                    or ""
                ).strip()
                norm = normalize_player_name(nm)
                if not norm:
                    continue
                if norm not in seen_roster:
                    seen_roster.add(norm)
                    bucket["roster"].append(norm)
                if bool(ath_entry.get("starter")) and norm not in seen_starters:
                    seen_starters.add(norm)
                    bucket["starters"].append(norm)

    for roster_blk in summary.get("rosters") or []:
        if not isinstance(roster_blk, Mapping):
            continue
        tm_obj = roster_blk.get("team") or {}
        tm_abbr = str(tm_obj.get("abbreviation") or roster_blk.get("abbreviation") or "")
        if not tm_abbr:
            continue
        bucket = _ensure_team(tm_abbr)
        seen_roster = {normalize_player_name(x) for x in bucket["roster"]}
        seen_starters = {normalize_player_name(x) for x in bucket["starters"]}
        for entry in roster_blk.get("roster") or roster_blk.get("entries") or []:
            if not isinstance(entry, Mapping):
                continue
            ath = entry.get("athlete") or entry
            nm = str(ath.get("displayName") or ath.get("fullName") or ath.get("name") or "").strip()
            norm = normalize_player_name(nm)
            if not norm:
                continue
            if entry.get("active", True) and norm not in seen_roster:
                seen_roster.add(norm)
                bucket["roster"].append(norm)
            if bool(entry.get("starter")) and norm not in seen_starters:
                seen_starters.add(norm)
                bucket["starters"].append(norm)

    if (
        summary.get("starters_source") != "prior_game_lake_fallback"
        and isinstance(summary.get("starters"), Mapping)
    ):
        for tm_k, slist in summary["starters"].items():
            bucket = _ensure_team(str(tm_k))
            seen_starters = {normalize_player_name(x) for x in bucket["starters"]}
            seen_roster = {normalize_player_name(x) for x in bucket["roster"]}
            for item in slist or []:
                nm = _extract_player_name(item) if isinstance(item, Mapping) else str(item or "")
                norm = normalize_player_name(nm)
                if norm:
                    if norm not in seen_starters:
                        seen_starters.add(norm)
                        bucket["starters"].append(norm)
                    if norm not in seen_roster:
                        seen_roster.add(norm)
                        bucket["roster"].append(norm)

    return teams_out


def _resolve_minutes_to_tipoff(
    tipoff_utc: str | None,
    now_utc: datetime | None = None,
) -> float | None:
    if not tipoff_utc:
        return None
    try:
        dt = datetime.fromisoformat(str(tipoff_utc).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        ref = now_utc or datetime.now(timezone.utc)
        if ref.tzinfo is None:
            ref = ref.replace(tzinfo=timezone.utc)
        return (dt - ref).total_seconds() / 60.0
    except Exception:
        return None


def assert_nba_t30m_starting5_and_allowlist(
    payload: Any,
    truth: Mapping[str, Any] | None = None,
    *,
    game_id: str | None = None,
    team: str | None = None,
    minutes_to_tipoff: float | None = None,
    espn_summary: Mapping[str, Any] | None = None,
    require_t30m_starters: bool = True,
    context_label: str = "nba_t30m_gate",
) -> dict[str, Any]:
    """
    Enforce Stage-0 zero-contamination allowlist AND T-30m confirmed starting-5 gate.

    When `minutes_to_tipoff <= 30.0` (either passed directly or derived from `truth`),
    every targeted game/team MUST have 5 confirmed starters that do not contradict
    scratched/doubtful/book-pulled players or projected starters in `payload`.
    """
    contam_receipt = assert_zero_nba_roster_contamination(
        payload,
        truth,
        context_label=context_label,
    )

    blocked = _collect_blocked_names(truth)
    confirmed_map: dict[str, dict[str, Any]] = {}
    if espn_summary is not None:
        parsed = extract_confirmed_starters_from_espn_summary(espn_summary)
        gid = str(game_id or espn_summary.get("id") or "injected_game")
        confirmed_map[gid] = {"teams": parsed}

    truth_confirmed = (truth or {}).get("confirmed_starters_by_game") or {}
    if isinstance(truth_confirmed, Mapping):
        for gid, gval in truth_confirmed.items():
            if gid not in confirmed_map and isinstance(gval, Mapping):
                confirmed_map[str(gid)] = dict(gval)

    eff_minutes = minutes_to_tipoff
    if eff_minutes is None and truth and game_id:
        for g in truth.get("games") or []:
            if isinstance(g, Mapping) and str(g.get("event_id") or g.get("game_id")) == str(game_id):
                eff_minutes = g.get("minutes_to_tipoff")
                if eff_minutes is None:
                    eff_minutes = _resolve_minutes_to_tipoff(g.get("tipoff_utc"))
                break

    t30m_active = bool(
        require_t30m_starters
        and eff_minutes is not None
        and float(eff_minutes) <= 30.0
    )

    verified_starters: dict[str, list[str]] = {}
    if t30m_active:
        target_team = normalize_nba_team(team) if team else None
        candidate_games = (
            {str(game_id): confirmed_map.get(str(game_id), {})}
            if game_id
            else confirmed_map
        )
        if not candidate_games:
            raise Stage0NbaRosterContaminationError(
                f"STAGE0_T30M_STARTERS_MISSING [{context_label}]: "
                f"minutes_to_tipoff={eff_minutes:.1f} <= 30m but no confirmed_starters_by_game available"
            )

        matched_any_team = False
        for gid, gdata in candidate_games.items():
            teams_blk = gdata.get("teams") if isinstance(gdata, Mapping) and "teams" in gdata else gdata
            if not isinstance(teams_blk, Mapping) or not teams_blk:
                if game_id or target_team:
                    raise Stage0NbaRosterContaminationError(
                        f"STAGE0_T30M_STARTERS_MISSING [{context_label}]: "
                        f"no team starter blocks for game '{gid}' at T-{eff_minutes:.1f}m"
                    )
                continue

            for tm_k, tm_val in teams_blk.items():
                tm_u = normalize_nba_team(str(tm_k))
                if target_team and tm_u != target_team:
                    continue
                matched_any_team = True
                raw_starters = (
                    tm_val.get("starters") if isinstance(tm_val, Mapping) else tm_val
                )
                starters_norm = [
                    normalize_player_name(
                        _extract_player_name(x) if isinstance(x, Mapping) else str(x)
                    )
                    for x in (raw_starters or [])
                ]
                starters_norm = [s for s in starters_norm if s]
                if len(starters_norm) != 5:
                    raise Stage0NbaRosterContaminationError(
                        f"STAGE0_T30M_STARTERS_INCOMPLETE [{context_label}]: "
                        f"{tm_u} in game '{gid}' has {len(starters_norm)} confirmed starters "
                        f"(expected 5) at T-{eff_minutes:.1f}m"
                    )

                for st_name in starters_norm:
                    mkey = _canonical_match_key(st_name)
                    if st_name in blocked or mkey in blocked:
                        raise Stage0NbaRosterContaminationError(
                            f"STAGE0_T30M_STARTER_CONTRADICTION [{context_label}]: "
                            f"confirmed starter '{st_name}' ({tm_u}) is marked blocked ({blocked.get(st_name) or blocked.get(mkey)})"
                        )

                verified_starters[tm_u] = starters_norm

        if target_team and not matched_any_team:
            raise Stage0NbaRosterContaminationError(
                f"STAGE0_T30M_STARTERS_MISSING [{context_label}]: "
                f"confirmed starters missing for team '{target_team}' at T-{eff_minutes:.1f}m"
            )

        if isinstance(payload, Mapping) and verified_starters:
            proj_starters_raw = payload.get("starters") or payload.get("projected_starters")
            if isinstance(proj_starters_raw, Mapping):
                for p_tm, p_list in proj_starters_raw.items():
                    p_tm_u = normalize_nba_team(str(p_tm))
                    if p_tm_u in verified_starters:
                        conf_keys = {_canonical_match_key(s) for s in verified_starters[p_tm_u]}
                        for item in p_list or []:
                            nm = _extract_player_name(item) if isinstance(item, Mapping) else str(item)
                            if _canonical_match_key(nm) not in conf_keys:
                                raise Stage0NbaRosterContaminationError(
                                    f"STAGE0_T30M_LINEUP_CONTRADICTION [{context_label}]: "
                                    f"projected starter '{nm}' ({p_tm_u}) contradicts ESPN T-30m confirmed starting 5"
                                )
            elif isinstance(proj_starters_raw, Sequence) and not isinstance(proj_starters_raw, (str, bytes)):
                if target_team and target_team in verified_starters:
                    conf_keys = {_canonical_match_key(s) for s in verified_starters[target_team]}
                    for item in proj_starters_raw:
                        nm = _extract_player_name(item) if isinstance(item, Mapping) else str(item)
                        if _canonical_match_key(nm) not in conf_keys:
                            raise Stage0NbaRosterContaminationError(
                                f"STAGE0_T30M_LINEUP_CONTRADICTION [{context_label}]: "
                                f"projected starter '{nm}' ({target_team}) contradicts ESPN T-30m confirmed starting 5"
                            )

    return {
        "passed": True,
        "context_label": context_label,
        "t30m_enforced": t30m_active,
        "minutes_to_tipoff": eff_minutes,
        "verified_starters": verified_starters,
        "contamination_check": contam_receipt,
    }


def _fetch_live_feeds_bundle(
    date_yyyymmdd: str,
    *,
    use_cache: bool = True,
    offline: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Clean runtime wrapper around `intelligence.nba.nba_live_feeds` with offline fallback."""
    feed_status: dict[str, Any] = {
        "offline_mode": bool(offline),
        "live_feeds_module_available": False,
        "errors": {},
    }
    bundle: dict[str, Any] = {
        "official_injury_report": None,
        "espn_scoreboard": {"events": []},
        "espn_injuries": [],
        "espn_summaries": {},
        "prizepicks_lines": [],
        "underdog_lines": [],
    }
    if offline:
        return bundle, feed_status

    mod = _get_live_feeds_module()
    if mod is None:
        raise NbaRosterFreshnessError("intelligence.nba.nba_live_feeds unavailable")

    feed_status["live_feeds_module_available"] = True

    def _validate_fresh_payload(name: str, payload: Any, max_age_minutes: float = 120.0) -> None:
        if not isinstance(payload, Mapping):
            return
        if str(payload.get("status") or "").strip().lower() == "error" or bool(payload.get("error")):
            err_msg = str(payload.get("error") or "feed returned error status")
            feed_status["errors"][name] = err_msg
            feed_status[name] = "error"
            raise NbaRosterFreshnessError(f"Live NBA feed '{name}' failed: {err_msg}")
        if bool(payload.get("stale")):
            feed_status["errors"][name] = "stale feed payload"
            feed_status[name] = "stale"
            raise NbaRosterFreshnessError(f"Live NBA feed '{name}' is stale")
        fetched_raw = payload.get("fetched_at_utc")
        if fetched_raw:
            try:
                f_dt = datetime.fromisoformat(str(fetched_raw).replace("Z", "+00:00"))
                if f_dt.tzinfo is None:
                    f_dt = f_dt.replace(tzinfo=timezone.utc)
                age_min = (datetime.now(timezone.utc) - f_dt.astimezone(timezone.utc)).total_seconds() / 60.0
                if age_min > max_age_minutes:
                    feed_status["errors"][name] = f"stale_age_min={age_min:.1f}"
                    feed_status[name] = "stale"
                    raise NbaRosterFreshnessError(
                        f"Live NBA feed '{name}' is stale ({age_min:.1f}m > {max_age_minutes:.1f}m)"
                    )
            except ValueError:
                pass

    def _safe_call(
        name: str,
        fn_name: str,
        *args: Any,
        default: Any,
        required: bool = False,
        **kwargs: Any,
    ) -> Any:
        fn = getattr(mod, fn_name, None)
        if fn is None:
            feed_status["errors"][name] = f"missing {fn_name}"
            if required:
                raise NbaRosterFreshnessError(f"Required live NBA feed '{name}' missing {fn_name}")
            return default
        try:
            res = fn(*args, **kwargs)
            if required:
                _validate_fresh_payload(name, res)
            feed_status[name] = "ok"
            return res
        except NbaRosterFreshnessError:
            raise
        except Exception as exc:
            feed_status["errors"][name] = f"{type(exc).__name__}: {exc}"
            feed_status[name] = "error"
            if required:
                raise NbaRosterFreshnessError(
                    f"Required live NBA feed '{name}' unreachable: {type(exc).__name__}: {exc}"
                ) from exc
            return default

    bundle["official_injury_report"] = _safe_call(
        "official_nba_injury_report",
        "fetch_official_nba_injury_report",
        use_cache=use_cache,
        default=None,
        required=True,
    )
    bundle["espn_scoreboard"] = _safe_call(
        "espn_scoreboard",
        "fetch_espn_scoreboard",
        date_yyyymmdd=date_yyyymmdd,
        use_cache=use_cache,
        default={"events": []},
        required=True,
    )
    bundle["espn_injuries"] = _safe_call(
        "espn_injuries",
        "fetch_espn_injuries",
        use_cache=use_cache,
        default=[],
        required=True,
    )
    bundle["prizepicks_lines"] = _safe_call(
        "prizepicks_nba",
        "fetch_prizepicks_nba",
        use_cache=use_cache,
        default=[],
        required=False,
    )
    bundle["underdog_lines"] = _safe_call(
        "underdog_nba",
        "fetch_underdog_nba",
        use_cache=use_cache,
        default=[],
        required=False,
    )

    events = (bundle["espn_scoreboard"] or {}).get("events") or []
    summaries: dict[str, Any] = {}
    summary_fn = getattr(mod, "fetch_espn_game_summary", None)
    if summary_fn is not None:
        for ev in events:
            if not isinstance(ev, Mapping):
                continue
            eid = str(ev.get("event_id") or ev.get("id") or "")
            if not eid:
                continue
            try:
                s_res = summary_fn(eid, use_cache=use_cache)
                _validate_fresh_payload(f"espn_summary_{eid}", s_res)
                summaries[eid] = s_res
            except NbaRosterFreshnessError:
                raise
            except Exception as exc:
                feed_status["errors"][f"espn_summary_{eid}"] = f"{type(exc).__name__}: {exc}"
                raise NbaRosterFreshnessError(
                    f"Required live NBA feed 'espn_summary_{eid}' unreachable: {type(exc).__name__}: {exc}"
                ) from exc
    bundle["espn_summaries"] = summaries
    feed_status["espn_summaries_count"] = len(summaries)
    return bundle, feed_status


def _normalize_slate_date(slate_date: str | None) -> tuple[str, str]:
    if not slate_date:
        dt = datetime.now(timezone.utc)
        return dt.strftime("%Y-%m-%d"), dt.strftime("%Y%m%d")
    clean = str(slate_date).strip()
    if len(clean) == 8 and clean.isdigit():
        return f"{clean[:4]}-{clean[4:6]}-{clean[6:8]}", clean
    return clean, clean.replace("-", "")


def build_and_write_stage0_truth(
    slate_date: str | None = None,
    *,
    use_cache: bool = True,
    offline: bool = False,
    official_injury_report: dict[str, Any] | list[dict[str, Any]] | None = None,
    espn_scoreboard: dict[str, Any] | None = None,
    espn_injuries: list[dict[str, Any]] | None = None,
    espn_summaries: dict[str, dict[str, Any]] | None = None,
    prizepicks_lines: list[dict[str, Any]] | None = None,
    underdog_lines: list[dict[str, Any]] | None = None,
    expected_starters: Mapping[str, Sequence[Any]] | Sequence[Mapping[str, Any]] | None = None,
    zero_appearance_exclusions: Sequence[Mapping[str, Any]] | None = None,
    output_dir: Path | None = None,
    write_files: bool = True,
) -> dict[str, Any]:
    """
    Build unified NBA Stage-0 truth and write `stage0_truth_<YYYY-MM-DD>.json`
    plus `stage0_truth_latest.json` under `data/nba/`.
    """
    iso_date, yyyymmdd = _normalize_slate_date(slate_date)
    now_utc = datetime.now(timezone.utc)

    need_live = (
        official_injury_report is None
        and espn_scoreboard is None
        and espn_injuries is None
        and espn_summaries is None
        and prizepicks_lines is None
        and underdog_lines is None
    )
    if need_live:
        bundle, feed_status = _fetch_live_feeds_bundle(
            yyyymmdd, use_cache=use_cache, offline=offline
        )
    else:
        bundle = {}
        feed_status = {"offline_mode": bool(offline), "injected_inputs": True, "errors": {}}

    eff_official = (
        official_injury_report
        if official_injury_report is not None
        else bundle.get("official_injury_report")
    )
    eff_scoreboard = (
        espn_scoreboard
        if espn_scoreboard is not None
        else (bundle.get("espn_scoreboard") or {"events": []})
    )
    eff_espn_inj = (
        list(espn_injuries)
        if espn_injuries is not None
        else list(bundle.get("espn_injuries") or [])
    )
    eff_summaries = (
        dict(espn_summaries)
        if espn_summaries is not None
        else dict(bundle.get("espn_summaries") or {})
    )
    eff_pp = (
        list(prizepicks_lines)
        if prizepicks_lines is not None
        else list(bundle.get("prizepicks_lines") or [])
    )
    eff_ud = (
        list(underdog_lines)
        if underdog_lines is not None
        else list(bundle.get("underdog_lines") or [])
    )

    slate_teams_set: set[str] = set()
    for ev in (eff_scoreboard or {}).get("events") or []:
        if not isinstance(ev, Mapping):
            continue
        for k_tm in ("away_team", "home_team"):
            t_u = normalize_nba_team(str(ev.get(k_tm) or ""))
            if t_u:
                slate_teams_set.add(t_u)
        comps = ev.get("competitions") or []
        if comps and isinstance(comps[0], Mapping):
            for comp_tm in comps[0].get("competitors") or []:
                if isinstance(comp_tm, Mapping):
                    t_u = normalize_nba_team(str((comp_tm.get("team") or {}).get("abbreviation") or ""))
                    if t_u:
                        slate_teams_set.add(t_u)

    sheaf_audit = run_nba_crc_sheaf_audit(
        official_injury_report=eff_official,
        espn_injuries=eff_espn_inj,
        prizepicks_lines=eff_pp,
        underdog_lines=eff_ud,
        slate_teams=sorted(slate_teams_set) if slate_teams_set else None,
    )

    # Consolidate player availability records across official PDF (SoT) and ESPN
    official_rows_raw, _ = _extract_rows_from_official_report(eff_official)
    records_by_norm: dict[str, dict[str, Any]] = {}

    for row in eff_espn_inj:
        if not isinstance(row, Mapping):
            continue
        nm = _extract_player_name(row)
        norm = normalize_player_name(nm)
        if not norm:
            continue
        raw_st = row.get("status") or row.get("report_status") or row.get("injury_status") or ""
        raw_rsn = (
            row.get("reason")
            or row.get("short_comment")
            or row.get("long_comment")
            or row.get("shortComment")
            or row.get("longComment")
            or row.get("comment")
            or ""
        )
        canon = classify_nba_injury_status(raw_st, raw_rsn)
        records_by_norm[norm] = {
            "name": nm,
            "normalized_name": norm,
            "team": _extract_team_abbr(row),
            "canonical_status": canon,
            "raw_status": str(raw_st),
            "reason": _strip_accents_ascii(str(raw_rsn)),
            "source": "espn_injuries",
        }

    for row in official_rows_raw:
        nm = _extract_player_name(row)
        norm = normalize_player_name(nm)
        if not norm:
            continue
        raw_st = row.get("status") or row.get("current_status") or row.get("injury_status") or row.get("report_status") or "OUT"
        raw_rsn = row.get("reason") or row.get("injury") or row.get("comment") or ""
        canon = classify_nba_injury_status(raw_st, raw_rsn)
        records_by_norm[norm] = {
            "name": nm,
            "normalized_name": norm,
            "team": _extract_team_abbr(row),
            "canonical_status": canon,
            "raw_status": str(raw_st),
            "reason": _strip_accents_ascii(str(raw_rsn)),
            "source": SOT_SYSTEM,
        }

    # If CRC sheaf flagged self_consistent_wrong_vs_ledger where SoT stalk <= 0.26, enforce SoT block
    for fc in sheaf_audit.get("fraud_candidates") or []:
        eid = str(fc.get("entity_id") or "")
        sot_vec = (fc.get("system_stalks") or {}).get(SOT_SYSTEM)
        if eid and isinstance(sot_vec, Sequence) and len(sot_vec) >= 1 and float(sot_vec[0]) <= 0.26:
            if eid not in records_by_norm:
                records_by_norm[eid] = {
                    "name": eid,
                    "normalized_name": eid,
                    "team": "",
                    "canonical_status": "OUT" if float(sot_vec[0]) == 0.0 else "DOUBTFUL",
                    "raw_status": "OUT" if float(sot_vec[0]) == 0.0 else "DOUBTFUL",
                    "reason": "CRC Sheaf self_consistent_wrong_vs_ledger against Official NBA PDF",
                    "source": SOT_SYSTEM,
                }

    scratched_records: list[dict[str, Any]] = []
    doubtful_records: list[dict[str, Any]] = []
    questionable_live_rows: list[dict[str, Any]] = []

    for norm in sorted(records_by_norm):
        rec = records_by_norm[norm]
        canon = rec["canonical_status"]
        if canon in SCRATCHED_CANONICAL_STATUSES:
            scratched_records.append(rec)
        elif canon in DOUBTFUL_CANONICAL_STATUSES:
            doubtful_records.append(rec)
        elif canon in ALLOWED_RETURN_STATUSES:
            questionable_live_rows.append(rec)

    # Apply returning-star guard if zero-appearance exclusions were supplied
    live_status_rows = list(records_by_norm.values())
    _, restored_returners = guard_nba_questionable_returners(
        list(zero_appearance_exclusions or []),
        live_status_rows,
    )
    restored_by_norm = {r["normalized_name"]: r for r in restored_returners}
    for rec in questionable_live_rows:
        if rec["canonical_status"] == "QUESTIONABLE" and rec["normalized_name"] not in restored_by_norm:
            restored_returners.append(
                {
                    "name": rec["name"],
                    "normalized_name": rec["normalized_name"],
                    "team": rec["team"],
                    "restored_live_status": rec["canonical_status"],
                    "reason": rec["reason"],
                    "rule": "live_questionable_preserved",
                }
            )

    # Parse scoreboard & game summaries for starters & active rosters
    games: list[dict[str, Any]] = []
    confirmed_starters_by_game: dict[str, Any] = {}
    roster_by_team: dict[str, set[str]] = {}
    derived_expected_starters: dict[str, list[dict[str, Any]]] = {}

    for ev in (eff_scoreboard or {}).get("events") or []:
        if not isinstance(ev, Mapping):
            continue
        gid = str(ev.get("event_id") or ev.get("id") or "")
        comps = ev.get("competitions") or []
        comp0 = comps[0] if comps and isinstance(comps[0], Mapping) else {}
        away_tm = normalize_nba_team(str(ev.get("away_team") or ""))
        home_tm = normalize_nba_team(str(ev.get("home_team") or ""))
        if not away_tm or not home_tm:
            for comp_tm in comp0.get("competitors") or []:
                if not isinstance(comp_tm, Mapping):
                    continue
                tm_abbr = normalize_nba_team(str((comp_tm.get("team") or {}).get("abbreviation") or ""))
                if comp_tm.get("homeAway") == "home":
                    home_tm = home_tm or tm_abbr
                else:
                    away_tm = away_tm or tm_abbr
        tip_utc = str(ev.get("date") or comp0.get("date") or "")
        mins = _resolve_minutes_to_tipoff(tip_utc, now_utc)
        st_type = (ev.get("status") or {}).get("type") or {}
        state_val = str(ev.get("status_state") or st_type.get("state") or "")
        games.append(
            {
                "event_id": gid,
                "away_team": away_tm,
                "home_team": home_tm,
                "matchup": (
                    f"{away_tm}@{home_tm}"
                    if away_tm and home_tm
                    else str(ev.get("short_name") or ev.get("shortName") or "")
                ),
                "tipoff_utc": tip_utc,
                "minutes_to_tipoff": round(mins, 2) if mins is not None else None,
                "state": state_val,
            }
        )

    for gid, summary in eff_summaries.items():
        parsed_teams = extract_confirmed_starters_from_espn_summary(summary)
        if parsed_teams and any(
            tdata.get("starters") or tdata.get("roster") for tdata in parsed_teams.values()
        ):
            confirmed_starters_by_game[str(gid)] = {"teams": parsed_teams}
        for tm_u, tdata in parsed_teams.items():
            for nm in tdata.get("roster") or []:
                roster_by_team.setdefault(tm_u, set()).add(nm)
            for nm in tdata.get("starters") or []:
                roster_by_team.setdefault(tm_u, set()).add(nm)
                derived_expected_starters.setdefault(tm_u, []).append(
                    {"name": nm, "team": tm_u, "is_starter": True}
                )
        if isinstance(summary, Mapping):
            fb_map = summary.get("projected_starters_fallback")
            if not isinstance(fb_map, Mapping) and summary.get("starters_source") == "prior_game_lake_fallback":
                fb_map = summary.get("starters")
            if isinstance(fb_map, Mapping):
                for tm_k, slist in fb_map.items():
                    tm_u = normalize_nba_team(str(tm_k or ""))
                    if not tm_u:
                        continue
                    existing_names = {
                        normalize_player_name(str(x.get("name") or ""))
                        for x in derived_expected_starters.get(tm_u, [])
                    }
                    for item in slist or []:
                        nm = _extract_player_name(item) if isinstance(item, Mapping) else str(item or "")
                        norm_nm = normalize_player_name(nm)
                        if norm_nm:
                            roster_by_team.setdefault(tm_u, set()).add(norm_nm)
                            if norm_nm not in existing_names:
                                existing_names.add(norm_nm)
                                derived_expected_starters.setdefault(tm_u, []).append(
                                    {
                                        "name": norm_nm,
                                        "team": tm_u,
                                        "is_starter": True,
                                        "source": "prior_game_lake_fallback",
                                    }
                                )

    if expected_starters is None and games:
        missing_starter_teams: list[str] = []
        for gm in games:
            for tk in (gm.get("away_team"), gm.get("home_team")):
                tm_u = normalize_nba_team(str(tk or ""))
                if tm_u and len(derived_expected_starters.get(tm_u) or []) < 5:
                    if tm_u not in missing_starter_teams:
                        missing_starter_teams.append(tm_u)
        if missing_starter_teams:
            try:
                live_mod = _get_live_feeds_module()
                lake_fn = getattr(live_mod, "load_prior_game_lake_starters", None)
                if callable(lake_fn):
                    lake_starters = lake_fn(teams=missing_starter_teams)
                    for tm_u, st_names in (lake_starters or {}).items():
                        existing_names = {
                            normalize_player_name(str(x.get("name") or ""))
                            for x in derived_expected_starters.get(tm_u, [])
                        }
                        for nm in st_names or []:
                            norm_nm = normalize_player_name(nm)
                            if norm_nm and norm_nm not in existing_names:
                                existing_names.add(norm_nm)
                                roster_by_team.setdefault(tm_u, set()).add(norm_nm)
                                derived_expected_starters.setdefault(tm_u, []).append(
                                    {
                                        "name": norm_nm,
                                        "team": tm_u,
                                        "is_starter": True,
                                        "source": "prior_game_lake_fallback",
                                    }
                                )
            except NbaRosterFreshnessError:
                pass

    eff_expected_starters = (
        expected_starters if expected_starters is not None else derived_expected_starters
    )

    already_excluded_for_book_pull = scratched_records + doubtful_records
    book_pulled_stars = detect_nba_book_pulled_stars(
        eff_expected_starters,
        prizepicks_lines=eff_pp,
        underdog_lines=eff_ud,
        excluded_players=already_excluded_for_book_pull,
    )

    # Add prop-board players and questionable returners into team roster pools
    for prop in eff_pp + eff_ud:
        if not isinstance(prop, Mapping) or bool(prop.get("is_combo")):
            continue
        tm = _extract_team_abbr(prop)
        nm = normalize_player_name(_extract_player_name(prop))
        if tm and nm:
            roster_by_team.setdefault(tm, set()).add(nm)
    for rec in questionable_live_rows + restored_returners:
        tm = str(rec.get("team") or "")
        nm = str(rec.get("normalized_name") or "")
        if tm and nm:
            roster_by_team.setdefault(tm, set()).add(nm)

    scratched_names = sorted({r["normalized_name"] for r in scratched_records})
    doubtful_names = sorted({r["normalized_name"] for r in doubtful_records})
    book_pulled_names = sorted({r["normalized_name"] for r in book_pulled_stars})
    blocked_all = set(scratched_names) | set(doubtful_names) | set(book_pulled_names)
    blocked_match_keys = {_canonical_match_key(n) for n in blocked_all}

    team_allowlists: dict[str, list[str]] = {}
    for tm_u in sorted(roster_by_team):
        eligible = sorted(
            n
            for n in roster_by_team[tm_u]
            if n not in blocked_all and _canonical_match_key(n) not in blocked_match_keys
        )
        team_allowlists[tm_u] = eligible

    truth: dict[str, Any] = {
        "schema": "gse-nba-stage0-truth-v1",
        "slate_date": iso_date,
        "generated_at_utc": now_utc.isoformat(),
        "scratched_players": scratched_names,
        "scratched_player_records": scratched_records,
        "doubtful_players": doubtful_names,
        "doubtful_player_records": doubtful_records,
        "questionable_returners": restored_returners,
        "questionable_returner_names": sorted({r["normalized_name"] for r in restored_returners}),
        "book_pulled_stars": book_pulled_stars,
        "book_pulled_star_names": book_pulled_names,
        "sheaf_audit": sheaf_audit,
        "confirmed_starters_by_game": confirmed_starters_by_game,
        "team_allowlists": team_allowlists,
        "games": games,
        "feed_status": feed_status,
    }
    canonical_json = json.dumps(truth, sort_keys=True, ensure_ascii=True)
    truth["stage0_receipt_sha256"] = hashlib.sha256(canonical_json.encode("ascii")).hexdigest()

    if write_files:
        out_dir = Path(output_dir) if output_dir is not None else (REPO_ROOT / "data" / "nba")
        out_dir.mkdir(parents=True, exist_ok=True)
        dated_path = out_dir / f"stage0_truth_{iso_date}.json"
        latest_path = out_dir / "stage0_truth_latest.json"
        payload_text = json.dumps(truth, indent=2, ensure_ascii=True) + "\n"
        dated_path.write_text(payload_text, encoding="ascii")
        latest_path.write_text(payload_text, encoding="ascii")

    return truth


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build NBA Stage-0 Roster, Official Injury PDF & Lineup Truth."
    )
    parser.add_argument("--date", default=None, help="Slate date YYYY-MM-DD or YYYYMMDD")
    parser.add_argument("--no-cache", action="store_true", help="Bypass live feed cache")
    parser.add_argument("--offline", action="store_true", help="Run without live network calls")
    parser.add_argument("--output-dir", default=None, help="Override output directory")
    args = parser.parse_args()

    out_dir = Path(args.output_dir) if args.output_dir else None
    truth = build_and_write_stage0_truth(
        slate_date=args.date,
        use_cache=not args.no_cache,
        offline=args.offline,
        output_dir=out_dir,
        write_files=True,
    )
    summary = truth["sheaf_audit"]["summary"]
    print(
        json.dumps(
            {
                "slate_date": truth["slate_date"],
                "scratched_count": len(truth["scratched_players"]),
                "doubtful_count": len(truth["doubtful_players"]),
                "questionable_returners_count": len(truth["questionable_returners"]),
                "book_pulled_stars_count": len(truth["book_pulled_stars"]),
                "sheaf_summary": summary,
                "stage0_receipt_sha256": truth["stage0_receipt_sha256"],
            },
            indent=2,
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
