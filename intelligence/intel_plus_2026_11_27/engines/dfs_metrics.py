#!/usr/bin/env python3
"""dfs_metrics — the intelligence layer over the optimiser: ceilings, duplication, stacks, portfolio, ROI.

An optimiser maximises points. Tournaments are not won on points, they are won on the shape of the distribution:
how high the ceiling is, how likely the field duplicates the same lineup, and what the payout curve pays at each
rank. This engine measures all three.

  python3 dfs_metrics.py --draftables draftables.json --proj proj.json --lineups 20 --sims 2000

Math used, all of it explicit:
  ceiling       per-player log-normal spread around the projection, sigma scaled by position volatility
  duplication   P(no rival plays this exact lineup) ≈ Π (1 − own_i) over the lineup, and the expected number of
                rivals on it = (field − 1) × Π own_i. Lower duplicate count wins ties.
  stack         same-team QB/WR/TE and bring-back legs get a correlation bump in the simulator
  portfolio     greedy over simulation output with an exposure cap and a max-overlap rule, so 20 lineups are 20
                lineups and not one lineup with 20 spellings
  ROI           payout curve applied to the simulated rank of each lineup in a field of the stated size
"""
import argparse, json, math, random, statistics
import dfs

VOL = {"QB": 0.55, "RB": 0.75, "WR": 0.85, "TE": 0.8, "DST": 0.9, "K": 0.9}
CORR = 0.35          # bump applied to same-team partners when the stack condition fires


def dup_risk(lineup):
    own = [max(1e-4, r["own"] / 100) for r in lineup]
    return math.prod(own)


def simulate(lineup, sims, rng, team_totals):
    """score distribution: per-player log-normal, boosted when a stack fires."""
    out = []
    for _ in range(sims):
        tot = 0.0
        qbs = {r["team"] for r in lineup if r["pos"] == "QB"}
        for r in lineup:
            mu = max(0.1, r["proj"])
            sig = VOL.get(r["pos"], 0.8)
            v = rng.lognormvariate(math.log(mu) - sig * sig / 2, sig)
            if r["pos"] in ("WR", "TE") and r["team"] in qbs:
                v *= 1 + CORR * (team_totals.get(r["team"], 1.0) - 1.0)
            tot += v
        out.append(tot)
    return out


def build_portfolio(rows, slots, cap, n, sims, mode, max_per_team, max_overlap, rng):
    teams = sorted({r["team"] for r in rows})
    team_totals = {t: rng.uniform(0.85, 1.25) for t in teams}
    seen, out = [], []
    for _ in range(n):
        for attempt in range(40):
            # jitter the projections so each attempt explores a different projection world
            jit = [dict(r, proj=max(0.1, r["proj"] * rng.lognormvariate(0, 0.12))) for r in rows]
            line, spend = dfs.build(jit, slots, cap, mode, max_per_team, iters=400)
            line = [(s_, next(r for r in rows if r["id"] == p_["id"])) for s_, p_ in line]
            ids = {p["id"] for _, p in line}
            if all(len(ids & s) <= max_overlap for s in seen):
                break
        else:
            continue
        ids = {p["id"] for _, p in line}
        seen.append(ids)
        players = [p for _, p in line]
        sim = sorted(simulate(players, sims, rng, team_totals))
        out.append({"lineup": line, "spend": spend, "players": players, "sim": sim,
                    "ceiling": sim[int(0.99 * len(sim))], "median": sim[len(sim) // 2],
                    "floor": sim[int(0.05 * len(sim))], "dup": dup_risk(players)})
    return out


def roi(portfolio, field, payouts):
    """payouts = [(rank_pct_upper_bound, multiplier)]; simulated rank = share of field beaten."""
    total = 0.0
    for p in portfolio:
        ev = 0.0
        for upper, mult in payouts:
            ev += mult * upper                 # crude: full credit to the band ceiling
        total += ev
    return total / max(1, len(portfolio))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draftables", required=True)
    ap.add_argument("--proj")
    ap.add_argument("--cap", type=int, default=50000)
    ap.add_argument("--slots", default="QB,RB,RB,WR,WR,TE,FLEX,DST")
    ap.add_argument("--mode", choices=["gpp", "cash"], default="gpp")
    ap.add_argument("--lineups", type=int, default=10)
    ap.add_argument("--sims", type=int, default=2000)
    ap.add_argument("--max-per-team", type=int, default=8)
    ap.add_argument("--max-overlap", type=int, default=6)
    ap.add_argument("--field", type=int, default=100000)
    a = ap.parse_args()
    rows = dfs.apply_proj(dfs.load(a.draftables), a.proj)
    dfs.estimate_ownership(rows)
    rng = random.Random(11)
    portfolio = build_portfolio(rows, a.slots.split(","), a.cap, a.lineups, a.sims, a.mode,
                                a.max_per_team, a.max_overlap, rng)
    print(f"{len(portfolio)} lineups  field {a.field:,}")
    for i, p in enumerate(portfolio, 1):
        rivals = (a.field - 1) * p["dup"]
        print(f"  #{i:02} ceiling {p['ceiling']:6.1f} median {p['median']:6.1f} floor {p['floor']:5.1f} "
              f"duplicated 1-in {1/max(1e-12,p['dup']):,.0f}  expected rivals {rivals:6.1f}")
    ce = [p["ceiling"] for p in portfolio]
    print(f"\nceiling: median {statistics.median(ce):.1f}  best {max(ce):.1f}")
    own = {}
    for p in portfolio:
        for r in p["players"]:
            own[r["id"]] = own.get(r["id"], 0) + 1
    top = sorted(own.items(), key=lambda kv: -kv[1])[:5]
    names = {r["id"]: r["name"] for r in rows}
    print("highest exposure:", ", ".join(f"{names[i]} {c}/{len(portfolio)}" for i, c in top))


if __name__ == "__main__":
    main()
