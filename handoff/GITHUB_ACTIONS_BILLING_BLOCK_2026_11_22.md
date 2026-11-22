# INCIDENT: GitHub Actions account-wide billing block — 2026-11-22

Status: **ACTIVE, owner action required.** Found by takeover-build-loop 06:40 CST cycle.
This is NOT a code regression. Do not "fix" tests or workflows in response to the all-red board.

## What happened

Every GitHub Actions workflow on Beexly/Sports fails at job startup since ~09:10 UTC
(03:10 CST) on 2026-11-22. Jobs are created, start, and fail in ~2 seconds with **zero
steps executed**. The check-run annotation is definitive:

> "The job was not started because recent account payments have failed or your spending
> limit needs to be increased. Please check the 'Billing & plans' section in your settings"

Onset bracket (evidence):
- 08:34:50 UTC External Watchdog run -> success (last green scheduled run)
- 08:52:33 UTC CI run 45004837090 (cycle 13 tip 1fcab0018) -> jobs ran real steps
  (the catalogued 2-failure web wall: 2 failed / 18,316 passed / 29 skipped)
- 09:10:12 UTC External Watchdog run 45006215929 -> first failure
- 10:37:41 UTC cycle 14 push (95a3736c7): CI run 45013365415, ALL ~35 jobs failure,
  0 steps each, started_at == created_at, completed +2s
- 13:15:53 UTC Site-Wide Fabric scheduled run -> failure (block still active 13:34 UTC)

Diagnosis signature (vs other all-red patterns):
- billing block: jobs EXIST, 0 steps, ~2s lifetime, annotation text above
- workflow validation failure (ci.yml lesson 56): 0 jobs created, run invalid
- chronic test red: jobs run full steps, only specific assertions fail

## Impact matrix

DEAD while blocked (all GH Actions):
- CI, CodeQL, Epistemic Gate, python-tests, GSI Frontier Bounds, gsi-matrix-ci,
  daily-smoke, nova-convergence-inventory, fable-evidence, security-and-dns-guard
  -> the repo is VERIFICATION-BLIND on new pushes. Last fully verified wall = cycle 13.
- External Cron / External Watchdog (redundant external triggers of site cron routes)
- GSE Site-Wide Autonomous Fabric (scheduled 12 0,4,13,17,21 UTC)
- **GSE Connected 5-Stage Gameday Orchestrator — TODAY'S WINDOWS AT RISK (UTC / CST):**
  - 16:35 / 10:35 CST  T-85m Sunday Early slate  <- FIRST DEADLINE
  - 19:30 / 13:30 CST  Halftime Early
  - 19:40 / 13:40 CST  T-85m Sunday Late slate
  - 22:35 / 16:35 CST  Halftime Late
  - 23:50 / 17:50 CST  T-85m SNF
  - Mon 02:15 / Sun 20:15 CST  Halftime MNF
  workflow_dispatch also cannot run while blocked (same startup gate).

ALIVE (independent of GitHub):
- Vercel production + all 16 native crons in vercel.json (refresh-odds */15,
  settle-picks hourly :20, board-fill, generate-signal-slate, health-alert, ...)
- Verified 13:18-13:40 UTC: settlement HEALTHY (0 of 4,547 commenced overdue),
  oddsInserting age 1m within SLA, schedulerLiveness healthy (last SUCCESS 0m),
  stalePendingPicks 0, / /packages /board /fantasy/dfs all 200, truth ok:true.
- Deploy current BY DESIGN: live sha 1fcab0018 == last deploy-relevant commit.
  Cycle 14 (95a3736c7) touches only AGENTS.md/brain/data/docs/scripts-ops/tests —
  zero apps/web|packages|workers|scripts/deploy paths, so vercel-skip-build.mjs
  correctly skipped it. A data-only sha lag on the truth endpoint is NOT a freeze.
- Sunday roster gate PASSES: week11 config as_of 2026-11-21 (generated 09:02 UTC
  today by cycle 14), max_age_days 3, age 1 today; 75 excluded, 32/32 QB1s confirmed.
  Verified via require_week(11) against origin/main's config, exit clean.

## Owner action (Garrett — cannot be done from cron)

GitHub -> Settings -> **Billing & plans**: fix the failed payment and/or raise the
Actions spending limit. The repo is PRIVATE, so Actions minutes are metered against
the Pro allowance. Structural note: the overnight lane pushes ~14 cycles/night and
every push fires the full ~35-job CI wall (18k+ tests) plus CodeQL/epistemic/frontier
— that burn rate can exhaust a monthly allowance in days. After unblocking, consider
(owner/lane decision, not unilateral): a spending limit sized for the lane's cadence,
or path-filtering CI triggers so data/docs-only pushes don't fire the full wall.

## Guidance for the lanes

1. Do NOT interpret 0-step all-red runs as regressions; do NOT edit tests/guardrails
   to "go green" against them. Check the annotation first (command below).
2. Cycle 14's code changes (scripts/ops + tests only, not deployed) were locally
   verified per its HANDOFF entry: 163 web suites 1,745 passed / 0 failed, 50 pytest
   suites 180 passed, mobile 150/150, 38/38 guardrails. Full-wall CI at 95a3736c7
   remains UNVERIFIED until billing is restored — re-run CI on the tip then.
3. If the block persists past 16:35 UTC, the early-slate T-85m orchestrator window
   is lost; the connected 5-stage work would need a local/manual run by the owning
   lane (scripts/ops/gse_connected_game_workflow.py) — not a takeover-loop task.
4. Overnight lane CONFIRMED ALIVE: cycle 15 (4d8a55bb5, attributable author) landed
   07:20 CST mid-audit — a ~2h15m cycle, inside its normal runtime. It is data/docs/
   scripts-only, so the deploy skip-gate correctly keeps live at 1fcab0018. The lane
   is NOT GH-Actions-driven and keeps working through the block; only its CI
   verification is blind.

## Re-verify commands

    # annotation (definitive):
    gh api 'repos/Beexly/Sports/commits/<tip-sha>/check-runs?per_page=100' \
      -q '.check_runs[0].id'   # then /check-runs/<id>/annotations
    # job startup signature:
    gh api repos/Beexly/Sports/actions/runs/<run-id>/jobs \
      -q '.jobs[0:3][] | {name, conclusion, steps: (.steps|length)}'
    # production independence:
    curl -s https://www.galaxysportsedge.com/api/ops/public-surface-truth \
      | python -c "import json,sys; d=json.load(sys.stdin); print(d['settlement']['health'], d['oddsInserting']['ageMinutes'], d['schedulerLiveness']['status'])"
    # after owner unblocks: re-run CI on tip, expect the catalogued 2-failure web wall.
