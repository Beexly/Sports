# Week 12 Black Friday Red Team Audit & Handoff Remediation Log (2026-11-27)

## 1. Summary of 5-Cell Red Team + External Handoff Audits

Executed across five internal Red Team cells plus external security/product audit findings (`beexly-audit/FINDINGS.md` `S1..S7`, `0001-hardening.patch`, and `deep/H/BACKLOG.md` Tier-1 gaps) prior to the `DEN @ PIT` `2:00 PM CT` kickoff.

## 2. Verified Engine & Roster Fixes

- **Stage-0 Active Roster & Gameday Inactives Synchronization:**
  - Verified live `ESPN summary?event=401873083` alongside `teams/7/roster` (`DEN`) and `teams/23/roster` (`PIT`) at `13:28 CT`.
  - Confirmed OUT/SUSP/IR: `Alex Highsmith` (PIT OUT), `Cole Holcomb` (PIT OUT, downgraded `2026-11-27T01:54Z`), `Taylor Rapp` (DEN OUT, quadriceps), `J.K. Dobbins` (DEN SUSP), `Mason McCormick` / `Gennings Dunker` / `Ben Skowronek` (PIT IR), `Jonah Elliss` / `Sai'vion Jones` (DEN IR).
  - Confirmed ACTIVE: `Tyler Badie` (DEN RB), `Pat Bryant` (DEN WR), `Michael Pittman Jr.` (PIT WR), `DeShon Elliott` (PIT S), `Nick Herbig` (PIT LB), `Bo Nix` (DEN QB), `Mason Rudolph` (PIT QB).
  - Fixed `_normalize_team_abbr` in `scripts/ops/enforce_stage0_roster_and_board_allowlist.py` (`r_tm not in (away, home)`) so cross-game IR returnees never leak across matchups (`KeyError: 'HOU'` eliminated).
- **Connected Workflow & Zero-Book Simulation Alignment:**
  - Fixed `NameError: name 'away_qb_tier' is not defined` in `scripts/ops/gse_connected_game_workflow.py:5498` (`run_stage2_jev_spine_and_10k_world_simulation`) via local `_qb_shock_flags_s2` inspection on `_tsig["flags"]`.
  - Wired `evaluate_slate_360_full_markets.py` to execute `simulate_pure_coach_first_matchup(v61_tensor_coach_first)`, enforce `qb_rush_micro_under_ban` and `binary_int_ban`, and audit conservation (`other_depth_rec_yds` / `other_depth_rush_yds` residual bins).
  - Updated `tests/models/test_sovereign_v61_true_coach_first_zero_book.py` for Nov 26/27 W11 PBP weights and `shutil.which("npx")`.
  - Rebuilt live `data/engine/jev_full_game_spine_den_pit_week12.json` (`168` snaps, `Bo Nix` vs `Mason Rudolph`, `36F / 17 mph SW / 81-84% Rain`) and ran `6` rounds (`60,000` worlds / `8,021,814` snaps -> `Total 34.43`, `PIT +7.01`, Stage-5 `Under 37.5` `72/100` `PLAY`).

## 3. External Security & Storefront Fixes (`S1..S7` + Tier-1 Route Closures)

- **`S1` Checkout Reason Propagation:** `two-door-checkout.tsx` and `paywall-reveal-card.tsx` read `data.message || data.reason || data.error`; `POST /api/packages/checkout` returns `error` alongside `reason` on `503` responses, and `GET /api/checkout` returns `405`.
- **`S2` `/go/[slug]` Normalization & Attribution:** Lowercases and trims `slug` (`DRAFTKINGS -> draftkings`), preserves safe attribution parameters (`src`, `utm_*`), and logs `?from=` on `/promotions` fallback.
- **`S3` `/api/og` Surface Allowlist:** Validates `?page=` against `SURFACE_COPY` keys (`home`, `ev`, `packages`, `pricing`, `picks`, `record`), returning `404` (`Cache-Control: public, max-age=60`) on unknown values instead of caching poisoned keys for 1 year.
- **`S4` `/api/health` Contract Verified:** Allowlist redaction (`health-disclosure.test.ts` `17/17`, `health-route.test.ts` `18/18`) withholds internal reasons/graph/liveness anonymously while preserving public scalar uptime fields for probes.
- **`S5` & `S6` Rate Limiting + Allowlisted CORS:** Replaced wildcard `*` on `/api/packages/checkout` and added allowlisted origin CORS (`galaxysportsedge.com` + `www.galaxysportsedge.com`, `Vary: Origin, Cookie`) + `OPTIONS` on `/api/packages/unlock`; added sliding-window IP rate limit (`20 req / 60s` -> `429 Retry-After: 60`) on `POST /api/packages/checkout` via `@/lib/api/rate-limit`.
- **`S7` & Tier-1 Route Gaps (`deep/H/BACKLOG.md`):**
  - Enabled `dangerouslyAllowSVG: true` with sandboxed CSP (`script-src 'none'`) in `apps/web/next.config.mjs` so `/_next/image?url=%2Flogo.svg` succeeds cleanly.
  - Created `apps/web/app/manifest.ts` (`/manifest.webmanifest` -> `200`).
  - Added `/account -> /dashboard` (`app/account/page.tsx`) and redirects for `/injuries`, `/injury-report` -> `/stats/injuries`, `/depth-chart` -> `/stats/depth`, `/movement` -> `/tools/line-movement`, `/boosts` -> `/promotions`.
  - Fixed PostHog token typo (`...Fx6D4y... -> ...FxGD4y...`) and normalized `/ingest` fallback, removed non-prod Whop HMAC bypass and unknown-product entitlement escalation, converted stats/fantasy `%` confidence strings to `XX/100`, stripped internal pipeline math jargon across `/status`, `/benchmarks`, `/data-policy`, `/ev`, `/record`, `/matchups`, `/tools`, and `/llms.txt`.

## 4. Compliance & Scope Exclusions Verified

- **Hard Security Boundary:** Explicitly refused and excluded all `snapapi/*` and `skills/snapchat-attestation-login/*` artifacts (off-device client attestation, captured tokens/sessions, WebLogin probing) and excluded any cookie-bypass or APK reverse-engineering helpers.
- **Clearance Registry & Polymarket Hold:** `kalshi-public` and `polymarket-gamma` remain strictly `cleared: false` in `apps/web/lib/data-sources/source-router.ts` (`npm run agent:eval` `53/53`).
