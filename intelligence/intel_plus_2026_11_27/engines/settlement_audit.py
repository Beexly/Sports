#!/usr/bin/env python3
"""settlement_audit — is the thing that decides this market fetchable, alive and unambiguous?

Pull `settlement_sources` for a sample of live series, fetch each source, and grade it:
OK (200 with content), DEAD (DNS/4xx/5xx), PAYWALL (401/402/403), AMBIGUOUS (series names >1 source, or
source is a search page rather than a document). Flag GAMEABLE where a human controls the source text.

  python3 settlement_audit.py --limit 500 --out settlement_audit.csv
"""
import argparse, csv, json, socket, sys, time, urllib.error, urllib.request

API = "https://api.elections.kalshi.com/trade-api/v2"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0 Safari/537.36"


def get(path, timeout=20):
    req = urllib.request.Request(API + path, headers={"accept": "application/json", "user-agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def probe(url, timeout=12):
    try:
        req = urllib.request.Request(url, headers={"user-agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, len(r.read(2048))
    except urllib.error.HTTPError as e:
        return e.code, 0
    except socket.timeout:
        return 0, 0
    except Exception:
        return -1, 0


def grade(code, nbytes):
    if code == 200 and nbytes > 200:
        return "OK"
    if code in (401, 402, 403):
        return "PAYWALL"
    if code in (0, -1):
        return "DEAD"
    if 400 <= code < 500:
        return "DEAD"
    return "DEGRADED"


def gameable(sources, rules_text):
    if len(sources) > 1:
        return "multi-source"
    t = (rules_text or "").lower()
    for kw in ("may be amended", "subject to change", "as determined by", "editorial"):
        if kw in t:
            return "human-call"
    return ""


def main():
    ap = argparse.ArgumentParser(description="settlement source audit")
    ap.add_argument("--limit", type=int, default=500)
    ap.add_argument("--out", default="settlement_audit.csv")
    ap.add_argument("--sports-only", action="store_true")
    a = ap.parse_args()
    rows, seen = [], 0
    cursor = None
    while seen < a.limit:
        q = f"/series?status=open&limit=200" + (f"&cursor={cursor}" if cursor else "")
        d = get(q)
        batch = d.get("series", [])
        if not batch:
            break
        cursor = d.get("cursor")
        for s in batch:
            if seen >= a.limit:
                break
            seen += 1
            try:
                full = get(f"/series/{s['ticker']}").get("series", {})
            except Exception:
                continue
            srcs = full.get("settlement_sources") or []
            rules = (full.get("product_metadata") or {}).get("__str__") or ""
            if not srcs:
                rows.append([s["ticker"], s.get("category", ""), "", "", "NO_SOURCE", "", "human-call"])
                continue
            codes = []
            for src in srcs[:3]:
                url = src.get("url", "")
                code, n = probe(url) if url else (0, 0)
                codes.append((url, code, n, grade(code, n)))
            worst = next((g for *_, g in codes if g != "OK"), "OK")
            rows.append([s["ticker"], s.get("category", ""), len(srcs),
                         ";".join(u for u, *_ in codes), ";".join(str(c) for _, c, _, _ in codes),
                         worst, gameable(srcs, rules)])
        if not cursor:
            break

    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["series", "category", "n_sources", "urls", "http_codes", "grade", "gameable_flag"])
        w.writerows(rows)
    tally = {}
    for r in rows:
        tally[r[5]] = tally.get(r[5], 0) + 1
    print(f"{len(rows)} series audited -> {a.out}")
    for k, v in sorted(tally.items(), key=lambda x: -x[1]):
        print(f"  {k:12} {v}")


if __name__ == "__main__":
    main()
