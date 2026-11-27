#!/usr/bin/env python3
"""seo_scan — crawl-visible signals per book, without a paid keyword API.

Ahrefs is connected but refuses on plan ("Insufficient plan"), so this measures what is free and factual:
robots.txt directives, sitemap presence and URL count, homepage internal vs external links, and whether the
title/meta description exist. Enough to rank crawl health; not enough to rank keyword value.

  python3 seo_scan.py
"""
import argparse, csv, re, subprocess

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
SITES = {
    "FanDuel": "fanduel.com", "DraftKings": "draftkings.com", "Caesars": "caesars.com",
    "BetUS": "betus.com.pa", "Underdog": "underdogsports.com", "Kalshi": "kalshi.com",
    "Covers": "covers.com", "GSE": "galaxysportsedge.com",
}


def get(url, timeout=25):
    r = subprocess.run(["curl", "-sL", "--compressed", "-A", UA, "-m", str(timeout), "-w", "\n%{http_code}", url],
                       capture_output=True, text=True)
    body, _, code = r.stdout.rpartition("\n")
    return code.strip(), body


def count_links(html, host):
    hrefs = re.findall(r'href="([^"]+)"', html)
    internal = sum(1 for h in hrefs if host in h or h.startswith("/"))
    return internal, len(hrefs) - internal


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="seo.csv")
    a = ap.parse_args()
    rows = []
    for book, host in SITES.items():
        code, robots = get(f"https://www.{host}/robots.txt")
        disallow = len(re.findall(r"(?im)^disallow:", robots)) if code == "200" else 0
        sm_code, sm = get(f"https://www.{host}/sitemap.xml")
        sm_urls = len(re.findall(r"<loc>", sm)) if sm_code == "200" else 0
        h_code, html = get(f"https://www.{host}/")
        internal, external = count_links(html, host) if h_code == "200" else (0, 0)
        title = bool(re.search(r"<title[^>]*>.+?</title>", html, re.S)) if h_code == "200" else False
        desc = 'name="description"' in html if h_code == "200" else False
        rows.append({"site": book, "host": host, "robots_code": code, "disallow_rules": disallow,
                     "sitemap_code": sm_code, "sitemap_urls": sm_urls, "home_code": h_code,
                     "internal_links": internal, "external_links": external,
                     "has_title": int(title), "has_meta_desc": int(desc)})
        print(f"  {book:11} robots {code}/{disallow} sitemap {sm_code}/{sm_urls} home {h_code} "
              f"links {internal}/{external}")
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} rows -> {a.out}")


if __name__ == "__main__":
    main()
