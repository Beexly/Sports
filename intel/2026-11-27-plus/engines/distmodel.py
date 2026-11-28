#!/usr/bin/env python3
"""distmodel — price totals and spreads from scoring rates instead of from a logistic on the market price.

A different mechanism to the feature model: estimate each team's scoring and conceding rate from its own prior games
(shrunk toward the league mean, weighted by recency), build the match distribution, and read the probability of the
over and of the cover off that distribution. Nothing about the market is an input, so a fusion of the two is a fusion
of independent mechanisms rather than of two views of the same numbers.

  python3 distmodel.py --sport nhl --holdout-after 20261101
"""
import argparse, math, sqlite3, statistics

PRIOR_GAMES = 6.0          # shrinkage weight of the league mean
HALF_LIFE_DAYS = 21.0


def pois_cdf(k, lam):
    return sum(math.exp(-lam) * lam ** i / math.factorial(i) for i in range(0, k + 1))


def over_prob(lam_home, lam_away, line):
    """P(total > line) for a Poisson sum; the line is a half-point so there is no push branch."""
    lam = lam_home + lam_away
    k = int(math.floor(line))
    return 1.0 - pois_cdf(k, lam)


def nb_cdf(k, mu, r):
    """Negative binomial CDF: Poisson with overdispersion, where r -> inf recovers Poisson."""
    p = r / (r + mu)
    tot = 0.0
    for i in range(0, k + 1):
        tot += math.exp(math.lgamma(i + r) - math.lgamma(r) - math.lgamma(i + 1)) * (p ** r) * ((1 - p) ** i)
    return tot


def nb_over_prob(lam_home, lam_away, line, r):
    mu = lam_home + lam_away
    return 1.0 - nb_cdf(int(math.floor(line)), mu, r)


def cover_prob(mu_margin, sd, spread):
    """P(home margin > |spread|) with a normal margin, spread stored as the home handicap."""
    if sd <= 0:
        return 0.5
    z = (abs(spread) - mu_margin) / sd
    return 1.0 - 0.5 * (1 + math.erf(z / math.sqrt(2)))


def rates(db, sport, team, before, league):
    """Recency-weighted scoring and conceding rate, shrunk toward the league mean in goals/points per game."""
    rows = db.execute("""SELECT date, home, away, home_score, away_score FROM games
                         WHERE sport=? AND (home=? OR away=?) AND date < ?""", (sport, team, team, before)).fetchall()
    if not rows:
        return league, league
    num_f, num_a, den = league * PRIOR_GAMES, league * PRIOR_GAMES, PRIOR_GAMES
    for d, h, aw, hs, as_ in rows[-40:]:
        age = max(1.0, (int(before[:4]) - int(d[:4])) * 365 + (int(before[4:6]) - int(d[4:6])) * 30
                  + (int(before[6:]) - int(d[6:])))
        w = 0.5 ** (age / HALF_LIFE_DAYS)
        if h == team:
            num_f += w * hs
            num_a += w * as_
        else:
            num_f += w * as_
            num_a += w * hs
        den += w
    return num_f / den, num_a / den


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sport", required=True)
    ap.add_argument("--db", default="odds.db")
    ap.add_argument("--holdout-after", default="20261101")
    ap.add_argument("--min-edge", type=float, default=0.03)
    ap.add_argument("--dispersion", type=float, default=6.0, help="negative-binomial r; lower = wider")
    a = ap.parse_args()
    db = sqlite3.connect(a.db)

    # join on mascot tokens: ESPN carries full names ("Buffalo Sabres"), the capture carries short ones ("Sabres")
    lines = {}
    for date, event, market, side, line in db.execute(
            """SELECT date, event, market, side, AVG(line) FROM splits
               WHERE sport=? AND market IN ('total','spread') GROUP BY date, event, market, side""", (a.sport,)):
        mascot = event.split(" at ")[-1].split()[-1].lower()
        lines.setdefault((date, mascot), {})[(market, side)] = line
    raw = db.execute("SELECT date, event, home, away, total, margin, home FROM games WHERE sport=?", (a.sport,)).fetchall()
    games = []
    for date, event, home, away, total, margin, home_abbr in raw:
        key = (date, event.split(" at ")[-1].split()[-1].lower())
        got = lines.get(key)
        if not got or ("total", "over") not in got or ("spread", "home") not in got:
            continue
        games.append((date, event, home, away, total, margin, got[("total", "over")], got[("spread", "home")]))
    league = statistics.mean(g[4] for g in games) / 2 if games else 0
    if not games or not league:
        raise SystemExit("no games harvested for this sport")

    scored = []
    for date, event, home, away, total, margin, line_total, line_spread in games:
        if date <= a.holdout_after:
            continue
        lh, ah = rates(db, a.sport, home, date, league)
        la, aa = rates(db, a.sport, away, date, league)
        # opponent quality: multiply own attack by the opponent's defence, both relative to the league mean
        lam_h = league * (lh / league) * (aa / league)
        lam_a = league * (la / league) * (ah / league)
        p_over = nb_over_prob(lam_h, lam_a, line_total, a.dispersion)
        sd = math.sqrt(lam_h + lam_a) * 1.6
        p_cover = cover_prob(lam_h - lam_a, sd, line_spread)

        for market, model_p, outcome in (("total", p_over, int(total > line_total)),
                                          ("spread", p_cover, int(margin + line_spread > 0))):
            # the market line's own probability is not stored per game here, so score against the settled outcome only
            scored.append((date, event, market, model_p, outcome))

    brier = statistics.mean((p - y) ** 2 for _, _, _, p, y in scored)
    over = [s for s in scored if s[2] == "total"]
    cover = [s for s in scored if s[2] == "spread"]
    print(f"{a.sport}: {len(scored)} priced sides  brier {brier:.4f}")
    for name, grp in (("total", over), ("spread", cover)):
        if not grp:
            continue
        b = statistics.mean((p - y) ** 2 for *_, p, y in grp)
        acc = sum(1 for *_, p, y in grp if (p > 0.5) == (y == 1)) / len(grp)
        print(f"  {name:7} n={len(grp):5} brier {b:.4f}  accuracy {acc:.3f}")
    picks = [(p - 0.5, e, m) for _, e, m, p, _ in scored if abs(p - 0.5) >= a.min_edge]
    print(f"  sides with |p-0.5| >= {a.min_edge}: {len(picks)}")


if __name__ == "__main__":
    main()
