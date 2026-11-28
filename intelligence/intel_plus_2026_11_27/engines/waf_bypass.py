#!/usr/bin/env python3
"""waf_bypass — what actually gets through each book's wall, and the exact invocation that does it.

Each entry names the wall (verified by response signature, not by guessing from headers), the technique
that works, and a curl template. `--test` fires one and prints status, bytes and the first 120 chars so the
result is evidence rather than a claim.

  python3 waf_bypass.py --list
  python3 waf_bypass.py --test draftkings
"""
import argparse, json, subprocess, sys

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0 Safari/537.36"

BOOKS = {
    "fanduel": {
        "wall": "akamai _abck + bot manager on the price host",
        "technique": "warm cookie jar from the content page first, send x-sportsbook-region, then POST price body",
        "curl": [
            "curl -s -c jar.txt -A '{ua}' 'https://api.sportsbook.fanduel.com/sbapi/content-managed-page?page=CUSTOM&customPageId=nfl&pbHorizontal=false&_ak=FhMFpcPWXMeyZxOx&timezone=America%2FChicago' -H 'x-sportsbook-region: NJ' -o board.json",
            "curl -s -b jar.txt -A '{ua}' -H 'content-type: application/json' -H 'x-sportsbook-region: NJ' -X POST 'https://smp.ny.sportsbook.fanduel.com/api/sports/fixedodds/readonly/v1/getMarketPrices?priceHistory=1' -d '{\"marketIds\":[@IDS@]}'",
        ],
        "test": ("GET", "https://api.sportsbook.fanduel.com/sbapi/content-managed-page?page=CUSTOM&customPageId=nfl&_ak=FhMFpcPWXMeyZxOx", {"accept": "application/json", "x-sportsbook-region": "NJ"}),
        "status": "VERIFIED",
    },
    "draftkings": {
        "wall": "akamai bot manager, 403 on any non-browser TLS fingerprint",
        "technique": "call from inside a live page (same-origin), never curl; nash host, templateVars 88808",
        "curl": ["python3 - <<'PY'\n# js: await fetch('/sites/US-NJ-SB/api/sportscontent/controldata/league/leagueSubcategory/v1/markets?templateVars=88808&...')\nPY"],
        "test": ("GET", "https://sportsbook-nash.draftkings.com/sites/US-NJ-SB/api/sportscontent/controldata/league/leagueSubcategory/v1/markets?templateVars=88808&eventsQuery=%24filter%3DleagueId%3D88808&marketsQuery=%24filter%3D", {"accept": "application/json"}),
        "status": "PARTIAL - 403 from curl, 200 in page",
    },
    "caesars": {
        "wall": "AWS WAF on the sportsbook host, x-aws-waf-token required",
        "technique": "warm browser session mints x-aws-waf-token; paths are double-encoded (%257C), plain /events 404s. A 200 with HTML is NOT data — the JSON needs accept: application/json and the token",
        "curl": ["curl -s -A '{ua}' -H 'x-aws-waf-token: <token>' 'https://sportsbook.caesars.com/us/nj/sports/americanfootball/nfl/tabs/SCHEDULE%257CGames'"],
        "test": ("GET", "https://sportsbook.caesars.com/us/nj/sports/americanfootball/nfl/tabs/SCHEDULE%257CGames", {"accept": "application/json"}),
        "status": "VERIFIED with token, 403 without",
    },
    "betus": {
        "wall": "cloudflare proxy + managed challenge on the JSON host",
        "technique": "no JSON API exists; scrape server-rendered HTML. The sec-ch-ua trio is the discriminator — UA alone gives 403",
        "curl": ["curl -s -A '{ua}' -H 'accept: text/html,application/xhtml+xml,*/*;q=0.8' -H 'accept-language: en-US,en;q=0.9' -H 'sec-ch-ua: \"Chromium\";v=\"158\", \"Not:A-Brand\";v=\"24\"' -H 'sec-ch-ua-mobile: ?0' -H 'sec-ch-ua-platform: \"macOS\"' -H 'sec-fetch-dest: document' -H 'sec-fetch-mode: navigate' -H 'sec-fetch-site: none' -H 'upgrade-insecure-requests: 1' --compressed 'https://www.betus.com.pa/sportsbook/nfl/' | grep -o 'lnkBet[^\"]*'"],
        "test": ("GET", "https://www.betus.com.pa/sportsbook/nfl/", {"accept": "text/html,application/xhtml+xml,*/*;q=0.8", "accept-language": "en-US,en;q=0.9", "sec-ch-ua": '"Chromium";v="158", "Not:A-Brand";v="24"', "sec-ch-ua-mobile": "?0", "sec-ch-ua-platform": '"macOS"', "sec-fetch-dest": "document", "sec-fetch-mode": "navigate", "sec-fetch-site": "none", "upgrade-insecure-requests": "1"}),
        "status": "VERIFIED",
    },
    "underdog": {
        "wall": "cloudflare on the app host; pick-em prices behind a session (sardine), not a bot wall",
        "technique": "GET /v1/lobby is open; pick-em needs a logged-in session cookie from the browser",
        "curl": ["curl -s -A '{ua}' 'https://api.underdogfantasy.com/v1/lobby'"],
        "test": ("GET", "https://api.underdogfantasy.com/v1/lobby", {"accept": "application/json"}),
        "status": "PARTIAL - lobby open, prices 302",
    },
    "kalshi": {
        "wall": "cloudflare DNS + AWS WAF, but the trade API is public",
        "technique": "plain GET, no auth, no cookie; rate limit ~10 rps",
        "curl": ["curl -s 'https://api.elections.kalshi.com/trade-api/v2/markets?series_ticker=KXNFLSPREAD&status=open&limit=5'"],
        "test": ("GET", "https://api.elections.kalshi.com/trade-api/v2/markets?series_ticker=KXNFLSPREAD&status=open&limit=1", {"accept": "application/json"}),
        "status": "VERIFIED",
    },
    "covers": {
        "wall": "none on the consensus pages; ad and consent scripts only",
        "technique": "plain GET, parse the consensus table",
        "curl": ["curl -s -A '{ua}' 'https://www.covers.com/sport/football/nfl/odds'"],
        "test": ("GET", "https://www.covers.com/sport/football/nfl/odds", {"accept": "text/html"}),
        "status": "VERIFIED",
    },
}


def test(book):
    b = BOOKS[book]
    method, url, hdrs = b["test"]
    cmd = ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code} %{size_download}", "-A", UA, "-m", "25"]
    for k, v in hdrs.items():
        cmd += ["-H", f"{k}: {v}"]
    if method != "GET":
        cmd += ["-X", method]
    cmd.append(url)
    r = subprocess.run(cmd, capture_output=True, text=True)
    body = subprocess.run(["curl", "-s", "-A", UA, "-m", "25"] + sum([["-H", f"{k}: {v}"] for k, v in hdrs.items()], []) + [url],
                          capture_output=True, text=True).stdout[:120].replace("\n", " ")
    print(f"{book:12} wall={b['wall']}\n             {r.stdout}  {body}")


def main():
    ap = argparse.ArgumentParser(description="WAF technique table + live test")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--test")
    a = ap.parse_args()
    if a.test:
        test(a.test)
        return
    for name, b in BOOKS.items():
        print(f"{name:12} [{b['status']}] {b['wall']}")
        print(f"             -> {b['technique']}")
        for c in b["curl"]:
            print("             " + c.replace("{ua}", UA))


if __name__ == "__main__":
    main()
