"""Shared runtime kill-switch, Neon sleep-window, and spend/turn governors for GSE ops scripts."""

from __future__ import annotations

from datetime import datetime, timezone
import os
import re
import time
from typing import Mapping, Optional

TRUTHY_KILL_VALUES = frozenset({"1", "true", "on", "yes"})
NEON_SLEEP_START_UTC_HM = 830
NEON_SLEEP_END_UTC_HM = 1230


class RuntimeKillSwitchTripped(RuntimeError):
    """Raised fail-closed when a global/workflow kill switch or runtime cap trips."""

    def __init__(self, reason: str, workflow_key: str) -> None:
        self.reason = reason
        self.workflow_key = workflow_key
        super().__init__(f"Runtime kill switch tripped for {workflow_key}: {reason}")


def normalize_workflow_key(workflow_name: str) -> str:
    """Normalize a workflow identifier into an uppercase env-var suffix."""
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", (workflow_name or "").strip()).strip("_").upper()
    return cleaned or "UNKNOWN"


def _is_truthy_env(value: Optional[str]) -> bool:
    if value is None:
        return False
    return value.strip().lower() in TRUTHY_KILL_VALUES


def is_neon_sleep_window_utc(now_utc: Optional[datetime] = None) -> bool:
    """Return True when UTC clock falls inside Neon sleep window (08:30-12:30 UTC)."""
    ref = now_utc or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    else:
        ref = ref.astimezone(timezone.utc)
    hm = ref.hour * 100 + ref.minute
    return NEON_SLEEP_START_UTC_HM <= hm < NEON_SLEEP_END_UTC_HM


def _tighten_float_cap(explicit: float, env_value: Optional[str]) -> float:
    cap = float(explicit)
    if env_value is not None and env_value.strip():
        parsed = float(env_value.strip())
        if parsed >= 0.0:
            cap = min(cap, parsed)
    return cap


def _tighten_int_cap(explicit: int, env_value: Optional[str]) -> int:
    cap = int(explicit)
    if env_value is not None and env_value.strip():
        parsed = int(env_value.strip())
        if parsed >= 0:
            cap = min(cap, parsed)
    return cap


class RuntimeGovernanceGuard:
    """Fail-closed runtime kill-switch, sleep-window, cost, turn, and timeout guard."""

    def __init__(
        self,
        workflow_name: str,
        max_cost_usd: float = 0.50,
        max_turns: int = 20,
        timeout_seconds: float = 480.0,
        enforce_sleep_window: bool = False,
        env: Optional[Mapping[str, str]] = None,
    ) -> None:
        self.workflow_name = workflow_name
        self.workflow_key = normalize_workflow_key(workflow_name)
        self._env = env if env is not None else os.environ
        self.max_cost_usd = _tighten_float_cap(max_cost_usd, self._env.get("GSE_MAX_COST_USD"))
        self.max_turns = _tighten_int_cap(max_turns, self._env.get("GSE_MAX_LOOP_TURNS"))
        self.timeout_seconds = float(timeout_seconds)
        self.enforce_sleep_window = bool(enforce_sleep_window)
        self.total_cost_usd = 0.0
        self.total_turns = 0
        self._started_monotonic = time.monotonic()

    def kill_reason(self) -> Optional[str]:
        """Return the blocking reason string if killed or blocked, else None."""
        if _is_truthy_env(self._env.get("GSE_GLOBAL_KILL_SWITCH")):
            return "GSE_GLOBAL_KILL_SWITCH"
        per_wf_var = f"GSE_KILL_{self.workflow_key}"
        if _is_truthy_env(self._env.get(per_wf_var)):
            return per_wf_var
        if self.enforce_sleep_window and is_neon_sleep_window_utc():
            return "NEON_SLEEP_WINDOW_0830_1230_UTC"
        elapsed = time.monotonic() - self._started_monotonic
        if elapsed > self.timeout_seconds:
            return f"TIMEOUT_EXCEEDED:{elapsed:.3f}s>{self.timeout_seconds:.3f}s"
        return None

    def is_killed(self) -> bool:
        """Return True if global kill, per-workflow kill, sleep gate, or timeout is active."""
        return self.kill_reason() is not None

    def assert_can_continue(self) -> None:
        """Raise RuntimeKillSwitchTripped fail-closed if execution may not proceed."""
        reason = self.kill_reason()
        if reason is not None:
            raise RuntimeKillSwitchTripped(reason, self.workflow_key)

    def record_turn(self, cost_usd: float = 0.0, turns: int = 1) -> None:
        """Record turn and spend usage, enforcing max_cost_usd, max_turns, and timeout."""
        self.assert_can_continue()
        step_cost = float(cost_usd)
        step_turns = int(turns)
        if step_cost < 0.0 or step_turns < 0:
            raise RuntimeKillSwitchTripped("NEGATIVE_COST_OR_TURNS", self.workflow_key)
        self.total_cost_usd += step_cost
        self.total_turns += step_turns
        if self.total_cost_usd > self.max_cost_usd + 1e-9:
            raise RuntimeKillSwitchTripped(
                f"MAX_COST_USD_EXCEEDED:{self.total_cost_usd:.6f}>{self.max_cost_usd:.6f}",
                self.workflow_key,
            )
        if self.total_turns > self.max_turns:
            raise RuntimeKillSwitchTripped(
                f"MAX_TURNS_EXCEEDED:{self.total_turns}>{self.max_turns}",
                self.workflow_key,
            )
        elapsed = time.monotonic() - self._started_monotonic
        if elapsed > self.timeout_seconds:
            raise RuntimeKillSwitchTripped(
                f"TIMEOUT_EXCEEDED:{elapsed:.3f}s>{self.timeout_seconds:.3f}s",
                self.workflow_key,
            )

    def summary(self) -> dict[str, object]:
        """Return a structured snapshot of current governance state."""
        reason = self.kill_reason()
        return {
            "workflow_name": self.workflow_name,
            "workflow_key": self.workflow_key,
            "total_cost_usd": round(self.total_cost_usd, 6),
            "max_cost_usd": self.max_cost_usd,
            "total_turns": self.total_turns,
            "max_turns": self.max_turns,
            "elapsed_seconds": round(time.monotonic() - self._started_monotonic, 3),
            "timeout_seconds": self.timeout_seconds,
            "killed": reason is not None,
            "kill_reason": reason,
        }
