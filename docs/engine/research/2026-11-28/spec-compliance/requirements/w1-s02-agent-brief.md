# Per-Requirement Spec Compliance: w1-s02 (AGENT_BRIEF.md Part 1 #1-#8 & AUDIT_AGENT.md)

Spec: `docs/data-sources/research/2026-11-27/intel-plus/AGENT_BRIEF.md` (Part 1 Checks `#1-#8`, Laws `1-6`).
Code & Evidence Read:
- `docs/data-sources/research/2026-11-27/intel-plus/AUDIT_AGENT.md:1-145` (committed in `7ddd7bebd` prior to production code commits `5ed8f34ad` / `c1c52b6ad`, verified via `git log --reverse --oneline origin/main..HEAD`)
- `docs/data-sources/research/2026-11-27/intel-plus/MODEL_BASELINE.md:1-58`
- `intelligence/intel_plus_2026_11_27/engines/dataset.py:50-75`
- `intelligence/intel_plus_2026_11_27/engines/devig.py:1-75`
- `intelligence/intel_plus_2026_11_27/engines/model_baseline.py:1-110`
- `intelligence/intel_plus_2026_11_27/engines/calibration.py:1-90`
- `intelligence/intel_plus_2026_11_27/engines/dfs.py:1-165`
- `intelligence/intel_plus_2026_11_27/engines/tests/test_brief_audit.py:1-315`
- `intelligence/intel_plus_2026_11_27/engines/tests/test_dataset_and_periods.py:16-28`

Searches Run:
- `git log --reverse --oneline origin/main..HEAD`
- `rg -n "def label|ECE|median hold|0\.0019|0\.0028" intelligence/intel_plus_2026_11_27/`

## Requirement Verdicts

1. **REQ-S02-01 (`AUDIT_AGENT.md` written before touching production code):** `implemented`
   - Commit `7ddd7bebd` (`docs(intel): record falsifiable Part 1 pre-flight audit in AUDIT_AGENT.md`) precedes `5ed8f34ad`.
2. **REQ-S02-02 (Check 1-2: `0.500` 1H/full-game ratio with `[0.481, 0.508]` band):** `implemented`
   - Verified in `test_brief_audit.py:62-84` against `pinnacle_periods.csv` (`median = 0.500`, `IQR = [0.481, 0.508]`).
3. **REQ-S02-03 (Check 3-4: `0.0019` Brier delta vs two-way de-vigged fair on initial `3,508` corpus; `0.0028` on expanded `6,504` corpus documented in `MODEL_BASELINE.md`, negative `money_gap` weights):** `implemented`
   - Verified in `test_brief_audit.py:138-178` and `MODEL_BASELINE.md:19-46`.
4. **REQ-S02-04 (Check 5: `ECE ~ 0.02` (`0.0185` / `0.0230` / `0.0290`) and `0.6-0.7` over-confident bin `mean_p > obs_rate`):** `implemented`
   - Verified via `_parse_bin_mean_and_obs` in `test_brief_audit.py:180-204`.
5. **REQ-S02-05 (Check 6: DFS `spend <= 50000`, 8 slots filled, `max_per_team <= 3`):** `implemented`
   - Verified on `399`-player `fixtures/draftables_20261128.json` in `test_brief_audit.py:220-231`.
6. **REQ-S02-06 (Check 7: `devig.py` `4.92%` median hold on initial `3,508` slice and `4.78%` on `6,504`-row `train.jsonl`, `13` unpaired rows dropped):** `implemented`
   - Verified in `test_brief_audit.py:206-218`.
7. **REQ-S02-07 (Check 7b / Law 5: 5 settled rows verified against ESPN scoreboard fixture `fixtures/espn_nba_20261020_20261021.json`; `push` is its own class; invalid/`None` side rejected):** `implemented`
   - Verified in `dataset.py:50-75`, `test_dataset_and_periods.py:16-28`, and `test_brief_audit.py:86-135`.
8. **REQ-S02-08 (Check 8: Live GSE probes `S7 == 200` SVG, `S1`, `S4 == 200` JSON body check, `S2` non-HTML `/admin` probe, executed BEFORE emitting six-verdict compliance summary):** `implemented`
   - Verified in `test_brief_audit.py:232-307` (`check_8` marked `"implemented"` when online probes run and `"undecidable"` if skipped via offline proxy `127.0.0.1:1`).
