# GSE Repo Privacy Flip & Cron Migration Checklist (2026-12-06)

- **Repo:** `Beexly/Sports` (currently `PUBLIC` - **DO NOT flip to `PRIVATE`** until Sections 1 and 2 below are complete).
- **Precondition Owner:** Garrett / Founder sign-off after Neon/R2 storage and Cloud Run cron cutover are verified.

---

## 1. Migrate Member Card Storage Off Git (Neon PostgreSQL / Cloudflare R2 + Salted Merkle)

`apps/web/lib/packages/member-sniper-card-server.ts` currently resolves pre-kickoff member payloads from tracked repo JSONs under `data/`:

- `data/published/active_member_delivery_manifest.json`
- `data/published/active_sniper_card.json`
- `data/published/active_member_360_bundle.json`
- `data/published/stage0_truth_active.json`
- `data/engine/sniper_merkle_commitment_latest.json`
- `data/engine/week13_sunday_calibrated_sniper_card_2026_12_06.json`
- `data/engine/week13_sunday_merkle_commitment_2026_12_06.json`
- `data/engine/week13_sunday_snf_mnf_5stage_jev_2026_12_06.json`
- `data/engine/week12_sunday_calibrated_sniper_card_2026_11_29.json`

Required cutover steps:
1. Write sealed member cards, 360 bundles, and manifests to Neon PostgreSQL or private Cloudflare R2 at T-90m / Sunday slate seal instead of committing pre-kickoff payloads to git.
2. Salt Merkle commitment leaves (`SHA-256(salt || canonicalPayload)`) so public proof hashes do not leak plaintext play fields.
3. Update `member-sniper-card-server.ts` to read from Neon/R2 first (with local dev fixture fallback only for tests), then `git rm` committed pre-kickoff pick JSONs and verify Vercel runtime reads cleanly.

---

## 2. Pause or Migrate the 5 Active GitHub Actions Cron Workflows

Flipping `Beexly/Sports` to `PRIVATE` while the 5 active schedules remain enabled (~125+ Linux runner jobs/day) would exhaust the 3,000 min/month private GitHub Actions quota within days:

1. `.github/workflows/ev-live-snapshot-publisher.yml` (`*/12 16-23,0-5 * * *` and `0 13-15,6-7 * * *`, ~75 runs/day)
2. `.github/workflows/nba-pinnacle-487-paper-loop.yml` (`*/10 22-23,0-4 * * *` and `25 7 * * *`, ~43 runs/day)
3. `.github/workflows/nfl-nba-hands-off-automation.yml` (`0 13,14,16 * * *`, `0 20 * * 5`, `0 22 * * 1,4`, `30 22 * * *`, ~4-5 runs/day)
4. `.github/workflows/nba-daily-slate-refresh.yml` (`0 14,18,22,2 * * *`, 4 runs/day)
5. `.github/workflows/self-site-security-audit.yml` (`0 14 * * 1`, 1 run/week)

Required cutover steps:
1. Move those 5 schedules to GCP `galaxysportsedge` Cloud Run Jobs / Cloud Scheduler (or Cloudflare Workers / Vercel Crons outside the `08:30-12:30 UTC` Neon sleep window).
2. Comment out `schedule:` in all 5 workflow files while keeping `workflow_dispatch:` for manual ops runs.
3. Verify Vercel Git integration access on private repo, then execute:
   `gh repo edit Beexly/Sports --visibility private --accept-visibility-change-consequences`
