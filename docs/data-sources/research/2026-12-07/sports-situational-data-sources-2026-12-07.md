# Sports Situational Data Sources -- Deep Dig (outside Reddit)

**Date:** 2026-12-07 (researched ~23:22–23:50 CT) · **Order:** Garrett, Dec 7, 2026, 23:22 CT ("all the sports situational [data]")
**Purpose:** feed GSE weekly-cycle **Layer 4 (situations)** and **Layer 5 (venues / weather / refs)**, plus Layer 2 (health) context. NFL + NBA first; MLB / NHL / soccer where real.
**Method:** web search + primary-source pages/docs read through the search index's crawls of the sources themselves. Verification levels per dossier: **PRIMARY** = the source's own docs/pricing/pages were read; **PARTIAL** = some primary material + some third-party; **LISTICLE** = third-party claims only, flagged UNVERIFIED.
**Firecrawl note:** the Firecrawl skill was read and its API checked live -- the plan shows **remainingCredits: −2 of 1,000** for the current billing period (Nov 22–Dec 22, 2026), i.e. credits are exhausted, so no Firecrawl scrapes were run. All "primary source" verification below came from crawls of the sources' own pages/docs surfaced via search. Closing this gap = a Firecrawl top-up or renewal on Dec 22.

**Headline:** almost everything in Layers 4–5 is computable **free** from data GSE already has (nflverse schedules) plus two cheap query engines (SportsDatabase/SDQL and KillerSports) that add the one thing nflverse lacks: **historical closing lines joined to situational fields**, which is what turns a "spot" into a testable, market-relative claim. The single highest-value free artifact found is a prebuilt Hugging Face table that already joins rest, travel, weather, roof, surface and closing lines for every NFL team-game 1999–2026 (Dossier 19 -- provenance unverified, verify before trusting).

---

## Category 1 -- Trend / spot query engines (the "ask any situational question" layer)

### 1. SportsDatabase.com -- peer SDQL databases + API (incl. the GimmeTheDog datasets)
- **WHAT:** Peer-sourced SDQL databases for NFL, NBA, WNBA, NCAABB, NCAAFB, CFL, NFL preseason, NHL, MLB, ATP, Premier League, World Cup, MLS, UFC. Game-level rows carry box score, coach, conference/division, day, streaks, **closing line/total from multiple books (line ave, dk, fd, mgm…)**, plus player-level tables (QB/RB/Receiver in NFL; Player tables in NBA with a `rest` field). Users contribute their own parameters and datasets -- the flagship free NFL/NBA/MLB datasets on the platform are literally named **"GimmeTheDog"** (the old gimmethedog.com SDQL front-end now lives here as a dataset). Query pages at `sportsdatabase.com/<SPORT>/query.html` and `s3.sportsdatabase.com` return live result tables (verified: NFL queries returning 2026 games with line/margin/ATS margin/total columns).
- **WHERE:** https://sportsdatabase.com · query UI e.g. https://sportsdatabase.com/NFL/query.html · API access via account/token (https://sportsdatabase.com/account).
- **HOW:** SDQL text queries (`parameters @ conditions`, prefixes `p:` previous game, `o:` opponent, `n:` next game). API plans **verified on the site's own account page**: free guest tier; Link Requests **$25/mo** (1,000 requests/day, 2 parameters), **$100/mo** (10,000/day, 16 params), **$250/mo** (100,000/day, 128 params). Token issued on signup (email + username).
- **LAYER:** 4 (situations) + 5 -- produces market-relative spot records: e.g. "road favorite off a bye," "home dog in division game on short rest," each with ATS margin vs the close, not just W/L.
- **CREATIVE ANGLES:** user-defined parameters mean GSE can register its own fields (e.g. a computed rest-differential or travel flag) and let SDQL do the historical slicing; cross-sport -- the same query grammar covers NBA B2B spots and MLB starter spots.
- **RISKS:** peer-sourced data quality varies by dataset; lines are closing lines from named books (good) but provenance per dataset differs; API parameter caps on cheap tiers limit wide feature pulls.
- **FIRST TEST + VERDICT:** run 10 canonical spots (post-bye road fav, TNF home team, divisional home dog, NBA B2B road team, 3-in-4) on the free guest tier and cross-check 20 random rows against nflverse schedules + PFR. **TEST → likely ADOPT** (the $25 tier is the cheapest market-joined situational history available anywhere).
- **ENGINE VALUE:** HIGH -- supplies **labels** (ATS margin vs close) joined to situational features, which nflverse alone cannot (nflverse schedules carry spread/total for recent eras but the SDQL corpus is deeper and query-native). Partially redundant with KillerSports (Dossier 2); pick one as primary after the head-to-head test.

### 2. KillerSports -- SDQL + Trend Vault + Subsets optimizer
- **WHAT:** The original SDQL site (killersports.com): query engine over historic box scores for NFL, NBA, MLB, NHL, NCAAF, NCAAB with fields including temperature, surface, coaches, lines, and situational parameters (rest is a first-class field -- canonical example from their docs: `week = p:week + 2 and AF` isolates road favorites off a bye). **Subsets** tool auto-evaluates ~70 logical subsets (incl. rest situations) for data-mined trend discovery; Trend Vault + saved trends on higher tiers.
- **WHERE:** https://killersports.com · NBA SDQL manual (PDF, 2008, still canonical): hosted on killersports.com.
- **HOW:** Web SDQL queries; pricing **per a LineGoat review that read killersports.com/plans-premium (checked 2026-10-17) -- PARTIAL verification**: Free 10 queries/sport/day + 2 saved trends; Basic $19/mo (150/day); Pro $39/mo (unlimited queries, 200 saved trends); Premium $79/mo (Trend Vault, Subsets optimizer, GameDay Trends).
- **LAYER:** 4 + 5 -- same role as SportsDatabase; Subsets is a hypothesis generator for spots GSE hasn't thought to query.
- **CREATIVE ANGLES:** run Subsets on totals × weather subsets (cold + wind + divisional) to surface candidate spots, then validate out-of-sample in the engine before any belief.
- **RISKS:** **data-mining is the business model** -- Subsets will happily return 86-46-6 ATS mirages (a Nov 2026 Medium write-up showcases exactly one); survivorship/multiple-comparisons risk is extreme. Treat every output as an unvalidated hypothesis. NFL history depth not stated on pages read (NBA DB documented from 1995-96) -- UNVERIFIED for NFL depth.
- **FIRST TEST + VERDICT:** free tier, same 10 canonical spots as Dossier 1; compare row counts and line values against SportsDatabase. **TEST** (redundant-with-#1 bake-off; keep the winner).
- **ENGINE VALUE:** HIGH as a query surface, MEDIUM as data (overlaps SportsDatabase and, for raw fields, nflverse). Its unique yield is speed of hypothesis testing, not new raw data.

### 3. TeamRankings -- precomputed situational splits (+ BetIQ)
- **WHAT:** Matchup "Situational Trends" pages with W/L, ATS and O/U records across ~26 precomputed splits: No Rest / 1 Day Off / 2–3 / 4+ Days Off, With Rest Advantage / Disadvantage / Equal Rest, After Win/Loss, home/away, favorite/dog, division/conference. History to ~2007 (per a third-party scraper listing). NBA pages verified in crawl; NFL/NBA/MLB/NHL/NCAAF/NCAAB covered.
- **WHERE:** https://www.teamrankings.com (matchup pages per game).
- **HOW:** Free web pages; **no public API**. Scrape surface exists (a third-party Apify actor, parseforge/teamrankings-scraper, advertises 1,316 leaderboards + closing-line game logs -- third-party, ToS risk). BetIQ is their paid custom-trend builder (details UNVERIFIED).
- **LAYER:** 4 -- instant rest-split records for the reasoning trail ("team X is 4–11 ATS on no rest since 2019") without building the query.
- **CREATIVE ANGLES:** use as the *display* layer for spots the engine already believes -- precomputed splits are presentation-ready for cards/content; cross-check engine-computed splits against theirs as a QA harness.
- **RISKS:** precomputed = their definitions, their window choices; scrape-only access; splits are small-sample by construction.
- **FIRST TEST + VERDICT:** hand-verify 5 splits against nflverse-computed equivalents. **CONTEXT-ONLY / LEARN** -- a QA mirror and content garnish, not an engine input.
- **ENGINE VALUE:** LOW as data (everything is derivable from schedules GSE has); MEDIUM as verification cross-check.

### 4. Action Network / Bet Labs
- **WHAT:** Bet Labs is the veteran point-and-click system builder (filters over historical games + lines) bundled in Action Network PRO. Action's free NFL Betting Primer (weekly, current for Week 13 2026) has public tabs: Matchups, Systems, Public betting, Key Numbers (60 seasons of final scores vs spreads/totals), **Weather (kickoff forecasts ranked by wind + a "Chaos Rating")**, Records, Teams. PRO content publishes referee ATS/O-U trend tables (their referee trend archives go back to 2003 in article form).
- **WHERE:** https://www.actionnetwork.com (Primer + articles free; Bet Labs behind PRO).
- **HOW:** PRO pricing **third-party only** ($24.99/mo per a Nov 17, 2026 comparison -- UNVERIFIED at source). No API. Systems engine is paywalled and UI-only.
- **LAYER:** 4 + 5 (weather tab is a fast game-day sanity check; key-numbers table is genuinely useful for alt-line reasoning).
- **CREATIVE ANGLES:** their published referee/system trends are *consensus* spots -- useful inversely: if Action has a system for it, the market likely prices it; GSE's edge test is whether the spot survives *after* their audience sees it.
- **RISKS:** paywalled core; trend content is marketing-shaped (cherry-picked windows); no export.
- **FIRST TEST + VERDICT:** read the free Primer weekly; do not buy PRO until the SDQL bake-off (Dossiers 1–2) shows a gap Bet Labs uniquely fills. **LEARN-ONLY.**
- **ENGINE VALUE:** LOW-MEDIUM -- key-numbers distribution is computable from nflverse scores + lines; the rest is consensus-trend awareness.

### 5. Stathead (Sports Reference)
- **WHAT:** The query layer over Pro Football Reference / Basketball Reference etc.: Game Finder, Play Finder, Team Game Finder with deep filters (players since 1920, games since 1933, plays since 1978 for football). PFR box scores underneath carry roof, surface and weather (see Dossier 20), so game-level situational filtering is plausible -- **but whether referee and weather are exposed as Stathead query filters was NOT verified**.
- **WHERE:** https://www.sports-reference.com/stathead
- **HOW:** Subscription, **verified at source: plans start at $9/mo, first month free**. Web UI; results exportable to CSV from the UI.
- **LAYER:** 4 + 5 (if weather/ref filters exist) and Layer 3 matchup history generally.
- **CREATIVE ANGLES:** Play Finder situational splits (e.g. a QB's throws in 4th-quarter one-score games in cold weather) feed the matchup layer with spot conditioning.
- **RISKS:** UI-only (no API), Sports Reference rate limits/ToS on any scraping; unverified filter depth for the exact fields GSE wants.
- **FIRST TEST + VERDICT:** take the free first month, test three queries: (a) games filtered by temperature/wind, (b) games by referee, (c) team games off a bye with line filters. **TEST** -- cheap, and the answer decides ADOPT vs pass.
- **ENGINE VALUE:** MEDIUM -- mostly redundant with nflverse + SDQL for game-level spots; unique only if Play Finder situational splits get used for player-prop reasoning.

### 6. StatMuse -- natural-language stats API + MCP server
- **WHAT:** StatMuse's developer platform (**docs verified at developer.statmuse.com**): a REST `/ask` endpoint (`GET https://api.statmuse.com/sports/{domain}/v1/ask?input={question}`) for nba, nfl, nhl, mlb, wnba, cfb, pga, fc -- returns a written answer + structured result rows. Crucially it answers **betting-shaped questions**: over/under and ATS records, trends and head-to-head splits are first-class. The MCP server (`https://api.statmuse.com/mcp`, 15 tools incl. `get_stats`, `get_games`, `get_game_details` -- box scores, lineups, **venue details and weather**, scheduled-game odds -- and `get_news`) plugs straight into agent workflows.
- **WHERE:** https://developer.statmuse.com (docs + OpenAPI 3.1 reference).
- **HOW:** API/MCP access is **beta, included with a StatMuse+ membership** (price not captured -- UNVERIFIED); key via dashboard (`x-statmuse-api-key` header); quota headers (`X-Quota-*`) on responses; **"for personal, non-commercial use only"** per the portal -- a real constraint for a commercial engine.
- **LAYER:** 4 (trend/ATS splits in natural language) + a fast fact-check lane for content ("verify this number" callouts).
- **CREATIVE ANGLES:** as an *adversarial verifier*: ask StatMuse the same spot question the engine answered from SDQL; disagreement = audit trigger. MCP form fits the fleet's existing MCP bus.
- **RISKS:** NL parsing can silently mis-scope a question (always read the returned structured `query`); commercial-use restriction; beta API, shapes may change; quota costs per tool call.
- **FIRST TEST + VERDICT:** if a StatMuse+ membership exists or is cheap, wire the MCP read-only and run the 10 canonical spots through it as a cross-check. **TEST (as verifier, not as source of record).**
- **ENGINE VALUE:** MEDIUM -- no raw data GSE can't get elsewhere; value is query speed + an independent second implementation for verification.

### 7. Covers.com -- matchup/trend pages
- **WHAT (LISTICLE-level only):** matchup pages with league ATS tables and roughly 8 trend lines per matchup, referee and weather coverage in their NFL matchup content per third-party comparisons. **Not verified at the primary source in this dig** -- Covers pages were not successfully read.
- **WHERE:** https://www.covers.com
- **HOW:** Free web; no known API.
- **LAYER:** 4/5 garnish at best.
- **RISKS:** unverified everything; trend lines are small-sample marketing copy.
- **VERDICT:** **CONTEXT-ONLY, UNVERIFIED** -- gap item: one Firecrawl scrape of an NFL matchup page would settle what they actually carry (blocked by exhausted Firecrawl credits, see header).
- **ENGINE VALUE:** LOW.

### 8. DRatings -- matchup pages with hourly weather + referee-effect labels *(found during the OddsShark check)*
- **WHAT (PRIMARY -- pages read in crawl):** Free per-game prediction pages (NFL shown) that bundle: hourly kickoff-window weather (temp, humidity, precip %, wind by hour), the **named referee with qualitative crew-effect labels** ("Moderate Over Crew," "Lean Under Crew," "Moderate Away Crew"), multi-book line tables with no-vig prices, steam-move logs, and a factor breakdown (Base Rating / Referee / Bet Trends / Sharp Line).
- **WHERE:** https://www.dratings.com/predictor/nfl-football-predictions/… (per-game URLs).
- **HOW:** Free web pages; no API found. Scrape-shaped (static tables).
- **LAYER:** 5 -- a one-page game-day bundle of exactly the two Layer-5 inputs (weather at kickoff + which crew and its lean).
- **CREATIVE ANGLES:** their referee-effect label is a ready-made prior to test against RotoWire/NFL Savant numbers (Dossiers 10–11): where all three agree on a crew lean, the reasoning trail can cite convergence.
- **RISKS:** qualitative labels, methodology opaque; per-game URL discovery needed; no history depth visible.
- **FIRST TEST + VERDICT:** scrape one Sunday slate, compare ref labels vs RotoWire's quantitative table. **TEST.**
- **ENGINE VALUE:** MEDIUM-LOW as data; MEDIUM as a convergence check for Layer 5.

### 9. OddsShark -- NOT VERIFIED (gap entry, not counted as a dossier)
Named in the mission; its matchup pages are widely described as carrying weather + trends, but no OddsShark page was successfully read at the primary source in this dig (the search surfaced DRatings instead). Closing the gap takes one direct page read when Firecrawl credits renew (Dec 22) or a browser pass. Nothing about OddsShark below should be treated as established.

---

## Category 2 -- Officials (assignments + historical tendencies)

### 10. Football Zebras -- NFL crew rosters & weekly assignments
- **WHAT (PRIMARY):** The assignment source of record for NFL officials: weekly crew assignments, full crew rosters (2026: 121 officials, 17 crews + 2 swing officials). Crews are stable (~90% position share 2014–2025), which is what makes crew-level tendency modeling legitimate.
- **WHERE:** https://www.footballzebras.com
- **HOW:** Free web; assignments post weekly (typically mid-week). No API; scrape or hand-log.
- **LAYER:** 5 -- the *forward-looking* half of the ref signal: who has this week's game, known before kickoff.
- **CREATIVE ANGLES:** join assignments × NFL Savant/RotoWire tendency tables (Dossiers 10–11) on game day; crew × opponent style (e.g. a flag-heavy crew vs a grabby secondary) is a matchup-layer interaction, not just a totals lean.
- **RISKS:** assignment timing (playoff/all-star crews differ); swing officials blur crew identity in some weeks.
- **FIRST TEST + VERDICT:** log Week 14–15 assignments and join to the tendency table. **ADOPT** (it's the only clean assignment feed; free).
- **ENGINE VALUE:** HIGH for Layer 5 completeness -- tendencies without assignments are trivia; assignments make them features.

### 11. RotoWire -- NFL referee assignments & betting trends by crew
- **WHAT (PRIMARY -- article read, updated Nov 4, 2026):** Leaderboards for all 17 referees over 2019–2025 + 2026 (2,045 games): home/away ATS, favorite/dog ATS, points vs closing total, penalties/game -- **with significance testing across officials**, which almost nobody else does. Their stated data sources: nflverse, Football Zebras, ESPN, VegasInsider.
- **WHERE:** https://www.rotowire.com/football/article/nfl-referee-assignments-betting-trends-by-crew-133202
- **HOW:** Free article (RotoWire account walls vary by content; this piece was readable). No API for this table.
- **LAYER:** 5 -- quantitative crew tendencies vs the close (the market-relative version of ref stats).
- **CREATIVE ANGLES:** significance-tested table = the discipline template: GSE should publish/cite only crew effects that survive the same multiple-comparison skepticism; use their table to seed priors, then recompute from nflverse + Zebras data in-house.
- **RISKS:** article updates on their cadence; numbers are theirs (recompute before citing -- the callout tactic requires GSE-verified figures).
- **FIRST TEST + VERDICT:** recompute 3 crews' totals-vs-close from nflverse and compare. **ADOPT as prior + template; recompute for anything published.**
- **ENGINE VALUE:** MEDIUM-HIGH -- the underlying computation is fully replicable from data GSE has (schedules + assignments); the value is the validated methodology and a ready cross-check.

### 12. NFL Savant -- per-referee penalty-tendency indices
- **WHAT (PRIMARY):** Per-referee pages (`nflsavant.com/referees/<name>`) with **era-adjusted penalty-type indices** (100 = league rate for that ref's seasons), flags/game, penalty yards, home/away flag split, and "signature calls" with minimum-volume thresholds; full crew tables. Crew data from 2014, patchy 2017–2020.
- **WHERE:** https://www.nflsavant.com
- **HOW:** Free web; scrape-shaped tables.
- **LAYER:** 5 -- penalty-*type* tendencies (e.g. a crew that calls DPI at 130 index) feed prop-level reasoning (WR/DB matchups, sack/pressure props via holding rates), not just totals.
- **CREATIVE ANGLES:** penalty-type index × team penalty profile (a high-DPI crew + a deep-shot offense = explosive-play environment) -- a genuinely under-modeled interaction.
- **RISKS:** patchy years; index methodology is theirs; small samples on rare penalty types.
- **FIRST TEST + VERDICT:** pull 5 crews' indices, sanity-check against PFR/nflverse penalty data. **TEST → likely ADOPT** as the penalty-type layer.
- **ENGINE VALUE:** MEDIUM-HIGH -- penalty-type splits by crew are NOT in nflverse schedules (play-by-play has penalties, so it's computable with real work; Savant saves that work and adds era adjustment).

### 13. Sharp Football Analysis -- weekly referee assignment + impact analysis
- **WHAT (PRIMARY -- Week 13, 2026 piece read):** Free weekly articles joining that week's assignments to crew tendencies with concrete, current numbers (e.g. Week 13, 2026: Cheffers crew called 43% of its penalties on the home team in 2026; home teams 62% SU with Cheffers over a decade; home dogs 31-20-3 ATS under him).
- **WHERE:** https://www.sharpfootballanalysis.com
- **HOW:** Free articles; no API.
- **LAYER:** 5 -- narrative-grade, current-season-weighted ref context for the reasoning trail.
- **CREATIVE ANGLES:** their framing (current-season % + decade record side by side) is the right way to present ref signals without overclaiming -- adopt the framing for GSE cards.
- **RISKS:** weekly cadence, editorial selection; numbers must be recomputed before GSE cites them.
- **VERDICT:** **LEARN-ONLY / CONTEXT** -- read weekly, cite never (recompute instead).
- **ENGINE VALUE:** LOW as data; MEDIUM as presentation doctrine.

### 14. Basketball-Reference -- NBA referee register
- **WHAT (PRIMARY):** Season referee registers (`basketball-reference.com/referees/<season>_register.html`), 1988-89 through 2026-27: per-referee games, and FGA/FTA/PF/PTS for games they worked -- overall, home, visitor, and home-minus-visitor -- all relative to league average. Free, stable, scrapeable tables. **Caveat stated plainly on the data:** fouls are game totals, not calls attributed to that individual ref (NBA crews are 3 officials; attribution is crew-level in effect).
- **WHERE:** https://www.basketball-reference.com/referees/
- **HOW:** Free web tables; Sports Reference rate limits apply to scraping (be gentle; they throttle/ban aggressive scrapers).
- **LAYER:** 5 (NBA) -- ref-crew pace/foul environment: FTA rate and total-points leans by assigned crew.
- **CREATIVE ANGLES:** home-minus-visitor FTA differential by ref × teams with extreme home/road foul splits; combine with B2B/rest (tired teams foul more; a high-whistle crew amplifies it).
- **RISKS:** game-total attribution; BRef ToS/rate limits; tendencies are small effects -- significance discipline required (see Dossier 11's template).
- **FIRST TEST + VERDICT:** pull 3 seasons, join to hoopR assignments, test whether crew FTA-rate predicts totals residuals. **TEST.**
- **ENGINE VALUE:** MEDIUM -- the only long, free NBA ref history; hoopR gives assignments/L2M (Dossier 22) but not this register's depth.

### 15. NBA Stuffer -- referee stats + assignments timing
- **WHAT (PARTIAL -- site pages read):** Per-referee home win %, home points differential, total points/game, called fouls/game, foul % home vs road, foul differential. Also documents the operational fact that **NBA referee assignments post on NBA.com at 9:00 AM ET on game day** -- the velocity constraint for any NBA ref signal. Sells game-by-game referee stats + odds in Excel, updated 2–4h after the last game (price not captured).
- **WHERE:** https://www.nbastuffer.com (per-season referee stats pages).
- **HOW:** Free web tables; paid Excel downloads (price UNVERIFIED).
- **LAYER:** 5 (NBA) -- same signal family as Dossier 14 with a betting-join (odds in the paid file).
- **CREATIVE ANGLES:** the paid game-by-game file, if cheap, is the fastest way to a ref × closing-total training set for NBA without building the join from hoopR + odds archives.
- **RISKS:** small operation, update cadence varies; verify a sample against BRef before paying.
- **FIRST TEST + VERDICT:** cross-check 20 games vs BRef register. **TEST.**
- **ENGINE VALUE:** MEDIUM -- convenience join (refs + odds) that is otherwise buildable from hoopR + BRef + odds data.

### 16. UmpScorecards -- MLB umpire accuracy/favor (ump.bot + malteranalytics as watch notes)
- **WHAT (PRIMARY):** Per-umpire, per-game called-pitch grading since 2015: accuracy, consistency, **favor (home)**, total run impact, correct calls above expected. Data pages at umpscorecards.com/data/umpires; per their About page they built their own API. A Kaggle mirror ("MLB Baseball Umpire Scorecards 2015–2022," CSV) exists for bulk history.
- **WHERE:** https://umpscorecards.com
- **HOW:** Free site; API exists per their About (docs/access terms not fully read -- PARTIAL). Kaggle mirror free with Kaggle account.
- **LAYER:** 5 (MLB) -- home-plate umpire is the single strongest officials signal in any sport (strike zone size moves totals and K props directly).
- **CREATIVE ANGLES:** ump favor/accuracy × pitcher profile (borderline-command pitchers gain/lose most from a wide/tight zone) × catcher framing -- a three-way interaction for K props and F5 totals.
- **RISKS:** ABS (automated ball-strike) era changes the signal's meaning season by season -- model per-era; Kaggle mirror stops at 2022.
- **FIRST TEST + VERDICT:** when MLB season returns, join 2025 scorecards to game totals and test zone-size vs total residuals. **ADOPT for MLB lane** (dormant in December; build the join in spring).
- **ENGINE VALUE:** HIGH for MLB -- pitch-level grading is NOT derivable from box scores; this is genuinely new information. *Watch notes:* **ump.bot** (AI-graded scorecards promised from Opening Day Mar 25, 2026, API "later this season" -- placeholder pages today: WATCH) and **malteranalytics.com** (free per-ump accuracy leaderboards + hitter/pitcher-friendly zone labels, current for 2026: a free cross-check).

### 17. Scouting The Refs -- NHL daily assignments + per-referee stats
- **WHAT (PRIMARY -- Dec 3/5/6, 2026 daily pages read):** Daily NHL referee/linesperson assignments with deep per-official stat blocks: goals/game, PP opportunities/game, penalties/game, PIM/game, % of penalties on home, penalty differential, home win %, OT/SO rate, calls by period, calls by penalty type, career games -- plus linesperson stats (icings, offsides, faceoff home win %). Current-season + prior-season side by side, with league ranks.
- **WHERE:** https://scoutingtherefs.com (daily "Today's NHL Referees and Linespersons" posts).
- **HOW:** Free web; daily cadence; scrape-shaped.
- **LAYER:** 5 (NHL) -- PP-opportunity rate by crew is the NHL totals/puck-line input (more PPs = more goals, more variance).
- **CREATIVE ANGLES:** crew PP rate × team PP/PK efficiency mismatch; OT rate by ref for live/OT prop reasoning; linesperson faceoff stats are a curiosity, not a signal.
- **RISKS:** daily-post format (archive assembly needed for history); no API.
- **FIRST TEST + VERDICT:** scrape a month of dailies, join to results, test PP-rate vs totals. **TEST.**
- **ENGINE VALUE:** MEDIUM -- NHL officials data is otherwise scattered; this is the richest free single source.

### 18. RefMetrics -- NHL referee statistics dataset
- **WHAT (PRIMARY -- site read):** A structured NHL officiating dataset: 7,658 games (7,474 completed), 108 officials (59 referees, 58 linespersons), 6 seasons (2021-22 → 2026-27), 100% crew coverage, with per-referee PIM/game and goals/game leaderboards, OT rates, venue attendance.
- **WHERE:** https://www.refmetrics.com/hockey/nhl
- **HOW:** Free web presentation of the dataset (export/API terms not read -- PARTIAL).
- **LAYER:** 5 (NHL) -- the bulk-history complement to Scouting The Refs' daily pages.
- **CREATIVE ANGLES:** six seasons of crew history = train the NHL ref prior here, apply it via Scouting The Refs' daily assignments.
- **RISKS:** newer/less-proven source; verify samples against NHL official data.
- **FIRST TEST + VERDICT:** cross-check 30 games vs Scouting The Refs. **TEST.**
- **ENGINE VALUE:** MEDIUM -- history depth Scouting The Refs doesn't package.

---

## Category 3 -- Rest / schedule / travel & venues / weather (the computable core)

### 19. Hugging Face: Karmane/nfl-rest-advantage-travel-spot-research-sample -- prebuilt situational feature table
- **WHAT (schema verified via the HF dataset viewer surfaced in search; provenance NOT verified):** A per-team-game table, 1999-09-12 → 2026-01-17, with exactly the Layer 4+5 feature set: `div_game`, `rest_days`, `opponent_rest_days`, `rest_advantage_days` (−8..8), `is_short_week`, `is_long_rest`, `is_off_bye`, `rest_bucket`, `rest_edge_bucket`, `temp` (−6..94), `wind` (0..31), `roof` (4 classes), `surface` (10 values), `stadium` (87), `travel_miles` (0..2,720), `timezone_shift_hours` (−3..3), `traveled_eastward/westward`, `travel_bucket` -- **plus labels**: closing moneyline/spread/total + odds, implied probabilities, scores, margin, `ats_margin`, `covered_spread`.
- **WHERE:** https://huggingface.co/datasets/Karmane/nfl-rest-advantage-travel-spot-research-sample
- **HOW:** Free HF download (license not captured -- CHECK before commercial use). Almost certainly derived from nflverse schedules (the field set matches), i.e. someone already did GSE's join work.
- **LAYER:** 4 + 5 -- features AND market labels in one table: a ready training/eval set for rest/travel/weather effects vs the close.
- **CREATIVE ANGLES:** use as the *validation harness*: compute the same features in-house from nflverse, diff against this table -- disagreements find bugs in one pipeline or the other; then use its 27 seasons to power-test which rest/travel buckets have sample sizes worth believing.
- **RISKS:** **provenance/methodology undocumented on what was read** -- travel-mile and timezone computations could embed errors; license unknown; single-author dataset, may go stale (ends Jan 2026 in the sample read).
- **FIRST TEST + VERDICT:** download, recompute rest_days and roof for one full season from nflverse, diff. If diff ≈ 0: **ADOPT as eval harness** (still compute production features in-house). If diff is material: CONTEXT-ONLY and the diff itself is the finding.
- **ENGINE VALUE:** HIGH as a harness -- it is the only artifact found that joins situations to closing lines across 27 seasons in one free file. Zero *new* raw information vs nflverse; all value is the join + the labels.

### 20. Pro Football Reference box scores -- historical game-weather archive
- **WHAT (PRIMARY -- many box scores read):** Every game's Game Info table carries **Roof (outdoors/dome/retractable), Surface, Weather (temperature, relative humidity, wind mph, wind chill) and the Vegas Line**, with history reaching back decades (samples read from the 1960s–70s forward). This is the deepest *observed* (not forecast) game-weather archive that is freely readable.
- **WHERE:** https://www.pro-football-reference.com/boxscores/<gameid>.htm
- **HOW:** No public API. HTML scrape only -- Sports Reference enforces rate limits and bans aggressive scraping; any pull must be slow, cached, and one-time-backfill shaped. (nflverse schedules already carry roof/surface and some weather-adjacent fields for the modern era -- check coverage before scraping anything.)
- **LAYER:** 5 -- observed-weather labels for training weather effects (forecasts are for game day; *observed* weather is for learning).
- **CREATIVE ANGLES:** wind × total residuals by era (stadium renovations change wind exposure -- join with stadium metadata); wind chill vs kicking performance for FG props.
- **RISKS:** ToS/rate limits (real ban risk -- this is the riskiest scrape in the report); much of the modern-era value is redundant with nflverse.
- **FIRST TEST + VERDICT:** first check nflverse schedule weather/roof coverage by season; scrape PFR only for seasons/fields nflverse lacks, at polite rates. **TEST (coverage audit first).**
- **ENGINE VALUE:** MEDIUM -- unique for deep-history observed weather; redundant for recent seasons.

### 21. WeatherNext (Google DeepMind) -- ensemble forecast source *(already GSE's flagship build)*
- **WHAT:** 50-member ensemble forecasts (0.25°; temperature, wind, precipitation, humidity, pressure) via Earth Engine / BigQuery / GCS (historic 2020–present; CC BY 4.0 historic, real-time under GDM terms). Access accepted for GSE on Dec 7, 2026; ingestion build in flight (branch feat/weathernext-ingestion-2026-12-07) computing wind mean + P(≥15 mph) + P(≥20), precip probability/accumulation, temp, humidity over the kickoff→+4h window per stadium, with roof gating.
- **WHERE:** Earth Engine `projects/gcp-public-data-weathernext/assets/126478713_1_0`; GCS `gs://weathernext/126478713_1_0/zarr`.
- **LAYER:** 5 -- the *forward* weather signal (probability distributions, not point forecasts) that observed archives (Dossier 20) can't provide pre-game.
- **CREATIVE ANGLES:** ensemble spread itself is a feature (high spread = forecast uncertainty = wider total distribution); P(wind ≥ 20) × pass-rate sensitivity by QB.
- **RISKS:** license split (historic vs real-time terms); access tied to the requesting account.
- **VERDICT:** **ADOPT -- already in flight**; tonight's MNF card already consumed a WeatherNext read (Lumen Field). Listed here so the situational map is complete.
- **ENGINE VALUE:** HIGH -- replaces single-point forecasts with distributions; the historic archive also enables forecast-vs-observed verification (the Week 13 outdoor-game check in the build).

---

## Category 4 -- Data ecosystems (where the raw features actually live)

### 22. nflverse stack -- nflreadr / nflreadpy / sportsdataverse
- **WHAT (PRIMARY -- package docs read):** The open NFL data commons (GitHub-release parquet, CC BY 4.0; FTN charting CC BY-SA 4.0): play-by-play 1999+, schedules (with **roof, surface, rest-derivable dates, spread/total**), rosters 1920+, depth charts 2001+, **injuries 2009+ (status + practice participation)**, **snap counts 2012+**, play-by-play participation 2016+, FTN charting 2022+, Next Gen Stats via sportsdataverse. R (nflreadr, v1.5.1 on CRAN) and Python (nflreadpy, Polars) loaders; JS loaders in sportsdataverse.
- **WHERE:** https://github.com/nflverse · https://pypi.org/project/nflreadpy · CRAN nflreadr.
- **HOW:** Free, no auth; load_* functions pull parquet from GitHub releases. GSE already uses this stack.
- **LAYER:** 1 (usage: snaps/participation), 2 (health: injuries/practice), 4 (situations: rest/bye/division derivable from schedules), 5 (roof/surface; referee names appear in schedules-adjacent data for crew joins).
- **CREATIVE ANGLES:** practice-participation *trajectory* (DNP→LP→FP across Wed–Fri) as a health signal with velocity, not just the Friday status; snap-count delta after a teammate's injury (usage redistribution) joined to the situational layer.
- **RISKS:** FTN data is CC BY-SA (share-alike -- mind commercial packaging); injury data reflects team reports (gamesmanship included); NGS via this route is internal-only per GSE doctrine regardless.
- **VERDICT:** **ADOPT -- already the engine's spine.** This dig's conclusion: Layers 4–5 need *joins and labels* on top of nflverse, not new raw feeds.
- **ENGINE VALUE:** FOUNDATIONAL -- every other dossier in this report is either a join against nflverse or a cross-check of it. (Mirror note: HF dataset `dismalnow/nfl-stats-2021-2025` repackages nflverse parquet, CC BY 4.0 -- a convenience mirror, nothing new.)

### 23. hoopR / nbaverse (sportsdataverse) -- NBA data commons
- **WHAT (PRIMARY -- docs read):** 1,300+ functions wrapping ESPN + stats.nba.com: `load_nba_pbp` (2002+), schedules/box scores from 1994, **`load_nba_officials` and `nba_referee_assignments()`** (official assignment feeds), **`nba_l2m()`** (the NBA's Last Two Minute officiating reports -- graded calls/non-calls), lineup and possession loaders. Python mirror: sportsdataverse-py.
- **WHERE:** https://hoopR.sportsdataverse.org · GitHub sportsdataverse.
- **HOW:** Free R/Python; stats.nba.com endpoints are sometimes blocked from cloud IPs (known quirk -- ESPN-backed loaders are the fallback).
- **LAYER:** 4 (NBA rest: B2B, 3-in-4, rest differential -- all computable from schedules), 5 (ref assignments + L2M), 2 (lineups).
- **CREATIVE ANGLES:** L2M reports are *graded officiating truth* -- crew error rates in clutch minutes as a late-game signal; rest-differential × altitude (Denver/Utah home spots) is the classic NBA situational interaction and fully computable here.
- **RISKS:** stats.nba.com cloud blocking; L2M only covers close games' final 2 minutes (selection bias by design).
- **FIRST TEST + VERDICT:** build the NBA rest table from schedules; verify against TeamRankings rest splits (Dossier 3). **ADOPT** (it's the nbaverse spine, same role as nflverse).
- **ENGINE VALUE:** HIGH for the NBA lane -- assignments + L2M + schedules in one free stack; BRef register (Dossier 14) adds the long ref history on top.

---

## Category 5 -- News / intel velocity & agent tooling

### 24. Agent-Reach -- agent web-access CLI *(the X sweep's find, verified)*
- **WHAT (verified across the project's own repo + multiple independent trackers):** An MIT-licensed Python CLI (github.com/Panniantong/Agent-Reach) that gives agents read/search access to X/Twitter, Reddit, YouTube (transcripts), GitHub, LinkedIn, Bilibili, Xiaohongshu and more without per-platform API fees -- a capability layer that installs/health-checks/routes underlying tools. Star counts from independent reads: 111.8k (Nov 15, 2026), 113,117 (Nov 19), ~115k (late Nov) -- the sweep's "~118k" is the right order of magnitude. Latest release v1.6.1 (Nov 1, 2026) per one tracker.
- **WHERE:** https://github.com/Panniantong/Agent-Reach
- **HOW:** Free, MIT; some channels need a logged-in session/cookies -- **the project's own guidance is to use a secondary account** (cookie-auth channels carry account-ban risk).
- **LAYER:** 6/intel velocity -- not a data source for the engine; it's plumbing for the *discovery* lanes (beat-writer timelines, insider posts) that surface situational news (injury whispers, beat reports) before official reports.
- **CREATIVE ANGLES:** scheduled beat-writer list sweeps on game mornings (practice-squad elevations, beat observations from warmups) routed into the health layer as *unverified* flags pending official confirmation.
- **RISKS:** platform ToS on cookie-auth access; account-ban risk if misused with a main account; a fast-growing third-party tool = supply-chain risk (pin a version, review before install).
- **FIRST TEST + VERDICT:** install in a sandbox, secondary accounts only, test the X/Reddit/YouTube channels against the existing sweep stack. **TEST.**
- **ENGINE VALUE:** NONE directly (no features/labels); HIGH operationally for the intel-velocity lane if it proves stable.

### 25. RotoWire news wire (companion to Dossier 11)
- **WHAT (PARTIAL):** RotoWire's player-news wire is the fastest structured injury/role news feed in the consumer market (timestamped blurbs with source attribution), plus their injury-report pages aggregate official designations. Pricing for full access not captured in this dig.
- **LAYER:** 2/6 -- velocity: minutes-matter on Sunday inactives and NBA late scratches.
- **RISKS:** consumer wire, not an API product at the tiers checked; terms for programmatic use need checking before any automated ingestion.
- **VERDICT:** **WATCH / CONTEXT** -- GSE's current lanes (official reports via nflverse + X monitoring) cover most of it; revisit if a specific velocity gap appears.
- **ENGINE VALUE:** LOW as data (it's the same news, faster); the timestamp discipline is the lesson.

### 26. Agent tooling wrappers -- machina-sports `sports-skills` + NFL Data MCP
- **WHAT (PARTIAL -- package listings read):** `sports-skills` (PyPI v0.41.0, MIT): zero-config CLI/SDK wrapping ESPN + nflverse + NBA Stats + MLB Stats API + NHL API in an agent-skill format. NFL Data MCP (malav-majmudar/nfl-data-mcp; listed on glama.ai): an MCP server over nflreadpy with a DuckDB cache, tools incl. `get_injuries`, `get_snap_counts`, `get_schedule` (Apache-2.0; public alpha, contracts may change).
- **LAYER:** plumbing for Layers 1–5 -- natural-language/agent access to the same nflverse data.
- **VERDICT:** **WATCH** -- GSE already loads nflverse directly; these help only if an agent lane needs a thinner interface. Alpha software; do not put on the critical path.
- **ENGINE VALUE:** NONE new (wrappers over Dossier 22).

---

## Category 6 -- Academic / competition datasets

### 27. NFL Big Data Bowl (Kaggle)
- **WHAT (PRIMARY):** NGS tracking data releases (player tracking at 10 Hz) with game context fields incl. stadium, stadium type, week, game clock. The tracking/scheme lane (formation, coverage, separation) -- **not** a situational-spots source per se; its situational value is venue/context metadata joined to tracking.
- **WHERE:** https://www.kaggle.com/competitions/nfl-big-data-bowl (annual).
- **LAYER:** 3 (matchups) primarily; venue metadata touches 5.
- **RISKS:** competition terms; **GSE privacy rule applies: all Big Data Bowl work stays PRIVATE until close to submission (deadline Jan 6, 2027)** -- nothing from this lane is published or shared early.
- **VERDICT:** **ADOPT (already GSE's lane)** -- listed for completeness of the situational map.
- **ENGINE VALUE:** HIGH for tracking-derived features; LOW for Layers 4–5 specifically.

---

## Category 7 -- Soccer (situational data is thinner -- honest read)

### 28. football-data.co.uk
- **WHAT (PRIMARY):** Free CSVs of results + bookmaker odds for 25+ leagues over 20+ seasons; no key, no API -- just files. No rest/travel fields, but fixture dates make rest computable.
- **WHERE:** https://www.football-data.co.uk
- **LAYER:** 4 (rest between fixtures, congestion from cup runs -- derivable), market labels (odds) included.
- **VERDICT:** **ADOPT for any soccer lane** -- the soccer equivalent of the nflverse schedules spine.
- **ENGINE VALUE:** MEDIUM -- features derivable (rest, congestion, travel from fixture geography with manual stadium coords); nothing precomputed.

### 29. Understat (via soccerdata) + StatsBomb Open Data
- **WHAT (PARTIAL):** Understat: shot-level xG for the top-5 leagues from 2014/15, accessed via the `soccerdata` Python library (probberechts/soccerdata), which also unifies FBref/other scrapers. StatsBomb Open Data: free event data for select competitions (the gold-standard free event set).
- **LAYER:** 3 (matchup quality: xG) -- situational angles (rest/congestion effects on xG differential) are computed on top, not provided.
- **VERDICT:** **TEST if/when a soccer lane opens**; situational value is derivative.
- **ENGINE VALUE:** MEDIUM for soccer matchups; LOW for situations specifically.

### 30. ClubElo -- DEAD as an API (negative finding)
- **WHAT (verified dead):** api.clubelo.com returned 502 and moved behind auth with registration closed (checked Sep 23, 2026); the soccerdata ClubElo reader is broken as a result. Site pages still render (Vega-Lite), so Elo ratings are scrape-able from pages, but the clean public CSV API is gone.
- **VERDICT:** **DO NOT BUILD ON IT.** Recorded so nobody in the fleet wastes a lane rediscovering this.
- **ENGINE VALUE:** NONE currently (was: team-strength prior for soccer).

### 31. FBref -- advanced data ended Jan 20, 2026 (status note)
- **WHAT (per withqwerty/football-docs, crawled):** Stats Perform terminated the Opta feed behind FBref's advanced stats on Jan 20, 2026; basic results/fixtures remain, with a strict ~3s rate limit. Any older fleet note assuming FBref advanced metrics (xG etc.) is stale -- Understat/StatsBomb (Dossier 29) are the replacements.
- **VERDICT:** **CONTEXT** -- basic fixtures only; do not plan on advanced FBref data.

---

## Synthesis

### The situational feature set this unlocks (per team-game, all joinable on game_id)
From nflverse schedules + the joins above, GSE can compute -- today, free -- for every NFL game in the modern era:
- **Rest/schedule:** rest_days both teams, rest_advantage_days, is_short_week (TNF), is_off_bye, is_long_rest, B2B-equivalent stretches (NFL: short-week after MNF), primetime hangover flags (post-SNF/MNF), divisional game, revenge spot (previous meeting result), lookahead flag (next opponent strength -- computable, judgment-coded).
- **Travel (computed, not bought):** travel_miles (stadium coordinates), timezone_shift_hours, eastward/westward, altitude (Denver home), body-clock kickoff (away team's local time at kickoff).
- **Venue/weather:** roof class, surface, stadium identity; observed temp/wind/humidity (nflverse/PFR) for training; WeatherNext ensemble distributions for game day.
- **Officials:** crew identity (Football Zebras assignments forward; Savant/RotoWire tendencies backward), crew penalty rate, penalty-type indices, crew points-vs-close history.
- **Labels:** closing spread/total/ML + ATS margin (SDQL/Karmane/nflverse) -- the thing that makes every feature above *testable against the market* instead of against raw W/L.
- **NBA mirror:** rest/B2B/3-in-4/rest-diff from hoopR schedules; crew assignments + L2M (hoopR) + long ref history (BRef); altitude spots (DEN/UTA).

### Redundancy map (what NOT to double-buy)
- **SportsDatabase vs KillerSports:** near-total overlap (same SDQL grammar, similar corpora). Buy/test one first (SportsDatabase's API tiers are clearer); KillerSports' unique piece is the Subsets hypothesis generator.
- **TeamRankings / Action Primer / DRatings:** all presentation-layer -- derivable from schedules + lines GSE has. Use free; pay for none until a gap is proven.
- **RotoWire ref table / NFL Savant / Sharp Football:** three views of the same underlying computation (assignments × results). In-house recompute from nflverse + Zebras is the end state; Savant's penalty-*type* indices are the only piece that's real work to replicate.
- **Karmane table:** 100% derivative of nflverse-class data -- a harness, not a source.
- **StatMuse:** an interface, not data. Verification lane only (and mind the non-commercial term).
- **PFR weather:** redundant with nflverse for recent seasons; unique only for deep history.

### Test order (cheapest, highest-information first)
1. **Karmane diff test** (Dossier 19): one afternoon; validates GSE's own situational feature pipeline against an independent build. Highest information per hour in this report.
2. **SDQL bake-off** (Dossiers 1–2): 10 canonical spots on both free tiers; pick the primary query engine; verify 20 rows against nflverse/PFR.
3. **Ref stack join** (Dossiers 10+11+12): Zebras assignments × recomputed crew tendencies; publish nothing until recomputed numbers match RotoWire's within tolerance.
4. **NBA rest + refs** (Dossiers 23+14+15): build NBA rest table from hoopR; cross-check TeamRankings splits; test crew FTA-rate vs totals residuals.
5. **Stathead free month** (Dossier 5): settle the weather/ref filter question.
6. **DRatings convergence check** (Dossier 8) and **Agent-Reach sandbox** (Dossier 24) in parallel -- both are one-session tests.
7. **Spring:** UmpScorecards join for MLB (Dossier 16); NHL ref test (Dossiers 17–18) whenever the NHL lane gets attention.

### Doctrine check (why this shape)
Per GSE doctrine the market is one small input and situations are read *before* books. This stack honors that: features are computed from schedules/tracking/weather first; closing lines enter only as **labels** to test whether a spot was already priced -- never as the reason for a pick. Every trend surface above (SDQL Subsets, Bet Labs systems, Action trends) is a data-mining machine by design; the engine's defense is out-of-sample validation + the recomputation rule: **no number from any dossier here gets cited publicly until GSE recomputed it from primary data.**

---

## Completion-gap audit
- **Categories searched:** rest/schedule/travel ✓ · spots/trend databases ✓ · officials (NFL/NBA/MLB/NHL) ✓ · venues/weather ✓ · health/availability (via nflverse/hoopR) ✓ · news/intel velocity (thin -- see below) · academic/datasets ✓ · soccer ✓.
- **Checked at PRIMARY source (docs/pricing/pages read):** SportsDatabase (query pages + account/pricing), StatMuse (developer docs + OpenAPI), Stathead (pricing), nflverse/nflreadpy (package docs), hoopR (docs), Football Zebras, RotoWire ref article, NFL Savant, Sharp Football, Basketball-Reference register, Scouting The Refs, RefMetrics, UmpScorecards, PFR box scores, football-data.co.uk, TeamRankings pages, Action free Primer, DRatings pages, Agent-Reach (repo + trackers).
- **PARTIAL (some primary, some third-party):** KillerSports pricing (third-party review of their plans page; their SDQL manual is primary but from 2008), NBA Stuffer paid tier (price not captured), StatMuse+ price (not captured), Bet Labs/PRO price (third-party $24.99/mo), UmpScorecards API terms (existence primary, terms unread), RefMetrics export terms, Karmane dataset (schema primary via HF viewer; **provenance + license unverified**), sports-skills/NFL Data MCP (listings only).
- **LISTICLE-only / UNVERIFIED:** Covers (Dossier 7), GimmeTheDog as a standalone site (it survives as a dataset inside SportsDatabase -- the standalone-site claim is outdated), TeamRankings history depth (2007, per a scraper listing), OddsShark (not read at all -- Dossier 9 gap entry).
- **Blocked by tooling:** Firecrawl credits exhausted (remaining −2/1,000; renews Dec 22, 2026) -- no Firecrawl scrapes were run; several verifications above used search-index crawls of the primary pages instead, which is why a few pages (Covers, OddsShark) that the index didn't surface remain unverified. **What closes it:** credit renewal/top-up, then one scrape pass over Covers + OddsShark matchup pages and the KillerSports plans page.
- **Not covered / would need another pass:** (a) dedicated beat-writer directory products (none found worth dossiering -- the velocity lane is X lists + official reports, which GSE already runs); (b) college football/basketball situational sources beyond SDQL's NCAA DBs (Stathead covers some); (c) WNBA-specific ref/rest sources (SDQL + StatMuse domains exist; not dug); (d) paid institutional feeds (Sportradar/Stats Perform/Genius) -- out of scope by price class, named here so the omission is explicit; (e) NFL official injury-report PDF archive as a standalone artifact (nflverse injuries already digitizes it).
- **Negative results recorded so they aren't re-chased:** ClubElo API dead; FBref advanced data ended Jan 2026; ump.bot is placeholder-only until Opening Day 2026; GimmeTheDog standalone site superseded by SportsDatabase datasets.
