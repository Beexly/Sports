#!/usr/bin/env python3
"""underdog — live pick-em lines, unauthenticated, via the endpoint the app uses.

The web app 404s `/pick-em/*` and the docs say a session is required. The RN bundle is not chunk-split like the
web build, so its strings give the real routes: `/v1/over_under_lines` answers 200 with 11,929 lines and prices,
and `/v1/pickem_swipe_game_lines` + `/v1/pickem_search/ud_games` sit beside it. Only cookies are needed; the
sardine token (`ud_sardine_session_key`) is for the logged-in-only calls.

  python3 underdog.py --cookies ud_cookies.txt
  python3 underdog.py --cookies ud_cookies.txt --json
"""
import argparse, json, pathlib, sqlite3, sys, urllib.error, urllib.request

API = "https://api.underdogfantasy.com"
UA = "Underdog/1 CFNetwork/1494 Darwin/23.5.0"
DB = pathlib.Path(__file__).with_name("odds.db")


def cookie_header(path):
    out = []
    for line in pathlib.Path(path).read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        p = line.split("\t")
        out.append(f"{p[5]}={p[6]}" if len(p) >= 7 else line.strip())
    return "; ".join(out)


def get(path, cookies, timeout=30):
    req = urllib.request.Request(API + path, headers={
        "accept": "application/json", "user-agent": UA, "cookie": cookies,
        "origin": "https://app.underdogsports.com", "referer": "https://app.underdogsports.com/"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def rows(payload):
    players = {p["id"]: p for p in payload.get("players", [])}
    games = {g["id"]: g for g in payload.get("games", [])}
    app = {a["id"]: a for a in payload.get("appearances", [])}
    out = []
    for ln in payload.get("over_under_lines", []):
        opts = ln.get("options") or []
        prices = {}
        app_id = None
        for o in opts:
            if o.get("appearance_id"):
                app_id = o["appearance_id"]
            side = (o.get("choice") or "").lower()
            if side in ("over", "higher", "more"):
                prices["over"] = o.get("american_price")
            elif side in ("under", "lower", "fewer"):
                prices["under"] = o.get("american_price")
        a = app.get(app_id or ln.get("over_under_id")) or {}
        pl = players.get(a.get("player_id")) or {}
        g = games.get(a.get("match_id")) or {}
        out.append({"player": f"{pl.get('first_name','')} {pl.get('last_name','')}".strip() or a.get("player_id"),
                    "game": g.get("short_name") or a.get("match_id"), "line": ln.get("stat_value"),
                    "over": prices.get("over"), "under": prices.get("under"), "status": ln.get("status"),
                    "ou": ln.get("over_under_id")})
    return out


def schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS underdog_props(
        captured TEXT, player TEXT, game TEXT, line REAL, over_price TEXT, under_price TEXT, status TEXT)""")


def main():
    ap = argparse.ArgumentParser(description="Underdog pick-em lines")
    ap.add_argument("--cookies", required=True)
    ap.add_argument("--out", default=str(DB))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    ck = cookie_header(a.cookies)
    try:
        payload = get("/v1/over_under_lines", ck)
    except urllib.error.HTTPError as e:
        sys.exit(f"{e.code} on /v1/over_under_lines — re-export cookies from the app")
    pathlib.Path("underdog_raw.json").write_text(json.dumps(payload)[:8_000_000])
    r = rows(payload)
    if a.limit:
        r = r[: a.limit]
    if a.json:
        print(json.dumps(r[:20], indent=1))
        return
    db = sqlite3.connect(a.out)
    schema(db)
    for x in r:
        db.execute("INSERT INTO underdog_props VALUES(datetime('now'),?,?,?,?,?,?)",
                   (x["player"], x["game"], x["line"], x["over"], x["under"], x["status"]))
    db.commit()
    priced = sum(1 for x in r if x["over"] or x["under"])
    print(f"{len(r)} lines, {priced} priced -> {a.out}")


if __name__ == "__main__":
    main()
