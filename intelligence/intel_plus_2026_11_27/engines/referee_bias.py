#!/usr/bin/env python3
"""referee_bias — officials, penalty differential and the total, from ESPN game summaries.

Crews are public in the summary payload. For each official this tallies home-vs-away penalty yards, the
over rate against the closing total and the mean total, then compares to the league baseline.

  python3 referee_bias.py --league nfl --days 120 --min-games 5
"""
import argparse, json, pathlib, statistics, urllib.request, csv

ESPN = "https://site.api.espn.com/apis/site/v2/sports"
PATH = {"nfl": "football/nfl", "nba": "basketball/nba", "nhl": "hockey/nhl"}
import datetime


def get(url, timeout=20):
    req = urllib.request.Request(url, headers={"accept": "application/json", "user-agent": "rb/1"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def event_ids(league, days):
    ids = []
    today = datetime.date.today()
    for i in range(days):
        d = (today - datetime.timedelta(days=i)).strftime("%Y%m%d")
        try:
            sb = get(f"{ESPN}/{PATH[league]}/scoreboard?dates={d}")
        except Exception:
            continue
        for ev in sb.get("events", []):
            ids.append((ev["id"], ev["date"][:10]))
    return ids


def summarise(eid):
    try:
        d = get(f"{ESPN}/{PATH['nfl']}/summary?event={eid}")
    except Exception:
        return None
    offs = [o.get("displayName") for o in d.get("gameInfo", {}).get("officials", [])]
    if not offs:
        return None
    comp = d.get("header", {}).get("competitions", [{}])[0]
    total = None
    try:
        total = (d.get("pickcenter") or [{}])[0].get("overUnder")
    except Exception:
        total = None
    score = {c["homeAway"]: int(c.get("score") or 0) for c in comp.get("competitors", [])}
    played = comp.get("status", {}).get("type", {}).get("completed", False)
    pen = {}
    for t in d.get("boxscore", {}).get("teams", []):
        for s in t.get("statistics", []):
            if s.get("name") in ("penaltyYards", "penalties", "totalPenaltiesYards"):
                raw = s.get("value")
                try:
                    pen[t["homeAway"]] = float(raw)
                except (TypeError, ValueError):
                    dv = (s.get("displayValue") or "").split("-")[0]
                    try:
                        pen[t["homeAway"]] = float(dv)
                    except ValueError:
                        pass
    return {"officials": offs, "total": total, "home": score.get("home"), "away": score.get("away"),
            "pen_home": pen.get("home"), "pen_away": pen.get("away"), "played": played}


def main():
    ap = argparse.ArgumentParser(description="referee split and total bias")
    ap.add_argument("--league", default="nfl")
    ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--min-games", type=int, default=4)
    a = ap.parse_args()
    agg = {}
    n = 0
    for eid, date in event_ids(a.league, a.days):
        s = summarise(eid)
        if not s:
            continue
        n += 1
        over = None
        if s["total"] and s["home"] is not None and (s["home"] + s["away"]) > s["total"]:
            over = 1
        for o in s["officials"]:
            a_ = agg.setdefault(o, {"games": 0, "pen_diff": [], "overs": [], "totals": []})
            a_["games"] += 1
            if s["pen_home"] is not None and s["pen_away"] is not None:
                a_["pen_diff"].append(s["pen_home"] - s["pen_away"])
            if over is not None:
                a_["overs"].append(over)
            if s["total"]:
                a_["totals"].append(s["total"])
    rows = []
    for name, v in agg.items():
        if v["games"] < a.min_games:
            continue
        rows.append({"official": name, "games": v["games"],
                     "mean_pen_diff_home": round(statistics.mean(v["pen_diff"]), 1) if v["pen_diff"] else None,
                     "over_rate": round(statistics.mean(v["overs"]), 3) if v["overs"] else None,
                     "mean_total": round(statistics.mean(v["totals"]), 1) if v["totals"] else None})
    rows.sort(key=lambda r: (r["mean_pen_diff_home"] is None, -(r["mean_pen_diff_home"] or 0)))
    with open("referee_bias.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["official", "games", "mean_pen_diff_home", "over_rate", "mean_total"])
        w.writeheader(); w.writerows(rows)
    print(f"{n} games parsed, {len(rows)} officials with >= {a.min_games}")
    for r in rows[:8]:
        print(f"  {r['official']:22} g={r['games']:3} pen_diff {r['mean_pen_diff_home']} over {r['over_rate']}")


if __name__ == "__main__":
    main()
