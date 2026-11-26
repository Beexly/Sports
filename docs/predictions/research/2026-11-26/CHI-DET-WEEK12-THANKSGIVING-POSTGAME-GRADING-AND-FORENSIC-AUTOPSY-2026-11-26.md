# CHI @ DET Week 12 Thanksgiving Post-Game Grading & Forensic Autopsy (CHI 39, DET 35)

**Event:** ESPN `401873081` (Week 12 Thanksgiving Game 1, Ford Field indoor dome)  
**Final Score:** **CHI 39, DET 35** (`Total = 74`, `CHI -4`, Quarters: CHI `0-10-14-15`, DET `3-16-7-9`)  
**Closing Market (DraftKings):** `CHI -1.5` (`-104` / DET `+1.5` `-115`), `O/U 56.5`, ML `CHI -119` / `DET +101`  
**Merkle Integrity (`week12_thanksgiving_merkle_commitment.json`):** Verified fail-closed (`merkle_root = efc819cd0843deaf96e42a8b7ff9d5101e1f2bf6482c9f26f4c6bac740a9b6df`, frozen `2026-11-26T15:53:00Z`).

---

## 1. Executive Ledger Across Every Pre-Game Surface

| Surface | Record | Risked (u) | Net Units | ROI | Key Takeaway |
|---|---:|---:|---:|---:|---|
| **Merkle Member Sniper Card (`w12_tday_2026_12_chi_det_spread`)** | **1-0-0** | 0.50 | **+0.4545u** | **+90.9%** | `CHI -1.5 (-110)` cashed cleanly (`59/100`, `p_mean 0.5892`). |
| **Official Tracked Singles (`week12_chi_det_official_confidence_card`)** | **2-5-0** | 3.39 | **-1.3644u** | **-40.3%** | Over-exposed to Coach-First `46.4` Under bias + `0.5 INT` coin-flips (`0-2`, `-0.90u`). |
| **Research-Only Anchor Parlays (`operator_research_only`)** | **1-4-0** | 3.48 | **-1.7050u** | **-49.0%** | `DET +12.0` anchor went `3-0`, `Alt Total U64.5` anchor went `0-2` (74 actual). |
| **Calibrated Sniper Quantiles (`[q25, q75]`)** | **2/10 IQR** | n/a | n/a | n/a | `Swift rush_yds` (65) and `Goff pass_yds` (313) hit IQR; `Gibbs` (205 vs `77.51`) & `Loveland` (5 vs `40.44`) blew past tails. |

---

## 2. Ticket-by-Ticket Grading & Causal Anatomy

### A. Member Sniper Spread (`1-0-0`, `+0.4545u`)
- **WIN:** `CHI -1.5 (-110, 0.50u)` -- Bears won `39-35` (+4 margin), converting `7-14` on 3rd down, `2-3` on 4th down, committing zero INTs, and finishing with Caleb Williams' `6`-yd TD to Rome Odunze with `0:03` left. The Calibrated Sniper model (`projected_home_margin: -2.7`, `projected_total: 56.99`) correctly disagreed with both the Coach-First sim (`DET -7.04`) and market (`CHI -1.5`).

### B. Official Tracked Singles (`2-5-0`, `-1.3644u`)
| Pick ID | Selection | Odds | Units | Model Mean / p50 | Actual | Grade | Profit (u) | Why It Won or Lost |
|---|---|---:|---:|---:|---:|---|---:|---|
| `W12_CHI_DET_S5_01` | Jared Goff UNDER 0.5 INT | -170 | 0.36 | 0.43 / 0.0 | 1 | **LOSS** | -0.3600 | Dillon Thieneman intercepted Goff. Paying `-170` on a binary `<= 0` event gave no safety margin against 36 pass attempts in a shootout. |
| `W12_CHI_DET_S5_02` | Caleb Williams OVER 0.5 INT | -135 | 0.54 | 1.04 / 1.0 | 0 | **LOSS** | -0.5400 | Caleb threw 44 passes (`345` yds, `2` TD) with **0 INT** under Ben Johnson's quick-read/screen rhythm; 4 sacks without forcing reckless throws. |
| `W12_CHI_DET_S5_03` | Luther Burden III UNDER 62.5 Rec Yds | -115 | 0.63 | 59.23 / 56.0 | 44 | **WIN** | +0.5478 | Burden got `7` targets (`3/44`), but Bears receiving share tilted heavily to Swift (`7/97`) and Odunze (`6/87/2`). |
| `W12_CHI_DET_S5_04` | Sione Vaki OVER 17.5 Rush+Rec Yds | -120 | 0.44 | 21.71 / 20.0 | 15 | **LOSS** | -0.4400 | `19` rushing yds + **`-4` receiving yds** (`2` catches behind LOS) = `15` total. Gibbs' `21/205/3` explosion starved RB2 clean touches. |
| `W12_CHI_DET_S5_05` | D'Andre Swift UNDER 47.5 Rush Yds | -115 | 0.49 | 45.97 / 44.0 | 65 | **LOSS** | -0.4900 | Ignored both (1) **revenge spot** in Detroit (`162` scrimmage yds incl. `30`-yd TD) and (2) Calibrated Sniper's `q50 = 51.31` & `+0.1389` snap velocity. |
| `W12_CHI_DET_S5_06` | Rome Odunze UNDER 48.5 Rec Yds | -115 | 0.43 | 48.17 / 44.0 | 87 | **LOSS** | -0.4300 | Sim `mean = 48.17` was only `0.33` yds below book `48.5` (thin artificial edge built on `46.4` game-total compression); Odunze scored `41`-yd & `6`-yd TDs. |
| `W12_CHI_DET_S5_07` | Isaac TeSlaa UNDER 19.5 Rec Yds | -115 | 0.40 | 19.30 / 17.0 | 0 | **WIN** | +0.3478 | DET condensed targets into St. Brown (`10`), Williams (`9`), LaPorta (`5`), and Gibbs (`5`); TeSlaa saw `1` target / `0` catches. |

### C. Research-Only Anchor Parlays (`1-4-0`, `-1.7050u`)
- **WIN:** `W12_CHI_DET_PARLAY_02` (`DET +12.0` [-4] + `Luther Burden III U62.5` [44], `+150`, `0.71u`) -> **`+1.0650u`**.
- **LOSSES (`4`):**
  - `PARLAY_01` (`Alt Total U64.5` [74] + `Burden U62.5` [44], `-0.7500u`) & `PARLAY_06` (`Alt Total U64.5` + `Odunze U48.5` [87], `-0.6200u`): `Alt Total U64.5` anchor died at 74 because Coach-First projected `46.4` against a `56.5` dome total.
  - `PARLAY_04` (`DET +12.0` + `Swift U47.5`, `-0.6700u`) & `PARLAY_05` (`DET +12.0` + `Caleb O0.5 INT`, `-0.7300u`): Anchor won easily (`DET +12.0` went `3-0`), killed by the losing single legs.

---

## 3. Forensic Root-Cause Findings (What Worked, What Failed & Why)

1. **Smoking Gun -- Unreconciled Coach-First Sim vs. Market & Calibrated Sniper:**
   - The Coach-First 10K world projected `46.4` total (`-10.1` pts below DraftKings `56.5`) and `DET -7.04` (`-8.54` pts away from `CHI -1.5`). Meanwhile, the Calibrated Sniper model (`56.99` total, `CHI -2.7`) nailed `CHI -1.5` (`+0.4545u`). Because Stage 5 prop/parlay derivation pulled straight from the uncentered `46.4` world (`CHI 19.7` implied vs `39` actual), the card systematically bought Chicago Unders (`Swift U47.5`, `Odunze U48.5`, `Burden U62.5`) and `Alt Total U64.5`.
   - Crucially, **`Swift` (`q50 51.31` vs `47.5` line, `snap_velocity +0.1389`) was already flagged ABOVE the line by Calibrated Sniper**, yet Coach-First (`45.97`) published `UNDER 47.5` anyway.
2. **Revenge Narratives & Former-Coordinator Edge Worked Across Both Sidelines:**
   - **Amon-Ra St. Brown** (`7/146/0` on `10` targets, `28` long vs former OC Ben Johnson) exceeded even his Coach-First `p90` (`137.26`).
   - **D'Andre Swift** (`9/65/1` rushing + `7/97/0` receiving = **`162` scrimmage yds**) dominated his former team at Ford Field. Look at the miss on his checkdown role: Coach-First projected `9.16` rec yds (`1.48` catches) vs `97` actual (`7` catches).
   - **Ben Johnson** (`39` pts, `458` yds, `7-14` 3rd down, `2-3` 4th down, `0` INTs, GW drive at `0:03`) beat Detroit's pass defense cleanly despite 4 sacks.
3. **MatchQuarters F1 Empirical Test (`2026-11-26 AM Sweep`):**
   - **Run defenses leaky (CONFIRMED):** Combined `392` rushing yds (`DET 246`, `CHI 146`). Jahmyr Gibbs rushed `21` times for `205` yds (`9.8` avg) and `3` TDs (including a `70`-yd TD). Yet season-lagging `opp_dvp` (`0.8358`) labeled Gibbs `TOUGH_UNDER` with `q50 = 77.51` (while Coach-First `128.49` / `p90 204.88` captured his true ceiling!).
   - **DET pass-defense execution (REFUTED IN 4Q):** Detroit yielded `345` gross / `312` net passing yds and two 4th-quarter explosive TD drives (`41`-yd Odunze TD, `6`-yd GW Odunze TD).
4. **Why Two Low-Share Plays Differed (`TeSlaa` vs `Loveland`):**
   - Low-target WR4 Under (`Isaac TeSlaa U19.5`, `0` actual) worked because primary target trees (`St. Brown` + `Williams` + `LaPorta` + `Gibbs`) soaked up `29/36` targets in a close shootout.
   - `Colston Loveland` (`FAVORABLE_OVER`, `q50 40.44` rec yds / `4.12` rec) collapsed (`1/5`, `1` fumble lost) as Swift's `8` checkdowns + Odunze's `9` targets + Bears tight ends Sam Roush (`5/31`) and Stephen Carlson (`2/30`) cannibalized TE1 volume after his early fumble.

---

## 4. Permanent Rules Implemented (`LL-2026-11-26-076` .. `LL-2026-11-26-080`)

- **`Rule 76 (CRITICAL)`:** *Market-Anchor Divergence Circuit Breaker* -- Freeze directional Under props & Unders/Alt-Total-Under anchors whenever `|coach_sim_total - market_total| > 4.5` or `|coach_sim_spread - market_spread| > 4.0` without explicit KL-tilt re-centering or structural evidence explaining the gap.
- **`Rule 77 (CRITICAL)`:** *Revenge Narrative & Positive-Snap-Velocity Under Veto* -- Do not publish skill-player Unders in documented former-team / former-coordinator revenge matchups when `snap_velocity > 0` or `calibrated_q50 > book_line` (e.g., `D'Andre Swift U47.5` & `Amon-Ra St. Brown`).
- **`Rule 78 (HIGH)`:** *`0.5 INT` Rare-Event Variance & `-150` Juice Cap* -- Ban `UNDER 0.5 INT` tickets priced worse than `-150`, cap at max 1 INT prop per game, and apply Beta-Binomial shrinkage on turnover-worthy plays before crossing `-130`/`-170`.
- **`Rule 79 (HIGH)`:** *Recency Run-Execution Guard Over Lagging `opp_dvp`* -- Override season-lagging `TOUGH_UNDER` labels (`Gibbs 77.51` vs `205`) when MatchQuarters/L4 defensive run-execution metrics or Coach-First `p50` signal leaky explosive-run vulnerability (`> 40%` gap).
- **`Rule 80 (HIGH)`:** *Cross-Surface Directional Coherence, Dome Alt-Total-Under Anchor Ban (`>= 50.5`), & RB2 Checkdown/Cannibalization Guard* -- Require Calibrated Sniper and Official Tracked cards to pass a cross-surface sanity check, forbid `Alt Total Under` parlay anchors in dome games with `market_total >= 50.5`, and add negative-screen / RB1-runaway variance haircut to RB2 `rush+rec` Over tickets (`Sione Vaki`).
