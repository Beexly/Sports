# Lessons Learned -- 2026-12-03 TNF Red-Team, Launch Verification & Autonomy Audit

- **Date:** `2026-12-03`
- **Scope:** Week 13 TNF (`KC @ LA`), Production Site (`https://www.galaxysportsedge.com`), Analytics (`PostHog` / `GA4`), Autonomous Loops, Storefront Packs, Pick6 Execution, and Windows Location Diagnostics.
- **Safety:** Pure 7-bit ASCII, zero paid pick leaks, zero banned claims, zero credentials.

---

## 1. Eight Verified Engineering & Operational Lessons From Today

### Lesson 1 -- One-Owner Injury Accounting + IR Recency Cutoffs
- **Root Cause:** Stage 2 (`build_stage2_situational_overlay` in `scripts/ops/run_week13_tnf_kc_la_5stage_jev.py`) previously counted stale historical IR placements already baked into Season + L4 (`Weeks 9-12`) EPA parquets, AND Stage 3B also passed `kc_inj_flags` / `la_inj_flags` into `simulate_matchup_pbp()`, triple-penalizing LA down to `16.28` pts (`35.83` combined total).
- **Fix:** Added `_is_recent_absence()` filtering IR to `date >= "2026-11-18"` (plus current `Out` tags) and passed empty injury flag lists (`[]`, `[]`) to `simulate_matchup_pbp()` when Stage 2 owns `combined_load_bearing_priors`.
- **Measured Impact:** LA projected mean recovered `16.28 -> 19.35`, combined total `35.83 -> 41.87`, eliminating artificial Under edges across Total (`PASS` `-0.95pct` EV) and Kicker PATs.

### Lesson 2 -- Always Cross-Check `stats_player_week_2026.parquet` Before Trusting Role Shares
- **Root Cause:** Unconstrained Sinkhorn allocation + generic catch boosts gave TE2/slot roles inflated shares (`Tyler Higbee 23.6pct`) while a hardcoded `48/48` LA backfield split predicted `11.6` carries (`UNDER 15.5`) for RB1.
- **Primary Data Reality (`Weeks 8-12`):** `Tyler Higbee` logged `1, 3, 1, 1` catches (`42.9pct` catch rate, `14-17` yds), while `Blake Corum` logged `17` carries (W10) and `32` carries (W12).
- **Guardrail:** Re-anchor target/carry splits directly to recent `stats_player_week_2026.parquet` usage, keep DuckDB player queries strictly team-filtered (`Byron Young` exists on both LA and PHI), and audit top plays against game logs before release.

### Lesson 3 -- Aggregate Across All Receivers for QB `longest_pass` & Discretize Quarter/Half Scoring
- **Root Cause (QB Longest Completion):** Pulling `home_wr1_longest_rec * 1.12` underestimated team max completion distance (`14.9y` median vs `31.5` line). Fix: `np.maximum.reduce` across all active team receivers (`Stafford` median corrected to `37.8y`).
- **Root Cause (Quarters/Halves):** Continuous fractional quarter scores (`q10 = 2.1`) made `score > 0` evaluate true ~`99pct` of the time, creating fake `+168.6pct` EV on quarter props. Fix: `_split_quarters_discrete()` splits conserved team TDs and FGs via multinomial draws (`{0, 3, 6, 7...}`), reducing inflated Quarter plays from `23/24` down to `7/24`.

### Lesson 4 -- Live 90-Minute Inactives Beat Static Averages Immediately Pre-Kickoff
- **Observed (`18:10 CT` ESPN Summary):** Chiefs ruled `Out` a 3rd offensive lineman (`Joshua Ezeudu`, joining `Jaylon Moore` and `Trey Smith`) and both interior DTs (`Peter Woods`, `Omarr Norman-Lott`), while Rams ruled `Out` `C Coleman Shelton` plus DL depth.
- **Decision Impact:** Two KC DTs out directly strengthens `Corum` rushing upside, while 3 KC OL out against `Myles Garrett` invalidates fading Mahomes rushing yards despite historical scramble averages. Always re-run or apply final injury overrides inside the 90-minute window.

### Lesson 5 -- Atomic Storefront Pack Sync + `git add --sparse` Discipline
- **Root Cause 1:** `data/published/active_member_delivery_manifest.json` pointed to `week13_tnf_merkle_commitment.json` (which did not exist inside the sparse worktree checkout) and froze at stale `20:49:40Z` selections.
- **Root Cause 2:** Plain `git add -- <path>` inside a sparse worktree silently ignores files outside the sparse-checkout definition (`docs/...`, `week13_tnf_merkle_commitment.json`).
- **Fix:** Added `_sync_active_storefront_pack_files()` inside `run_week13_tnf_kc_la_5stage_jev.py` so every run atomically refreshes the calibrated card, Merkle commitment, active card, and selection-free manifest; always use `git add --sparse` when staging files outside sparse roots.

### Lesson 6 -- Pick6 Platform Mechanics & Haircut Rules
- **Observed:** Pick6 discounts heavily juiced legs (`-140` to `-165`) down to `0.8x` / `0.9x` payout multipliers (reducing a 4-pick from `10x` to `4.7x`), caps Stat Slices at `$20` cumulative (`$10` 2-pick + `$10` 3-pick), enforces 2+ teams per entry, and allows 1 promo token per slip.
- **Rule Going Forward:** Reserve full `1.0x` and `1.3x` lightning legs for boosted Pick6 entries so `30pct` and `1.3x` promos retain full payout leverage, and avoid repeating the same high-variance leg across multiple tickets.

### Lesson 7 -- Probe Live Production Endpoints Instead of Assuming Telemetry or Cron Health
- **Verified Live Green (`2026-12-04T00:54Z`):**
  - `https://www.galaxysportsedge.com` (`/`, `/packages`, `/ev`, `/record`, `/matchups`, `/api/health`) all return `200 OK`; DB & ingestion health checks pass.
  - Production chunks (`layout-*.js`, `page-*.js`) actively ship a `phc_` PostHog key targeting `https://us.i.posthog.com`, and HTML serves GA4 `G-X3K91S6GFJ`.
  - `/packages` SSR serves `week: 13`, `sealedMemberCardOfficialPlayCount: 5`, `checkoutEnabled: true`.
- **Caught Live Red Flags (Require Immediate Follow-Up):**
  - `/api/ev` and `/api/ev?sport=NBA` returned `total_edges: 0` (`edges: []`, all 4 sports `0`) live at `00:56:54Z`.
  - GitHub Actions `NBA Pinnacle 487 Paper Loop` failed its last 4 consecutive scheduled runs (`22:21Z`, `22:47Z`, `23:21Z`, `23:46Z`) with zero generated JSON artifacts.

### Lesson 8 -- Windows Personal PC Location Lock & GeoComply Conflict Diagnostics
- **Root Cause:** Leftover privacy-tweak registry values under `HKLM:\SOFTWARE\Policies\Microsoft\Windows\LocationAndSensors` (`DisableLocation = 1`, `DisableWindowsLocationProvider = 1`) trigger Windows "managed by your organization" banners even on non-domain standalone PCs (`AzureAdJoined: NO`, `DomainJoined: NO`).
- **GeoComply Reality Check:** Removing those keys unlocks Windows Location + Wi-Fi SSID visibility cleanly, while sportsbook `PlayerLocationCheck` still enforces state boundaries (Houston TX blocks DraftKings Sportsbook) and flags running `Tailscale` and `Chrome Remote Desktop Service` (`chromoting`) on allowed DFS/Pick6 apps.

---

## 2. Open Follow-Up Queue With Explicit Owners
- **Motif & Antigravity:**
  1. Investigate why `/api/ev` and `/api/ev?sport=NBA` return `0` live edges in Production despite `/api/health` returning `ok: true`.
  2. Diagnose the 4 consecutive scheduled failures in `NBA Pinnacle 487 Paper Loop` (and review Vercel cron execution vs legacy paused GHA crons).
  3. Update RB `fantasy_pts` `composite_rating` lookup in `intelligence/props/tnf_360_conserved_prop_evaluator.py` so it evaluates against real fantasy points instead of `rec_yds`.
