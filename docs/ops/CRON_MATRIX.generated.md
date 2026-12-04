# CRON matrix (generated from vercel.json)

Generated: 2026-12-04T08:32:29.314Z

Default SoT: `apps/web/vercel.json` (the file Vercel actually reads).
Compared against: `vercel.json`.

| Path | Schedule |
|------|----------|
| `/api/cron/refresh-odds` | `*/15 0-7,13-23 * * *` |
| `/api/cron/board-fill` | `2,17,32,47 0-7,13-23 * * *` |
| `/api/cron/settle-picks` | `20 0-7,13-23 * * *` |
| `/api/cron/deliver-settlement-alerts` | `15 0,3,6,15,18,21 * * *` |
| `/api/cron/generate-signal-slate` | `5,20,35,50 0-7,13-23 * * *` |
| `/api/cron/reconcile-entitlements` | `45 0-7,13-23 * * *` |
| `/api/cron/prune-rate-limits` | `30 6 * * *` |
| `/api/cron/repair-checkout-attempts` | `50 0-7,13-23 * * *` |
| `/api/cron/free-spine-health` | `0 0,2,4,6,14,16,18,20,22 * * *` |
| `/api/cron/health-alert` | `*/15 0-7,13-23 * * *` |
| `/api/cron/autonomy-cycle` | `7,22,37,52 0-7,13-23 * * *` |
| `/api/cron/calibration-metrics` | `40 0,6,14,20 * * *` |
| `/api/cron/refresh-player-stats` | `0,30 0-7,13-23 * * *` |
| `/api/ops/daily-truth` | `5 13 * * *` |
| `/api/cron/arbiter-adjudication` | `41 0-7,13-23 * * *` |
| `/api/cron/site-wide-workflows` | `12 0,3,6,13,16,19,22 * * *` |
| `/api/cron/refresh-nba-slate?phase=midday` | `33 15 * * *` |
| `/api/cron/refresh-nba-slate?phase=live` | `11,26,43,56 17-23,0-5 * * *` |
| `/api/cron/refresh-nba-slate?phase=settle` | `25 7 * * *` |

**Count:** 19 scheduled routes in apps/web/vercel.json.

**DRIFT:** none — both vercel.json copies agree.

Do not hand-edit this file. Run: `node scripts/ops/cron-matrix-from-vercel.mjs`

