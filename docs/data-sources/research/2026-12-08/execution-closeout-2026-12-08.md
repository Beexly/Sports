# Execution Close-Out — Dec 8, 2026 (00:02 CT order)

**Order:** "Run Katana, Nuclei, Ghidra for more — step outside the box, find alignment, citations, datasets, tests, completed experiments — leave nothing open, execute it all."
**Spend: $0. GPU runs: none. Garrett's real accounts/cookies: never used.**
**Part files (full evidence):** `~/workspace/execution-2026-12-08/ws1-recon.md`, `ws2-datasets.md`, `ws3-security.md`, `ws4-gsi-fleet.md`, `ws5-citations-experiments.md`; raw scan output in `~/workspace/execution-2026-12-08/ws1-raw/` and `ws2/`.

---

## WS1 — Recon trio in action (own assets only)

**Reachability — the smoke-run mystery solved.** galaxysportsedge.com is UP (apex 307→www on Vercel; www 200). The earlier "unresponsive" was this VM's egress: all traffic transits the sandbox MITM proxy; direct egress fails (HTTP 000); Go clients stall against the **apex** host specifically while curl succeeds and the **www** host works in the same tools; the proxy collapses under parallel TLS load (default concurrency: 267 requests / 305 errors; at concurrency 3, errors dropped ~10×; per-request latency ~4–6 s regardless). All scans ran against `www` at concurrency 3. **Standing lesson: scan www, not apex, at c≤3 from this VM.**

**Nuclei (templates updated to v10.5.4; 11,299 signed templates).**
- Completed SSL/DNS subset (39 templates): **critical 0 · high 0 · medium 0 · low 1 · info 4** — tls-version (TLS 1.2 + 1.3, info ×2), ssl-issuer (info), ssl-dns-names (info), untrusted-root-certificate (low). The low + ssl-issuer ("Hatch") are **proxy artifacts** — the scanner sees the sandbox egress CA, not the origin certificate. Tech-detect subset: google-font-api (info).
- **Full-library run still executing** (detached, PID 14332, output `ws1-raw/nuclei_gse.jsonl`): at WS1 close, 1,407 / 21,033 requests (6.7%), **0 matched**, rate proxy-bound at ~0.76 req/s (~7 h to finish). It is running, not forgotten — see Gap G1.

**Katana — 667 unique endpoints** discovered (230 via sitemap + JS/known-files long tail; full inventory in `ws1-raw/`). Deep crawl still executing (PID 14333; 123 pages content-fetched at close, remainder proxy TLS timeouts). Headless pass: 0 URLs in 115 s (gap G2).
- **VAULT-EXPOSURE VERDICT: CLEAN** — proven by direct probes, independent of the crawl: `/api/packages/unlock` returns **401** ("verified paid Stripe session_id or active Whop membership token required") for both real slugs (season-membership, sunday-full-slate-pack) via GET and POST; all 6 `/api/cron/*` endpoints 401; `/admin`, `/cockpit`, `/dashboard`, `/account` 401; `/api/picks` 503 feature-gated; `/vault`, `/picks`, `/slate`, `/brief` are marketing shells with zero pick content in HTML. By-design public disclosures noted: `/api/ops/public-surface-truth` (deployment SHA + gate states) and `/api/health`.

**Ghidra + REA — loop verdict: WORKS.** No standalone Ghidra MCP bridge was dossiered in the sweep (Ghidra appears 4×, all inside D1) — REA itself is the bridge. REA v7.0.0 verified at source (MIT, morluto/rea, cloned): doctor passes with JDK 25 (JDK 21 is rejected by REA's bridge; doctor names the fix); `rea analyze` on the `hello_gse` binary produced canonical Evidence JSON via Ghidra 12.2; `rea decompile` returned main/compute pseudocode matching the prior raw-Ghidra run; a C reconstruction built from that evidence passed **9/9 differential cases** vs the original binary. MCP smoke: stdio initialize OK, **274 tools** listed (tools/call not separately exercised — same provider path proven via CLI; gap G3).

## WS2 — Datasets: pulled and tested ($0)

**Karmane diff test (situational test #1) — diff = 0, ADOPT as eval harness.** The free HF artifact is a **727-row / 87-column sample** (19–40 rows/season, 1999–2025 + Jan-2026 playoffs), not the full 27-season table; the full 14,552 rows are paid via Gumroad (spend-gated G7, not bought). License/provenance **resolved**: **CC BY 4.0** (repo card); provenance self-declared per row (`source_url` = nflverse `games.parquet`). Diff vs nflverse over all 727 rows: **rest_days 100.00% · opponent_rest_days 100% · roof 100% · closing_total 100% · div_game 100% · team_score 100%**; spread matched 3/727 naively but **727/727 after sign-convention alignment** (Karmane uses betting notation; its `ats_margin = margin + team_spread_line` identity holds 727/727, moneyline-corroborated). Conclusion: features verified; build the full join in-house free rather than buying the table.

**SDQL bake-off (test #2) — Primary: SportsDatabase.** Guest tier works (8 queries, no account). Counts, SDB vs nflverse/ESPN equivalent: post-bye road fav **38 vs 50**; TNF home **129 vs 129 exact**; divisional home dog **261 vs 259**; home dog off bye **29 vs 38**; NBA B2B road **931**; NBA 3rd-straight-night road **90**; NBA home rest-advantage **1,055**. Row cross-check (13 Week-5-2024 games): 6/13 exact line+total, **13/13 within 1.0 pt**. Caveat: ~24–25% definitional drift on bye/rest semantics — SDB is a slicing tool; in-house tables stay the count of record. **KillerSports: BLOCKED** — JS SPA, query URLs return shell with no extractable content, 0/10 spots runnable without a live browser (gap G4).

**Ref stack (test #3) — recompute matches.** RotoWire totals-vs-close recomputed from nflverse (2,024 games): **16/16 crews within ±0.80 pts of RotoWire, 13/16 within ±0.35, median |Δ| 0.20** (Smith RW +2.0 vs recomputed +2.10; Hill −1.1 vs −0.91; worst: Eck 0.0 vs +0.80). Hussey home ATS 59.0% recomputed vs RW 60%. Game-count deltas trace to swing-ref attribution (Torbert 91 vs 118). NFL Savant spot-check: Rogers profile 12.4 flags/g, OPI 0.46 vs league 0.31; independent 2025 PBP recompute: Rogers 13.31 flags/g, OPI 0.375 vs league 0.265 (×1.42 — direction confirmed). Five-crew flags/g recomputed: Cheffers 14.62, Hochuli 14.50, Rogers 13.31, Smith 12.47, Novak 11.76. Football Zebras: Week 15 assignments not yet posted (only DAL@SEA = Brad Rogers published) — forward-assignment join waits for Zebras (gap G5, time-gated).

**NBA rest + refs (test #4) — rest table built and validated.** stats.nba.com timed out from this VM (hoopR route blocked), so the table was built via the ESPN API: **2,471 games / 4,942 team-games**; B2B win% .4633, road B2B .4379, rest-advantage ≥2d .5842. Cross-check vs published splits: 2024-25 B2B **452 team-games, 202–250** vs published 450, 201–249; 2025-26 **446, 214–232** vs published 441, 213–228 — validated. Crew FTA-rate test not run (officials feed unreachable from this VM; gap G6).

**StatMuse (test #6 partial) — terms-gated, not just pay-gated.** No free API tier: unauthenticated call returns **401**; API/MCP require StatMuse+ ($20/mo); the **non-commercial term is confirmed** at developer.statmuse.com and ToS §9 (no third-party/commercial use without an enterprise deal) — unusable as a GSE source of record regardless of price. Web spot query returned 422. 0/10 spots executable free.

**DRatings (test #6) — agreement 2/2 on the only comparable game.** Sunday crews unpublished league-wide; DAL@SEA only: DRatings labels Rogers "Moderate Over Crew" / ML "No Effect" vs RotoWire +1.2 pts-vs-total → agreement 2/2. Slate re-run unblocks when Zebras posts (with G5).

**Steps 5/7:** Stathead free month is **Garrett-gated** (needs his signup; no account created). MLB UmpScorecards / NHL ref tests are spring/dormant lanes, documented in the situational report.

## WS3 — Agent security (sweep test order #1)

**D13 defense-checklist audit — 21 sub-items: PASS 11 · FAIL 4 · PARTIAL 2 · N/A–NOT-VERIFIABLE 4.**
FAILs:
1. **1b** — No local model runtime on the VM (no Ollama/vLLM); all inference transits third-party hops.
2. **2a** — Agent runs as **root (uid=0)**; read-set = whole filesystem. Highest severity; platform-shaped; coordinator-gated (cannot be fixed from inside the agent).
3. **4** — No canary tokens planted anywhere; no tripwire if a workspace/route leaks.
4. **Network** — `0.0.0.0:8899` unauthenticated `python3 -m http.server` verified live (serving scratch `/tmp/testsite`, NOT Reclip; another lane's process — flagged, not touched).

Notable PASSes: connector credentials are surrogate-injected (zero credential variables in env); SSH/.credentials/.env files at 600/700; log-hygiene scan found **0 secret-pattern lines** across the 3 agent logs; OVH stealer IOC absent (no ovhcloud-cli, no `envchecker-*` folder); egress fully proxied with approval socket; MCP inventory clean (fleet bus not listening; repo `.mcp.json` files carry no embedded credentials). PARTIAL: OpenRouter key documented as uncapped in memory with no provider-pinning evidence (Garrett-gated dashboard acts).
**Fixes applied: 2** — `chmod 600` on `~/workspace/your_files/env-mcp-for-agy-2026-12-03.env` (660→600; a real env file) and `~/.gitconfig` (660→600), stat-verified before/after. Nothing touching credentials/auth/sends was done.

**Airlock plugin (verified D5a only; the 404 rpmalouin namesake untouched) — TESTED in sandbox, not wired into production.** Its own suite: **576 passed, 5 skipped**, including its full 362-case attack corpus. Independent canonical payloads: **6/6 caught** — tainted-session webhook exfil BLOCKED (named destination), SSH-key pipe-out BLOCKED (wall), .env upload BLOCKED (wall), base64|sh BLOCKED (bypass), fake-format GitHub token in outbound message BLOCKED (secret), tainted memory-write gated to APPROVE; 2/2 benign controls allowed.

**Agent-Reach — 0 channels tested: blocked, not broken.** Repo cloned to `~/workspace/execution-2026-12-08/agent-reach-sandbox/`, but its install guide failed the runtime's prompt-injection + execution-risk checks when read; per the security notice the installer was not run and the package code was not executed/imported. Unblock: Garrett's explicit go-ahead or a vetted copy (gap G10). (Also: no "Dossier 24" Agent-Reach dossier exists in the sweep report — grep-empty; WS3 worked from the repo ID in the order.)

## WS4 — GSI / Content / fleet tests (sweep test order #4–#6)

**A runtime security notice shapes three results:** the sweep report file failed an execution-risk check when read, and the notice prohibited cloning/installing/running content sourced from it. Those steps were NOT executed (no clone was even attempted — this is not a repo or install failure). Unblocking requires Garrett's explicit approval to clone/install/run the five named repos; exact rerun protocols are written in `ws4-gsi-fleet.md`. Everything doable by other means was done — all repos re-verified at primary source by text fetch.

**Fintan-9B alignment read — COMPLETE.** Fintan-9B is Qwen3.5-9B + a standard PEFT/LoRA adapter (rank 512, 8 of 32 layers, ~130 MB/update) trained by a compiled, **unpublished** learning engine, admitted by a paraphrase quality gate, served via discrete plain-Python routing, with per-fact provenance and exact whole-update rollback. Same freeze-and-partition instinct as GSI Track B, but: offline weight space (Track B: recurrent state at runtime), a **quality** gate where Track B has a **provenance** gate, full-strength routed readout where Track B has a γ-bounded/blind readout, and retention as the goal where Track B has containment. It proves the partition pattern is product-viable; it provides **zero evidence on any Track B security claim** — no adversarial evaluation exists, and the author's own later numbers show served-level benchmark drift (MMLU 77.7→77.5, ARC 94.5→94.0), contradicting "exactly unchanged" except as a routing property.

**MonMem adversarial write test — NOT RUN (blocked, G9).** Held writes: untested locally. Rollback: untested locally. Best available evidence is the author's self-measured bench (live README, "not independently security-reviewed"): 171 scenarios / 5 suites — **151 pass, 0 fail, 20 scenarios under 7 open gap ids**; attack replay 27 known attacks, **2 known misses**; poisoning suite reports poison-reach 0 excluding 2 designed misses (E16 reworded override, SELF self-poisoning) — the dossier's predicted rewording weakness is conceded in the author's own numbers, with rollback as the compensating net. Repo resolved live: calasdan-sketch/monomem (OneMemory redirects to it), MIT, commit eb3cee1, 951 commits.

**hermes-genui zero-drift gate — UNMEASURED (drift unknown, not 0).** No surface was generated (blocked, G9). Per the gate's fail-closed logic, hermes-genui does **NOT** clear for GSE scorecards and stays out of the scorecard path until the seeded test runs and passes. Design risks from the live README: numbers originate in model-emitted block specs, KPI cards compute their own deltas, tables compute totals, locale formatting rewrites displayed values; the author's own 0.4 eval metric scored 6 of 34 boards "not good" on a local Gemma model.

**Evaluation trio — all verified at primary source; smokes not run (G9).**
- **adebench** — exists (commit 2ef7595, 75 commits); **license MIT — the sweep's UNVERIFIED flag is RESOLVED** (LICENSE file + GitHub metadata). Python ≥3.11, zero dependencies. Smallest smoke is service-free with a published expected result (synthetic adapter: 90.0/100, 48 PASS · 5 FAIL · 0 ERROR · 0 SKIP). Fleet wiring = one adapter class per memory under test.
- **agent-cost-bench** — exists (commit 71fdd9c, 18 commits, 0 stars); MIT confirmed. Doubly blocked: the clone/run block, plus it requires an **OpenRouter key (spend — prohibited)** and the external Puffin Coder extension source. Zero-cost salvage documented: reuse its `fixture/` + hidden `tasks/` with a fleet agent as driver.
- **MirrorDimensions** — exists (commit 0ffbbb1, 208 commits, v1.0); **license Apache-2.0 — sweep's UNVERIFIED flag RESOLVED**. Resource flag: requires **16 GB RAM / ~15 GB disk**, above this VM's 6 GB shared allocation — needs a bigger host regardless of approval. Documented first smoke: `rotate-leaked-token` (no API key), expected "1 passed · 0 not passed."

## WS5 — Citation verification + completed experiments

**Citation pass: 30 claim rows checked — 24 VERIFIED · 4 CORRECTED · 2 STILL-UNVERIFIED.** All corrections edited in place in the source reports with `(corrected 2026-12-08: …)` markers:
1. Situational report, Dossier 2 — KillerSports pricing: Basic $19→**$24/mo**, Pro $39→**$49/mo**, Premium $79→**$99/mo** (primary plans page, crawled Dec 8); Trend Vault/Subsets tier gates also moved down-tier.
2. Situational report, Dossier 30 — ClubElo "DEAD as an API" was **overstated**: the CSV API is listed active Nov 3 2026 (no key, history back to 1939); only the Fixtures endpoint was deactivated (Nov 13 2026); the "behind auth / registration closed" claim is marked UNVERIFIED.
3. Sweep report, Dossier 4 §6 — obra/superpowers divergent API figure 178k → **334,322 stars** (Dec 7 2026); the posts' 289k→322.5k trajectory was correct.
4. Sweep report, Dossier 1 — REA star count, dismissed in the sweep as "implausibly large," is **492,786 stars / 118,836 forks** via GitHub API, growth independently corroborated (259k Oct 15 → 291k Oct 17 2026).
5. (Provenance upgrade, value unchanged) Situational report, Dossier 3 — Bet Labs $24.99/mo confirmed correct ($14.99/wk / $24.99/mo / $119.99/yr on actionnetwork.com/pro); its "UNVERIFIED at source" flag replaced with a verified note.

Verified highlights: Agent-Reach **118,409 stars** + v1.6.1 (Nov 1 2026); Nuclei v3.11.1 / Katana v1.9.0 / Ghidra 12.2 confirmed latest and matching local installs; SportsDatabase and Stathead pricing exact at primary source; Karmane coverage 1999-09-12→2026-01-17 and RotoWire's 2,045 games / Nov 4 2026 update confirmed verbatim; Dragos canary study, Railway breach, OVH stealer (GHSA-862f-55f5-vmvw), and FBref's Jan 20 2026 advanced-data end all verified at primary sources. Still unverified: hermes-official-plugins stars (already marked UNVERIFIED in the sweep) and minor registry star counts (not load-bearing).

**Completed experiments digest — 10 documented.** Strongest three:
1. **Dragos canary experiment** — ~2M unique-secret prompts (Jul–Nov 2026): ≥3 providers breached, stolen AWS keys used within hours, tens of thousands of AWS calls, secret URLs fetched from >50% of prompts to one lab's models including ~⅔ of ZDR ones. This is the empirical case for the D13 checklist.
2. **Fintan-9B author's battery** — taught-material QA 6.0%→94.0%; sealed news day 91% vs LoRA 13–16%; 4-day retention 91.9% vs 84.9%/70.9%; MMLU/GSM8K/ARC unchanged (author-run only, method unpublished — a lead, not evidence).
3. **REA's published case studies** — Aegis: 3,077 APK classes narrowed to one class, reconstruction passed 133 tests + RFC 6238 cases; DX-Ball: matched the original across 3,205 cases, 63 compiled bytes reproduced exactly.
Absences recorded as findings: **no primary hard-number benchmark exists for Nuclei or for Katana crawl coverage**; MonMem's answer accuracy tied plain BM25 (53% vs 53%).

---

## Alignment matrix — tonight's material finds × Garrett's systems

Verdicts: **WIRED NOW** = verified in the artifact · **TESTED** = ran, result stated · **QUEUED** = reason stated · — = no material alignment.

| Find | GSE engine | GSI Track B | Fleet infra | Family Shield | Content OS | Revenue |
|---|---|---|---|---|---|---|
| Nuclei (v3.11.1, templates v10.5.4) | — | — | TESTED (own-site scan; SSL/DNS subset clean, full run in flight G1) | TESTED (same run is the defensive baseline) | — | — |
| Katana (v1.9.0) | — | — | TESTED (667 endpoints inventoried) | TESTED (vault-exposure verdict CLEAN via direct probes) | — | — |
| Ghidra 12.2 + REA v7.0.0 | — | QUEUED (no Track B binary target named yet) | TESTED (loop works: 9/9 differential, 274 MCP tools listed) | TESTED (RE capability proven on sample) | — | — |
| Airlock plugin (D5a) | — | — | TESTED (sandbox: 576 suite passes, 6/6 payloads caught; NOT wired into production paths — wiring is QUEUED on Garrett's go, G11) | TESTED (same evidence) | — | — |
| D13 defense checklist | — | — | TESTED (audit: 11 PASS / 4 FAIL / 2 PARTIAL; 2 config fixes WIRED NOW — chmod 600 ×2, stat-verified) | TESTED (checklist is the shield baseline) | — | — |
| Agent-Reach | QUEUED (G10 — install blocked by security notice) | — | QUEUED (G10) | — | QUEUED (G10) | — |
| MonMem / OneMemory | — | QUEUED (G9 — adversarial test blocked; author bench only) | QUEUED (G9) | — | — | — |
| Memory cluster (other 8 systems) | — | QUEUED (dossiered in sweep; adversarial tests not in tonight's executable set — follow-on after MonMem, G9 protocol applies) | — | — | — | — |
| Fintan-9B | — | TESTED-by-read (alignment documented: same partition instinct, zero security evidence; no GPU run per order) | — | — | — | — |
| hermes-genui | — | — | — | — | QUEUED (G9 — drift UNMEASURED; fail-closed: barred from scorecard path until the seeded test passes) | — |
| adebench | — | QUEUED (G9 — verified MIT, smoke protocol ready) | QUEUED (G9) | — | — | — |
| agent-cost-bench | — | — | QUEUED (G9 + spend-gated: needs OpenRouter key, G8) | — | — | — |
| MirrorDimensions | — | — | QUEUED (G9 + host-gated: needs 16 GB RAM host, G12) | — | — | — |
| Karmane table (CC BY 4.0) | TESTED (diff = 0 on 727 rows; ADOPTED as eval harness — artifact on disk in ws2/; production features stay in-house) | — | — | — | — | — |
| SportsDatabase SDQL | TESTED (guest tier live; primary slicing tool; ~24–25% definitional drift vs in-house counts) | — | — | — | — | QUEUED (paid $25/mo tier is spend-gated, G7) |
| KillerSports SDQL | QUEUED (G4 — SPA blocks non-browser access) | — | — | — | — | QUEUED (pricing corrected: $24/$49/$99; spend-gated anyway) |
| Ref stack (Zebras × RotoWire × Savant) | TESTED (recompute matches: 16/16 crews ±0.80, median Δ 0.20; Savant direction confirmed ×1.42) | — | — | — | — | — |
| NBA rest table (ESPN build) | TESTED (2,471 games built + validated vs published splits) | — | — | — | — | — |
| StatMuse | TESTED (verdict: unusable — 401 free, $20/mo, non-commercial ToS §9 bars GSE use) | — | — | — | — | — |
| DRatings | TESTED (2/2 agreement on the one comparable game; slate re-run with G5) | — | — | — | — | — |
| SDQL-adjacent trend surfaces (Bet Labs / Action Primer / TeamRankings) | TESTED-by-read (Bet Labs price verified $24.99/mo; LEARN-ONLY per situational report; consensus spots are inverse signals) | — | — | — | — | — |

## Final gap audit — everything still open, with the unblock

| # | Open item | Reason | Exact unblock | Gate |
|---|---|---|---|---|
| G1 | Nuclei full-library run incomplete (6.7% at WS1 close, 0 matched) | VM egress proxy caps throughput at ~0.76 req/s | None needed — run is **still executing** (PID 14332, `ws1-raw/nuclei_gse.jsonl`); ~7 h to completion, then read the JSONL. Faster path: run from a non-proxied host | Time |
| G2 | Katana headless pass returned 0 URLs in 115 s | Headless mode vs proxy/TLS from this VM (deep crawl PID 14333 also still executing) | Retry headless against www with proxy env inherited + longer timeout; or run from Garrett's Windows box | Time/tooling |
| G3 | REA MCP tools/call not exercised end-to-end | Time; CLI path proved the same provider | One MCP client session calling analyze + decompile tools on hello_gse | None — rerun protocol in ws1 |
| G4 | KillerSports bake-off half (0/10 spots) | JS SPA; no extractable content without a live browser | Browser-task run (Garrett's Chrome) against killersports.com query URLs, or their paid API (spend-gated) | Browser / money |
| G5 | Ref-stack forward join (Week 15 Zebras assignments) + DRatings slate re-run | Zebras hasn't posted Week 15 assignments (only DAL@SEA published) | Re-run when Zebras posts (expected mid-week); both joins are scripted in ws2 | Time |
| G6 | NBA crew FTA-rate vs totals-residuals test | Officials feed unreachable from this VM (stats.nba.com timeouts) | Pull officials data via a residential-IP route or Garrett's Windows box, then run the scripted test | Tooling |
| G7 | Spend-gated items (not bought, per order): Karmane full table (Gumroad), SportsDatabase $25/mo tier, StatMuse+ $20/mo (also ToS-barred), KillerSports tiers | Garrett's no-spend rule for this run | Garrett's explicit purchase approval per item; note the Karmane full table is unnecessary — in-house join replaces it free | **Garrett (money)** |
| G8 | agent-cost-bench smoke | Needs an OpenRouter key (spend) + external Puffin Coder source | Garrett-approved capped OpenRouter key, or use the documented zero-cost fixture salvage | **Garrett (money)** |
| G9 | MonMem adversarial test, hermes-genui drift test, adebench + MirrorDimensions smokes — not run | Runtime security notice prohibited clone/install/run of repos sourced from the sweep report file | **Garrett's explicit approval to clone/install/run the five named repos** (monomem, hermes-genui, adebench, agent-cost-bench, MirrorDimensions); exact rerun protocols are written in ws4 | **Garrett (approval)** |
| G10 | Agent-Reach channels untested (0 channels) | Its install guide failed the runtime's prompt-injection + execution-risk checks; installer not run | Garrett's explicit go-ahead, or a vetted copy of the installer | **Garrett (approval)** |
| G11 | Airlock not wired into production agent paths | Wiring a guardrail into live paths is a production change beyond this run's sandbox scope | Garrett's go + a staged rollout (one agent first, per sweep test order #1) | **Garrett (approval)** |
| G12 | MirrorDimensions host requirement (16 GB RAM / ~15 GB disk) | This VM has 6 GB shared | Run on Garrett's Windows box or any ≥16 GB host | Hardware |
| G13 | D13 FAILs 1b / 2a / 4 / network-8899 | 1b no local runtime (infra choice); 2a agent-as-root is platform-shaped; 4 canaries not planted (needs a decision on placement); 8899 server is another lane's process | Coordinator/Garrett decisions per item in ws3; none fixable unilaterally from inside this run | **Garrett / platform** |
| G14 | Stathead free-month test (situational step 5) | Requires Garrett's signup (identity) | Garrett creates the account; the 3-query test protocol is in the situational report | **Garrett (tap)** |
| G15 | PRAW Reddit lane (from the sweep's own gap audit) | Credential-gated | Garrett creates a "script" app at reddit.com/prefs/apps → client_id/secret into the credential store | **Garrett (tap)** |
| G16 | Firecrawl-dependent verifications (Covers, OddsShark, from the situational report) | Firecrawl credits exhausted (−2/1,000) | Credit renewal **Dec 22, 2026**, then one scrape pass | Time |
| G17 | hermes-official-plugins star count; minor registry star counts | GitHub API 404/rate-limit during checks; already marked UNVERIFIED in the sweep | Re-check when API access cooperates; not load-bearing | Time |
| G18 | No standalone recon-trio report file existed to update | The install job's findings lived in `~/workspace/tools/recon-smoke/` logs | This close-out + ws1-recon.md are the record; smoke logs preserved | Closed by this report |

**Closed by this run (for the record):** vault-exposure question (CLEAN, probe-proven) · Karmane license/provenance (CC BY 4.0, nflverse-sourced) and the diff test itself (0) · SDQL primary chosen (SportsDatabase) · ref-stack recompute validation · NBA rest table built + validated · StatMuse question settled (ToS-barred) · REA loop proven (9/9) · Airlock detection proven in sandbox (576 + 6/6) · D13 audit executed with 2 fixes live · adebench/MirrorDimensions license flags resolved (MIT / Apache-2.0) · 4 citation corrections + 1 provenance upgrade landed in the source reports · ClubElo "dead API" claim corrected · Fintan-9B alignment documented.

*Source reports updated in place: sweep report (2 corrections), situational report (2 corrections + 1 provenance upgrade). Gap audits in both reports should be read together with the table above, which supersedes their open-item lists as of Dec 8, 2026.*
