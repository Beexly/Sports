# Week 12 Black Friday DEN @ PIT 360 Dossier & Engagement Pack (2026-11-27)

## 1. Pregame Environment, Live NWS Acrisure Weather & Stage-0 Roster Truth

- **Matchup:** Denver Broncos (`8-2-0`, `PF 236 / PA 210`, sole #1 AFC West following Buffalo's `13-10` Thanksgiving win over KC) at Pittsburgh Steelers (`6-4-0`, `PF 214 / PA 202`, AFC North)
- **Kickoff & Venue:** Friday, Nov 27, 2026, `2:00 PM CT / 3:00 PM ET` on Prime Video at **Acrisure Stadium** (outdoor grass, Pittsburgh, PA)
- **Live NWS Hourly Weather (`PBZ` Grid):** `42F` dropping to `41F`, sustained **`17 mph SW` wind**, **`83% -> 93%` Light Rain probability** across the kickoff window.
- **Line Movement (Stage 5 Benchmark):**
  - Opening Spread `DEN -1.5` steamed to `DEN -4.5` (`-114` / `PIT +4.5 -105`); Moneyline `DEN -237 / PIT +196`.
  - Opening Total `41.5` steamed hard down to **`37.5`** (`Over +101 / Under -121`).
- **Verified Starters & Stage-0 Exclusions (`as_of: 2026-11-27`, `230` league exclusions):**
  - **Starting QBs:** `Bo Nix` (`DEN`) vs `Mason Rudolph` (`PIT`). `Aaron Rodgers` (`PIT`) midweek release excluded with zero snaps.
  - **DEN Out / IR / Suspension:** `J.K. Dobbins` (`RB`, Suspension), `Taylor Rapp` (`S`, Out), `Sai'vion Jones` (`DE`, Out/IR), `Jonah Elliss` (`LB`, IR), `Caleb Lohner` (`TE`, IR), `Tyler Badie` (`RB`, Questionable / Stage-0 IR guard kept excluded in primary build).
  - **PIT Out / IR:** **`Alex Highsmith` (`LB`, Out)** (live Nov 27 ESPN override vs season PFR defense totals), `Mason McCormick` (`G`, IR - Dislocated), `Gennings Dunker` (`G`, IR), `Ben Skowronek` (`WR`, IR), `Michael Pittman Jr.` (`WR`, IR).
  - **Questionable Monitored:** `Cole Holcomb` (`PIT LB`), `DeShon Elliott` (`PIT S`), `Nick Herbig` (`PIT LB`).

---

## 2. Football Film, Behind-the-Line Passing & Damaged-Series Matchup Read

- **Short-Pass & Screen Volume vs Wet Wind (`Behind-LOS Profile`):**
  - Denver attempts **`27.18%` of all passes behind the line of scrimmage (`78 / 287`)**, completing `65.39%` for `10.10` YAC per catch (`-0.174` EPA/play) against a Steelers defense that allows only `19.44%` behind-LOS volume with tight underneath tackling (`-0.319` EPA allowed).
  - Pittsburgh throws behind the line at **`22.67%` (`73 / 322`)** (`75.34%` comp, `9.16` YAC/rec) and shifts sharply into heavy early-down rushing with backup QB `Mason Rudolph` and interior offensive line guards `Mason McCormick` + `Gennings Dunker` sidelined.
- **Series Recovery After Negative Plays (`Damaged-Series Conversion`):**
  - Denver converts **`21.43%`** of damaged series after a sack, TFL, or setback penalty (`6 / 28`, down from `71.83%` on clean series), facing a Steelers front that forces damaged series on `50` drives even before `Highsmith`'s absence shifts pressure duties to `T.J. Watt`, `Nick Herbig`, and interior push.
  - Pittsburgh converts **`22.4%`** of its own damaged series, placing a premium on staying ahead of the chains with `Jaylen Warren` and `Rico Dowdle` in slick rain conditions.
- **Personnel & Red-Zone Script Highlights:**
  - `Jonah Coleman` carries Denver's lead backfield load with `J.K. Dobbins` suspended; `Bo Nix` relies on short rhythm throws to `Courtland Sutton`, `Pat Bryant`, `Jaylen Waddle`, and `Evan Engram`.
  - Pittsburgh counters with heavy run cadence (`Jaylen Warren` + `Rico Dowdle` committee) and quick-release targeting toward `DK Metcalf` and `Pat Freiermuth` (`Darnell Washington` inline blocking heavy behind backup guards).

---

## 3. Converged Simulation Summary & Pass Discipline (Internal Research Log)

- **13-Round Continuous Simulation Marathon (`130,000` worlds / `17,744,908` snaps):**
  - Unmarket-anchored Coach-First baseline: **`PIT 20.49` vs `DEN 16.23`** (`PIT +4.40` mean margin, `PIT 63.55%` win prob, Welford win-prob SE **`0.001335`**, `Total 36.72`, `cross_round_total_sd = 0.1057`).
  - Book-anchored sensitivity (`DEN -4.5`, `37.5`): `DEN 20.77` vs `PIT 14.80`, `Total 35.57` (`Under 37.5` `62.48%`); pushing Acrisure gusts to `22 mph` rain compresses passing variance and boosts `PIT +4.5` cover probability `+2.74` points (`45.68% -> 48.42%`) with `Total 35.55`.
- **Game-Line Pass Discipline (All 6 Main Sides/Totals = `PASS`):**
  - `DEN -4.5 (-114)`: `PASS` (`24.25%` unanchored cover vs `50.98%` market).
  - `PIT +4.5 (-105)` & `PIT ML (+196)`: Quarantined as `PASS` because raw spread (`+26.73` points) and ML (`+30.88` points) exceed the `+12`-point Stage-5 divergence audit ceiling.
  - `Total Under 37.5 (-121)`: `PASS` (`55.10%` vs `52.39%` implied = `+2.71` points net edge on a `41.5 -> 37.5` steamed number).
- **7-Suite `360` Full-Market Scan & Compiled Card:**
  - Evaluated `76 / 76` market types (`1,438` unique prop evaluations, `118` two-sided live Bovada/DK lines).
  - Compiled `week12_den_pit_official_confidence_card_2026_11_27.json`: **`4` official singles** (`62/100` max confidence, strictly behind member paywall) + **`3` GAME_ENV research anchor parlays**.
  - Sealed web delivery (`week12-sovereign-sealed-slate.json`) exposes `3` redacted `>= 57/100` member stubs + `4` public documented `PASS` cards under `GSE_SOVEREIGN_MASTER_ENGINE_V69` (`639` kernels).
- **DK Showdown `#157076` MILP Portfolio (`data/engine/week12_den_pit_dk_showdown_157076_optimal_2026_11_27.json`):**
  - Cash Optimal Captain: `Mason Rudolph` CPT + `Jaylen Warren`, `Jonah Coleman`, `Chris Boswell`, `Jaylen Waddle`, `Pat Bryant` (`70.05` projected median DK pts, `$50k` cap).
  - GPP 20-Max Portfolio Lead Captain: `Jaylen Warren` CPT + `Jonah Coleman`, `Rico Dowdle`, `Chris Boswell`, `Pat Bryant`, `Roman Wilson` (`70.04` pts).
  - **0.0% exposure** across all 21 Cash+GPP lineups to `J.K. Dobbins`, `Alex Highsmith`, `Taylor Rapp`, `Mason McCormick`, and `Aaron Rodgers`.

---

## 4. Ready-to-Deploy Engagement & Pack Conversion Copy (Public-Safe, Zero Leaked Picks)

> Copy rules verified: Zero specific official pick legs, prop lines, or DFS Captain prescriptions exposed in public posts; zero banned jargon; zero percentage confidence strings; clear direct links to `/packages`, `/ev`, `/tools`, `/record`, and `/standings`.

### A. X Thread (5 Posts - Black Friday Pregame Film + Pack Funnel)

- **Post 1 (Hook + Receipts):**
  Yesterday's Thanksgiving Merkle Sniper went `2-0 (+0.91u)`: `CHI -1.5` (`39-35`) & `PHI +8.5` (`39-38`) sealed pre-kickoff and settled clean.

  Now Week 12 rolls into Black Friday `DEN (8-2) @ PIT (6-4)` at 2:00 PM CT.

  Before touching a wet-weather 37.5 total at Acrisure, look at what 17.7M simulated football snaps just flagged:
- **Post 2 (Weather + Trench Reality):**
  Pittsburgh kickoff weather right now: `42F`, `17 mph SW wind`, `83-93% light rain` on grass.

  Meanwhile:
  - `Alex Highsmith` ruled OUT for Pittsburgh (big edge-rush hit vs season box score stats)
  - `J.K. Dobbins` SUSP for Denver -> `Jonah Coleman` carries backfield volume
  - `Mason Rudolph` starts behind two Steelers backup guards (`Mason McCormick` & `Gennings Dunker` IR)
- **Post 3 (Film Signal):**
  Underneath separation decides rainy games.

  Denver throws `27.2%` of all passes behind the line of scrimmage (`10.1` YAC/catch), running straight into a Pittsburgh defense suffocating screen games (`-0.319` EPA/play allowed behind the line).

  We passed ALL 6 main spreads & totals on strict discipline. The real mispricings sit in player & environment splits.
- **Post 4 (Free Tools & Public Ledger):**
  Never bet blind juice on a holiday slate:
  - Check live `+EV` fair odds free at https://www.galaxysportsedge.com/ev
  - Strip sportsbook hold on `/tools/no-vig-calculator` & `/tools/parlay-calculator`
  - Audit every win, loss, and pass publicly at https://www.galaxysportsedge.com/record
- **Post 5 (Direct Pack Sales CTA):**
  Ready for the Black Friday card + Sunday Week 12 unlock?

  - **$14 Black Friday DEN @ PIT & Holiday Pack** (instant access): https://www.galaxysportsedge.com/packages?pack=thanksgiving-5game-pack
  - **$39 Credit-Back Sunday Main Slate** (use code `SHARP20` for $20 off - credited if Sunday misses +EV): https://www.galaxysportsedge.com/packages?pack=sunday-credit-back
  - **$0 Free Whop War Room** (injury wire + public passes): https://whop.com/joined/galaxysportsedge/

### B. Whop / Discord Countdown Broadcasts

- **T-3 Hours (`11:00 AM CT` Morning Push):**
  Black Friday War Room is LIVE for **DEN @ PIT (2:00 PM CT, Prime Video)**.
  Live Acrisure Stadium NWS feed shows **42F, 17 mph SW wind, 83% light rain** after this total steamed from **41.5 -> 37.5** and spread moved **DEN -1.5 -> -4.5**.
  We checked every injury override (`Alex Highsmith OUT`, `J.K. Dobbins SUSP`, `Taylor Rapp OUT`, `Mason McCormick IR`, `Mason Rudolph` at QB) and passed the bloated game lines cleanly while isolating 4 sharp player execution mismatches + 20-max Showdown constructions behind the member gate.
  Grab the **$14 Black Friday Pack** now at `galaxysportsedge.com/packages?pack=thanksgiving-5game-pack` or claim the full **$39 Sunday Credit-Back Slate** with **`SHARP20`** (`$19` after code). Free injury drops stay live in the **$0 Whop War Room**.
- **T-90 Minutes (`12:30 PM CT` Official Inactives Check):**
  Official 90-minute NFL inactive list drops now - monitoring `Cole Holcomb (PIT LB - Q)` and `Tyler Badie (DEN RB - Q)` against our final weather/pressure sensitivity sweeps. Every line is already stress-tested for wet-wind drive compression before cutoff. Unlock the sealed card at `galaxysportsedge.com/packages`.
- **T-30 Minutes (`1:30 PM CT` Final Kickoff Call):**
  30 minutes to kickoff at Acrisure. Thanksgiving Merkle Sniper hit `2-0 (+0.91u)` cleanly yesterday, and our sealed `DEN @ PIT` card closes at `2:00 PM CT`. Grab instant member access (`$14` Black Friday or `$39` Sunday Credit-Back w/ code `SHARP20`) before kick: `galaxysportsedge.com/packages`.
