# NFL & NBA Hands-Off Automation Runbook

## Canonical Vercel Cron Schedules
All 19 Vercel awake-hours crons (including NFL odds/board/settlement/stats and NBA midday/live/settle phases) live in `docs/ops/CRON_MATRIX.generated.md`, generated directly from `apps/web/vercel.json`.

## Zero-Cost GitHub Actions Schedule Map (.github/workflows/nfl-nba-hands-off-automation.yml)
Every scheduled automation sweep runs outside the `08:30-12:30 UTC` (`02:30-06:30 America/Chicago`) Neon sleep window, spends zero paid Odds API credits, never touches `brain/mind.jsonl`, and never alters public release flags (`LIVE_BOARD`, `PUBLISH_LEDGER`, `PUBLIC_PICKS_ENABLED`, `PERFORMANCE_STATS`):

| Time (CT) | Time (UTC) | Sport | Mode | What Runs Automatically |
|---|---|---|---|---|
| 07:00 CT daily | 13:00 UTC daily | NBA (+ NFL Mon/Tue/Fri) | `nba-postgame-settle` / `nfl-postgame-settle` | Free ESPN final score ingestion and trainer-ready JSONL feed staging under `brain/feeds/` |
| 08:00 CT daily | 14:00 UTC daily | Both | `health-audit` | Re-verifies 19-cron Vercel parity, sleep-window compliance, and release-flag immutability |
| 10:00 CT daily | 16:00 UTC daily | NBA (+ NFL Sun) | `nba-pretip-sync` / `nfl-pregame-sync` | Free ESPN NBA lineup/injury status sweep plus Sunday NFL injury + Open-Meteo stadium weather refresh |
| 14:00 CT Fri | 20:00 UTC Fri | NFL | `nfl-pregame-sync` | Friday final NFL injury designation sweep + weather refresh |
| 16:00 CT Mon/Thu | 22:00 UTC Mon/Thu | NFL | `nfl-pregame-sync` | Thursday Night Football + Monday Night Football pre-kickoff injury & weather refresh |
| 16:30 CT daily | 22:30 UTC daily | NBA | `nba-pretip-sync` | Evening NBA pre-tip lineup/injury lock refresh |

## Runner Script & Verification
- Entrypoint: `scripts/ops/run_nfl_nba_hands_off_automation.py`
- Cron matrix generator: `scripts/ops/cron-matrix-from-vercel.mjs`
- Hygiene audit: `scripts/ops/audit_cron_and_ml_service_hygiene.py`

## Optional Free Keys (Pending Owner Provisioning)
- `ODDS_API_KEY`: enables expanded multi-book sharp consensus snapshots (currently bounded by the strict credit governor).
- `CFBD_API_KEY`: enables free College Football Data ingest for draft/college context.
