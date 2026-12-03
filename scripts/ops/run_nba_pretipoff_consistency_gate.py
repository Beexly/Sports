#!/usr/bin/env python3
"""
scripts/ops/run_nba_pretipoff_consistency_gate.py

GSE Non-Bypassable NBA Pre-Tipoff Consistency Gate (w4-s03).
Mirrors `scripts/ops/run_pregame_consistency_gate.py` for NBA:
  a) T-30m confirmed starting-5 check via `assert_nba_t30m_starting5_and_allowlist`
     whenever any game is within 30 minutes of tipoff.
  b) Zero OUT / DOUBTFUL / BOOK_PULLED_LIKELY_OUT contamination on any active
     lineup, prop, paper play, receipt, or markdown dossier.
  c) Filipe Table 5.21 conservation (max_abs_err < 1e-6, 240+25*OT min,
     mean TeamFGA in [78.0, 98.0]).
  d) Integer conviction <= 78/100 (XX/100 format; zero % confidence badges
     or banned jargon in public/markdown dossiers; pure 7-bit ASCII).
  e) Real two-sided Pinnacle 487 pricing (marketFairProb from two-sided odds,
     zero synthetic -110/-110 fallback, > 12% edge quarantine, <= 1 play/game,
     max 3/slate, sgp_publish_enabled == False).
  f) Zero bookmaker pre-Stage-5 contamination (BookmakerContaminationError /
     l26_stripped == True / zero_bookmaker_seal_sha256 present).
  g) Unbroken Stage 0 -> Stage 1 -> Stage 2 -> Stage 3/4 -> Stage 5 SHA-256
     cryptographic lineage chain (parent_*_receipt_sha256).
  h) TIER_B fail-closed status verified (publish_official_picks_allowed == False
     unless promotion criteria passed).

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
import re
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (  # noqa: E402
    BookmakerContaminationError,
    assert_zero_bookmaker_contamination_pre_stage5,
)
from intelligence.nba.nba_live_feeds import (  # noqa: E402
    devig_two_way_american,
)
from intelligence.nba.nba_stage0_roster_and_lineup_gate import (  # noqa: E402
    BLOCKED_CANONICAL_STATUSES,
    Stage0NbaRosterContaminationError,
    assert_nba_t30m_starting5_and_allowlist,
    assert_zero_nba_roster_contamination,
    classify_nba_injury_status,
    normalize_nba_team,
    normalize_player_name,
)
from intelligence.nba.props.nba_conserved_360_board_builder import (  # noqa: E402
    CONSERVATION_MAX_ABS_ERR,
    FILIPE_FGA_NORM_MAX,
    FILIPE_FGA_NORM_MIN,
    MAX_OFFICIAL_CONVICTION,
    STAGE5_EDGE_QUARANTINE_MAX,
)

DEFAULT_OUT_REL = Path("data/engine/nba/nba_pretipoff_gate_latest.json")
NBA_FILIPE_FGA_NORM_MIN = float(FILIPE_FGA_NORM_MIN)
NBA_FILIPE_FGA_NORM_MAX = float(FILIPE_FGA_NORM_MAX)
STAGE0_ROSTER_GATE_EXEMPT_KEYS: Tuple[str, ...] = (
    "away_excluded_players",
    "home_excluded_players",
    "scratched_players",
    "doubtful_players",
    "book_pulled_star_names",
)
SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
CONVICTION_SLASH_RE = re.compile(r"^(\d{1,3})/100$")
PERCENT_CONFIDENCE_RE = re.compile(
    r"(?:\b(?:confidence|conf|conviction|win\s*prob(?:ability)?)\s*[:=\-]?\s*\d+(?:\.\d+)?\s*%)"
    r"|(?:\b\d+(?:\.\d+)?\s*%\s*(?:confidence|conf|conviction|win\s*prob(?:ability)?)\b)",
    re.IGNORECASE,
)
BANNED_JARGON_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"\bjev\b", re.IGNORECASE),
    re.compile(r"\bsinkhorn\b", re.IGNORECASE),
    re.compile(r"\bcholesky\b", re.IGNORECASE),
    re.compile(r"\bhmnn\b", re.IGNORECASE),
    re.compile(r"\bdropconnect\b", re.IGNORECASE),
    re.compile(r"\btau_hat\b", re.IGNORECASE),
    re.compile(r"\bromano\b", re.IGNORECASE),
    re.compile(r"\bcqr\b", re.IGNORECASE),
    re.compile(r"\bnelsen\b", re.IGNORECASE),
    re.compile(r"\bbca\b", re.IGNORECASE),
    re.compile(r"\bgarch\b", re.IGNORECASE),
    re.compile(r"\blrapm\b", re.IGNORECASE),
    re.compile(r"10,000\s+worlds", re.IGNORECASE),
    re.compile(r"\bguaranteed\b", re.IGNORECASE),
    re.compile(r"sure\s+thing", re.IGNORECASE),
    re.compile(r"risk[-\s]?free", re.IGNORECASE),
    re.compile(r"\bcan't\s+lose\b", re.IGNORECASE),
    re.compile(r"\bai\s+picks?\b", re.IGNORECASE),
    re.compile(r"sharp\s+money", re.IGNORECASE),
    re.compile(r"\block\s+of\s+the\b", re.IGNORECASE),
)

FORBIDDEN_PRE_STAGE5_NBA_TOKENS: Tuple[str, ...] = (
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
    "l26_nba_market_price_check_last",
)

ACTIVE_PLAY_CONTAINER_KEYS: Tuple[str, ...] = (
    "official_plays",
    "official_picks",
    "sniper_card",
    "paper_plays",
    "selected_paper_plays",
    "selected_plays",
    "slate_plays",
    "plays",
    "qualified_plays",
)

PROMOTION_CRITERIA_DEFAULTS = {
    "min_oos_samples": 150,
    "min_walkforward_accuracy": 0.555,
    "requires_strictly_causal": True,
    "requires_brier_lt_market": True,
    "requires_eligible_for_play": True,
}


def _parse_iso_utc(raw: Any) -> Optional[datetime]:
    s = str(raw or "").strip()
    if not s:
        return None
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def _is_sha256_hex(val: Any) -> bool:
    return isinstance(val, str) and bool(SHA256_HEX_RE.fullmatch(val.strip().lower()))


def _load_json_safe(path: Path) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    if not path.is_file():
        return None, f"missing:{path.name}"
    try:
        raw = path.read_bytes()
    except Exception as exc:
        return None, f"read_error:{path.name}:{exc}"
    if any(b >= 128 for b in raw):
        return None, f"non_ascii_bytes:{path.name}"
    try:
        doc = json.loads(raw.decode("ascii"))
    except Exception as exc:
        return None, f"json_error:{path.name}:{exc}"
    if not isinstance(doc, dict):
        return None, f"non_object_json:{path.name}"
    return doc, None


def _rel_str(path: Path, repo_root: Path) -> str:
    try:
        return path.resolve().relative_to(repo_root.resolve()).as_posix()
    except Exception:
        return path.as_posix()


def _discover_artifacts(
    repo_root: Path,
    slate_date: Optional[str],
) -> Dict[str, Any]:
    summary_path = repo_root / "data" / "engine" / "nba" / "nba_connected_workflow_latest_summary.json"
    stage0_path = repo_root / "data" / "nba" / "stage0_truth_latest.json"
    sim_path = repo_root / "data" / "nba" / "nba_sim_verification_receipt.json"
    board360_path = repo_root / "data" / "nba" / "nba_360_board_sample_receipt.json"
    heads_path = repo_root / "data" / "calibration" / "multisport_walkforward_heads_2026.json"

    all_dossiers = sorted((repo_root / "data" / "engine" / "nba").glob("nba_workflow_dossier_*.json"))
    if slate_date:
        date_compact = slate_date.replace("-", "")
        filtered_dossiers = [
            p for p in all_dossiers
            if slate_date in p.name or date_compact in p.name
        ]
        dossier_paths = filtered_dossiers if filtered_dossiers else all_dossiers
    else:
        dossier_paths = all_dossiers

    if slate_date:
        dated_dir = repo_root / "docs" / "predictions" / "research" / slate_date
        if dated_dir.is_dir():
            md_paths = sorted(dated_dir.glob("NBA-*.md"))
        else:
            md_paths = sorted((repo_root / "docs" / "predictions" / "research").glob("*/NBA-*.md"))
    else:
        md_paths = sorted((repo_root / "docs" / "predictions" / "research").glob("*/NBA-*.md"))

    return {
        "summary_path": summary_path,
        "dossier_paths": dossier_paths,
        "stage0_path": stage0_path,
        "sim_path": sim_path,
        "board360_path": board360_path,
        "heads_path": heads_path,
        "md_paths": md_paths,
    }


def _sanitize_dossier_for_contamination_scan(doc: Mapping[str, Any]) -> Dict[str, Any]:
    """
    Exempt audit-exclusion lists inside `stage0_roster_gate` that document which
    players Stage 0 blocked, while keeping `player_summary`, `prop_offers`,
    `evaluations`, `selected_paper_plays`, and active lineups strictly intact.
    """
    sanitized = copy.deepcopy(dict(doc))
    s0_gate = sanitized.get("stage0_roster_gate")
    if isinstance(s0_gate, dict):
        for k in STAGE0_ROSTER_GATE_EXEMPT_KEYS:
            s0_gate.pop(k, None)
    return sanitized


def _match_dossier_for_game(
    dossiers: Sequence[Tuple[Path, Dict[str, Any]]],
    game_id: str,
    matchup: str,
) -> Dict[str, Any]:
    norm_m = str(matchup or "").replace(" ", "").upper()
    for _, doc in dossiers:
        d_gid = str(doc.get("game_id") or doc.get("event_id") or "").strip()
        d_m = str(doc.get("matchup") or "").replace(" ", "").upper()
        if game_id and d_gid and d_gid == game_id:
            return doc
        if norm_m and d_m and d_m == norm_m:
            return doc
    return {}


def _check_t30m_starting5(
    stage0_doc: Optional[Dict[str, Any]],
    dossiers: Sequence[Tuple[Path, Dict[str, Any]]],
    now_utc: datetime,
) -> Dict[str, Any]:
    violations: List[str] = []
    games_within_30m: List[str] = []
    verified_games: List[str] = []

    if stage0_doc is None:
        return {
            "passed": False,
            "games_within_30m": [],
            "verified_games": [],
            "t30m_enforced_count": 0,
            "violations": ["T30M_STAGE0_MISSING"],
        }

    games = stage0_doc.get("games") or []
    for g in games:
        if not isinstance(g, Mapping):
            continue
        gid = str(g.get("event_id") or g.get("game_id") or "").strip()
        matchup = str(g.get("matchup") or "").strip()
        state = str(g.get("state") or "").strip().lower()
        if state in ("post", "final", "status_final"):
            continue

        tip_dt = _parse_iso_utc(g.get("tipoff_utc"))
        if tip_dt is not None:
            eff_min = (tip_dt - now_utc).total_seconds() / 60.0
        elif g.get("minutes_to_tipoff") is not None:
            eff_min = float(g["minutes_to_tipoff"])
        else:
            eff_min = None

        if g.get("minutes_to_tipoff") is not None and tip_dt is None:
            eff_min = float(g["minutes_to_tipoff"])

        # If tipoff already finished long ago (> 180m past tipoff) without post flag, skip live t30m
        if eff_min is not None and eff_min < -180.0:
            continue

        raw_payload = _match_dossier_for_game(dossiers, gid, matchup)
        payload = _sanitize_dossier_for_contamination_scan(raw_payload) if raw_payload else {}
        label = matchup or gid or "unknown_game"
        if eff_min is not None and eff_min <= 30.0:
            games_within_30m.append(label)
        try:
            res = assert_nba_t30m_starting5_and_allowlist(
                payload,
                stage0_doc,
                game_id=gid or None,
                minutes_to_tipoff=eff_min,
                require_t30m_starters=True,
                context_label=f"nba_pretipoff_t30m:{label}",
            )
            if res.get("t30m_enforced"):
                verified_games.append(label)
        except Stage0NbaRosterContaminationError as exc:
            violations.append(f"T30M_STARTING5_GATE_FAIL:{label}:{exc}")

    # Also check any dossier with explicit minutes_to_tipoff <= 30.0 not in stage0 games
    seen_gids = {str(g.get("event_id") or g.get("game_id") or "").strip() for g in games if isinstance(g, Mapping)}
    for dp, ddoc in dossiers:
        d_gid = str(ddoc.get("game_id") or ddoc.get("event_id") or "").strip()
        d_m = str(ddoc.get("matchup") or dp.stem)
        d_min = ddoc.get("minutes_to_tipoff")
        if d_min is None and ddoc.get("tipoff_utc"):
            dt = _parse_iso_utc(ddoc.get("tipoff_utc"))
            if dt is not None:
                d_min = (dt - now_utc).total_seconds() / 60.0
        if d_gid not in seen_gids and d_min is not None and float(d_min) <= 30.0:
            games_within_30m.append(d_m)
            try:
                res = assert_nba_t30m_starting5_and_allowlist(
                    _sanitize_dossier_for_contamination_scan(ddoc),
                    stage0_doc,
                    game_id=d_gid or None,
                    minutes_to_tipoff=float(d_min),
                    require_t30m_starters=True,
                    context_label=f"nba_pretipoff_t30m:{dp.name}",
                )
                if res.get("t30m_enforced"):
                    verified_games.append(d_m)
            except Stage0NbaRosterContaminationError as exc:
                violations.append(f"T30M_STARTING5_GATE_FAIL:{dp.name}:{exc}")

    return {
        "passed": len(violations) == 0,
        "games_within_30m": games_within_30m,
        "verified_games": verified_games,
        "t30m_enforced_count": len(verified_games),
        "violations": violations,
    }


def _scan_active_roster_records(
    obj: Any,
    path: str,
    violations: List[str],
) -> None:
    if isinstance(obj, Mapping):
        for k, v in obj.items():
            k_str = str(k)
            if k_str in (
                "away_excluded_players",
                "home_excluded_players",
                "scratched_players",
                "scratched_player_records",
                "doubtful_players",
                "doubtful_player_records",
                "book_pulled_stars",
                "book_pulled_star_names",
                "excluded_players",
                "quarantined_players",
                "denylist",
                "sheaf_audit",
            ):
                continue
            if k_str in (
                "starters",
                "lineup",
                "active_players",
                "paper_plays",
                "selected_paper_plays",
                "official_plays",
                "official_picks",
                "sniper_card",
                "selected_plays",
                "prop_offers",
                "evaluations",
                "top_players_summary",
                "player_summary",
            ):
                _scan_active_entries_status(v, f"{path}.{k_str}", violations, is_player_summary=(k_str in ("player_summary", "top_players_summary")))
            else:
                _scan_active_roster_records(v, f"{path}.{k_str}", violations)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _scan_active_roster_records(item, f"{path}[{idx}]", violations)


def _scan_active_entries_status(
    obj: Any,
    path: str,
    violations: List[str],
    *,
    is_player_summary: bool = False,
) -> None:
    if isinstance(obj, Mapping):
        if is_player_summary:
            raw_min = obj.get("mean_min") if obj.get("mean_min") is not None else obj.get("min_mean")
            if raw_min is not None:
                try:
                    if float(raw_min) <= 0.0:
                        return
                except (TypeError, ValueError):
                    pass
        st_raw = (
            obj.get("status")
            or obj.get("injury_status")
            or obj.get("report_status")
            or obj.get("canonical_status")
        )
        if st_raw is not None:
            canon = classify_nba_injury_status(st_raw, obj.get("reason") or "")
            if canon in BLOCKED_CANONICAL_STATUSES:
                pname = obj.get("player_name") or obj.get("player") or obj.get("name") or "unknown"
                violations.append(
                    f"ROSTER_CONTAMINATION_BLOCKED_STATUS:{path}:{pname}={canon}"
                )
        for k, v in obj.items():
            _scan_active_entries_status(v, f"{path}.{k}", violations, is_player_summary=is_player_summary)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _scan_active_entries_status(item, f"{path}[{idx}]", violations, is_player_summary=is_player_summary)


def _check_roster_contamination(
    stage0_doc: Optional[Dict[str, Any]],
    summary_doc: Optional[Dict[str, Any]],
    dossiers: Sequence[Tuple[Path, Dict[str, Any]]],
    sim_doc: Optional[Dict[str, Any]],
    board360_doc: Optional[Dict[str, Any]],
    md_files: Sequence[Tuple[Path, str]],
) -> Dict[str, Any]:
    violations: List[str] = []
    checked_surfaces: List[str] = []

    targets: List[Tuple[str, Any]] = []
    if summary_doc is not None:
        targets.append(("summary", summary_doc))
    for dp, ddoc in dossiers:
        targets.append((f"dossier:{dp.name}", _sanitize_dossier_for_contamination_scan(ddoc)))
    if sim_doc is not None:
        targets.append(("sim_receipt", sim_doc))
    if board360_doc is not None:
        targets.append(("board_360_receipt", board360_doc))
    for mp, mtxt in md_files:
        targets.append((f"markdown:{mp.name}", mtxt))

    for label, payload in targets:
        checked_surfaces.append(label)
        try:
            assert_zero_nba_roster_contamination(
                payload,
                stage0_doc,
                context_label=label,
                enforce_allowlist=True,
            )
        except Stage0NbaRosterContaminationError as exc:
            violations.append(f"ROSTER_CONTAMINATION:{label}:{exc}")

        if isinstance(payload, Mapping):
            _scan_active_roster_records(payload, label, violations)

    return {
        "passed": len(violations) == 0,
        "checked_surfaces": checked_surfaces,
        "violations": violations,
    }


def _validate_conservation_block(
    label: str,
    cons: Mapping[str, Any],
    violations: List[str],
) -> None:
    if "passed" in cons and cons.get("passed") is not True:
        violations.append(f"FILIPE_CONSERVATION_FAILED:{label}:passed={cons.get('passed')}")
    if cons.get("filipe_103_fga_19_3_reb_defect_blocked") is False:
        violations.append(f"FILIPE_CONSERVATION_FAILED:{label}:fga_103_defect_not_blocked")

    for err_key in ("overall_max_abs_err", "conservation_max_abs_err", "max_abs_err"):
        if err_key in cons and cons.get(err_key) is not None:
            try:
                val = float(cons[err_key])
            except (TypeError, ValueError):
                violations.append(f"FILIPE_CONSERVATION_FAILED:{label}:{err_key}_non_numeric")
                continue
            if not math.isfinite(val) or val >= CONSERVATION_MAX_ABS_ERR:
                violations.append(
                    f"FILIPE_CONSERVATION_FAILED:{label}:{err_key}={val}>={CONSERVATION_MAX_ABS_ERR}"
                )

    sides = cons.get("sides")
    if isinstance(sides, Mapping):
        for side_name, side_obj in sides.items():
            if not isinstance(side_obj, Mapping):
                continue
            mean_fga = side_obj.get("mean_team_fga")
            if mean_fga is not None:
                try:
                    fga_v = float(mean_fga)
                except (TypeError, ValueError):
                    violations.append(f"FILIPE_CONSERVATION_FAILED:{label}.{side_name}:mean_team_fga_non_numeric")
                    fga_v = None
                if fga_v is not None and not (NBA_FILIPE_FGA_NORM_MIN <= fga_v <= NBA_FILIPE_FGA_NORM_MAX):
                    violations.append(
                        f"FILIPE_CONSERVATION_FAILED:{label}.{side_name}:mean_team_fga={fga_v}_outside_78_98"
                    )
            max_errs = side_obj.get("max_abs_errors")
            if isinstance(max_errs, Mapping):
                for ek, ev in max_errs.items():
                    try:
                        ev_f = float(ev)
                    except (TypeError, ValueError):
                        violations.append(f"FILIPE_CONSERVATION_FAILED:{label}.{side_name}.{ek}_non_numeric")
                        continue
                    if not math.isfinite(ev_f) or ev_f >= CONSERVATION_MAX_ABS_ERR:
                        violations.append(
                            f"FILIPE_CONSERVATION_FAILED:{label}.{side_name}.{ek}={ev_f}>={CONSERVATION_MAX_ABS_ERR}"
                        )


def _extract_conservation_blocks(doc: Mapping[str, Any]) -> List[Tuple[str, Mapping[str, Any]]]:
    blocks: List[Tuple[str, Mapping[str, Any]]] = []
    if isinstance(doc.get("filipe_conservation_audit"), Mapping):
        blocks.append(("filipe_conservation_audit", doc["filipe_conservation_audit"]))
    if "conservation_max_abs_err" in doc or isinstance(doc.get("conservation_checks"), Mapping):
        blocks.append(("sim_conservation", doc))
    for k in (
        "stage2",
        "stage2_sim",
        "stage2_simulation",
        "stage2_zero_book_sim",
        "stage3_4",
        "stage3_4_conserved_board",
        "stage3_and_4",
        "board_360",
    ):
        sub = doc.get(k)
        if isinstance(sub, Mapping):
            if isinstance(sub.get("filipe_conservation_audit"), Mapping):
                blocks.append((f"{k}.filipe_conservation_audit", sub["filipe_conservation_audit"]))
            if "conservation_max_abs_err" in sub or isinstance(sub.get("conservation_checks"), Mapping):
                blocks.append((f"{k}.conservation", sub))
    return blocks


def _check_filipe_conservation(
    sim_doc: Optional[Dict[str, Any]],
    board360_doc: Optional[Dict[str, Any]],
    dossiers: Sequence[Tuple[Path, Dict[str, Any]]],
) -> Dict[str, Any]:
    violations: List[str] = []
    checked_count = 0

    if sim_doc is not None:
        checked_count += 1
        err_val = sim_doc.get("conservation_max_abs_err")
        if err_val is None:
            violations.append("FILIPE_CONSERVATION_MISSING:sim_receipt:conservation_max_abs_err")
        else:
            try:
                f_err = float(err_val)
                if not math.isfinite(f_err) or f_err >= CONSERVATION_MAX_ABS_ERR:
                    violations.append(
                        f"FILIPE_CONSERVATION_FAILED:sim_receipt:conservation_max_abs_err={f_err}>={CONSERVATION_MAX_ABS_ERR}"
                    )
            except (TypeError, ValueError):
                violations.append("FILIPE_CONSERVATION_FAILED:sim_receipt:conservation_max_abs_err_non_numeric")

        cc = sim_doc.get("conservation_checks")
        if not isinstance(cc, Mapping):
            violations.append("FILIPE_CONSERVATION_MISSING:sim_receipt:conservation_checks")
        else:
            for req_err in (
                "home_min_err",
                "away_min_err",
                "home_fga_err",
                "away_fga_err",
                "home_pts_err",
                "away_pts_err",
                "home_pts_formula_err",
                "away_pts_formula_err",
                "home_reb_err",
                "away_reb_err",
            ):
                if req_err not in cc or cc.get(req_err) is None:
                    violations.append(f"FILIPE_CONSERVATION_MISSING:sim_receipt:{req_err}")
                else:
                    v = float(cc[req_err])
                    if not math.isfinite(v) or v >= CONSERVATION_MAX_ABS_ERR:
                        violations.append(
                            f"FILIPE_CONSERVATION_FAILED:sim_receipt:{req_err}={v}>={CONSERVATION_MAX_ABS_ERR}"
                        )
            for int_err in (
                "home_ast_le_fgm_violations",
                "away_ast_le_fgm_violations",
                "home_3pm_le_fgm_violations",
                "away_3pm_le_fgm_violations",
            ):
                if int(cc.get(int_err) or 0) != 0:
                    violations.append(f"FILIPE_CONSERVATION_FAILED:sim_receipt:{int_err}={cc.get(int_err)}")

    if board360_doc is not None:
        checked_count += 1
        fca = board360_doc.get("filipe_conservation_audit")
        if not isinstance(fca, Mapping):
            violations.append("FILIPE_CONSERVATION_MISSING:board_360_receipt:filipe_conservation_audit")
        else:
            _validate_conservation_block("board_360_receipt", fca, violations)

    for dp, ddoc in dossiers:
        checked_count += 1
        blocks = _extract_conservation_blocks(ddoc)
        if not blocks:
            violations.append(f"FILIPE_CONSERVATION_MISSING:dossier:{dp.name}")
            continue
        for blk_lbl, blk in blocks:
            _validate_conservation_block(f"{dp.name}:{blk_lbl}", blk, violations)
            cc = blk.get("conservation_checks")
            if isinstance(cc, Mapping):
                for ek in ("home_min_err", "away_min_err", "home_fga_err", "away_fga_err", "home_pts_err", "away_pts_err"):
                    if ek in cc and cc[ek] is not None and float(cc[ek]) >= CONSERVATION_MAX_ABS_ERR:
                        violations.append(
                            f"FILIPE_CONSERVATION_FAILED:{dp.name}:{ek}={cc[ek]}>={CONSERVATION_MAX_ABS_ERR}"
                        )

    return {
        "passed": len(violations) == 0,
        "checked_artifacts_count": checked_count,
        "max_abs_err_threshold": CONSERVATION_MAX_ABS_ERR,
        "fga_norm_band": [NBA_FILIPE_FGA_NORM_MIN, NBA_FILIPE_FGA_NORM_MAX],
        "violations": violations,
    }


def _scan_conviction_and_copy(
    obj: Any,
    path: str,
    violations: List[str],
    *,
    in_internal_layers: bool = False,
) -> None:
    if isinstance(obj, Mapping):
        for k, v in obj.items():
            k_str = str(k)
            k_low = k_str.lower()
            next_internal = in_internal_layers or (k_low in ("layers", "l01_l26_layers", "layer_packet"))

            if not next_internal and k_low in (
                "conviction_badge",
                "confidence_badge",
                "confidence",
                "confidence_score",
                "conviction_score",
                "conviction",
                "rating",
            ):
                if isinstance(v, str):
                    s = v.strip()
                    if "%" in s:
                        violations.append(f"PERCENT_CONFIDENCE_FORBIDDEN:{path}.{k_str}={s!r}")
                    else:
                        m = CONVICTION_SLASH_RE.fullmatch(s)
                        if not m:
                            violations.append(f"INVALID_CONVICTION_FORMAT:{path}.{k_str}={s!r}")
                        elif int(m.group(1)) > MAX_OFFICIAL_CONVICTION:
                            violations.append(
                                f"CONVICTION_EXCEEDS_78:{path}.{k_str}={s!r}"
                            )
                elif isinstance(v, (int, float)) and not isinstance(v, bool):
                    fv = float(v)
                    if not math.isfinite(fv) or fv > float(MAX_OFFICIAL_CONVICTION) or (
                        k_low == "confidence" and 0.78 < fv <= 1.0
                    ):
                        violations.append(f"CONVICTION_EXCEEDS_78:{path}.{k_str}={fv}")

            if k_low in ("headline", "public_rationale", "public_summary", "rationale") and isinstance(v, str):
                if any(ord(ch) >= 128 for ch in v):
                    violations.append(f"NON_ASCII_PUBLIC_COPY:{path}.{k_str}")
                if re.search(r"\d+(?:\.\d+)?\s*%", v):
                    violations.append(f"PERCENT_IN_PUBLIC_COPY:{path}.{k_str}={v!r}")
                for pat in BANNED_JARGON_PATTERNS:
                    if pat.search(v):
                        violations.append(f"BANNED_JARGON_IN_PUBLIC_COPY:{path}.{k_str}:{pat.pattern}")

            _scan_conviction_and_copy(v, f"{path}.{k_str}", violations, in_internal_layers=next_internal)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _scan_conviction_and_copy(item, f"{path}[{idx}]", violations, in_internal_layers=in_internal_layers)


def _check_conviction_and_copy_hygiene(
    summary_doc: Optional[Dict[str, Any]],
    dossiers: Sequence[Tuple[Path, Dict[str, Any]]],
    board360_doc: Optional[Dict[str, Any]],
    md_files: Sequence[Tuple[Path, str]],
) -> Dict[str, Any]:
    violations: List[str] = []

    json_surfaces: List[Tuple[str, Dict[str, Any]]] = []
    if summary_doc is not None:
        json_surfaces.append(("summary", summary_doc))
    for dp, ddoc in dossiers:
        json_surfaces.append((f"dossier:{dp.name}", ddoc))
    if board360_doc is not None:
        json_surfaces.append(("board_360_receipt", board360_doc))

    for label, doc in json_surfaces:
        _scan_conviction_and_copy(doc, label, violations)
        raw_txt = json.dumps(doc, ensure_ascii=True)
        m_pct = PERCENT_CONFIDENCE_RE.search(raw_txt)
        if m_pct:
            violations.append(f"PERCENT_CONFIDENCE_BADGE:{label}:{m_pct.group(0)!r}")

    for mp, mtxt in md_files:
        raw_b = mp.read_bytes()
        if any(b >= 128 for b in raw_b):
            violations.append(f"NON_ASCII_MARKDOWN:{mp.name}")
        m_pct = PERCENT_CONFIDENCE_RE.search(mtxt)
        if m_pct:
            violations.append(f"PERCENT_CONFIDENCE_BADGE:{mp.name}:{m_pct.group(0)!r}")
        for m_slash in re.finditer(r"\b(\d{1,3})/100\b", mtxt):
            if int(m_slash.group(1)) > MAX_OFFICIAL_CONVICTION:
                violations.append(f"CONVICTION_EXCEEDS_78:{mp.name}:{m_slash.group(0)}")
        for pat in BANNED_JARGON_PATTERNS:
            if pat.search(mtxt):
                violations.append(f"BANNED_JARGON_MARKDOWN:{mp.name}:{pat.pattern}")

    return {
        "passed": len(violations) == 0,
        "max_conviction_cap": MAX_OFFICIAL_CONVICTION,
        "markdown_files_checked": len(md_files),
        "violations": violations,
    }


def _extract_two_sided_odds(item: Mapping[str, Any]) -> Tuple[Optional[float], Optional[float]]:
    pairs = (
        ("odds_a", "odds_b"),
        ("over_odds", "under_odds"),
        ("home_odds", "away_odds"),
        ("price_a", "price_b"),
        ("side_american", "opp_american"),
        ("american_odds", "opp_american_odds"),
        ("market_over_american", "market_under_american"),
    )
    for ka, kb in pairs:
        va = item.get(ka)
        vb = item.get(kb)
        if va is not None or vb is not None:
            try:
                fa = float(va) if va is not None and not isinstance(va, bool) else None
                fb = float(vb) if vb is not None and not isinstance(vb, bool) else None
            except (TypeError, ValueError):
                return None, None
            return fa, fb
    return None, None


def _extract_market_fair_prob(item: Mapping[str, Any]) -> Optional[float]:
    for k in ("marketFairProb", "market_fair_prob", "p_market_fair", "fair_prob", "fair_prob_a"):
        v = item.get(k)
        if v is not None and not isinstance(v, bool):
            try:
                return float(v)
            except (TypeError, ValueError):
                return None
    return None


def _is_active_or_paper_play(item: Mapping[str, Any]) -> bool:
    if item.get("publishAllowed") is True or item.get("official_publish_allowed") is True:
        return True
    dec = str(item.get("decision") or "").strip().upper()
    if dec in ("PLAY", "OFFICIAL_PLAY", "PAPER_PLAY", "SHADOW_PLAY", "QUALIFIED_CANDIDATE"):
        return True
    return False


def _audit_pricing_tree(
    obj: Any,
    path: str,
    violations: List[str],
    *,
    allow_sample_110: bool,
) -> None:
    if isinstance(obj, Mapping):
        if obj.get("synthetic_fallback") is True or obj.get("used_synthetic_odds") is True:
            violations.append(f"SYNTHETIC_MINUS_110_FALLBACK:{path}:synthetic_fallback=True")
        price_src = str(obj.get("price_source") or obj.get("pricing_source") or "").lower()
        if any(tok in price_src for tok in ("synthetic", "fallback", "dummy", "mock")):
            violations.append(f"SYNTHETIC_MINUS_110_FALLBACK:{path}:price_source={price_src}")

        if obj.get("sgp_publish_enabled") is True:
            violations.append(f"SGP_PUBLISH_NOT_DISABLED:{path}:sgp_publish_enabled=True")
        if "sgp" in path.lower() and obj.get("publishAllowed") is True:
            violations.append(f"SGP_PUBLISH_NOT_DISABLED:{path}:publishAllowed=True")

        oa, ob = _extract_two_sided_odds(obj)
        if oa is not None and ob is not None:
            if (not allow_sample_110) and oa == -110.0 and ob == -110.0:
                violations.append(f"SYNTHETIC_MINUS_110_FALLBACK:{path}:odds=-110/-110")
            fair_p = _extract_market_fair_prob(obj)
            if fair_p is not None:
                try:
                    dv = devig_two_way_american(oa, ob, method="shin")
                    candidates = (
                        float(dv["shin_prob_a"]),
                        float(dv["shin_prob_b"]),
                        float(dv["mult_prob_a"]),
                        float(dv["mult_prob_b"]),
                    )
                    if min(abs(fair_p - c) for c in candidates) > 0.02:
                        violations.append(
                            f"PINNACLE_DEVIG_MISMATCH:{path}:fair={fair_p}_vs_odds=({oa},{ob})"
                        )
                except ValueError:
                    violations.append(f"INVALID_TWO_SIDED_ODDS:{path}:({oa},{ob})")
            elif _is_active_or_paper_play(obj):
                violations.append(f"MISSING_MARKET_FAIR_PROB:{path}")
        elif _is_active_or_paper_play(obj) and (
            "marketFairProb" in obj or "p_market_fair" in obj or "market_fair_prob" in obj
            or "selected_side" in obj or "selection" in obj or "prop_family" in obj
        ):
            # Active/paper play must have real two-sided odds
            if not allow_sample_110:
                violations.append(f"MISSING_TWO_SIDED_ODDS:{path}")

        edge_val = obj.get("edge")
        if edge_val is None and obj.get("edge_pct") is not None:
            try:
                edge_val = float(obj["edge_pct"]) / 100.0
            except (TypeError, ValueError):
                edge_val = None
        if edge_val is not None and not isinstance(edge_val, bool):
            try:
                f_edge = float(edge_val)
            except (TypeError, ValueError):
                f_edge = None
            if f_edge is not None and f_edge > STAGE5_EDGE_QUARANTINE_MAX + 1e-6:
                if _is_active_or_paper_play(obj):
                    violations.append(
                        f"EDGE_OVER_12PCT_NOT_QUARANTINED:{path}:edge={f_edge:.4f}_decision={obj.get('decision')}"
                    )

        for k, v in obj.items():
            _audit_pricing_tree(v, f"{path}.{k}", violations, allow_sample_110=allow_sample_110)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _audit_pricing_tree(item, f"{path}[{idx}]", violations, allow_sample_110=allow_sample_110)


def _check_pinnacle_pricing_and_caps(
    summary_doc: Optional[Dict[str, Any]],
    dossiers: Sequence[Tuple[Path, Dict[str, Any]]],
    board360_doc: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    violations: List[str] = []

    if summary_doc is not None:
        _audit_pricing_tree(summary_doc, "summary", violations, allow_sample_110=False)
    for dp, ddoc in dossiers:
        _audit_pricing_tree(ddoc, f"dossier:{dp.name}", violations, allow_sample_110=False)
    if board360_doc is not None:
        _audit_pricing_tree(board360_doc, "board_360_receipt", violations, allow_sample_110=True)
        gov = board360_doc.get("governance_summary") or {}
        if gov.get("sgp_publish_enabled") is not False:
            violations.append("SGP_PUBLISH_NOT_DISABLED:board_360_receipt.governance_summary")
        sgp = board360_doc.get("sgp_research_matrix") or {}
        if sgp and (sgp.get("sgp_publish_enabled") is not False or sgp.get("publishAllowed") is not False):
            violations.append("SGP_PUBLISH_NOT_DISABLED:board_360_receipt.sgp_research_matrix")

    # Enforce <= 1 play/game and max 3/slate across slate selection lists
    selected_per_game: Dict[str, int] = {}
    selected_total = 0
    seen_play_keys: set[str] = set()

    def _count_plays_in_doc(doc: Mapping[str, Any], default_game: str) -> None:
        nonlocal selected_total
        containers: List[Mapping[str, Any]] = [doc]
        for subk in (
            "stage5",
            "stage5_conjunction_gate",
            "stage5_pinnacle_487_gate",
            "stage5_pinnacle_487",
            "stage5_slate_selection",
        ):
            if isinstance(doc.get(subk), Mapping):
                containers.append(doc[subk])
        for c in containers:
            for list_key in ACTIVE_PLAY_CONTAINER_KEYS:
                plist = c.get(list_key)
                if not isinstance(plist, list):
                    continue
                for idx, item in enumerate(plist):
                    if not isinstance(item, Mapping):
                        continue
                    dec = str(item.get("decision") or "").upper()
                    if dec.startswith("PASS"):
                        continue
                    if dec in ("PLAY", "OFFICIAL_PLAY", "PAPER_PLAY", "SHADOW_PLAY", "QUALIFIED_CANDIDATE") or item.get("publishAllowed") is True:
                        gkey = str(item.get("matchup") or item.get("game_id") or default_game or f"game_{idx}").replace(" ", "").upper()
                        pkey = f"{list_key}:{gkey}:{item.get('selection') or item.get('selected_side') or item.get('player_name') or idx}"
                        if pkey in seen_play_keys:
                            continue
                        seen_play_keys.add(pkey)
                        selected_per_game[gkey] = selected_per_game.get(gkey, 0) + 1
                        selected_total += 1

    if summary_doc is not None:
        _count_plays_in_doc(summary_doc, "")
    for dp, ddoc in dossiers:
        d_game = str(ddoc.get("matchup") or ddoc.get("game_id") or dp.stem)
        _count_plays_in_doc(ddoc, d_game)

    for gkey, cnt in selected_per_game.items():
        if cnt > 1:
            violations.append(f"MAX_1_PLAY_PER_GAME_EXCEEDED:{gkey}={cnt}>1")
    if selected_total > 3:
        violations.append(f"MAX_3_PLAYS_PER_SLATE_EXCEEDED:total={selected_total}>3")

    return {
        "passed": len(violations) == 0,
        "selected_plays_total": selected_total,
        "selected_plays_per_game": selected_per_game,
        "max_plays_per_game_cap": 1,
        "max_plays_per_slate_cap": 3,
        "edge_quarantine_ceiling": STAGE5_EDGE_QUARANTINE_MAX,
        "violations": violations,
    }


SAFE_PRE_STAGE5_META_KEYS = frozenset(
    {
        "zero_bookmaker_seal_sha256",
        "layers_l01_l25_zero_bookmaker_sha256",
        "spread_conviction",
        "l26_mode",
    }
)


def _scan_strict_nba_pre_stage5_keys(
    payload: Any,
    path: str,
    *,
    exempt_keys: frozenset[str] = frozenset(),
) -> None:
    if isinstance(payload, Mapping):
        for k, v in payload.items():
            k_low = str(k).lower()
            if k_low not in exempt_keys:
                for tok in FORBIDDEN_PRE_STAGE5_NBA_TOKENS:
                    if tok in k_low:
                        raise BookmakerContaminationError(
                            f"NBA_PRE_STAGE5_BOOKMAKER_LEAK at {path}.{k}: forbidden key '{tok}'"
                        )
            _scan_strict_nba_pre_stage5_keys(v, f"{path}.{k}", exempt_keys=exempt_keys)
    elif isinstance(payload, list):
        for idx, item in enumerate(payload):
            _scan_strict_nba_pre_stage5_keys(item, f"{path}[{idx}]", exempt_keys=exempt_keys)


def _check_zero_bookmaker_pre_stage5(
    sim_doc: Optional[Dict[str, Any]],
    summary_doc: Optional[Dict[str, Any]],
    dossiers: Sequence[Tuple[Path, Dict[str, Any]]],
) -> Dict[str, Any]:
    violations: List[str] = []
    seals_verified = 0

    if sim_doc is not None:
        if sim_doc.get("l26_stripped") is not True:
            violations.append("PRE_STAGE5_L26_NOT_STRIPPED:sim_receipt")
        seal = sim_doc.get("zero_bookmaker_seal_sha256")
        if not _is_sha256_hex(seal):
            violations.append("PRE_STAGE5_SEAL_MISSING_OR_INVALID:sim_receipt")
        else:
            seals_verified += 1

    for dp, ddoc in dossiers:
        # Locate pre-stage5 seal and l26_stripped across top-level or stage2
        seal = ddoc.get("zero_bookmaker_seal_sha256")
        l26 = ddoc.get("l26_stripped")
        for subk in (
            "stage2",
            "stage2_sim",
            "stage2_simulation",
            "stage2_zero_book_sim",
            "sim_receipt",
            "execution_receipt",
        ):
            sub = ddoc.get(subk)
            if isinstance(sub, Mapping):
                if seal is None:
                    seal = sub.get("zero_bookmaker_seal_sha256")
                if l26 is None:
                    l26 = sub.get("l26_stripped")

        s1_ctx = ddoc.get("stage1_26_layer_context")
        l26_mode_zero = (
            isinstance(s1_ctx, Mapping)
            and str(s1_ctx.get("l26_mode") or "") == "pure_coach_first_weight_0.0"
            and _is_sha256_hex(s1_ctx.get("layers_l01_l25_zero_bookmaker_sha256"))
        )
        if l26 is False or (l26 is not True and not (l26 is None and l26_mode_zero and _is_sha256_hex(seal))):
            violations.append(f"PRE_STAGE5_L26_NOT_STRIPPED:dossier:{dp.name}")
        if not _is_sha256_hex(seal):
            violations.append(f"PRE_STAGE5_SEAL_MISSING_OR_INVALID:dossier:{dp.name}")
        else:
            seals_verified += 1

        # Verify all pre-Stage-5 stage dicts and embedded context packets pass BookmakerContaminationError firewall
        for stage_k in (
            "stage1_26_layer_context",
            "stage2_simulation",
            "stage3_4_conserved_board",
            "stage1",
            "stage2",
            "stage3_4",
        ):
            if stage_k in ddoc and ddoc[stage_k] is not None:
                try:
                    assert_zero_bookmaker_contamination_pre_stage5(ddoc[stage_k], path=f"{dp.name}.{stage_k}")
                    _scan_strict_nba_pre_stage5_keys(
                        ddoc[stage_k],
                        f"{dp.name}.{stage_k}",
                        exempt_keys=SAFE_PRE_STAGE5_META_KEYS,
                    )
                except BookmakerContaminationError as exc:
                    violations.append(f"BOOKMAKER_CONTAMINATION_ERROR:{dp.name}.{stage_k}:{exc}")

        for pre_k in (
            "pre_stage5_context",
            "pre_stage5_bundle",
            "l01_l25_context",
            "stage1_l01_l25",
            "sim_input_packet",
        ):
            if pre_k in ddoc and ddoc[pre_k] is not None:
                try:
                    assert_zero_bookmaker_contamination_pre_stage5(ddoc[pre_k], path=f"{dp.name}.{pre_k}")
                    _scan_strict_nba_pre_stage5_keys(ddoc[pre_k], f"{dp.name}.{pre_k}")
                except BookmakerContaminationError as exc:
                    violations.append(f"BOOKMAKER_CONTAMINATION_ERROR:{dp.name}.{pre_k}:{exc}")

        if ddoc.get("bookmaker_contamination_detected") is True:
            violations.append(f"BOOKMAKER_CONTAMINATION_FLAGGED:dossier:{dp.name}")

    if summary_doc is not None and summary_doc.get("bookmaker_contamination_detected") is True:
        violations.append("BOOKMAKER_CONTAMINATION_FLAGGED:summary")

    return {
        "passed": len(violations) == 0,
        "seals_verified": seals_verified,
        "violations": violations,
    }


def _extract_stage_chain(doc: Mapping[str, Any]) -> Dict[str, Any]:
    chain = doc.get("cryptographic_receipt_chain") or doc.get("receipt_lineage_sha256") or doc.get("lineage") or {}
    s0 = (
        doc.get("stage0")
        or doc.get("stage0_roster_gate")
        or doc.get("stage0_roster_and_lineup_gate")
        or doc.get("stage0_allowlist")
        or {}
    )
    s1 = (
        doc.get("stage1")
        or doc.get("stage1_26_layer_context")
        or doc.get("stage1_26_layers")
        or doc.get("stage1_context")
        or doc.get("stage1b")
        or doc.get("stage1a")
        or {}
    )
    s2 = (
        doc.get("stage2")
        or doc.get("stage2_simulation")
        or doc.get("stage2_sim")
        or doc.get("stage2_zero_book_sim")
        or {}
    )
    s34 = (
        doc.get("stage3_4")
        or doc.get("stage3_4_conserved_board")
        or doc.get("stage3_and_4")
        or {}
    )
    s5 = (
        doc.get("stage5")
        or doc.get("stage5_pinnacle_487")
        or doc.get("stage5_conjunction_gate")
        or doc.get("stage5_pinnacle_487_gate")
        or {}
    )

    h0 = (s0.get("stage0_receipt_sha256") if isinstance(s0, Mapping) else None) or chain.get("stage0_receipt_sha256") or doc.get("stage0_receipt_sha256")
    h1 = (
        (s1.get("stage1_receipt_sha256") or s1.get("stage1b_receipt_sha256") or s1.get("stage1a_receipt_sha256") if isinstance(s1, Mapping) else None)
        or chain.get("stage1_receipt_sha256")
        or doc.get("stage1_receipt_sha256")
    )
    h2 = (s2.get("stage2_receipt_sha256") if isinstance(s2, Mapping) else None) or chain.get("stage2_receipt_sha256") or doc.get("stage2_receipt_sha256")
    h34 = (
        (s34.get("stage3_4_receipt_sha256") or s34.get("stage3_receipt_sha256") if isinstance(s34, Mapping) else None)
        or chain.get("stage3_4_receipt_sha256")
        or doc.get("stage3_4_receipt_sha256")
    )
    h5 = (s5.get("stage5_receipt_sha256") if isinstance(s5, Mapping) else None) or chain.get("stage5_receipt_sha256") or doc.get("stage5_receipt_sha256")

    p0 = (s1.get("parent_stage0_receipt_sha256") if isinstance(s1, Mapping) else None) or chain.get("parent_stage0_receipt_sha256") or doc.get("parent_stage0_receipt_sha256")
    p1 = (
        (s2.get("parent_stage1_receipt_sha256") or s2.get("parent_stage1b_receipt_sha256") if isinstance(s2, Mapping) else None)
        or chain.get("parent_stage1_receipt_sha256")
        or doc.get("parent_stage1_receipt_sha256")
    )
    p2 = (s34.get("parent_stage2_receipt_sha256") if isinstance(s34, Mapping) else None) or chain.get("parent_stage2_receipt_sha256") or doc.get("parent_stage2_receipt_sha256")
    p34 = (
        (s5.get("parent_stage3_4_receipt_sha256") or s5.get("parent_stage3_receipt_sha256") if isinstance(s5, Mapping) else None)
        or chain.get("parent_stage3_4_receipt_sha256")
        or doc.get("parent_stage3_4_receipt_sha256")
    )

    return {
        "h0": h0,
        "h1": h1,
        "h2": h2,
        "h34": h34,
        "h5": h5,
        "p0": p0,
        "p1": p1,
        "p2": p2,
        "p34": p34,
    }


def _check_sha256_lineage_chain(
    stage0_doc: Optional[Dict[str, Any]],
    sim_doc: Optional[Dict[str, Any]],
    summary_doc: Optional[Dict[str, Any]],
    dossiers: Sequence[Tuple[Path, Dict[str, Any]]],
) -> Dict[str, Any]:
    violations: List[str] = []
    verified_chains = 0

    stage0_truth_sha: Optional[str] = None
    if stage0_doc is not None:
        s0_truth_raw = stage0_doc.get("stage0_receipt_sha256")
        if not _is_sha256_hex(s0_truth_raw):
            violations.append("SHA256_MISSING_OR_INVALID:stage0_truth:stage0_receipt_sha256")
        else:
            stage0_truth_sha = str(s0_truth_raw).strip().lower()

    if sim_doc is not None:
        for k in ("stage0_receipt_sha256", "stage1_receipt_sha256", "stage2_receipt_sha256", "zero_bookmaker_seal_sha256"):
            if not _is_sha256_hex(sim_doc.get(k)):
                violations.append(f"SHA256_MISSING_OR_INVALID:sim_receipt:{k}")

    for dp, ddoc in dossiers:
        c = _extract_stage_chain(ddoc)
        dossier_ok = True
        for st_lbl, hk in (
            ("stage0", "h0"),
            ("stage1", "h1"),
            ("stage2", "h2"),
            ("stage3_4", "h34"),
            ("stage5", "h5"),
        ):
            if not _is_sha256_hex(c[hk]):
                violations.append(f"SHA256_MISSING_OR_INVALID:{dp.name}:{st_lbl}")
                dossier_ok = False

        if stage0_truth_sha is not None:
            h0_val = c.get("h0")
            h0_mismatch = not _is_sha256_hex(h0_val) or str(h0_val).strip().lower() != stage0_truth_sha
            s0_rg = ddoc.get("stage0_roster_gate")
            if isinstance(s0_rg, Mapping):
                s0_rg_sha = s0_rg.get("stage0_receipt_sha256")
                if not _is_sha256_hex(s0_rg_sha) or str(s0_rg_sha).strip().lower() != stage0_truth_sha:
                    h0_mismatch = True
            if h0_mismatch:
                violations.append(f"BROKEN_SHA256_LINEAGE:{dp.name}:stage0_truth_latest_mismatch")
                dossier_ok = False

        if dossier_ok:
            if c["p0"] != c["h0"]:
                violations.append(f"BROKEN_SHA256_LINEAGE:{dp.name}:stage0->stage1")
                dossier_ok = False
            if c["p1"] != c["h1"]:
                violations.append(f"BROKEN_SHA256_LINEAGE:{dp.name}:stage1->stage2")
                dossier_ok = False
            if c["p2"] != c["h2"]:
                violations.append(f"BROKEN_SHA256_LINEAGE:{dp.name}:stage2->stage3_4")
                dossier_ok = False
            if c["p34"] != c["h34"]:
                violations.append(f"BROKEN_SHA256_LINEAGE:{dp.name}:stage3_4->stage5")
                dossier_ok = False
        if dossier_ok:
            verified_chains += 1

    if summary_doc is not None:
        s_sha = (
            summary_doc.get("slate_summary_sha256")
            or summary_doc.get("summary_receipt_sha256")
            or summary_doc.get("stage5_receipt_sha256")
        )
        if s_sha is not None and not _is_sha256_hex(s_sha):
            violations.append("SHA256_MISSING_OR_INVALID:summary:receipt_sha256")

        summary_s0 = summary_doc.get("stage0_receipt_sha256")
        if not _is_sha256_hex(summary_s0):
            violations.append("SHA256_MISSING_OR_INVALID:summary:stage0_receipt_sha256")
        if stage0_truth_sha is not None and (
            not _is_sha256_hex(summary_s0) or str(summary_s0).strip().lower() != stage0_truth_sha
        ):
            violations.append("BROKEN_SHA256_LINEAGE:summary:stage0_truth_latest_mismatch")

    return {
        "passed": len(violations) == 0,
        "verified_dossier_chains": verified_chains,
        "violations": violations,
    }


def _promotion_criteria_passed(nba_head: Optional[Mapping[str, Any]]) -> bool:
    if not isinstance(nba_head, Mapping):
        return False
    readiness = nba_head.get("readiness") if isinstance(nba_head.get("readiness"), Mapping) else {}
    obs = readiness.get("observed") if isinstance(readiness.get("observed"), Mapping) else nba_head
    strictly_causal = bool(obs.get("strictly_causal", nba_head.get("strictly_causal", False)))
    eligible_for_play = bool(nba_head.get("eligible_for_play", False))
    n_oos = int(obs.get("n_oos") or 0)
    try:
        wf_brier = float(obs.get("walkforward_brier") if obs.get("walkforward_brier") is not None else 1.0)
        mkt_brier = float(obs.get("market_baseline_brier") if obs.get("market_baseline_brier") is not None else 0.25)
        wf_acc = float(obs.get("walkforward_accuracy") if obs.get("walkforward_accuracy") is not None else 0.0)
    except (TypeError, ValueError):
        return False
    return (
        strictly_causal
        and eligible_for_play
        and n_oos >= PROMOTION_CRITERIA_DEFAULTS["min_oos_samples"]
        and wf_brier < mkt_brier
        and wf_acc >= PROMOTION_CRITERIA_DEFAULTS["min_walkforward_accuracy"]
    )


def _check_tier_b_fail_closed(
    heads_doc: Optional[Dict[str, Any]],
    summary_doc: Optional[Dict[str, Any]],
    dossiers: Sequence[Tuple[Path, Dict[str, Any]]],
) -> Dict[str, Any]:
    violations: List[str] = []
    nba_head = (heads_doc or {}).get("sports", {}).get("NBA") if isinstance(heads_doc, Mapping) else None
    promo_passed = _promotion_criteria_passed(nba_head)

    if isinstance(nba_head, Mapping):
        r_block = nba_head.get("readiness") if isinstance(nba_head.get("readiness"), Mapping) else nba_head
        h_tier = str(r_block.get("readiness_tier") or "")
        h_pub = r_block.get("publish_official_picks_allowed")
        if not promo_passed:
            if not h_tier.startswith("TIER_B") and not h_tier.startswith("TIER_C"):
                violations.append(f"TIER_B_FAIL_CLOSED_VIOLATION:heads:tier={h_tier}")
            if h_pub is not False:
                violations.append(f"TIER_B_FAIL_CLOSED_VIOLATION:heads:publish_official_picks_allowed={h_pub}")

    summary_slate_sel = (
        summary_doc.get("stage5_slate_selection")
        if isinstance(summary_doc, Mapping) and isinstance(summary_doc.get("stage5_slate_selection"), Mapping)
        else {}
    )
    summary_pub_flag = summary_slate_sel.get("publish_official_picks_allowed")
    if summary_pub_flag is None and isinstance(summary_doc, Mapping):
        summary_pub_flag = summary_doc.get("publish_official_picks_allowed")

    def _inspect_readiness(label: str, doc: Mapping[str, Any], *, is_dossier: bool = False) -> None:
        readiness = doc.get("readiness") if isinstance(doc.get("readiness"), Mapping) else {}
        slate_sel = doc.get("stage5_slate_selection") if isinstance(doc.get("stage5_slate_selection"), Mapping) else {}
        s5_pin = doc.get("stage5_pinnacle_487") if isinstance(doc.get("stage5_pinnacle_487"), Mapping) else {}

        pub_flag = None
        for src in (doc, readiness, slate_sel, s5_pin):
            if src.get("publish_official_picks_allowed") is not None:
                pub_flag = src.get("publish_official_picks_allowed")
                break

        tier = ""
        for src in (doc, readiness, slate_sel, s5_pin):
            t = str(src.get("readiness_tier") or "").strip()
            if t:
                tier = t
                break

        if pub_flag is None and is_dossier and summary_pub_flag is False:
            # Allow dossier inheritance from summary stage5_slate_selection when all evaluations are paper-only
            evals = s5_pin.get("evaluations") or []
            if isinstance(s5_pin, Mapping) and s5_pin and all(
                isinstance(ev, Mapping) and ev.get("publishAllowed") is False and ev.get("paper_ledger_only") is True
                for ev in evals
            ):
                pub_flag = False

        if pub_flag is None:
            violations.append(f"TIER_B_READINESS_MISSING:{label}:publish_official_picks_allowed")
        elif not promo_passed and pub_flag is not False:
            violations.append(
                f"TIER_B_FAIL_CLOSED_VIOLATION:{label}:publish_official_picks_allowed={pub_flag}_without_promotion"
            )

        if not promo_passed and tier and not (tier.startswith("TIER_B") or tier.startswith("TIER_C")):
            violations.append(f"TIER_B_FAIL_CLOSED_VIOLATION:{label}:tier={tier}")

        if not promo_passed:
            for k in ("official_plays", "official_picks", "sniper_card"):
                val = doc.get(k)
                if isinstance(val, list) and len(val) > 0:
                    violations.append(f"TIER_B_OFFICIAL_PICKS_NONEMPTY:{label}.{k}:count={len(val)}")
            for ev in (s5_pin.get("evaluations") or []):
                if isinstance(ev, Mapping) and ev.get("publishAllowed") is True:
                    violations.append(
                        f"TIER_B_FAIL_CLOSED_VIOLATION:{label}:evaluation_publishAllowed_true:{ev.get('pickId')}"
                    )

    if summary_doc is not None:
        _inspect_readiness("summary", summary_doc, is_dossier=False)
    for dp, ddoc in dossiers:
        _inspect_readiness(f"dossier:{dp.name}", ddoc, is_dossier=True)

    return {
        "passed": len(violations) == 0,
        "promotion_criteria_passed": promo_passed,
        "expected_publish_official_picks_allowed": promo_passed,
        "violations": violations,
    }


def audit_nba_connected_artifacts(
    repo_root: Path = REPO_ROOT,
    *,
    slate_date: Optional[str] = None,
    date: Optional[str] = None,
    now_utc: Optional[datetime] = None,
    use_snapshot_as_of: bool = False,
    out_path: Optional[Path] = None,
    write_output: bool = True,
    strict: bool = False,
) -> Dict[str, Any]:
    """
    Execute all 8 NBA pre-tipoff consistency gate checks across connected
    workflow summary, dossiers, Stage-0 truth, sim receipt, 360 board receipt,
    and markdown dossiers.
    """
    eff_root = Path(repo_root)
    eff_date = slate_date or date
    paths = _discover_artifacts(eff_root, eff_date)
    violations: List[str] = []

    stage0_doc, stage0_err = _load_json_safe(paths["stage0_path"])
    sim_doc, sim_err = _load_json_safe(paths["sim_path"])
    board360_doc, board360_err = _load_json_safe(paths["board360_path"])
    summary_doc, summary_err = _load_json_safe(paths["summary_path"])
    heads_doc, _ = _load_json_safe(paths["heads_path"])

    ref_now = now_utc
    if ref_now is None and use_snapshot_as_of:
        for src in (stage0_doc, summary_doc):
            if not isinstance(src, Mapping):
                continue
            for key in ("as_of_utc", "frozen_at_utc", "generated_at_utc"):
                parsed = _parse_iso_utc(src.get(key))
                if parsed is not None:
                    ref_now = parsed
                    break
            if ref_now is not None:
                break
    if ref_now is None:
        ref_now = datetime.now(timezone.utc)
    if ref_now.tzinfo is None:
        ref_now = ref_now.replace(tzinfo=timezone.utc)

    for lbl, err in (
        ("data/nba/stage0_truth_latest.json", stage0_err),
        ("data/nba/nba_sim_verification_receipt.json", sim_err),
        ("data/nba/nba_360_board_sample_receipt.json", board360_err),
        ("data/engine/nba/nba_connected_workflow_latest_summary.json", summary_err),
    ):
        if err is not None:
            violations.append(f"MISSING_OR_INVALID_REQUIRED_ARTIFACT:{lbl}:{err}")

    dossiers: List[Tuple[Path, Dict[str, Any]]] = []
    if not paths["dossier_paths"]:
        violations.append("MISSING_OR_INVALID_REQUIRED_ARTIFACT:data/engine/nba/nba_workflow_dossier_*.json:none_found")
    else:
        for dp in paths["dossier_paths"]:
            ddoc, derr = _load_json_safe(dp)
            if derr is not None or ddoc is None:
                violations.append(f"MISSING_OR_INVALID_REQUIRED_ARTIFACT:{_rel_str(dp, eff_root)}:{derr}")
            else:
                dossiers.append((dp, ddoc))

    md_files: List[Tuple[Path, str]] = []
    if not paths["md_paths"]:
        violations.append("MISSING_OR_INVALID_REQUIRED_ARTIFACT:docs/predictions/research/*/NBA-*.md:none_found")
    else:
        for mp in paths["md_paths"]:
            try:
                raw_b = mp.read_bytes()
                if any(b >= 128 for b in raw_b):
                    violations.append(f"NON_ASCII_MARKDOWN:{_rel_str(mp, eff_root)}")
                md_files.append((mp, raw_b.decode("utf-8", errors="replace")))
            except Exception as exc:
                violations.append(f"MARKDOWN_READ_ERROR:{_rel_str(mp, eff_root)}:{exc}")

    c_a = _check_t30m_starting5(stage0_doc, dossiers, ref_now)
    c_b = _check_roster_contamination(stage0_doc, summary_doc, dossiers, sim_doc, board360_doc, md_files)
    c_c = _check_filipe_conservation(sim_doc, board360_doc, dossiers)
    c_d = _check_conviction_and_copy_hygiene(summary_doc, dossiers, board360_doc, md_files)
    c_e = _check_pinnacle_pricing_and_caps(summary_doc, dossiers, board360_doc)
    c_f = _check_zero_bookmaker_pre_stage5(sim_doc, summary_doc, dossiers)
    c_g = _check_sha256_lineage_chain(stage0_doc, sim_doc, summary_doc, dossiers)
    c_h = _check_tier_b_fail_closed(heads_doc, summary_doc, dossiers)

    checks: Dict[str, Dict[str, Any]] = {
        "required_artifacts_present": {
            "passed": len(violations) == 0,
            "summary_present": summary_doc is not None,
            "dossiers_present": len(dossiers),
            "stage0_present": stage0_doc is not None,
            "sim_receipt_present": sim_doc is not None,
            "board_360_receipt_present": board360_doc is not None,
            "markdown_dossiers_present": len(md_files),
            "violations": list(violations),
        },
        "t30m_starting5": c_a,
        "roster_contamination": c_b,
        "filipe_conservation": c_c,
        "conviction_and_copy_hygiene": c_d,
        "pinnacle_487_pricing_and_caps": c_e,
        "zero_bookmaker_pre_stage5": c_f,
        "sha256_lineage_chain": c_g,
        "tier_b_fail_closed": c_h,
    }

    for ck in (c_a, c_b, c_c, c_d, c_e, c_f, c_g, c_h):
        violations.extend(ck.get("violations") or [])

    passed = len(violations) == 0
    ts_utc = ref_now.strftime("%Y-%m-%dT%H:%M:%SZ")
    inferred_date = eff_date or (stage0_doc.get("slate_date") if stage0_doc else None) or ref_now.strftime("%Y-%m-%d")

    report: Dict[str, Any] = {
        "schema": "gse.nba_pretipoff_consistency_gate.v1",
        "timestamp_utc": ts_utc,
        "slate_date": str(inferred_date),
        "strict": bool(strict),
        "passed": passed,
        "violations": violations,
        "audited_dossiers_count": len(dossiers),
        "audited_markdown_count": len(md_files),
        "checks": checks,
        "artifacts_inspected": {
            "summary": _rel_str(paths["summary_path"], eff_root),
            "dossiers": [_rel_str(dp, eff_root) for dp, _ in dossiers],
            "stage0_truth": _rel_str(paths["stage0_path"], eff_root),
            "sim_receipt": _rel_str(paths["sim_path"], eff_root),
            "board_360_receipt": _rel_str(paths["board360_path"], eff_root),
            "markdown_dossiers": [_rel_str(mp, eff_root) for mp, _ in md_files],
        },
    }
    canon = json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    report["gate_receipt_sha256"] = hashlib.sha256(canon).hexdigest()

    if write_output or out_path is not None:
        target = Path(out_path) if out_path is not None else (eff_root / DEFAULT_OUT_REL)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="ascii")

    return report


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="GSE Non-Bypassable NBA Pre-Tipoff Consistency Gate (w4-s03)"
    )
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on any violation or missing artifact")
    parser.add_argument("--date", default=None, help="Target slate date YYYY-MM-DD")
    parser.add_argument(
        "--out",
        default=None,
        help="Output JSON path (default: data/engine/nba/nba_pretipoff_gate_latest.json)",
    )
    parser.add_argument(
        "--repo-root",
        default=None,
        help="Override repo root path (defaults to relative Path(__file__) parents[2])",
    )
    parser.add_argument(
        "--as-of-snapshot",
        action="store_true",
        help="Evaluate T-30m window relative to frozen snapshot as_of_utc rather than current wall-clock time",
    )
    args = parser.parse_args(argv)

    eff_root = Path(args.repo_root) if args.repo_root else REPO_ROOT
    out_p = Path(args.out) if args.out else None

    report = audit_nba_connected_artifacts(
        eff_root,
        slate_date=args.date,
        use_snapshot_as_of=bool(args.as_of_snapshot),
        out_path=out_p,
        write_output=True,
        strict=args.strict,
    )
    print(
        json.dumps(
            {
                "passed": report["passed"],
                "violations_count": len(report["violations"]),
                "violations": report["violations"],
                "audited_dossiers_count": report["audited_dossiers_count"],
                "timestamp_utc": report["timestamp_utc"],
                "gate_receipt_sha256": report["gate_receipt_sha256"],
            },
            ensure_ascii=True,
        )
    )
    if args.strict:
        return 0 if report["passed"] else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
