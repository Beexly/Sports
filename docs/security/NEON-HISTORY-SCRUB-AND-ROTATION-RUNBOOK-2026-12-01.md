# Neon Credential Scrub, GitGuardian Audit & Rotation Runbook (2026-12-01)

Generated during `feat/antigravity-full-rollout-2026-12-01` security remediation. Zero secret values appear in this document.

---

## 1. Status of Named Paths & Additional `origin/main` Findings

| Path | Tracked on `origin/main`? | Finding | Action Taken in Branch |
|---|---|---|---|
| `.agents/teamwork/explorer_survey_1/BRIEFING.md` | No (historical commit only) | Present in git history only; untracked on `origin/main` | Added `.agents/teamwork/**/BRIEFING.md` to `.gitignore`; history-scrub recipe below |
| `docs/research/2026-09-25/HANDOFF-CONTINUE-WIRING-2.md` | No (moved to `docs/dfs/research/2026-09-25/`) | Old path only in git history | Covered by `git-filter-repo` history-scrub recipe |
| `docs/dfs/research/2026-09-25/HANDOFF-CONTINUE-WIRING-2.md` | **Yes** | Line 232 contained live `postgresql://...@ep-summer-moon-apv5ccys-pooler.c-7.us-east-1.aws.neon.tech/neondb` URI | **Scrubbed** to `postgresql://<REDACTED_NEON_CREDENTIALS>@ep-summer-moon-apv5ccys-pooler...` |
| `brain/mind_muse_dist10_09.jsonl` | No (historical commit only) | Present in git history only; untracked on `origin/main` | Added `brain/mind_*.jsonl` to `.gitignore`; history-scrub recipe below |
| `brain/mind_knowledge_u_12_drive_04.jsonl` | No (historical commit only) | Present in git history only; untracked on `origin/main` | Added `brain/mind_*.jsonl` to `.gitignore`; history-scrub recipe below |
| `brain/feeds/2026-11-14/arxiv_sovereign_and_shard_b_trainer_feed_part02.jsonl` | **Yes** (discovered via `git grep`) | Lines 827, 830 contained `npg_*` 16-char tokens; lines 20002-20005 contained 12 `iss: NFL` HS256 JWTs | **Scrubbed** all `npg_*` -> `npg_<REDACTED>` and JWTs -> `<REDACTED_JWT>` |
| `foundry/artifacts/primitives/3f00e90417a8272a.json` | **Yes** (discovered via `git grep`) | Lines 20, 72 contained `npg_*` 16-char tokens | **Scrubbed** all `npg_*` -> `npg_<REDACTED>` |
| `docs/ops/worktree-archive-2026-10-25/calib-boundary.diff` | Yes | Gitleaks flagged lines 4972, 33661, 79672, 79684, 79685, 418841, 418848, 605653 | **Verified benign test fixtures** (`127.0.0.1:5433`, `ep-x-pooler.neon.tech/db`, `ep-cool-name-123456...`, synthetic `sk_live_51Abcd...`) |

---

## 2. GitGuardian Commit Inspection (`2308a00`, `e2a8e4c`, `ebf0bf6`)

All three commits landed on `2026-11-28` on `origin/main`:

1. **`2308a000` (`fix(redteam): remediate Round-3 adversarial findings...`)**: Modified `apps/web/__tests__/health-disclosure.test.ts`, `intel-and-ingest-routes.test.ts`, `middleware-contract.test.ts`, `promotion-offer-economics.test.ts`, `referral-and-promo-tools.test.ts`, and API routes. The JWT hit (`middleware-contract.test.ts:114`) is an RFC 7516 JWE/JWT test vector, not a production credential.
2. **`e2a8e4cf` (`fix(redteam): remediate v3 Round-1 refuter catches...`)**: Modified `apps/web/__tests__/middleware-contract.test.ts`, `referral-and-promo-tools.test.ts`, `apps/web/app/api/referrals/route.ts`, `lib/promotions/economics.ts`, and `docs/.../w1-s04-offer-economics.md`. High-entropy strings in test vectors are deterministic unit-test fixtures (`RFC7516 alg=dir JWE`).
3. **`ebf0bf65` (`feat(firewall,storefront,ops): close CF-02/09/17/18/21/29...`)**: Removed GSI telemetry pages (`cockpit/gsi-telemetry/page.tsx`, `braid-visualization-mesh.tsx`) and updated `config/opencodereview_rule.json`, `.opencodereview/rule.json`, and audit JSONs. Password/pattern strings flagged in audit diffs should be treated as rotated-out legacy references once Neon password rotation completes.

---

## 3. Safe Backup-Verified Git History Scrub Plan (`git-filter-repo`)

**Do NOT rewrite `origin/main` while PRs #1313-#1316 and parallel worktrees are open.** Once PRs merge and parallel worktrees are quiescent, execute from a fresh mirror clone:

```powershell
# 1. Create a verified mirror backup before any rewrite
git clone --mirror https://github.com/Beexly/Sports.git C:\temp\Sports-pre-scrub-backup.git
git clone --mirror https://github.com/Beexly/Sports.git C:\temp\Sports-scrub.git
cd C:\temp\Sports-scrub.git

# 2. Prepare expressions.txt (outside repo, never committed!) containing literal leaked strings -> <REDACTED>
# Example regex replacement file for git-filter-repo --replace-text:
#   regex:postgresql://[^:\s/@"']+:(?:npg_)?[^@\s"']+@ep-summer-moon[^\s"']*==>postgresql://<REDACTED_NEON_URL>
#   regex:npg_[A-Za-z0-9]{10,}==>npg_<REDACTED>

python -m pip install --user git-filter-repo
git filter-repo --replace-text C:\temp\expressions.txt --force

# 3. Verify zero hits remain in rewritten history before pushing
gitleaks git --config .gitleaks.toml --redact --exit-code 1 .

# 4. Push to a backup-verified branch first, inspect diff, then coordinate force-push to main
git remote add origin https://github.com/Beexly/Sports.git
git push origin --all --force-with-lease
```

---

## 4. Neon Password Rotation & Propagation Checklist (Owner Execution)

Neon project verified via `neonctl`:
- **Org**: `org-floral-star-55015944` (`PickPilot's projects`)
- **Project**: `summer-brook-99380762` (`gse-postgres`, `aws-us-east-1`)
- **Primary Branch**: `br-green-leaf-apdgksoe` (`main`)
- **Endpoint**: `ep-summer-moon-apv5ccys`

Steps (run atomically so production `sports-web` and `gse-data-refresh` have zero downtime):
1. Open [Neon Console](https://console.neon.tech) -> Project `summer-brook-99380762` -> Roles -> Reset password for the app role (or via `neonctl roles reset-password <role> --project-id summer-brook-99380762`).
2. Update Vercel (`sports-web`, `vercel whoami` confirmed `beexly`):
   - `vercel env rm DATABASE_URL production && vercel env add DATABASE_URL production`
   - Repeat for `DIRECT_URL` / `NEON_DATABASE_URL` if configured, then trigger redeploy.
3. Update Cloudflare Worker (`gse-data-refresh`):
   - `npx wrangler secret put DATABASE_URL --name gse-data-refresh`
4. Update local `.env` / `.env.local` (never committed) and verify read-only connectivity:
   - `neonctl connection-string --project-id summer-brook-99380762 --role-name hermes_ro` -> `psql` `SELECT 1;`

---

## 5. Anthropic `omniroute` Key Audit (Dec 4, 2026 Cutoff)

- Target key ID: `apikey_014g6uV6phERr85ApjUreN8r` (under "G's Individual Org", expires **Fri, Dec 4, 2026 UTC**).
- Local scan across `Sports`, `OmniRoute`, `agent-bus`, `gse-ml-service`, `gsi-research`, `galaxy-math-core`, and Hermes configs found **0 hardcoded occurrences** of `apikey_014g6uV6phERr85ApjUreN8r`.
- In `C:\Users\Garrett\AppData\Local\hermes\.env`: `ANTHROPIC_API_KEY` and `ANTHROPIC_TOKEN` are **commented out** (`#ANTHROPIC_API_KEY`, `#OMNIROUTE_API_KEY`); `auth.json` suppresses `env:ANTHROPIC_API_KEY`.
- **Owner Action (before Dec 4)**: If any external Vercel/Cloudflare/GitHub Actions secret still holds the `omniroute` Anthropic key, generate a replacement key at [Anthropic Console](https://console.anthropic.com) and rotate it in that runtime secret store.

---

## 6. SafeMCP & `.mcp.json` Verification

- Pinned `@playwright/mcp@latest` -> `@playwright/mcp@0.0.86` in `.mcp.json`.
- `safemcp scan -d . --json --fail-on medium` exited `0` (`critical: 0, high: 0, medium: 0, low: 0`, `score: 100`, `10` servers).
- `safemcp scan -d C:\Users\Garrett\agent-bus --json --fail-on medium` exited `0`.

---

## 7. Verification Log & X OAuth2 Credential Scrub (2026-12-01)

- **Scrubbed `scripts/oauth2_pkce_post.js`**: Replaced hardcoded X OAuth2 `CLIENT_ID` / `CLIENT_SECRET` with fail-closed `process.env.X_OAUTH2_CLIENT_ID` / `process.env.X_OAUTH2_CLIENT_SECRET` env lookups.
- **`secret-scan.mjs --all`**: Exited `0` across `80,661` tracked files (`62` files `>2MB` skipped); zero live secrets detected.
- **`gse-appsec-and-cdn-monitor.test.mjs`**: Added `/infra/security/` to sparse checkout; passed `2/2` (`exit 0`).
- **`gitleaks` Audit**:
  - `docs/dfs/research/2026-09-25`, `foundry/artifacts/primitives`, and `scripts/oauth2_pkce_post.js`: `0` leaks (`exit 0`).
  - Whole-tree `--no-git` scan (`2,847` findings) confirmed `2,699` benign `corpus_key`/`stat_key`/`dedupe_key` strings in `scripts/ops/reports`, `43+` archived Oct 25 diff entries in `docs/ops/worktree-archive-2026-10-25/calib-boundary.diff`, `33+` intentional fake test tokens in `apps/web/__tests__/`, and `3` `dedupe_key` lines in `brain/feeds/2026-11-14`.
- **`OmniRoute` Firecrawl `/v2/scrape` Tests**: Re-verified all 4 unit test files (`firecrawl-executor.test.ts`, `executor-firecrawl-fetch.test.ts`, `web-fetch-handler.test.ts`, `provider-validation-webfetch-4401.test.ts`) with `--import tsx/esm` + polyfills: `21/21` passed (`exit 0`).
