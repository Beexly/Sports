#!/usr/bin/env python3
"""corr_model — empirical leg correlation, so SGPs are priced on covariance instead of a product.

Independence pricing multiplies legs. Real legs in the same game are positively correlated (a QB's passing
yards and his WR's receiving yards move together), so the product under-prices the parlay. This fits a phi
coefficient per leg pair from settled results and prices the same-game parlay on the covariance.

  python3 corr_model.py fit --data holdout.jsonl
  python3 corr_model.py price --legs KXNFLTD-...:0.55 KXNFLPASSYDS-...:0.6
"""
import argparse, json, math, pathlib

PARAMS = pathlib.Path(__file__).with_name("corr_params.json")


def game_of(ticker):
    parts = ticker.split("-")
    return parts[1] if len(parts) > 1 else ticker


def leg_of(ticker):
    return ticker.split("-")[0]


def phi(a, b):
    n = len(a)
    if n < 20:
        return None
    pa, pb = sum(a) / n, sum(b) / n
    num = sum((x - pa) * (y - pb) for x, y in zip(a, b)) / n
    den = math.sqrt(pa * (1 - pa) * pb * (1 - pb))
    return num / den if den else None


def load(path):
    return [json.loads(l) for l in open(path) if l.strip()]


def fit(rows):
    games = {}
    for r in rows:
        games.setdefault(game_of(r["ticker"]), {}).setdefault(leg_of(r["ticker"]), []).append(r["result"])
    out = {}
    for g, legs in games.items():
        ks = [k for k, v in legs.items() if len(v) >= 20]
        for i in range(len(ks)):
            for j in range(i + 1, len(ks)):
                a, b = legs[ks[i]], legs[ks[j]]
                m = min(len(a), len(b))
                c = phi(a[:m], b[:m])
                if c is not None:
                    key = "|".join(sorted((ks[i], ks[j])))
                    out.setdefault(key, []).append(c)
    return {k: sum(v) / len(v) for k, v in out.items() if v}


def price(legs, corr, base=0.0):
    """Independent product plus a covariance correction from the mean pairwise phi."""
    p = 1.0
    for _, q in legs:
        p *= q
    ks = [leg_of(t) if "-" in t else t for t, _ in legs]
    phis = [corr.get("|".join(sorted((a, b))), base) for i, a in enumerate(ks) for b in ks[i + 1:]]
    adj = sum(phis) / len(phis) if phis else 0.0
    return {"independent": round(p, 5), "mean_phi": round(adj, 3),
            "correlated": round(min(0.99, p * (1 + adj * (1 - p) * 2)), 5)}


def main():
    ap = argparse.ArgumentParser(description="leg correlation and SGP pricing")
    ap.add_argument("cmd", choices=["fit", "price"])
    ap.add_argument("--data", default="holdout.jsonl")
    ap.add_argument("--legs", nargs="*", default=[])
    a = ap.parse_args()
    if a.cmd == "fit":
        c = fit(load(a.data))
        PARAMS.write_text(json.dumps(c, indent=1))
        top = sorted(c.items(), key=lambda kv: -kv[1])[:10]
        print(f"{len(c)} leg pairs fitted")
        for k, v in top:
            print(f"  {k:28} phi {v:+.3f}")
        return
    corr = json.loads(PARAMS.read_text()) if PARAMS.exists() else {}
    legs = [(t, float(p)) for t, p in (x.split(":") for x in a.legs)]
    print(price(legs, corr))


if __name__ == "__main__":
    main()
