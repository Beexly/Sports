# Antigravity artifact extraction — 2026-11-30

Source: `C:\Users\Garrett\.gemini\antigravity-cli\brain\`. 585 session directories
total; 11 `walkthrough.md` and 11 `implementation_plan.md` files carry November
2026 mtimes; zero `task.md` files exist at any depth. Coverage this cycle: all
11 metadata summaries read, 5 keyword-scanned, 2 deep-read (`1ea36dfd`,
`13235504`). Sessions not deep-read are listed with their verbatim summaries;
no content from them was used as evidence without a tool result.

## November 2026 session inventory (verbatim summary, truncated to 170 chars)

| Session | Date | Summary |
|---|---|---|
| `01a1dfd6-ae1` | 2026-11-23 | Cycle 17 overnight: OOS Nov 22 replay, MNF CIN@WAS Sniper Card & Showdown dg=156793, Week 12 Thanksgiving |
| `1040ce01-1d0` | 2026-11-16 | Commit #1 `2261270ae`, Commit #2 `cfbc0c6ae` pushed; `gse_v4_sidecar_verifier_and_mnf_w11_harness.py` PASS |
| `13235504-2d6` | 2026-11-27 | Wave 1 $0 local CPU Coach-Brain v2 SFT, 3-suite NFL RLVR, deterministic Lambda reward, Chronos-2 OOS; Wave 3 origin/main ship `fd1723a58` |
| `1ea36dfd-532` | 2026-11-20 | Overnight /goal Waves C-F (Streams 15P-16A), GSI ADR-0003 ODE mirror, skill integrity, Wave G verification, live Vercel 200 |
| `3548265a-0e9` | 2026-11-05 | v5.0 six workstreams: 28-source deep-research, Rough-Path Log-Signatures, STM32H7 C++20 zero-copy ring buffer |
| `5197728e-008` | 2026-11-06 | Single-threaded semantic data-truth overhaul, Wave 13, 19-rule honesty doctrine, verified 15-game Week 9 slate |
| `7e56c7e6-8eb` | 2026-11-19 | Track A JuliaCarleman 49/49; Track B1 Sentry exporter, Fish Audio, fleet monitor; Track B2 four gaps |
| `8778536e-cf4` | 2026-11-07 | 35,119-item corpus, 21,419 equations (L01..L26), 3,152-situational benchmark, Quad-Frontier Sovereign Spine |
| `9a860471-40c` | 2026-11-08 | 11:17 AM CST Step 1-6 receipt, full 360 board, player pool, DFS, $25 rolling-wave bankroll |
| `ce0b41e4-e6b` | 2026-11-15 | Week 10 dual-lock: Lock 1 `ee96a5b4c`, Lock 2 10:32 AM inactives + vacated-volume/trench DFS conservation |
| `ec6844b3-afe` | 2026-11-04 | Sentry Startups $5k credit onboarding, Sentry MCP, AI Agent Monitoring integration, remote push |

## RC1–RC13 doctrine (extracted from `1ea36dfd`, TNF postmortem)

Provenance: `tnf_w11_postmortem_and_calibration_overhaul_plan.md`, 75,190 B.
Diagnosis basis: Week 10 all 14 games + Week 11 TNF `IND 3 @ HOU 26`. Published
props went `27-52-0` (34.2%), SGPs `0-8` (0%); macro game lines `7-3` (70%) and
DFS `6/7` beats. The split is the point: the game-level engine worked, the prop
and portfolio layers had systematic defects.

1. RC1/RC8: debias JEV play-calling menu skew, eliminate single-trajectory
   snowball drift, add progressive blowout clock-kill.
2. RC2: rebuild IDP tackle conservation from opponent rush/completion plays;
   add `ROLE_SURGE_DIVERGENCE_TRAP`.
3. RC3: replace single-play `p88` longest heuristic with exact N-trial extreme
   value order statistics.
4. RC4: replace continuous Beta 1Q/1H splits with discrete zero-inflated
   compound Poisson-Gamma quarter draws.
5. RC5: conserve team receptions and rushing TDs; cap situational usage.
6. RC6: repair `over_american`/`over_odds` schema, wire Prop Sniper Gate and
   +/-15% model-drift circuit breaker; Stage-5 fail-closed and unbypassable.
7. RC7: 10k-world correlated card optimization, Baker-McHale Kelly caps, DFS
   zero-snap CPT bans.
8. RC10: fix QB mobility floor, kneeldown negative yards, delete residual
   +5.9 Gamma / poisson(1.4) QB rushing corruption.
9. RC11: unbreakable T-75m pre-kickoff active-roster and QB1 cross-check gate;
   no premature Thu-Sat roster deletion.
10. RC12: joint QB pass_att/pass_comp/pass_yds coherence; block contradictory
    same-QB volume bets.
11. RC13: hard SGP quarantine and exact-copula two-sided book pricing gate.
12. RC9: zero-hindsight multi-week regression replay gate, dated forensic doc,
    trainer lessons feed.

Doctrine text worth keeping: 100% NFL accuracy is mathematically impossible;
the goal is eliminating preventable systematic bugs, OOS ECE <= 0.035 per
released family, and 58-68%+ hit rate on selective uncorrelated two-sided-priced
plays with strict PASS discipline. That is the standard the receptions work
this week was held to (isotonic was rejected, not shipped, when OOF Brier rose).

## G1-G5 gaps, then vs verified now

From `vercel_env_and_remaining_gaps_master_plan.md` (11,276 B, 2026-11-20).

- G1 Week 11 slate pre-overhaul: **stale**. Week 11 is settled; Week 12 is live.
  No action.
- G2 11/18 prop families quarantined: **still discipline, partly advanced**.
  `calibrate_360_prop_families_walkforward.py` (61,547 B) is live. This cycle
  added 361 walk-forward receptions pairs (n=358 floor cleared) and correctly
  refused to ship an isotonic map that degraded OOF Brier 0.250474 -> 0.282255.
- G3 extra sports `n_oos = 0`: **closed for NHL, open for NBA**. Ran
  `train_multisport_nhl_nba_walkforward.py --fetch-live`:
  NHL n=2871, Brier 0.24051 vs market 0.24842, logloss 0.67365, ECE 0.01337,
  winner accuracy 0.5737, MoneyPuck feed `live`. NBA n=0. Both correctly stay
  TIER_B because no posted two-sided closing odds exist; `publish_official_picks_allowed=false`.
- G4 daily audio/Telegram runner: **present** at
  `scripts/ops/run_daily_multisport_audio_and_telegram_drop.py` (8,498 B,
  2026-11-29). No live end-to-end smoke receipt found this cycle.
- G5 stale `.next`: `apps/web/.next` still exists locally. Not removed (untracked
  build artifact; deletion is a destructive action deferred to owner).

## Owner-only items surfaced by these artifacts

Vercel Production (`pick-pilot-s-projects/sports-web`) still needs the 8 ready
env vars from Table A of the plan, including the two Whop checkout URLs. Do not
put their values in chat or a repo. The full list is in the source doc at
`1ea36dfd/vercel_env_and_remaining_gaps_master_plan.md`.
