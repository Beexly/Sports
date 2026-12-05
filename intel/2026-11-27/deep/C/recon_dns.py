#!/usr/bin/env python3
"""Passive DNS recon via DoH (Cloudflare). No brute force: fixed small wordlist."""
import json, sys, time, urllib.parse, urllib.request

APEX = ["betus.com.pa", "covers.com", "draftkings.com", "kalshi.com",
        "underdogsports.com", "caesars.com", "fanduel.com"]
SUB = ["www", "sportsbook", "api", "cdn", "static", "assets", "img", "m",
       "login", "auth", "account", "app", "docs", "status", "mail", "vpn",
       "dev", "staging", "admin", "sso", "pay", "payments", "kyc", "geo",
       "ws", "socket", "sports", "data", "edge"]
TYPES_APEX = ["A", "AAAA", "NS", "MX", "TXT", "CAA"]
TYPES_SUB = ["A", "CNAME"]

def q(name, rrtype):
    url = "https://cloudflare-dns.com/dns-query?" + urllib.parse.urlencode(
        {"name": name, "type": rrtype})
    req = urllib.request.Request(url, headers={"accept": "application/dns-json",
                                               "user-agent": "recon/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            d = json.load(r)
    except Exception as e:
        return {"name": name, "type": rrtype, "error": str(e), "answers": []}
    ans = [{"data": a.get("data"), "ttl": a.get("TTL")}
           for a in d.get("Answer", []) if a.get("type") in (1, 2, 5, 15, 16, 28, 257)]
    return {"name": name, "type": rrtype, "status": d.get("Status"), "answers": ans}

out = {}
for apex in APEX:
    out[apex] = {"apex": [], "subs": {}}
    for t in TYPES_APEX:
        out[apex]["apex"].append(q(apex, t))
        time.sleep(0.12)
    for s in SUB:
        fqdn = f"{s}.{apex}"
        res = []
        for t in TYPES_SUB:
            res.append(q(fqdn, t))
            time.sleep(0.1)
        if any(r.get("answers") for r in res):
            out[apex]["subs"][fqdn] = res
    print("done", apex, "subs_resolved=", len(out[apex]["subs"]), flush=True)

json.dump(out, open("dns.json", "w"), indent=1)
