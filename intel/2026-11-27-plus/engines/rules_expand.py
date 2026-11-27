#!/usr/bin/env python3
"""rules_expand — pull extra house-rule rows from each book's terms and bonus pages.

The first corpus captured 24 rule categories. This walks each book's terms, bonus and withdrawal pages, pulls
the sentences containing the target keywords, and writes them with the page URL so every row stays citable.
Sentences are kept verbatim (whitespace collapsed); nothing is paraphrased.

  python3 rules_expand.py --per-book 8
"""
import argparse, csv, html, re, sqlite3, subprocess, sys

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
PAGES = {
    "FanDuel": ["https://www.fanduel.com/terms", "https://www.fanduel.com/help"],
    "DraftKings": ["https://sportsbook.draftkings.com/help", "https://support.draftkings.com/"],
    "Caesars": ["https://www.caesars.com/sportsbook-and-casino/help", "https://www.caesars.com/terms"],
    "BetUS": ["https://www.betus.com.pa/terms-and-conditions/", "https://www.betus.com.pa/banking/"],
    "Underdog": ["https://www.underdogsports.com/terms/", "https://support.underdogsports.com/"],
    "Kalshi": ["https://docs.kalshi.com/", "https://kalshi.com/rules"],
}
CATS = {
    "bonus": ["bonus", "promo", "promotional", "free play", "free bet"],
    "abuse": ["abuse", "multiple accounts", "arbitrage", "syndicate", "promo abuse"],
    "closure": ["close your account", "account closure", "dormant", "inactiv"],
    "id_docs": ["proof of identity", "photo id", "verification document", "source of funds"],
    "max_stake": ["maximum stake", "minimum stake", "stake limit"],
    "correction": ["corrected", "correction", "scored in error"],
}


def fetch(url):
    r = subprocess.run(["curl", "-sL", "--compressed", "-A", UA, "-m", "30", url], capture_output=True, text=True)
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", r.stdout, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", t)


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if 40 < len(s.strip()) < 300]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-book", type=int, default=8)
    ap.add_argument("--db", default="rules.db")
    a = ap.parse_args()
    db = sqlite3.connect(a.db)
    db.execute("""CREATE TABLE IF NOT EXISTS rule(book TEXT, rule TEXT, value TEXT, quote TEXT,
                  source_url TEXT, captured TEXT)""")
    added = 0
    for book, urls in PAGES.items():
        got = 0
        for url in urls:
            if got >= a.per_book:
                break
            try:
                text = fetch(url)
            except Exception:
                continue
            sents = sentences(text)
            for cat, keys in CATS.items():
                for s in sents:
                    low = s.lower()
                    if not any(k in low for k in keys):
                        continue
                    if db.execute("SELECT 1 FROM rule WHERE quote=? LIMIT 1", (s,)).fetchone():
                        continue
                    db.execute("INSERT INTO rule VALUES(?,?,?,?,?,datetime('now'))",
                               (book, f"{cat}_clause", "captured", s, url))
                    print(f"  {book:11} {cat:10} {s[:90]}")
                    added += 1
                    got += 1
                    break
                if got >= a.per_book:
                    break
        db.commit()
    print(f"added {added} rows, total {db.execute('SELECT COUNT(*) FROM rule').fetchone()[0]}")


if __name__ == "__main__":
    main()
