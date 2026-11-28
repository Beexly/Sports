# Per-Requirement Spec Compliance: w1-s06 (AGENT_BRIEF.md Part 3 #1-#5 Capture Backlog)

Spec: `docs/data-sources/research/2026-11-27/intel-plus/AGENT_BRIEF.md` (Part 3 `#1-#5`, lines `43-50`).

Code & Evidence Read:
- `intelligence/intel_plus_2026_11_27/engines/pinnacle_snapshot_loop.py:1-200`
- `intelligence/intel_plus_2026_11_27/engines/pinnacle_periods.py:1-105`
- `intelligence/intel_plus_2026_11_27/engines/pin_movement_summary.json`
- `intelligence/intel_plus_2026_11_27/engines/pinnacle.py:1-140` (`matchups` `by_align` at `48-68`)
- `intelligence/intel_plus_2026_11_27/engines/manufacture.py:1-223` (`rows` `WHERE s.book_id != '15'` at `66-80`, `fit_ols_ci` at `96-110`)
- `intelligence/intel_plus_2026_11_27/engines/skew_fit_summary.json`
- `intelligence/intel_plus_2026_11_27/engines/kalshi_periods.py:1-167`
- `intelligence/intel_plus_2026_11_27/engines/period_train_summary.json`
- `intelligence/intel_plus_2026_11_27/engines/dk_draftables.py:1-154`
- `intelligence/intel_plus_2026_11_27/engines/dfs.py:1-157`
- `intelligence/intel_plus_2026_11_27/engines/dk_ownership.py:1-245`
- `intelligence/intel_plus_2026_11_27/engines/ownership_labels.json`
- `intelligence/intel_plus_2026_11_27/engines/tests/test_dk_and_snapshot.py:1-395`
- `intelligence/intel_plus_2026_11_27/engines/tests/test_dataset_and_periods.py:43-56`

Searches Run:
- `rg -n "teamtotal_home|book_id != '15'|by_align|calibrate_rank_curve_exponent" intelligence/intel_plus_2026_11_27/engines`

## Requirement Verdicts (5 Total: 5 `implemented`)

1. **REQ-S06-01 (Part 3 `#1`: `pinnacle_snapshot_loop.py` + `pinnacle_periods.py` separating `teamtotal_home` vs `teamtotal_away`; `pin_movement_summary.json` `3,534` rows / `574` series `>= 6` snapshots):** `implemented`
   - Verified in `pinnacle_periods.py:31-93`, `pinnacle_snapshot_loop.py:50-170`, and `test_dk_and_snapshot.py:118-215,308-352`.
2. **REQ-S06-02 (Part 3 `#2`: `pinnacle.py` `by_align` `home`/`away` participant alignment + `manufacture.py` `WHERE s.book_id != '15'` sharp-book exclusion + `n = 238..244` OLS `95%` CIs):** `implemented`
   - Verified in `pinnacle.py:58-68`, `manufacture.py:66-147`, `skew_fit_summary.json`, `test_dataset_and_periods.py:43-50`, and revert-proof offline unit tests in `test_dk_and_snapshot.py:217-284` (testing both `book_id='15'` outlier exclusion and `P_mod.matchups` `by_align` `away`/`home` mapping).
3. **REQ-S06-03 (Part 3 `#3`: `kalshi_periods.py` `6,491` settled period rows across `1H`, `1Q-4Q`, `1I`, `F5` with non-zero `close_ts`):** `implemented`
   - Verified in `kalshi_periods.py:56-165`, `period_train_summary.json`, `test_dataset_and_periods.py:52-56`, and `test_dk_and_snapshot.py:355-368`.
4. **REQ-S06-04 (Part 3 `#4`: `dk_draftables.py` `399` active W12 players + `dfs.py` DST salary reservation so `8/8` slots fill under `$50,000`):** `implemented`
   - Verified in `dk_draftables.py:54-120`, `dfs.py:73-127`, and `test_dk_and_snapshot.py:21-86`.
5. **REQ-S06-05 (Part 3 `#5`: `dk_ownership.py` post-lock contest CSV / `--cookie-file` parser, `calibrate_rank_curve_exponent`, and `ownership_labels.json`):** `implemented`
   - Verified in `dk_ownership.py:42-195` (`parse_standings_csv`, `fetch_standings_csv_with_cookie`, `calibrate_rank_curve_exponent`, `evaluate_against_proxy`) and `test_dk_and_snapshot.py:88-116,286-307`. As explicitly noted in `AGENT_BRIEF.md:49` and `ownership_labels.json:3`, DraftKings returns HTTP `401` on `exportfullstandingscsv` without an authenticated browser session cookie, so `ownership_labels.json` is currently populated from the tracked 6-row benchmark CSV while `--contest-id` + `--cookie-file` is wired for live operator exports.
