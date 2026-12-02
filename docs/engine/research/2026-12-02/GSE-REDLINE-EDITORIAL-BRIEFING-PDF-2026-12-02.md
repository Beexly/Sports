# Galaxy Sports Edge Print-Editorial 1-Page Matchup Guide & Google Deep Research MCP (2026-12-02)

## One-Page Luxury Editorial Matchup Guide (`2026_13_DAL_SEA` Specimen)
`scripts/ops/generate_gse_redline_briefing_pdf.py` was condensed from 2 pages into a **single US Letter page (`8.5in x 11in`, `816x1056px`, `1632x2112` retina PNG, zero vertical overflow)** while translating every analytical and betting metric into immediate plain English for casual and veteran bettors alike.

### Editorial & Design System
- **Luxury Paper + Obsidian Bookends:** `#FAF8F4` Warm Ivory editorial paper, `#F2EFE8` sunken reference sidebar/panels, `#0E1320` charcoal ink, `#3A4356` slate prose, `#DDD7CC` thin hairlines, `#B33D22` / `#FF4D2E` Ember highlights (with 3px Line-to-Gain rules), `#0B6B46` emerald soft-spot run-gap pill highlights, `#08090C` Obsidian Masthead Crown, and matching Obsidian Member CTA footer (`galaxysportsedge.com/packages`, `Page 1 of 1`). Zero gold/amber casino colors and zero dark card-grid sprawl.
- **Playwright Overflow & Void Checks:** `render_pdf_and_pngs` asserts `scrollHeight <= clientHeight + 1` on both `.sheet-page` and `.sheet-body` before exporting, and `test_gse_redline_briefing_pdf.py` enforces exact 1-page PDF (`pages == 1`), `(1632, 2112)` PNG dimensions, zero Page 2 residue, and bottom empty band ratio `<= 0.10`.

### Plain-English Inline Glossary (Every Term Explained Where Shown)
1. **Team Ratings (0 to 100 Scale):** Explicitly defined directly below the header (`50 = NFL average, 75+ = playoff level, 85+ = elite top-5`, plus `Special Teams = kicking & returns`).
2. **Defender Cushion (Purged `"open room"`):** Replaced with exact plain-English micro-key (`Defender cushion: avg yards from nearest defender on catches (~2.8 is NFL avg)`) and clear per-receiver wording (`2.9 yds clear of nearest defender`).
3. **Stadium Crowd Noise (Purged `+2.22` z-score & `"noise rating"`):** Translated into clear labels (`Top-5 Loudest NFL Stadium`, `Louder-Than-Average Home Crowd`, `Normal Stadium Volume`) paired with why crowd noise causes silent snap counts and false starts.
4. **Weather & Kicking Air:** Plain-English indoor/calm/drag labels with clean `&deg;F` temperatures and past weather match (`2012 Wk 17 | 41 deg F | 1 mph`).
5. **Healthy Roster Value & Injuries:** Combines % of healthy active salary cap with listed starters/key names (`Out` / `Questionable` / `Doubtful`) in one clean block so OL/defensive injuries are never missed.
6. **Turnover Luck & Final-2-Min Clock Score:** Translates interception luck as `Almost-Intercepted Throws vs. Actual INTs` + drop rates, and labels late clock IQ cleanly (`Final-2-Min Clock Score (50 = NFL avg)`).
7. **Late-Game Surprise Risk:** Explained inline (`0 = predictable game`, `100 = wild swing risk from weather, turnovers, or injuries`).
8. **Blitz Score, Run-Defense Gap & Inside the 20:** `50 = avg QB vs extra rush`, `Sacks Allowed` vs `Rush Hurries`, plain-English run spots (`Outside Left`, `Outside Right`, `Up the Middle`, etc.) highlighted in emerald green, and `Inside the 20 & 3rd Downs` (`Inside-20 TD Rate`).
9. **Beyond the Point Spread (4 Columns):** `1st Quarter & 1st Half`, `Player Stats (Props)`, `Safer Alternate Numbers`, and `Taking Early Cashouts` presented side-by-side above the member-gated CTA.
10. **Clean Footer Sources:** Uses plain-English attribution (`2026 NFL Play-by-Play, Player Tracking & Live Stadium Weather`) instead of internal database/library brand names (`nflfastR`, `FTN Charting`).
11. **Specimen-First Gating:** Only `2026_13_DAL_SEA` was rendered (`GSE_Specimen_DAL_at_SEA_W13.pdf` + `GSE_Specimen_DAL_at_SEA_Page1.png`) pending owner sign-off before batch-rendering the remaining 13 Week 13 games.

## Google Deep Research & DeepReview MCP Integration (`Beexly/agent-bus`)
- **MCP Server:** `C:/Users/Garrett/agent-bus/scripts/google_deep_research_mcp.py` (`7` tools: `deep_research_status`, `deep_research_start`, `deep_research_poll`, `deep_research_list_jobs`, `deep_review_upload_and_estimate`, `deep_review_start`, `deep_review_poll`) + `advisor_and_hitl.py` escalation router & Plannotator review envelope.
- **Registered Live:** Configured in `C:/Users/Garrett/.gemini/config/mcp_config.json` and `C:/Users/Garrett/AppData/Local/hermes/config.yaml` pointing at `galaxysportsedge` (`location=global`).
- **Unified SDK Mandate (`google-genai >= 2.3.0`):** Uses `from google import genai` (`google-genai 2.25.0`) with `genai.Client(enterprise=True, project=..., location="global")`. Legacy SDKs (`google-cloud-aiplatform`, `google-generativeai`) and deprecated models (`gemini-2.5-*`, `gemini-2.0-*`, `gemini-1.5-*`, `gemini-3-flash-preview`) are strictly unsupported for the Interactions API and blocked at runtime; use `deep-research-preview-04-2026` or `deep-research-max-preview-04-2026` (or `gemini-3.8-flash` / `gemini-3.1-pro-preview` / `gemini-3.5-flash-lite` for standard interactions).

## Reproduction & Verification CLI
```powershell
python scripts/ops/generate_gse_redline_briefing_pdf.py --week 13 --game 2026_13_DAL_SEA --pdf-games 2026_13_DAL_SEA --png-games 2026_13_DAL_SEA --out-dir reports/redline-briefings/specimen
python -m pytest -q scripts/ops/test_gse_redline_briefing_pdf.py
python C:\Users\Garrett\agent-bus\scripts\google_deep_research_mcp.py --status
```
