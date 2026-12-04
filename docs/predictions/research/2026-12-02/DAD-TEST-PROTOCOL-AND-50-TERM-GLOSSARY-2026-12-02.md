# GSE Dad-Test Accessibility Playbook, 50-Term Glossary & Readability Architecture (2026-12-02)

Status: IMPLEMENTED AND CI-VERIFIED (`Sports_WT` Track A Consumer Intelligence; pure ASCII; zero banned tout or healthcare/patient phrasing).

## 1. Real Measured Baseline Across All 14 Approved Week 13 Visual Matchup Guides

Measured via `scripts/ops/dad_test_readability_gate.py --dir reports/redline-briefings/week13 --check-vale` and `scripts/ops/benchmark_pdf_renderers.py --runs 3`:

| Metric | Measured Result | Configured Gate / Target | Status |
|---|---|---|---|
| Week 13 1-Page Guides Checked | `14 / 14` | All 14 Week 13 games | `GREEN` |
| Average Flesch-Kincaid Grade | `4.33` (`max 4.65`) | `<= 9.5` ceiling (`<= 6.5` glossary defs) | `PASS` |
| Average SMOG Index | `7.41` | Tracked continuously | `PASS` |
| Average Visible Word Count | `431.4` words | `<= 750` max words per page | `PASS` |
| Average Sentence Length | `7.31` words | `<= 20.0` words (`<= 22` Vale rule) | `PASS` |
| Minimum CSS Font Size | `11.0px` (`1632x2112` retina) | `>= 11.0px` CSS floor | `PASS` |
| Minimum SVG Tick/Label Font | `10.5px` | `>= 10.5px` SVG floor | `PASS` |
| Embedded Visual SVG Charts | `9` `<svg>` elements (`6` core data charts + crown + badges) | Vector SVG only | `PASS` |
| Playwright Render Speed (`2026_13_DAL_SEA`) | Cold total `1929.56 ms` / 1st `537.54 ms` / Warm `243.46 ms` | `scrollH = 1056px`, `1` PDF page (`124,704 B`), `467,073 B` PNG | `MEASURED` |
| Optional Native Engines (`typst` / `takumi` / `satori`) | `not_installed_locally` | Keep Playwright Chromium/Edge primary on Windows | `HONEST PROBE` |

## 2. One-Page Cognitive-Load, Grid & Typography Spec (ISO 24495-1 Aligned)

Mapped explicitly to ISO 24495-1 principles:
1. **Relevant:** Opens immediately with the 2-sentence Game Setup explaining the exact matchup environment (`Surprise Risk`, injury cap impact, wind/dome, and early vs late scoring split) without pregame pick leaks.
2. **Findable:** Top-to-bottom 4-band US Letter skeleton (`816 x 1056px`, `Warm Ivory #FAF8F4` ground, `#F2EFE8` sunken containers, `#08090C` crown and bottom member CTA):
   - Band 1 (`3` KPI cards): `Surprise Risk` gauge (`0-100`), `Healthy Roster Value` cap donuts, `Crowd & Weather` acoustic meter + forecast pill.
   - Band 2 (`2` side-by-side charts): `Team Ratings vs. NFL Average` (`50 = NFL avg` dashed guide) + `Scoring Rhythm by Quarter` stacked Q1-Q4 bars.
   - Band 3 (`2` on-field matchup cards): `Run-Game Gaps & Inside the 20` scrimmage diagram + `Pass Rush, Receiver Cushion & Luck` ruler/dot plots.
   - Band 4 (`2x2` grid): `Beyond the Point Spread: Four Clearer Angles` (`1Q/1H`, `Player Stats`, `Safer Alternate Numbers`, `Taking Early Cashouts`).
3. **Understandable:** Every 0-100 scale prints inline anchor definitions (`50 = NFL avg; 75+ = playoff level; 85+ = elite top-5`), replaces jargon (`open-room` -> `Receiver Cushion: yards from nearest defender on catches; ~2.8 is NFL avg`), and restricts visible prose to `<= 450` average words in crisp short sentences.
4. **Usable:** Translates complex tracking numbers directly into non-spread decision angles (early quarter stability, alternate lines around common winning margins, early cashouts) while pointing members cleanly to `galaxysportsedge.com/packages` (plus optional `--with-qr` scannable ISO/IEC 18004 QR badge verified via `cv2.QRCodeDetector`).

## 3. Fuzzy-Trace 3-Part Score Explainer (With 5 Worked `0-100` Examples)

Implemented in `packages/prediction-engine/src/nfl/plain-english-glossary.ts` (`explainCompositeScore`) and wired into `redline-echarts-specs.ts`:
- **(a) Plain-English Gist:** Headline state in one short sentence (`0-100` anchored to `50 = NFL avg`).
- **(b) Why This Number:** Top 2-3 concrete team/player drivers with zero acronyms.
- **(c) How To Use It:** Actionable market-angle guidance (never revealing gated picks).

| Score | Team / Unit | (a) Plain-English Gist | (b) Why This Number | (c) How To Use It |
|---|---|---|---|---|
| `88 / 100` | Seattle Defense | Plays like a top-five contender against Dallas (`50 = NFL avg`). | 4th-ranked pass rush pressure (`20.8%`), `90%` healthy starter cap on field, top-tier inside-20 stops. | Treat this side as reliable early; prefer safer alternate cushions or early cashout spots if weather stays calm. |
| `76 / 100` | Dallas Passing Attack | Performs at clear playoff strength against Seattle. | `3.1 yds` average receiver cushion, Dak Prescott top-8 quick release, 4th-highest 3rd-down rate. | Look closely at 1st Quarter, 1st Half, and matching player stat props before trusting a full-game spread. |
| `62 / 100` | Pittsburgh Ground Game | Leans steadier than NFL average (`50`) against Houston. | Top-10 short-yardage push, steady 1st-half ball control, zero major offensive line absences. | Check matchup edges in run gaps and receiver cushion rather than paying extra for a big spread. |
| `50 / 100` | KC 2-Min Clock IQ | Sits right near the NFL middle (`50`) against Los Angeles. | League-average timeout timing, balanced 4th-down choices, normal pre-halftime scoring rate. | Treat clock management as neutral instead of assuming a late-half coaching edge. |
| `38 / 100` | Dallas Pass Rush | Trails NFL average (`50`) in key spots against Seattle. | 22nd-ranked pressure rate (`15.2%`), missing key line cap value, high big-play rate allowed late. | Protect your budget with smaller stakes, safer alternate lines, or pass. |

## 4. Complete 50-Term Plain-English Glossary (`<= 12` Words, `<= 6.5` FK Grade, Cited)

Every term below is programmatically asserted by `packages/prediction-engine/src/nfl/plain-english-glossary.node.test.ts` (`PLAIN_ENGLISH_GLOSSARY.length === 50`):

| ID | Internal Term | Consumer Label | Plain Definition (`<= 12` Words, FK `<= 6.5`) | Primary Source |
|---|---|---|---|---|
| `epa` | EPA | Play Points Added | Points gained or lost on one play versus NFL norm. | nflfastR Documentation |
| `dvoa` | DVOA | Opponent-Adjusted Rating | How well a team plays after grading who they faced. | FTN Charting Almanac |
| `cpoe` | CPOE | Pass Accuracy Rating | Extra catches made versus how hard each throw is. | NFL Next Gen Stats Glossary |
| `clv` | CLV | Early Price Beat | How much better your bet odds beat kickoff market price. | NFL Sportsbook Pricing Guides |
| `alt_line` | Alt Line | Safer Alternate Number | Moving a spread or total line for safer odds. | US Sportsbook House Rules |
| `cashout` | Cashout | Early Cashout | Taking a live sportsbook payout before the game ends. | US Sportsbook House Rules |
| `first_quarter_half` | 1Q / 1H | 1st Quarter & 1st Half | Bets graded strictly on early game or halftime score. | US Sportsbook House Rules |
| `sgp` | SGP | Same-Game Parlay | Combining two or more bets inside one single matchup. | US Sportsbook House Rules |
| `correlation` | Correlation | Linked Plays | Two stats that tend to rise or fall together. | US Sportsbook House Rules |
| `vig_juice` | Vig / Juice | Book Fee | The built-in fee a sportsbook charges on every bet. | US Sportsbook House Rules |
| `ats` | ATS | Against the Spread | How often a team covers the posted point spread. | US Sportsbook House Rules |
| `push` | Push | Tie / Refund | A tie on the spread or total returning your stake. | US Sportsbook House Rules |
| `receiver_cushion` | open-room | Receiver Cushion | Yards between a pass catcher and defender at throw. | NFL Next Gen Stats Glossary |
| `surprise_risk` | chaos volatility | Late-Game Surprise Risk | Risk of wild late swings from weather or turnovers. | GSE Visual Matchup Spec |
| `healthy_roster_value` | Healthy Payroll | Healthy Roster Value | Share of top paid starters healthy enough to play. | NFL Injury Report & Cap Data |
| `turnover_luck` | Turnover Luck | Turnover Luck Gap | Actual picks versus passes defenders nearly caught this year. | FTN Charting Almanac |
| `clock_iq` | Clock IQ | Final-2-Min Clock Score | How smart a coach manages timeouts near halftime. | NFL Football Operations |
| `pass_rush_win_rate` | Pass-Rush Win Rate | Quick Pass Rush Rate | How fast linemen beat blockers within two and half seconds. | NFL Next Gen Stats Glossary |
| `separation` | Separation | Catch Cushion | Yards of space between pass catcher and back at catch. | NFL Next Gen Stats Glossary |
| `yprr` | YPRR | Yards Per Route Run | Receiving yards gained for each pass route run. | PFF Signature Stats Guide |
| `adot` | aDOT | Average Throw Depth | How far downfield a pass flies on average. | NFL Next Gen Stats Glossary |
| `rpo` | RPO | Run-Pass Option | Play where the quarterback reads one defender then hands off. | NFL Football Operations |
| `play_action` | Play-Action | Fake-Run Pass | Faking a handoff first to draw backs in before passing. | NFL Football Operations |
| `disguise` | Coverage Disguise | Late Defense Shift | Safeties shifting right before snap to fool the passer. | FTN Charting Almanac |
| `red_zone` | Red Zone | Inside the 20 | Plays inside the 20 yard line near the goal. | NFL Football Operations |
| `third_down_rate` | 3rd-Down Conversion | 3rd-Down Stay-On Rate | How often an offense picks up a fresh first down. | NFL Football Operations |
| `pressure_rate` | Pressure Rate | QB Rush Rate | Share of pass plays where defenders hurry the quarterback. | NFL Next Gen Stats Glossary |
| `blitz_rate` | Blitz Rate | Extra Rusher Rate | Share of snaps sending five or more pass rushers. | NFL Next Gen Stats Glossary |
| `neutral_pace` | Neutral Pace | Play Clock Speed | Seconds between snaps when a game stays close. | nflfastR Documentation |
| `proe` | PROE | Pass-Happy Tendency | How much more often a coach throws than normal. | nflfastR Documentation |
| `explosive_play` | Explosive Play | Big-Gain Play | A run over 10 yards or pass over 20. | NFL Football Operations |
| `yards_after_catch` | YAC | Yards After Catch | Extra yards a receiver runs after grabbing the ball. | NFL Next Gen Stats Glossary |
| `air_yards` | Air Yards | Throw Distance | Yards the football travels in the air before catch. | NFL Next Gen Stats Glossary |
| `target_share` | Target Share | Pass Look Share | Percent of team throws aimed at one specific receiver. | NFL Next Gen Stats Glossary |
| `snap_share` | Snap Share | Field Time Share | Percent of team plays a player spends on field. | NFL Official Gamebook |
| `box_count` | Stacked Box | Crowded Run Front | Putting eight defenders near the ball to stop runs. | NFL Next Gen Stats Glossary |
| `man_coverage` | Man Coverage | One-on-One Cover | Each corner stays glued to one wideout all play. | NFL Football Operations |
| `zone_coverage` | Zone Coverage | Area Defense | Defenders guard open grass zones instead of one player. | NFL Football Operations |
| `two_high_shell` | Two-High Shell | Two Deep Safeties | Two deep safeties lined back to block long throws. | FTN Charting Almanac |
| `single_high_shell` | Single-High Shell | One Deep Safety | One deep safety back while others crowd the line. | FTN Charting Almanac |
| `moneyline` | Moneyline | Outright Winner Bet | Picking which team wins the game with no points. | US Sportsbook House Rules |
| `point_spread` | Point Spread | Point Margin Line | Points added to underdog or cut from favorite score. | US Sportsbook House Rules |
| `over_under` | Over / Under | Combined Game Total | Bet if combined game points go over or under line. | US Sportsbook House Rules |
| `team_total` | Team Total | Single-Team Points | Betting how many points just one team will score. | US Sportsbook House Rules |
| `implied_probability` | Implied Probability | Odds Win Share | The win chance built right into a book price. | NFL Sportsbook Pricing Guides |
| `line_movement` | Line Movement | Line Shift | Spread or total shifting from start line to kickoff. | US Sportsbook House Rules |
| `closing_line` | Closing Line | Kickoff Final Line | The final spread or total posted right at kickoff. | US Sportsbook House Rules |
| `key_number` | Key Number | Common Margin (3, 7) | Final NFL margins like 3 or 7 that hit often. | NFL Historical Margin Tables |
| `teaser` | Teaser | Shifted Multi-Game Bet | Paying to shift spreads six points across two games. | US Sportsbook House Rules |
| `bankroll_unit` | Unit | Standard Bet Size | One fixed small share of your season betting budget. | Responsible Play Standards |

## 5. Regulatory Red / Yellow / Green Compliance Matrix & Vale CI Enforcement

- **Automated Configs:** `.vale.ini` + `docs/ops/vale-plain-language/GSEPlain/{NoJargon,NoToutHype,NoEmDash,ShortSentences}.yml` validated via `dad_test_readability_gate.py --check-vale`.
- **RED (Hard Block in Generator & CI Gate):** Any tout hype (`guaranteed winner`, `72.9%`, `62-23-1`, `31-11`; voided_nov_5_batch, never cite), leaked gated pick/spread recommendation, banned jargon (`EPA`, `CPOE`, `open-room`, `chaos volatility`, `Sinkhorn`), missing `Public matchup preview only` disclosure, missing `galaxysportsedge.com/packages` gate CTA, non-ASCII or em-dash characters, or CSS font `< 11.0px` / SVG `< 10.5px`.
- **YELLOW (Editorial Warning):** Visible prose `> 750` words, average sentence length `> 20` words, or Flesch-Kincaid grade `> 9.5`.
- **GREEN (Approved to Publish / Export):** All 14 Week 13 matchup guides currently measure **14/14 GREEN** (`0 RED`, `0 YELLOW`).

## 6. Remote 10-Minute "Dad Test" Protocol (5-10 Bettors Aged 50+)

1. **Screening (1 min):** Age `50+`; places at least `2` NFL bets per month (`straight`, `1Q/1H`, `player props`, or `early cashouts`); unfamiliar with advanced coding/analytics terms (`EPA`, `CPOE`).
2. **Informed Consent & Anti-Deference Framing (1 min):** Explicit verbal statement: *"We are testing the page, not you. Whatever feels confusing is a flaw in our layout. Brutal honesty helps us most."*
3. **Phase A -- 5-Second Gist Test (1 min):** Show PNG (`1632x2112`) for 5 seconds, hide it, ask: *"In plain words, what kind of game is this, and who looks healthier or stronger?"*
4. **Phase B -- First-Click Findability & Think-Aloud (4 min):** Ask participant to point/tap where they would look for:
   - What `88/100` vs `50` means on Team Ratings;
   - Where Dallas or Seattle's run game has the clearest opening;
   - Whether early quarters or full-game spreads make more sense here.
5. **Phase C -- Gist + Verbatim Mini-Quiz (3 min):**
   - *Gist Q1:* Is `88/100` average, good, or top-tier? (Expected: top-tier / elite top-5)
   - *Gist Q2:* What does `Receiver Cushion (~2.8 NFL avg)` tell you? (Expected: how much space catchers get from defenders)
   - *Gist Q3:* Does this page reveal a paid official bet? (Expected: no, preview stats only)
6. **Quantitative Pass / Fail Gate:**
   - **PASS:** `>= 80%` (`>= 4/5` or `8/10`) participants correctly answer all 3 gist questions AND complete findability tasks with `<= 2` clarification requests and zero misinterpretations of `0-100` scales.
   - **FAIL:** Any confusion on score direction (`0` vs `100`), pass-rush team attribution, or unreadable text triggers an immediate microcopy/legend fix before scaling.
