#!/usr/bin/env python3
"""settlement_source_gameability — which multi-source markets can be argued either way?

A market that names one authoritative feed settles itself. A market naming two sources, one paywalled and one
open, can be argued into whichever favours a position. This scores each audited series on source count,
source health and whether the deciding text is human.

  python3 settlement_source_gameability.py --top 25
  python3 settlement_source_gameability.py --json
"""
import argparse, csv, json, pathlib

CSV = pathlib.Path(__file__).with_name("settlement_audit.csv")
HEALTH = {"OK": 1.0, "DEGRADED": 2.5, "PAYWALL": 3.0, "DEAD": 3.5, "NO_SOURCE": 2.0}


def score(row):
    n = int(row.get("n_sources") or 0)
    grade = row.get("grade") or "NO_SOURCE"
    s = 0.0
    s += 3.0 if n >= 3 else 2.0 if n == 2 else 0.5
    s += HEALTH.get(grade, 2.0)
    if "multi-source" in (row.get("gameable_flag") or ""):
        s += 2.0
    if "human-call" in (row.get("gameable_flag") or ""):
        s += 1.5
    if grade == "OK" and n == 1:
        s -= 1.0
    return round(s, 1)


def main():
    ap = argparse.ArgumentParser(description="settlement gameability scoring")
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not CSV.exists():
        raise SystemExit("run settlement_audit.py first")
    rows = [{**r, "score": score(r)} for r in csv.DictReader(open(CSV))]
    rows.sort(key=lambda r: -r["score"])
    if a.json:
        print(json.dumps(rows[:a.top], indent=1))
        return
    print(f"{len(rows)} series scored; top {a.top} most arguable:\n")
    print(f"{'score':>5} {'srcs':>4} {'grade':10} {'flag':12} series")
    for r in rows[:a.top]:
        print(f"{r['score']:>5} {r.get('n_sources',''):>4} {r.get('grade',''):10} "
              f"{(r.get('gameable_flag') or '-'):12} {r['series']}")
    least = rows[-5:]
    print("\nleast arguable (single healthy source):")
    for r in least:
        print(f"  {r['score']:>4} {r['series']}")


if __name__ == "__main__":
    main()
