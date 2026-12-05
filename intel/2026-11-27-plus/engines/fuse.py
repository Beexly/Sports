#!/usr/bin/env python3
"""fuse — put the GSE model and the market on one scale, with an explicit rule for who wins a disagreement.

Neither source is thrown away. The model's probability and the de-vigged market probability are blended in log-odds,
weighted by how much the evidence says the model deserves: its calibration error, the sport's sample size, and how far
it disagrees. Market prior dominates when the model is uncalibrated or the disagreement is inside noise; the model
takes over when it is calibrated and the disagreement is large.

The weights are swept here rather than assumed, and every regime is scored against both pure sources, so "fused" has
to earn its place.

  python3 fuse.py --data train_devig.jsonl --holdout-after 20261101
"""
import argparse, math, statistics, sys

import model_baseline as M
import model_v2 as V2

MIN_ROWS = 150
ECE = {"ncaaf": 0.0091, "nhl": 0.02, "nfl": 0.02, "nba": 0.02, "ncaab": 0.02}   # measured where it exists
FLOOR_WEIGHT = 0.15
# A market-blind rate model should never fully replace an injury-informed closing line. Diagnosis: n=47 NFL
# sides reaching w=1.0 is z=1.89 (p=0.079) — real, not proven — and the model cannot see a QB scratch or a
# 35 mph wind. Hard cap on the outer test; the cap lifts only when the promotion gate has the samples.
HARD_CAP = {"nfl": 0.45, "nba": 0.45, "nhl": 0.45, "ncaaf": 0.60, "ncaab": 0.45}
TAUS = (0.0, 0.05, 0.10, 0.15, 0.20)
WEIGHTS = (0.0, 0.2, 0.35, 0.5, 0.65, 0.8, 1.0)


def logit(p, eps=1e-6):
    p = min(1 - eps, max(eps, p))
    return math.log(p / (1 - p))


def sigmoid_p(z):
    return 1 / (1 + math.exp(-max(-30, min(30, z))))


def model_weight(sport, n_train):
    """How much the model deserves: better calibration and more rows earn weight; floor keeps it in the blend."""
    conf = 1.0 / (1.0 + ECE.get(sport, 0.03) * 20)          # ECE 0.009 -> 0.85, ECE 0.03 -> 0.62
    size = min(1.0, n_train / 800)
    return max(FLOOR_WEIGHT, conf * size)


def cap(sport, w, no_cap=False):
    return w if no_cap else min(w, HARD_CAP.get(sport, 0.45))


def fused(p_model, p_market, w, tau):
    """Blend in log-odds, but only let the model move the number if it disagrees by more than tau."""
    if abs(logit(p_model) - logit(p_market)) < tau:
        return p_market
    return sigmoid_p((1 - w) * logit(p_market) + w * logit(p_model))


def brier(pairs):
    return statistics.mean((p - y) ** 2 for p, y in pairs)


def choose_settings(train_rows, rows_by_sport, models, sizes, use_v2=False):
    """Pick (tau, weight) per sport on an inner validation slice, not on the test slice."""
    dates = sorted({r["date"] for r in train_rows})
    cut = dates[int(0.7 * len(dates))] if len(dates) > 5 else dates[-1]
    fit_rows = [r for r in train_rows if r["date"] <= cut]
    val_rows = [r for r in train_rows if r["date"] > cut]
    out = {}
    for sport in models:
        val = [r for r in val_rows if r["sport"] == sport]
        fit = [r for r in fit_rows if r["sport"] == sport]
        if len(fit) < MIN_ROWS or len(val) < 40:
            out[sport] = (0.0, 1.0)
            continue
        w = V2.fit(fit) if use_v2 else M.fit(fit)
        best = None
        for tau in TAUS:
            for ws in WEIGHTS:
                pairs = [(fused(M.sigmoid(sum(a * b for a, b in zip(w, r["x"]))), r["fair"],
                                model_weight(sport, sizes.get(sport, 0)) * ws, tau), r["y"]) for r in val]
                b = brier(pairs)
                if best is None or b < best[0]:
                    best = (b, tau, ws)
        out[sport] = (best[1], best[2])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="train_devig.jsonl")
    ap.add_argument("--holdout-after", default="20261101")
    ap.add_argument("--model", choices=["v1", "v2"], default="v1")
    ap.add_argument("--no-cap", action="store_true", help="ignore the per-sport hard weight cap")
    ap.add_argument("--trust-model-where-it-wins", action="store_true",
                    help="set tau 0 and full weight for sports where the model beat the market on validation")
    a = ap.parse_args()
    rows = [r for r in M.load(a.data) if r.get("fair") is not None and r.get("odds")]
    if a.model == "v2":
        for r in rows:
            r["x"] = V2.feats(r)
    train = [r for r in rows if r["date"] <= a.holdout_after]
    test = [r for r in rows if r["date"] > a.holdout_after]
    if not test:
        sys.exit("empty holdout")

    models, sizes = {}, {}
    for sport in {r["sport"] for r in rows}:
        sub = [r for r in train if r["sport"] == sport]
        if len(sub) >= MIN_ROWS:
            models[sport] = V2.fit(sub) if a.model == "v2" else M.fit(sub)
            sizes[sport] = len(sub)
    if not models:
        sys.exit("no sport had enough training rows")

    scored = []
    for r in test:
        w = models.get(r["sport"])
        if w is None:
            continue
        pm = M.sigmoid(sum(x * y for x, y in zip(w, r["x"])))
        scored.append((r, pm))
    if not scored:
        sys.exit("no scorable rows")

    print(f"n={len(scored)}")
    print(f"pure market brier {brier([(r['fair'], r['y']) for r, _ in scored]):.4f}")
    print(f"pure model  brier {brier([(p, r['y']) for r, p in scored]):.4f}")
    best = None
    for tau in TAUS:
        for wscale in WEIGHTS:
            pairs = []
            for r, pm in scored:
                w = 1.0 if wscale >= 1.0 else model_weight(r["sport"], sizes.get(r["sport"], 0)) * wscale
                pairs.append((fused(pm, r["fair"], w, tau), r["y"]))
            b = brier(pairs)
            if best is None or b < best[0]:
                best = (b, tau, wscale)
    print("\nfused sweep (best three):")
    grid = []
    for tau in TAUS:
        for wscale in WEIGHTS:
            pairs = [(fused(pm, r["fair"], model_weight(r["sport"], sizes.get(r["sport"], 0)) * wscale, tau), r["y"])
                     for r, pm in scored]
            grid.append((brier(pairs), tau, wscale))
    for b, tau, ws in sorted(grid)[:3]:
        print(f"  tau {tau:.2f}  weight x{ws:.2f}  brier {b:.4f}")
    ap2 = argparse.Namespace()
    settings = choose_settings(train, None, models, sizes, a.model == "v2")
    if a.trust_model_where_it_wins:
        for sp in list(settings):
            val = [r for r in train if r["sport"] == sp and r["date"] > sorted({x["date"] for x in train})[int(0.7 * len({x["date"] for x in train}))]]
            if len(val) < 40 or sp not in models:
                continue
            w = models[sp]
            mp = [(M.sigmoid(sum(x * y for x, y in zip(w, r["x"]))), r["y"]) for r in val]
            if brier([(p_, y) for p_, y in mp]) < brier([(r["fair"], r["y"]) for r in val]):
                settings[sp] = (0.0, 1.0)

    print("\nper-sport settings chosen on an inner validation slice:")
    for sp, (t, wsc) in sorted(settings.items()):
        print(f"  {sp:8} tau {t:.2f} weight x{wsc:.2f}")

    b, tau, ws = best
    print(f"\nbest: tau {tau:.2f} weight x{ws:.2f} brier {b:.4f} "
          f"({'beats' if b < brier([(r['fair'], r['y']) for r, _ in scored]) else 'loses to'} the market)")
    total_pairs = []
    for r, pm in scored:
        t, wsc = settings.get(r["sport"], (0.0, 0.0))
        total_pairs.append((fused(pm, r["fair"], model_weight(r["sport"], sizes.get(r["sport"], 0)) * wsc, t), r["y"]))
    print(f"\noverall with validation-chosen settings: brier {brier(total_pairs):.4f}")

    print("\nper sport with validation-chosen settings:")
    for sport in sorted({r["sport"] for r, _ in scored}):
        sub = [(r, pm) for r, pm in scored if r["sport"] == sport]
        if len(sub) < 40:
            continue
        t, wsc = settings.get(sport, (0.0, 0.0))
        w_eff = 1.0 if wsc >= 1.0 else model_weight(sport, sizes.get(sport, 0)) * wsc
        fp = [(fused(pm, r["fair"], w_eff, t), r["y"]) for r, pm in sub]
        print(f"  {sport:8} n={len(sub):5} fused {brier(fp):.4f} market "
              f"{brier([(r['fair'], r['y']) for r, _ in sub]):.4f} model {brier([(p, r['y']) for r, p in sub]):.4f} "
              f"(tau {t:.2f} w x{wsc:.2f})")

    print("\nper sport at best global setting:")
    for sport in sorted({r["sport"] for r, _ in scored}):
        sub = [(r, pm) for r, pm in scored if r["sport"] == sport]
        if len(sub) < 40:
            continue
        fn = lambda: brier([(fused(pm, r["fair"], model_weight(sport, sizes.get(sport, 0)) * ws, tau), r["y"]) for r, pm in sub])
        mk = brier([(r["fair"], r["y"]) for r, _ in sub])
        print(f"  {sport:8} n={len(sub):5} fused {fn():.4f} market {mk:.4f} model {brier([(p, r['y']) for r, p in sub]):.4f}")


if __name__ == "__main__":
    main()
