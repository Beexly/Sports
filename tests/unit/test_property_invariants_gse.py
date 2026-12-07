from __future__ import annotations

import sys
from pathlib import Path
from hypothesis import given, settings, strategies as st

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.verification.salted_merkle import (  # noqa: E402
    build_public_salted_commitment,
    compute_merkle_root,
    compute_salted_leaf_hash,
    verify_salted_merkle_commitment,
)
from scripts.ops.skill_eval_scorecard import _wilson_ci_95  # noqa: E402


_HEX32 = st.text(alphabet="0123456789abcdef", min_size=32, max_size=64)
_NONEMPTY_TXT = st.text(
    alphabet=st.characters(min_codepoint=65, max_codepoint=90),
    min_size=2,
    max_size=12,
)


@given(
    n=st.integers(min_value=1, max_value=5000),
    wins_frac=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=120)
def test_wilson_ci_95_probability_and_monotonic_bounds(n: int, wins_frac: float):
    wins = min(n, max(0, int(round(wins_frac * n))))
    lo, hi = _wilson_ci_95(wins, n)
    assert 0.0 <= lo <= hi <= 1.0
    p_hat = wins / float(n)
    # 95% Wilson CI contains empirical p_hat up to 4-decimal rounding tolerance
    assert lo - 2e-4 <= p_hat <= hi + 2e-4
    if wins < n:
        lo2, hi2 = _wilson_ci_95(wins + 1, n)
        assert (lo2 + hi2) >= (lo + hi) - 2e-4


@given(
    salt_list=st.lists(_HEX32, min_size=1, max_size=8),
    lines=st.lists(st.floats(min_value=0.5, max_value=400.5, allow_nan=False, allow_infinity=False), min_size=1, max_size=8),
    markets=st.lists(_NONEMPTY_TXT, min_size=1, max_size=8),
)
@settings(max_examples=100)
def test_salted_merkle_determinism_and_tamper_invariants(
    salt_list: list[str], lines: list[float], markets: list[str]
):
    count = min(len(salt_list), len(lines), len(markets))
    plays = []
    salts = {}
    for i in range(count):
        pid = f"prop_pick_{i}"
        salts[pid] = salt_list[i]
        plays.append(
            {
                "pickId": pid,
                "gameId": f"2026_13_GAME_{i}",
                "market": markets[i],
                "selection": f"SIDE_{i}",
                "line": round(lines[i], 1),
                "american_odds": -110,
                "grade": "A",
                "kickoff_utc": "2026-12-08T01:15Z",
            }
        )

    c1 = build_public_salted_commitment(plays, salts, "2026-12-06T16:00:00Z", slate_key="prop_slate")
    c2 = build_public_salted_commitment(plays, salts, "2026-12-06T16:00:00Z", slate_key="prop_slate")
    assert c1["merkle_root"] == c2["merkle_root"]
    assert verify_salted_merkle_commitment(c1, plays, salts)["valid"] is True

    # Single-leaf tamper detection invariant
    tampered_plays = [dict(p) for p in plays]
    tampered_plays[0]["line"] = float(tampered_plays[0]["line"]) + 1.0
    verdict = verify_salted_merkle_commitment(c1, tampered_plays, salts)
    assert verdict["valid"] is False
    assert "MISMATCH" in verdict["reason"]

    # Leaf hashing commutativity check on single-root integrity
    assert compute_merkle_root([compute_salted_leaf_hash("x", salt_list[0], "a|b")]) == compute_merkle_root(
        [compute_salted_leaf_hash("x", salt_list[0], "a|b")]
    )
