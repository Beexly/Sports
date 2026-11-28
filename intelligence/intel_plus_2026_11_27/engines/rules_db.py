#!/usr/bin/env python3
"""rules_db — load the house-rule corpus into SQLite and rank divergences.

Divergence is only interesting where books actually disagree, so the ranker scores each rule category by
how many pairs of books differ AND by how much money a customer has at stake (payout, cash-out, void).
High disagreement on a high-stakes rule is ad copy; high disagreement on a trivia rule is not.

  python3 rules_db.py load --csv ../deep/B/TERMS.csv
  python3 rules_db.py divergence --out divergence_matrix.csv
"""
import argparse, csv, itertools, json, pathlib, sqlite3

DB = pathlib.Path(__file__).with_name("rules.db")
STAKE = {"payout": 10, "cashout": 9, "void": 8, "dead_heat": 6, "kyc": 6, "withdrawal": 7,
         "limit": 5, "palpable": 8, "correction": 7}


def load(csv_path):
    db = sqlite3.connect(DB)
    db.execute("""CREATE TABLE IF NOT EXISTS rule(
        book TEXT, rule TEXT, value TEXT, quote TEXT, source_url TEXT, captured TEXT)""")
    db.execute("CREATE UNIQUE INDEX IF NOT EXISTS r_key ON rule(book, rule)")
    n = 0
    for row in csv.DictReader(open(csv_path)):
        db.execute("INSERT OR REPLACE INTO rule VALUES(?,?,?,?,?,datetime('now'))",
                   (row.get("book"), row.get("rule"), row.get("value"), row.get("quote"), row.get("source_url")))
        n += 1
    db.commit()
    print(f"{n} rows loaded, {db.execute('SELECT COUNT(*) FROM rule').fetchone()[0]} total")


def category(rule):
    r = rule.lower()
    for k in STAKE:
        if k in r:
            return k
    return "other"


def divergence(out_csv):
    db = sqlite3.connect(DB)
    rows = db.execute("SELECT book, rule, value FROM rule").fetchall()
    by_rule = {}
    for book, rule, value in rows:
        by_rule.setdefault(rule, {})[book] = (value or "").strip()
    table = []
    for rule, books in by_rule.items():
        vals = [v for v in books.values() if v and v.upper() != "NOT PUBLISHED"]
        if len(set(vals)) < 2:
            continue
        pairs = sum(1 for a, b in itertools.combinations(vals, 2) if a != b)
        cat = category(rule)
        table.append({"rule": rule, "category": cat, "books_differing": pairs,
                      "stake": STAKE.get(cat, 2), "score": pairs * STAKE.get(cat, 2),
                      "values": " | ".join(f"{b}={v}" for b, v in sorted(books.items()) if v)})
    table.sort(key=lambda r: -r["score"])
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["score", "category", "rule", "books_differing", "stake", "values"])
        w.writeheader()
        w.writerows(table)
    for r in table[:10]:
        print(f"{r['score']:4} {r['category']:12} {r['rule'][:44]}")
    print(f"{len(table)} divergences -> {out_csv}")


def main():
    ap = argparse.ArgumentParser(description="house-rule divergence")
    ap.add_argument("cmd", choices=["load", "divergence"])
    ap.add_argument("--csv", default="../deep/B/TERMS.csv")
    ap.add_argument("--out", default="divergence_matrix.csv")
    a = ap.parse_args()
    load(a.csv) if a.cmd == "load" else divergence(a.out)


if __name__ == "__main__":
    main()
