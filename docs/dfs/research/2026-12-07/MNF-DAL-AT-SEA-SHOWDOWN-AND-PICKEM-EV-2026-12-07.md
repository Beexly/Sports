# MNF DAL @ SEA Showdown DFS & Live Pick'em +EV Report (2026-12-07)

- **Generated UTC:** `2026-12-08T00:38:14Z` (T-50m pre-kickoff slate build)
- **Game:** `DAL @ SEA` | **Kickoff:** `2026-12-08T01:15:00Z` | **DraftKings DraftGroup:** `157416` | **ESPN Event:** `401873108`
- **Market & Weather:** `SEA -6`, `O/U 51.5` (O `-102.0` / U `-117.0`), ML `DAL 217` / `SEA -264` | `Lumen Field`: `Light rain`, `50F`, `wind 13.8 mph / gust 21 mph`
- **Conserved Team Projection Targets:** `DAL 23.5` (`pass=244.1`, `rush=110.0`) vs `SEA 28.0` (`pass=237.5`, `rush=145.0`)

## 1. Stage-0 Inactive / Out / IR Exclusions (Hard-Zeroed)

Cross-referenced `apps/web/lib/fantasy/active-dk-nfl-pool.json` (55 DAL/SEA players), live ESPN summary `401873108`, Stage-0 Week 13 truth, and `week13_sunday_snf_mnf_5stage_jev_2026_12_06.json`.

| Player | Team | Pos | Flex Sal | CPT Sal | Hard-Zero Reason(s) |
|---|---|---|---:|---:|---|
| Jadarian Price | SEA | RB | $6,600 | $9,900 | DK_POOL_STATUS_O, ESPN_401873108_INACTIVE_OUT, STAGE1_JEV_OUT_IR, VERIFIED_INACTIVE_FLOOR |
| Drew Lock | SEA | QB | $6,000 | $9,000 | DK_POOL_STATUS_O, STAGE1_JEV_OUT_IR, VERIFIED_INACTIVE_FLOOR |
| Nick Mullens | SEA | QB | $6,000 | $9,000 | ESPN_401873108_INACTIVE_OUT, VERIFIED_INACTIVE_FLOOR |
| Cooper Kupp | SEA | WR | $5,200 | $7,800 | DK_POOL_STATUS_O, STAGE1_JEV_OUT_IR, VERIFIED_INACTIVE_FLOOR |
| Jake Ferguson | DAL | TE | $3,400 | $5,100 | DK_POOL_STATUS_O, ESPN_401873108_INACTIVE_OUT, STAGE1_JEV_OUT_IR, VERIFIED_INACTIVE_FLOOR |
| KaVontae Turpin | DAL | WR | $2,200 | $3,300 | DK_POOL_STATUS_O, ESPN_401873108_INACTIVE_OUT, STAGE1_JEV_OUT_IR, VERIFIED_INACTIVE_FLOOR |
| Jonathan Mingo | DAL | WR | $800 | $1,200 | DK_POOL_STATUS_O, ESPN_401873108_INACTIVE_OUT, STAGE1_JEV_OUT_IR, VERIFIED_INACTIVE_FLOOR |
| Malik Davis | DAL | RB | $200 | $300 | DK_POOL_STATUS_IR, STAGE1_JEV_OUT_IR, VERIFIED_INACTIVE_FLOOR |
| Princeton Fant | DAL | TE | $200 | $300 | DK_POOL_STATUS_IR, STAGE1_JEV_OUT_IR, VERIFIED_INACTIVE_FLOOR |
| Tyler Goodson | DAL | RB | $200 | $300 | DK_POOL_STATUS_IR, STAGE1_JEV_OUT_IR, VERIFIED_INACTIVE_FLOOR |
| Elijah Arroyo | SEA | TE | $200 | $300 | DK_POOL_STATUS_IR, STAGE1_JEV_OUT_IR, VERIFIED_INACTIVE_FLOOR |
| George Holani | SEA | RB | $200 | $300 | DK_POOL_STATUS_IR, STAGE1_JEV_OUT_IR, VERIFIED_INACTIVE_FLOOR |
| Jake Bobo | SEA | WR | $200 | $300 | DK_POOL_STATUS_IR, STAGE1_JEV_OUT_IR, VERIFIED_INACTIVE_FLOOR |
| Robbie Ouzts | SEA | RB | $200 | $300 | DK_POOL_STATUS_IR, STAGE1_JEV_OUT_IR, VERIFIED_INACTIVE_FLOOR |

- **Active RB2 Check:** `Emanuel Wilson` (SEA RB, Classic `$4,200`, Showdown FLEX `$2,800` / CPT `$4,200`) is ACTIVE behind `Zach Charbonnet` (`Jadarian Price Out`, `George Holani IR`) and projected at `7.08` DK PPR pts (`41.5` rush yds, `4.5` rec yds, `0.29` total TDs).
- **Stale Pool Catch:** `Nick Mullens` (`$6,000` FLEX, tagged `JAX` in stale pool JSON) is confirmed `Out / INACTIVE` for `SEA` on live ESPN `401873108` (`2026-12-08T00:02Z`) and hard-zeroed (`0.0`).

## 2. Conserved T-50m DraftKings Showdown Projections (All Active Conserved Players)

| Player | Team | Pos | Flex Sal | CPT Sal | Pool Before | T-50m Proj | Floor | P90 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Jaxon Smith-Njigba | SEA | WR | $11,600 | $17,400 | 29.9 | 27.25 | 19.47 | 41.90 |
| CeeDee Lamb | DAL | WR | $10,800 | $16,200 | 18.8 | 21.46 | 15.33 | 33.00 |
| Sam Darnold | SEA | QB | $9,400 | $14,100 | 19.9 | 18.20 | 14.98 | 24.26 |
| Dak Prescott | DAL | QB | $10,400 | $15,600 | 20.4 | 17.86 | 14.70 | 23.80 |
| Zach Charbonnet | SEA | RB | $7,600 | $11,400 | 10.9 | 16.90 | 12.76 | 24.69 |
| George Pickens | DAL | WR | $8,800 | $13,200 | 14.0 | 15.41 | 11.01 | 23.69 |
| Javonte Williams | DAL | RB | $9,000 | $13,500 | 14.7 | 13.98 | 10.56 | 20.42 |
| Jason Myers | SEA | K | $5,400 | $8,100 | 11.6 | 9.40 | 7.35 | 13.25 |
| AJ Barner | SEA | TE | $4,400 | $6,600 | 6.4 | 8.87 | 6.10 | 14.09 |
| Brandon Aubrey | DAL | K | $5,000 | $7,500 | 10.0 | 8.40 | 6.57 | 11.84 |
| Seahawks | SEA | DST | $4,000 | $6,000 | 7.4 | 8.20 | 5.41 | 13.45 |
| Ryan Flournoy | DAL | WR | $4,800 | $7,200 | 8.4 | 8.05 | 5.75 | 12.38 |
| Rashid Shaheed | SEA | WR | $4,200 | $6,300 | 5.4 | 7.23 | 5.17 | 11.12 |
| Emanuel Wilson | SEA | RB | $2,800 | $4,200 | 10.7 | 7.08 | 5.35 | 10.34 |
| Brevyn Spann-Ford | DAL | TE | $3,000 | $4,500 | 3.2 | 5.57 | 3.83 | 8.85 |
| Kendre Miller | DAL | RB | $1,400 | $2,100 | 5.2 | 4.91 | 3.71 | 7.17 |
| Cowboys | DAL | DST | $3,600 | $5,400 | 4.5 | 4.40 | 2.90 | 7.22 |
| Tory Horton | SEA | WR | $2,000 | $3,000 | 4.6 | 3.99 | 2.85 | 6.14 |
| Eric Saubert | SEA | TE | $1,600 | $2,400 | 1.2 | 2.46 | 1.69 | 3.91 |
| Brady Russell | SEA | RB | $400 | $600 | 0.8 | 1.58 | 1.19 | 2.31 |
| Jashaun Corbin | DAL | RB | $2,400 | $3,600 | 3.3 | 1.51 | 1.14 | 2.21 |
| Velus Jones Jr. | SEA | RB | $200 | $300 | 1.3 | 1.31 | 0.99 | 1.91 |
| Nick Kallerup | SEA | TE | $200 | $300 | 0.8 | 1.11 | 0.76 | 1.76 |
| Luke Schoonmaker | DAL | TE | $600 | $900 | 1.4 | 0.85 | 0.58 | 1.35 |
| Hunter Luepke | DAL | RB | $1,000 | $1,500 | 1.0 | 0.72 | 0.54 | 1.05 |
| James Mitchell | DAL | TE | $1,200 | $1,800 | 3.7 | 0.59 | 0.41 | 0.94 |
| Irvin Charles | SEA | WR | $200 | $300 | 0.9 | 0.37 | 0.26 | 0.57 |
| Ricky White III | SEA | WR | $200 | $300 | 0.9 | 0.37 | 0.26 | 0.57 |
| Camden Brown | DAL | WR | $200 | $300 | 0.8 | 0.19 | 0.14 | 0.29 |
| Marquez Valdes-Scantling | DAL | WR | $200 | $300 | 1.5 | 0.19 | 0.14 | 0.29 |

## 3. Five Verified DraftKings MNF Showdown Lineups (`CPT + 5 FLEX <= $50,000`)

### Lineup 1: CASH / Single-Entry Optimal (`$49,600` / `$400` rem | Proj `107.92` | Split `DAL 3 - SEA 3`)

| Slot | Player | Team | Pos | Salary | Proj Pts | Draftable ID |
|---|---|---|---|---:|---:|---:|
| CPT (1.5x) | Jaxon Smith-Njigba | SEA | WR | $17,400 | 40.88 | 45208627 |
| FLEX | CeeDee Lamb | DAL | WR | $10,800 | 21.46 | 45208573 |
| FLEX | Sam Darnold | SEA | QB | $9,400 | 18.20 | 45208575 |
| FLEX | Zach Charbonnet | SEA | RB | $7,600 | 16.90 | 45208578 |
| FLEX | Brevyn Spann-Ford | DAL | TE | $3,000 | 5.57 | 45208594 |
| FLEX | Kendre Miller | DAL | RB | $1,400 | 4.91 | 45208600 |

### Lineup 2: GPP SEA Rain/Ground Control (Zach Charbonnet CPT) (`$50,000` / `$0` rem | Proj `107.54` | Split `DAL 1 - SEA 5`)

| Slot | Player | Team | Pos | Salary | Proj Pts | Draftable ID |
|---|---|---|---|---:|---:|---:|
| CPT (1.5x) | Zach Charbonnet | SEA | RB | $11,400 | 25.35 | 45208633 |
| FLEX | Jaxon Smith-Njigba | SEA | WR | $11,600 | 27.25 | 45208572 |
| FLEX | CeeDee Lamb | DAL | WR | $10,800 | 21.46 | 45208573 |
| FLEX | Sam Darnold | SEA | QB | $9,400 | 18.20 | 45208575 |
| FLEX | Seahawks | SEA | DST | $4,000 | 8.20 | 45208591 |
| FLEX | Emanuel Wilson | SEA | RB | $2,800 | 7.08 | 45208595 |

### Lineup 3: GPP SEA Alpha Target Funnel (Jaxon Smith-Njigba CPT) (`$49,600` / `$400` rem | Proj `104.54` | Split `DAL 2 - SEA 4`)

| Slot | Player | Team | Pos | Salary | Proj Pts | Draftable ID |
|---|---|---|---|---:|---:|---:|
| CPT (1.5x) | Jaxon Smith-Njigba | SEA | WR | $17,400 | 40.88 | 45208627 |
| FLEX | CeeDee Lamb | DAL | WR | $10,800 | 21.46 | 45208573 |
| FLEX | Sam Darnold | SEA | QB | $9,400 | 18.20 | 45208575 |
| FLEX | Ryan Flournoy | DAL | WR | $4,800 | 8.05 | 45208588 |
| FLEX | AJ Barner | SEA | TE | $4,400 | 8.87 | 45208589 |
| FLEX | Emanuel Wilson | SEA | RB | $2,800 | 7.08 | 45208595 |

### Lineup 4: GPP DAL Trailing Shootout (CeeDee Lamb CPT + Dak Prescott) (`$49,200` / `$800` rem | Proj `103.10` | Split `DAL 3 - SEA 3`)

| Slot | Player | Team | Pos | Salary | Proj Pts | Draftable ID |
|---|---|---|---|---:|---:|---:|
| CPT (1.5x) | CeeDee Lamb | DAL | WR | $16,200 | 32.19 | 45208628 |
| FLEX | Jaxon Smith-Njigba | SEA | WR | $11,600 | 27.25 | 45208572 |
| FLEX | Dak Prescott | DAL | QB | $10,400 | 17.86 | 45208574 |
| FLEX | Zach Charbonnet | SEA | RB | $7,600 | 16.90 | 45208578 |
| FLEX | Tory Horton | SEA | WR | $2,000 | 3.99 | 45208598 |
| FLEX | Kendre Miller | DAL | RB | $1,400 | 4.91 | 45208600 |

### Lineup 5: GPP Leverage Pivot (George Pickens CPT + Sam Darnold bring-back) (`$49,400` / `$600` rem | Proj `97.50` | Split `DAL 2 - SEA 4`)

| Slot | Player | Team | Pos | Salary | Proj Pts | Draftable ID |
|---|---|---|---|---:|---:|---:|
| CPT (1.5x) | George Pickens | DAL | WR | $13,200 | 23.12 | 45208632 |
| FLEX | Jaxon Smith-Njigba | SEA | WR | $11,600 | 27.25 | 45208572 |
| FLEX | Dak Prescott | DAL | QB | $10,400 | 17.86 | 45208574 |
| FLEX | Sam Darnold | SEA | QB | $9,400 | 18.20 | 45208575 |
| FLEX | Emanuel Wilson | SEA | RB | $2,800 | 7.08 | 45208595 |
| FLEX | Tory Horton | SEA | WR | $2,000 | 3.99 | 45208598 |

## 4. Live MNF (`DAL @ SEA`) Pick'em +EV Discrepancies vs Pinnacle (`>= +3.0%`)

- **Feed Telemetry:** PrizePicks=`200` (fallback=`False`), Underdog NFL=`200`, Underdog NBA=`200`, Pinnacle NFL=`200` (`53` props), Pinnacle NBA=`200` (`111` props), GSE `/api/ev`=`200`.
- **PrizePicks Payout Flagging (`DAL @ SEA`):** `135` standard `1.0x` lines (`10x/2x/0.4x` 5-flex, `25x/2x/0.4x` 6-flex) vs `180` goblin and `376` demon `adjusted_odds=true` lines (excluded from `1.0x` +EV claims because checkout flex payouts are dynamically compressed).

### MNF (`DAL @ SEA`) Qualifying +EV Legs (`>= +3.0%` 5-Flex / 6-Flex EV)

| Book | Player | Team | Stat | Dir | Soft Line | Mult | Pinnacle Line (Odds) | Class B Cal Fair Prob | 5-Flex EV | 6-Flex EV |
|---|---|---|---|---|---:|---:|---|---:|---:|---:|
| PrizePicks | Javonte Williams | DAL | Rush Yards | UNDER | 59.5 | 1.0x | 57.5 (-100/-121) | 0.5590 | +10.44% | +16.22% |
| PrizePicks | Zach Charbonnet | SEA | Rush Yards | UNDER | 78.5 | 1.0x | 75.5 (-109/-111) | 0.5553 | +7.84% | +12.46% |
| PrizePicks | Dak Prescott | DAL | Pass Yards | UNDER | 257.5 | 1.0x | 252.5 (-103/-117) | 0.5490 | +3.61% | +6.37% |

### MNF Underdog / Integer-Push / Multiplier Near-Miss Audit

| Book | Player | Stat | Dir | Soft Line | Mult | Pinnacle Line (Odds) | Cal Fair Prob | Push Prob | 5-Flex EV | 6-Flex EV |
|---|---|---|---|---:|---:|---|---:|---:|---:|---:|
| PrizePicks | Javonte Williams | receptions | UNDER | 2.5 | 1.0x | 2.5 (107/-130) | 0.5411 | 0.0000 | -1.55% | -0.90% |
| PrizePicks | Sam Darnold | pass_tds | OVER | 2.0 | 1.0x | 1.5 (-208/169) | 0.5449 | 0.2349 | -8.55% | -4.36% |
| PrizePicks | Sam Darnold | pass_yds | OVER | 245.5 | 1.0x | 245.5 (-123/102) | 0.5283 | 0.0000 | -9.48% | -11.79% |
| Underdog | Sam Darnold | pass_yds | OVER | 245.5 | 1.0x | 245.5 (-123/102) | 0.5283 | 0.0000 | -9.48% | -11.79% |
| PrizePicks | Sam Darnold | rush_yds | OVER | 6.5 | 1.0x | 6.5 (-122/101) | 0.5260 | 0.0000 | -10.86% | -13.64% |
| Underdog | Sam Darnold | rush_yds | OVER | 6.5 | 1.0x | 6.5 (-122/101) | 0.5260 | 0.0000 | -10.86% | -13.64% |
| PrizePicks | Dak Prescott | rush_yds | OVER | 9.5 | 1.0x | 8.5 (-130/108) | 0.5246 | 0.0000 | -11.71% | -14.79% |
| Underdog | Dak Prescott | rush_yds | OVER | 9.5 | 1.0x | 8.5 (-130/108) | 0.5246 | 0.0000 | -11.71% | -14.79% |

## 5. Tonight's NBA Dec 7 +EV Legs & Combined 5-Flex / 6-Flex Slip Pairings

| Book | Player | Team | Stat | Dir | Soft Line | Mult | Pinnacle Line (Odds) | Fair Prob | 5-Flex EV | 6-Flex EV | Tipoff UTC |
|---|---|---|---|---|---:|---:|---|---:|---:|---:|---|
| PrizePicks | Stephen Curry | GSW | Pts+Rebs+Asts | UNDER | 31.5 | 1.0x | 29.5 (-136/103) | 0.5504 | +4.57% | +7.74% | 2026-12-08T01:00:00Z |
| PrizePicks | Yaxel Lendeborg | GSW | 3-PT Made | OVER | 1.5 | 1.0x | 1.5 (-139/105) | 0.5469 | +2.22% | +4.40% | 2026-12-08T01:00:00Z |

### Optimal Combined MNF + NBA Dec 7 Slips (Zero Player Overlap)

#### Slip 1: PrizePicks 5_flex (`ROI = +5.70%` | Exp Return `1.0570x` | Profit Prob `0.2662`)

| # | Sport | Player (Team) | Prop | Line (Mult) | Pinnacle Ref | Fair Prob |
|---:|---|---|---|---|---|---:|
| 1 | NFL | Javonte Williams (DAL) | Rush Yards UNDER | 59.5 (1.0x) | 57.5 (-100/-121) | 0.5590 |
| 2 | NFL | Zach Charbonnet (SEA) | Rush Yards UNDER | 78.5 (1.0x) | 75.5 (-109/-111) | 0.5553 |
| 3 | NFL | Dak Prescott (DAL) | Pass Yards UNDER | 257.5 (1.0x) | 252.5 (-103/-117) | 0.5490 |
| 4 | NBA | Stephen Curry (GSW) | Pts+Rebs+Asts UNDER | 31.5 (1.0x) | 29.5 (-136/103) | 0.5504 |
| 5 | NBA | Yaxel Lendeborg (GSW) | 3-PT Made OVER | 1.5 (1.0x) | 1.5 (-139/105) | 0.5469 |

