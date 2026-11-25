#!/usr/bin/env python3
"""Compatibility entry point forwarding V45 5-gate verification to Sovereign V50 verifier."""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_STAGE = Path(__file__).resolve().parents[2]
if str(REPO_STAGE) not in sys.path:
    sys.path.insert(0, str(REPO_STAGE))

from scripts.ops.gse_v50_5gate_continuous_verifier import (  # noqa: F401
    CANONICAL_9_STAGE_DAG,
    hln_2011_signed_mcs_t_max,
    masked_log_sinkhorn,
    run_all_5_gates,
)

if __name__ == "__main__":
    print(json.dumps(run_all_5_gates(), indent=2, ensure_ascii=True))
