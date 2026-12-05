# Opening numbers — the book's first opinion

Every price has two ends: the opening number, which is the book's model speaking before any money, and the current
number, which is the market speaking after it. We held the second end and not the first, which made "how far did this
line move" unanswerable from our own data.

`opens.py` captures the open column where a source publishes it, pairs it with the best available current price, and
flags the move. On the first page: **16 games, 13 with a line move between open and best.**

```
team  record  open      open_odds  best      best_odds
NYG   (6-3-1) O 47.5    -110       O 41.5    -109
ATL   (3-7)   O 43.5    -110       O 41.5    -110
```

Six points on a total is a large open-to-current move and exactly the kind of thing a movement model needs labels for.

## The caveat that matters

"Best" is the best price across every book on the page, so part of every gap is book shopping rather than movement —
the same basis problem the CLV tracker had. The open column is a single book's number, so open→best mixes two effects.

**Fix before quoting a movement rate: pair the open with the *same* book's current price.** The parser already keeps
`open_odds` and per-side rows, so the join exists; what is missing is the book identity on the best side, which the
page does not state in text.

## Why it still earns its place

- The open is the only public artefact of the book's own model, and we now hold it with the timestamp and the sport.
- 13 of 16 moves on one page says movement is common at the open, which is a base rate we did not have.
- It gives `move_detect_v2` a second truth source: an open that jumps before any public money is a model revision,
  not steam, and the two should not be scored the same way.
