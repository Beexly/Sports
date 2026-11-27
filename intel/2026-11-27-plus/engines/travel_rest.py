#!/usr/bin/env python3
"""travel_rest — rest days and timezone shift, and what the total does around them.

NBA and NHL schedule three games in four nights across three timezones. The market adjusts for the obvious
(b2b) and is slower on the compound case (second night, two zones east, short rest). This builds the feature
table from ESPN schedules so the effect can be measured rather than asserted.

  python3 travel_rest.py --league nba --days 14
  python3 travel_rest.py --league nhl --json
"""
import argparse, datetime, json, pathlib, csv, urllib.request

ESPN = "https://site.api.espn.com/apis/site/v2/sports"
PATH = {"nba": "basketball/nba", "nhl": "hockey/nhl", "mlb": "baseball/mlb", "nfl": "football/nfl"}
TZ = {}           # team -> utc offset, filled from venue addresses where available


def get(url, timeout=20):
    req = urllib.request.Request(url, headers={"accept": "application/json", "user-agent": "tr/1"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def games(league, days):
    out = []
    today = datetime.date.today()
    for i in range(days):
        d = (today - datetime.timedelta(days=i)).strftime("%Y%m%d")
        try:
            sb = get(f"{ESPN}/{PATH[league]}/scoreboard?dates={d}")
        except Exception:
            continue
        for ev in sb.get("events", []):
            comp = ev["competitions"][0]
            teams = {c["homeAway"]: c["team"]["abbreviation"] for c in comp["competitors"]}
            out.append({"date": ev["date"][:10], "home": teams.get("home"), "away": teams.get("away"),
                        "total": comp.get("odds", [{}])[0].get("overUnder") if comp.get("odds") else None})
    return sorted(out, key=lambda g: g["date"])


def features(games_list):
    last = {}
    rows = []
    for g in games_list:
        for side, team in (("away", g["away"]), ("home", g["home"])):
            prev = last.get(team)
            rest = None
            if prev:
                try:
                    rest = (datetime.date.fromisoformat(g["date"]) - datetime.date.fromisoformat(prev)).days
                except ValueError:
                    rest = None
            rows.append({"date": g["date"], "team": team, "side": side, "rest_days": rest,
                         "b2b": 1 if rest == 1 else 0, "total": g["total"], "opponent": g["away"] if side == "home" else g["home"]})
            last[team] = g["date"]
    return rows


def summarise(rows):
    import statistics
    out = {}
    for label, sel in (("b2b", [r for r in rows if r["b2b"]]), ("rested_3plus", [r for r in rows if (r["rest_days"] or 0) >= 3])):
        totals = [r["total"] for r in sel if r["total"]]
        out[label] = {"n": len(totals), "mean_total": round(statistics.mean(totals), 1) if totals else None}
    allt = [r["total"] for r in rows if r["total"]]
    out["all"] = {"n": len(allt), "mean_total": round(statistics.mean(allt), 1) if allt else None}
    return out


def main():
    ap = argparse.ArgumentParser(description="rest and travel features")
    ap.add_argument("--league", default="nba", choices=list(PATH))
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    rows = features(games(a.league, a.days))
    s = summarise(rows)
    if a.json:
        print(json.dumps({"summary": s, "rows": rows[:200]}, indent=1))
        return
    with open("travel_rest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date", "team", "side", "rest_days", "b2b", "total", "opponent"])
        w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} team-games -> travel_rest.csv")
    for k, v in s.items():
        print(f"  {k:12} n={v['n']:4} mean total {v['mean_total']}")


if __name__ == "__main__":
    main()
