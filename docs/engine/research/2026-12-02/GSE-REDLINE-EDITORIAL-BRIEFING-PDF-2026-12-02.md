# Galaxy Sports Edge FIELD Redline Editorial 2-Page Matchup Briefing PDF (2026-12-02)

## Purpose & Design Shift ("Dad Test" Clarity + 100% Branded Identity)
`scripts/ops/generate_gse_redline_briefing_pdf.py` replaces spreadsheet-heavy legacy infographics with a bespoke, dark-mode **Galaxy Sports Edge FIELD Redline Editorial** 2-page US Letter PDF (`8.5in x 11in`) verified by `scripts/ops/test_gse_redline_briefing_pdf.py`.

Rather than dumping dense acronyms or raw column tables at readers, the briefing communicates our proprietary multi-source football intelligence cleanly to veteran bettors who traditionally played only full-game spreads and totals -- showing **both** what no other company checks **and** why early quarters (`1Q / 1H`), player props, safer alternate lines, and disciplined early cashouts capture steady value.

## Brand System & Fixed 2-Page Architecture
- **Canonical GSE FIELD Palette:** Obsidian Ground `#08090C`, Raised Panels `#12141A` / `#191C23`, Hairline `#23262E`, Warm Bone Ink `#EDE8E0`, Fog Secondary `#C4BFB6`, Mist Labels `#8F8A82`, Molten Ember Accent `#FF4D2E` with the signature 3px Line-to-Gain horizontal rule, and zero purple gradients.
- **Exact 2-Page Letter Lock:** Two fixed `816px x 1056px` `.sheet-page` containers guarantee exact 2-page pagination across every NFL matchup (`1632x2112` retina PNG captures for `page1` and `page2` previews).
- **Zero-Jargon & Strict Paywall:** Every card avoids modeling acronyms and keeps official sides, totals, props, and parlay tickets gated at `galaxysportsedge.com/packages`.

## Page Structure
### Page 1 -- The 60-Second Story & 5 Things No Other Company Checks
1. **Hero + One-Sentence Game Script:** Team records, last-4 directional momentum, dome/outdoor weather status, and a dynamic plain-English 60-second headline explaining how scoring, weather, or chaos shapes the matchup.
2. **Big 3 At-a-Glance Cards:**
   - *Overall Strength (0-100 Simple Scale):* Clean tug-of-war bars for Attack, Defense, and Kicking/Special Teams.
   - *Game Chaos & Upset Risk (0-100 Arc):* Summarizes late-game variance (`CONTROLLED`, `SWING GAME`, `HIGH CHAOS`).
   - *Scoring Clock:* 4-quarter scoring distribution highlighting the single hottest quarter and 1st-half scoring average.
3. **5 Signature GSE Intelligence Signals (`01`-`05`):**
   - `01 Weather & Field Physics`: Hourly outdoor temperature, rain, wind, Weather Twin comparison, or closed-roof dome track note.
   - `02 Crowd Noise Disruption`: Real venue acoustic index and cadence disruption impact.
   - `03 Healthy Payroll On Field`: Active payroll percentage vs missing starters by name.
   - `04 Turnover Luck Detector`: Risky throws vs actual interceptions caught plus receiver drop rate.
   - `05 Coach Final-2-Min Clock IQ`: Head-coach late-game timeout and two-minute management grades.

### Page 2 -- Smart Value Playbook & Simple On-Field Battles
1. **Beyond The Spread (4 Smarter Ways To Play):** Dynamically tailored cards teaching `1st Quarter & 1st Half (1Q / 1H)`, `Player Props & Open Space`, `Alt Lines & Safer Cushions`, and `Smart Small Cashouts`.
2. **3 Self-Explaining Matchup Battles:**
   - *Battle 1 -- Quarterbacks Under Pressure:* Blitz grade, sack rate allowed, #1 open-space receiver, and pass-rush pressure rate.
   - *Battle 2 -- Where Each Run Game Finds Easy Yards:* Simplified 5-zone offensive line spotlight highlighting each offense's strongest gap edge (`LEFT OUT`, `LEFT IN`, `MIDDLE`, `RIGHT IN`, `RIGHT OUT`).
   - *Battle 3 -- Touchdown Finish vs. Field Goals:* Red-zone touchdown percentage and 3rd-down conversion rates paired with an automated verdict.
3. **Member CTA Footer:** Links readers to `galaxysportsedge.com/packages` for verified member plays.

## Reproduction & Verification CLI
```powershell
python scripts/ops/generate_gse_redline_briefing_pdf.py --week 13 --all --pdf-games ALL --png-games 2026_13_KC_LA,2026_13_HOU_PIT,2026_13_BUF_NE --out-dir reports/redline-briefings/week13
python -m pytest -q scripts/ops/test_gse_redline_briefing_pdf.py
```
