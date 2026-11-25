"""
Phase 36 (BK-47): GSE 10-Gate DraftKings NFL DFS Operating System.
Codifies the exact 10-gate weekly release protocol (Gate 00..Gate 09), all 11
Week-3 post-mortem lessons learned, Jeff Mans Core Four value/pipeline rules,
and Garrett's pre-lock call registry / post-slate scorecard from:
  - GSE_DFS_Process_System.html
  - DRAFTKINGS-DFS-COMPLETE-DEEP-DIVE-2026-11-07.md (EYI Package)

All 10 gates are fail-closed: if ANY gate fails, `ship_approved=False`.
Zero sportsbook copying, zero unverified weather narratives, zero injury exceptions.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

DK_CLASSIC_SALARY_CAP = 50_000
DK_CLASSIC_ROSTER_SLOTS = ("QB", "RB", "RB", "WR", "WR", "WR", "TE", "FLEX", "DST")
MAX_SAME_TEAM_PASS_CATCHERS_WITH_QB = 2
MAX_ROAD_FAVORITE_SALARY_SHARE = 0.35
ALLOWED_LOCKED_V1_SOURCES = frozenset(
    {
        "draftkings_salaries",
        "draftkings_ownership",
        "fantasyguru_core_four",
        "weather_com_gameday",
        "official_inactives",
        "gse_engine_signals",
    }
)
DISQUALIFYING_INJURY_FLAGS = frozenset({"Q", "D", "O", "IR", "PUP", "NFI", "SUSP", "OUT", "DOUBTFUL", "QUESTIONABLE"})


@dataclass(frozen=True)
class DFSPlayerInput:
    """Single player record in a DraftKings Classic NFL slate or lineup."""

    player_id: str
    name: str
    team: str
    opponent: str
    position: str  # QB, RB, WR, TE, DST
    salary: int
    roster_slot: str = ""  # QB, RB, WR, TE, FLEX, DST
    proj_dk_pts: float = 0.0
    proj_ownership_pct: float = 0.0
    rush_yds_proj: float = 0.0
    rush_td_proj: float = 0.0
    injury_status: str = ""  # "", "Q", "D", "O", "IR", etc.
    is_road_favorite: bool = False
    garbage_time_q4_target_share: float = 0.0  # fraction of recent volume from Q4 trailing >= 14 pts
    ol_vs_dl_grade: float = 0.0  # -100 to +100 Mans/BK-40 trench grade
    sim_p90_ceiling: float = 0.0
    actual_dk_pts: Optional[float] = None


@dataclass(frozen=True)
class GarrettCallRecord:
    """Gate 08 pre-lock human conviction record (Garrett's Calls)."""

    date: str
    player: str
    call_type: str  # "start", "fade", "prop"
    reason: str
    logged_pre_lock: bool = True
    actual_hit: Optional[bool] = None


@dataclass(frozen=True)
class WeatherReading:
    """Gate 05 verified game-day numeric weather reading (narratives rejected)."""

    game_id: str
    wind_mph: float
    temp_f: float
    precip_prob: float
    is_dome: bool
    hours_before_lock: float
    source: str = "weather_com_gameday"


@dataclass(frozen=True)
class DFSLockContext:
    """Slate-level verification state for Gates 00, 01, 02, 05, 07, 08, 09."""

    slate_id: str
    locked_sources: Tuple[str, ...]
    sources_swapped_midweek: bool
    full_qb_pool: Tuple[DFSPlayerInput, ...]
    faded_game_teams: Tuple[str, ...] = ()
    weather_readings: Tuple[WeatherReading, ...] = ()
    written_theses_teams: Tuple[str, ...] = ()
    garrett_calls: Tuple[GarrettCallRecord, ...] = ()
    sims_run: int = 0
    lineup_sim_top_decile_ceiling: float = 0.0
    field_top_decile_threshold: float = 0.0
    lineup_sim_roi: float = 0.0
    require_full_salary_spend: bool = True
    min_salary_spent: int = 49_500


@dataclass(frozen=True)
class GateCheckResult:
    gate_id: str
    name: str
    passed: bool
    severity: str  # "HARD_FAIL" or "PASS"
    reason: str
    metrics: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DFS10GateAuditReport:
    slate_id: str
    gates_passed: int
    gates_total: int
    ship_approved: bool
    salary_spent: int
    salary_remaining: int
    failed_gates: List[str]
    gate_results: List[GateCheckResult]
    rushing_value_qbs: List[Dict[str, Any]]
    garbage_time_adjusted_total_proj: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def compute_garbage_time_discounted_projection(
    raw_proj_dk_pts: float,
    garbage_time_q4_share: float,
    discount_slope: float = 0.65,
) -> float:
    """
    Gate 06 (Lesson 03): Hard-discount projected DK points whose recent volume
    came from 4th-quarter garbage time trailing by 14+ points (Schultz Week-2/3 lesson).
    """
    share = max(0.0, min(1.0, float(garbage_time_q4_share)))
    # At 57% garbage-time share (8 of 14 targets in Q4 trailing), discounts ~37% of inflated proj
    multiplier = max(0.40, 1.0 - discount_slope * share)
    return round(float(raw_proj_dk_pts) * multiplier, 3)


def scan_qb_pool_for_rushing_value(
    qb_pool: Sequence[DFSPlayerInput],
    cheap_salary_max: int = 5_800,
    min_rush_yds_floor: float = 22.0,
) -> List[Dict[str, Any]]:
    """
    Gate 01 (Lesson 01): Scan EVERY starting QB before locking any QB.
    Flags cheap dual-threat QBs with rushing floors (e.g., Mariota/Watson archetype)
    so high-priced QBs never crowd out optimal salary-adjusted ceilings.
    """
    ranked: List[Dict[str, Any]] = []
    for qb in qb_pool:
        if qb.position.upper() != "QB" or qb.salary <= 0:
            continue
        rush_floor_pts = 0.1 * qb.rush_yds_proj + 6.0 * qb.rush_td_proj
        pts_per_1k = qb.proj_dk_pts / (qb.salary / 1000.0)
        is_cheap_rushing_value = (
            qb.salary <= cheap_salary_max
            and (qb.rush_yds_proj >= min_rush_yds_floor or rush_floor_pts >= 3.5)
            and qb.injury_status.strip().upper() not in DISQUALIFYING_INJURY_FLAGS
        )
        ranked.append(
            {
                "player": qb.name,
                "team": qb.team,
                "salary": qb.salary,
                "proj_dk_pts": round(qb.proj_dk_pts, 2),
                "rush_floor_pts": round(rush_floor_pts, 2),
                "pts_per_1k": round(pts_per_1k, 3),
                "is_cheap_rushing_value": is_cheap_rushing_value,
            }
        )
    ranked.sort(key=lambda r: (r["is_cheap_rushing_value"], r["pts_per_1k"], r["proj_dk_pts"]), reverse=True)
    return ranked


def build_core_four_candidates(
    player_pool: Sequence[DFSPlayerInput],
    max_chalk_pieces: int = 2,
    chalk_ownership_cutoff: float = 22.0,
) -> Dict[str, Any]:
    """
    Jeff Mans / GSE Core Four constructor (1 QB, 1 RB, 1 WR, 1 TE):
    Co-weights value (pts/$1k), ceiling, OL-vs-DL trench grade (-100..+100),
    rushing floor for QBs, and ownership discipline (max chalk pieces cap).
    """
    clean_pool = [
        p for p in player_pool
        if p.injury_status.strip().upper() not in DISQUALIFYING_INJURY_FLAGS and p.salary > 0
    ]
    selected: Dict[str, Dict[str, Any]] = {}
    chalk_used = 0

    for pos in ("QB", "RB", "WR", "TE"):
        cands = [p for p in clean_pool if p.position.upper() == pos]
        scored: List[Tuple[float, DFSPlayerInput, float]] = []
        for p in cands:
            adj_proj = compute_garbage_time_discounted_projection(p.proj_dk_pts, p.garbage_time_q4_target_share)
            value = adj_proj / (p.salary / 1000.0)
            rush_bonus = 0.08 * p.rush_yds_proj if pos == "QB" else 0.0
            trench_bonus = 0.015 * max(-100.0, min(100.0, p.ol_vs_dl_grade))
            ceil_bonus = 0.12 * (p.sim_p90_ceiling if p.sim_p90_ceiling > 0 else adj_proj * 1.35)
            score = 2.4 * value + 0.45 * adj_proj + rush_bonus + trench_bonus + ceil_bonus
            scored.append((score, p, adj_proj))
        scored.sort(key=lambda x: x[0], reverse=True)

        chosen = None
        for sc, p, adj_proj in scored:
            is_chalk = p.proj_ownership_pct >= chalk_ownership_cutoff
            if is_chalk and chalk_used >= max_chalk_pieces:
                continue
            chosen = (sc, p, adj_proj, is_chalk)
            break
        if chosen is None and scored:
            sc, p, adj_proj = scored[0]
            chosen = (sc, p, adj_proj, p.proj_ownership_pct >= chalk_ownership_cutoff)
        if chosen is not None:
            sc, p, adj_proj, is_chalk = chosen
            if is_chalk:
                chalk_used += 1
            selected[pos] = {
                "player": p.name,
                "team": p.team,
                "salary": p.salary,
                "adj_proj_dk_pts": adj_proj,
                "ownership_pct": p.proj_ownership_pct,
                "ol_vs_dl_grade": p.ol_vs_dl_grade,
                "core_score": round(sc, 3),
                "is_chalk": is_chalk,
            }

    total_salary = sum(v["salary"] for v in selected.values())
    return {
        "core_four": selected,
        "core_four_salary": total_salary,
        "remaining_for_5_spots": DK_CLASSIC_SALARY_CAP - total_salary,
        "avg_remaining_per_spot": round((DK_CLASSIC_SALARY_CAP - total_salary) / 5.0, 1),
        "chalk_count": chalk_used,
        "max_chalk_pieces": max_chalk_pieces,
    }


def score_garrett_calls_post_slate(calls: Sequence[GarrettCallRecord]) -> Dict[str, Any]:
    """Gate 08 & Lesson 11: Transparent post-slate hit-rate audit (hits AND misses logged)."""
    pre_lock = [c for c in calls if c.logged_pre_lock]
    graded = [c for c in pre_lock if c.actual_hit is not None]
    hits = sum(1 for c in graded if c.actual_hit)
    misses = len(graded) - hits
    return {
        "total_logged": len(calls),
        "logged_pre_lock": len(pre_lock),
        "graded": len(graded),
        "hits": hits,
        "misses": misses,
        "hit_rate": round(hits / len(graded), 4) if graded else None,
    }


def evaluate_dfs_10gate_audit(
    lineup: Sequence[DFSPlayerInput],
    ctx: DFSLockContext,
) -> DFS10GateAuditReport:
    """
    Execute all 10 fail-closed GSE DFS Release Gates (Gate 00..Gate 09).
    If ANY gate fails, ship_approved=False.
    """
    results: List[GateCheckResult] = []
    salary_spent = sum(p.salary for p in lineup)
    salary_remaining = DK_CLASSIC_SALARY_CAP - salary_spent

    # GATE 00: Data Lock
    missing_sources = sorted(ALLOWED_LOCKED_V1_SOURCES - set(ctx.locked_sources))
    g00_ok = (not ctx.sources_swapped_midweek) and (len(missing_sources) == 0)
    results.append(
        GateCheckResult(
            gate_id="GATE_00",
            name="Data Lock",
            passed=g00_ok,
            severity="PASS" if g00_ok else "HARD_FAIL",
            reason=(
                "All 6 v1 sources locked with zero mid-week swaps."
                if g00_ok
                else f"Data lock violated: swapped={ctx.sources_swapped_midweek}, missing={missing_sources}"
            ),
            metrics={"missing_sources": missing_sources, "sources_swapped_midweek": ctx.sources_swapped_midweek},
        )
    )

    # GATE 01: Full QB Pool Scan
    rushing_qbs = scan_qb_pool_for_rushing_value(ctx.full_qb_pool)
    lineup_qbs = [p for p in lineup if p.position.upper() == "QB"]
    qb_pool_names = {p.name for p in ctx.full_qb_pool if p.position.upper() == "QB"}
    g01_ok = len(qb_pool_names) >= 10 and len(lineup_qbs) == 1 and lineup_qbs[0].name in qb_pool_names
    results.append(
        GateCheckResult(
            gate_id="GATE_01",
            name="QB Pool Scan",
            passed=g01_ok,
            severity="PASS" if g01_ok else "HARD_FAIL",
            reason=(
                f"Scanned {len(qb_pool_names)} starting QBs; flagged {sum(1 for r in rushing_qbs if r['is_cheap_rushing_value'])} cheap rushing-floor QBs."
                if g01_ok
                else f"QB pool incomplete ({len(qb_pool_names)} scanned) or lineup QB missing from pre-lock scan."
            ),
            metrics={
                "qbs_scanned": len(qb_pool_names),
                "cheap_rushing_qbs": [r["player"] for r in rushing_qbs if r["is_cheap_rushing_value"]],
            },
        )
    )

    # GATE 02: Game-Pick Firewall (team fades must NOT silently purge opposing players from pool)
    faded_set = {t.upper() for t in ctx.faded_game_teams}
    pool_opponents_of_fades = [
        p.name for p in ctx.full_qb_pool if p.team.upper() in faded_set or p.opponent.upper() in faded_set
    ]
    g02_ok = (len(faded_set) == 0) or (len(pool_opponents_of_fades) > 0)
    results.append(
        GateCheckResult(
            gate_id="GATE_02",
            name="Game-Pick Firewall",
            passed=g02_ok,
            severity="PASS" if g02_ok else "HARD_FAIL",
            reason=(
                "Team fades did not veto players from eligible DFS pools."
                if g02_ok
                else f"Firewall breach: faded teams {sorted(faded_set)} have zero QBs left in pool."
            ),
            metrics={"faded_teams": sorted(faded_set), "players_retained_in_pool": len(pool_opponents_of_fades)},
        )
    )

    # GATE 03: Stack Rules + Salary Cap + No TE at FLEX + No >=35% Road-Favorite Concentration
    violations: List[str] = []
    if len(lineup) != 9:
        violations.append(f"roster_size={len(lineup)}!=9")
    if salary_spent > DK_CLASSIC_SALARY_CAP:
        violations.append(f"over_cap={salary_spent}")
    if ctx.require_full_salary_spend and salary_spent < ctx.min_salary_spent:
        violations.append(f"under_spent={salary_spent}<{ctx.min_salary_spent}")
    te_at_flex = [p.name for p in lineup if p.roster_slot.upper() == "FLEX" and p.position.upper() == "TE"]
    if te_at_flex:
        violations.append(f"te_at_flex={te_at_flex}")
    if lineup_qbs:
        qb_team = lineup_qbs[0].team.upper()
        same_team_catchers = [
            p.name for p in lineup
            if p.team.upper() == qb_team and p.position.upper() in ("WR", "TE")
        ]
        if len(same_team_catchers) > MAX_SAME_TEAM_PASS_CATCHERS_WITH_QB:
            violations.append(f"qb_stack_exceeds_2={same_team_catchers}")
    # Lesson 07: No fragile >=35% salary concentration in a single road-favorite team stack
    road_fav_team_sal: Dict[str, int] = {}
    for p in lineup:
        if p.is_road_favorite:
            road_fav_team_sal[p.team.upper()] = road_fav_team_sal.get(p.team.upper(), 0) + p.salary
    for tm, sal in road_fav_team_sal.items():
        if sal / DK_CLASSIC_SALARY_CAP >= MAX_ROAD_FAVORITE_SALARY_SHARE:
            violations.append(f"road_fav_concentration_{tm}={sal/DK_CLASSIC_SALARY_CAP:.3f}>=0.35")

    g03_ok = len(violations) == 0
    results.append(
        GateCheckResult(
            gate_id="GATE_03",
            name="Stack & Salary Rules",
            passed=g03_ok,
            severity="PASS" if g03_ok else "HARD_FAIL",
            reason=(
                f"Valid 9-man DK Classic build (${salary_spent:,} spent, <=2 same-team pass-catchers, no TE at FLEX, <35% road-fav stack)."
                if g03_ok
                else "Stack/cap violations: " + "; ".join(violations)
            ),
            metrics={"salary_spent": salary_spent, "violations": violations},
        )
    )

    # GATE 04: Injury Gate (ANY flag = removed, zero exceptions)
    flagged_players = [
        f"{p.name} ({p.injury_status})"
        for p in lineup
        if p.injury_status.strip().upper() in DISQUALIFYING_INJURY_FLAGS
    ]
    g04_ok = len(flagged_players) == 0
    results.append(
        GateCheckResult(
            gate_id="GATE_04",
            name="Injury Gate",
            passed=g04_ok,
            severity="PASS" if g04_ok else "HARD_FAIL",
            reason=(
                "Zero injury flags across all 9 rostered players."
                if g04_ok
                else f"Disqualifying injury flags present: {flagged_players}"
            ),
            metrics={"flagged_players": flagged_players},
        )
    )

    # GATE 05: Weather Gate (verified numeric readings <= 4 hours before lock)
    stale_weather = [
        w.game_id for w in ctx.weather_readings
        if (not w.is_dome) and (w.hours_before_lock > 4.0 or w.source != "weather_com_gameday")
    ]
    g05_ok = (len(ctx.weather_readings) > 0) and (len(stale_weather) == 0)
    results.append(
        GateCheckResult(
            gate_id="GATE_05",
            name="Weather Gate",
            passed=g05_ok,
            severity="PASS" if g05_ok else "HARD_FAIL",
            reason=(
                f"All {len(ctx.weather_readings)} game weather readings numerically verified within 4h of lock."
                if g05_ok
                else f"Unverified or stale weather readings: count={len(ctx.weather_readings)}, stale={stale_weather}"
            ),
            metrics={"readings_checked": len(ctx.weather_readings), "stale_games": stale_weather},
        )
    )

    # GATE 06: Garbage-Time Discount
    adj_proj_total = 0.0
    garbage_flagged: List[str] = []
    for p in lineup:
        adj = compute_garbage_time_discounted_projection(p.proj_dk_pts, p.garbage_time_q4_target_share)
        adj_proj_total += adj
        if p.garbage_time_q4_target_share >= 0.45:
            garbage_flagged.append(f"{p.name} ({p.garbage_time_q4_target_share:.0%} Q4 trailing)")
    g06_ok = len(garbage_flagged) == 0
    results.append(
        GateCheckResult(
            gate_id="GATE_06",
            name="Garbage-Time Discount",
            passed=g06_ok,
            severity="PASS" if g06_ok else "HARD_FAIL",
            reason=(
                f"Garbage-time discount applied cleanly (adjusted proj={adj_proj_total:.2f} DK pts; zero >=45% Q4-trailing traps)."
                if g06_ok
                else f"Heavy Q4 garbage-time volume trap rostered without pivot: {garbage_flagged}"
            ),
            metrics={"adjusted_total_proj": round(adj_proj_total, 2), "garbage_traps": garbage_flagged},
        )
    )

    # GATE 07: Thesis-to-Roster Audit (every written blowout/game thesis has >= 1 rostered player)
    rostered_teams = {p.team.upper() for p in lineup}
    orphan_theses = [t.upper() for t in ctx.written_theses_teams if t.upper() not in rostered_teams]
    g07_ok = len(orphan_theses) == 0
    results.append(
        GateCheckResult(
            gate_id="GATE_07",
            name="Thesis-to-Roster Audit",
            passed=g07_ok,
            severity="PASS" if g07_ok else "HARD_FAIL",
            reason=(
                f"All {len(ctx.written_theses_teams)} written team theses have rostered exposure."
                if g07_ok
                else f"Written thesis with ZERO rostered players (Gibbs Week-3 lesson): {orphan_theses}"
            ),
            metrics={"written_theses_teams": list(ctx.written_theses_teams), "orphan_theses": orphan_theses},
        )
    )

    # GATE 08: Garrett's Calls (logged pre-lock, never ignored)
    pre_lock_calls = [c for c in ctx.garrett_calls if c.logged_pre_lock]
    unlogged_calls = [c.player for c in ctx.garrett_calls if not c.logged_pre_lock]
    g08_ok = len(unlogged_calls) == 0
    results.append(
        GateCheckResult(
            gate_id="GATE_08",
            name="Garrett's Calls Registry",
            passed=g08_ok,
            severity="PASS" if g08_ok else "HARD_FAIL",
            reason=(
                f"{len(pre_lock_calls)} pre-lock calls logged for post-slate grading."
                if g08_ok
                else f"Retroactive unlogged calls detected: {unlogged_calls}"
            ),
            metrics={"pre_lock_calls": len(pre_lock_calls), "unlogged": unlogged_calls},
        )
    )

    # GATE 09: 10,000+ Correlated Simulations Gate
    g09_ok = (
        ctx.sims_run >= 10_000
        and ctx.lineup_sim_top_decile_ceiling >= ctx.field_top_decile_threshold
        and ctx.lineup_sim_roi > 0.0
    )
    results.append(
        GateCheckResult(
            gate_id="GATE_09",
            name="10,000+ Correlated Simulations",
            passed=g09_ok,
            severity="PASS" if g09_ok else "HARD_FAIL",
            reason=(
                f"{ctx.sims_run:,} correlated slates passed (p90={ctx.lineup_sim_top_decile_ceiling:.1f} >= {ctx.field_top_decile_threshold:.1f}, sim ROI={ctx.lineup_sim_roi:+.2%})."
                if g09_ok
                else f"Sim gate failed: sims={ctx.sims_run} (need >=10000), p90={ctx.lineup_sim_top_decile_ceiling:.1f} vs {ctx.field_top_decile_threshold:.1f}, ROI={ctx.lineup_sim_roi:+.2%}"
            ),
            metrics={
                "sims_run": ctx.sims_run,
                "lineup_sim_top_decile_ceiling": ctx.lineup_sim_top_decile_ceiling,
                "field_top_decile_threshold": ctx.field_top_decile_threshold,
                "lineup_sim_roi": ctx.lineup_sim_roi,
            },
        )
    )

    failed = [r.gate_id for r in results if not r.passed]
    passed_count = len(results) - len(failed)
    return DFS10GateAuditReport(
        slate_id=ctx.slate_id,
        gates_passed=passed_count,
        gates_total=len(results),
        ship_approved=(len(failed) == 0),
        salary_spent=salary_spent,
        salary_remaining=salary_remaining,
        failed_gates=failed,
        gate_results=results,
        rushing_value_qbs=rushing_qbs[:8],
        garbage_time_adjusted_total_proj=round(adj_proj_total, 2),
    )


def audit_85pct_ownership_and_stack_correlation(
    lineup: Sequence[DFSPlayerInput],
    leverage_cutoff_pct: float = 8.0,
) -> Dict[str, Any]:
    """
    Week 4 DFS Playbook empirical winner-shape audit:
      - Historical Milly Maker winners averaged ~85.1% cumulative ownership
        (target band 65%-115% with 2-3 sub-8% leverage pieces).
      - Flags weak QB-RB pseudo-stacks (correlation ~+0.07) vs true QB-WR-TE triples.
      - Never forces an unnecessary opponent bring-back (9/11 winners used none).
    """
    cum_own = sum(max(0.0, p.proj_ownership_pct) for p in lineup)
    leverage_pieces = [p.name for p in lineup if p.proj_ownership_pct < leverage_cutoff_pct]
    qbs = [p for p in lineup if p.position.upper() == "QB"]
    qb_team = qbs[0].team.upper() if qbs else ""
    same_team_wr = [p.name for p in lineup if p.team.upper() == qb_team and p.position.upper() == "WR"]
    same_team_te = [p.name for p in lineup if p.team.upper() == qb_team and p.position.upper() == "TE"]
    same_team_rb = [p.name for p in lineup if p.team.upper() == qb_team and p.position.upper() == "RB"]

    stack_shape = "NAKED_QB"
    if same_team_wr and same_team_te:
        stack_shape = "QB_WR_TE_TRIPLE_HIGH_CORR"
    elif len(same_team_wr) >= 2:
        stack_shape = "QB_DOUBLE_WR_STACK"
    elif same_team_wr or same_team_te:
        stack_shape = "QB_SINGLE_PASS_CATCHER"

    return {
        "cumulative_ownership_pct": round(cum_own, 1),
        "in_85pct_winner_band": 65.0 <= cum_own <= 115.0,
        "leverage_piece_count": len(leverage_pieces),
        "leverage_pieces": leverage_pieces,
        "stack_shape": stack_shape,
        "qb_rb_low_corr_warning": bool(same_team_rb and not (same_team_wr or same_team_te)),
    }

