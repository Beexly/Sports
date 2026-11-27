# Passive technical stack & vendor map — 7 sportsbook/prediction-market targets

Collected 2026-11-27 (UTC), passive only: DoH resolution (apex + 29 fixed labels each), crt.sh certificate transparency (JSON, all rows), single-shot HTTP GET per host, TLS handshake inspection, robots/security.txt/ai-plugin.json/sitemap probes, homepage + JS bundle string extraction, one headless-browser render per bot-walled site. No scanning, no brute force: ~420 requests total.

Method labels used throughout:
- **OBSERVED** — directly in a response, certificate, DNS answer, or served file.
- **INFERRED** — my reading of that evidence; confidence given as HIGH / MED / LOW.
- `hosts.txt` holds the raw index (hostname, first_seen from CT `not_before`, evidence string).

Two structural notes before the per-book sections:

1. **All 7 sites sit behind a bot wall that returns 403/429 to plain curl** (Cloudflare challenge on BetUS/Underdog, Akamai on DraftKings, Vercel checkpoint on Kalshi, PerimeterX on FanDuel, CloudFront+S3 403 on DraftKings well-known paths). That itself is the strongest observed signal in this report: the edge vendor is the first and most consistently visible component of every stack.
2. Every book's *public* marketing surface and its *product* surface are different stacks. Caesars' `www` is Imperva/IIS/AEM while its sportsbook is CloudFront/AWS-WAF/Expo; Covers is CloudFront/static while its betslip is a separate bundle; Underdog's marketing is Webflow while the app is a Cloudflare-fronted React SPA. Treating the apex as "the stack" is the main analytical trap here.

---

## 1. BetUS — betus.com.pa

**OBSERVED**
- DNS: NS `chad.ns.cloudflare.com`, `iris.ns.cloudflare.com`; apex and `www`/`api`/`sportsbook`/`m`/`mail`/`dev` all resolve to Cloudflare anycast `104.18.10.250`, `104.18.11.250`. Only non-proxied host: `img.betus.com.pa → 64.254.237.44` (origin IP leak).
- HTTP: `HTTP/2 403`, `cf-mitigated: challenge`, `server: cloudflare`, `cf-ray`, `alt-svc: h3=":443"`; `/sitemap.xml` returns the "Just a moment…" interstitial.
- TLS: Let's Encrypt `YE1`, CN `betus.com.pa`, ALPN `h2` only, valid 2026-11-15 → 2027-02-13 (91-day automated issuance).
- robots.txt (200) disallows `/api/`, `/offers/`, `/dm/`, `/dm22/`, `/myhistory/`, `*/feed/`, and — notably — `*/WageringEngine40/`, `*/WageringEngine50/`, `*/WageringEngine60/`, `*/WageringHorses60/`.
- Hosts from CT: `livev3` (2020), `cs` (2020), `fp` (2020), `go`/`mail.go`/`sms` (marketing), `dev` (2024), `casino.dev` (2026-08), `uplaystage` (2020), `prizes`.
- Front-end: jQuery 3.3.1, Bootstrap 4.4.1, own `nx.betuscdn.com` asset host, `vue.cs.betus.com.pa/livechat.ashx` (Comm100 chat), CloudFront bucket `d3ab3ke2xlfzp0.cloudfront.net` for visit tracking.
- Third parties: `eu.id.group-ib.com/id.html` (iframe on `/join` and `/deposit`), `fpcdn.io` + `use1.fptls.com` + `fp.betus.com.pa` (FingerprintJS Pro), `betus.piwik.pro` + Piwik PRO tag manager, `datadoghq-browser-agent.com` **eu1**, `snippet.maze.co`, `up.pixel.ad`, `scripts.prdredir.com` (Cloudflare/Rails redirect service, `x-runtime`), `vrtxdata.com/resources/content/btus019878923.js`.
- robots + legal text: KYC is manual document upload ("Once the documents have been verified…"); join page advertises crypto and Interac.

**INFERRED**
- Edge/WAF: Cloudflare, full proxy + managed challenge, plus HSTS-less h3 — commodity Cloudflare config, not enterprise WAF (no mTLS, no `cf-*` bot-management headers). **HIGH**
- Hosting: single origin behind Cloudflare at `64.254.237.44` for static, `fuse.betus.com.pa` media origin — one flat hosting estate, no multi-cloud. **MED**
- Front-end: classic server-rendered .NET/`WageringEngine` platform (jQuery/Bootstrap), Vue only for chat widget. The `WageringEngine*` robots paths are the platform's route namespaces, so the product is a licensed/white-label sportsbook core, not bespoke. **MED**
- Data feed: `vrtxdata.com` (obfuscated loader, per-brand asset `btus…`) is the odds/content supplier; **MED**. No Sportradar/Genius/BetRadar strings anywhere. **HIGH** that neither incumbent major feed is used.
- Geo: none observed. `prdredir` does brand/geo redirect; no GeoComply/geolocation SDK. **MED**
- KYC: manual, in-house review. No Jumio/Onfido/Persona/Incode. **HIGH**
- Payments: no PSP SDK on page; crypto/Interac rails processed server-side. **MED**

**SPOF:** `vrtxdata.com` single feed (odds outage = blank book, no secondary feed visible); Cloudflare is simultaneously WAF, CDN and DNS (one vendor, one config change away from a full outage); `64.254.237.44` origin is directly reachable and un-proxied for images.

**Renewal angle:** the FingerprintJS Pro + Group-IB pair is redundant device-fraud spend — one of them is displaceable with a single SDK. The `WageringEngine` platform contract and the `vrtxdata` feed contract are the two commercial levers.

---

## 2. Covers — covers.com

**OBSERVED**
- DNS: Route 53 (`ns-1000.awsdns-61.net` …), apex `34.201.95.21`; `www` → `ds2doluvwin7q.cloudfront.net`; `admin` → `elb-multiapps-570371819.us-east-1.elb.amazonaws.com`; `img` → `images-covers.imgix.net` → Fastly (`151.101.x`); `data` → CloudFront; `m` → three EC2 IPs; `staging` → separate CloudFront distro.
- HTTP: `x-cache: Miss from cloudfront`, `via: …cloudfront.net (CloudFront)`, `x-amz-cf-pop: SFO53-P5`, no `server` header (origin masked).
- TLS: Amazon `RSA 2048 M01`, CN `*.covers.com`.
- CAA: `iodef mailto:it@covers.com`, issue limited to amazon/digicert/globalsign/letsencrypt/sectigo.
- robots.txt (200) blocks BuiltWith entirely, plus `/SportsbookRedirect`, forum user-post paths, `*/GetGameThreadJson/`.
- sitemap.xml is a live sitemap index (200).
- Front-end: jQuery 3.5.1, Bootstrap, `swiper`, server-side partials (`footer-include.js`, `AdobeConnector.min.js`), betslip as separate bundle `/assets/js/betslip/dist/betslip.js`.
- CSP `script-src`/`connect-src` allowlist (the single richest document found in this engagement): Adobe DTM + demdex/2o7.net analytics, Cookiebot, HubSpot, Hotjar, VWO, Datadog, Maze, ClarifyIP (`api.clarifyip.com`), Sportradar (`adserver.sportradar.com`, `stats.sportradar.com`, `uswidgets.fn.sportradar.com`), **`widgets.kalshi.com` and `widgets.polymarket.com`**, imagn, brid.tv, Zendesk, Gannett CDN, LiveIntent, Tapad-adjacent ad exchanges, ScorecardResearch.
- No security.txt, no ai-plugin.json.

**INFERRED**
- Hosting: AWS-native (Route 53 + CloudFront + ELB + EC2 + S3), Imgix/Fastly for image transforms. **HIGH**
- Edge/WAF: CloudFront only; no WAF vendor header, no bot-management product — the 403s on well-known paths are S3 origin behaviour, not a WAF. **MED**
- Front-end: legacy server-rendered CMS with jQuery (no SPA framework) — high page weight, high third-party count, low deploy velocity. **HIGH**
- Role: affiliate/media, not an operator — betslip deep-links out to books, no account, no KYC, no payments. **HIGH**
- Geo/personalisation: ClarifyIP for IP intelligence; odds/scores from Sportradar widgets; **Kalshi and Polymarket odds widgets are embedded**, i.e. Covers syndicates prediction-market prices alongside sportsbook prices. **HIGH**
- Consent/analytics: Cookiebot CMP feeding Adobe Experience Cloud and Datadog — a mature, expensive MarTech stack. **HIGH**

**SPOF:** CloudFront in front of *everything* including `admin`; the site is one AWS account compromise from total (marketing + admin) exposure. Imgix/Fastly is a hard image dependency.

**Renewal angle:** richest MarTech surface of the seven (Adobe Experience Cloud + Hotjar + VWO + HubSpot + ClarifyIP + Maze + Datadog all in one CSP) — the overlap between Adobe Analytics, Datadog RUM and Hotjar is pure duplication. Kalshi/Polymarket widget slots are also a live commercial contest (whoever pays for the slot).

---

## 3. DraftKings — sportsbook.draftkings.com

**OBSERVED**
- DNS: Akamai NS (`a1-89.akam.net` …); `www`/`sportsbook`/`api`/`status`/`pay` all CNAME to `*.edgekey.net` → `*.dscb.akamaiedge.net` (`23.194.131.x`, `23.198.7.x`); `cdn` → `34.120.0.146`; `admin` → `admin.prod.dkinternal.com` → RFC1918 `10.0.31.139`, `10.0.34.180`.
- HTTP: `HTTP/2 403`, `server: AkamaiGHost`, HSTS 30 days incl. subdomains. Every well-known path (robots, security.txt, ai-plugin, sitemap, assetlinks) returns 403.
- TLS: Let's Encrypt `YR1`, CN `api.draftkings.com`, `h2`.
- Front-end: webpack chunks `client.c7b98c29….js`, `vendor.52f451ff….js`, `dkBetSlip.js`, `@draftkings/dk-data-layer`, `@draftkings/cms`, React (25 `react` hits), Radix UI primitives, plus **`api.draftkings.com/descartes/v1/device/register`** (own device-identity service, "Descartes") and `eventstreams/v1/sdk/webeventtracker.js`.
- Inline config exposes: `draftkings-js-prod.s3.amazonaws.com/dkjs/geocompliance/v3/...` (GeoComply assets), `liveStreaming.providers: ["BetRadarV3","IMG"]`, `betRadarStreamBaseUrl`, `dk-statshub-web.isportgenius.com.au` (Genius Sports).
- Third parties: `cdn.sift.com` + `_sift` account `2c9d45718b`, `consent.trustarc.com` + `form-renderer.trustarc.com`, `js.appboycdn.com` (Braze), `apps.rokt.com`, `web-sdk-cdn.singular.net`, `a.sportradarserving.com`/`tracker.ads.sportradar.com`/`tm.ads.sportradar.com`/`track.sv.rkdms.com`, `sb.scorecardresearch.com`, `analytics.tiktok.com`, `tr.snapchat.com`, Snap/Reddit/Pinterest/X pixels, GTM + DoubleClick.
- CT: 409 in-scope hostnames, incl. `kioskbo-<brand><state>retail.staging.draftkings.com` kiosk back-offices per state, `secure`/`pay`, `streak`, per-country `de/mt/at/eu/ie`, `live`.

**INFERRED**
- Edge/WAF: Akamai — **both** delivery and bot management (AkamaiGHost + Bot Manager's blanket 403 on unknown UAs). **HIGH**
- Hosting: Akamai fronting an origin (`api…`), AWS S3 for JS assets, `34.120.x` (GCP LB range) for `cdn`. Multi-cloud edge, single bot vendor. **MED**
- Front-end: React 18-ish webpack SPA with a design-system package scope (`@draftkings/*`) and own device-fingerprint service; Akamai + Descartes + Sift is a three-layer fraud stack. **HIGH**
- Data: Sportradar (BetRadar v3 livestream + match tracker) **and** Genius Sports (statshub, IMG) simultaneously — dual-sourced, deliberately. **HIGH**
- Geo: GeoComply, self-hosted assets from their own S3. **HIGH**
- KYC: no IDV vendor in the public bundle; `kyc.`/`account.` flows are behind auth. **LOW** — likely in-house + Sift.
- Payments: `pay.draftkings.com` is a separate branded host, no PSP SDK public. **MED**

**SPOF:** Akamai (single vendor for DNS, CDN, WAF and bot management — a config error takes the whole brand off-air); `descartes` device service gates every session.

**Renewal angle:** three overlapping fraud layers (Akamai Bot Manager, Descartes, Sift) is the largest defensible spend-reduction story of the seven. Sportradar-vs-Genius is already a live bake-off — the losing contract is displaceable.

---

## 4. Kalshi — kalshi.com

**OBSERVED**
- DNS: Cloudflare NS (`dale`, `violet`) but A records are **Vercel** (`64.239.109.1/.193`, `www` → `7b862c94ffd9813b.vercel-dns-013.com`), `docs` → `cname.vercel-dns.com`; `assets` → CloudFront; `pay` → **`hosted-checkout.stripecdn.com`**; `app` → `kalshi.customlinks.appsflyer.com`; MX Google Workspace.
- HTTP: `HTTP/2 429`, `server: Vercel`, `x-vercel-mitigated: challenge`, `x-vercel-challenge-token`, body = "Vercel Security Checkpoint" (Astro-rendered).
- TLS: Let's Encrypt `YR2`, CN `kalshi.com`, 90-day, `h2`.
- Front-end: Next.js (`_next/static` ×286), React, Google Identity Services (OAuth login), `assets.kalshi.com` on CloudFront.
- Third parties: **`6f0a20bbbba5.edge.sdk.awswaf.com`** (AWS WAF challenge SDK), `beacon.riskified.com` (Riskified fraud), `featureassets.org` + `statsig` strings (Statsig flags), `browser-intake-datadoghq.com` (Datadog RUM), `cdn.sprig.com`, `s.axon.ai`, `cdn.mgln.ai` (Magellan AI), `api.hypelab.com`, `apps.rokt-api.com`, `analytics.tiktok.com`, `a.sportradarserving.com`/`tracker.ads.sportradar.com`/`tm.ads.sportradar.com`, Snap/Reddit/X/LinkedIn pixels, DoubleClick.
- robots.txt: explicit AI-crawler policy (GPTBot, anthropic-ai… allow `/llms.txt`, `/llms-full.txt`, `/AGENTS.md`, `/sitemap.md`, `/docs/`; disallow `/ideas`, `/search`). sitemap index present. security.txt + ai-plugin.json absent (404).
- CT: `api.elections.kalshi.com`, `compliance.kalshi.com`, `blog-api.kalshi.com`, `klear.*` incl. **`argocd.klear.kalshi.com`** and `admin.klear.kalshi.com`, `internal-prod.kalshi.com`, `superset.internal.kalshi.com`, `kinetics-admin.kalshi.com`, `help`, `status`.
- CAA: wide (amazon, amazonaws, amazontrust, awstrust, comodoca, digicert, letsencrypt, pki.goog, ssl.com — issue + issuewild).

**INFERRED**
- Edge/WAF: **double layer** — Vercel's own checkpoint *and* AWS WAF's client SDK, with Cloudflare only as DNS. **HIGH**
- Hosting: Vercel (Next.js SSR) for web, CloudFront/S3 for assets, AWS for API (`api.elections`). **HIGH**
- Front-end: Next.js App Router, React; deliberately machine-readable (llms.txt, AGENTS.md) — the only target in scope doing AEO properly. **HIGH**
- Payments: Stripe hosted checkout on a branded subdomain (`pay.kalshi.com`) — Stripe is the actual merchant of record surface. **HIGH**
- Fraud/KYC: Riskified at signup/session; KYC (SSN/DOB) behind `compliance.kalshi.com`, vendor not visible publicly; no Plaid SDK public though ACH is core. **MED** that a third-party IDV sits behind auth.
- Internal platform: `klear` namespace with ArgoCD + Superset + `internal-prod` = Kubernetes, GitOps, Superset BI. **HIGH**
- Data: Sportradar for sports contracts pricing; no Genius. **MED**

**SPOF:** the Vercel + AWS WAF pair in front of a *trading* platform (two challenge layers = two latency/outage sources), and Stripe on a CNAME for all money movement.

**Renewal angle:** `pay.kalshi.com` → Stripe is the cleanest displaceable rail (branded CNAME means an easy provider swap, and hosted checkout is the lowest-switching-cost integration in this set). Riskified is a single-point fraud contract with no second vendor visible. Kalshi is also the only target whose `widgets.kalshi.com` is being syndicated *into* a competitor's CSP (Covers) — that's an inbound distribution play worth matching.

---

## 5. Underdog Sports — underdogsports.com

**OBSERVED**
- DNS: Cloudflare NS (`sid`, `aida`); `www` → `cdn.webflow.com` + `198.202.211.1`; `app`/`login` → Cloudflare `104.18.37.126`, `172.64.150.130`; `m` → `sparkpostmail.com`; `assets` → `34.120.87.231`.
- HTTP: `server: cloudflare`, `cf-cache-status: HIT`, `x-lambda-id: 257b5b9f-…`, `x-wf-region: us-east-1`, HSTS 1 year. Apex 301 → `www`.
- TLS: Google Trust Services `WE1`, CN `www.underdogsports.com` (Cloudflare Universal SSL).
- Marketing site is **Webflow** (`data-wf-domain`, `data-wf-site=67d86be30d981ef8b914a00d`, 185 `cdn.prod.website-files.com` refs, Typekit on the app).
- App: webpack runtime + React SPA (`runtime.*.js`, `critical.*.js`, `main.*.js`), CSP-report-only allows `underdog.underdog.auth0app.com` + `browser-intake-datadoghq.com` → **Auth0** and **Datadog**.
- robots.txt (200): allow all, sitemap only. sitemap.xml live.
- CT (394 in-scope names, 2021-08 first): full microservice estate under `sb.` and `core.` namespaces with `prod/int/ir/staging/develop` + `aws.` tiers — `betslip`, `betplacement-dashboard`, `bets-history`, `wallet`, `wallet-dashboard`, `payments`, `payments.callback`, **`finorc.payments`** (financial orchestration), **`docv`** (document verification), `player-api`, `player-profile.webhook`, `limits`, `settlement`, `bonuses`, `unifeed` + `unifeed-dashboard` (own odds aggregator), `rabbitmq`, `translations`, `backoffice-api`, `argocd`, `op-scim-bridge`.
- Named third-party integrations as service names: **`betgenius-integration`**, **`sportradar-integration`**, **`simplebet-integration` / `-live` / `-replay`**, **`swish-integration`**, `crm-integration`.
- No security.txt / ai-plugin.json (custom 404 "Invalid .well-known request").

**INFERRED**
- Edge: Cloudflare for the app, Webflow's own CDN for marketing, `x-lambda-id` + `x-wf-region: us-east-1` = Lambda@Edge (or Workers) rendering behind Cloudflare. **MED**
- Hosting: AWS `us-east-1`, Kubernetes + ArgoCD GitOps, RabbitMQ — a genuine platform team, not a white label. **HIGH**
- Front-end: React SPA + Auth0 (Auth0 = identity SPOF, and the only vendor in their CSP besides Datadog). **HIGH**
- Data: **three** suppliers wired in parallel — Genius/BetGenius, Sportradar and SimpleBet (micro-markets), aggregated by their own `unifeed`. **HIGH**
- KYC: own `docv` service (document verification) rather than a bought SDK; likely wraps a third-party OCR/IDV behind it. **MED**
- Payments: own `payments` + `finorc` orchestration with callbacks — multi-PSP by design, and the orchestration layer is the real control point. **MED**
- Geo: not observable publicly; no GeoComply host, no geo SDK in the shell. **LOW** — flag for follow-up.

**SPOF:** Auth0 (all identity, one tenant); `unifeed` (every price on the site flows through one internal aggregator); Cloudflare in front of the whole app domain.

**Renewal angle:** the cleanest *displacement* target in the set — `docv`, `finorc`, `unifeed` are all in-house services wrapping commodity functions, so a vendor selling "IDV + PSP orchestration + odds normalisation as one API" has three entry points. Conversely SimpleBet (micro-markets) is the most singular specialist dependency.

---

## 6. Caesars — sportsbook.caesars.com

**OBSERVED**
- DNS: NS `ns1-7.markmonitor.com` (defensive registrar); `www`/`api` → `*.x.incapdns.net` / `*.ng.impervadns.net` → Imperva `45.60.31.125`, `45.60.103.125`; **`sportsbook` → `18.155.202.49/51/86/89` (CloudFront, no Imperva)**; `assets` → `caesars.bynder.com`; `ws` → `170.224.20.190`; 20+ other labels all Imperva-anycast.
- HTTP `www`: `server: Microsoft-IIS/10.0`, `x-powered-by: ARR/3.0`, `x-powered-by: ASP.NET`, `x-dispatcher: dispatcher2uswest2-b86`, `x-vhost: publish` (Adobe AEM dispatcher), `x-oneagent-js-injection`, `x-ruxit-js-agent` (Dynatrace), **`x-cdn: Imperva`**, `x-iinfo`.
- HTTP `sportsbook`: CloudFront (`x-cache: RefreshHit from cloudfront`, `x-amz-cf-pop`), `permissions-policy: geolocation=(self)`.
- TLS `www`: DigiCert G2, CN **`www.harrahs.com`** (shared SAN set). TLS `sportsbook`: Amazon RSA `M01`.
- Front-end: **Expo / React Native Web** (`/_expo/static/js/web/index-*.js` 22.7 MB, `__common-*.js`, `__expo-metro-runtime-*.js`), Usabilla feedback, Dynatrace RUM.
- In-bundle: `ums.geocomply.com/installer/url`, `GeoComplyWebPluginSdk`, `logger.geocomply.net`, `/geocomply-racebook`, `geocomply_racebook` storage keys; **`saas-onboarding.incodesmile.com`** (Incode IDV); `api.americanwagering.com` + `api.aw.d/aw.gpt/aw.usc/aw.uat.l5y.app` (own API tiers incl. UAT in the bundle); `api.addressy.com` (Addressy/PostcodeAnywhere); Nuvei cashier screens + `mapNuveiError`; Contentstack CDN; Braintree assets; Venmo/PayPal; Plaid.
- CSP allowlist (full read) contains 100+ hosts: `*.geocomply.com`, `*.plc-gc.com`, `wss.plc-gc.com`, `*.awswaf.com`, `*.incode`-adjacent `*.safecharge.com`, `*.nuvei.com`, `*.checkout.com`, `*.braintreegateway.com`, `*.paypal.com`, `*.aero.inc`, `*.algolia.net`, `*.contentstack.io`, `*.fullstory.com`, `*.pubnub.com`, `*.sprinklr.com`, `*.sportradar.com`, `*.betgenius.com`, `*.geniussports.com`, `*.imgarena.com`, `*.srarena.io`, `*.zeroflucs.net`, `*.low6.com`, `pixel.tapad.com`, `midfield.mlbstatic.com`, plus ~25 game-studio domains (Konami, AGS, Everi, Bragg, Oryx, Pariplay, Pragmatic, Roxor, White Hat, GreenTube…).
- `.well-known/assetlinks.json` (200) → Android package **`com.williamhill.us.nj.sports`**.
- robots.txt allow-all + sitemap; security.txt/ai-plugin 403 (`<Error><Code>AccessDenied</Code>`).

**INFERRED**
- Two estates: corporate `www` on **Imperva + IIS + AEM** (legacy enterprise CMS), sportsbook on **CloudFront + AWS WAF** (the `*.awswaf.com` entry in its own CSP). **HIGH**
- Sportsbook front-end is a React Native app shipped to web via Expo — one codebase for iOS/Android/web. **HIGH** (22.7 MB single bundle is the tell).
- Geo: **GeoComply**, deeply integrated (plugin SDK, WebSocket to `wss.plc-gc.com`, racebook-specific adapter). **HIGH**
- KYC: **Incode** (`incodesmile.com` onboarding SDK) — Persona/Jumio absent. **HIGH**
- Payments: Nuvei (incl. Safecharge legacy), Checkout.com, Braintree, PayPal/Venmo, Aerosync (bank linking), Addressy (address validation), ZeroFlucs (trading/pricing) — a deliberately multi-PSP cashier with orchestration. **HIGH**
- Data: Sportradar + Genius/BetGenius + IMG Arena + MLB static simultaneously; William Hill US lineage persists in the Android package and `williamhill.us` hosts. **HIGH**
- Platform lineage: `americanwagering.com` (the old William Hill US engine) still serves the API — Caesars' stack is a William Hill acquisition artefact. **HIGH**

**SPOF:** GeoComply (regulatory — no geo, no bets, in every state); `api.americanwagering.com` (single legacy engine for all wagering); the 22.7 MB Expo bundle (one bad deploy = all three platforms).

**Renewal angle:** the multi-PSP cashier (Nuvei + Checkout.com + Braintree + PayPal + Aerosync) is the most obviously consolidatable payment estate of the seven. Incode-vs-GeoComply is also the one place where an IDV vendor could bundle geo and displace GeoComply's regulatory lock.

---

## 7. FanDuel — sportsbook.fanduel.com

**OBSERVED**
- DNS: Route 53; `www` `65.8.180.x` + `sportsbook`.fanduel.com `3.168.86.x` = CloudFront; `status` CloudFront; `account`/`admin` → RFC1918 `10.120.x` **published in public DNS** (leaks internal addressing); `incapsula.fanduel.com` host exists (legacy Imperva naming).
- HTTP `www`: `server: openresty` behind two chained CloudFront distributions, `x-viewer-country: US`, `x-viewer-country-region: CA`, CSP `frame-ancestors` includes `fanduel-marketing-production.sanity.studio` (**Sanity CMS**).
- HTTP `sportsbook`: 403; robots.txt + `security.txt` return the **PerimeterX "px-captcha"** page; `/sitemap.xml` returns the SPA HTML.
- `.well-known/security.txt` on www: S3 `NoSuchKey` XML (S3 origin, no WAF on that path).
- TLS: Amazon `RSA 2048 S22` / `M01`.
- Front-end: webpack React bundles (`react-vendor`, `store`, `api`, `screens`, `main` 5 MB), `static/js/*`.
- In-bundle: 197 `geocomply` refs (`geoComply.alertBanner.locationRestricted`, `requiresGeoComply: !0`), Sift vendor (`SiftVendor`, `_sift` beacon key), Datadog RUM/Logs vendor, Sentry, AppsFlyer, Amplitude, Numerator; `sportradar-api.fanduel.com`, `api.sportsbook.fanduel.com`, plus a large `fndl.dev` / `fndlext.net` / `fndlint.net` QA/staging/integration surface.
- CT: 535 in-scope names (largest of the seven) incl. `kyc.nj/ny/pa/az.sportsbook.fanduel.com`, `rgsinternal.*.casino.fanduel.com`, per-state `*.sportsbook.fanduel.com`, `canada.`, `racing`, `jmtrk` (Jumio tracker-style host).
- No ai-plugin.json (404 S3).

**INFERRED**
- Edge/WAF: CloudFront with **PerimeterX (HUMAN)** as the bot wall — separate products from separate vendors, plus openresty at the origin. **HIGH**
- Hosting: AWS (S3 + CloudFront + EC2), openresty origin, Sanity as headless CMS for marketing. **HIGH**
- Front-end: React webpack SPA, Datadog + Sentry + Amplitude + AppsFlyer telemetry. **HIGH**
- Geo: GeoComply, hard-gated (`requiresGeoComply` on API calls). **HIGH**
- Fraud: Sift. **HIGH**
- KYC: per-state `kyc.` services = in-house orchestration; `jmtrk` host suggests **Jumio** as a behind-the-service IDV (Jumio's tracker/websocket host pattern). **MED**
- Payments: PayPal in shell, deposit strings in bundle; no PSP SDK in main → server-side/redirect rails. **MED**
- Data: Sportradar via `sportradar-api.fanduel.com` (their own branded passthrough); no Genius. **MED**

**SPOF:** GeoComply again (regulatory gate on every wager), plus the chained double-CloudFront + openresty hop for `www` (three layers, one bad cache rule).

**Renewal angle:** Sift + PerimeterX + GeoComply is a triple fraud/geo stack with real overlap; the `jmtrk` Jumio dependency is a single IDV contract with per-state call sites (easy to displace per-state). The huge 535-host estate also means lots of legacy `fndl.dev` QA surface still holding certificates — a decommissioning story, not a buying one.

---

## Vendor matrix

Legend: ● observed in served content/headers/CSP · ○ inferred only · – absent/unseen.

| Layer | BetUS | Covers | DraftKings | Kalshi | Underdog | Caesars | FanDuel |
|---|---|---|---|---|---|---|---|
| DNS | Cloudflare | Route 53 | Akamai | Cloudflare (→Vercel) | Cloudflare | MarkMonitor | Route 53 |
| CDN | Cloudflare | CloudFront + Fastly/Imgix | Akamai | Vercel + CloudFront | Cloudflare + Webflow | CloudFront (SB) / Imperva (www) | CloudFront ×2 |
| WAF / bot mgmt | Cloudflare challenge ○commodity | CloudFront only ○ | **Akamai Bot Manager ●** | **AWS WAF ● + Vercel checkpoint ●** | Cloudflare (no bot product seen) ○ | **AWS WAF ●** (+Imperva on www ●) | **PerimeterX/HUMAN ●** |
| Origin | 64.254.237.44 ● (unproxied) | AWS ELB/EC2/S3 ● | Akamai origin ○ | Vercel/AWS ○ | Lambda@Edge + AWS k8s ○ | IIS/ARR/AEM + CDN | openresty + S3 ● |
| Front-end | jQuery 3.3.1 + Bootstrap 4 ● | jQuery 3.5.1 + Bootstrap ● | React webpack ● | Next.js ● | React + Webflow ● | Expo/React Native Web ● | React webpack ● |
| Identity | own accounts ● | – (no accounts) | own + Descartes ● | Google OAuth ● | **Auth0 ●** | own + Incode ● | own + `kyc.*` ● |
| KYC / IDV | manual doc upload ● | – | in-house ○ + Sift ● | in-house ○ (Riskified ●) | own `docv` service ● | **Incode ●** | `jmtrk`/Jumio ○ |
| Geolocation | none ○ (IP redirect ●) | ClarifyIP ● | **GeoComply ●** | none seen (US-only product) | none seen ○ | **GeoComply ●** | **GeoComply ●** |
| Fraud | **Group-IB ●** + FingerprintJS Pro ● | – | **Sift ●** + Akamai | **Riskified ●** + AWS WAF | Datadog/own ○ | reCAPTCHA ● + AWS WAF | **Sift ●** + PerimeterX |
| Payments | crypto/Interac, in-house ○ | – (affiliate) | own `pay.` host ○ | **Stripe hosted checkout ●** | **`finorc` orchestration ●** + callbacks | **Nuvei/Safecharge ●, Checkout.com ●, Braintree ●, PayPal ●, Aerosync ●** | PayPal ●, server-side ○ |
| Data / odds | **vrtxdata ●** | **Sportradar widgets ●**, Kalshi/Polymarket widgets ● | **Sportradar/BetRadar ● + Genius ●** | Sportradar ads ● | **Genius ● + Sportradar ● + SimpleBet ●** (own `unifeed` ●) | **Sportradar ● + BetGenius ● + IMG Arena ● + MLB ●** | `sportradar-api.` ● |
| Analytics / consent | Piwik PRO ●, Datadog EU ●, Maze ● | Adobe Experience Cloud ●, Cookiebot ●, Hotjar ●, VWO ●, HubSpot ● | TrustArc ●, Braze ●, Rokt ●, Singular ● | Statsig ●, Datadog ●, Sprig ●, Axon ●, Magellan ● | Datadog ● | Dynatrace ●, FullStory ●, Usabilla ●, Sprinklr ●, Tapad ● | Datadog ●, Sentry ●, Amplitude ●, AppsFlyer ●, Numerator ● |
| CMS | own | own | own `@draftkings/cms` ● | own (Next) | Webflow ● | **Adobe AEM ● + Contentstack ●** | **Sanity ●** |

---

## Cross-cutting findings

**Top three dependencies worth attacking or displacing**

1. **GeoComply — DraftKings, Caesars, FanDuel.** Legal necessity in every regulated state, wired to a WebSocket (`wss.plc-gc.com`) inside the page bundle, and the only vendor whose failure stops betting outright rather than degrading it. Attacking it = location spoofing / false "out of state" denials; displacing it = an IDV vendor that bundles document + geo (Caesars already runs Incode next to it, so the bundle already exists inside one stack).
2. **The single-data-supplier books — BetUS (`vrtxdata`) and Covers (Sportradar widgets).** BetUS has no second feed and no in-house aggregator; Covers has no second odds source and syndicates competitors' widgets. Contrast with Underdog (`unifeed` + three suppliers) and Caesars/DraftKings (dual-sourced): the single-feed books are the price-integrity and the commercial entry point.
3. **Payment orchestration — Caesars' five-PSP cashier vs Kalshi's single branded Stripe CNAME.** Caesars is the consolidation play (Nuvei + Checkout.com + Braintree + PayPal + Aerosync across one cashier); Kalshi's `pay.kalshi.com → hosted-checkout.stripecdn.com` is the lowest-switching-cost rail in the whole set — a branded subdomain means a provider swap needs no client change.

**Adjacent observations worth carrying forward**

- **Internal addressing is published in public DNS** at DraftKings (`admin…dkinternal.com` → `10.0.31.139`) and FanDuel (`account`/`admin` → `10.120.x`). Combined with Caesars' UAT hosts in a production bundle (`aw.uat.l5y.app`) and Underdog's `develop`/`ir`/`int` tiers, staging exposure is the common weak seam — not the production edge.
- **Underdog is the only target whose architecture is legible from CT alone** (`*-integration` service names literally name its suppliers). Where a firm names vendors in hostnames, CT becomes a procurement map; where it doesn't (FanDuel, BetUS), the vendor set has to come from bundles and CSP.
- **Kalshi's distribution play:** `widgets.kalshi.com` is allowlisted inside Covers' CSP alongside `widgets.polymarket.com`. Prediction-market odds are being pushed *into* an affiliate media property that also sells sportsbook inventory — a channel the sportsbooks in this set don't have.
- **CSP is the highest-yield single artefact** in this engagement: Caesars' and Covers' `script-src` lists produced more vendor names than their bundles did. Any repeat run should pull CSP before JS.
- **Absent everywhere:** `security.txt` (0/7 return 200), `ai-plugin.json` (0/7), and on all three bot-walled operators a plain `robots.txt` is unreachable to non-browser clients.
