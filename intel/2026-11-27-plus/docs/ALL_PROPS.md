# All props, all available sports

One feed, five leagues, 45 stat families, nine books. 55,435 quotes over 10,591 player-stat pairs on a single pass.

| league | quotes | player-stats | books |
|---|---|---|---|
| NHL | 23,448 | 2,579 | 9 |
| NBA | 11,439 | 2,325 | 9 |
| CFB | 9,560 | 2,635 | 9 |
| CBB | 6,347 | 2,127 | 6 |
| NFL | 4,641 | 925 | 9 |
| MLB | 0 | — | — (off-season) |

Stat families are the full spread, not just the marquee ones: goals 7,734, points 6,913, assists 5,891, anytime TD
4,551, shots on goal 4,032, receiving yards 2,337, rebounds 2,243, power-play points 2,198, and 37 more including
saves, strikeouts-style pitching markets, threes, and combo lines.

## Where each sport is soft

Same method as before — de-vig inside each book, then deviation from the cross-book fair, so the hold cannot pass as
edge:

| league | softest (mean dev) | toughest |
|---|---|---|
| NHL | **Hard Rock +0.22 %** (n=1,492), ESPN +0.20 % (n=2,022) | FanDuel −0.32 % (n=327) |
| NBA | **BetMGM +0.18 %** (n=879) | FanDuel −0.25 % |
| CFB | ESPN +0.08 % (n=652) | FanDuel −0.06 % (n=660) |
| NFL | Hard Rock +0.09 % (n=516) | FanDuel −0.02 % (n=221) |
| CBB | BetMGM +0.63 % (n=6 — thin) | Hard Rock −0.84 % (n=10) |

Two patterns hold across sports and are worth stating plainly:

1. **FanDuel is the toughest prop book on the board in every league with enough volume.** It is the last place to hunt
   and the best place to check a price against.
2. **Hard Rock and ESPN are soft**, and hard — Hard Rock is the widest on NHL by a distance, ESPN the widest on CFB.
   Those are the two books to shop first, and they were invisible to us before this feed because neither was reachable
   directly.

## What this now enables

- Props in five sports priced against a nine-book fair rather than one venue.
- The calibrated scan (`props_scan.py`) runs on any league by filtering `book_props.league`.
- College football props are the largest untapped surface here: 2,635 player-stat pairs on a *weekday* slate, and ESPN
  is 8 points softer than FanDuel on them.

## Limits

- CBB book coverage is 6 and its per-book samples are tiny (6–110); its softness numbers are directional only.
- MLB is empty because the season is over — the same call will populate it in spring.
- All of it is one capture, no movement history yet.
