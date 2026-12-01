# Tier-1 Rollout Report, 2026-12-01

Branch: `feat/gse-tier1-rollout-2026-12-01` (Beexly/Sports), pushed, never pushed to `main`. Companion: `gse-ml-service` branch of the same name (commit `205429d`, 8/8 tests).

Rule for this report: a line is only marked DONE if a commit or a tool result from this session backs it. Everything else is NOT DONE or NOT VERIFIED. No secret values appear here.

## 1. Commits on the branch (origin/main..HEAD)

| Commit | Phase | Evidence recorded |
|---|---|---|
| `e3b5e2e2f` | 0 | `box.toml` + `scripts/ops/box_policy.py` wired into overnight runners, `.gitleaks.toml` + `.githooks/pre-commit`, Playwright MCP pin in `.mcp.json` |
| `e9de4cac7` | 1 | corrected `config/gse_model_router_config.yaml` + `validate_router_config.py` (live NIM ids), 3 zero-cost deterministic gates in `gse_zero_cost_gates.py`; 33 tests (validator + gates) |
| `6c03d4a8d` | 1 | vendored `sports-analytic-skills` and demolab skills (provenance noted), promptfoo paid-pick-leak eval 36/36, guard fix for the pattern 'N% confident' |
| `13a44833a` | 2 | grouping-loss + risk-coverage report and reapo CI gate evidence in `docs/tier1-evidence/` |
| `5f328f3b9` | 3 | fail-closed real-footage pipeline `scripts/media/real_footage_pipeline.py`, 9 tests pass |

Final diff vs origin/main: 104 files changed, 10,921 insertions, 2 deletions (most of it vendored skill text).

Pre-commit guards ran on the last commit and passed (tests step, connected-workflow-dossier-guard). No `--no-verify`, no `GSE_DOD_SKIP`.

## 2. Phase status

### Phase 0 (security, secret hygiene)
- DONE (committed `e3b5e2e2f`): `box.toml` runtime policy and its wiring into overnight runners; gitleaks config and pre-commit hook.
- NOT VERIFIED here: the gitleaks history scan result and any rotation findings. The scan output is not recorded in this report, so no claim is made that history is clean. Re-run `gitleaks detect` and attach the exit code before treating Neon rotation as unnecessary.
- NOT DONE: `npx safemcp` run against the `agent-bus` MCP configs, and the `$0` Slack/Telegram HITL approval webhook (Dec 7 deadline). No commit or tool result backs either.

### Phase 1 (router, local decisions, skills)
- DONE: router config validated by `validate_router_config.py`; three deterministic gates (`paid_pick_leak_guard`, `real_footage_qa_gate`, `parlay_mri_slip_bbox_crop`) with tests; promptfoo paid-pick-leak eval 36/36; skills vendored.
- NOT DONE: wiring into `Beexly/OmniRoute` and the `headroom proxy` on port 8787; standing up the Valen-Decision-1.5-2B model on `/v1/systemone` (the three gates are rule-based, not model-backed); Inkling-2-Mini via `TINKER_API_KEY`; Strands `/evals` and SkillEvaluator routing benchmark.

### Phase 2 (calibration and conformal verification)
- DONE: `gse_calibration_and_reapo_gate.py` in `gse-ml-service/verification/` (8/8 tests), run on `data/engine/phase54_v21_oos_games.parquet`.
- BASELINE DISCREPANCY (important). The brief's baseline (0.21642 10-yr, 0.21631 unseen) is NOT reproduced by this artifact:

| Metric | Brief baseline | Measured from artifact | Delta |
|---|---|---|---|
| Brier 2016-2025 (n=2,751) | 0.21642 | 0.21788 | +0.00146 |
| Brier 2022-2025 (n=1,136) | 0.21631 | 0.21861 | +0.00230 |
| Game Total MAE 2016-2025 | 10.617 | 10.709 | +0.092 |

The artifact is the v21 engine log, not the final Omega v4.0 prediction log, so it may simply be a different model. Do not cite the brief numbers as measured here. 2026 rows (n=162, Brier 0.21105) are in the file but excluded from the above.
- Grouping-loss segments measured from the same file (all 2016-2026 rows, n=2,913): dome 0.21743 (n=837) vs outdoor 0.21753 (n=2,076), so no roof gap; home favorite 0.21186 (n=1,875) vs home underdog 0.22769 (n=1,038), so the model is worse when the home team is the dog. Wind, rest-diff and TNF segments are in `docs/tier1-evidence/report_v21.json`; they are not restated here because they were not re-derived in this session.
- reapo 5-run 95 CI gate: all three candidates (`phase55_v22`, `phase71_v32`, `phase72_v33`) FAIL_REVERT because the CI crosses 0. None is promoted.
- BLOCKED: ingest of `andyt338/graded-player-props-mlb-nfl-23-sportsbooks`. The HF API returns 401 and the Kaggle CLI reports 'Authentication required' even though `KAGGLE_API_TOKEN` and `~/.kaggle/access_token` are present, so the stored token is rejected. Not worked around. Owner action below.
- NOT RUN: HQR-WACI, SHAPEffects, ECHO benchmarks. The OOS log holds predictions only, with no feature table to refit on. Also `ahhaque/ECHO` is a 2017 data-stream classifier and `CCaribe9/HQR-WACI` is hourly quantile-regression code for electricity prices (README/contents inspected), so neither is a drop-in for the game Brier gate. SHAPEffects (feature selection under concept shift for regression) is the only plausible fit and needs a feature matrix first.

### Phase 3 (real-footage content, parlay-mri, UX)
- DONE: `scripts/media/real_footage_pipeline.py`. It refuses any source without a provenance manifest (allowed source types only, rights holder, matching sha256, blocked-token scan for synthetic/AI generators), refuses a percent sign in overlay text, detects scenes (PySceneDetect 0.7.3), cuts with ffmpeg and burns a drawtext overlay, and emits Remotion props. 9/9 tests pass (command: `python -m pytest tests/media/test_real_footage_pipeline.py -q`). Tests use a generated colour-block fixture, accepted only when `GSE_PIPELINE_TEST_FIXTURE=1`, flagged `fixture: true` in the report, and never publishable.
- NOT RUN: whisperx captions, auto-editor trim, Remotion render. whisperx and Remotion are not installed; the auto-editor install did not yield a usable executable. The pipeline reports these steps as `skipped_unavailable` rather than faking them.
- NOT DONE: Valen bbox crop + Inkling/RapidOCR/docling accuracy and latency benchmark for `/parlay-mri` (RapidOCR is installed in a scratch venv, nothing benchmarked); `claude-seo` + `agent-browser` QA pass on galaxysportsedge.com.

### Phase 4 (Film Room, grants)
- NOT DONE: TrackEval benchmark of SkeleTrack v2, Valen pre-snap triage, and the PaperOrchestra/PaperBanana LaTeX template for DOE SBIR (Dec 16) and Mozilla Fellowship Track II (LOI Dec 17). Known from the earlier pass: SkeleTrack v2 has no BoT-SORT, only n=2 proof plays, and no HOTA/IDF1.

## 3. Token and Brier before/after
- Brier: no candidate beat the artifact baseline; see section 2. Net change to production model metrics: none.
- Token / cost numbers: NOT MEASURED. The router config was validated structurally only; no before/after token counts exist.

## 4. Owner-Action Checklist for Garrett
1. Refresh the Kaggle token (`kaggle auth login` or a new API token at kaggle.com/settings/api), then ingest the props dataset into a DuckDB/Parquet audit table kept out of training features.
2. Re-run `gitleaks detect` on Beexly/Sports history and review findings. If any hit is real, rotate the Neon credential (project `summer-brook-99380762`). Do not rely on this report for a clean bill.
3. Decide who finishes the Dec 7 HITL webhook replacing Claude Dispatch (not started).
4. Provide logins or approvals for Cloudflare, Mozilla Fellowship and DOE SBIR submissions, and cancel Replit (all manual).
5. Approve the Omega v4.0 source of truth: point me at the real v4.0 out-of-sample prediction log so the 0.21642 / 0.21631 baseline can be reproduced.
6. Approve merge of `feat/gse-tier1-rollout-2026-12-01` after reviewing the 104-file diff (mostly vendored skill docs).
7. If wanted, authorize heavy installs (whisperx, docling, Remotion, TrackEval) for the remaining Phase 3 and 4 items.
