# Differential Security & Blast-Radius Review - w1-s03, w1-s05, w1-s09 (2026-11-28)

Methodology: `differential-review` (`SKILL.md` Phases 0-6: Risk Triage, Git History/Blame Context, Test Coverage, Quantitative Blast Radius, Attacker Modeling, Remediation Proof).
Repository: `Beexly/Sports` (`feat/offer-economics`, PR `#1311` vs `origin/main` `a3b722489`).

---

## 1. Phase 0-3 Triage & Quantitative Blast-Radius Matrix

Codebase size: `LARGE` (`200+` files across `apps/web`, `packages/*`, `gse-ml-service`, `scripts/*`). Strategy: `SURGICAL` on all auth, token-verification, sidecar-proxy, health-disclosure, and referral anti-fraud boundaries, with full transitive caller enumeration on high-risk endpoints.

| Step | Surface / Module | Risk | Direct + Transitive Callers (`rg -l`) | Test Suite Coverage |
|---|---|---|---|---|
| `w1-s03` (`S1`) | `apps/web/app/api/ingest/route.ts`, `apps/web/lib/ingest/index.ts`, `apps/web/lib/intel/bundle-data.ts` | **HIGH** (Bearer auth, SHA-256 pack manifest receipt, Neon sleep gate) | `3` files (`/api/ingest`, `runPack`) | `__tests__/intel-and-ingest-routes.test.ts` |
| `w1-s03` (`S2`) | `apps/web/middleware.ts` (`PROTECTED_ROUTES`: `/dashboard`, `/admin`, `/cockpit`, `/account`) | **HIGH** (Edge auth boundary, bogus-cookie rejection, HTML `307` vs API `401`) | `5` files (`PROTECTED_ROUTES` + all admin/account pages) | `__tests__/middleware-contract.test.ts` |
| `w1-s03` (`S4`) | `apps/web/app/api/health/route.ts`, `apps/web/lib/health/health-disclosure.ts` | **HIGH** (Public uptime contract vs `?detail=full` scalar timestamps vs internal operator diagnostics) | `44` files (`/api/health`), `3` files (`redactHealthChecks`) | `__tests__/health-disclosure.test.ts`, `__tests__/prod-probe-script.test.ts` |
| `w1-s05` | `gse-ml-service/app/models/pricing.py`, `app/main.py`, `apps/web/app/api/intel/edge/route.ts`, `apps/web/app/api/intel/[sport]/route.ts`, `apps/web/lib/intel/bundle-data.ts` | **HIGH** (External ML sidecar proxy, API-key verification, Kelly sizing, consensus isolation) | `3` files (`/price/quote`), `11` files (`remote-model-client`), `21` files (`/api/intel*`) | `gse-ml-service/app/tests/test_pricing_api.py` (`21` tests), `__tests__/intel-edge-live-sidecar.test.ts`, `__tests__/intel-and-ingest-routes.test.ts` |
| `w1-s09` | `apps/web/lib/referrals/referral-ladder.ts`, `apps/web/app/api/referrals/route.ts`, `/tools/promo-ev`, `/rewards` | **HIGH** (Store-credit value minting, `(referrer, referee)`-bound IP velocity, FTC 16 CFR Part 255) | `4` files (`referral-ladder`), `3` files (`/api/referrals`), `4` files (`estimateOfferEv`) | `__tests__/referral-and-promo-tools.test.ts`, `scripts/guardrails/client-ip-boundary.mjs` |

---

## 2. Concrete Adversarial Findings, Exploit Scenarios & Remediations

### 2.1 `w1-s03` (`GSE_FIXES` S1, S2, S4)

1. **Finding S1-A (Timing Leak, Missing Secret Fail-Open Risk, `?force=1` Sleep-Window Bypass & Unvalidated Pack Count in `POST /api/ingest`):**
   - *Attack scenario:* Variable-length byte comparison leaks secret length via response timing; unconfigured `INGEST_TOKEN`/`CRON_SECRET` risked failing open; `?force=1` allowed waking the service inside the `08:30-12:30 UTC` (`02:30-06:30 CT`) Neon Sleep Window; line-count-only `runPack()` neither validated CSV/JSONL records nor persisted a pack receipt or invalidated cached feed rows.
   - *Remediation (`apps/web/app/api/ingest/route.ts:29-74`, `apps/web/lib/ingest/index.ts:84-121`, `apps/web/lib/intel/bundle-data.ts:268-314`):* Enforced fixed 32-byte SHA-256 `timingSafeEqual`, unconditional `503` when unconfigured or during `isNeonSleepWindowUtc()` (no `?force=1` bypass), `422` on missing/unknown `pack`, CSV/JSONL record validation + SHA-256 artefact digesting (`digestBundleArtefact`), `invalidateBundleDataCache()`, and deterministic manifest receipt persistence (`manifestSha256`).
2. **Finding S2-A (Bogus Session Cookie Acceptance & Browser Navigation vs Probe Split in `middleware.ts`):**
   - *Attack / Regression scenario:* Checking only non-empty cookie string length allowed `Cookie: next-auth.session-token=bogus` on non-HTML API probes to pass middleware instead of returning `401 + WWW-Authenticate`, while unconditional `401` on `Accept: text/html` broke browser redirects.
   - *Remediation (`apps/web/middleware.ts:32-64,138-170`):* Added `isPlausibleSessionCookie` rejecting bogus/placeholder values (`bogus`, `invalid`, `fake`, `null`, `undefined`, `none`, `0`, `false`, `deleted`, `expired`) unconditionally and enforcing JWS/JWE (`3` or `5` base64url segments, `>= 24` chars) or `>= 24`-char opaque tokens in `production` / when `AUTH_SECRET` or `NEXTAUTH_SECRET` is set, while preserving `307` for HTML `navigate` and returning `401` JSON + `WWW-Authenticate` for probes.
3. **Finding S4-A (`?detail=full` Anonymous Timestamp Leak vs Operator Free-Text String Disclosure in `GET /api/health`):**
   - *Attack & Blast-Radius scenario:* Anonymous `?detail=full` leaked `lastSuccessAt`, `ageMinutes`, and `observedAt`, whereas operator credentials (`CRON_SECRET`/`ADMIN`) calling `?detail=full` received `detail: "operator"` with raw free-text error strings instead of sanitized `detail: "full"`.
   - *Remediation (`apps/web/app/api/health/route.ts:106-194`, `scripts/prod-probe.mjs:24,35-42,206,343-348`, `scripts/ops/impeccable-probe.mjs:51-53,152-163`):* Set `effectiveOperator = operator && !detailFullRequested` so `?detail=full` ALWAYS returns `detail: "full"` (scalar timestamps included, zero free-text operator strings) when authorized and `detail: "public"` when anonymous, while bare `/api/health` preserves internal `detail: "operator"` for `CRON_SECRET`/`ADMIN`.

### 2.2 `w1-s05` (`gse-ml-service` Pricing Desk + `/api/intel/edge` + `/api/intel/[sport]`)

1. **Finding S5-A (Empty-Slate `200` Cache Poisoning When Pricing Sidecar Is Down):**
   - *Remediation (`apps/web/app/api/intel/edge/route.ts:331-347,477-480`):* Added `probeSidecarAliveOrFailClosed(sidecarBaseUrl)` when `tasks.length === 0`, guaranteeing strict `503` + `Cache-Control: no-store` whenever `gse-ml-service` is unreachable.
2. **Finding S5-B (`verifyApiKey` Boundary Enforcement & Shrinking `api-route-boundary.baseline.json` from `68` to `67`):**
   - *Remediation (`apps/web/app/api/intel/edge/route.ts:27-47,531-555,585-609`, `apps/web/app/api/intel/[sport]/route.ts:22-69`, `scripts/guardrails/api-route-boundary.baseline.json:2-3`):* Added timing-safe `verifyApiKey(req)` (`x-api-key` / `Authorization: Bearer` verified against `GSE_INTEL_API_KEY` / `CRON_SECRET`, returning `401 + WWW-Authenticate` on invalid credentials or when `GSE_INTEL_REQUIRE_API_KEY="true"`, paired with `consumeRateLimit + clientIp(req)` on public requests) and shrunk `api-route-boundary.baseline.json` from `origin/main`'s `68` down to **`67`**.
3. **Finding S5-C (Conflicting Dual-Contract Aliases, Invalid `hold` Clamping, Extreme Odds & Stripped `422` Retry):**
   - *Remediation (`gse-ml-service/app/main.py:1449-1481`, `apps/web/app/api/intel/edge/route.ts:110-122,251-283,399-407`):* Rejected conflicting `book_price` vs `posted_odds`, single-sided `money_pct` XOR `ticket_pct`, and conflicting `(money_pct - ticket_pct)` vs explicit `money_gap` with `422`/`400`; enforced `Math.abs(odds) <= 100_000` and strict `hold in [0, 0.3]` validation (`400` instead of silent `0.05` clamping); and removed the legacy `422` stripped-payload retry so `devig_method`, `prob_se`, and `limit_usd` are never silently dropped.

### 2.3 `w1-s09` (`/tools/promo-ev`, `/rewards`, `referral-ladder.ts`, `/api/referrals`)

1. **Finding S9-A (Leftmost `X-Forwarded-For` Spoofing Regression & `client-ip-boundary` Compliance):**
   - *Remediation (`apps/web/app/api/referrals/route.ts:3,69,142`):* Uses sanctioned `clientIp(req)` + `consumeRateLimit` exclusively (`client-ip-boundary.mjs` exits `0`).
2. **Finding S9-B (`pendingInvites` Overwrite / Memory Exhaustion & Unattributed `CRON_SECRET` Confirmation):**
   - *Attack scenario:* Keying `pendingInvites` solely by `refereeEmail` before checking `refereeSeen` or IP velocity allowed a third party to overwrite an existing invite's `(referrerEmail, ipHash)` or grow memory without bound, while falling back to `referrer:<email>` on unattributed `CRON_SECRET` callbacks bypassed referee IP attribution.
   - *Remediation (`apps/web/lib/referrals/referral-ladder.ts:168-295`, `apps/web/app/api/referrals/route.ts:123-150`):* Checked `refereeSeen` and `maxPerIp24h` BEFORE writing `pendingInvites`, keyed `pendingInvites` by `${canonicalReferrer}::${canonicalReferee}` with `7d` TTL pruning and `10,000` max entries, verified exact `(referrer, referee)` binding in `pendingIpHashFor(referrerEmail, refereeEmail)`, and rejected unattributed `CRON_SECRET` callbacks lacking both `refereeIp`/`refereeIpHash` and a matching pending invite with `422 missing_referee_ip_attribution`.
