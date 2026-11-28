#!/usr/bin/env python3
"""dfs — lineup optimiser and ownership/leverage model over DraftKings draftables.

Salary-cap optimisation under roster slots, with the two things that actually separate a cash lineup from a
tournament one kept explicit: **leverage** (projection per unit of ownership) and a per-team exposure cap.

  python3 dfs.py --draftables draftables.json --cap 50000 --slots QB,RB,RB,WR,WR,TE,FLEX,DST --mode gpp
  python3 dfs.py --draftables draftables.json --json

Point projection is taken from the draftable when the feed carries it; otherwise from `--proj file.json`
(`{playerDkId: points}`). Ownership is estimated from salary and projection — DK publishes true ownership only
after lock — so treat `lev` as a ranking signal, not a number.
"""
import argparse, json, math, pathlib, random, sys

# DK full-PPR-style scoring, per event. Confirm against the gameType payload before quoting.
SCORE = {"Passing Yard": 0.04, "Passing TD": 4, "Interception": -1, "Rushing Yard": 0.1, "Rushing TD": 6,
         "Reception": 1, "Receiving Yard": 0.1, "Receiving TD": 6, "Fumble Lost": -1, "2PT": 2,
         "Return TD": 6}
FLEX_OK = {"RB", "WR", "TE"}
SLOT_FILL = {"QB": {"QB"}, "RB": {"RB"}, "WR": {"WR"}, "TE": {"TE"}, "FLEX": FLEX_OK, "DST": {"DST"},
             "K": {"K"}, "WRRB": FLEX_OK.union({"WR", "RB"})}


def load(path):
    d = json.loads(pathlib.Path(path).read_text())
    rows = []
    for x in d.get("draftables", d if isinstance(d, list) else []):
        p = x.get("player") or {}
        rows.append({"id": x.get("playerDkId") or x.get("draftableId"), "name": f"{p.get('firstName','')} {p.get('lastName','')}".strip(),
                     "pos": p.get("position") or x.get("position"), "team": p.get("teamAbbreviation") or x.get("team"),
                     "salary": x.get("salary") or 0, "proj": x.get("projectedPoints") or x.get("fppg") or 0.0,
                     "slots": [x.get("rosterSlotId")] if x.get("rosterSlotId") else None})
    return rows


def apply_proj(rows, path):
    if not path:
        return rows
    ext = json.loads(pathlib.Path(path).read_text())
    for r in rows:
        if str(r["id"]) in ext:
            r["proj"] = float(ext[str(r["id"])])
    return rows


def eligible(r, slot):
    return r["pos"] in SLOT_FILL.get(slot, {slot})


def estimate_ownership(rows, exponent=3.0):
    """Ownership proxy: value per dollar, sharpened. Normalised to sum ~100 %."""
    w = {}
    for r in rows:
        v = (r["proj"] / max(3000, r["salary"])) ** exponent if r["salary"] else 0
        w[r["id"]] = v
    tot = sum(w.values()) or 1
    for r in rows:
        r["own"] = 100 * w[r["id"]] / tot
    # leverage on percentile ranks: points-ranked high against ownership-ranked low beats raw ratios,
    # which invert on salary-normalised weights (a better player at the same salary owns more, not less)
    order_p = sorted(rows, key=lambda x: x["proj"])
    order_o = sorted(rows, key=lambda x: x["own"])
    n = max(1, len(rows) - 1)
    for i, r in enumerate(order_p):
        r["pr"] = i / n
    for i, r in enumerate(order_o):
        r["or"] = i / n
    for r in rows:
        r["lev"] = round(r["pr"] / max(0.05, r["or"]), 2)


def build(rows, slots, cap, mode, max_per_team=8, iters=4000):
    pool = [r for r in rows if r["proj"] > 0 and r["salary"] > 0]
    if not pool:
        sys.exit("no usable players (need proj and salary)")
    random.seed(7)

    def score(r):
        return r["proj"] * (1 + ((r.get("lev") or 0) / 100 if mode == "gpp" else 0))

    min_slot_sal = {
        s: min((r["salary"] for r in pool if eligible(r, s)), default=0)
        for s in set(slots)
    }

    lineup, used, spend, teams = [], set(), 0, {}
    for idx, slot in enumerate(slots):
        rem_reserve = sum(min_slot_sal[s] for s in slots[idx + 1 :])
        cands = [r for r in pool if r["id"] not in used and eligible(r, slot)
                 and spend + r["salary"] + rem_reserve <= cap and teams.get(r["team"], 0) < max_per_team]
        if not cands:
            cands = [r for r in pool if r["id"] not in used and eligible(r, slot)
                     and spend + r["salary"] <= cap and teams.get(r["team"], 0) < max_per_team]
        if not cands:
            continue
        r = max(cands, key=lambda x: score(x) / max(1, x["salary"]))
        lineup.append((slot, r)); used.add(r["id"]); spend += r["salary"]
        teams[r["team"]] = teams.get(r["team"], 0) + 1

    # local search: swap any starter for a better score/salary player who fits
    for _ in range(iters):
        improved = False
        for i, (slot, cur) in enumerate(lineup):
            best, best_s = cur, score(cur) / max(1, cur["salary"])
            for r in pool:
                if r["id"] in used and r is not cur:
                    continue
                if not eligible(r, slot):
                    continue
                tcount = sum(1 for _, x in lineup if x["team"] == r["team"] and x is not cur)
                if r["team"] != cur["team"] and tcount >= max_per_team:
                    continue
                if spend - cur["salary"] + r["salary"] > cap:
                    continue
                s = score(r) / max(1, r["salary"])
                if s > best_s:
                    best, best_s = r, s
            if best is not cur:
                used.discard(cur["id"]); used.add(best["id"])
                spend += best["salary"] - cur["salary"]
                lineup[i] = (slot, best)
                improved = True
        if not improved:
            break
    return lineup, spend


def report(lineup, spend, cap):
    print(f"salary {spend:,}/{cap:,}  projected {sum(r['proj'] for _, r in lineup):.1f}  "
          f"est-own {sum(r['own'] for _, r in lineup):.1f}%  leverage {sum(r['lev'] for _, r in lineup) / max(1, len(lineup)):.2f}")
    for slot, r in lineup:
        print(f"  {slot:5} {r['pos']:3} {r['name'][:24]:24} {r['team'] or '':4} ${r['salary']:>6,} "
              f"proj {r['proj']:5.1f} own~{r['own']:4.1f}% lev {r['lev']:5.2f}")


def main():
    ap = argparse.ArgumentParser(description="DK DFS optimiser with leverage")
    ap.add_argument("--draftables", required=True)
    ap.add_argument("--cap", type=int, default=50000)
    ap.add_argument("--slots", default="QB,RB,RB,WR,WR,TE,FLEX,DST")
    ap.add_argument("--mode", choices=["gpp", "cash"], default="gpp")
    ap.add_argument("--proj")
    ap.add_argument("--max-per-team", type=int, default=8)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    rows = apply_proj(load(a.draftables), a.proj)
    estimate_ownership(rows)
    lineup, spend = build(rows, a.slots.split(","), a.cap, a.mode, a.max_per_team)
    if a.json:
        print(json.dumps([{ "slot": s, **{k: r[k] for k in ("name", "pos", "team", "salary", "proj", "own", "lev")}} for s, r in lineup], indent=1))
        return
    report(lineup, spend, a.cap)


if __name__ == "__main__":
    main()
