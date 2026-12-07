# Zero-Waste Multi-Cloud, Cron, OpenDots & Revenue Blueprint (2026-12-06)

## 1. Empirical Week 13 Early-Slate Lessons (Verified Live Scorecard)

- **Sharp-anchored pre-lock props (`10-3` / `11-3`) & live 2-sided totals (`2-0`) vs un-anchored halftime props (`1-4`):**
  - Pre-lock picks filtered through Pinnacle 2-sided sharp de-vigged lines + R1-R7 scrubs cleared cleanly (`Pollard 105 rush yds`, `Mooney 3/106`, `Bates 2/3 FG`, `Pineiro 9 pts`, `Rodriguez 7 car`, `Hampton 0 rec`, `Goff 29 att`, `Rattler 10 rush yds`, `Purdy 12 rush yds`, `Daniels 1 car`, `SF -7.5`, `DET -6.5`).
  - Live game totals with sharp 2-sided Pinnacle markets + real 2H weather/QB adjustments went `2-0` (`CIN@CLE UNDER 44.0` finished `34`, `DET@ATL UNDER 37.5` finished `29`).
  - Un-anchored halftime live player props (no 2-sided live sharp prop feed; stamped `PASS`) went `1-4`. Rule: never bet live in-game player props without a 2-sided sharp reference line.
- **Backup QBs suppress deep WR yards, NOT RB checkdowns:** `Bijan Robinson` rushed for only `18` yds (`1H 16 + 2H 2`), yet caught `6 rec / 74 yds` on `Andy Dalton` checkdowns (`92` total killed `<79.5`). Fade RB rushing yards or deep WRs when a QB goes down -- never pass-catching RB combo yards.
- **Do NOT chase 2H WR Overs when leading by `10+`:** `Chris Godwin` had `34` yds at half needing `6` more and caught `0` passes in 2H while `TB` protected a lead (`20-12`).
- **Anchor DFS projections to live Pinnacle props + official inactives (zero double-counting):** Avoid stacking heuristic DST bonuses on top of Vegas `opp_implied_pts`, and always overwrite stale morning pool files (`active-dk-nfl-pool.json`) with live Pinnacle prop expectations and official ESPN inactives.

---

## 2. Engine Calibration & Gate R8 Rationale

- Audit of `data/engine/week13_sunday_snf_mnf_5stage_jev_2026_12_06.json` revealed:
  - Stage 4 ran `active_calibrator: pure_coach_first_zero_market_blend` with `skill: -0.0301` (`brier: 0.2296` vs baseline `0.2229`), `skill_gate_passed: False`, and `sinkhorn_mass_moved: 0.0`.
  - Meanwhile `run_week13_gameday_all_hands_5stage.py` squashed large discrepancies via `max_dev = 0.092` / `0.098` `tanh`, floating the worst simulator bugs (stale-parquet backups, zero-carry players, backup-QB inflation) to `#1` on the sorted card (`+0.0920`).
- **Fix shipped (Gate R8 -- `check_extreme_model_disagreement`):** Quarantines any raw model probability deviating `> 0.20` (core markets) or `> 0.24` (props) from the sharp market probability instead of squashing it into `#1`.
- **Pinnacle Arcadia live prop fix (`parse_pinnacle_arcadia_specials`):** Resolves `Over`/`Under` via `participantId`, parses `"Player Total Stat"` titles + embedded `parent` matchups, and filters out non-player futures/started games -- lifting matched live sharp props from `0` to `600+` NFL and `260+` NBA props.

---

## 3. Verified 3-Tier Multi-Cloud + OpenDots/Hermes Architecture (`$0-$5/mo`)

No separate general-purpose VPS (`Hetzner CX23`) is needed while existing cloud accounts and credits remain unconsumed:

| Tier | Workload | Recommended Platform | Monthly Cash Cost |
|---|---|---|---:|
| **Tier 1: Clockwork Crons + Private Member Storage** | Fast HTTP triggers, daily X/Telegram dispatch, private storage of paid member cards in R2 (out of public git) | **Cloudflare Workers Cron + R2** (`10 GB` storage, `$0` egress; upgrade to `$5/mo` Paid for `30s` CPU, Queues, Durable Objects, Hyperdrive per `docs/ops/cloudflare-workers-paid-plan-governance.md`) + `19` **Vercel** crons | `$0` to `$5/mo` |
| **Tier 2: Burst Python Compute (Scales to Zero)** | Tuesday `nflverse` refresh, live Pinnacle-vs-Underdog prop scanner, nightly `02:30 AM CT` grader, `10k`-world sims | **Google Cloud Run Jobs** (`240k vCPU-s / 450k GiB-s` Always Free in `us-central1`), **Scaleway Serverless Jobs** (`EUR 0` idle, `EUR 100` GenAI credit), or **AWS Lambda + EventBridge** (`400k GB-s` Always Free) | `$0/mo` within free/credit tiers |
| **Tier 3: Heavy ML / Backtesting + AI Coworkers** | Multi-year copula/OT sweeps, ML retraining, news triage, copy generation | **NVIDIA Inception** (`Galaxy Sports Edge LLC`, `40-RPM` NIM), **RunPod FlashBoot** (`workersMin: 0`), **Google for Startups** (`Case #00318218`), **AWS `034220092205`** (resolve verification email to `aws-verification@amazon.com`), **Sentry** `$5,000` credit | Credits first |

- **OpenDots / OpenBot / Hermes Role Rule:** Never run basic clockwork crons inside an LLM container (`OpenDots`). Plain serverless crons run deterministically at `$0`. Run `OpenDots` / `OpenBot` / `Hermes` *above* those crons strictly for human-judgment work: beat-writer triage, approval-gated X/Whop posts, and automated PR fixes when a schema/parser alarm fires.

---

## 4. Retention & Monetization Verdict (`MONEY, SALES, CONSISTENCY`)

- **Market reality (2026 benchmarks):** Picks-only Whop/Discord subscriptions average `2-4` month lifespans (`8-15%+` monthly churn, spiking on `5-7` day cold streaks, plus `25-32%` involuntary card churn). Software/data tools (`OddsJam` `$99-$499/mo`, prop research apps `$20-$80/mo`) retain dramatically better because bettors use the scanner and optimizer weekly even when official card volume is low.
- **30-day R&D freeze:** Pause `GSE_HANDOFF` 4-surface greenfield rewrite (do not delete anything; cherry-pick high-ROI widgets into live `galaxysportsedge.com` instead of building a second product from zero).

---

## 5. Sprint 2 Execution Checklist (Pending Founder Approval)

1. **Keep Door 1 memberships open 24/7 while keeping `stage5-gate.ts` fail-closed for Door 2:** NEVER decouple `apps/web/lib/packages/stage5-gate.ts` from `publish > 0`. Single-slate packs (Door 2) MUST stay fail-closed via Stage 5 (`publish > 0`) so no pass slate sells a pack. Door 1 recurring memberships (`$39/mo` Founding Pro, `$79/mo` Elite, `$149` Rest-of-Season) already bypass Stage 5 (`requireStage5Play: false` in `apps/web/app/api/packages/checkout/route.ts`); keep Door 1 `$39/mo` Pro visible across `/packages` and homepage `Plate C`/`Plate A`/`DFS`/`Purchase` panels even on `PASS` days. *Follow-up PR note (post-PR #1382):* fix **Beta Defect #3**, where `$39/mo` Founding Pro plan `plan_38ybjdK4BU88I` still maps to `ELITE` via `global-multisport-pro` (`whop-v1-entitlements.ts`), so Pro subscribers receive `PRO` entitlements rather than unintended `ELITE`.
2. **Eliminate stale Week 12 leaks & split billing:** Keep `stage5-gate.ts` clean of stale Week 12 defaults, standardize checkout on one Whop stack, and route `packageSlug` redirects cleanly with visible status banners and `mem_...` receipt claim support.
3. **Pause 5 active GitHub crons + salt Merkle payloads BEFORE flipping repo private:** Before switching `Beexly/Sports` to `private: true`, (a) move `data/published/active_member_360_bundle.json` and `week13_*` proprietary card outputs (`data/engine/week13_*`) into Neon DB / private Cloudflare R2, (b) salt and redact plaintext `canonicalPayload` fields in `data/engine/sniper_merkle_commitment_latest.json` and `week13_*` Merkle commitment JSONs (`SHA-256(salt || canonicalPayload)`), and (c) pause or migrate the **5 currently active GitHub Actions cron workflows** (`ev-live-snapshot-publisher.yml`, `nba-pinnacle-487-paper-loop.yml`, `nba-daily-slate-refresh.yml`, `nfl-nba-hands-off-automation.yml`, `self-site-security-audit.yml` -- running `125+` Ubuntu jobs/day) onto Tier 1/Tier 2 serverless crons so private-repo billing does not blow the `3,000`-min/mo Actions quota.
4. **Repoint local tasks & prune worktrees:** `.github/workflows/gse-connected-5stage-gameday-orchestrator.yml` dynamic week derivation already landed in commit `554316919`; remaining ops cleanup is repointing the 3 hourly Windows Scheduled Tasks away from `overnight-goal-2026-11-21` (`b2b7b4c04`), pruning obsolete worktrees (`26` currently active), and enabling 1 daily automated X receipt/tool-gap post.
