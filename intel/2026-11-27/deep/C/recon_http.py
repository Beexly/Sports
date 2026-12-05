#!/usr/bin/env python3
"""Passive HTTP surface capture: headers, robots, security.txt, well-known, sitemap."""
import json, subprocess, time, os

TARGETS = {
 "betus.com.pa": ["https://www.betus.com.pa/", "https://betus.com.pa/"],
 "covers.com": ["https://www.covers.com/", "https://covers.com/"],
 "draftkings.com": ["https://sportsbook.draftkings.com/", "https://www.draftkings.com/"],
 "kalshi.com": ["https://kalshi.com/", "https://www.kalshi.com/"],
 "underdogsports.com": ["https://www.underdogsports.com/", "https://underdogsports.com/"],
 "caesars.com": ["https://sportsbook.caesars.com/", "https://www.caesars.com/"],
 "fanduel.com": ["https://sportsbook.fanduel.com/", "https://www.fanduel.com/"],
}
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
res = {}

def fetch(url, method="GET"):
    cmd = ["curl", "-sS", "-m", "25", "-L", "--max-redirs", "4", "--compressed",
           "-A", UA, "-D", "-", "-o", "/dev/null", "-w", "\n__META__ %{http_code} %{url_effective} %{remote_ip} %{ssl_verify_result}\n"]
    if method == "HEAD":
        cmd.insert(1, "-I")
    cmd.append(url)
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.stdout[-6000:] + ("\nERR:" + p.stderr[:300] if p.stderr else "")

def body(url, limit=2500):
    p = subprocess.run(["curl", "-sS", "-m", "25", "-L", "--max-redirs", "3", "--compressed",
                        "-A", UA, url], capture_output=True, text=True)
    return p.stdout[:limit] + ("\nERR:" + p.stderr[:200] if p.stderr else "")

def status(url):
    p = subprocess.run(["curl", "-sS", "-m", "20", "-o", "/dev/null", "-w", "%{http_code}",
                        "-A", UA, url], capture_output=True, text=True)
    return p.stdout.strip()

os.makedirs("http", exist_ok=True)
for apex, urls in TARGETS.items():
    res[apex] = {"headers": {}, "well_known": {}}
    for u in urls:
        res[apex]["headers"][u] = fetch(u)
        time.sleep(1)
    base = urls[0].rstrip("/")
    for path in ["/robots.txt", "/.well-known/security.txt", "/security.txt",
                 "/.well-known/ai-plugin.json", "/sitemap.xml", "/.well-known/assetlinks.json"]:
        res[apex]["well_known"][base + path] = {"status": status(base + path),
                                                "body": body(base + path)}
        time.sleep(1)
    print("done", apex, flush=True)

json.dump(res, open("http.json", "w"), indent=1)
