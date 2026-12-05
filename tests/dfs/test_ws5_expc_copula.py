"""WS5 Python parity tests for Exp C 8x8 empirical residual copula artifact."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_expc_copula_8x8_spd_symmetry_and_zero_market_inputs() -> None:
    """Verify expC_copula_8x8_residuals.json is SPD, symmetric, unit-diagonal, and market-free."""
    p = REPO_ROOT / "data" / "engine" / "expC_copula_8x8_residuals.json"
    assert p.is_file()
    data = json.loads(p.read_text(encoding="utf-8"))

    assert data["zero_market_inputs"] is True
    assert data["slots"] == ["QB", "WR1", "WR2", "TE1", "RB1", "OppWR1", "DST", "OppDST"]
    assert data["n_team_games"] >= 3000

    mat = np.asarray(data["spd_8x8"], dtype=np.float64)
    assert mat.shape == (8, 8)
    assert np.all(np.isfinite(mat))
    assert np.allclose(mat, mat.T, atol=1e-9)
    assert np.allclose(np.diag(mat), np.ones(8), atol=1e-9)
    min_eig = float(np.min(np.linalg.eigvalsh(mat)))
    assert min_eig > 0.0
    assert math.isclose(min_eig, data["min_eigenvalue_after_spd"], abs_tol=1e-4)

    # Verified core 6 cells intact
    assert mat[0, 1] == 0.274
    assert mat[0, 2] == 0.236
    assert mat[0, 3] == 0.178
    assert mat[0, 4] == 0.054
    assert mat[0, 5] == 0.068
    assert mat[1, 2] == 0.02

    # Unmeasured DST/cross pairs populated strictly from empirical measurements (non-zero)
    measured = data["measured_empirical_pairs"]
    required = (
        "RB1_SameDST",
        "DST_OppQB",
        "DST_OppWR1",
        "DST_OppRB1",
        "TE1_WR1",
        "RB1_WR1",
        "WR1_SameDST",
    )
    for k in required:
        assert k in measured
        val = float(measured[k])
        assert math.isfinite(val)
        assert abs(val) > 0.01, f"Expected meaningful empirical measurement for {k}, got {val}"
