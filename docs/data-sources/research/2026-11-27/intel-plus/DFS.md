# DraftKings DFS — API surface, engine, and where ownership comes from

One paragraph: the DFS API is the same Akamai estate as the sportsbook, but one endpoint answers unauthenticated
from a page context and it is the one that matters — `contests/v1/contests/{id}?format=json` returns the contest
meta, the `draftGroupId`, entry fee, max entries and payout in 4,153 bytes. The draftable payload (salaries,
positions, roster slots) rides on the same host under `draftgroups/v1/{draftGroupId}`, which the contest page
calls on load and which is also mirrored into `window.mvcVars.draftables` on the legacy draft page.

## The API, as found

| call | status | carries |
|---|---|---|
| `api.draftkings.com/contests/v1/contests/{id}?format=json` | **200, unauthenticated** | contest meta, draftGroupId, entryFee, maximumEntries, payoutSummary, gameTypeId |
| `api.draftkings.com/draftgroups/v1/{draftGroupId}?format=json` | 200 from the page's own fetch | draft group config |
| `api.draftkings.com/draftgroups/v1/draftgroups/{id}/draftables?format=json` | page path; CORS-blocked to a bare `fetch` | the player pool: salary, position, rosterSlotId |
| `www.draftkings.com/lobby/getcontests?sport=NFL` | 403 to curl, 403 even with `curl_cffi` chrome | lobby list |

Every curl attempt on `api.draftkings.com` returns Akamai `Access Denied`, **including `curl_cffi` impersonating
Chrome** — the block is IP/TLS-reputation, not header shape. Anything that needs this API runs in a browser
context or not at all.

## The engine (`dfs.py`)

Salary-cap optimisation under roster slots with two tournament-specific knobs: leverage and a per-team exposure
cap. Projections come from the draftable when the feed carries them, else from a `--proj` file. GPP mode scores
`proj × (1 + leverage/100)`; cash mode scores raw projection per dollar.

Leverage is ranked, not ratio: `percentile(proj) / percentile(own)`. The naive `proj/own` **inverts** on
salary-normalised ownership weights — a better player at the same salary owns more, so the ratio falls — and that
is the bug most optimisers ship.

## Projecting the lineup before it happens

1. Build projections from opportunity, not points: targets, carries, routes, red-zone share, then convert with the
   DK scoring table in `dfs.py` (`SCORE`). Confirm the table against the `gameType` payload before quoting it.
2. Shrink small samples hard — a 3-target game is noise; a 3-game trend is not.
3. Convert to a distribution and score by *ceiling percentile* for GPP, median for cash. A lineup optimised on
   medians wins cash and loses tournaments.

## Seeing ownership before lock

DK publishes true ownership only after lock, so before the games it is all inference:

- **Salary as the proxy.** Ownership correlates hardest with salary rank, then with name recognition. Model it as
  `own ≈ f(salary rank, projection rank, team implication, primetime)` and fit on any historical
  contest-standings pull.
- **Public rankings leak it.** The "popular picks" in DK's own article feed and in the DFS content sites are
  ordering, not numbers, but ordering is most of the signal.
- **Field-shape by contest type.** Single-entry double-ups concentrate ownership; the Millionaire's top-5 % is far
  more contrarian. Same player, different leverage per contest.

## Advantages that fall out of this

1. **Leverage beats projection** in GPP: the engine's `lev` column ranks the cheap-projection players the field
   under-owns, which is where tournaments are actually won.
2. **The exposure cap is a portability guard**, not a preference — an uncapped optimiser returns eight players from
   one team and dies on a bad game script.
3. **The contest meta is a free field-shape read**: `entries` and `maximumEntries` say whether a contest is
   single-entry (chalky) or 150-max (contrarian) before you pick a single player.
