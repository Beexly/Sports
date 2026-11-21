"""7-Day Zero-Yield Zombie Cron Reaper detector."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class CronYieldRecord:
    name: str
    age_days: float
    verified_artifacts_landed: int
    downstream_consumer_reads: int
    enabled: bool


def find_zombie_crons(records: Iterable[CronYieldRecord]) -> list[str]:
    reap: list[str] = []
    for r in records:
        if not r.enabled:
            continue
        if r.age_days >= 7.0 and (r.verified_artifacts_landed == 0 or r.downstream_consumer_reads == 0):
            reap.append(r.name)
    return sorted(reap)
