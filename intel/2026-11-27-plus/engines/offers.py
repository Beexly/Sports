#!/usr/bin/env python3
"""offers — pull the actual promo terms out of captured pages and price them.

A welcome offer is arithmetic, not marketing: bonus size, minimum odds, rollover count and the book's hold decide
whether it is worth taking. This extracts the terms with the sentence as evidence and prices each one at the book's
measured hold, so a 100 % match with 10× rollover and a 5 % hold is visibly worse than a $200 free bet at evens.

  python3 offers.py --dir /opt/data/work/offers --out offers.csv --hold 0.05
"""
import argparse, csv, html, re, pathlib

PCT = re.compile(r"(\d{2,3})\s*%\s*(?:up to|match|deposit|bonus)", re.I)
UPTO = re.compile(r"up to \$?([\d,]+)", re.I)
AMT = re.compile(r"\$([\d,]+)")
ROLL = re.compile(r"(\d+)\s*x\s*(?:rollover|playthrough|wagering)", re.I)
ODDS = re.compile(r"min(?:imum)?\s*odds[^.]{0,40}?([+-]?\d{3,5})", re.I)
FREE = re.compile(r"free bet[^.]{0,60}?\$?([\d,]+)", re.I)
EXPIRE = re.compile(r"(?:expires?|ends?)\s*([A-Z][a-z]{2,8}\s+\d{1,2}|\d{1,2}/\d{1,2}/\d{2,4})", re.I)


def text(path):
    raw = pathlib.Path(path).read_text(errors="ignore")
    raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    t = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    return re.sub(r"\s+", " ", t)


def sentences(t):
    """split on sentence ends and on the separators these pages actually use between offer cards"""
    parts = re.split(r"(?<=[.!?])\s+|\s*[•|]\s*|\s{3,}", t)
    return [s.strip() for s in parts if s.strip()]


def scan(book, t):
    hits = []
    for s in sentences(t):
        if not re.search(r"\b(bonus|deposit|free bet|risk[- ]free|match|promo)\b", s, re.I):
            continue
        if len(s) < 20 or len(s) > 400:
            continue
        rec = {"book": book, "sentence": s[:300]}
        m = PCT.search(s); rec["pct"] = m.group(1) if m else ""
        m = UPTO.search(s); rec["up_to"] = m.group(1) if m else ""
        m = ROLL.search(s); rec["rollover"] = m.group(1) if m else ""
        m = ODDS.search(s); rec["min_odds"] = m.group(1) if m else ""
        m = FREE.search(s); rec["free_bet"] = m.group(1) if m else ""
        m = EXPIRE.search(s); rec["expires"] = m.group(1) if m else ""
        if any(rec[k] for k in ("pct", "up_to", "free_bet", "rollover")):
            hits.append(rec)
    return hits


def ev(bonus, rollover, hold, convert=0.7):
    """Promo EV: a bonus converts at `convert` (free play is not cash), and each rollover pass pays the hold."""
    if not bonus:
        return 0.0
    rolls = max(1, rollover or 1)
    return bonus * convert - bonus * rolls * hold


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=".")
    ap.add_argument("--out", default="offers.csv")
    ap.add_argument("--hold", type=float, default=0.05, help="sports hold")
    ap.add_argument("--casino-hold", type=float, default=0.045)
    a = ap.parse_args()
    rows = []
    for p in sorted(pathlib.Path(a.dir).glob("*.html")):
        rows += scan(p.stem, text(p))
    for r in rows:
        b = float((r["up_to"] or r["free_bet"] or "0").replace(",", "") or 0)
        roll = int(r["rollover"]) if r["rollover"] else 1
        h = a.casino_hold if re.search(r"casino", r["sentence"], re.I) else a.hold
        r["kind"] = "casino" if h == a.casino_hold else "sports"
        r["ev_per_100"] = round(ev(b, roll, h), 2) if b else ""
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["book"])
        w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} offers -> {a.out}")
    ranked = sorted([r for r in rows if r["ev_per_100"] != ""], key=lambda r: -r["ev_per_100"])
    for r in ranked[:8]:
        print(f"  {r['book']:10} ${r['up_to'] or r['free_bet']:>6} roll {r['rollover'] or '-':>3} "
              f"EV/100 {r['ev_per_100']:>7}  {r['sentence'][:70]}")


if __name__ == "__main__":
    main()
