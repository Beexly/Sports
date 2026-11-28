#!/usr/bin/env python3
"""weather_impact — wind, rain and temperature against the posted total.

Outdoor venues only. Forecast comes from the NWS gridpoint API (no key), the total from the odds table. The
output pairs each game's forecast with the current number and the league-mean total, so an over/under tilt is
readable per game instead of asserted.

  python3 weather_impact.py --date 2026-11-29
"""
import argparse, json, pathlib, sqlite3, urllib.request

NWS = "https://api.weather.gov"
UA = "gse-intel (weather_impact)"
# outdoor NFL venues: stadium -> (lat, lon)
STADIUMS = {
    "Ford Field": (42.3400, -83.0456), "Highmark Stadium": (42.774, -78.787), "Acrisure Stadium": (40.4468, -80.0158),
    "FirstEnergy Stadium": (41.5061, -81.6995), "Paycor Stadium": (39.0954, -84.5160),
    "Lucas Oil Stadium": (39.7601, -86.1639), "Nissan Stadium": (36.1665, -86.7713),
    "EverBank Stadium": (30.3239, -81.6373), "Hard Rock Stadium": (25.9580, -80.2389),
    "Raymond James Stadium": (27.9759, -82.5033), "Bank of America Stadium": (35.2258, -80.8528),
    "Soldier Field": (41.8623, -87.6167), "Lambeau Field": (44.5013, -88.0622),
    "U.S. Bank Stadium": (44.9738, -93.2575), "Empower Field at Mile High": (39.7439, -105.0201),
    "Allegiant Stadium": (36.0908, -115.1832), "Lumen Field": (47.5952, -122.3316),
    "Levi's Stadium": (37.4033, -121.9694), "SoFi Stadium": (33.9535, -118.3392),
    "State Farm Stadium": (33.5276, -112.2626), "AT&T Stadium": (32.7473, -97.0945),
    "NRG Stadium": (29.6847, -95.4107), "Mercedes-Benz Stadium": (33.7554, -84.4010),
    "Gillette Stadium": (42.0909, -71.2643), "MetLife Stadium": (40.8135, -74.0745),
    "Lincoln Financial Field": (39.9008, -75.1675), "FedExField": (38.9077, -76.8645),
    "M&T Bank Stadium": (39.2780, -76.6227), "Arrowhead Stadium": (39.0489, -94.4839),
}
TEAM = {"bills":"Highmark Stadium","steelers":"Acrisure Stadium","browns":"FirstEnergy Stadium",
 "bengals":"Paycor Stadium","colts":"Lucas Oil Stadium","titans":"Nissan Stadium","jaguars":"EverBank Stadium",
 "dolphins":"Hard Rock Stadium","buccaneers":"Raymond James Stadium","panthers":"Bank of America Stadium",
 "bears":"Soldier Field","packers":"Lambeau Field","vikings":"U.S. Bank Stadium","broncos":"Empower Field at Mile High",
 "raiders":"Allegiant Stadium","seahawks":"Lumen Field","49ers":"Levi's Stadium","rams":"SoFi Stadium",
 "chargers":"SoFi Stadium","cardinals":"State Farm Stadium","cowboys":"AT&T Stadium","texans":"NRG Stadium",
 "falcons":"Mercedes-Benz Stadium","patriots":"Gillette Stadium","giants":"MetLife Stadium","jets":"MetLife Stadium",
 "eagles":"Lincoln Financial Field","commanders":"FedExField","ravens":"M&T Bank Stadium","chiefs":"Arrowhead Stadium","lions":"Ford Field"}

INDOOR = {"Lucas Oil Stadium", "U.S. Bank Stadium", "Allegiant Stadium", "SoFi Stadium", "AT&T Stadium",
          "NRG Stadium", "Mercedes-Benz Stadium", "State Farm Stadium", "Ford Field"}


def get(url, timeout=25):
    req = urllib.request.Request(url, headers={"accept": "application/geo+json", "user-agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def forecast(lat, lon):
    pts = get(f"{NWS}/points/{lat:.4f},{lon:.4f}")
    hourly = get(pts["properties"]["forecastHourly"])
    p = hourly["properties"]["periods"][0]
    wind = p.get("windSpeed", "0 mph").split()[0]
    return {"temp_f": p.get("temperature"), "wind_mph": float(wind), "precip_pct": (p.get("probabilityOfPrecipitation") or {}).get("value")}


def totals_on(db, date):
    out = {}
    for ev, tot in db.execute("""SELECT event, AVG(line) FROM splits
                                  WHERE market='total' AND date=? AND line > 0 GROUP BY event""", (date,)):
        out[ev] = round(tot, 1)
    return out


def main():
    ap = argparse.ArgumentParser(description="weather vs total")
    ap.add_argument("--date", default="2026-11-29")
    ap.add_argument("--db", default=str(pathlib.Path(__file__).with_name("odds.db")))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    db = sqlite3.connect(a.db)
    tot = totals_on(db, a.date)
    rows = []
    for ev, total in tot.items():
        home = ev.split(" at ")[-1]
        key = next((k for k in TEAM if k in home.lower()), None)
        hit = TEAM.get(key)
        if not hit:
            continue
        if hit in INDOOR:
            rows.append({"event": ev, "stadium": hit, "indoor": True, "total": total})
            continue
        lat, lon = STADIUMS[hit]
        try:
            f = forecast(lat, lon)
        except Exception as e:
            rows.append({"event": ev, "stadium": hit, "error": str(e)[:60], "total": total})
            continue
        adj = 0.0
        adj -= max(0, f["wind_mph"] - 10) * 0.35
        adj -= (f["precip_pct"] or 0) / 100 * 1.5
        adj += max(0, 45 - (f["temp_f"] or 60)) * 0.12
        rows.append({"event": ev, "stadium": hit, "total": total, **f, "model_adj": round(adj, 2)})
    if a.json:
        print(json.dumps(rows, indent=1))
        return
    print(f"{len(rows)} games with a forecast on {a.date}")
    for r in rows:
        if r.get("error"):
            print(f"  {r['event'][:36]:36} {r['stadium'][:22]:22} fcst error")
        elif r.get("indoor"):
            print(f"  {r['event'][:36]:36} {r['stadium'][:22]:22} indoor            total {r['total']}")
        else:
            print(f"  {r['event'][:36]:36} {r['stadium'][:22]:22} {r['temp_f']}F {r['wind_mph']}mph "
                  f"{r['precip_pct']}% adj {r['model_adj']:+.2f} total {r['total']}")


if __name__ == "__main__":
    main()
