# Galaxy Sports Edge Visual 1-Page Matchup Guide PDF & Google Deep Research MCP (2026-12-02)

## Visual 1-Page Matchup Guide Overhaul (`2026_13_DAL_SEA` Specimen v2)
`scripts/ops/generate_gse_redline_briefing_pdf.py` was upgraded for high-effort readability (`Segoe UI` / `Calibri` sans-serif + `Bahnschrift` bold headings, `>= 11px` CSS font-size everywhere, `>= 10.5px` SVG ticks, zero tiny `8px/9px` prose walls) and visual storytelling on **exact 1 US Letter page (`8.5in x 11in`, `816x1056px`, `1632x2112` retina PNG, zero overflow)**.

### 6 Embedded Vector SVG Visualizations (Live 2026 Data)
1. **Surprise Risk Speedometer Gauge:** Semicircular `0..100` arc (`Steady Script`, `Balanced`, `High Swing`) with needle, `40 / 100` KPI, and `0 = predictable | 100 = wild swing risk` inline key.
2. **Healthy Roster Value Dual Donut Rings:** Circular progress rings for healthy salary on field (`DAL 82%` vs `SEA 88%`) paired with top listed `Out` players below.
3. **Crowd Sound-Wave Meter & Weather Tile:** Five-bar stadium volume indicator (`Top-5 Loudest Stadium`, zero raw `+2.22` z-score) beside field temperature/wind/dry-air summary and past weather twin.
4. **Team Ratings vs. NFL Average Mirror Chart:** Horizontal bar comparison (`Offense`, `Defense`, `Special Teams`, `2-Min Clock IQ`) anchored against a dashed vertical `50 (NFL Avg)` line with `50 = NFL avg | 75+ = playoff level | 85+ = elite top-5` key.
5. **Stacked Scoring Rhythm by Quarter (`Q1-Q4`):** Stacked away (`#16324F` Navy) vs home (`#B33D22` Ember) scoring segments per quarter (`Q1: 7.3 + 2.8 = 10.1` through `Q4: 10.2 + 5.9 = 16.1 PEAK`) plus 1st-half vs 2nd-half totals.
6. **Field Run-Gap Scrimmage Diagram, Receiver Cushion Ruler & Turnover Luck Dot Plot:**
   - Green scrimmage diagram (`Out L | LT | LG | C | RG | RT | Out R`) with directional arrows for each team's softest run lane (`Outside Right` / `Outside Left`) + horizontal `Inside-20 TD Rate` bars.
   - Horizontal `0 to 4 yd` Receiver Cushion Yard Ruler (`2.8 NFL Avg` dashed line) showing exact yards clear of the nearest defender (`Lamb 2.9y`, `Smith-Njigba 2.8y`), paired with **corrected pass-rush attribution** (`Dak Prescott` facing `SEA 4th rush (20.8%)` and `Sam Darnold` facing `DAL 22nd rush (15.2%)`).
   - Turnover Luck dumbbell/gap plot (`Actual INTs` solid dot vs `Almost-Picked` ring: `DAL 7 INTs vs 11 close (Dodged 4)`, `SEA 11 INTs vs 12 close (On pace)`).

### Spacious 2x2 Playbook & Quality Gates
- **Beyond the Point Spread (2x2 Grid):** Spacious readable panels covering `1st Quarter & 1st Half`, `Player Stats (Props)`, `Safer Alternate Numbers`, and `Taking Early Cashouts` above the member-gated CTA (`galaxysportsedge.com/packages`, `Page 1 of 1`).
- **Specimen-First Gating:** Only `2026_13_DAL_SEA` was rendered (`GSE_Specimen_DAL_at_SEA_W13.pdf` + `GSE_Specimen_DAL_at_SEA_Page1.png`) pending owner sign-off before batch-rendering all 14 Week 13 games and wiring automated social/bus handoffs.

## Google Deep Research & DeepReview MCP Integration (`Beexly/agent-bus`)
- **MCP Server:** `C:/Users/Garrett/agent-bus/scripts/google_deep_research_mcp.py` (`7` tools) + `advisor_and_hitl.py`, live in Antigravity & Hermes on `galaxysportsedge` (`location=global`).
- **Unified SDK Mandate (`google-genai >= 2.3.0`):** Uses `from google import genai` (`google-genai 2.25.0`) with `genai.Client(enterprise=True, project=..., location="global")`. Legacy SDKs (`google-cloud-aiplatform`, `google-generativeai`) and deprecated models (`gemini-2.5-*`, `gemini-2.0-*`, `gemini-1.5-*`, `gemini-3-flash-preview`) are strictly unsupported for the Interactions API and blocked at runtime.

## Reproduction & Verification CLI
```powershell
python scripts/ops/generate_gse_redline_briefing_pdf.py --week 13 --game 2026_13_DAL_SEA --pdf-games 2026_13_DAL_SEA --png-games 2026_13_DAL_SEA --out-dir reports/redline-briefings/specimen
python -m pytest -q scripts/ops/test_gse_redline_briefing_pdf.py
```
