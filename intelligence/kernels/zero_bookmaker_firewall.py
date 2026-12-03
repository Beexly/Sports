#!/usr/bin/env python3
"""
Shared stdlib-only Pre-Stage-5 Zero-Bookmaker Firewall (BK-547).

Extracted from sovereign_v61_true_coach_first_zero_book_sim_engine.py so
NBA/NFL Stage 0..4 modules can import the firewall directly without heavy
NumPy/SciPy dependencies or dynamic AST exec() loading.

Pure 7-bit ASCII ONLY.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping, Tuple

FORBIDDEN_PRE_STAGE5_BOOK_KEYS: Tuple[str, ...] = (
    "posted_home_spread",
    "posted_total",
    "open_home_spread",
    "open_total",
    "spread_line",
    "total_line",
    "market_line",
    "core_lines",
    "board_line",
    "dk_line",
    "prizepicks",
    "underdog",
    "american_odds",
    "over_american",
    "under_american",
    "devig",
    "vegas",
    "clv",
)


class BookmakerContaminationError(RuntimeError):
    """Raised if any sportsbook/market field enters Stages 0..4 Coach-First pipeline."""


def assert_zero_bookmaker_contamination_pre_stage5(payload: Any, path: str = "root") -> str:
    """
    BK-547: Recursively verifies that zero sportsbook spreads, totals, odds, or prop lines
    appear anywhere in the Coach-First input payload before Stage 5. Returns SHA-256 seal.
    """
    if isinstance(payload, Mapping):
        for k, v in payload.items():
            k_low = str(k).lower()
            for banned in FORBIDDEN_PRE_STAGE5_BOOK_KEYS:
                if banned in k_low:
                    raise BookmakerContaminationError(
                        f"COACH_FIRST_FIREWALL_VIOLATION at {path}.{k}: forbidden bookmaker key '{banned}'"
                    )
            assert_zero_bookmaker_contamination_pre_stage5(v, f"{path}.{k}")
    elif isinstance(payload, (list, tuple)):
        for idx, item in enumerate(payload):
            assert_zero_bookmaker_contamination_pre_stage5(item, f"{path}[{idx}]")
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(canon).hexdigest()
