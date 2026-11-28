# Work order - verify this bundle, then land it in GSE

You are the coding agent. Your job has three parts, in this order: **audit what is here**, **land the production
items into GSE**, **extend the capture**. Read `AGENT_HANDOFF.md` for laws and traps and `INDEX.md` for the map.

## Part 1 - audit (do this first, report before coding)

Every claim in this bundle is falsifiable. Check these and write `AUDIT_AGENT.md` with PASS/FAIL and the command
output that proves it. Do not "fix" anything before the audit is written.

| # | claim | how to check |
|---|---|---|
| 1 | test suite passes offline | `cd engines && for t in tests/test_*.py; do python3 $t; done` - all exit 0, no network |
| 2 | corpus labels are real results | `python3 -c "import json;r=[json.loads(l) for l in open('train.jsonl')];print(len(r))"`, then spot-check 5 rows against an ESPN final by hand |
| 3 | half lines are derived, not modelled | re-run the ratio: pinnacle `period='1h'` total / `period='event'` total, median should sit ~0.500 |
| 4 | model edge is 0.0019 vs de-vigged fair, not 0.0145 | `python3 model_baseline.py --data train_devig.jsonl --holdout-after 20261110 --baseline fair` |
| 5 | calibration ECE | `python3 calibration.py --holdout-after 20261110` - ECE ~ 0.02, 0.6-0.7 bin over-confident |
| 6 | DFS optimiser honours cap and team cap | `python3 tests/test_dfs.py` and one manual lineup over the fake pool |
| 7 | de-vig hold sane | `python3 devig.py --out /tmp/d.json` - median ~ 4.9 %, not 0 and not 30 % |
| 8 | GSE live state matches `GSE_FIXES.md` | probe the four routes; S7 must be 200, S1 must 404 |

Flag anything that fails with the exact command and output. A failing check is a finding.

## Part 2 - land it in GSE (production, branch + PR, never straight to main)

1. **Ingest route** - add `app/api/ingest/route.ts` per `GSE_FIXES.md` S1, token-gated, `maxDuration` set, returning
   `{pack, rows, ms}`.
2. **Health trim** - public health keeps statuses only; move `lastSuccessAt`/`ageMinutes` behind `?detail=full` (S4).
3. **Auth status** - `/admin` and the gated content routes answer `401` with `WWW-Authenticate` to an anonymous
   request instead of a blind `307` (S2).
4. **Feed contract** - expose the bundle's fair/edge output as a read-only JSON route (`/api/intel/[sport]`) sourced
   from the same numbers the engines produce: fair probability, posted price, hold, edge, staleness timestamp. Cap
   payload at 200 rows, cache 60 s.
5. **Panel** - a server component on the site reading `/api/intel` that shows fair vs posted and flags edges over the
   hold. No client-side fetching, no new dependency.
6. Re-run the audit script after deploy and append the before/after to `GSE_FIXES.md`.

Acceptance: each route returns the specified status and body under `curl`; the panel renders with real numbers;
the diff is scoped; PR body lists every route touched.

## Part 3 - extend the capture (the bundle's own backlog, highest value first)

1. Pinnacle snapshot loop: `pin_hist` every 60 s over a full slate; >= 6 snapshots per market; recompute the
   movement base rate.
2. Skew fit to n >= 200 per market with a confidence interval (`manufacture.py --fit`).
3. Period labels at scale - add `1i`, `f5`, quarter patterns to `kalshi_periods.py`.
4. DK draft pool: read `window.mvcVars.draftables` on the draft route, persist to `fixtures/draftables_<date>.json`,
   then run `dfs.py` and `dfs_metrics.py` on it. If DK's IP ban is active, wait and retry - do not fake a pool.
5. Ownership: post-lock contest standings -> real ownership labels.

## Rules

- Additive only. No test, engine or doc gets deleted or weakened to make a number look better.
- Every new engine gets a test that runs offline.
- Fair value never comes from the book being beaten.
- Push is a class, not a loss.
- If a number changes, the doc that quotes the old one changes in the same commit.
- Never commit a `.db-journal`, `.db-wal`, or `.db-shm`.

## Report format

`AUDIT_AGENT.md` with the table above, then a short `WHAT CHANGED` list, then `WHAT IS STILL BROKEN` with reasons.
No prose about intentions.
