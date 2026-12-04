# Antigravity GSE + GSI Rollout Handoff Report (2026-12-01 / 2026-12-02)

Branch across all GSE/GSI workspaces: `feat/antigravity-full-rollout-2026-12-01`
Isolated worktree: `C:\Users\Garrett\Sports-worktrees\antigravity-full-rollout-2026-12-01` (`tier1-rollout`, PR #1313, CodeQL, `main`, and worktree pruning untouched)

## 1. Repository Commit Map

| Repo | Branch | Latest Commit(s) | Summary |
| :--- | :--- | :--- | :--- |
| `Beexly/Sports` (worktree) | `feat/antigravity-full-rollout-2026-12-01` | `c3feeffc4` -> `6818ea747` -> `d83da4957` -> `957b5a3a4` -> `90bc9c17f` -> `3879c431a` -> `00d7902d2` -> Wave 6 | Security scrub & hardening, `$0` router v2, Headroom bench, HITL/Valen gates, OOS Brier reconciliation, WeatherNext 3 TS adapter, Prop-CLV DuckDB audit, real-footage pipeline, `/parlay-mri` OCR bench, SkeleTrack v2 `AdaptiveKalman` TrackEval, isolated Cosmos 3 runner, Wave 6 reports |
| `gse-ml-service` | `feat/antigravity-full-rollout-2026-12-01` | `64053b5` -> `cabccd1` | `gse_calibration_and_reapo_gate.py`, WeatherNext 3 + Earth2Studio + NWS Python adapter, deterministic 4/5 partial-pass & `--revert-paths` coverage (`391 passed, 3 skipped`) |
| `Beexly/gsi-research` | `feat/antigravity-full-rollout-2026-12-01` | `a76e72e` -> `ecf52fb` | C99 `UPTE-CLINICAL v2.0` binary test (`sizeof == 264`), NeuroKit bench, OpenAlex live citation verifier, matplotlib grant figures, DOE SBIR (Dec 16) + Mozilla Track II (Dec 17) LaTeX appendices, AlphaGenome & Velocity-Verlet PDE harness, causal discovery bench (`19 passed`) |
| `galaxy-math-core` | `feat/antigravity-full-rollout-2026-12-01` | `2762586` -> `8306d65` | Zero-peek OOS `alphaevolve_evaluator.py` + `ALPHAEVOLVE-EVALUATOR-CONTRACT.md` (`15 passed`, `ruff` clean) |
| `agent-bus` | `feat/antigravity-full-rollout-2026-12-01` | `6877a6b9` -> `70a1bb36` -> `67c27400` | `gse_slack_hitl_gate.py`, `gse_valen_qa_gates.py`, `sports-leader-mcp 0.10.1` (54 keyless tools, stdio live smoke exit 0, `6 passed`) |
| `Beexly/OmniRoute` (worktree) | `feat/antigravity-full-rollout-2026-12-01` | `76d2e4df8` -> `5699a1478` | Firecrawl `/v1/scrape` -> `/v2/scrape` migration (`21/21` targeted tests passed via `tsx`) + unified `$0` router config (`zero AWS Bedrock`, `zero Alibaba`) |

## 2. Verified Key Metrics

- **Security & Firewalls**: `node scripts/guardrails/secret-scan.mjs --all` (`80,669` files OK, `62 >2MB` skipped); `node scripts/trust-gate.mjs` (`4,178` files OK); `node apps/mobile/scripts/lint-rules.js` (`36` files scanned, `0` violations); `python scripts/guardrails/connected-workflow-dossier-guard.py` (`PASS`); `gsi-research` `clean_room_guard.py` (`0` contamination hits); `tests/ops/test_box_policy.py` (`33/33`).
- **$0 Routing & Compression**: `headroom_compress_bench.py` measured `43.43%` compaction (`20,400,188` -> `11,540,164` bytes across 5 Week 12 dossiers); `agent-bus` stdio smoke connected to `sports-leader-mcp 0.10.1` (`54` tools, live NFL `get_scoreboard` `8,488` bytes).
- **Calibration & REAPO Gate**: Reconciled `phase54_v21` (`2016-2025` `0.217883`, `n=2,751`; `2016-2026` `0.217503`, `n=2,913`) vs `p_v40` (`0.216887`, `1/5 FAIL_REVERT`), `p_v55` (`0.216715`, `0/5 FAIL_REVERT`), `p_v51_shadow_universe` (`0.216385`, **`5/5 PASS`** delta `-0.001117`), and `wiring_order_v2` `gse_shrunk_oos_brier=0.216426`.
- **Media, /parlay-mri & Vision**: `/parlay-mri` local `paddleocr` (`FLAGS_use_mkldnn=0`) extracted all 4 legs (`token_recall = 1.0`, latency `31,350.93 ms`, `tinker_status = skipped_no_tinker_key`); SkeleTrack v2 `AdaptiveKalman` TrackEval across 3 proof plays (`HOTA 0.9664-0.9673`, `MOTA 0.9556-0.9568`, `IDF1 0.9773-0.9779`, `idsw = 0`); `vision/stress_sim/` Cosmos 3 strictly isolated (`ALLOW_PUBLIC_BROADCAST = False`).

## 3. Manual Owner Actions Remaining

1. **Neon Rotation & History Rewrite** (`summer-brook-99380762` / `ep-summer-moon-apv5ccys`): Rotate DB password in Neon Console, update local `.env` + Vercel (`sports-web`) + Cloudflare Workers (`gse-data-refresh`), then run coordinated `git-filter-repo` plan in `docs/security/NEON-HISTORY-SCRUB-AND-ROTATION-RUNBOOK-2026-12-01.md` after PR #1313–#1316 settle.
2. **Anthropic `omniroute` Key (Dec 4 UTC Cutoff)**: Rotate `apikey_014g6uV6phERr85ApjUreN8r` if any workload requires metered Anthropic fallback outside `$0` Ultra / free OpenRouter / NIM routes.
3. **Browser-Only Subscriptions / Quotas (Track 4)**: Submit Google WeatherNext Data Request form (`GOOGLE_WEATHER_API_KEY`); downgrade/cancel Read AI before Dec 3 renewal; cancel Google Skills before Dec 19 renewal.
4. **Hermes `state.db` Archive**: Archive the 14 Dec 1 `tool` test-probe sessions (`Reply with exactly OK*`, `OK #*`, `20261201_154428_6172e4bd`) once gateway is idle.
