# Differential Security & Blast-Radius Review - w1-s03, w1-s05, w1-s09 (2026-11-28)

Methodology: `differential-review` (`SKILL.md` Phases 0-6: Risk Triage, Git History/Blame Context, Test Coverage, Quantitative Blast Radius, Attacker Modeling, Remediation Proof, and Coverage Limitations).
Repository: `Beexly/Sports` (`feat/offer-economics`, PR `#1311` vs `origin/main` `a3b722489`).

---

## 1. Phase 0-3 Triage & Quantitative Blast-Radius Matrix

Codebase size: `LARGE` (`200+` files across `apps/web`, `packages/*`, `gse-ml-service`, `scripts/*`). Strategy: `SURGICAL` on all auth, token-verification, sidecar-proxy, health-disclosure, CDN cache-key, and referral anti-fraud boundaries, with full transitive caller enumeration on high-risk endpoints.

| Step | Surface / Module | Risk | Direct + Transitive Callers (`rg -l`) | Test Suite Coverage |
|---|---|---|---|---|
| `w1-s03` (`S1`) | `apps/web/app/api/ingest/route.ts`, `apps/web/lib/ingest/index.ts`, `apps/web/lib/intel/bundle-data.ts` | **HIGH** (Bearer auth, SHA-256 pack manifest receipt, DST-aware Chicago sleep gate) | `3` files (`/api/ingest`, `runPack`) | `__tests__/intel-and-ingest-routes.test.ts` |
| `w1-s03` (`S2`) | `apps/web/middleware.ts` (`PROTECTED_ROUTES`: `/dashboard`, `/admin`, `/cockpit`, `/account`) | **HIGH** (Edge auth boundary, JOSE JWT/UUIDv4 validation, HTML `307` vs API `401`) | `5` files (`PROTECTED_ROUTES` + all admin/account pages) | `__tests__/middleware-contract.test.ts` |
| `w1-s03` (`S4`) | `apps/web/app/api/health/route.ts`, `apps/web/lib/health/health-disclosure.ts` | **HIGH** (Public uptime contract vs `?detail=full` scalar timestamps vs internal operator diagnostics) | `44` files (`/api/health`), `3` files (`redactHealthChecks`) | `__tests__/health-disclosure.test.ts`, `__tests__/prod-probe-script.test.ts` |
| `w1-s05` | `gse-ml-service/app/models/pricing.py`, `app/main.py`, `apps/web/app/api/intel/edge/route.ts`, `apps/web/app/api/intel/[sport]/route.ts`, `apps/web/lib/intel/bundle-data.ts` | **HIGH** (External ML sidecar proxy, API-key verification, CDN `Vary`/private caching, Kelly sizing, consensus isolation) | `3` files (`/price/quote`), `11` files (`remote-model-client`), `21` files (`/api/intel*`) | `gse-ml-service/app/tests/test_pricing_api.py` (`21` tests), `__tests__/intel-edge-live-sidecar.test.ts`, `__tests__/intel-and-ingest-routes.test.ts` |
| `w1-s09` | `apps/web/lib/referrals/referral-ladder.ts`, `apps/web/app/api/referrals/route.ts`, `/tools/promo-ev`, `/rewards` | **HIGH** (Store-credit value minting, `(referrer, referee)`-bound IP velocity + per-IP pending cap, FTC 16 CFR Part 255) | `4` files (`referral-ladder`), `3` files (`/api/referrals`), `4` files (`estimateOfferEv`) | `__tests__/referral-and-promo-tools.test.ts`, `scripts/guardrails/client-ip-boundary.mjs` |

### 1.5 Phase 1 Git History & Blame Context on Baseline Security Surfaces

- `apps/web/middleware.ts` (baseline `a3b95b3b9` / `b7adbce61`): previously performed shallow `Boolean(req.cookies.get(name)?.value)` presence checks and redirected all unauthenticated requests via `307` to `/auth/signin`, while `apps/web/lib/auth.ts:136` configured NextAuth v5 `session: { strategy: "jwt", maxAge: 86400 }`. Removing or loosening `DEV_FAKE_ADMIN` (`b7adbce61`) in production was an explicit red-flag invariant preserved and regression-tested in `__tests__/middleware-contract.test.ts:159-172`.
- `apps/web/app/api/health/route.ts` & `apps/web/lib/health/health-disclosure.ts` (baseline `b7adbce61`): introduced `redactHealthChecks` and `isOperatorCaller`, but conflated `?detail=full` scalar timestamp probes with full operator free-text error disclosure.
- `apps/web/lib/api/rate-limit.ts` (baseline `b7adbce61`): established sanctioned `clientIp(req)` extraction (preferring `x-vercel-forwarded-for` / rightmost trusted proxy hop over spoofable leftmost `x-forwarded-for`), enforced repo-wide by `scripts/guardrails/client-ip-boundary.mjs`.
- `gse-ml-service/app/main.py` (baseline `8d33cdc95`): exposed `/health` and inference endpoints without a stateless `/price/quote` or `/price/period-line` desk.

---

## 2. Concrete Adversarial Findings, Exploit Scenarios & Remediations

### 2.1 `w1-s03` (`GSE_FIXES` S1, S2, S4)

1. **Finding S1-A (Timing Leak, Missing Secret Fail-Open Risk, `?force=1` / Summer CDT Sleep-Window Bypass & Unvalidated Pack Count in `POST /api/ingest`):**
   - *Attack scenario:* An unauthenticated or leaked-token caller probes `Authorization: Bearer ...` byte-by-byte via variable-length string comparison, triggers `POST /api/ingest?pack=core&force=1` at `03:00 America/Chicago` during summer CDT (`08:00 UTC`, which bypassed raw `08:30-12:30 UTC` checks by 30 minutes), or ingests malformed CSV/JSONL rows without invalidating the in-memory feed cache.
   - *Remediation (`apps/web/app/api/ingest/route.ts:29-74`, `apps/web/lib/ingest/index.ts:83-127`, `apps/web/lib/intel/bundle-data.ts:284-335`):* Enforced fixed 32-byte SHA-256 `timingSafeEqual`, unconditional `503` when unconfigured or during `isNeonSleepWindowUtc()` backed by `chicagoWallClock(now)` (`02:30-06:30 America/Chicago` across both CST and CDT, with zero `?force=1` bypass), `422` on missing/unknown `pack`, CSV/JSONL record validation + SHA-256 artefact digesting (`digestBundleArtefact`), `invalidateBundleDataCache()`, and deterministic manifest receipt persistence (`manifestSha256`).
2. **Finding S2-A (Bogus / Arbitrary Session Cookie Acceptance & Browser Navigation vs Probe Split in `middleware.ts`):**
   - *Attack / Regression scenario:* An unauthenticated scanner sends `Accept: application/json` with `Cookie: next-auth.session-token=bogus_session_token_12345` (or a 28-char non-JWT string in production) to `/admin` or `/cockpit`, bypassing the edge `401 + WWW-Authenticate` gate to hit server rendering unnecessarily, while unconditional `401` on `Accept: text/html` would break normal browser login redirects.
   - *Remediation (`apps/web/middleware.ts:46-75,137-180`):* Tightened `isPlausibleSessionCookie` to match `apps/web/lib/auth.ts:136` (`session: { strategy: "jwt" }`): rejects compound bogus/placeholder substrings (`bogus`, `invalid`, `fake`, `dummy`, `placeholder`, `null`, `undefined`, `expired`, `deleted`) in all environments, and in `production` / when `AUTH_SECRET` or `NEXTAUTH_SECRET` is set accepts only structurally valid `3`-part JWS / `5`-part JWE (`eyJ...`, `>= 36` chars) or canonical UUIDv4 tokens, while preserving `307` for HTML navigations and returning `401 + WWW-Authenticate` for non-HTML probes.
3. **Finding S4-A (`?detail=full` Anonymous Timestamp Leak vs Operator Free-Text String Disclosure in `GET /api/health`):**
   - *Attack & Blast-Radius scenario:* Anonymous callers probing `GET /api/health?detail=full` harvest exact cron cadence (`lastSuccessAt`, `ageMinutes`) to time stale-line attacks, while an automated probe presenting `CRON_SECRET` on `?detail=full` receives `detail: "operator"` containing raw internal exception strings in `checks.*.detail`.
   - *Remediation (`apps/web/app/api/health/route.ts:108-196`, `apps/web/lib/health/health-disclosure.ts:83-114`, `scripts/prod-probe.mjs:24,35-42,206,343-348`):* Set `effectiveOperator = operator && !detailFullRequested` so `?detail=full` ALWAYS returns `detail: "full"` (scalar timestamps included, zero free-text operator strings) when authorized and `detail: "public"` when anonymous, while bare `/api/health` preserves internal `detail: "operator"` for `CRON_SECRET`/`ADMIN`.

### 2.2 `w1-s05` (`gse-ml-service` Pricing Desk + `/api/intel/edge` + `/api/intel/[sport]`)

1. **Finding S5-A (Empty-Slate `200` Cache Poisoning When Pricing Sidecar Is Down):**
   - *Attack scenario:* During an outage of `gse-ml-service`, an attacker or crawler requests `GET /api/intel/edge?sport=mlb` (0 active slate rows). Without an active liveness probe on empty slates, the route would return `200 OK` with `Cache-Control: public, s-maxage=60`, poisoning CDN edge caches with a false healthy empty board instead of failing closed with `503`.
   - *Remediation (`apps/web/app/api/intel/edge/route.ts:375-391,520-523`):* Added `probeSidecarAliveOrFailClosed(sidecarBaseUrl)` when `tasks.length === 0`, guaranteeing strict `503` + `Cache-Control: no-store` whenever `gse-ml-service` is unreachable.
2. **Finding S5-B (Missing `Vary` / Shared CDN Cache Poisoning Under `GSE_INTEL_REQUIRE_API_KEY` & `api-route-boundary` Enforcement):**
   - *Attack scenario:* When `GSE_INTEL_REQUIRE_API_KEY="true"` is enabled to gate `/api/intel/edge` or `/api/intel/[sport]`, an authorized caller's `GET` request with `x-api-key` hits Vercel's shared CDN cache; if the response carries `Cache-Control: public, s-maxage=60` without `Vary: Authorization, x-api-key`, subsequent unauthenticated callers receive the cached `200` payload for 60-180s, bypassing the API-key gate completely.
   - *Remediation (`apps/web/app/api/intel/edge/route.ts:29-49,564-623`, `apps/web/app/api/intel/[sport]/route.ts:24-112`, `scripts/guardrails/api-route-boundary.baseline.json:2-3`):* Added timing-safe `verifyApiKey(req)` + `consumeRateLimit(clientIp(req))`, emitted `Vary: "Authorization, x-api-key"` on all `GET` responses, forced `Cache-Control: "private, no-store"` (`cachedSeconds: 0`) whenever `apiKeyAuth.authenticated || GSE_INTEL_REQUIRE_API_KEY === "true"`, and shrunk `api-route-boundary.baseline.json` from `origin/main`'s `68` down to **`67`**.
3. **Finding S5-C (Conflicting Dual-Contract Aliases, Invalid `hold` Clamping, Extreme Odds & Stripped `422` Retry):**
   - *Attack scenario:* A caller submits contradictory dual-contract fields in a single JSON payload (e.g., `postedOdds: 115` alongside `book_price: -150`, or `fairProb: 0.55` alongside `fair: 0.62`, or `money_pct: 70, ticket_pct: 40, moneyGap: -10`, or `hold: 0.85`), exploiting precedence differences between proxy validation and downstream consumers to manufacture phantom `+EV` verdicts or bypass Kelly liquidity caps (`limit_usd`).
   - *Remediation (`gse-ml-service/app/main.py:1428-1485`, `apps/web/app/api/intel/edge/route.ts:110-171,198-335,439-447`):* Added `resolveNonConflictingAlias` rejecting any conflicting non-null camelCase/snake_case alias pair with `400`, rejected conflicting `book_price` vs `posted_odds` / single-sided splits / conflicting `money_gap` in `gse-ml-service` with `422`, enforced `Math.abs(odds) <= 100_000` and `hold in [0, 0.3]`, and removed the legacy stripped-payload retry so `devig_method`, `prob_se`, and `limit_usd` are never silently dropped.

### 2.3 `w1-s09` (`/tools/promo-ev`, `/rewards`, `referral-ladder.ts`, `/api/referrals`)

1. **Finding S9-A (Leftmost `X-Forwarded-For` Spoofing Regression & `client-ip-boundary` Compliance):**
   - *Attack scenario:* A Sybil referral farmer rotates forged `X-Forwarded-For: 1.2.3.<k>` headers on every `POST /api/referrals` invite from a single residential IP to bypass the `20 req/min` rate limit and the `3 conversions / 24h` per-IP velocity cap, minting unlimited Tier-5 Credit-Back Slate Passes (`$35` upgrade credit value).
   - *Remediation (`apps/web/app/api/referrals/route.ts:3,69,143`):* Uses sanctioned `clientIp(req)` + `consumeRateLimit` exclusively (`scripts/guardrails/client-ip-boundary.mjs` exits `0`).
2. **Finding S9-B (`pendingInvites` Overwrite, Single-IP Eviction Flood & Unattributed `CRON_SECRET` Confirmation):**
   - *Attack scenario:* (a) An attacker sends unverified invites naming a victim's `refereeEmail` under the attacker's referrer account to overwrite `pendingInvites` attribution; (b) a single attacker IP floods `10,000` unverified invites to evict honest users' pending invites before email confirmation arrives; or (c) an unattributed `CRON_SECRET` callback lacking `refereeIp` bypasses per-IP velocity checks.
   - *Remediation (`apps/web/lib/referrals/referral-ladder.ts:181-318`, `apps/web/app/api/referrals/route.ts:123-155`):* Keyed `pendingInvites` by `${canonicalReferrer}::${canonicalReferee}` with `7d` TTL expiration (`pruneExpiredPendingInvites`), true LRU recency promotion on read/repeat-invite hits (`evictLruPendingIfNeeded`), and a per-IP active pending flood cap (`maxPendingPerIp` blocking single-IP floods with `ip_velocity_cap_exceeded` before any eviction can occur), while rejecting unattributed `CRON_SECRET` callbacks with `422 missing_referee_ip_attribution`.

---

## 3. Coverage Limitations & Confidence Level

- **Scope & Limitations:**
  1. `InMemoryReferralRegistry` (`apps/web/lib/referrals/referral-ladder.ts`) and `consumeRateLimit` (`apps/web/lib/api/rate-limit.ts`) maintain state per Node.js isolate in serverless/Fluid Compute deployments rather than a cross-region distributed KV store; durable store-credit minting at Tier-5 settlement remains idempotently gated by `store-credit-ledger.ts` (`purchaseId` uniqueness).
  2. Live Vercel production (`https://www.galaxysportsedge.com`) currently serves pre-merge `origin/main` prior to Motif's merge sign-off on PR `#1311`; post-merge live probes (`S1`, `S2`, `S4`, `/api/intel/edge`) must be re-run via `scripts/prod-probe.mjs` immediately after deployment.
  3. NextAuth cryptographic JWE decryption/signature verification continues to execute in `auth()` inside Server Components / API handlers rather than Edge `middleware.ts` by design (`middleware.ts:8-13`) to avoid database/crypto overhead on public routes and respect the Neon Sleep Window.
- **Confidence Level:** **HIGH** across all modified files in `PR #1311` (`w1-s03`, `w1-s05`, `w1-s09`), backed by `21/21` FastAPI sidecar tests, `70+/70+` Vitest assertions (including live `uvicorn` subprocess integration), `0` `tsc --noEmit` errors, and `39/39` repository guardrails.
