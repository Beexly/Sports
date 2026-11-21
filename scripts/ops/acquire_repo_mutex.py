"""Fenced repo mutex lease manager (TTL=1800s, monotonic fence_token)."""

from __future__ import annotations

import json
import pathlib
import time
from dataclasses import asdict, dataclass


@dataclass
class MutexLease:
    repo_name: str
    holder_seat: str
    fence_token: int
    expires_at_epoch: float


def acquire_lease(
    state_file: pathlib.Path,
    repo_name: str,
    holder_seat: str,
    ttl_seconds: int = 1800,
    now_epoch: float | None = None,
) -> MutexLease:
    now = time.time() if now_epoch is None else now_epoch
    state: dict[str, dict] = {}
    if state_file.exists():
        state = json.loads(state_file.read_text(encoding="utf-8"))

    prev = state.get(repo_name)
    prev_token = int(prev["fence_token"]) if prev else 0
    if prev and float(prev["expires_at_epoch"]) > now and prev["holder_seat"] != holder_seat:
        raise RuntimeError(
            f"Repo {repo_name} locked by {prev['holder_seat']} until {prev['expires_at_epoch']}"
        )

    lease = MutexLease(
        repo_name=repo_name,
        holder_seat=holder_seat,
        fence_token=prev_token + 1,
        expires_at_epoch=now + ttl_seconds,
    )
    state[repo_name] = asdict(lease)
    state_file.parent.mkdir(parents=True, exist_ok=True)
    state_file.write_text(json.dumps(state, indent=2), encoding="utf-8")
    return lease
