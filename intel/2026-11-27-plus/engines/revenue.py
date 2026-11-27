#!/usr/bin/env python3
"""revenue — per-skin sports wagering revenue from the state that publishes it.

New Jersey files a monthly DGE-107 return per licence, and the "ONLINE SPORTSBOOK SKIN DETAIL" block names each
brand with its gross revenue. That is the only audited per-brand revenue in the set: handle, gross, promo
deduction, taxable, tax. This parses those blocks into revenue.csv.

  python3 revenue.py --year 2026 --months 1-10
"""
import argparse, csv, io, re, subprocess, urllib.request

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
BASE = "https://www.nj.gov/oag/ge/docs/Financials/SWRTaxReturns/{year}/{month}2026.pdf"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def pdf_text(url):
    r = subprocess.run(["curl", "-sL", "-A", UA, "-m", "60", url], capture_output=True)
    if not r.stdout or not r.stdout.startswith(b"%PDF"):
        return ""
    import pypdf
    return "\n".join((p.extract_text() or "") for p in pypdf.PdfReader(io.BytesIO(r.stdout)).pages)


MONTHLY = re.compile(r"Monthly\s+Online\s+Sportsbook\s+Gross\s+Revenue([^\n]*)")
YTD = re.compile(r"Year-to-Date\s+Online\s+Sportsbook\s+Gross\s+Revenue([^\n]*)")


def nums(chunk):
    """Money tokens on a row; '-' is a zero. Values carry a trailing $ from the PDF layout."""
    out = []
    for tok in chunk.split():
        t = tok.replace("$", "").replace(",", "").strip()
        if t in ("-", ""):
            out.append(0.0)
        else:
            try:
                out.append(float(t))
            except ValueError:
                pass
    return out


MULTI = {("BALLY", "BET"): "BALLY BET", ("CAESARS", "SPORTSBOOK"): "CAESARS SPORTSBOOK",
         ("HARD", "ROCK", "BET"): "HARD ROCK BET", ("BET", "MGM"): "BETMGM",
         ("DRAFTKINGS", "SPORTSBOOK"): "DRAFTKINGS", ("FANATICS", "SPORTSBOOK"): "FANATICS",
         ("SI", "SPORTSBOOK"): "SI SPORTSBOOK", ("ESPN", "BET"): "ESPN BET"}


def merge_names(names, target):
    """The PDF header has no delimiters, so compound brands arrive split; rejoin until counts match."""
    out = list(names)
    for key, joined in sorted(MULTI.items(), key=lambda kv: -len(kv[0])):
        while len(out) > 1:
            for i in range(len(out) - len(key) + 1):
                if tuple(out[i:i + len(key)]) == key:
                    out[i:i + len(key)] = [joined]
                    break
            else:
                break
    return out


def parse(text, month, year, url):
    rows = []
    for block in text.split("DETAIL BY SKIN")[1:]:
        lines = block.strip().split("\n")
        head = lines[0]
        nxt = lines[1] if len(lines) > 1 else ""
        cols = max(nxt.count("Gross Revenue") - 1, 1)
        raw = head.split(" Total")[0]
        skins = [w for w in raw.split() if w.isalpha()]
        skins = merge_names(skins, cols)
        if len(skins) != cols:
            continue
        m = MONTHLY.search(block)
        if not m:
            y = YTD.search(block)
            if not y:
                continue
            vals = nums(y.group(1))
            vals = vals[len(vals) // 2:]          # YTD row repeats current + prior YTD; keep the second half
        else:
            vals = nums(m.group(1))
        if not vals:
            continue
        vals = vals[: len(skins)]
        for skin, v in zip(skins, vals):
            rows.append({"state": "NJ", "month": f"{year}-{MONTHS.index(month) + 1:02d}",
                         "skin": skin.title(), "gross_revenue": v, "source_url": url})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", default="2026")
    ap.add_argument("--months", default="1-10")
    ap.add_argument("--out", default="revenue.csv")
    a = ap.parse_args()
    lo, _, hi = a.months.partition("-")
    lo, hi = int(lo), int(hi or lo)
    rows = []
    for i in range(lo, hi + 1):
        m = MONTHS[i - 1]
        url = BASE.format(year=a.year, month=m)
        text = pdf_text(url)
        got = parse(text, m, a.year, url)
        print(f"  {m}: {len(got)} skins, {len(text)} chars")
        rows += got
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["state", "month", "skin", "gross_revenue", "source_url"])
        w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} rows -> {a.out}")


if __name__ == "__main__":
    main()
