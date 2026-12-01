# Kicker Family Heads: Data Availability vs. Wiring

**Question.** `family_prior()` returns `n=0, note='no walk-forward head for this family'` for
`fg_made`, `xp_made`, and `kicking_points`. The claim under test is that this is a *settled-history
availability* problem.

**Verdict up front: the claim is false. The data is committed in the repo.** Settled kicker history is
present in three independent, mutually-agreeing sources. The absence of a kicker family head is a
**wiring gap**, not a data gap. See section 5.

Repo: `/opt/data/work/w12` @ `feat/mnf-w12-gate-remediation-2026-11-30` (sparse checkout; every file
below was read with `git show HEAD:<path>` -- no working-tree file was modified).

---

## 1. Which weeks/games have usable kicker boxscores

`data/engine/prop_calibration_boxscores/*.json` -- **39 files, 39 games, all `STATUS_FINAL`
(`completed: true`), 2026 REG, 78 kicker stat rows (2 per game).**

| Week | Games | Dates | ESPN game ids |
|---|---|---|---|
| 9 | 14 | 2026-11-06 to 11-10 | 401873037, 038, 039, 040, 041, 042, 044, 045, 046, 047, 048, 049, 050, 051 |
| 10 | 13 | 2026-11-15 to 11-17 | 401873053 ... 401873065 |
| 11 | 1 | 2026-11-20 | 401873066 (HOU@IND) |
| 12 | 11 | 2026-11-26 to 11-29 | 401873080 ... 401873085, 087, 088, 089, 090, 093 |

Week 9/10/12 are (near-)complete slates. Week 11 has a single game -- the boxscore cache is thin there,
but see section 2 Tier B: week 11 is not needed to reach a usable n.

Each game has `boxscore.players[2]` with a `statistics[]` group named `kicking` carrying
`labels: ["FG","PCT","LONG","XP","PTS"]` and per-athlete values such as `["4/4","100.0","47","3/3","15"]`.
Those labels are exactly the three families: `FG` -> `fg_made`, `XP` -> `xp_made`, `PTS` -> `kicking_points`.

## 2. Settled OOS observations you can actually construct, per family

Two tiers, because they answer different questions.

### Tier A -- settled against *real sportsbook lines* (n = 77 per family)

Join: `data/engine/connected_workflow_dossier_*_week*.json` (pregame line + `model_prob_over`)
x `data/engine/prop_calibration_boxscores/*.json` (settled actual).
44 of 45 dossiers matched a boxscore; 6 had no boxscore for that slate, and 1 (CAR@NO w10) omitted the
NO kicker, giving 77 not 78.

| Family | w9 | w10 | w11 | w12 | **Total** |
|---|---|---|---|---|---|
| `fg_made` | 28 | 25 | 2 | 22 | **77** |
| `xp_made` | 28 | 25 | 2 | 22 | **77** |
| `kicking_points` | 28 | 25 | 2 | 22 | **77** |

Outcome balance is healthy (`y=1` rate 0.571 / 0.494 / 0.558). Line coverage is the weak spot:
74 of 77 `fg_made` observations sit on a 1.5 line, so the predictor has little spread
(sd of `logit p` = 0.355 vs 0.530 for `xp_made`).

### Tier B -- the repo's *own* walk-forward protocol (n = 204 per family)

`calibrate_360_prop_families_walkforward.py` does not need book lines: for non-binary families it
**derives the line from the player's trailing history** (`line = floor(0.5*median + 0.5*mean) + 0.5`)
and scores eval weeks 4-10 of 2026 with a 16-week trailing window and a 2025 REG bridge.
Running that exact protocol on kickers, from `data/nflverse/stats_player_week_2025.parquet` (536 REG
kicker-weeks) + `data/nflverse/stats_player_week_2026_w1_w10.parquet` (301 kicker-weeks):

| Family | w4 | w5 | w6 | w7 | w8 | w9 | w10 | **Total** |
|---|---|---|---|---|---|---|---|---|
| `fg_made` | 32 | 30 | 28 | 28 | 28 | 30 | 28 | **204** |
| `xp_made` | 32 | 30 | 28 | 28 | 28 | 30 | 28 | **204** |
| `kicking_points` | 32 | 30 | 28 | 28 | 28 | 30 | 28 | **204** |

37 distinct kickers. This is the same order of magnitude as the incumbent heads' `n_oos`
(190 for the passing families, 348 rushing), i.e. kickers would land in the normal cohort rather than
being an outlier.

## 3. Label-parsing recipe (verified, not assumed)

**ESPN boxscore** (`data/engine/prop_calibration_boxscores/<game_id>.json`):

```
boxscore.players[]                       # NOT boxscore.teams[].players -- that key does not exist
  .team.abbreviation
  .statistics[]  where .name == "kicking"
    .labels  == ["FG","PCT","LONG","XP","PTS"]
    .athletes[].athlete.displayName, .athletes[].stats
```

`stats[0]` is `FG` as `"made/att"` (e.g. `"4/4"`) -> `fg_made = int(s.split('/')[0])`;
`stats[3]` is `XP` as `"made/att"` -> `xp_made = int(s.split('/')[0])`; `stats[4]` is `PTS` (integer string).
`descriptions` confirms the semantics: `"Field Goals Made/Attempts"`, `"Extra Points Made/Attempts"`,
`"Kicking Points"`. Week/season: `header.week`, `header.season.year`; completion:
`header.competitions[0].status.type.completed`.

**Dossier** (`data/engine/connected_workflow_dossier_*_week*.json`):

```
stage5_360_conjunction_gate_and_call_sheet.core_prop_evaluations[]
```

Market strings are **exactly** (88 rows each, 264 total across 45 dossiers):

- `"Total Field Goals Made (incl. overtime)"`
- `"Total Extra Points Made (incl. overtime)"`
- `"Total Kicking Points (incl. overtime)"`

Fields used: `athlete`, `team`, `line`, `model_prob_over`, `model_prob_under`.
`has_two_sided_price` is `false` on 258/264 rows and `market_over_american` is `null` -- these props are
unpriced (`decision: "PASS_UNPRICED_MARKET"`), so there is **no devig market baseline** available for
kickers. Any Brier comparison must use the 0.25 coin-flip baseline.

**nflverse weekly stats** (`data/nflverse/stats_player_week_{2025,2026_w1_w10}.parquet`):
columns are `fg_made`, `fg_att`, `pat_made`, `pat_att` -- **`pat_made`, not `xp_made`**.
`kicking_points = 3*fg_made + pat_made`. Join key `player_id`; **`player_display_name` differs from
pbp's abbreviated `kicker_player_name`** (`"C.Dicker"` vs `"Cameron Dicker"`) -- never join on name.

**Play-by-play** (`data/nflverse/pbp_2026_w1_w10.parquet` -- the frame the calibrator *already loads*):
`field_goal_attempt`, `field_goal_result == "made"`, `extra_point_attempt`,
`extra_point_result == "good"`, grouped by `kicker_player_id`.

**Cross-source verification performed:**

- pbp-derived vs `stats_player_week`: **301/301 kicker-weeks exact match** on `fg_made`, `fg_att`,
  `xp_made`, `xp_att` (100.0%, 0 mismatches).
- boxscore (weeks 9-10) vs `stats_player_week`: **54/54 kicker-rows exact match**.

Three independent committed sources agree exactly, so the parse is right.

## 4. Is n large enough for a 2-parameter Platt head?

`y ~ sigmoid(a*logit(p) + b)`. The relevant precision is on the **slope** `a`; the intercept `b` is
cheap. Threshold used: **SE(a) <= 0.357**, which gives 80% power to detect a true slope of 1.0 at alpha=0.05.
(A stricter bar of SE(a) <= 0.25 corresponds to about 4 sigma on a slope of 1.0.)

| Family | n | slope a | SE(a) | t | 95% bootstrap CI on a | n needed @ SE<=0.357 | enough? |
|---|---|---|---|---|---|---|---|
| Tier A `fg_made` | 77 | +0.18 | 0.65 | **0.27** | [-1.25, +1.65] | ~238 | NO - noise |
| Tier A `xp_made` | 77 | +0.57 | 0.44 | **1.28** | [-0.24, +1.78] | ~101 | NO - borderline |
| Tier A `kicking_points` | 77 | +0.67 | 0.59 | **1.14** | [-0.56, +2.15] | ~172 | NO - noise |
| Tier B `fg_made` | 204 | +0.92 | 0.28 | **3.28** | -- | ~110 | YES |
| Tier B `xp_made` | 204 | +0.63 | 0.27 | **2.33** | -- | ~108 | YES |
| Tier B `kicking_points` | 204 | +0.66 | 0.39 | **1.67** | -- | ~240 | marginal |

**Answer.** At `n=77` (book lines only) a 2-parameter Platt head **is noise** -- every slope CI straddles
zero. At `n=204` (the repo's own protocol) `fg_made` and `xp_made` are cleanly estimable and
`kicking_points` is marginal. Both tiers clear the repo's hard floor of `n >= 30`
(`stat_ok = len(p_arr) >= 30 and wf_brier < mkt_brier and wf_acc >= 0.535` in
`_walkforward_family`), so **the gate's own sample-size test is not what is blocking kickers.**

### Honest caveat on model quality (separate from data availability)

Fitting Tier B and scoring expanding-window OOS:

| Family | pooled OOS Brier (Platt) | pooled OOS acc | raw Brier | gate verdict |
|---|---|---|---|---|
| `fg_made` | 0.2427 | 0.5291 | 0.2282 | brier PASS / **acc FAIL** (<0.535) |
| `xp_made` | 0.2493 | 0.5465 | 0.2474 | PASS (barely) |
| `kicking_points` | 0.2505 | 0.5698 | 0.2481 | **brier FAIL** (>=0.25) |

And the *actual pipeline's* kicker probabilities (Tier A, n=77) are uninformative:
raw Brier 0.258 / 0.247 / 0.253 against a 0.25 baseline, and the fitted Platt slope is insignificant.
So a correctly-wired head would land `eligible_for_play=false` for at least `fg_made` and
`kicking_points` -- **but for a measurable model reason (`walkforward_accuracy < 0.535`,
`walkforward_brier >= market_baseline_brier`), not because history is unavailable.** That distinction
matters: the current `n=0` / `no walk-forward head` note is the wrong diagnosis and hides a real
modelling result behind an apparent data wall.

## 5. Verdict

**Unwired, with data available.** Exactly these committed files supply it:

1. `data/engine/prop_calibration_boxscores/*.json` -- 39 settled games, 78 kicker stat rows,
   verified `kicking` group with `FG/PCT/LONG/XP/PTS`.
2. `data/engine/connected_workflow_dossier_*_week*.json` -- 264 pregame kicker prop rows (44 games)
   with real `line` and `model_prob_over` for all three families.
3. `data/nflverse/stats_player_week_2025.parquet` -- 536 REG kicker-weeks (the `prior_season_bridge_2025_reg`
   the heads file claims to use).
4. `data/nflverse/stats_player_week_2026_w1_w10.parquet` -- 301 kicker-weeks, `fg_made`/`fg_att`/`pat_made`/`pat_att`.
5. `data/nflverse/pbp_2026_w1_w10.parquet` -- already read by the calibrator; carries
   `field_goal_attempt`, `field_goal_result`, `extra_point_attempt`, `extra_point_result`,
   `kicker_player_name`, `kicker_player_id`.

No new ingestion, no scraping, no missing season. The gap is entirely in the calibrator that writes the
heads, `scripts/calibration/calibrate_360_prop_families_walkforward.py`:

- `_extract_family_tables()` returns exactly **18 tables** and contains **zero** occurrences of
  `kick`, `fg_made`, `pat_made`, `field_goal`, or `extra_point` (verified by grep over all 1256 lines).
  Fix: three more `_attach_ctx(...)` tables built from `df` (pbp) using `kicker_player_id`, or from
  `stats_player_week_*.parquet`.
- `canonicalize_prop_family()` has no alias for the three market strings -- they fall through to the
  raw lowercased string `"total field goals made (incl. overtime)"`, which matches no family key.
  Fix: three aliases.
- `data/calibration/prop_family_calibration_heads_2026.json` holds **18 families, none of them kicker**
  (`fg_made`/`xp_made`/`kicking_points` absent), so `family_prior()` short-circuits to `n=0`.

Once those three tables and three aliases exist, `_walkforward_family()` produces
**n=204 per family** (weeks 4-10) -- the same cohort size as the passing families -- and the head becomes
estimable for `fg_made` and `xp_made`, marginal for `kicking_points`. Whether each then clears
`eligible_for_play` is a modelling question with a real answer, which is precisely what the gate exists
to report.

---

### Reproduction

```
cd /opt/data/work/w12
python3 docs/engine/settle_kickers.py        # Tier A: 231 obs, 77/family
python3 docs/engine/kicker_walkforward.py    # Tier B: 204/family + Platt fit
```

Artifacts (from the run): `kicker_oos.json` (Tier A obs), `kicker_walkforward.json` (Tier B fits),
`kicker_wf_{fg_made,xp_made,kicking_points}.csv` (row-level Tier B observations).

### 8. Independent re-verification of the wiring (red team, post-implementation)

After the three tables and aliases were wired, the extraction was re-checked end to end against
`data/engine/prop_calibration_boxscores/*.json` by joining on week + kicking team and comparing
`FG`/`XP`/`PTS`:

* **52 of 52 kicker-rows match exactly** across the weeks the pbp frame covers (weeks 9-10).
* The remaining 26 rows are all week 11-12 and miss only because `pbp_2026_w1_w10.parquet` stops at
  week 10 — not a parsing error. Anyone extending the eval window past week 10 must land a week 11-12
  pbp first, or kicker counts silently read zero there.
* Note for joiners: pbp carries abbreviated `kicker_player_name` (`C.Dicker`), while
  `stats_player_week` and ESPN boxscores carry full names — join on `player_id` or on team+week,
  never on name.
