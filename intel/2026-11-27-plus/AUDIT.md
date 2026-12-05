# Phase 0 — audit of `intel/2026-11-27/` **as committed on main**

Source of every number below: `git ls-tree -r main intel/2026-11-27/deep` and `git show main:<path>` at
`11146b21`. Nothing is scored from a scratch directory; if it is not on main it scores zero.

## Headline

Two dossier directories are **not on main at all**. `deep/C` (stack and vendor map) committed zero files —
the upload list flattened `G` and dropped `C` — and `deep/G` survived as one loose markdown file with its
17,186-row taxonomy gone. The remaining five are intact and two of them (B, F) are close to production
grade. The floor is real where it exists, and hollow in exactly the places Phase 2 and Phase 5 need most.

## Scores

Completeness / verification / actionability, 0–10, measured against a production pack.

| Dossier | Files on main | Rows | C | V | A | Verdict |
|---|---|---|---|---|---|---|
| A affiliates | 2 | 7 | 8 | 8 | 7 | commission partly directory-sourced; no canonical code table |
| B house rules | 2 | 146 | 9 | 9 | 8 | best file in the set; 18 explicit NOT PUBLISHED |
| C stack/vendor | **0** | 0 | **0** | **0** | **0** | **absent on main** — recoverable from scratch, must be re-committed |
| D audience | 2 | 69 | 7 | 8 | 6 | many EST; no engagement rate, no influencer roster |
| E engines | 16 | — | 8 | 8 | 7 | 68 tests pass; sd_ratio and 8-yard floor hand-set, no holdout |
| F endpoints | 7 | — | 9 | 9 | 8 | three books replayable, Underdog partial, DK page-bound |
| G exchange mechanics | 1 (flattened) | — | 5 | 9 | 6 | file is strong, taxonomy.csv and the G/ layout are gone |
| H product gap | 17 | 61 | 9 | 8 | 9 | surfaces + backlog + do-not-build, weak on measurement |

Weighted floor: **5.4/10**. Higher than a blank page, well below production.

## Missing items

**C (whole dossier)** — no hosts.txt, no CT log, no vendor matrix, no TLS fingerprint per edge. Recovery:
re-commit from the local capture (1,662 host rows, 143 observations, `ct/`, `http/`), then extend with
issuer history, POP map and rate-limit characterisation.

**G** — taxonomy.csv absent; LIP and rebate maths never exercised against a live schedule; no arb scanner,
no settlement-source audit, no non-sports ladders.

**A** — canonical live promo-code table, per-affiliate code mapping, sub-affiliate terms, network offer IDs.
**B** — 24 of 500+ rules, no state matrix, no divergence matrix, no cash-out reversal frequency.
**D** — engagement rate, influencer roster, community inventory, ad-library pull, SEO/backlink profile.
**E** — the holdout. Brier/log-loss/ECE never computed; no correlation model, no news-impact model.
**F** — Underdog pick-em wall, JWT refresh flow, rate limits, IP-reputation thresholds.
**H** — load time and mobile check per surface, hold by market type, GSE accuracy sample.

## Targets carried into Phases 1–8

ladders.db 1M+ · odds.db 100K+ · tape.db 10M · rules.db 3K+ · ads.db 5K+ · surfaces.csv 1K+ · hold.csv 10K+
· settlement_audit.csv 500+ · influencers.csv 1K+ · 15 engines with tests · 9 documents with sources.md.

## Gate

Committed before Phase 1. C recovery is the first commit of Phase 1, ahead of any new ladder work.
