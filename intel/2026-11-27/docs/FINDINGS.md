# Galaxy Sports Edge — attack report

Target: https://www.galaxysportsedge.com (Vercel + Next.js App Router)
Repo: `Beexly/gse-public-nfl-feed` (public; the `beexly/sports` repo returns 404 unauthenticated, so the
site was attacked instead and the public repo reviewed)
Date: 2026-11-27 · Authorised testing, read-only: no purchases, no writes, no signups.

Method: header/route enumeration, RSC and flight-payload probing, protobuf-free API fuzzing of every
public route, client bundle review, and a full read of the worker/schema/workflow. Nothing was brute
forced. Every claim below has a reproducible command and a captured response.

---

## S1 — Both advertised slate packs dead-end at checkout, and the UI hides why (revenue)

The homepage and `/packages` both ship live buy CTAs: `Black Friday DEN @ PIT · $14` and
`Credit-Back Sunday Slate · $39`. Both POST to the checkout endpoint, which currently refuses them:

```
$ curl -s -X POST -H 'content-type: application/json' \
    -d '{"packageSlug":"sunday-full-slate-pack"}' \
    https://www.galaxysportsedge.com/api/packages/checkout
{"checkoutEnabled":false,"officialPlayCount":0,"reason":"No official single-slate play cleared the five-stage Sniper gate yet. ..."}   HTTP 503
```

Same for `thanksgiving-5game-pack`. Only `season-membership` returns a session (`{"url": "https://whop.com/checkout/plan_38ybjdK4BU88I"}`).

Why it is worse than a 503: the buy handler only reads `error` —

```js
let a = await fetch("/api/packages/checkout", {...});
let n = await a.json();
if (a.ok && n.url) { window.location.href = n.url; return; }
C(n.error || "Unable to start checkout.");        // n.error does not exist on the 503 body
```

— so the user sees a generic *"Unable to start checkout."* while the useful `reason` sits unread in the
response, and the `data-whop-url` / `data-whop-plan` attributes already in the DOM are never used as a
fallback. Every $14 and $39 click is a dead end.

Fix (private repo, `package card` component):
1. `C(n.reason || n.error || "Unable to start checkout.")` — surface the gate reason.
2. When `checkoutEnabled === false` and the element carries `data-whop-url`, send the user there instead
   of erroring. The plan URL is already rendered; the API gate should not be able to strand a sale.
3. Decide whether the Sniper gate should also block the *season membership* upsell path — right now
   `officialPlayCount: 0` gates slates but not membership, which is the inconsistency users hit.

## S2 — `/go/<slug>` is a blind redirector: no validation, no 404, no attribution

```
/go/draftkings        -> 302 https://www.galaxysportsedge.com/promotions
/go/zzz-unknown       -> 302 https://www.galaxysportsedge.com/promotions
/go/https://evil.com  -> 308 /go/https:/evil.com
/go/DRAFTKINGS        -> 302 /promotions
```

Every slug, valid or not, lands on the same page. Consequences: a typo'd affiliate link silently
"succeeds", dead partners cannot be detected, and per-partner attribution is lost because the redirect
carries no `?src=`/`utm_` through to the destination. Recommended: 404 on unknown slug, lowercase+trim
before lookup, carry a `src` param, and add a `/go` smoke assertion to CI (one request per registered
partner, expecting 302 to the partner host).

## S3 — OG image route is `immutable, max-age=31536000` with a silent fallback

`/api/og?page=<key>` renders a distinct card for `home|ev|picks|pricing|record` and returns the default
card for anything else, with:

```
cache-control: public, immutable, no-transform, max-age=31536000
```

```
$ for p in home nonsense "../../etc" "<svg>"; do curl -s ".../api/og?page=$p" | md5sum; done
# nonsense, ../../etc and <svg> all hash to the same default-card bytes
```

So (a) a typo'd `page=` is served and cached for a year with a 200, and (b) because each unique `page`
value is its own immutable cache entry, an attacker can park unlimited junk keys at the edge for a year.
Fix: constrain `page` to the known set and 404 (or `cache-control: max-age=86400`) otherwise; keep
`immutable` only for known keys.

## S4 — `/api/health` discloses deployment SHA and internal subsystem names

```
$ curl -s https://www.galaxysportsedge.com/api/health
{... "capabilities":[{"capabilityId":"nflverse-reports"},{"capabilityId":"revenue-checkout"},...],
 "ingestion":{"lastSuccessAt":"2026-11-27T18:35:53.190Z","ageMinutes":7},
 "deployment":{"sha":"0ae576c98599e67e5885874523167f1aa1753bbb"}}
```

The SHA lets an attacker diff your public repo and time a probe to just after a deploy; `ageMinutes`
tells them exactly when ingestion runs and therefore when the site is between data states. If you run a
private repo this is more useful to them than to you. Keep the `ok/status` pair public and move the rest
behind `?strict=1` (which already parses but currently only flips a flag) or a token.

## S5 — No rate limit on checkout

25 back-to-back POSTs to `/api/packages/checkout` returned 25 × `200` and no `429`, each one creating a
provider checkout session. Cheap to abuse (session spam, provider quota) once the gates open.

## S6 — No CORS on `/api/*`

`OPTIONS /api/packages/unlock` returns `204` with no `access-control-*` headers, and the same for GET.
Fine while everything is same-origin, but it blocks a browser extension, a partner embed, or a
`gse.dev` subdomain from calling the API. If you add one, allow-list the exact origins rather than `*`,
because `/unlock` responses are token-scoped.

## S7 — Latent: `/_next/image` rejects local assets

`/_next/image?url=%2Flogo.svg&w=640&q=75` → `400 INVALID_IMAGE_OPTIMIZE_REQUEST`, same for any remote
URL. Nothing on the site uses `next/image` today (zero `/_next/image` references, zero `<img>` tags), so
this is dormant — but the day someone adds an `<Image>`, it 400s. Confirm whether `images.unoptimized`
is set deliberately; if not, the optimizer needs its `domains`/`remotePatterns` configured and a smoke
test.

---

## What is already right (do not regress)

- HSTS `includeSubDomains; preload`, `x-frame-options: DENY` + `frame-ancestors`, `nosniff`,
  `permissions-policy`, `referrer-policy` — all present.
- CSP is `default-src 'self'` with an explicit allow-list; no wildcard script source.
- Gated routes (`/admin`, `/cockpit`, `/dashboard`) 307 **server-side**, including for `RSC: 1`
  flight requests — no pre-auth data leak.
- `/api/packages/unlock` returns `401` before any content, and `no-store` (correct for token-scoped data).
- Source maps `403`; query strings do not fragment the HTML edge cache (`age` identical across
  `?utm_*` variants); package slugs are validated before auth so bad input 404s cheaply.

---

## Repo findings and patches

`patches/0001-hardening.patch` (16 tests green on Python 3.14 and 3.11-compatible code) covers:

| File | Issue |
|---|---|
| `workers/sync_nfl_postgame_to_neon_r2.py` | `has_sync_secrets()` reports R2 ready but R2 was **never implemented** — with only R2 configured the script printed "configured Neon / R2 / ISR targets processed" and did nothing. Added SigV4 PUT, per-target isolation, per-target log prefixes, exit codes. |
| same | An ISR failure (HTTP error, timeout, non-JSON 200) raised **before** the Neon upsert and aborted the data load. ISR is now non-fatal. |
| same | `psycopg2.connect()` with no `connect_timeout` and no enforced `sslmode` — a hung connect burns the runner; a DSN without `sslmode` can go plaintext. Now `connect_timeout=10` and `sslmode=require` unless the URL sets one. |
| same | Driver errors reduced to the exception class name ("Neon upsert failed: UndefinedTable"), which is unactionable. Now type + first 200 chars with the DSN scrubbed. |
| same | `season`/`week` taken from the dataset (a public PR can change them) with bare `int()`; unvalidated values create orphan `window_tag`/snapshot rows. Now type- and range-checked before connecting. |
| `.github/workflows/postgame-nfl-sync.yml` | `actions/*` on movable tags and `pip install pytest` unpinned — supply chain runs next to the Neon/R2/ISR secrets. Now SHA-pinned with version comments and `pytest==9.2.0`. |
| same | No `timeout-minutes` (a hung step bills 6 h) and no `concurrency` (overlapping crons double the Neon wakes the sleep window exists to avoid). Both added. |
| `tests/test_postgame_feed.py` | `test_clean_room_zero_secrets_and_ascii_docs` reads every file as UTF-8, so a local `.venv` (or any binary asset) crashes the suite with `UnicodeDecodeError`. Now skips binary suffixes and undecodable files, and skips `node_modules`/`dist`/`build`. |
| `sql/001_...schema.sql` | `v_latest_stat_tables` sorts `(table_key, ingested_at_utc DESC)` with no supporting index. Added `idx_stat_tables_latest`. |
| `README.md` | Documents the exit codes, the per-target env matrix, and the `window_tag` collapse (below). |

**Data-model bug worth a decision:** `window_tag` is hardcoded `WK<n>_POST_SUN` while the schema comment
advertises `WK11_TNF` / `_SUN_EARLY` / `_SNF` / `_MNF`, and the conflict key includes `window_tag`. Every
in-week window therefore overwrites the previous one — "bitemporal" is currently per-week, not per-window.
Out of scope for the patch (needs a caller and a migration), flagged in the README.

Also noted: `source_url`/`source_as_of` are `NOT NULL` but default to `""`, so a table with no provenance
stores an empty string rather than failing. And `DISTINCT ON ... ORDER BY ingested_at_utc DESC` uses
`NOW()`, which is the transaction start time — a backfill of an older week promotes that week above newer
data in the view.

## Reproduce

```bash
bash repro.sh          # site probes, ~40 requests, read-only
cd repo && git apply patches/0001-hardening.patch && python -m pytest -q   # 16 passed
```

## Suggested order

1. S1 (revenue, one afternoon, no risk).
2. S2 (attribution, small).
3. Repo patch — R2/ISR isolation and the pinned workflow first.
4. S3/S4 (cache and disclosure).
5. S5/S6/S7 when the checkout gates reopen.
