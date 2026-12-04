"""Deterministic Phase P3 MILP DFS lineup generator and DraftKings CSV exporter."""

from __future__ import annotations

import importlib
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np

from .dfs_rules import (
    DfsRuleSpec,
    RosterPlayer,
    canonical_rule_params_hash,
    validate_lineup_rules,
)

SlateMode = Literal["classic", "showdown"]


@dataclass(frozen=True)
class OptimizerConfig:
    """Configuration controlling lineup constraints, exposure caps, and determinism."""

    slate_mode: SlateMode = "classic"
    salary_cap: int = 50000
    max_global_exposure: float = 0.60
    min_unique_players: int = 1
    seed: int = 42
    projection_noise_std: float = 0.08

    def __post_init__(self) -> None:
        """Validate optimizer bounds and RNG configuration."""
        if self.slate_mode not in ("classic", "showdown"):
            raise ValueError(f"Unsupported slate_mode: {self.slate_mode!r}")
        if isinstance(self.salary_cap, bool) or self.salary_cap <= 0:
            raise ValueError("salary_cap must be positive integer")
        if (
            isinstance(self.max_global_exposure, bool)
            or not math.isfinite(self.max_global_exposure)
            or self.max_global_exposure <= 0.0
            or self.max_global_exposure > 1.0
        ):
            raise ValueError("max_global_exposure must lie in (0.0, 1.0]")
        if isinstance(self.min_unique_players, bool) or self.min_unique_players < 1:
            raise ValueError("min_unique_players must be >= 1")
        if (
            isinstance(self.projection_noise_std, bool)
            or not math.isfinite(self.projection_noise_std)
            or self.projection_noise_std < 0.0
        ):
            raise ValueError("projection_noise_std must be finite and >= 0")


@dataclass(frozen=True)
class GeneratedLineup:
    """Validated DFS lineup emitted by the deterministic MILP optimizer."""

    rank: int
    players: tuple[RosterPlayer, ...]
    total_salary: int
    total_projection: float
    rules_hash: str


def _underlying_key(player: RosterPlayer) -> tuple[str, str, str]:
    return (player.name.strip().lower(), player.team, player.position)


def _append_classic_constraints(
    pool: Sequence[RosterPlayer],
    rows: list[list[float]],
    lbs: list[float],
    ubs: list[float],
) -> None:
    n = len(pool)
    pos_groups = {
        "QB": (1.0, 1.0),
        "RB": (2.0, 3.0),
        "WR": (3.0, 4.0),
        "TE": (1.0, 2.0),
    }
    for pos, (lo, hi) in pos_groups.items():
        rows.append([1.0 if p.position == pos else 0.0 for p in pool])
        lbs.append(lo)
        ubs.append(hi)
    # Classic Flex slot requires exactly 7 RB+WR+TE combined and 1 DST.
    rows.append([1.0 if p.position in {"RB", "WR", "TE"} else 0.0 for p in pool])
    lbs.append(7.0)
    ubs.append(7.0)
    rows.append([1.0 if p.position in {"DST", "DEF"} else 0.0 for p in pool])
    lbs.append(1.0)
    ubs.append(1.0)
    # Defensive duplicate player_id check across pool rows.
    id_buckets: dict[str, list[int]] = {}
    for idx, p in enumerate(pool):
        id_buckets.setdefault(p.player_id, []).append(idx)
    for indices in id_buckets.values():
        if len(indices) > 1:
            row = [0.0] * n
            for idx in indices:
                row[idx] = 1.0
            rows.append(row)
            lbs.append(0.0)
            ubs.append(1.0)


def _append_showdown_constraints(
    pool: Sequence[RosterPlayer],
    rows: list[list[float]],
    lbs: list[float],
    ubs: list[float],
) -> None:
    n = len(pool)
    rows.append([1.0 if p.is_captain else 0.0 for p in pool])
    lbs.append(1.0)
    ubs.append(1.0)
    rows.append([0.0 if p.is_captain else 1.0 for p in pool])
    lbs.append(5.0)
    ubs.append(5.0)
    # Prevent selecting the same real player in both CPT and FLEX slots.
    by_person: dict[tuple[str, str, str], list[int]] = {}
    for idx, p in enumerate(pool):
        by_person.setdefault(_underlying_key(p), []).append(idx)
    for indices in by_person.values():
        if len(indices) > 1:
            row = [0.0] * n
            for idx in indices:
                row[idx] = 1.0
            rows.append(row)
            lbs.append(0.0)
            ubs.append(1.0)


def _append_rule_constraints(
    pool: Sequence[RosterPlayer],
    rules: Sequence[DfsRuleSpec],
    rows: list[list[float]],
    lbs: list[float],
    ubs: list[float],
) -> None:
    n = len(pool)
    for rule in rules:
        if rule.rule_type == "avoid-defense-vs-qb":
            qbs = [(i, p) for i, p in enumerate(pool) if p.position == "QB"]
            defs = [(i, p) for i, p in enumerate(pool) if p.position in {"DST", "DEF"}]
            for qi, qb in qbs:
                for di, dst in defs:
                    if dst.game_id == qb.game_id and (
                        dst.team == qb.opponent or dst.opponent == qb.team
                    ):
                        row = [0.0] * n
                        row[qi] = 1.0
                        row[di] = 1.0
                        rows.append(row)
                        lbs.append(0.0)
                        ubs.append(1.0)
        elif rule.rule_type == "game-stack" and rule.params.get("game_id") is not None:
            gid = str(rule.params["game_id"]).strip()
            min_p = float(rule.params.get("min_players", 3))
            rows.append([1.0 if p.game_id == gid else 0.0 for p in pool])
            lbs.append(min_p)
            ubs.append(float(n))
        elif rule.rule_type == "qb-stack":
            min_rec = float(rule.params.get("min_receivers", 1))
            allowed = {
                str(pos).strip().upper()
                for pos in rule.params.get("positions", ("WR", "TE"))
            }
            for qi, qb in enumerate(pool):
                if qb.position != "QB":
                    continue
                row = [0.0] * n
                row[qi] = -min_rec
                for ti, mate in enumerate(pool):
                    if (
                        ti != qi
                        and mate.team == qb.team
                        and mate.position in allowed
                        and _underlying_key(mate) != _underlying_key(qb)
                    ):
                        row[ti] = 1.0
                rows.append(row)
                lbs.append(0.0)
                ubs.append(float(n))
        elif rule.rule_type == "bring-back":
            min_opp = float(rule.params.get("min_opponent_players", 1))
            skill = {"QB", "RB", "WR", "TE"}
            for qi, qb in enumerate(pool):
                if qb.position != "QB":
                    continue
                row = [0.0] * n
                row[qi] = -min_opp
                for oi, opp in enumerate(pool):
                    if (
                        opp.game_id == qb.game_id
                        and opp.team == qb.opponent
                        and opp.position in skill
                    ):
                        row[oi] = 1.0
                rows.append(row)
                lbs.append(0.0)
                ubs.append(float(n))


def generate_dfs_lineups(
    pool: Sequence[RosterPlayer],
    rules: Sequence[DfsRuleSpec] = (),
    *,
    num_lineups: int = 150,
    config: OptimizerConfig | None = None,
) -> list[GeneratedLineup]:
    """Generate deterministic legal DFS lineups using scipy HiGHS MILP."""
    if config is None:
        config = OptimizerConfig()
    if isinstance(num_lineups, bool) or num_lineups < 1:
        raise ValueError("num_lineups must be >= 1")

    scipy_opt: Any = importlib.import_module("scipy.optimize")

    req_size = 9 if config.slate_mode == "classic" else 6
    if len(pool) < req_size:
        raise ValueError(f"pool size {len(pool)} < required {req_size}")

    n = len(pool)
    salaries = np.array([float(p.salary) for p in pool], dtype=np.float64)
    projs = np.array([p.projection for p in pool], dtype=np.float64)

    rows: list[list[float]] = [
        [1.0] * n,
        salaries.tolist(),
    ]
    lbs: list[float] = [float(req_size), 0.0]
    ubs: list[float] = [float(req_size), float(config.salary_cap)]

    if config.slate_mode == "classic":
        _append_classic_constraints(pool, rows, lbs, ubs)
    else:
        _append_showdown_constraints(pool, rows, lbs, ubs)
    _append_rule_constraints(pool, rules, rows, lbs, ubs)

    base_matrix = np.array(rows, dtype=np.float64)
    base_lb = np.array(lbs, dtype=np.float64)
    base_ub = np.array(ubs, dtype=np.float64)
    integrality = np.ones(n, dtype=np.float64)

    max_count = max(1, int(math.floor(config.max_global_exposure * num_lineups)))
    max_overlap = max(0, req_size - config.min_unique_players)

    rng = np.random.default_rng(config.seed)
    exp_counts = np.zeros(n, dtype=int)
    seen_sets: list[frozenset[int]] = []
    emitted: list[GeneratedLineup] = []
    rules_hash = canonical_rule_params_hash(rules)
    max_attempts = num_lineups * 4 + 25

    for _attempt in range(max_attempts):
        if len(emitted) >= num_lineups:
            break
        ub_vec = np.where(exp_counts < max_count, 1.0, 0.0)
        if np.sum(ub_vec) < req_size:
            break

        noise = rng.normal(0.0, config.projection_noise_std, n) if seen_sets else np.zeros(n)
        obj = -(projs * np.maximum(0.1, 1.0 + noise))

        constraints = scipy_opt.LinearConstraint(base_matrix, base_lb, base_ub)
        res = scipy_opt.milp(
            c=obj,
            integrality=integrality,
            bounds=scipy_opt.Bounds(np.zeros(n, dtype=np.float64), ub_vec),
            constraints=constraints,
        )
        if not res.success or res.x is None:
            break

        chosen_idx = frozenset(int(i) for i in np.flatnonzero(np.round(res.x)))
        if len(chosen_idx) != req_size:
            continue
        if any(len(chosen_idx & prev) > max_overlap for prev in seen_sets):
            continue

        roster = tuple(pool[i] for i in sorted(chosen_idx))
        exp_preview = {
            pool[i].player_id: float(exp_counts[i] + 1) / float(num_lineups)
            for i in chosen_idx
        }
        check = validate_lineup_rules(
            roster,
            rules,
            salary_cap=config.salary_cap,
            required_roster_size=req_size,
            exposure_map=exp_preview,
        )
        if not check.is_valid:
            continue

        seen_sets.append(chosen_idx)
        for i in chosen_idx:
            exp_counts[i] += 1

        emitted.append(
            GeneratedLineup(
                rank=len(emitted) + 1,
                players=roster,
                total_salary=check.total_salary,
                total_projection=check.total_projection,
                rules_hash=rules_hash,
            )
        )

    emitted.sort(key=lambda item: (-item.total_projection, item.total_salary, item.rank))
    return [
        GeneratedLineup(
            rank=idx + 1,
            players=item.players,
            total_salary=item.total_salary,
            total_projection=item.total_projection,
            rules_hash=item.rules_hash,
        )
        for idx, item in enumerate(emitted)
    ]


def _safe_csv_cell(raw: str) -> str:
    text = raw.strip()
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        text = "'" + text
    escaped = text.replace('"', '""')
    return f'"{escaped}"' if any(ch in escaped for ch in (",", '"', "\n", "\r")) else escaped


def _order_classic_slots(players: Sequence[RosterPlayer]) -> list[RosterPlayer]:
    qbs = sorted((p for p in players if p.position == "QB"), key=lambda p: -p.projection)
    rbs = sorted((p for p in players if p.position == "RB"), key=lambda p: -p.projection)
    wrs = sorted((p for p in players if p.position == "WR"), key=lambda p: -p.projection)
    tes = sorted((p for p in players if p.position == "TE"), key=lambda p: -p.projection)
    dsts = sorted(
        (p for p in players if p.position in {"DST", "DEF"}),
        key=lambda p: -p.projection,
    )
    if len(qbs) != 1 or len(rbs) < 2 or len(wrs) < 3 or len(tes) < 1 or len(dsts) != 1:
        raise ValueError("Lineup does not satisfy DraftKings Classic slot structure")

    ordered = [qbs[0], rbs[0], rbs[1], wrs[0], wrs[1], wrs[2], tes[0]]
    used = {p.player_id for p in ordered + dsts}
    flex_pool = [p for p in players if p.player_id not in used]
    if len(flex_pool) != 1:
        raise ValueError("Classic lineup must have exactly one FLEX slot candidate")
    return [*ordered, flex_pool[0], dsts[0]]


def _order_showdown_slots(players: Sequence[RosterPlayer]) -> list[RosterPlayer]:
    captains = [p for p in players if p.is_captain]
    flexes = sorted((p for p in players if not p.is_captain), key=lambda p: -p.projection)
    if len(captains) != 1 or len(flexes) != 5:
        raise ValueError("Lineup does not satisfy DraftKings Showdown 1 CPT + 5 FLEX structure")
    return [captains[0], *flexes]


def export_lineups_to_dk_csv(
    lineups: Sequence[GeneratedLineup],
    *,
    slate_mode: SlateMode = "classic",
) -> str:
    """Export generated lineups as LF-delimited DraftKings CSV text."""
    if slate_mode not in ("classic", "showdown"):
        raise ValueError(f"Unsupported slate_mode: {slate_mode!r}")

    header = (
        "QB,RB,RB,WR,WR,WR,TE,FLEX,DST"
        if slate_mode == "classic"
        else "CPT,FLEX,FLEX,FLEX,FLEX,FLEX"
    )
    lines = [header]
    for lineup in lineups:
        ordered = (
            _order_classic_slots(lineup.players)
            if slate_mode == "classic"
            else _order_showdown_slots(lineup.players)
        )
        row = ",".join(_safe_csv_cell(f"{p.name} ({p.player_id})") for p in ordered)
        lines.append(row)
    return "\n".join(lines) + "\n"
