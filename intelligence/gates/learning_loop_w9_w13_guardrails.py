"""Weeks 9-13 & Dec 7 MNF Forensic Learning-Loop Hard Guardrails for Predictions & DFS Builders.

Codifies permanent rules derived from Garrett's Weeks 9-13 DraftKings
Predictions (environment pairs vs multi-leg prop parlays) and DraftKings
DFS GameCenter audits (Thanksgiving 0.38-pt miss + Dec 7 MNF post-mortem).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional

import pandas as pd


@dataclass(frozen=True)
class GuardrailViolation:
    """Structured violation emitted by Predictions or DFS learning-loop checks."""

    rule_id: str
    severity: str
    surface: str
    message: str
    recommendation: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _to_float(val: Any) -> Optional[float]:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _to_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return False
    if isinstance(val, (int, float)):
        return bool(val)
    return str(val).strip().lower() in {"1", "true", "yes", "y"}


def evaluate_predictions_ticket_guardrails(
    legs: List[Dict[str, Any]],
    existing_slate_legs: Optional[List[Dict[str, Any]]] = None,
    ticket_tier: str = "CORE",
    stake_units: Optional[float] = None,
) -> Dict[str, Any]:
    """Audit a DraftKings Predictions / Pick'em ticket against W9-W13 & MNF prop traps.

    Expected leg keys (optional fields degrade gracefully when omitted):
      - market: str (e.g. 'qb_pass_yds', 'wr_rec_yds', 'rb_rec_yds', 'qb_pass_tds',
                     'game_total', 'alt_total', 'team_total', 'total_tds', 'longest_fg', 'spread', 'ml')
      - direction: str ('OVER' | 'UNDER' | 'SIDE')
      - period: str ('FULL' | '1H' | '1Q')
      - line: float
      - game_id: str
      - team: str
      - opponent: str
      - team_spread: float (positive = underdog, e.g. +6.5)
      - implied_win_prob: float
      - team_implied_total: float
      - is_backup_rb: bool
      - starter_active: bool
      - opp_sack_rate: float
      - opp_pass_rush_tier: str ('ELITE' | 'AVERAGE' | 'WEAK')
    """
    violations: List[GuardrailViolation] = []
    normalized_legs = [dict(leg) for leg in legs]
    prior_legs = [dict(leg) for leg in (existing_slate_legs or [])]

    tier_clean = str(ticket_tier or "CORE").strip().upper()
    is_lottery = tier_clean in {"LOTTERY", "ENTERTAINMENT"} or (
        stake_units is not None and float(stake_units) <= 0.15
    )

    # Dec 7 MNF Rule A: Core bankroll capped at <= 2 legs (simple 1-2 leg macro/script edge).
    if len(normalized_legs) > 2 and not is_lottery:
        violations.append(
            GuardrailViolation(
                rule_id="CORE_PARLAY_TWO_LEG_CAP_BLOCK",
                severity="BLOCK",
                surface="predictions",
                message=(
                    f"Ticket has {len(normalized_legs)} legs under CORE sizing "
                    "(Nov 29-Dec 7 data: 1-2 leg tickets won 9/10 vs 0/8 for 3-5 leg parlays)."
                ),
                recommendation=(
                    "Reduce to 1-2 correlated script legs (1.0u singles / 0.5u pairs) "
                    "or mark explicitly as LOTTERY (<=0.15u)."
                ),
            )
        )

    # Dec 7 MNF Rule B: Block same-game combos pairing Game/Alt Total UNDER with >=2 WR/TE Rec Yds OVERs.
    under_total_games = {
        str(leg.get("game_id", "__DEFAULT__")).strip() or "__DEFAULT__"
        for leg in normalized_legs
        if str(leg.get("market", "")).lower() in {"game_total", "alt_total"}
        and str(leg.get("direction", "")).upper() == "UNDER"
    }
    rec_over_counts_by_game: Dict[str, int] = {}
    for leg in normalized_legs:
        if (
            str(leg.get("market", "")).lower() in {"wr_rec_yds", "te_rec_yds", "rec_yds"}
            and str(leg.get("direction", "")).upper() == "OVER"
        ):
            gid = str(leg.get("game_id", "__DEFAULT__")).strip() or "__DEFAULT__"
            rec_over_counts_by_game[gid] = rec_over_counts_by_game.get(gid, 0) + 1
    for gid in under_total_games:
        over_cnt = rec_over_counts_by_game.get(gid, 0)
        if over_cnt >= 2:
            violations.append(
                GuardrailViolation(
                    rule_id="CONTRADICTORY_SCRIPT_COMBO_BLOCK",
                    severity="BLOCK",
                    surface="predictions",
                    message=(
                        f"Same-game combo ({gid}) mixes Game/Alt Total UNDER with "
                        f"{over_cnt} receiver yardage OVER legs."
                    ),
                    recommendation=(
                        "Never mix an Under game total with multiple receiver yardage Overs "
                        "in the same game."
                    ),
                )
            )

    has_total_or_td_under = any(
        str(leg.get("market", "")).lower() in {"game_total", "alt_total", "total_tds"}
        and str(leg.get("direction", "")).upper() == "UNDER"
        for leg in normalized_legs
    )

    env_markets = {"game_total", "alt_total", "team_total", "longest_fg", "total_tds", "spread", "ml"}
    all_env_or_correlated = bool(normalized_legs) and all(
        str(leg.get("market", "")).lower() in env_markets for leg in normalized_legs
    )

    for leg in normalized_legs:
        market = str(leg.get("market", "")).lower()
        direction = str(leg.get("direction", "")).upper()
        period = str(leg.get("period", "FULL")).upper()
        line = _to_float(leg.get("line"))
        team_spread = _to_float(leg.get("team_spread"))
        win_prob = _to_float(leg.get("implied_win_prob"))
        team_total = _to_float(leg.get("team_implied_total"))
        game_id = str(leg.get("game_id", "")).strip()
        leg_team = str(leg.get("team", "")).strip().upper()
        leg_opp = str(leg.get("opponent", "")).strip().upper()

        # Rule 1 (W13 Bryce Young): Heavy-underdog full-game QB passing yards UNDER vs prevent defense
        if market == "qb_pass_yds" and direction == "UNDER" and period == "FULL":
            heavy_dog = (team_spread is not None and team_spread >= 4.5) or (
                win_prob is not None and win_prob <= 0.36
            )
            if heavy_dog:
                violations.append(
                    GuardrailViolation(
                        rule_id="GARBAGE_TIME_QB_PASS_YDS_UNDER_BLOCK",
                        severity="BLOCK",
                        surface="predictions",
                        message=(
                            f"Full-game QB Pass Yds UNDER blocked for underdog "
                            f"(spread={team_spread}, win_prob={win_prob}): vulnerable to Q3/Q4 prevent defense."
                        ),
                        recommendation="Switch to 1H Passing Yards UNDER, Team Total UNDER, or Opponent Spread.",
                    )
                )

        # Rule 2 (W13 Xavier Hutchinson): Low-bar WR yardage UNDER glued onto Total/TD Under combo
        if (
            market == "wr_rec_yds"
            and direction == "UNDER"
            and len(normalized_legs) >= 2
            and has_total_or_td_under
            and line is not None
            and line < 35.0
        ):
            violations.append(
                GuardrailViolation(
                    rule_id="FRAGILE_WR_LOW_LINE_UNDER_COMBO_BLOCK",
                    severity="BLOCK",
                    surface="predictions",
                    message=(
                        f"WR Receiving Yards UNDER {line} blocked inside Total/TD Under combo: "
                        "WR1 bracket spillover or one busted coverage destroys a winning game-script ticket."
                    ),
                    recommendation="Drop the low-bar WR yardage Under leg and keep the pure game-environment combo.",
                )
            )

        # Rule 3 (W13 Samaje Perine): Backup RB receiving OVER vs elite pass rush when starter is active
        if market == "rb_rec_yds" and direction == "OVER":
            is_backup = _to_bool(leg.get("is_backup_rb"))
            starter_active = leg.get("starter_active")
            starter_is_active = True if starter_active is None else _to_bool(starter_active)
            opp_sack_rate = _to_float(leg.get("opp_sack_rate"))
            opp_tier = str(leg.get("opp_pass_rush_tier", "")).upper()
            elite_rush = opp_tier == "ELITE" or (opp_sack_rate is not None and opp_sack_rate >= 0.065)
            if is_backup and starter_is_active and elite_rush:
                violations.append(
                    GuardrailViolation(
                        rule_id="BACKUP_RB_REC_PASS_PRO_TRAP_BLOCK",
                        severity="BLOCK",
                        surface="predictions",
                        message=(
                            "Backup RB Receiving Yards OVER blocked against elite pass rush with starter active: "
                            "blitz-pickup/pass-pro absorbs snaps while RB1 takes checkdowns."
                        ),
                        recommendation="Only play RB receiving Overs on confirmed route-running RB1s or when RB1 is OUT.",
                    )
                )

        # Rule 4 (W12 Tyler Shough): Over 1.5 Pass TDs on low-total underdog or conflicting with opp spread
        if market == "qb_pass_tds" and direction == "OVER" and line is not None and line >= 1.5:
            low_total_dog = (
                team_total is not None
                and team_total <= 20.5
                and team_spread is not None
                and team_spread >= 3.5
            )
            conflicting_opp_spread = False
            for other in normalized_legs + prior_legs:
                if other is leg:
                    continue
                other_gid = str(other.get("game_id", "")).strip()
                if game_id and other_gid and other_gid != game_id:
                    continue
                if str(other.get("market", "")).lower() == "spread":
                    other_line = _to_float(other.get("line"))
                    other_team = str(other.get("team", "")).strip().upper()
                    if other_line is not None and other_line <= -6.5:
                        if (leg_opp and other_team == leg_opp) or (leg_team and other_team != leg_team) or not other_team:
                            conflicting_opp_spread = True
                            break
            if low_total_dog or conflicting_opp_spread:
                violations.append(
                    GuardrailViolation(
                        rule_id="LOW_TOTAL_UNDERDOG_PASS_TD_OVER_BLOCK",
                        severity="BLOCK",
                        surface="predictions",
                        message=(
                            f"QB Pass TDs OVER {line} blocked on low-total underdog / conflicting spread "
                            f"(team_implied_total={team_total}, spread={team_spread}, opp_spread_conflict={conflicting_opp_spread})."
                        ),
                        recommendation="Skip high-variance Pass TD Overs on struggling underdog offenses.",
                    )
                )

    blocked = any(v.severity == "BLOCK" for v in violations)
    tier = "BLOCKED" if blocked else ("CORE_ENVIRONMENT_SUPERPOWER" if all_env_or_correlated else "APPROVED_PROP")
    return {
        "allowed": not blocked,
        "tier": tier,
        "violations": [v.to_dict() for v in violations],
    }


def get_w9_w13_dfs_player_violations(row: Any, fallback_label: str = "player") -> List[GuardrailViolation]:
    """Return W9-W13 & Dec 7 MNF single-player role/environment violations for one DFS player row."""
    violations: List[GuardrailViolation] = []
    pos = str(row.get("position", "")).upper()
    sal = _to_float(row.get("salary")) or 0.0
    name = str(row.get("player", fallback_label))

    # Rule 5b: No blocking-first TE or sub-55% route participation or <12% target share on sub-$4k skill punts
    if pos in {"WR", "TE"} and sal < 4000.0:
        is_blocking_te = _to_bool(row.get("is_blocking_te"))
        route_part = _to_float(row.get("route_participation"))
        tgt_share = _to_float(row.get("target_share"))
        bad_role = (
            is_blocking_te
            or (route_part is not None and route_part < 0.55)
            or (tgt_share is not None and tgt_share < 0.12)
        )
        if bad_role:
            violations.append(
                GuardrailViolation(
                    rule_id="BLOCKING_TE_AND_LOW_TARGET_SHARE_BLOCK",
                    severity="BLOCK",
                    surface="dfs",
                    message=(
                        f"Sub-$4k punt {name} (${int(sal)}, {pos}) fails role gate "
                        f"(blocking_te={is_blocking_te}, route_part={route_part}, target_share={tgt_share})."
                    ),
                    recommendation="Require >=55% route participation and >=12% target share for sub-$4k WRs/TEs.",
                )
            )

    # Dec 7 MNF Rule C (W12-W13 Addison / post-surgery snap-cap trap):
    # Extend snap-cap protection up to <=$5,000 whenever a skill player is returning from injury
    # with expected snap share < 60%.
    if pos in {"QB", "RB", "WR", "TE"} and 0.0 < sal <= 5000.0:
        returning = _to_bool(row.get("returning_from_injury")) or _to_bool(row.get("post_surgery"))
        snap_pct = _to_float(row.get("expected_snap_pct"))
        if snap_pct is None:
            snap_pct = _to_float(row.get("snap_pct"))
        if snap_pct is not None and snap_pct > 1.0:
            snap_pct = snap_pct / 100.0
        if returning and snap_pct is not None and snap_pct < 0.60:
            violations.append(
                GuardrailViolation(
                    rule_id="POST_SURGERY_SNAP_CAP_BLOCK",
                    severity="BLOCK",
                    surface="dfs",
                    message=(
                        f"Post-injury / snap-capped value play {name} (${int(sal)}, {pos}) "
                        f"has expected_snap_pct={snap_pct:.2f} < 0.60."
                    ),
                    recommendation="Block <=$5,000 returning-from-injury players capped below 60% expected snaps.",
                )
            )

    # Rule 6a: Cheap QBs <=$5,600 ONLY in shootouts >=44.5 total unless elite rushing floor >=45 yds
    if pos == "QB":
        game_total = _to_float(row.get("game_total"))
        proj_rush = _to_float(row.get("proj_rush_yds")) or 0.0
        if sal <= 5600.0 and game_total is not None and game_total < 44.5 and proj_rush < 45.0:
            violations.append(
                GuardrailViolation(
                    rule_id="CHEAP_QB_SHOOTOUT_ENV_RULE",
                    severity="BLOCK",
                    surface="dfs",
                    message=(
                        f"Cheap QB {name} (${int(sal)}) is in low-total game ({game_total} < 44.5) "
                        f"without >=45 proj rush yds ({proj_rush})."
                    ),
                    recommendation="Restrict sub-$5.6k QBs to >=44.5 total shootouts or true 45+ rush-yd runners.",
                )
            )

    # Rule 6b (cap): Punt DSTs <=$2,800 ONLY vs <24.5 opp implied total
    if pos == "DST":
        opp_total = _to_float(row.get("opp_implied_total"))
        if sal <= 2800.0 and opp_total is not None and opp_total >= 24.5:
            violations.append(
                GuardrailViolation(
                    rule_id="PUNT_DST_OPP_TOTAL_CAP",
                    severity="BLOCK",
                    surface="dfs",
                    message=(
                        f"Punt DST {name} (${int(sal)}) faces high opponent implied total "
                        f"({opp_total} >= 24.5)."
                    ),
                    recommendation="Only roster <=$2.8k DSTs against <24.5 implied opponent totals.",
                )
            )

    return violations


def evaluate_dfs_lineup_guardrails(lineup_df: pd.DataFrame) -> Dict[str, Any]:
    """Audit a 9-man DraftKings Classic DFS lineup against W9-W13 & Dec 7 MNF construction leaks."""
    violations: List[GuardrailViolation] = []
    df = lineup_df.copy().reset_index(drop=True)

    # Rule 5a: Max ONE sub-$4,000 non-DST player per lineup
    sub_4k_punts = []
    for idx, row in df.iterrows():
        pos = str(row.get("position", "")).upper()
        sal = _to_float(row.get("salary")) or 0.0
        if pos != "DST" and sal < 4000.0:
            sub_4k_punts.append(str(row.get("player", f"row_{idx}")))
    if len(sub_4k_punts) > 1:
        violations.append(
            GuardrailViolation(
                rule_id="MAX_ONE_SUB_4K_PUNT_RULE",
                severity="BLOCK",
                surface="dfs",
                message=f"Lineup carries {len(sub_4k_punts)} sub-$4k non-DST punts ({sub_4k_punts}); max allowed is 1.",
                recommendation="Drop one top stud down one salary tier to replace dead punts with real target earners.",
            )
        )

    qb_opps: List[str] = []
    for idx, row in df.iterrows():
        violations.extend(get_w9_w13_dfs_player_violations(row, fallback_label=f"row_{idx}"))
        if str(row.get("position", "")).upper() == "QB":
            qb_opps.append(str(row.get("opponent", "")).upper())

    # Rule 6b (conflict): DST never faces lineup QB
    for idx, row in df.iterrows():
        if str(row.get("position", "")).upper() != "DST":
            continue
        name = str(row.get("player", f"row_{idx}"))
        dst_team = str(row.get("team", "")).upper()
        if dst_team and dst_team in qb_opps:
            violations.append(
                GuardrailViolation(
                    rule_id="QB_VS_OPP_DST_CONFLICT",
                    severity="BLOCK",
                    surface="dfs",
                    message=f"Negative correlation: DST {name} ({dst_team}) plays against lineup QB.",
                    recommendation="Never pair a QB against your own lineup's DST.",
                )
            )

    return {
        "allowed": not any(v.severity == "BLOCK" for v in violations),
        "violations": [v.to_dict() for v in violations],
    }
