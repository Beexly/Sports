#!/usr/bin/env python3
"""betus — server-rendered HTML scraper for the one book with no JSON API.

BetUS is ASP.NET WebForms: every price is a `lnkBet*` post-back anchor and the number sits in the text
just before it. There is no JSON anywhere (`/api/v1/*` only serves menu and content), so this parses the
rendered table.

  python3 betus.py --sport nfl
  python3 betus.py --sport all --db odds.db
"""
import argparse, html, pathlib, re, sqlite3, subprocess, sys

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
HDRS = ["-H", "accept: text/html,application/xhtml+xml,*/*;q=0.8", "-H", "accept-language: en-US,en;q=0.9",
        "-H", 'sec-ch-ua: "Chromium";v="158", "Not:A-Brand";v="24"', "-H", "sec-ch-ua-mobile: ?0",
        "-H", 'sec-ch-ua-platform: "macOS"', "-H", "sec-fetch-dest: document", "-H", "sec-fetch-mode: navigate",
        "-H", "sec-fetch-site: none", "-H", "upgrade-insecure-requests: 1"]
SPORTS = ["nfl", "nba", "mlb", "nhl", "ncaaf", "ncaab", "soccer"]
DB = pathlib.Path(__file__).with_name("odds.db")
LINE = re.compile(r"(-?\d+(?:\.\d+)?)[\s|]+([+-]\d{3,5})")


def fetch(sport):
    r = subprocess.run(["curl", "-s", "--compressed", "-A", UA, *HDRS, "-m", "40",
                        f"https://www.betus.com.pa/sportsbook/{sport}/"], capture_output=True, text=True)
    return r.stdout


def textify(h):
    t = re.sub(r"<script.*?</script>", " ", h, flags=re.S)
    t = re.sub(r"<[^>]+>", "|", t)
    t = html.unescape(re.sub(r"[ \t\r\n]+", " ", re.sub(r"\|{2,}", "|", t)))
    return t


def parse(h, sport):
    """Yield (event, market, side, line, price).

    Spreads and moneylines print the number *before* the anchor; totals print it *after* ("O |41 | -110").
    Event comes from the nearest preceding "A at B" inside a wide window.
    """
    out = []
    for m in re.finditer(r"lnkBet(Visitor|Home)(Spread|MoneyLine)|lnkBet(Over|Under)(Total)?", h):
        kind = m.group(0).replace("lnkBet", "")
        is_total = "Over" in kind or "Under" in kind
        fwd = textify(h[m.end():m.end() + 400])
        back = textify(h[max(0, m.start() - 2200):m.start()])
        hit = LINE.search(fwd) if is_total else None
        if hit is None:
            found = list(LINE.finditer(back))
            hit = found[-1] if found else None
        if not hit:
            continue
        line, price = hit.group(1), hit.group(2)
        wide = betus_text = textify(h[max(0, m.start() - 3500):m.start()])
        names = re.findall(r"\|([A-Z][A-Za-z.'&() -]{2,24})\|", wide)
        names = [n.strip() for n in names if len(n.split()) <= 4 and not n.strip().isdigit() and n.strip() not in ("Added", "Live", "Bet")]
        event = f"{names[-2]} at {names[-1]}" if len(names) >= 2 and names[-1] != names[-2] else (names[-1] if names else "")
        if "MoneyLine" in kind:
            out.append((event, "ml", kind.replace("MoneyLine", ""), None, price))
        elif "Spread" in kind:
            out.append((event, "spread", kind.replace("Spread", ""), float(line), price))
        else:
            out.append((event, "total", "Over" if "Over" in kind else "Under", float(line), price))
    return out


def schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS odds(
        book TEXT, sport TEXT, event TEXT, market TEXT, side TEXT, line REAL, price TEXT, captured TEXT)""")
    db.commit()


def main():
    ap = argparse.ArgumentParser(description="BetUS HTML scraper")
    ap.add_argument("--sport", default="nfl")
    ap.add_argument("--db", default=str(DB))
    a = ap.parse_args()
    db = sqlite3.connect(a.db)
    schema(db)
    sports = SPORTS if a.sport == "all" else [a.sport]
    total = 0
    for sp in sports:
        html_text = fetch(sp)
        rows = parse(html_text, sp)
        for ev, mk, side, line, price in rows:
            db.execute("INSERT INTO odds VALUES('betus',?,?,?,?,?,?,datetime('now'))", (sp, ev, mk, side, line, price))
        db.commit()
        total += len(rows)
        print(f"  {sp}: {len(rows)} rows from {len(html_text)} bytes", flush=True)
    print(f"rows={total} db={a.db}")


if __name__ == "__main__":
    main()
