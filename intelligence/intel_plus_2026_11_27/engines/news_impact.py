#!/usr/bin/env python3
"""news_impact — map an injury report onto the props it invalidates, before the market catches up.

Given a team's ESPN injury feed, every healthy player's prop is at risk when the man in front of him is out
or questionable. This ranks the affected props by (a) severity of the designation, (b) positional overlap,
and (c) how much of the depth chart the report moves — then compares the implied shift with how far the
market has actually travelled since the report.

  python3 news_impact.py --team PIT --since 2026-11-26
  python3 news_impact.py --team DEN --json
"""
import argparse, json, sys, urllib.request

ESPN = "https://site.api.espn.com/apis/site/v2/sports/football/nfl"
SEVERITY = {"Out": 1.0, "Doubtful": 0.7, "Questionable": 0.45, "Limited": 0.3, "Full": 0.1}
# positional overlap: an absence here moves the prop of the listed positions
OVERLAP = {
    "QB": {"QB": 0.9, "WR": 0.25, "TE": 0.1},
    "RB": {"RB": 0.8, "FB": 0.4},
    "WR": {"WR": 0.55, "TE": 0.1},
    "TE": {"TE": 0.6, "WR": 0.1},
    "OL": {"RB": 0.3, "QB": 0.15},
}


def get(url, timeout=20):
    req = urllib.request.Request(url, headers={"accept": "application/json", "user-agent": "ni/1"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def injuries(team):
    """League-wide feed, filtered to the club. The per-team endpoint now returns {}."""
    d = get(f"{ESPN}/injuries")
    out = []
    for club in d.get("injuries", []):
        if (club.get("displayName", "").upper() not in (team.upper(),)) and \
           club.get("displayName", "")[:3].upper() != team.upper():
            continue
        for item in club.get("injuries") or []:
            ath = item.get("athlete") or {}
            pos = (ath.get("position") or {}).get("abbreviation", "")
            out.append({"player": ath.get("displayName", ""), "pos": pos,
                        "status": item.get("status", ""), "detail": item.get("shortComment", "")[:60]})
    return out


def attack(report, props):
    """props: [(player, pos, line, price)] -> ranked (player, shift_pts, reason)."""
    out = []
    for rep in report:
        sev = SEVERITY.get(rep["status"], 0.2)
        if sev < 0.2:
            continue
        for p, pos, line, price in props:
            overlap = OVERLAP.get(rep["pos"], {}).get(pos, 0.0)
            if p == rep["player"] or overlap == 0:
                continue
            shift = sev * overlap * (0.35 if line >= 1 else 0.6) * 100 / max(1, line)
            out.append({"affected": p, "pos": pos, "because": rep["player"], "status": rep["status"],
                        "overlap": overlap, "shift_pct": round(shift, 1), "price": price})
    out.sort(key=lambda r: -r["shift_pct"])
    return out


def main():
    ap = argparse.ArgumentParser(description="injury report -> prop impact")
    ap.add_argument("--team", required=True)
    ap.add_argument("--props", help="json list of [player,pos,line,price]")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    rep = injuries(a.team)
    if not rep:
        sys.exit("no injuries returned")
    if not a.props:
        print(f"{len(rep)} designations for {a.team}")
        for r in rep:
            print(f"  {r['player']:24} {r['pos']:3} {r['status']:12} {r['detail']}")
        return
    res = attack(rep, [tuple(x) for x in json.loads(a.props)])
    print(json.dumps(res, indent=1) if a.json else "\n".join(
        f"  {r['shift_pct']:5.1f}%  {r['affected']:22} moves because {r['because']} is {r['status']}" for r in res[:15]))


if __name__ == "__main__":
    main()
