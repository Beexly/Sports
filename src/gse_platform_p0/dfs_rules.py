"""Declarative DFS roster construction rule DSL and deterministic validator (Phase P1)."""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

ALLOWED_DFS_RULE_TYPES: frozenset[str] = frozenset(
    {
        "qb-stack",
        "game-stack",
        "bring-back",
        "avoid-defense-vs-qb",
        "max-exposure",
        "min-exposure",
        "captain-sync",
    }
)


def _require_non_empty_text(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value.strip()


def _sanitize_param_value(val: Any, path: str) -> Any:
    if val is None or isinstance(val, (bool, str, int)):
        return val
    if isinstance(val, float):
        if not math.isfinite(val):
            raise ValueError(f"{path} must be finite (got {val!r})")
        return val
    if isinstance(val, (list, tuple)):
        return tuple(_sanitize_param_value(item, f"{path}[]") for item in val)
    if isinstance(val, (set, frozenset)):
        items = [_sanitize_param_value(item, f"{path}[]") for item in val]
        return tuple(sorted(items, key=repr))
    if isinstance(val, Mapping):
        clean_map: dict[str, Any] = {}
        for k in sorted(val):
            key = _require_non_empty_text(str(k), f"{path}.key")
            clean_map[key] = _sanitize_param_value(val[k], f"{path}.{key}")
        return MappingProxyType(clean_map)
    raise ValueError(f"Unsupported param value type at {path}: {type(val).__name__}")


def _to_json_ready(val: Any) -> Any:
    if isinstance(val, Mapping):
        return {k: _to_json_ready(v) for k, v in sorted(val.items())}
    if isinstance(val, tuple):
        return [_to_json_ready(item) for item in val]
    return val


@dataclass(frozen=True)
class DfsRuleSpec:
    """Validated DFS constraint specification with immutable parameters."""

    rule_type: str
    params: Mapping[str, Any]

    def __post_init__(self) -> None:
        """Validate rule type and deep-freeze parameters."""
        rt = _require_non_empty_text(self.rule_type, "rule_type")
        if rt not in ALLOWED_DFS_RULE_TYPES:
            raise ValueError(f"Unsupported rule_type: {rt!r}")
        if not isinstance(self.params, Mapping):
            raise ValueError("params must be a mapping")
        frozen = _sanitize_param_value(self.params, f"params[{rt}]")
        object.__setattr__(self, "rule_type", rt)
        object.__setattr__(self, "params", frozen)


@dataclass(frozen=True)
class RosterPlayer:
    """Validated DFS lineup slot entry."""

    player_id: str
    name: str
    position: str
    team: str
    opponent: str
    game_id: str
    salary: int
    projection: float
    is_captain: bool = False

    def __post_init__(self) -> None:
        """Validate player identity, salary, and non-negative projection."""
        object.__setattr__(self, "player_id", _require_non_empty_text(self.player_id, "player_id"))
        object.__setattr__(self, "name", _require_non_empty_text(self.name, "name"))
        object.__setattr__(
            self, "position", _require_non_empty_text(self.position, "position").upper()
        )
        object.__setattr__(self, "team", _require_non_empty_text(self.team, "team").upper())
        object.__setattr__(
            self, "opponent", _require_non_empty_text(self.opponent, "opponent").upper()
        )
        object.__setattr__(self, "game_id", _require_non_empty_text(self.game_id, "game_id"))
        if isinstance(self.salary, bool) or not isinstance(self.salary, int) or self.salary <= 0:
            raise ValueError(f"salary must be a positive int (got {self.salary!r})")
        if isinstance(self.projection, bool):
            raise ValueError("projection must be numeric, not bool")
        proj = float(self.projection)
        if not math.isfinite(proj) or proj < 0.0:
            raise ValueError(f"projection must be finite and >= 0 (got {self.projection!r})")
        if not isinstance(self.is_captain, bool):
            raise ValueError("is_captain must be bool")
        object.__setattr__(self, "projection", proj)


@dataclass(frozen=True)
class LineupValidationResult:
    """Outcome of validating a roster against salary, slot count, and constraint rules."""

    is_valid: bool
    total_salary: int
    total_projection: float
    violations: tuple[str, ...]
    rules_hash: str


def canonical_rule_params_hash(rules: Sequence[DfsRuleSpec]) -> str:
    """Compute deterministic SHA-256 hex digest over rule order and parameters."""
    payload = [
        {"rule_type": rule.rule_type, "params": _to_json_ready(rule.params)}
        for rule in rules
    ]
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _parse_ratio_bound(raw: Any, name: str) -> float:
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError(f"{name} must be numeric, not {type(raw).__name__}")
    val = float(raw)
    if not math.isfinite(val) or val < 0.0 or val > 1.0:
        raise ValueError(f"{name} must lie in [0.0, 1.0] (got {raw!r})")
    return val


def _require_positive_int_param(params: Mapping[str, Any], key: str, default: int) -> int:
    raw = params.get(key, default)
    if isinstance(raw, bool) or not isinstance(raw, int) or raw < 1:
        raise ValueError(f"rule param {key!r} must be an integer >= 1 (got {raw!r})")
    return raw


def _require_bool_param(params: Mapping[str, Any], key: str, default: bool) -> bool:
    raw = params.get(key, default)
    if not isinstance(raw, bool):
        raise ValueError(f"rule param {key!r} must be a bool (got {raw!r})")
    return raw


def _check_qb_stack(roster: Sequence[RosterPlayer], rule: DfsRuleSpec) -> list[str]:
    min_pc = _require_positive_int_param(rule.params, "min_receivers", 1)
    raw_positions = rule.params.get("positions", ("WR", "TE"))
    if isinstance(raw_positions, (str, bytes)) or not isinstance(
        raw_positions, (list, tuple, set, frozenset)
    ):
        raise ValueError("qb-stack positions must be a non-empty collection of position strings")
    allowed_pos = {str(pos).strip().upper() for pos in raw_positions if str(pos).strip()}
    if not allowed_pos:
        raise ValueError("qb-stack positions must contain at least one position")
    qbs = [p for p in roster if p.position == "QB"]
    if not qbs:
        return ["qb-stack requires at least one QB on the roster"]
    errs: list[str] = []
    for qb in qbs:
        paired = [
            p
            for p in roster
            if p.team == qb.team and p.position in allowed_pos and p.player_id != qb.player_id
        ]
        if len(paired) < min_pc:
            errs.append(
                f"qb-stack failed for {qb.name} ({qb.team}): "
                f"found {len(paired)} < {min_pc} receivers in {sorted(allowed_pos)}"
            )
    return errs


def _check_game_stack(roster: Sequence[RosterPlayer], rule: DfsRuleSpec) -> list[str]:
    min_players = _require_positive_int_param(rule.params, "min_players", 3)
    target_game = rule.params.get("game_id")
    counts = Counter(p.game_id for p in roster)
    if target_game is not None:
        gid = str(target_game).strip()
        if counts.get(gid, 0) < min_players:
            return [f"game-stack failed for game {gid}: {counts.get(gid, 0)} < {min_players}"]
        return []
    max_in_any = max(counts.values(), default=0)
    if max_in_any < min_players:
        return [f"game-stack requires >= {min_players} players from one game (best={max_in_any})"]
    return []


def _check_bring_back(roster: Sequence[RosterPlayer], rule: DfsRuleSpec) -> list[str]:
    min_opp = _require_positive_int_param(rule.params, "min_opponent_players", 1)
    qbs = [p for p in roster if p.position == "QB"]
    if not qbs:
        return ["bring-back requires at least one QB on the roster"]
    errs: list[str] = []
    skill_positions = {"QB", "RB", "WR", "TE"}
    for qb in qbs:
        opp_players = [
            p
            for p in roster
            if p.game_id == qb.game_id
            and p.team == qb.opponent
            and p.position in skill_positions
        ]
        if len(opp_players) < min_opp:
            errs.append(
                f"bring-back failed for {qb.name} vs {qb.opponent}: "
                f"found {len(opp_players)} < {min_opp} opposing skill players"
            )
    return errs


def _check_avoid_defense_vs_qb(roster: Sequence[RosterPlayer], _rule: DfsRuleSpec) -> list[str]:
    qbs = [p for p in roster if p.position == "QB"]
    defs = [p for p in roster if p.position in {"DST", "DEF"}]
    errs: list[str] = []
    for dst in defs:
        for qb in qbs:
            if dst.game_id == qb.game_id and (dst.team == qb.opponent or dst.opponent == qb.team):
                errs.append(
                    f"avoid-defense-vs-qb violated: {dst.team} DST plays against QB {qb.name}"
                )
    return errs


def _check_exposure(
    roster: Sequence[RosterPlayer],
    rule: DfsRuleSpec,
    exposure_map: Mapping[str, float],
) -> list[str]:
    is_max = rule.rule_type == "max-exposure"
    key = "max_pct" if is_max else "min_pct"
    bound = _parse_ratio_bound(rule.params.get(key, 1.0 if is_max else 0.0), key)
    target_pid = rule.params.get("player_id")
    pids = (
        [str(target_pid).strip()]
        if target_pid is not None
        else [p.player_id for p in roster]
    )

    errs: list[str] = []
    for pid in pids:
        exp_raw = exposure_map.get(pid, 0.0)
        exp = _parse_ratio_bound(exp_raw, f"exposure_map[{pid}]")
        if is_max and exp > bound:
            errs.append(f"max-exposure exceeded for {pid}: {exp:.4f} > {bound:.4f}")
        if not is_max and exp < bound:
            errs.append(f"min-exposure shortfall for {pid}: {exp:.4f} < {bound:.4f}")
    return errs


def _check_captain_sync(roster: Sequence[RosterPlayer], rule: DfsRuleSpec) -> list[str]:
    require_one = _require_bool_param(rule.params, "exact_one_captain", True)
    require_teammate = _require_bool_param(rule.params, "require_teammate_pass_catcher", True)
    require_qb_pair = _require_bool_param(rule.params, "require_qb_pair", True)

    captains = [p for p in roster if p.is_captain]
    if require_one and len(captains) != 1:
        return [f"captain-sync requires exactly 1 captain (found {len(captains)})"]
    if not captains:
        return []

    errs: list[str] = []
    for cap in captains:
        if cap.position == "QB" and require_teammate:
            mates = [
                p
                for p in roster
                if not p.is_captain and p.team == cap.team and p.position in {"WR", "TE"}
            ]
            if not mates:
                errs.append(f"captain-sync failed: QB captain {cap.name} needs a WR/TE teammate")
        elif cap.position in {"WR", "TE"} and require_qb_pair:
            has_qb = any(
                not p.is_captain and p.team == cap.team and p.position == "QB"
                for p in roster
            )
            if not has_qb:
                errs.append(f"captain-sync failed: {cap.position} captain {cap.name} needs same QB")
    return errs


def validate_lineup_rules(
    roster: Sequence[RosterPlayer],
    rules: Sequence[DfsRuleSpec],
    *,
    salary_cap: int = 50000,
    required_roster_size: int = 9,
    exposure_map: Mapping[str, float] | None = None,
) -> LineupValidationResult:
    """Validate a DFS roster against salary cap, slot count, uniqueness, and Rule DSL."""
    if isinstance(salary_cap, bool) or not isinstance(salary_cap, int) or salary_cap <= 0:
        raise ValueError("salary_cap must be positive integer")
    if (
        isinstance(required_roster_size, bool)
        or not isinstance(required_roster_size, int)
        or required_roster_size <= 0
    ):
        raise ValueError("required_roster_size must be positive integer")

    violations: list[str] = []
    seen_ids: set[str] = set()
    for p in roster:
        if p.player_id in seen_ids:
            violations.append(f"duplicate player_id on roster: {p.player_id}")
        seen_ids.add(p.player_id)

    if len(roster) != required_roster_size:
        violations.append(
            f"roster size {len(roster)} != required {required_roster_size}"
        )

    total_salary = sum(p.salary for p in roster)
    total_projection = round(sum(p.projection for p in roster), 4)
    if total_salary > salary_cap:
        violations.append(f"total salary {total_salary} exceeds cap {salary_cap}")

    clean_exposure: Mapping[str, float] = exposure_map if exposure_map is not None else {}

    for rule in rules:
        if rule.rule_type == "qb-stack":
            violations.extend(_check_qb_stack(roster, rule))
        elif rule.rule_type == "game-stack":
            violations.extend(_check_game_stack(roster, rule))
        elif rule.rule_type == "bring-back":
            violations.extend(_check_bring_back(roster, rule))
        elif rule.rule_type == "avoid-defense-vs-qb":
            violations.extend(_check_avoid_defense_vs_qb(roster, rule))
        elif rule.rule_type in {"max-exposure", "min-exposure"}:
            violations.extend(_check_exposure(roster, rule, clean_exposure))
        elif rule.rule_type == "captain-sync":
            violations.extend(_check_captain_sync(roster, rule))

    return LineupValidationResult(
        is_valid=(len(violations) == 0),
        total_salary=total_salary,
        total_projection=total_projection,
        violations=tuple(violations),
        rules_hash=canonical_rule_params_hash(rules),
    )
