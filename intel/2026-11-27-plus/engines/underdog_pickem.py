#!/usr/bin/env python3
"""underdog_pickem — get live pick-em prices past the 302-to-login wall.

The wall is a session, not a bot check: `/v1/lobby` answers anonymously, every `/pick-em/*` call 302s to
`/login?next=…` until the request carries the app's own cookies. So the engine is a cookie replayer:

  python3 underdog_pickem.py --cookies cookies.txt          # exported from a logged-in browser
  python3 underdog_pickem.py --cookies cookies.txt --lobby  # slate + draft pools only

Cookie export is CDP `Network.getAllCookies` from app.underdogsports.com. Findings as of 2026-11-27: /v2/lobby
answers 200 with slates and draft pools; /pick-em/* answers 404 (not 302) with cookies alone, and the
sardine session endpoint answers 401 — pick-em prices need the app's sardine token, which is minted in-page
and must be captured from a live request, not replayed from cookies.
Sardine session cookies are short-lived; a 302 back to /login means re-export, not a code change.
"""
import argparse, json, pathlib, sys, urllib.error, urllib.request

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0 Safari/537.36"
API = "https://api.underdogfantasy.com"


def cookie_header(path):
    out = []
    for line in pathlib.Path(path).read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 7:
            out.append(f"{parts[5]}={parts[6]}")
        elif "=" in line:
            out.append(line.strip())
    return "; ".join(out)


def call(path, cookies, follow=True):
    req = urllib.request.Request(API + path, headers={
        "accept": "application/json", "user-agent": UA,
        "cookie": cookies, "origin": "https://app.underdogsports.com",
        "referer": "https://app.underdogsports.com/"})
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(req, timeout=25) as r:
            return r.status, r.geturl(), r.read()[:400]
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("location", ""), e.read()[:200]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def main():
    ap = argparse.ArgumentParser(description="Underdog pick-em via session cookies")
    ap.add_argument("--cookies", required=True)
    ap.add_argument("--lobby", action="store_true")
    ap.add_argument("--no-follow", action="store_true")
    a = ap.parse_args()
    ck = cookie_header(a.cookies)
    if not ck:
        sys.exit("empty cookie file")
    paths = ["/v2/lobby", "/v1/features", "/v1/user/anonymous", "/pick-em/slates", "/v1/sardine/session?product=fantasy"]
    for path in (["/v2/lobby"] if a.lobby else paths):
        code, url, body = call(path, ck, follow=not a.no_follow)
        walled = "/login" in (url or "")
        print(f"{path:26} {code} {'LOGIN-WALL' if walled else 'OK'} {len(body)}B")
        if not walled and body[:1] in (b"{", b"["):
            try:
                d = json.loads(body)
                if isinstance(d, dict):
                    print("   keys:", list(d)[:8])
            except Exception:
                pass


if __name__ == "__main__":
    main()
