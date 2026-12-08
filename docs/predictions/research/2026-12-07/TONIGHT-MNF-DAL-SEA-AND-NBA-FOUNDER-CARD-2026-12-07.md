# Tonight Personal Founder Card - MNF (DAL @ SEA) & NBA Dec 7

- **Generated UTC:** `2026-12-08T00:24:13Z` (T-90m live pregame check)
- **Surface Classification:** Internal personal founder research only (`publishAllowed: false` on public `/picks`; `0` official MNF plays added to public card)
- **Public Official Card Reality:** `data/published/active_sniper_card.json` holds `7` Sunday Week 13 plays (`generated_at_utc: 2026-12-06T16:51:09Z`) and `0` MNF plays.

## 1. MNF Live Game-Day Truth (`DAL @ SEA` - ESPN Event `401873108`)

- **Kickoff UTC:** `2026-12-08T01:15:00Z` | **Venue:** Lumen Field (Seattle, WA)
- **Live ESPN Odds (DraftKings):** `SEA -6` | Over/Under `51.5` (O `-102.0` / U `-117.0`) | Moneyline `DAL 219` / `SEA -267`
- **De-Vigged Market ML Implied Probability:** `DAL 0.3011` vs `SEA 0.6989` (vs SEA `-263` ML banned under Stage-5 `-175` cap)
- **ESPN Stadium Conditions:** `Light rain`, `50F`, `gust 21 mph`
- **Layer-5 WeatherNext/NWS Window (`KBFI` ASOS):** `windMean=12.62 mph`, `obsWind=13.8 mph (temp 50.0F)`, `P(>=15mph)=0.25`, `precipProb=0.44`, `CRPS=0.629 mph` -> `totalsDelta=-0.419 pts`, `passEpaDelta=-0.0101`, `fg45Delta=-0.0238`

### Live ESPN Inactives & Injury Status
- **DAL:** KaVontae Turpin (WR): Out; Elijah Klein (G): Out; Jonathan Mingo (WR): Out; Devin Moore (CB): Out; Jake Ferguson (TE): Out
- **SEA:** Nick Mullens (QB): Out; Abraham Lucas (OT): Out; Chase Lundt (OT): Out; Jadarian Price (RB): Out; Jarran Reed (DT): Out

## 2. MNF Stage 1-5 Simulation & Candidate Audit

- **Confirmed Starting QBs (Stage 1):** `DAL Dak Prescott` vs `SEA Sam Darnold` | `SEA RB1 Zach Charbonnet` bellcow posture (`Jadarian Price Out`, `George Holani IR`)
- **10k Sinkhorn-Knopp Score Distribution:** `DAL 23.52` - `SEA 28.03` (mean margin `SEA +4.51`, mean total `51.54` vs live `O/U 51.5`, p25-p75 total `43.75-58.6`)
- **Conservation Check (`pot_sinkhorn`):** DAL `pass=249.6 / rec=249.6` & `rush=110.62`, SEA `pass=259.91 / rec=259.91` & `rush=144.57`

| Engine Candidate | Odds | Fair Prob | Model Prob | Raw EV | Verdict | Integrity / Line Audit |
|---|---:|---:|---:|---:|---|---|
| DAL Cowboys +7.0 (SPREAD) | -112 | 0.5057 | 0.5459 | +3.33% | PERSONAL_LEAN_ONLY (HOLD OFFICIAL CARD - 0 MNF PLAYS) | Line moved from DAL +7.0 to DAL +6.0; Sinkhorn mean margin is SEA 4.5 vs market SEA 6.0 |
| Emanuel Wilson Rushing Yards OVER 19.5 (Rushing Yards) | -110 | 0.4955 | 0.5874 | +12.14% | PASS | Auto-quarantined: raw model EV +12.14% exceeds +12.0% divergence cap; Active roster verified in ESPN 401873108 / Stage-1 active set |
| Tory Horton Receiving Yards OVER 2.5 (Receiving Yards) | -114 | 0.5044 | 0.5961 | +11.91% | PASS | Active roster verified in ESPN 401873108 / Stage-1 active set |

> **Founder Gate Finding:** Notice `Emanuel Wilson Rushing Yards OVER 19.5` in the Sunday-generated Stage-5 candidate list is an active SEA RB (`active-dk-nfl-pool.json` $4,200 + Pinnacle `1641871884`) whose raw edge (`+12.14%`) exceeds the `+12.0%` model divergence quarantine cap - it is explicitly quarantined here (`PASS`). Meanwhile `DAL +7.0` moved to `+6.0` on live boards, eliminating the stale +7/+6.5 hook cushion. Do NOT force an official MNF bet.

## 3. Live Multi-Sport Pick'em `+EV` Scanner (`/api/ev`) - Top Pinnacle Discrepancies

- **Live `/api/ev` Feed Timestamp:** `2026-12-08T00:12:51.955774+00:00` | **Public Preview Rows:** `3` (`+15` gated, total `18`)

| Sport | Player / Leg | Platform | Line / Dir (Mult) | Sharp Ref (Fair Prob) | 5-Flex / 6-Flex EV | Pinnacle Matchup Ref |
|---|---|---|---|---:|---:|---|
| NBA | Stephen Curry (Assists) | Underdog | UNDER 3.5 (1.13x) | 4.5 (0.4804) | +19.83% / +16.34% | 1641854122 |
| NBA | Yves Missi (Rebounds) | PrizePicks | OVER 6.5 | 6.5 (0.5617) | +12.32% / +18.98% | 1641871077 |
| NBA | Naz Reid (3-Pointers Made) | Underdog | UNDER 1.5 (1.12x) | 2.5 (0.4842) | +17.83% / +14.57% | 1641870903 |


## 4. Student-t Copula SGP Audit & DraftKings Showdown (`DAL @ SEA`) Construction Core

- **Stage-5 Public SGP Status:** BANNED until multi-week OOS verification (`sgp_policy: PERSONAL_FOUNDER_RESEARCH_ONLY`).
- **If Playing Personal MNF Showdown / Correlated Script (DAL +6 / SEA 51.5):**
  - **Primary SEA Control Core (Lumen Field Rain/Gust Script):** `Zach Charbonnet` CPT (`Jadarian Price` Out; heavy red-zone & ground share if wind/rain persists) + `Sam Darnold` + `Jaxon Smith-Njigba` / active SEA WR2 paired with `Dak Prescott` + `CeeDee Lamb` (`George Pickens` leverage pivot; `Jake Ferguson` Out boosts target concentration on DAL WRs).
  - **Student-t Tail Note (`df=5`):** Positive correlation between `Dak Prescott` Pass Yds and `CeeDee Lamb` Rec Yds (`rho ~ +0.62`) + negative correlation with `Zach Charbonnet` Rush Att (`rho ~ -0.28`) favors single-game game-stacking in GPP Showdown rather than isolated un-correlated 2-leg SGP chalk.

## 5. NBA Dec 7 Evening Board (`/api/props/nba` & `/api/ev`)

- **Live `/api/props/nba` Timestamp:** `2026-12-07T22:05:20Z` | **Preview Rows:** `3` (`+153` gated, total `156`) | **NBA `+EV` Preview Scanner Legs:** `3`

| Matchup | Player | Market | Line (Fair) | Side (Conviction) | Edge% / EV% |
|---|---|---|---:|---|---:|
| GSW@NOP | Stephen Curry | PRA | 28.5 (fair 35.4) | OVER (64/100) | +4.0% / +1.1% |
| CHA@TOR | Grayson Allen | PTS | 12.5 (fair 15) | UNDER (63/100) | +4.0% / +0.8% |
| MIA@IND | Pelle Larsson | PTS | 9.5 (fair 10.7) | OVER (63/100) | +3.9% / +0.8% |

