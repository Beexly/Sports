# GSE Organic Keyword Research & Programmatic Content Growth Playbook (2026-12-02)

**Methodology & Data-Source Disclosure (Skill Fallback Ladder #4):**
- Live **Semrush MCP** is not connected in this workspace and no user **Google Search Console (GSC)** export was supplied.
- Following the `keyword-research` skill's Fallback Ladder #4, all keyword suggestions, intent labels, clusters, and funnel priorities below come from **live manual SERP inspection (`search_web` on 2026-12-02)** plus **first-party customer/product language** (`galaxysportsedge.com` routes and the approved plain-English 1-page NFL Matchup Guide).
- Every `Volume` and `KD` field is explicitly marked **`unknown`** rather than guessed. All cluster groupings and business-value rankings are **inferred editorial/strategy judgments**.
- Output strictly enforces Galaxy Sports Edge guardrails: pure ASCII, zero fabricated win rates, zero official pick leaks outside the paywall, and zero raw math jargon on customer-facing landing pages.

---

## 1. Existing Brand & SERP Baseline (`site:galaxysportsedge.com`)

Live SERP inspection confirms `galaxysportsedge.com` currently indexes around brand/product surfaces:
- **Home / Board:** `https://www.galaxysportsedge.com` (NFL board & +EV scanner metadata)
- **+EV Scanner:** `/ev` (PrizePicks / Underdog vs sharp consensus lines)
- **Picks & Public Record:** `/picks`, `/record` (graded results & transparent `PASS` logs)
- **Packages:** `/packages` / `/pricing` (paid conversion destination)

**Verified Gap:** GSE ranks primarily for navigational brand queries (`Galaxy Sports Edge`), while high-intent non-branded informational/commercial discovery queries (weekly NFL weather/wind guides, plain-English `1Q`/`1H` & alternate-line strategy, NFL red-zone / pass-rush / receiver-separation cheat sheets, SGP correlation education, printable 1-page matchup PDFs) are captured by Action Network, RotoWire, NFLWeather, FantasyPros, BettingPros, FTN, Unabated, OddsJam, OddsShopper, and Outlier.

---

## 2. Prioritized Keyword & Content Cluster Plan (6 Funnel-Sorted Clusters)

*(Sorted by immediate business value -> Bottom/Mid/Top of funnel while matching GSE's visual 1-page matchup guide flywheel.)*

| Priority | Goal / Funnel | Cluster (Inferred) | Primary Keyword | Volume | KD | Intent (Inferred) | Supporting Keywords | Evidence & Rationale (SERP + First-Party Signal) | Next Action (`apps/web` + PDF) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Revenue / Bottom-of-Funnel (`Conversion`) | Sharp +EV Tools & Unabated/OddsJam Alternatives | `best nfl +ev betting tools alternatives` | `unknown` | `unknown` | Commercial / Transactional | `oddsjam alternatives`, `unabated pricing comparison`, `nfl ev scanner for small bankroll`, `galaxysportsedge ev` | SERP dominated by comparison guides contrasting `$199-$499/mo` OddsJam & `$99-$199/mo` Unabated against lower-overhead tools; matches first-party `/ev` and `/packages` buyer objection. | Create dedicated `/compare/gse-vs-oddsjam-unabated` commercial comparison page linking live `/ev` preview & `/packages`. |
| 2 | Mid-Funnel (`Education -> Paywall`) | SGP Correlation & House Correlation Tax | `nfl same game parlay correlation calculator` | `unknown` | `unknown` | Commercial / Informational (Mixed) | `sgp correlation tax`, `qb passing yards wr receiving correlation`, `de-vigged sgp fair odds`, `why books charge sgp vig` | SERP mixes free calculators (`FTN`, `Statz AI`, `PropsBot`, `ScoresAndOdds`) with math explainers highlighting `+0.55` QB-WR correlation & 6-15%+ SGP hold; directly mirrors GSE Stage 5 SGP paywall value. | Ship interactive public `/guides/sgp-correlation-tax` explainer with ECharts visual (zero free pick leaks; CTA to `/packages`). |
| 3 | Mid-Funnel (`Product-Led Growth / Lead Magnet`) | Printable Weekly 1-Page Matchup & Prop Cheat Sheets | `printable nfl matchup cheat sheet pdf` | `unknown` | `unknown` | Informational / Transactional (`Download`) | `one page nfl game guide`, `nfl player props matchup sheet`, `week 13 nfl printable sheet`, `nfl cheat sheet every week` | SERP (`FantasyPros`, `BetQL`, `Covers`, `PropsMadness`) forces users to `Ctrl+P` messy web tables -- almost nobody distributes a clean 1-page vector-chart US Letter PDF. Directly showcases GSE's approved 1-page visual guide! | Publish programmatic weekly preview page `/matchups/[week]/[slug]` embedding 16:9 card preview + downloadable free 1-page matchup PDF (member picks gated at `/packages`). |
| 4 | Mid-Funnel (`Retention & "Dad Test" Differentiation`) | Plain-English 1Q/1H, Alt Lines & Early Cashouts | `nfl 1q 1h alternate lines betting strategy` | `unknown` | `unknown` | Informational / Commercial | `first quarter nfl betting strategy`, `nfl alternate spread buying points`, `when to use sportsbook cashout vs hedge`, `safer alternate lines nfl` | Owner first-party insight (40-year bettors learning value in `1Q/1H`, alt cushions, and small win cashouts) confirmed by SERP articles warning against emotional cashouts (`nflanalytic`, `thehammer.bet`, `boydsbets`). | Launch evergreen hub `/guides/beyond-the-point-spread` repurposing the 4 plain-English boxes from our approved 1-page PDF into web + X thread series. |
| 5 | Top/Mid-Funnel (`Weekly Recurring Search Spike`) | Weekly NFL Stadium Weather, Wind & Dome Splits | `nfl weather wind speed impact passing 2026` | `unknown` | `unknown` | Informational | `nfl 15 mph wind passing stats`, `nfl dome vs outdoor scoring`, `nfl stadium weather report week 13`, `kicking wind threshold nfl` | High-frequency Thu-Sun search intent dominated by `NFLWeather.com`, `RotoWire`, `Action Network`; GSE already computes live Open-Meteo 5h stadium kickoff grids + crowd noise + dome auto-close per game. | Auto-publish weekly public `/weather` + per-stadium environment widgets populated by `generate_gse_redline_briefing_pdf.py` data packets. |
| 6 | Top-of-Funnel (`Authority & Fan Education`) | Plain-English Trench, Cushion & Clock Management Metrics | `nfl receiver cushion red zone pass rush stats` | `unknown` | `unknown` | Informational | `nfl receiver separation yards avg`, `pass rush pressure rate leaders 2026`, `nfl 4th down clock management stats`, `nfl turnover luck dropped ints` | SERP shows fans searching Next Gen Stats separation (~2.8 yd NFL avg), red-zone TD rates, Vikings/SEA pressure leaders, and 4th-and-1 analytics (`~75%` league conversion); GSE's PDF translates each into plain English. | Embed lightweight `redline-echarts-specs.ts` interactive mirrors on public game preview cards to capture long-tail player/team matchup queries. |

---

## 3. Competitive Positioning & Guardrail Checks

1. **Product-Led Moat:** Competitors sell dense dark tables or raw spreadsheets (`Ctrl+P` workarounds). GSE's **Warm-Ivory 1-Page Visual Matchup Guide PDF** turns real 2026 tracking, injury-adjusted healthy roster share, almost-intercepted vs actual INT luck gaps, `0-4 yd` receiver cushion rulers, and run-gap scrimmage arrows into an instant 60-second printable briefing anyone can read at Sunday kickoff.
2. **Social-to-SEO Loop (Fail-Closed):**
   - X (`@GalaxySportsHQ`) publishes the `1200x675` visual card PNG + plain-English surprise-risk hook (**zero external links in the root tweet**), putting the `/matchups/...` or `/packages` link strictly in the self-reply.
   - Instagram carousel / 9:16 Reel summarizes 2 chart takeaways + `"Link in bio"`.
   - Landing pages convert free PDF readers into `/packages` members without exposing official gated picks, `1Q/1H` tickets, player prop plays, or SGP legs on public pages.
3. **Measurement Readiness (Owner Action):** Connect Google Search Console (`galaxysportsedge.com`) and optional Semrush MCP auth so `unknown` volume/KD fields can be replaced with verified live query telemetry before allocating ad or copywriter budgets.
