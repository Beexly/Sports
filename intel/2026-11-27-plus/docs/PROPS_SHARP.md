# Sharp prop pricing — lines, fair value, and the limit the book will actually take

Pinnacle exposes player props as `special` matchups in its sport feed: the player and market sit in
`special.description`, Over/Under in `participants`, a real line, a price, and a `maxRiskStake`. That gives a prop
corpus with a sharp fair value **and the size attached** — and the size is the part almost nobody screens for.

`engines/pinnacle_props.py` harvests it and de-vigs each pair. 7,189 quotes over 1,510 priced pairs across NBA, NHL
and NFL.

## Hold

Median two-way hold **4.09 %**, p10 **3.39 %**. Tight — the sharpest prop pricing available, and the reason a prop
edge has to clear ~4 % before it means anything.

## The limit is the signal

| market | quotes | median max stake |
|---|---|---|
| Total Points | 1,933 | **$250** |
| Total Rebounds | 1,385 | $1,000 |
| Total Assists | 1,071 | $1,000 |
| Total Shots On Goal | 636 | **$250** |
| Total Threes Made | 569 | $1,000 |
| Pts+Rebs+Asts | 489 | $1,000 |

The book will take **four times the risk on a rebound or an assist prop that it will take on points**. Points are
the most efficiently priced prop on the board — the public plays them, the model is sharp, the size is small.
Rebounds, assists and threes are where the limit is wide, which is where a genuine model edge can actually be
deployed instead of hitting a $250 wall.

Read the limit as a ranking of *where the book is confident*, and invert it: the widest limits are the softest
markets, and the tightest are the ones where only a real number beats them.

## What this changes in practice

1. A prop edge under 4 % is inside the hold on every one of these — the pass dies at the price, not at the model.
2. Stake sizing should be capped by `limit_amount`, not by bankroll alone: a $1,000-limit rebound prop and a
   $250-limit points prop are not the same bet at the same edge.
3. Grading a prop model on points props only measures the hardest market; grade it on the wide-limit markets where it
   can be deployed.

## Caveat

The table mixes periods and sports (`period` is carried per row). Limits move with the game state and re-price, so a
limit is a snapshot, not a constant — the row keeps its `ts` for exactly that reason.
