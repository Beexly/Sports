"""Tests for the DFS intelligence layer: duplication, distribution shape, portfolio spread."""
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import dfs
import dfs_metrics as M


def pool():
    rows = []
    i = 0
    for pos in ("QB", "RB", "WR", "TE", "DST"):
        for _ in range(5):
            i += 1
            rows.append({"id": i, "name": f"P{i}", "pos": pos, "team": f"T{i % 4}",
                         "salary": 4000 + 500 * (i % 5), "proj": 10 + (i % 7)})
    return rows


def test_dup_risk_falls_with_more_players():
    r = pool()
    dfs.estimate_ownership(r)
    two = M.dup_risk(r[:2])
    eight = M.dup_risk(r[:8])
    assert eight < two


def test_simulation_has_spread():
    rng = random.Random(1)
    r = pool()
    dfs.estimate_ownership(r)
    sim = M.simulate(r[:6], 400, rng, {"T0": 1.0})
    assert len(set(round(x, 3) for x in sim)) > 100
    assert min(sim) < max(sim)


def test_portfolio_varies():
    rng = random.Random(2)
    r = pool()
    dfs.estimate_ownership(r)
    p = M.build_portfolio(r, ["QB", "RB", "WR"], 15000, 4, 200, "gpp", 8, 2, rng)
    assert len(p) >= 2
    sigs = {frozenset(x["id"] for x in e["players"]) for e in p}
    assert len(sigs) == len(p)


def test_ceiling_above_median():
    rng = random.Random(3)
    r = pool()
    dfs.estimate_ownership(r)
    sim = sorted(M.simulate(r[:5], 500, rng, {"T0": 1.0}))
    assert sim[int(0.99 * len(sim))] > sim[len(sim) // 2]


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok  ", name)
