# Spec-to-Code Compliance Master Report (2026-11-28)

Methodology: `spec-to-code-compliance` (`SKILL.md` six-verdict taxonomy: `implemented`, `partial`, `contradicted`, `stronger-than-spec`, `absent`, `undecidable`).
Target Repository: `Beexly/Sports` (`feat/offer-economics`, PR `#1311` synced with `origin/main` `a3b722489`).

---

## 1. Authoritative Specifications Audited

1. `docs/data-sources/research/2026-11-27/intel-plus/AGENT_BRIEF.md` (Part 1 Checks `#1-#8`, Part 2 `#1-#5`, Part 3 `#1-#5`, Laws `1-6`) -> `requirements/w1-s02-agent-brief.md` & `requirements/w1-s06-capture-backlog.md`
2. `docs/data-sources/research/2026-11-27/intel-plus/OFFERS.md` & `Beexly/agent-bus/inbox/from-hermes/2026-11-28-task-108-pricing-and-offer-economics.md` -> `requirements/w1-s04-offer-economics.md`
3. `docs/engine/research/2026-11-28/unified-v6-calibration-fusion-epoch-and-growth-architecture.md` (Sections 1-4) -> `requirements/w1-s07-v6-score-fusion.md` & `requirements/w1-s08-v6-props-cadence-epoch.md`

---

## 2. Six-Verdict Tally Across Audited Requirements

| Domain Slice | `implemented` | `partial` | `contradicted` | `stronger-than-spec` | `absent` | `undecidable` |
|---|---:|---:|---:|---:|---:|---:|
| `w1-s02` (`AGENT_BRIEF` Part 1 `#1-#8` + `AUDIT_AGENT.md`) | 8 | 0 | 0 | 0 | 0 | 0 |
| `w1-s04` (`OFFERS.md` + `TASK-108` Offer Economics + Py Parity) | 8 | 0 | 0 | 1 | 0 | 0 |
| `w1-s06` (`AGENT_BRIEF` Part 3 `#1-#5` Capture Backlog) | 5 | 0 | 0 | 0 | 0 | 0 |
| `w1-s07` (Unified v6 Workstream A: `score_dist_v2` & `market_fusion_v2`) | 7 | 0 | 0 | 0 | 0 | 0 |
| `w1-s08` (Unified v6 Workstreams B & C: Props, Spine, Cadence, Epoch) | 6 | 0 | 0 | 0 | 0 | 0 |
| **Total** | **34** | **0** | **0** | **1** | **0** | **0** |

*Note on `stronger-than-spec` (`1` item in `w1-s04`):* `apps/web/lib/promotions/economics.ts:46-57` and `intelligence/markets/pinnacle_prop_limits_and_offer_ev.py:84-91,259` strip prefix, suffix, and compound-range (`between $10 and $1,000`) qualifying deposits/wagers before reading `maxAmount`, and enforce `!isFreePlay` even when `"winnings paid in cash"` appears alongside `"free bet"`, preventing qualifying-stake inflation that `OFFERS.md`'s simpler regex heuristic did not guard against.

---

## 3. Reverse-Direction Audit (Undocumented Code Behavior)

1. `apps/web/lib/cron/noon-window-guard.ts:110-115`: Preserves manual `?lockWindow=1` / `?forceLockWindow=true` query overrides prior to the `02:30-06:30 CT` sleep-window block to honor `apps/web/lib/packages/__tests__/unlock-cookie.test.ts:60-67`. Documented explicitly in `unified-v6-calibration-fusion-epoch-and-growth-architecture.md:53` so spec and code match.
2. `intelligence/engine/canonical_unified_engine.py:372-388`: Emits `prop_calibration_mode: "SITUATIONAL_LAYER3_BOUNDED_PASSTHROUGH"` (`p_fused == p_mean`) when a caller invokes `evaluate_play_on_canonical_spine` on a confirmed `"GAME_LINE"` candidate without supplying a generative `p_dist_raw`.

---

## 4. Completeness Accounting (`notChecked`, `unverified`, `unreadableDocuments`)

- `notChecked`: `[]` (0 requirements skipped; all 35 discrete requirements across `w1-s02`, `w1-s04`, `w1-s06`, `w1-s07`, and `w1-s08` inspected line-by-line).
- `unverified`: `[]` (0 unverified divergences; every prior divergence caught in Rounds 1-3 was remediated in code/docs and re-verified by unit tests).
- `unreadableDocuments`: `[]` (0 unreadable documents).
