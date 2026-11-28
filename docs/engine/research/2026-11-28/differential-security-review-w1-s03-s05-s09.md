# Differential Security & Blast-Radius Review - w1-s03, w1-s05, w1-s09 (2026-11-28)

Methodology: `differential-review` (`SKILL.md` Phases 0-6: Risk Triage, Git History/Blame Context, Test Coverage, Quantitative Blast Radius, Attacker Modeling, Remediation Proof).
Repository: `Beexly/Sports` (`feat/offer-economics`, PR `#1311` vs `origin/main` `a3b722489`).

---

## 1. Phase 0-3 Triage & Quantitative Blast-Radius Matrix

Codebase size: `LARGE` (`200+` files across `apps/web`, `packages/*`, `gse-ml-service`, `scripts/*`). Strategy: `SURGICAL` on all auth, token-verification, sidecar-proxy, health-disclosure, and referral anti-fraud boundaries, with full transitive caller enumeration on high-risk endpoints.

| Step | Surface / Module | Risk | Direct + Transitive Callers (`rg -l`) | Test Suite Coverage |
|---|---|---|---|---|
| `w1-s03` (`S1`) | `apps/web/app/api/ingest/route.ts`, `apps/web/lib/ingest/index.ts` | **HIGH** (Bearer auth, cron/Neon sleep gate) | `3` files (`/api/ingest`, `runPack`) | `__tests__/intel-and-ingest-routes.test.ts` |
| `w1-s03` (`S2`) | `apps/web/middleware.ts` (`PROTECTED_ROUTES`: `/dashboard`, `/admin`, `/cockpit`, `/account`) | **HIGH** (Edge auth boundary, HTML `307` vs API `401`) | `5` files (`PROTECTED_ROUTES` + all admin/account pages) | `__tests__/middleware-contract.test.ts` (`9` tests) |
| `w1-s03` (`S4`) | `apps/web/app/api/health/route.ts`, `apps/web/lib/health/health-disclosure.ts` | **HIGH** (Public uptime contract + ops probes) | `44` files (`/api/health`), `3` files (`redactHealthChecks`) | `__tests__/health-disclosure.test.ts` (`18` tests), `__tests__/prod-probe-script.test.ts` (`15` tests) |
| `w1-s05` | `gse-ml-service/app/models/pricing.py`, `app/main.py`, `apps/web/app/api/intel/edge/route.ts`, `apps/web/app/api/intel/[sport]/route.ts`, `apps/web/lib/intel/bundle-data.ts` | **HIGH** (External ML sidecar proxy, Kelly sizing, consensus isolation) | `3` files (`/price/quote`), `11` files (`remote-model-client`), `21` files (`/api/intel*`) | `gse-ml-service/app/tests/test_pricing_api.py` (`18` tests), `__tests__/intel-edge-live-sidecar.test.ts`, `__tests__/intel-and-ingest-routes.test.ts` |
| `w1-s09` | `apps/web/lib/referrals/referral-ladder.ts`, `apps/web/app/api/referrals/route.ts`, `/tools/promo-ev`, `/rewards` | **HIGH** (Store-credit value minting, IP velocity, FTC 16 CFR Part 255) | `4` files (`referral-ladder`), `3` files (`/api/referrals`), `4` files (`estimateOfferEv`) | `__tests__/referral-and-promo-tools.test.ts` (`6` tests), `scripts/guardrails/client-ip-boundary.mjs` |

---

## 2. Concrete Adversarial Findings, Exploit Scenarios & Remediations

### 2.1 `w1-s03` (`GSE_FIXES` S1, S2, S4)

1. **Finding S1-A (Timing Leak, Missing Secret Fail-Open Risk & Neon Sleep Wakeup in `POST /api/ingest`):**
   - *Attack scenario:* Variable-length `Buffer.byteLength` early return in bearer comparison leaks secret length via response timing; unconfigured `INGEST_TOKEN`/`CRON_SECRET` returned `401` instead of `503`; cron hits between `08:30-12:30 UTC` (`02:30-06:30 CT`) violated Neon Sleep Window law.
   - *Remediation (`apps/web/app/api/ingest/route.ts:18-92`):* Replaced raw byte comparison with fixed 32-byte SHA-256 digest `timingSafeEqual(sha256(provided), sha256(secret))`, returned `503` when unconfigured or when `isNeonSleepWindowUtc()` is active, and returned `422` on missing/unknown `pack`.
2. **Finding S2-A (Browser Navigation Regression on Protected Surfaces in `middleware.ts`):**
   - *Attack / Regression scenario:* Returning unconditional `401` JSON to `Accept: text/html` browser navigations broke human sign-in redirects to `/auth/signin?callbackUrl=...`.
   - *Remediation (`apps/web/middleware.ts:108-140`):* Preserved `307` redirect when `Accept` contains `text/html` or `Sec-Fetch-Mode: navigate`, while serving `401` JSON + `WWW-Authenticate: Bearer realm="GSE Protected Surface"` + `Cache-Control: no-store` to non-HTML API/CLI probes.
3. **Finding S4-A (`?detail=full` Anonymous Timestamp Leak + Ops Probe Blast Radius across 44 Callers):**
   - *Attack & Blast-Radius scenario:* Anonymous `?detail=full` previously leaked `lastSuccessAt`, `ageMinutes`, and `observedAt`, allowing scrapers to time cache refreshes. Gating `?detail=full` behind `INGEST_TOKEN` / `CRON_SECRET` / operator session closed the leak, but broke unauthenticated callers in `scripts/prod-probe.mjs:200,338` and `scripts/ops/impeccable-probe.mjs:51,156`.
   - *Remediation (`apps/web/app/api/health/route.ts:107-112`, `scripts/prod-probe.mjs:24,35-42,206,343-348`, `scripts/ops/impeccable-probe.mjs:51-53,152-163`, `apps/web/lib/health/health-disclosure.ts:42-48`):* Both ops probes now send `Authorization: Bearer <INGEST_TOKEN|CRON_SECRET>` (or `ADMIN_COOKIE`) on `/api/health?detail=full` and gracefully honor `detail === "public"` (`checks.ingestion.status === "ok"`) when run anonymously without secrets.

### 2.2 `w1-s05` (`gse-ml-service` Pricing Desk + `/api/intel/edge` + `/api/intel/[sport]`)

1. **Finding S5-A (Empty-Slate `200` Cache Poisoning When Pricing Sidecar Is Down):**
   - *Attack / Failure scenario:* Calling `GET /api/intel/edge?sport=mlb` (`0` rows) while `gse-ml-service` was down skipped `fetch` when `tasks.length === 0` and returned `200` with `Cache-Control: public, s-maxage=60` instead of `503`.
   - *Remediation (`apps/web/app/api/intel/edge/route.ts:258-274,408-411`):* Added `probeSidecarAliveOrFailClosed(sidecarBaseUrl)` when `tasks.length === 0`, guaranteeing strict `503` + `Cache-Control: no-store` whenever `gse-ml-service` is unreachable.
2. **Finding S5-B (Unthrottled `POST /api/intel/edge` Fanout & Stale `/api/packages/unlock` Baseline Entry):**
   - *Attack scenario:* `POST /api/intel/edge` (`50 rows * 25 books` sidecar fanout) initially lacked per-IP rate limiting, and `scripts/guardrails/api-route-boundary.baseline.json` retained stale `/api/packages/unlock` without documenting the public-by-design rationale (`TASK-108` unauthenticated `curl` contract) for `/api/intel/edge` and `/api/intel/{sport}`.
   - *Remediation (`apps/web/app/api/intel/edge/route.ts:1-6,514,566`, `apps/web/app/api/intel/[sport]/route.ts:1-6,21`, `scripts/guardrails/api-route-boundary.baseline.json:2-3`):* Enforced `consumeRateLimit` + `clientIp(req)` (`120/min` GET, `20/min` POST), `50`-row x `25`-book caps, `8x` bounded sidecar concurrency, and `5s` `AbortController` timeouts; shrunk `/api/packages/unlock` out of `api-route-boundary.baseline.json` and documented both public-by-design routes (`count: 69`, matching the `2026-11-21` `/api/proof/ots` and `2026-11-23` `/api/context` entries without spoofing `GUARD_PATTERNS`).
3. **Finding S5-C (Canonical `money_pct`/`ticket_pct` Drop, Out-of-Range `moneyGap` Clamping, and `limit_usd <= 0` Kelly):**
   - *Remediation (`apps/web/app/api/intel/edge/route.ts:219-247,275-283`, `apps/web/lib/intel/bundle-data.ts:160-163,225`, `gse-ml-service/app/models/pricing.py:139-147,175-176`):* Parsed and forwarded canonical `money_pct` + `ticket_pct`, rejected `|moneyGap| > 100` (`400`), propagated `money_gap` from tracked `crossbook_edges.csv`, and returned `0.0` Kelly on `limit_usd <= 0` (`ValueError` in `quote_market`). Confirmed `returns_probability: False` and zero top-level `"probability"` key so `packages/prediction-engine/src/ensemble/remote-model-client.ts` (`11` callers) never ingests pricing quotes into model consensus.

### 2.3 `w1-s09` (`/tools/promo-ev`, `/rewards`, `referral-ladder.ts`, `/api/referrals`)

1. **Finding S9-A (Leftmost `X-Forwarded-For` Spoofing Regression & `client-ip-boundary` Violation):**
   - *Git Blame Context:* `apps/web/lib/api/rate-limit.ts:86-109` explicitly banned reading `req.headers.get("x-forwarded-for").split(",")[0]` because attackers forge leftmost `X-Forwarded-For` entries to mint unlimited IP buckets. `apps/web/app/api/referrals/route.ts:14-15` re-introduced leftmost header parsing and broke `scripts/guardrails/client-ip-boundary.mjs`.
   - *Remediation (`apps/web/app/api/referrals/route.ts:3,65,118`):* Replaced custom header parsing with `clientIp(req)` + `consumeRateLimit` from `@/lib/api/rate-limit`. `client-ip-boundary.mjs` exits `0`.
2. **Finding S9-B (Global Server-IP Bucket Collision on `CRON_SECRET` Double-Opt-In Callbacks):**
   - *Attack / Denial-of-Service scenario:* Signed-in member invites returned early before storing client IP metadata, while server-to-server `CRON_SECRET` confirmations hashed the cron worker's own IP, blocking all global referrals site-wide after 3 confirmations in 24h.
   - *Remediation (`apps/web/lib/referrals/referral-ladder.ts:173-209`, `apps/web/app/api/referrals/route.ts:106-119`):* Persisted pending invite `clientIp(req)` hashes in `pendingInvites` keyed by canonical referee email and resolved `explicitRefereeIpHash ?? pendingIpHashFor(refereeEmail)` on `CRON_SECRET` confirmations. Verified in `__tests__/referral-and-promo-tools.test.ts` that 4 distinct referrers confirming from the same `10.0.0.5` cron worker IP all succeed, while 4 invites from a single client IP (`198.51.100.99`) with forged leftmost `X-Forwarded-For` headers are blocked on the 4th attempt (`ip_velocity_cap_exceeded`).
