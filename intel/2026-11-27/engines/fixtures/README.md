# Engines — fixtures

Small, dated captures so every engine in this directory runs from a clean clone with no arguments and no
live access to a book.

| file | captured | source | command |
|---|---|---|---|
| `czr_tab.json` | 2026-11-27 19:16Z | Caesars `tabs/SCHEDULE%7CGames` payload for NFL, trimmed to the first three events | `curl -s "https://sportsbook.caesars.com/us/{state}/sports/americanfootball/nfl" -H "accept: application/json"` then follow the tab `dataPath` with `x-aws-waf-token` from a warm browser session |
| `covers.json` | 2026-11-27 19:16Z | Covers consensus pages for the same three games | `python3 covers_engine.py --sport nfl --json > covers.json` |

Fixtures are inputs, not truth: the Caesars prices inside them were live when captured and will not match
today's board. Assertions in `tests/test_fixtures.py` check that the pipeline runs and produces rows, not
that a specific edge still exists.

Regenerate with `--book` / `--covers` pointing at fresh captures; the defaults only apply when the flag is
absent.
