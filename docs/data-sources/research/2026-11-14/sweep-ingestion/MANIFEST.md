# Sweep ingestion — MOTIF-SWEEP-INGEST-01

Ordered by Garrett Baxley, 2026-11-14 05:07 CT: put all of the Instagram and X
sweeps done for sports into the reasoning engine. Executed and verified by
Motif (QC seat), claimed and closed on the agent bus in the bus structure.

## What is here

Trainer-ready JSONL feeds, one record per swept item, schema
`motif.sweep_feed.v1` (16 fields: schema, lane, run_date, run_slot, item_key,
author, item_type, title_or_hook, summary, repos_or_tools,
metrics_or_datasets, verdict, engine_training_value, provenance,
source_file, source_section). These are feeds for the reasoning layer.
`brain/mind.jsonl` was not written by this task (single-writer wall stands).

| Feed | Records | Dossier | Inventory |
|---|---|---|---|
| ig-for-you-feed.jsonl | 2,720 | 1,021 | 1,699 |
| x-for-you-feed.jsonl | 5,609 | 1,243 | 4,366 |
| x-analytics-feed.jsonl | 1,615 | 660 | 955 |
| **Total** | **9,944** | **2,924** | **7,020** |

## Sources covered

- Instagram For You discovery sweep: all 46 report files,
  2026-10-29 → 2026-11-13 (~/workspace/ig-for-you-sweep/reports/), plus the
  raw per-run feed inventories and the seen index (recovery pass).
- X For You discovery sweep: all 51 report files, same window
  (~/workspace/x-for-you-sweep/reports/), plus the raw inventories,
  watchlist captures, and the 5,314-line seen index (recovery passes).
- X analytics / advanced-metrics benchmark sweep: all 86 intel files
  (x-intel-*.md). The CSV tables those intel files describe already live in
  this repo under docs/research/; the feed records point at them.

## Verification (Motif, first-hand)

- Every shard line parses as JSON; every record carries the full 16-key
  schema (checked programmatically across all 10,031 shard lines).
- X analytics: distinct source_file values in the feed = 86 = the number of
  intel files on disk. Zero missing.
- Report-stated counts reconciled per file in both For You lanes (e.g. IG
  DEEPMATH-IG200 stated 112 dossiers, feed holds 112; X DEEPMATH stated
  100 + 249, feed holds 348 after one cross-file collapse).
- Headline spot-checks present in the merged feeds: GBrain
  (github.com/garrytan/gbrain), the Harness Engineering paper, the sfdata9ers
  Composite QB Rankings with printed weights, the Lamar Jackson absence item
  (as printed by its source, unverified), Craft Anything (IG lane).
- Global merge: 10,031 shard records → 9,944 feed records; 87 duplicates
  collapsed where the same X post appeared under both a slug key and a
  status-ID key (richer record kept).

## Gap audit

1. **IG 2026-11-04 AM — ~53 inventoried-only posts unrecoverable.** That
   run's raw feed-inventory.md is a header only ("list in browser handoff");
   the handoff never landed and the seen index carries no inventory section
   for the run. The posts exist nowhere on disk. The run's 20 dossiers are
   in the feed. Closing this would need the original browser session, which
   no longer exists — recorded as a source loss, not a backlog item.
2. **X-200 Round 2 (2026-11-04, 102 posts)** ingested at inventory grade
   from seen-index lines. Their full dossiers live in the X-200 working
   documents under ~/workspace/x-for-you-sweep/, not in report files.
3. **NO-ID rows are slug-keyed.** 675 X feed rows (Nov 9 onward) and 54 IG
   records have no permalink in any source (the browser exposed none);
   their identity is author + text slug.
4. **Verdicts kept as printed**, including CONTEXT-ONLY and compound
   verdicts (e.g. "TEST (EPA rank) / LEARN-ONLY (split)"). Not normalized —
   the feed preserves the sweep's own judgment tokens.
5. **Content is source material, not verified fact.** Player, stat, and
   injury claims were ingested as printed, labeled by source_file, for the
   reasoning layer to weigh. The verified Week 10 roster/injury record
   stands separately and is not modified by this feed.
6. **Ads excluded by the sweeps' own classification** (156 promoted rows in
   the X raw inventories were never sweep items).
7. **Out of scope by ownership:** the arXiv sweep and mega-sweep corpora
   are research-program lanes run by other seats; they are not duplicated
   here. This package is the three sports sweep lanes Garrett named.

Local working files: ~/workspace/sweep-ingestion/ (shards, parsers, logs).

## 2026-11-14 AM X analytics delta

Delta feed: `x-analytics-feed-2026-11-14-am-delta.jsonl`, 66 records converted
from `x-intel-2026-11-14-09.md` (the Nov 14 09:08 CT morning sweep: the ENGINE
IDEAS summary plus the full AGENTS.md section inventory behind it, staged at
`staging-2026-11-14-09/section-14.md`). The first pass filed 7 grouped records
from the ENGINE IDEAS bullets; an expansion pass then added 59 records so each
distinct inventoried item (named metrics, card sets, endpoints, different-angle
notes, and lane-level items) has its own record. All 66 records are slug-keyed:
no record uses a post status ID as its key. One inventoried item was skipped
as a duplicate: QB Supporting Cast Score (@sfdata9ers), whose slug key
`sfdata9ers-qb-supporting-cast-score` already exists in
`x-analytics-feed.jsonl`. Gaps carried from the run log:
FTNData protected (stayed unfollowed and protected); NFLResearcher dark (its
timeline still does not load); the Dhanani Packers cutup was not retrieved
(the post exists, Nov 10, out of window; its ID is the only piece still open
after five runs); PFF WAR full lists pending (leader values are on X, the
full lists stay in the linked article). Poster numbers in the delta are
claims as printed, not verified facts.

## 2026-11-14 AM X delta

Delta feed: `x-for-you-feed-2026-11-14-am-delta.jsonl`, from the X For You
discovery sweep AM run of 2026-11-14 (source report:
~/workspace/x-for-you-sweep/reports/2026-11-14-AM.md). Same 16-key schema
(`motif.sweep_feed.v1`), lane `x-for-you`, run_slot `AM`.

- Records: 116 total — 26 dossier records (20 dossiers: 9 watchlist covering
  15 posts, counting W6's seven matchup cards as one dossier over seven
  posts; 11 feed dossiers) and 90 inventory records.
- Of the inventory records, 16 are inventoried-only NEW posts with verified
  status IDs (item_key = status ID, verdict INVENTORIED as printed) and 74
  are feed rows inventoried without status IDs.
- Slug-keyed records (no status ID): 74. Their identity is author + payload
  slug, the same convention as the base feed's NO-ID rows.
- Dedupe: all 116 item_keys checked against `x-for-you-feed.jsonl`; zero
  collisions, nothing skipped.
- Verdicts kept as printed in the report and seen index, including compound
  verdicts (F1, F4, F8) and the inventory tokens INVENTORIED /
  INVENTORIED-NO-ID / TRADING-SKIP.

Gaps named in the report's own gap audit, carried with this delta:

1. **74 feed rows inventoried without status IDs** (author + payload summary
   only). The browser route does not expose IDs for unopened rows; closing
   this would need opening every row, which the 13-post deep-dive limit and
   the run's time budget do not allow. Recorded as a structural loss of the
   route, same class as prior runs.
2. **Chart-locked values left unverified:** W2's board values, W6's seven
   matchup cards, F5's team percentages, F7's individual RB placements, and
   F9's thread charts were not readable in the run's routes; no values were
   invented.
3. **Linked items recorded but not opened:** the MatchQuarters film review
   behind W5 and the Koalaty Substack edition behind W9; each dossier's
   first test is the read that closes it.
4. **Animation stack (F1) partially verified:** 3 of 18 repos verified via
   the GitHub API (remotion-dev/skills, motion-canvas, manim); the
   remaining 15 stay UNVERIFIED as a class.
5. **Watchlist transport disconnect:** the first pass died after 9 of 15
   accounts (RemoteDisconnected, not a 429); the resume pass completed the
   remaining 6 with no data loss. SumerSports returned 7 of 8 posts.
6. **Skips:** 1 trading-bot post (feed row 70, @lumixsv) flagged and not
   opened, plus 2 trading-adjacent posts (rows 83, 91) not opened and
   counted as exclusions. 13 ads excluded; 4 relevant ads were recorded in
   the report only and are not in this feed.
7. **Health/news items are not feed records:** the Sunday outs list and the
   Etienne activation plan live in the report's health list and in NO-ID
   inventory rows (Schefter, Pelissero); they were ingested as printed, not
   verified.

## 2026-11-14 PM IG delta

Delta feed: `ig-for-you-feed-2026-11-14-pm-delta.jsonl`, 42 records converted
from the Instagram For You PM run of 2026-11-14 (source report:
~/workspace/ig-for-you-sweep/reports/2026-11-14-PM.md). 20 dossier records
(PM-01 to PM-20) and 22 inventoried-only records; 2 duplicates against the
base feed and the AM delta were skipped at conversion. All 42 records use
the same 16-key schema; 0 key collisions with the base feed or the AM delta.
Running feed total: 10,211 records (9,944 base + 43 IG AM + 116 X For You AM
+ 66 X analytics AM + 42 IG PM). Gap carried from the run's own audit: the
PM-01 dossier (the five-repo video-clipping stack: WhisperX, PySceneDetect,
Auto-Editor, Remotion, FFmpeg) is missing verified license and star/commit
detail for its repos because the run's GitHub API check did not return
before filing; the fallback recorded in the report is a direct LICENSE read
per repo before any Remotion test. Poster numbers in the delta are claims
as printed, not verified facts.

## 2026-11-14 PM X delta

Delta feed: `x-for-you-feed-2026-11-14-pm-delta.jsonl`, 113 records converted
from the X For You PM run of 2026-11-14 (source report:
~/workspace/x-for-you-sweep/reports/2026-11-14-PM.md). 22 dossier records and
91 inventoried-only records (27 with verified status IDs, 59 NO-ID rows
slug-keyed, 5 TRADING-SKIP rows kept per the AM pattern). 5 duplicates
against the base feed and the AM delta were skipped at conversion, and 5
NO-ID rows were skipped because their generic keys already exist in the AM
delta. Running feed total: 10,324 records (9,944 base + 43 IG AM + 116 X For
You AM + 66 X analytics AM + 42 IG PM + 113 X For You PM). Gaps carried from
the run's own audit: 68 feed rows were inventoried without status IDs in the
run itself (59 of them are slug-keyed here); chart-locked values stay
UNVERIFIED as printed. Poster numbers in the delta are claims as printed,
not verified facts.

## 2026-11-15 AM deltas (three lanes)

IG For You AM delta: `ig-for-you-feed-2026-11-15-am-delta.jsonl`, 44 records
(20 dossier, 24 inventoried) from ~/workspace/ig-for-you-sweep/reports/
2026-11-15-AM.md; 0 duplicates skipped at conversion.

X For You AM delta: `x-for-you-feed-2026-11-15-am-delta.jsonl`, 122 records
(45 dossier, 77 inventoried) from ~/workspace/x-for-you-sweep/reports/
2026-11-15-AM.md; 1 duplicate and 3 NO-ID rows skipped at conversion. Gap
carried from the run's own audit: 72 organic feed rows were inventoried
without status IDs (the feed route's known capture loss); the slug-keyed
records here carry their payloads as printed.

X analytics AM delta: `x-analytics-feed-2026-11-15-am-delta.jsonl`, 63
records converted from x-intel-2026-11-15-09.md plus the staged section-15
inventory; 0 duplicates skipped. Note: the sweep's own push of the Nov 15
AGENTS.md section and its 44 CSVs to Beexly/Sports main was stopped by a
GitHub API rate limit (HTTP 403) on the worker's attempt; the staged files
remain in the sweep goal's hidden_files staging directory and the next run
is instructed to land them first. This delta was converted from the local
staged copies, so the engine feed does not wait on that push.

Running feed total: 10,553 records (10,324 through 2026-11-14 PM + 44 IG AM
+ 122 X For You AM + 63 X analytics AM). Poster numbers in the deltas are
claims as printed, not verified facts.

## 2026-11-15 PM delta (Instagram lane; other PM lanes pending)

IG For You PM delta: `delta-2026-11-15-ig-pm.jsonl`, 44 records
(20 dossier, 24 inventoried) from ~/workspace/ig-for-you-sweep/reports/
2026-11-15-PM.md; counts verified against the report on 2026-11-16
(~02:05 UTC) by the proactivity research run. Headline dossier:
TradingAgents (TauricResearch/TradingAgents, 122,726 stars, Apache-2.0;
the post's "MIT" label is wrong), filed TEST as a fleet
architecture / transcript-audit specimen.

Status correction carried with this delta: the inventoried Oracle Cloud
Always Free item (INV-20) is verified as an offer, but Garrett ruled
Oracle out on 2026-10-16 (his earlier account was closed after sitting
idle; "dont worry about that"). It must NOT be carried in the feed as a
live TEST or claim recommendation; its status is closed-by-Garrett's-
ruling. Everything else in the delta stands as printed.

Running feed total: 10,597 records (10,553 through 2026-11-15 AM + 44 IG
PM). X For You PM and X analytics PM deltas for 2026-11-15 had not
landed in this directory at verification time.

Landing confirmation (Motif, 2026-11-15 evening): the delta was
Motif-verified (44 records, 16-key schema exact, 0 collisions against
base plus prior deltas, no em/en dashes) and appended to
ig-for-you-feed.jsonl; the feed was pushed to this branch (commit
f897381) and the remote size read back at 1,952,453 bytes, matching the
local file byte-for-byte. The Oracle record (item_key DfwXBcUND-Q)
carries verdict CLOSED in the feed itself, with the status correction
appended to its summary, per the ruling above.

## 2026-11-15 PM delta (X For You lane; X analytics PM pending)

X For You PM delta: `delta-2026-11-15-x-pm.jsonl`, 155 records
(53 dossier posts across 20 dossiers, 38 inventoried with verified
status IDs, 64 NO-ID slug-keyed feed-inventory rows; 3 NO-ID rows
skipped on slug collisions, 20 ads and 1 trading-skip excluded) from
~/workspace/x-for-you-sweep/reports/2026-11-15-PM.md. Motif-verified:
every line parses, 16-key schema exact, 0 collisions against base plus
prior deltas, no em/en dashes, 170,478 bytes. Appended to
x-for-you-feed.jsonl (now 5,764 records, 4,159,791 bytes).

Running feed total: 10,752 records (10,597 through 2026-11-15 IG PM +
155 X For You PM). X analytics PM delta for 2026-11-15 converts when
that run completes. Poster numbers in the deltas are claims as printed,
not verified facts.

## 2026-11-16 AM deltas (IG For You + X For You lanes)

IG For You AM delta: `delta-2026-11-16-ig-am.jsonl`, 45 records
(20 dossiered posts plus inventoried items with codes; 2 duplicates
skipped against the feed, 9 slug-keyed) from
~/workspace/ig-for-you-sweep/reports/2026-11-16-AM.md. The run's own
gap audit records 9 NOCODE feed positions lost when the browser tab
failed mid-run; those items are not in the feed. Motif-verified: every
line parses, 16-key schema exact, 0 collisions against the feed, no
em/en dashes, 38,492 bytes. Appended to ig-for-you-feed.jsonl (now
2,809 records, 1,990,945 bytes).

X For You AM delta: `delta-2026-11-16-x-am.jsonl`, 151 records
(48 dossier posts with verified status IDs across 20 dossiers, plus
inventoried items; 74 NO-ID slug-keyed, 1 NO-ID row skipped on a slug
collision, 0 duplicates) from
~/workspace/x-for-you-sweep/reports/2026-11-16-AM.md. The report's gap
audit records 77 organic feed rows inventoried without status IDs (the
known feed-route loss). Motif-verified: every line parses, 16-key
schema exact, 0 collisions against the feed, no em/en dashes, 159,214
bytes. Appended to x-for-you-feed.jsonl (now 5,915 records, 4,319,005
bytes).

Running feed total: 10,948 records. Still pending: 2026-11-15 X
analytics PM delta and the 2026-11-16 analytics AM section (the Nov 16
AM analytics run returned Lane A only; lanes B and C were still
pending at filing, so no section was staged for that date yet). The
Nov 15 analytics section plus its 44 CSVs did land on Sports main
(commit 7305b78, per the analytics worker's Nov 16 report).

## 2026-11-16 PM delta (IG For You lane)

IG For You PM delta: `delta-2026-11-16-ig-pm.jsonl`, 46 records
(20 dossier + 26 inventoried, every post with a shortcode, 0 slug-keyed,
0 duplicates, 0 collisions) from
~/workspace/ig-for-you-sweep/reports/2026-11-16-PM.md. The run saw 60
feed positions (13 ads + 1 sponsored partnership excluded, 46 organic
NEW). Strongest find: Capri Desktop (mochiiwuff/capri-desktop), a
desktop companion that narrates Claude Code, Codex, and Antigravity
sessions via hooks, verdict TEST; license is Other/NOASSERTION on the
repo with secondary sources citing PolyForm Noncommercial 1.0.0.
Motif-verified: every line parses, 16-key schema exact, 0 collisions
against the feed, no em/en dashes, 41,175 bytes. Appended to
ig-for-you-feed.jsonl (now 2,855 records, 2,032,120 bytes).

Running feed total: 10,994 records. Still pending: 2026-11-15 X
analytics PM delta and the 2026-11-16 analytics AM section (Lane A
only at last check).

## 2026-11-16 PM delta (X For You lane)

X For You PM delta: `delta-2026-11-16-x-pm.jsonl`, 158 records
(60 dossier posts with verified status IDs across 20 dossiers, 30
inventoried with verified status IDs, 68 NO-ID slug-keyed; 0
duplicates, 0 collisions) from
~/workspace/x-for-you-sweep/reports/2026-11-16-PM.md. The run found
90 unique NEW with verified IDs (79 watchlist + 11 feed); 70 NO-ID
feed rows reconcile as the 68 slug records plus 2 trading-skip rows
excluded by convention, and 19 ad rows were excluded. One report
typo noted: the gap audit says 31 inventoried-only with IDs, but the
count proof and Appendix A both list 30, and 60 + 30 = the verified
90 NEW total. Strongest finds: MVP zone screen thresholds (TEST),
PattonAnalytics target concentration and XPass volatility (TEST),
the sfdata9ers bundle (TEST). Motif-verified: every line parses,
16-key schema exact, 0 collisions against the feed, no em/en dashes,
164,992 bytes. Appended to x-for-you-feed.jsonl (now 6,073 records,
4,483,997 bytes).

Running feed total: 11,152 records. Still pending: 2026-11-15 X
analytics PM delta and the 2026-11-16 analytics AM section (Lane A
only at last check).

## Delta 2026-11-17 IG AM (landed 2026-11-17)

Source: ~/workspace/ig-for-you-sweep/reports/2026-11-17-AM.md. 49 records
(21 dossier + 28 inventoried), 0 duplicates skipped, 0 slug-keyed (all 49
posts carried shortcodes), 41,772 bytes appended. One intra-report
duplicate collapsed by the converter (Rescript Df2LhDgAB7R appeared in both
the inventoried list and the spotlight dossier; kept as one dossier
record). Verdicts as printed: 40 CONTEXT-ONLY, 8 LEARN-ONLY, 1 TEST
(Rescript, wassgha/rescript, PolyForm Noncommercial 1.0.0 license trap
noted in the dossier). Run counts: 63 feed positions = 14 ads excluded +
49 organic, all NEW, 0 duplicates against the seen index. IG feed now
2,904 records. Running feed total: 11,201 records.

## Delta 2026-11-17 X AM (landed 2026-11-17)

Source: ~/workspace/x-for-you-sweep/reports/2026-11-17-AM.md. 148 records
(51 dossier posts across 20 dossiers + 28 inventoried with status IDs +
69 NO-ID slug-keyed), 0 duplicates, 6 NO-ID rows skipped on slug
collisions, 162,462 bytes appended. Reconciliation: 79 unique NEW with
IDs = 51 dossier + 28 inventoried; 76 NO-ID feed lines = 69 slug records
+ 6 collision skips + 1 trading-skip excluded; 15 ad rows excluded.
X feed now 6,221 records. Running feed total: 11,349 records.

## Delta 2026-11-16 + 2026-11-17 X analytics catch-up (landed 2026-11-17)

Source: x-intel-2026-11-17-09.md (the 48-hour catch-up run that resolved
the incomplete 2026-11-16 sweep) plus its staged section-16.md and
section-17.md, used to assign each item to its sweep day and recover
status IDs. 170 records (55 dated 2026-11-16, 115 dated 2026-11-17),
118 keyed by X status ID, 52 slug-keyed, 0 duplicates, 0 collisions,
168,647 bytes appended to x-analytics-feed.jsonl (now 1,785 records).
Two items excluded under the zero sportsbook rule (a Kalshi season-odds
table and a matchup card whose printed header is betting lines; the
same matchup's stat-only recap cards were included). Verdict
INVENTORIED throughout, per the neutral inventory standard. Running
feed total: 11,519 records.

Path note (found 2026-11-17, no data lost): the base x-analytics feed
lives at the pre-rebucket path docs/research/2026-11-14/sweep-ingestion/
x-analytics-feed.jsonl (1,161,563 bytes before this append, byte match
with the local base), while the IG and X feeds and this MANIFEST live
under docs/data-sources/research/2026-11-14/sweep-ingestion/. The
2026-11-14 and 2026-11-15 analytics deltas remain standalone files in
the new-path directory; their records are part of the corpus totals.

## Delta 2026-11-17 X For You PM (landed 2026-11-17)

Source: ~/workspace/x-for-you-sweep/reports/2026-11-17-PM.md. Sweep:
100 feed rows (80 organic, 20 ads, 2 trading-skip) plus 118 watchlist
pulls; 85 unique NEW with verified IDs (76 watchlist + 9 feed); 20
dossiers covering 34 posts; seen index 6,327 to 6,488. Delta: 152
records (34 dossier + 49 inventoried with IDs + 69 NO-ID slug-keyed),
0 duplicates, 0 collisions, 0 slug-collision skips, 140,468 bytes
appended to x-for-you-feed.jsonl (now 6,373 records). Four items
excluded under the zero sportsbook rule (two inventoried picks posts
carrying odds/stakes, a picks promo, and a devig results post).
Reconciliation: 85 NEW with IDs = 34 dossier + 51 inventoried, minus
2 excluded = 83 landed with IDs; 73 NO-ID feed lines minus 2 excluded
= 69 slug records (2 trading-skip ad rows were never candidates).
Strongest finds: PattonAnalytics Substack game-script QB efficiency
piece (TEST); WalrusQuant/sports-leader-mcp, MIT verified, 43 tools,
30 leagues (TEST). Running feed total: 11,671 records.

## Delta 2026-11-17 IG For You PM (landed 2026-11-18)

Source: ~/workspace/ig-for-you-sweep/reports/2026-11-17-PM.md. Sweep:
63 feed positions = 13 ads + 3 paid partnerships (both excluded) +
47 organic, all 47 NEW with shortcodes, 0 duplicates, 0 NOCODE loss;
20 dossiers + 27 inventoried-only. Delta: 47 records (20 dossier +
27 inventoried), 0 duplicates, 0 collisions, 0 slug-keyed, 41,281
bytes appended to ig-for-you-feed.jsonl (now 2,951 records). The
run's three substance-carrying ads (Aikido Security free plan,
Runway inside ChatGPT, Gemini 4 inside Antigravity) were dossiered
in the report but stay out of the feed per the ads exclusion; the
organic feed's tool/repo yield was zero for the second straight run,
a pattern the report's synthesis names. Media gaps carried from the
report: post-page video black on 24 of 47 posts; carousel slides
unread at positions 44, 47, 51. Running feed total: 11,718 records.

## Delta 2026-11-18 IG For You AM (landed 2026-11-18)

Source: ~/workspace/ig-for-you-sweep/reports/2026-11-18-AM.md. Sweep:
60 feed positions = 13 ads + 1 partnership (excluded) + 46 organic;
45 NEW organic, 1 duplicate skipped; 20 dossiers + 25 inventoried-
only, all with shortcodes, no NOCODE loss. Delta: 45 records
(20 dossier + 25 inventoried), 0 duplicates, 0 collisions,
0 slug-keyed, 48,050 bytes appended to ig-for-you-feed.jsonl (now
2,996 records). Strongest finds: AG-UI protocol (TEST), Java4Shell
CVE-2026-114938 patch check (TEST), Higgsfield Short Drama Studio
inside Claude (TEST). Running feed total: 11,763 records.

## Delta 2026-11-18 X analytics AM (landed 2026-11-18)

Source: x-intel-2026-11-18-09.md (run log: run-log-2026-11-18-09.md).
The sweep itself pushed Sports main commit c06a813 (AGENTS.md
2026-11-18 section + 85 CSVs in docs/research/2026-11-18/full-
tables/); final watermark 2123070718476750961. Delta: 164 records
(154 ID-keyed + 10 slug-keyed), 16 duplicates skipped (all cross-
lane, already in the X For You feed), 3 slug-collision skips
(@FTNData, @NFLResearcher, @NerdingonNFL account-state slugs,
unchanged from 2026-11-17), 4 sportsbook items excluded, 161,233
bytes appended to x-analytics-feed.jsonl (now 1,949 records). New
inventory of note: QB Turnover Rate with printed definition
(sfdata9ers), PROE and ARBY (MagicSportsGuy / StatRankings),
QB Aggressiveness and CPOE tables (GridironInfo_), efficiency by
expected pass rate (PattonAnalytics), Dynatyze WAR, PFF Accuracy
Tracker, plus endpoints for nflmcp, csv_enjoyer, PigskinLab,
SH8Model, sharpshotcalc. Running feed total: 11,927 records.
Path note stands: this feed lives at the pre-rebucket path below.

## Delta 2026-11-18 IG For You PM (landed 2026-11-18)

Source: ~/workspace/ig-for-you-sweep/reports/2026-11-18-PM.md.
Sweep shortfall, recorded in the report's gap audit: 63 feed
positions inventoried; 19 coded NEW posts dossiered (4 feed-
verified + 1 reload-only + 14 by-catch); 44 positions inventoried-
only with NO shortcode - the feed view did not expose shortcodes
and the recovery pass came too late for high-volume accounts.
Those 44 are a named source loss, not backlog (same failure mode
as the 2026-11-16 AM run's 9 NOCODE positions). Delta: 19 records,
all dossier-grade and shortcode-keyed, 0 duplicates, 0 collisions,
30,866 bytes appended to ig-for-you-feed.jsonl (now 3,015
records). Strongest finds: Gemini 4 Neon reel (Df5nhTRRFbK),
EvolvingInfra, Agent Substrate runtime, RustingStrata engine,
QR Snip extension. Running feed total: 11,946 records.

## Delta 2026-11-18 X For You AM (landed 2026-11-18)

Source: ~/workspace/x-for-you-sweep/reports/2026-11-18-AM.md.
Delta: 137 records (31 dossier + 31 inventoried with IDs + 75
NO-ID slug-keyed), 4 duplicates skipped, 1 slug-collision skip,
4 sportsbook/trading items excluded, 130,560 bytes appended to
x-for-you-feed.jsonl (now 6,510 records). Running feed total:
12,083 records.

## Delta 2026-11-18 X For You PM (landed 2026-11-18)

Source: ~/workspace/x-for-you-sweep/reports/2026-11-18-PM.md.
Sweep: feed route 80 organic + 20 ads inventoried, 2 trading-bot
rows excluded; watchlist 15 accounts (79 NEW + 38 SEEN); deduped
to 87 unique NEW with verified IDs; 71 feed rows inventoried
without status IDs (named loss). Delta: 156 records (39 dossier +
48 inventoried with IDs + 69 NO-ID slug-keyed), 0 duplicates,
0 slug-collision skips, 2 sportsbook/trading items excluded,
162,871 bytes appended to x-for-you-feed.jsonl (now 6,666
records). Key finds: W1 Timo Riske / SumerSports frame-level
threat study; F2 repo set with corrected stars and licenses
(Screenpipe not OSI, Chatterbox retired); F8 CS329Z lectures
verified; the W5/W7/W8/W9 pressure stack. Running feed total:
12,239 records. All 2026-11-18 runs are now ingested (IG AM,
analytics AM, IG PM, X AM, X PM).

## Delta 2026-11-19 IG For You AM (landed 2026-11-19)

Source: ~/workspace/ig-for-you-sweep/reports/2026-11-19-AM.md.
Sweep: 57 feed positions (12 ads excluded, 45 organic, all 45
coded, 0 NOCODE); 44 NEW after dedupe (1 duplicate skipped:
@samanthashlleyyy Df5xpgLoJO_, already seen 2026-11-18 PM).
Delta file delta-2026-11-19-ig-am.jsonl: 44 records (20 dossier +
24 inventoried-only), all shortcode-keyed, 0 slug-keyed, 0
collisions against base feeds and all prior deltas, 36,680 bytes.
Strongest find: dots.ocr (rednote-hilab/dots.ocr, MIT, 1.7B
open-source document parser with LaTeX formula extraction,
primary source verified, TEST) for the book-scanning, MarkItDown,
and Firecrawl v2 lanes. Also: Muse Try On launch announcement
(@alexandr, Meta, LEARN-ONLY, maps to the style_tryon lane) and
jiangshan-map interactive China atlas (DeanChensj/jiangshan-map,
GPL-3.0, design-pattern reference). Running corpus total: 12,283
records.

## Delta 2026-11-19 X For You AM (landed 2026-11-19)

Source: ~/workspace/x-for-you-sweep/reports/2026-11-19-AM.md.
Sweep: 60 unique NEW posts with verified IDs (52 watchlist +
9 feed - 1 overlap); 20 dossiers covering 25 posts; 35
inventoried-only with IDs; 119 NO-ID feed rows in the seen index
(43 pass 1 + 76 pass 2); 1 trading-bot post skipped; 1 health
item recorded. Delta file delta-2026-11-19-x-am.jsonl: 178
records (25 dossier + 35 inventoried with IDs + 118 NO-ID
slug-keyed), 0 duplicates, 0 slug-collision skips, 1 sportsbook
item excluded, 173,484 bytes. Key finds: F7 defense influence
on time to throw (Jaguars -0.17s), W4 Flores Paradox scheme,
W13 Watt sack-pressure persistence, F2 interior defensive line
production grading, F4 linebacker contact rate vs alignment.
Running corpus total: 12,461 records.

## Delta 2026-11-19 IG For You PM (landed 2026-11-19)

Source: ~/workspace/ig-for-you-sweep/reports/2026-11-19-PM.md.
Sweep: 60 feed positions (11 ads excluded, 49 organic); 48 NEW
after dedupe (1 duplicate skipped at collection); 0 NOCODE.
Delta file delta-2026-11-19-ig-pm.jsonl: 48 records (20 dossier +
28 inventoried-only), all shortcode-keyed, 0 duplicates,
0 collisions, 41,646 bytes. Strongest items: Higgsfield Black
Friday pricing post (UNVERIFIED claim; deadline unsettled between
Nov 20 countdown and Nov 30 per trackers), Anthropic IPO debut
(verified via WSJ/AP/Reuters wires), JPMorgan vendor cyberattack
(verified via bank statement and coverage). Running corpus total:
12,509 records. All 2026-11-19 runs ingested so far: IG AM,
X AM, IG PM. The 2026-11-19 X analytics AM run is incomplete
(Lane B browser result not received; staging holds Lane A and
Lane C raw files only, nothing published) and remains pending.

## Delta 2026-11-19 X For You PM (landed 2026-11-19)

Source: ~/workspace/x-for-you-sweep/reports/2026-11-19-PM.md.
Sweep: 77 unique NEW with verified IDs (70 watchlist + 9 feed,
2 overlap removed); 20 dossiers covering 39 posts; 38
inventoried-only with IDs; 72 feed rows inventoried without
status IDs (named loss in the report gap audit).
Delta file delta-2026-11-19-x-pm.jsonl: 148 records (39 dossier
+ 109 inventoried; 77 ID-keyed + 71 slug-keyed), 1 duplicate
skipped, 0 collisions, 164,605 bytes. Strongest items:
@sfdata9ers defensive EPA/play by quarter table, QB EPA pre/post
INT extremes, @SumerSports live NFL charting free-first-game,
@StatsHubCom MCP server (soccer-only). Running corpus total:
12,657 records. All 2026-11-19 runs are now ingested except the
X analytics AM run, which is incomplete (Lane B browser result
not received; Lane A and Lane C staging saved, nothing
published) and remains pending.

## Delta 2026-11-20 IG For You AM (landed 2026-11-20)

Source: ~/workspace/ig-for-you-sweep/reports/2026-11-20-AM.md.
Sweep: 63 positions (50 organic + 13 ads excluded); 48 NEW
organic (2 duplicates skipped at collection); 0 NOCODE.
Delta file delta-2026-11-20-ig-am.jsonl: 48 records (20 dossier
+ 28 inventoried-only), all shortcode-keyed, 0 duplicates,
0 collisions, 46,682 bytes. Strongest items: Marimba
(charcot.ai) open-source typed-decision speech model (arXiv
2611.18330, Apache-2.0; post misstates the backbone, paper uses
Qwen3-ASR 0.6B), banks vs AI-agent liability terms shift
(verified via TechCrunch; Family Shield relevance). Running
corpus total: 12,705 records.

## Delta 2026-11-20 X analytics AM (landed 2026-11-20)

Source: ~/workspace/goals/gse-advanced-metrics-benchmark-sweep/
hidden_files/staging-2026-11-20-09/section-20.md (the 2026-11-20
AGENTS.md inventory section; the run covered a 48-hour window,
2026-11-19 09:08 to 2026-11-20 09:08 CT, Sports commit 07d1d44,
watermark 2123070718476750961 to 2123793594863734876).
Delta file delta-2026-11-20-x-analytics-am.jsonl: 160 records
(18 dossier + 142 inventoried; 14 ID-keyed + 146 slug-keyed),
18 duplicates skipped, 0 collisions, 138,543 bytes. Material
items: Ihartitz Mismatch Manifesto (TruMedia), sfdata tables
(10+ yard rush, points off turnovers, batted passes, defensive
EPA by quarter), SumerSports Stroud pressure EPA card,
benbbaldwin 2nd-and-10 run rates. Running corpus total: 12,865
records. The 2026-11-19 analytics delta (same catch-up run,
section-19.md) is being converted and lands separately.

## Delta 2026-11-20 X For You AM (landed 2026-11-20)

Source: ~/workspace/x-for-you-sweep/reports/2026-11-20-AM.md.
Sweep: 60 unique NEW with verified IDs (51 watchlist + 9 feed);
29 posts fully dissected in 11 dossiers; 100 feed rows
inventoried, 73 without status IDs (browser limitation, named
in the report gap audit).
Delta file delta-2026-11-20-x-am.jsonl: 121 records (28 dossier
+ 93 inventoried; 54 ID-keyed + 67 slug-keyed), 13 duplicates
skipped, 0 collisions, 129,664 bytes. Running corpus total:
12,986 records.

## Delta 2026-11-19 X analytics AM (landed 2026-11-20)

Source: ~/workspace/goals/gse-advanced-metrics-benchmark-sweep/
hidden_files/staging-2026-11-20-09/section-19.md (the 2026-11-19
AGENTS.md inventory section). The original 2026-11-19 AM run was
incomplete (Lane B never arrived); the 2026-11-20 catch-up run
completed the 48-hour window and published both days (Sports
commit 07d1d44), which unblocked this delta.
Delta file delta-2026-11-19-x-analytics-am.jsonl: 160 records
(63 dossier + 97 inventoried; 115 ID-keyed + 45 slug-keyed),
31 duplicates skipped, 0 collisions, 164,764 bytes. Material
items: RyanPaganetti Morgan Moses stance tell, benbbaldwin
Adjusted EPA plus PFF Grade Blend (36-QB table), Patton and
StatRankings Play Caller Tendencies, RoundtableSN 32-team
defensive tables, tejfbanalytics Mahomes deep-throw CPOE by
receiver. Running corpus total: 13,146 records.

## Delta 2026-11-20 IG PM (landed 2026-11-20)

Source: ~/workspace/ig-for-you-sweep/reports/2026-11-20-PM.md.
66 feed positions (52 organic + 14 ads); 52/52 organic NEW,
0 duplicates skipped, 32 inventoried-only items all saved with
codes (no inventory loss). Delta file
delta-2026-11-20-ig-pm.jsonl: 52 records (20 dossier + 32
inventoried; all 52 shortcode-keyed, 0 slug-keyed), 0 collisions,
45,304 bytes after lane/source_file normalization to the
corpus convention (lane ig-for-you, source_file basename).
Verdicts: CONTEXT-ONLY 42, LEARN-ONLY 9, WATCH 1.
Material items: Tufazip v2 compression benchmark (enwik9,
0.843 bits/byte, rank 13), NASDAQ -5.28 percent session verified
across outlets, Higgsfield Black Friday discount verified to
Nov 30 (bundle claim unverified), fal.ai ad (1,500+ models plus
MCP server, no free tier). Running corpus total: 13,198 records.

## Delta 2026-11-20 X PM (landed 2026-11-20)

Source: ~/workspace/x-for-you-sweep/reports/2026-11-20-PM.md.
60 unique NEW posts with status IDs (51 watchlist + 9 feed),
20 dossiers covering 37 posts. Delta file
delta-2026-11-20-x-pm.jsonl: 120 records (37 dossier + 83
inventoried; 59 ID-keyed + 61 slug-keyed NO-ID feed rows),
1 duplicate skipped, 8 further items skipped with reasons in
the report (4 text-matches to dossiered watchlist posts,
2 SEEN in AM, 1 quoted-original counted once, 2 sportsbook
exclusions plus 1 sportsbook promo among inventoried),
126,297 bytes. Verdicts: TEST 8, ADOPT 1, LEARN-ONLY 26,
WATCH 1, CONTEXT-ONLY 1, INVENTORIED 83. Material items:
RoundtableSN personnel-adjusted defensive EPA table,
abhigyanbuilds 7-repo AI curriculum, sfdata9ers and
RoundtableSN EPA tables. Running corpus total: 13,318 records.

## Delta 2026-11-21 X Analytics AM (landed 2026-11-21)

Source: AGENTS.md section 21 (staging section-21.md in the
gse-advanced-metrics-benchmark-sweep goal), from the Nov 21 AM
run: about 215 posts after watermark 2123793594863734876
through 9:08 AM CT Nov 21, across 21 accounts; new watermark
2124155913757978954. Delta file
delta-2026-11-21-x-analytics-am.jsonl: 70 records (6 dossier +
64 inventoried; 20 ID-keyed + 50 slug-keyed), all verdicts
INVENTORIED (analytics lane is neutral inventory), 60,468
bytes. Duplicates skipped: 9, all already recorded in the
x-for-you lane Nov 20 deltas. Skipped with reasons: GridironInfo_
sacks and interceptions odds, FantasyPtsData favorites and
Allen line notes, PFF betting links (the rest of the PFF bullet
converted as a coverage record), one out-of-window matchup
card. Section split: genuinely new 8, different-angle 13,
keyword searches 6, per-account inventory 43. Material items:
hawkblogger Badass Rating (formula printed), SumerSight From
Pressure to Sack family, sfdata9ers ball placement set,
Dynatyze Playoff SOS Weeks 15-17 by position with public
endpoint, RoundtableSN turnover-worthy throw rate. Running
corpus total: 13,388 records.

## Delta 2026-11-21 X AM (landed 2026-11-21)

Source: ~/workspace/x-for-you-sweep/reports/2026-11-21-AM.md.
100 feed rows collected (81 organic + 19 ads, 0 trading-bot
skips) plus 117 watchlist posts (25 NEW, 92 SEEN); 35 unique
NEW posts with status IDs; seen index 7,429 to 7,538. Delta
file delta-2026-11-21-x-am.jsonl: 41 records (28 dossier-post
records covering all 20 dossiers + 13 inventoried; 36 ID-keyed
+ 5 slug-keyed), 0 duplicates, 70,638 bytes. Verdicts:
TEST 9, WATCH 10, LEARN-ONLY 8, CONTEXT-ONLY 1, INVENTORIED 13.
Skipped with reasons: 67 NO-ID feed lines (raw inventory only),
1 ad, 1 sportsbook tool note, 3 unsourced sightings/mentions.
Material items: nflfastR pace shift dataset, TARGET TRENDS
AFC rebuild, ball placement chart, WR open/covered EPA,
contested catch rates, Texans OL pass-block breakdown.
Running corpus total: 13,429 records.

## Delta 2026-11-21 IG AM (landed 2026-11-21)

Source: ~/workspace/ig-for-you-sweep/reports/2026-11-21-AM.md.
Standalone delta file (never appended to the base feed):
delta-2026-11-21-ig-am.jsonl: 50 records (20 dossier +
30 inventoried; all 50 ID-keyed by shortcode), 2 duplicates
skipped, 44,708 bytes. Verdicts as printed (base forms):
TEST 2, CONTEXT-ONLY 44 (incl. qualified variants),
LEARN-ONLY 4 (all verified variants).
Skipped with reasons: 13 ads (report ADS WITH SUBSTANCE
section), 2 duplicates already in corpus
(delta-2026-11-20-ig-pm.jsonl), 0 sportsbook items present.
Reconciliation: 50 records + 2 duplicates + 13 ads = 65,
matching the report headline count (65 feed positions).
Material items: Linger local personal AI agent (PolyStrata
MoE engine), NVIDIA SkillEvaluator (fleet skill gate).
Running corpus total: 13,479 records.

## Delta 2026-11-21 IG PM (landed 2026-11-21)

Source: ~/workspace/ig-for-you-sweep/reports/2026-11-21-PM.md.
Standalone delta file (never appended to the base feed):
delta-2026-11-21-ig-pm.jsonl: 56 records (20 dossier +
36 inventoried; all 56 ID-keyed by shortcode), 1 duplicate
skipped, 45,075 bytes. Verdicts as printed (base forms):
TEST 1, LEARN-ONLY 6, CONTEXT-ONLY 49 (incl. qualified
variants).
Skipped with reasons: 14 ads + 1 paid partnership (report
ADS AND PAID PARTNERSHIP section), 1 duplicate already in
corpus (ScareScore, also AM selected 16), 0 sportsbook
promotions (one DraftKings joke-reel sighting kept as
CONTEXT-ONLY per the report classification; no odds or
offer content, DraftKings lane remains closed).
Reconciliation: 56 records + 1 duplicate = 57 organic,
matching the report count proof (72 feed positions =
14 ads + 1 paid partnership + 57 organic).
Material items: OpenMotion agent video studio (Motion.md
format; Content OS non-footage lane only, standing footage
rule untouched), GrapheneOS verified Pixel-only
(Family Shield).
Running corpus total: 13,535 records.
## 2026-11-21 X For You PM delta

File: delta-2026-11-21-x-pm.jsonl (64,391 bytes, 48 records)
Source report: 2026-11-21-PM.md (X For You discovery sweep,
evening run). 26 dossier-post records covering the report's
20 dossiers (F1-F11 one post each, W1-W6 one each, W7 three
posts, W8 two posts, W9 four posts) plus 22 inventoried.
All 48 records ID-keyed (every NEW item carried a verified
status ID), 0 slug-keyed. Verdicts: TEST 8, WATCH 6,
LEARN-ONLY 10, ADOPT 1, CONTEXT-ONLY 1, INVENTORIED 22.
0 duplicates among the 48 NEW candidates against 15,221
existing records scanned (41 dedupe source files); the
report's one SEEN feed post (@The_Coach_A "Flores Paradox")
confirmed already in corpus by item_key. 88 NO-ID feed lines
skipped as raw inventory only (prior X delta handling),
3 TRADING-SKIP feed rows skipped per the report's own
hard-exclusion class, 0 ads (no Promoted row in the feed),
0 sportsbook promotions (StatsHub bookmaker-coverage posts
recorded as sightings with nothing claimed, per AM delta
precedent). Motif spot-verified the delta against the final
report file: 49 unique status IDs in the report = 48 delta
keys + the 1 SEEN re-open.
Running corpus total: 13,583 records.
## 2026-11-22 X analytics AM delta

File: delta-2026-11-22-x-analytics-am.jsonl (38,136 bytes, 44 records)
Source: section-22.md (GSE advanced-metrics benchmark sweep,
morning run 2026-11-22; section landed on Sports main at
1e5e17e with 8 full-table CSVs in docs/research/2026-11-22/
full-tables/). All 44 records verdict INVENTORIED.
Breakdown: 4 genuinely new (Ball Placement when Pressured,
WR Avg Separation Leaders, WR Avg Separation by Team,
EPA/Play Allowed to Opposing QBs by Week PARTIAL),
13 different-angle notes, 5 data-endpoint records,
18 per-account coverage, 4 home-feed/term-search records.
4 ID-keyed, 40 slug-keyed. 8 section items skipped as
duplicates already in corpus via the x-for-you lane
(Off-Target Throw Rate, Total QB EPA when Pressured,
QB efficiency when blitzed, CFB pressure-free streaks,
Matchup Cards, QB vs OL sack responsibility, Open Route
Rate) plus 2 intra-section duplicates. Ball Placement
when Pressured kept as a distinct-status-ID record with
full 29-row values; its relationship to the values-unread
x-for-you record is stated in its summary. Motif
spot-verified: 44 lines, 16 keys in canonical order,
0 em/en dashes, headline items present.
Running corpus total: 13,627 records.
## 2026-11-22 IG For You AM delta

File: delta-2026-11-22-ig-am.jsonl (51,999 bytes, 54 records)
Source report: 2026-11-22-AM.md (Instagram For You
discovery sweep, morning run). All 54 NEW organic posts:
20 dossiers + 34 inventoried-only (34/34 with codes).
All 54 shortcode-keyed, 0 media-ID-keyed, 0 slug-keyed.
0 duplicates against the full corpus. Verdicts:
TEST (bundle) 1 (dossier 01, 10-repo @gittrend.io
carousel), TEST 1 (prism-download-manager), LEARN-ONLY 2,
CONTEXT-ONLY 50. 13 ads excluded by rule. Strongest:
obra/superpowers, pingdotgg/t3code, morluto/rea,
FortoGraphy/prism-download-manager. Provenance catches
in the report: ARTEX translation (upstream Autumn-27),
Prism name collision with the Yigder/Prism YT Music
client. Motif spot-verified: 54 lines, 16 keys in
canonical order, 0 em/en dashes, headline items present.
Running corpus total: 13,681 records.
## 2026-11-22 X For You AM delta

File: delta-2026-11-22-x-am.jsonl (50,369 bytes, 38 records)
Source report: 2026-11-22-AM.md (X For You discovery sweep,
morning run). 23 dossier records (20 dossiers; F1, F4, W2,
W6 cover 2 posts each, one record per post) plus 15
inventoried-only. All 38 records ID-keyed, 0 slug-keyed,
0 duplicates against 13,646 existing keys scanned.
Verdicts: TEST 9, LEARN-ONLY 6, CONTEXT-ONLY 8,
INVENTORIED 15. 87 NO-ID feed lines skipped as raw
inventory only (report + seen index hold them); the
report's gap audit names that class as a loss. Health
list (McConkey cleared, Carter questionable, Pierce
shut down, Adams Week 14, Nacua out unverified) lives
in the report; its posted items are covered once in
this delta. W4 (GridironInfo MIN@SF matchup card RT)
kept as a distinct-status-ID record with its
relationship to the 2026-11-21 PM original stated in
the record, per the Ball Placement precedent. Primary
source verified in the run: MatchQuarters Bowles
article. Catch-up targets unrecovered, third straight
run; sfdata9ers archive deep-pass owed. Motif
spot-verified: 38 lines, 16 keys in canonical order,
0 em/en dashes, headline items present.
Running corpus total: 13,719 records.
## 2026-11-22 Instagram For You PM delta

File: delta-2026-11-22-ig-pm.jsonl (38,078 bytes, 46 records)
Source report: 2026-11-22-PM.md (Instagram For You discovery
sweep, evening run). 63 feed positions (50 organic + 13 ads),
46 NEW, 4 duplicates skipped by the sweep itself, 20 posts
fully dossiered, 26 inventoried-only, all with shortcodes
(no loss). All 46 records ID-keyed (shortcode), 0 slug-keyed,
0 duplicates against 15,404 existing keys scanned across all
lanes. Selected 02 (5-repo carousel: GoogleChrome
modern-web-guidance-src, alibaba/open-code-review,
backnotprop/plannotator, google-labs-code/stitch-skills,
mvanhorn/last30days-skill) written as ONE bundle record with
verdict TEST (bundle), per the 2026-11-22 AM carousel
precedent; all five repos carried in full with verified
GitHub API figures. Inventoried-only items carry
CONTEXT-ONLY per the landed convention. One inventory line's
Kalshi market-odds mention omitted under the
zero-sportsbook-content rule; the substance is retained.
Motif spot-verified: 46 lines, 16 keys in canonical order,
0 em/en dashes, headline items present.
Running corpus total: 13,765 records.
## 2026-11-22 X For You PM delta

File: delta-2026-11-22-x-pm.jsonl (106,542 bytes, 75 records)
Source report: 2026-11-22-PM.md (X For You discovery sweep,
evening run). Feed 103 rows (102 distinct, 0 promoted, 2
trading-bot skips); watchlist 117 returned (64 NEW + 53 SEEN,
all 15 accounts, no rate limit). 30 dossier records (20
dossiers, one record per post; F9's follow-up post carries no
status ID and is covered inside F9's record) plus 45
inventoried-only. All 75 records ID-keyed, 0 slug-keyed,
0 duplicates. Verdicts: TEST 12, LEARN-ONLY 15, WATCH 1,
CONTEXT-ONLY 2, INVENTORIED 45. Skipped: 96 NO-ID feed rows
(raw inventory only; the report's gap audit names the class
as a loss), 1 watchlist odds-celebration post excluded under
the zero-sportsbook-content rule, 1 health item (Justin
Herbert concussion protocol, Schefter post-inventory
sighting, no status ID) held in the report only. F1 carries
the provenance correction: the claimed anthropics/mcp-adapter
repo is HTTP 404; the real source is Anthropic's Nov 4, 2025
code-execution post. Count note: the report's gap audit says
47 inventoried-only watchlist items and its run notes say 48;
the authoritative ID list (64 NEW watchlist IDs, 18 in
dossiers) yields 46 candidates, 45 written after the
sportsbook exclusion. Catch-up targets unrecovered, fourth
straight run. Motif spot-verified: 75 lines, 16 keys in
canonical order, 0 em/en dashes, headline items present.
Running corpus total: 13,840 records.
## 2026-11-23 X analytics AM delta

File: delta-2026-11-23-x-analytics-am.jsonl (35,528 bytes, 29 records)
Source: section-23.md (GSE advanced-metrics benchmark sweep,
morning run); section landed on Sports main at 9f84102 with
18 CSVs in docs/research/2026-11-23/full-tables/. 14 ID-keyed,
15 slug-keyed, all verdicts INVENTORIED. 1 duplicate skipped:
2124615172107190443 (@sfdata9ers Early-Window QB EPA/Play,
Dak Prescott 0.66) already held as a dossier record in the
2026-11-22 X PM delta. 16 records from "Genuinely new"
(full QB EPA/Play table Weeks 1-11, GridironInfo_ recaps,
SumerStar cards, Statyx postgame card), 11 new-cut records
(QB-vs-blitz kernel set, pressure-control kernel, TTT YoY
delta, Downs TPRR / Mahomes aDOT split), 1 endpoint record
(jsonify.com weekly 2026 NFL dataset), 1 per-account metric
(Tai Felton target share). Market boxes on the CIN vs WAS
matchup card omitted under the zero-sportsbook-content rule;
the 14 stat rows and CSV reference are carried in full.
Motif spot-verified: 29 lines, 16 keys in canonical order,
0 em/en dashes, headline items present.
Running corpus total: 13,869 records.
## 2026-11-23 Instagram For You AM delta

File: delta-2026-11-23-ig-am.jsonl (74,272 bytes, 107 records)
Source report: 2026-11-23-AM.md (Instagram For You discovery
sweep, morning run). 139 feed positions (108 organic, 31 ads),
107 NEW organic, 1 duplicate skipped by the sweep itself, 20
posts fully dossiered, 87 inventoried-only, all with
shortcodes (zero inventory loss). All 107 records ID-keyed,
0 slug-keyed, 0 duplicates against 13,834 existing keys
scanned. Standout: Linger (simplexai-labs/linger) dossier
carries verified GitHub API figures (4,126 stars vs the post's
stale 3.8k), the modified-Apache license trap, and PolyStrata
as upstream sibling in provenance. Five-post NVIDIA/Jensen
Huang claim cluster quarantined as UNVERIFIED (verdicts carry
the parenthetical forms as printed). Inventoried-only items
carry CONTEXT-ONLY per the landed convention. Motif
spot-verified: 107 lines, 16 keys in canonical order,
0 em/en dashes, headline items present.
Running corpus total: 13,976 records.
## 2026-11-23 X For You AM delta

File: delta-2026-11-23-x-am.jsonl (69,140 bytes, 58 records)
Source report: 2026-11-23-AM.md (X For You discovery sweep,
morning run). Feed 101 rows (14 opened, 0 ads, 2 trading-bot
skips); watchlist 119 returned (55 NEW + 64 SEEN, all 15
accounts). 29 dossier records (20 dossiers, one record per
post, multi-post dossiers split) plus 29 inventoried-only.
All 58 records ID-keyed, 0 slug-keyed. 9 duplicates skipped,
all already held in today's x-analytics AM delta (the
analytics lane captured them first): the W1 Purdy extremum
main post, W4 Carter/Coleman/Dak, and 5 GridironInfo_
inventoried posts. Verdicts: TEST 7, LEARN-ONLY 20,
CONTEXT-ONLY 2, INVENTORIED 29. Skipped: 87 NO-ID feed rows
(raw inventory only; named as a loss in the report's gap
audit), 2 trading-bot posts (hard exclusion), 1 health item
(Colton McKivitz leg injury; its corroborating sfdata9ers RT
is in the delta as an inventoried record with the health
relationship stated). One transcription conflict flagged
inside its record rather than propagated: W3 NYJ @ LAC, the
post's own figures (NYJ 78% / LAC 22%) agree with the dossier
header while the report body reverses the split. Provenance
correction carried: MeMo (arXiv 2605.15156) is NUS-led, not
the poster's claimed MIT paper. Motif spot-verified: 58
lines, 16 keys in canonical order, 0 em/en dashes, headline
items present.
Running corpus total: 14,034 records.
## 2026-11-23 Instagram For You PM delta

File: delta-2026-11-23-ig-pm.jsonl (39,173 bytes, 45 records)
Source report: 2026-11-23-PM.md (Instagram For You discovery
sweep, evening run). 60 feed positions (48 organic + 12 ads),
20 posts fully dossiered, 2 duplicates excluded by the sweep
itself. All 45 records ID-keyed (shortcode), 0 slug-keyed,
0 duplicates against 13,999 existing keys scanned. COUNT
DISCREPANCY IN THE SOURCE REPORT: its header claims 26
inventoried-only items (26 + 20 + 2 = 48), but the
INVENTORIED-ONLY section lists only 25 lines; one claimed
inventoried item has no line or shortcode anywhere in the
report, so no record could be written for it. All 25 listed
items were converted. Top find: OpenAI OpenWorks program
(Houston pilot, no deadline), verdict TEST (owner tap to
apply) as printed. Huang reinstatement cluster carries
wire-level VERIFIED verdicts as printed. The 2 relevant ads
(GoHighLevel Black Friday, ends Nov 29; Base44 free plan)
hold no records per contract. Motif spot-verified: 45 lines,
16 keys in canonical order, 0 em/en dashes, headline items
present.
Running corpus total: 14,079 records.
## 2026-11-23 X For You PM delta

File: delta-2026-11-23-x-pm.jsonl (89,450 bytes, 66 records)
Source report: 2026-11-23-PM.md (X For You discovery sweep,
evening run). Feed 103 rows (0 promoted, 0 trading-bot
skips), watchlist 114 returned (57 NEW + 57 SEEN). 27
dossiered posts across 20 dossiers (verdicts as printed:
TEST 15, LEARN-ONLY 11, WATCH 1) plus 39 inventoried-only
watchlist records, all 66 ID-keyed, 0 slug-keyed, 0
duplicates against 14,044 existing keys scanned. No count
discrepancy: seen-append lists exactly 27 dossiered posts
and 39 INVENTORIED lines. Named loss: 99 feed rows captured
with author and text only, no status IDs (browser feed view
does not expose IDs without opening each post); text
preserved in the run feed-inventory.md. 2 health news items
(Parsons cleared; Aiyuk release) carry no IDs and were not
converted. Strongest: FTN Stats iQ free through the season
(primary source checked live), Evans EPA/target extremum
cross-validated three ways, Chicago defense convergence.
Provenance note carried in-record: the F3 item claimed repo
github.com/yhilpisch/py4f returned HTTP 404, unresolved.
Motif spot-verified: 66 lines, 16 keys in canonical order,
0 em/en dashes, headline items present.
Running corpus total: 14,145 records.
## 2026-11-24 Instagram For You AM delta

File: delta-2026-11-24-ig-am.jsonl (37,125 bytes, 51 records)
Source report: 2026-11-24-AM.md (Instagram For You discovery
sweep, morning run). 71 feed positions (56 organic + 15 ads),
51 NEW, 5 duplicates skipped by the sweep itself. 20
dossiered + 31 inventoried-only, all 51 ID-keyed (shortcode),
0 duplicates against 14,110 existing keys scanned. No count
discrepancy: the report lists exactly 20 dossiers and 31
inventoried lines. Strongest: Rune (anomalyco/rune), native
GPU-rendered Rust UI framework, verdict TEST; provenance
corrected in-record (the on-screen rune-runtime path 404s).
One blocked item (@whatsapp post page not found) still
carried a shortcode and feed-level caption, so it was
converted with the limitation noted. The 15 ads hold no
records per contract (one relevant ad, Ramp Stack 45-day
trial, recorded in the report only, terms UNVERIFIED).
Motif spot-verified: 51 lines, 16 keys in canonical order,
0 em/en dashes, headline items present.
Running corpus total: 14,196 records.
## 2026-11-24 X analytics AM delta

File: delta-2026-11-24-x-analytics-am.jsonl (36,342 bytes,
22 records)
Source section: x-intel-2026-11-24-09.md (the run's section
copy; md5-identical to staging section-24.md), landed on
Sports main at 30f93ff with 19 CSVs under
docs/research/2026-11-24/full-tables/. Note: the benchmark
archive moved this run - root AGENTS.md was slimmed and the
running inventory now lives in
docs/archive/AGENTS_HISTORY_2026_11.md. Window: after
watermark 2124881937366151208 through 2026-11-24 09:30 CT;
new watermark 2125250590704034223. 12 dossier records + 10
inventoried (9 new-cut angles + 1 per-account bundle); 3
ID-keyed, 19 slug-keyed; verdict INVENTORIED throughout per
lane convention. 4 duplicates skipped (SumerStar Carter,
Karlaftis, Lamb; GridironInfo Week 11 Drive Start).
STALE-DATA FLAG: the corpus's Nov 23 Drive Start records
carry the superseded as-printed claims (24 rows, footer
2025); this run verified the corrections (26 rows, footers
2026, NYG 37.3 top, BAL 23.1 bottom, nflverse source) and
the corrected values live in the section and landed CSV,
not in a new record, because the key was already held. The
same applies to the full SumerStar Carter/Karlaftis/Lamb
card values: verified in the section/CSV, not re-recorded.
New metrics: Patton EPA-per-completion YAC/air split,
FantasyPtsData Explosive Run Rate and RB EPA/run by season,
Sumer missed tackle rate (PARTIAL) and blitz EPA,
NFLResearcher Burrow NGS pass-TD splits. SumerStar Evans
and Simmons cards observed but unread - no records. No new
public endpoint this run. Motif spot-verified: 22 lines, 16
keys in canonical order, 0 em/en dashes, headline items
present.
Running corpus total: 14,218 records.
## 2026-11-24 X For You AM delta

File: delta-2026-11-24-x-am.jsonl (95,341 bytes, 68 records)
Source report: 2026-11-24-AM.md (X For You discovery sweep,
morning run). 100 feed rows (0 promoted, 0 trading bots
counted; 1 trading-bot post in the refreshed feed flagged
and never opened per the standing exclusion), watchlist 115
posts (60 NEW + 55 SEEN). 35 dossier records + 33
inventoried-only, all 68 ID-keyed, 0 slug-keyed. Verdicts as
printed: TEST 25, LEARN-ONLY 10, INVENTORIED 33. 1 duplicate
skipped: 2125250590704034223 (SumerSports pressure post),
already held as the watermark record in the 2026-11-24
x-analytics AM delta. 1 health item skipped per the
news-only rule (HaydenWinks, Jeremiyah Love ankle). Internal
report inconsistency flagged: the gap audit claims 71
unique NEW posts with IDs, but post 2125235492765696197 is
both a feed row and a watchlist NEW post, so the true unique
count is 70 - exactly what the appends contain; no items
invented. Named loss: 89 feed rows with author and payload
but no status IDs (browser route limitation); payloads
preserved in the run feed-inventory.md. Strongest: EVstrike
free tier, nfl_simulator net lucky wins via nflverse,
SumerSports QB pressure sensitivity, TejF Washington nickel
defense. Motif spot-verified: 68 lines, 16 keys in canonical
order, 0 em/en dashes, headline items present.
Running corpus total: 14,286 records.
## 2026-11-24 IG For You PM delta

File: delta-2026-11-24-ig-pm.jsonl (49,640 bytes, 70 records)
Source report: 2026-11-24-PM.md (Instagram For You discovery
sweep, evening run). 86 feed positions: 70 NEW organic (all
with shortcodes) + 16 ads excluded (all NOCODE; 3 relevant
recorded in the report only: YouTube TV Sunday Ticket $48
ends Nov 30, Base44 repeat, HeyGen). 20 dossier records + 50
inventoried-only, all 70 ID-keyed by shortcode, 0 slug-keyed,
0 duplicates skipped (verified by exact shortcode match
against the full local corpus, all lanes, before writing).
Verdicts as printed: TEST 1, CONTEXT-ONLY 69 (dossier 06
carries its printed parenthetical: Kit pattern reference,
deadline Dec 13, 2026 noted). 15 of the 50 inventoried also
received browser deep reads (first-35-organic window).
Headline: @ariacodez DgF2VgTKl3- "Uncensored AI On Your
Phone" - the run's only tool post is a nameless comment-gate
funnel; PocketPal AI (a-ghorbani/pocketpal-ai, MIT, about
9.8K stars, v1.23.0) recorded as a CANDIDATE match from one
commenter's comparison, verified only via secondary README
snapshots dated 2026-11-24, not a direct repo read; the
creator's actual gated setup stays UNRESOLVED by design (the
gate requires commenting, which the sweep's read-only rules
forbid). No count discrepancies: the report's count proof
(70 NEW, 0 duplicates, 50/50 inventoried with codes) matches
the records written exactly. Gaps carried from the report:
spoken payload unrecovered across the run (reels muted, no
subtitles); two inventoried frames never loaded
(DgI9Umnsbil, DgI-otIpYA_; captions recovered for both);
per-slide gaps on DgIcRy3mqcu, DgGPo6TGGSo, DgDsSNYkwrZ;
roster and news claims left UNVERIFIED as printed (Marte,
Buechele, Sato, Mustapha fine, Morejon, Skubal terms,
Dobbins suspension, Panettiere estate figures, Huang
"record" claim). Motif spot-verified: 70 lines, 16 keys in
canonical order, 0 em/en dashes, headline item present.
Running corpus total: 14,356 records.
## 2026-11-24 X For You PM delta

File: delta-2026-11-24-x-pm.jsonl (109,004 bytes, 82 records)
Source report: 2026-11-24-PM.md (X For You discovery sweep,
evening run). Feed 102 rows (0 Promoted in timeline; 4
trading-bot posts skipped unopened plus 5 trading-related
posts not opened, per the standing exclusion), watchlist
116 posts (71 NEW + 45 SEEN). 28 dossier records + 54
inventoried-only, all 82 ID-keyed, 0 slug-keyed, 0
duplicates skipped (verified by exact status-ID match
against the full local corpus, all lanes, before writing).
Verdicts as printed: TEST 15, LEARN-ONLY 7, WATCH 4,
ADOPT 1, CONTEXT-ONLY 1, INVENTORIED 54. MeMo note: this
run's MeMo post (@simplifyinAI, 2125167807792918651)
carries a different status ID from the 2026-11-23 X AM
record (@thesupermannx, 2124755826967740620), so it is a
new record, not a duplicate; its record carries the
NUS-led provenance correction. No count discrepancies:
the report's count proof (21 dossiers covering 28 posts,
54 inventoried-only with IDs) matches the records written
exactly. Named losses carried from the report: about 90
feed rows inventoried by author and paraphrased payload
but without status IDs (browser route limitation;
payloads preserved in the run's feed-inventory.md); chart
values unreadable via x_search in W1 (QB EPA by quarter,
sacks ledger), W5 (Statyx corner/safety/TE boards), and
W9 (Timo Week 12 leverage boards), dossiered at method
level with no values claimed. Health items stayed
news-only in the report and were not recorded (Josh
Jacobs questionable, finger; Kenneth Walker return
timeline UNVERIFIED; Week 12 storm flags). Strongest:
Rams dime dossier completed from two sides (F7
@benlinsey_ dime share 43.5% plus W7 @The_Coach_A Shula
mechanism), SumerSports time-to-pressure and tackler
boards (W2, W4), Timo Week 12 playoff leverage (W9),
MeMo (F10). Motif spot-verified: 82 lines, 16 keys in
canonical order, 0 em/en dashes, headline items present.
Running corpus total: 14,438 records.

## Delta: 2026-11-25 IG AM (Instagram For You sweep, morning run)
File: delta-2026-11-25-ig-am.jsonl (39,114 bytes, 43 records).
127 feed positions (99 organic + 28 ads), 45 distinct codes,
43 NEW after dedupe; 0 duplicates skipped at conversion (all
43 shortcodes checked against 14,403 existing item keys).
20 dossiered + 23 inventoried-only, all ID-keyed. Thin run:
2 TEST, 41 CONTEXT-ONLY. Strongest: Higgsfield MCP +
Claude /short-drama (@marc.kaz, TEST; Higgsfield's own MCP
launch, poster is a campaign recreator; 3-day trial terms
and MCP limits clarified at source) and OmniGet open-source
downloader with local MCP server (@gittrend.io, TEST;
canonical upstream tonhowtf/omniget identified via mirrors,
direct repo fetch failed in the source run so figures are
mirror-verified). Named loss in the report: 52 pass-1
organic positions scrolled without shortcodes captured
(NOCODE, unrecoverable); the selected 43 were recovered on
the second pass with codes. Ad recorded not claimed:
ManyChat 30-day free trial. Corpus true-unique note: the
running total below follows the MANIFEST convention; the
Nov 24 reconciliation fixed true unique at 14,437 against
the 14,438 MANIFEST figure (one @IGN double-landing), so
true unique after this delta is 14,480. Motif
spot-verified: 43 lines, 16 keys in canonical order, 0
em/en dashes, headline items present. Running corpus
total: 14,481 records.

## Delta: 2026-11-25 X AM (X For You sweep, morning run)
File: delta-2026-11-25-x-am.jsonl (73,576 bytes, 62 records).
Feed 104 rows (0 promoted, 0 trading-bot skips), 12 opened,
all NEW; watchlist 116 returned (52 NEW + 64 SEEN), 15 of
15 accounts. 23 dossiered posts + 40 inventoried candidates;
1 duplicate skipped at conversion (@ihartitz Dike post,
already in delta-2026-11-24-x-pm), leaving 62 written, all
ID-keyed. Verdicts: TEST 12, LEARN-ONLY 8, WATCH 3,
INVENTORIED 39. Strongest: WOWY stability paper (aWOWY,
Par+/-, HAPM; @Starro____ paper via @DeanO_Lytics),
Bayesian QB posteriors for Rodgers and Rudolph, PGWE fraud
table (DEN +1.95, HOU -2.24, values UNVERIFIED), 55+ FG era
regime shift, rbsdm playoff sim (Ben Baldwin), model-grift
debunk checklist. Health list in the report only, not
converted (Rodgers benching UNVERIFIED, Mitchell/Jones PHI
DNP, McMillan/Rozeboom TB windows). Four inventoried
@GridironInfo_ market-odds chart posts are included at
inventory grade per prior-delta precedent (no sportsbook
promotion; values unread). Named gaps: about 92 feed rows
captured without status IDs (harness loss); bayesratings.com
unreachable at check. All chart values UNVERIFIED pending
reproduction. True unique after this delta: 14,542 (see
the Nov 25 IG AM entry for the reconciliation note).
Motif spot-verified: 62 lines, 16 keys in canonical order,
0 em/en dashes, headline items present. Running corpus
total: 14,543 records.

## Delta: 2026-11-25 IG PM (Instagram For You sweep, evening run)
File: delta-2026-11-25-ig-pm.jsonl (56,369 bytes, 70 records).
89 feed positions (72 organic + 17 ads), 2 duplicates
skipped in-run, 70 NEW after dedupe; 0 duplicates at
conversion (all 70 shortcodes checked against 14,508
existing item keys). 20 dossiered + 50 inventoried-only,
all ID-keyed, zero inventory loss (every inventoried item
saved with its code). Verdicts: TEST 1, LEARN-ONLY 1,
CONTEXT-ONLY 68. Strongest: DeepMind Gemini 4 agent teams
+ Lean-verified quantum programs (@0xsojalsec recreating
arXiv:2611.09822, TEST; spec + verifier + wiki pattern for
fleet verification) and the Fragnesia CVE-2026-46300 +
PHP2Shell chain vs PAN-OS (@thecybersecurityhub
aggregating PAN-SA-2026-0015, LEARN-ONLY; Family Shield
material). Two WATCH items ride inside the inventoried
records with full notes: Field Coach AI (pos 61) and the
unconfirmed Opus 5.6 leak post (pos 88, UNVERIFIED).
Feed dominated by the Rodgers cluster, a Pacifica
king-tide cluster, and Iowa detonation day 5. True unique
after this delta: 14,612. Motif spot-verified: 70 lines,
16 keys in canonical order, 0 em/en dashes, headline
items present. Running corpus total: 14,613 records.

## Delta 2026-11-25 X PM (landed 2026-11-25 evening CT)

- File: delta-2026-11-25-x-pm.jsonl (89 records, 88,114 B)
- Lane: x-for-you. Source report:
  x-for-you-sweep/reports/2026-11-25-PM.md.
- All 89 ID-keyed; 0 duplicates skipped against all
  existing feeds and deltas (14,578 keys checked).
- Verdicts: TEST 16, LEARN-ONLY 12, CONTEXT-ONLY 1,
  INVENTORIED 60.
- Strongest: @Rusty_Bill read-only model-audit prompt
  (TEST, highest priority); @sfdata9ers schedule-adjusted
  QB EPA with leave-one-out defensive strength (TEST);
  Money Zone passing with play-caller portability
  (TEST); @4thandDataFF Week 12 matchup sheet (TEST);
  QB safety-valve receiving share under pressure (TEST).
- Skipped: 5 health-list items and the 97-row feed
  inventory appendix, none carrying status IDs (the
  run's named NO-ID loss). True unique after this
  delta: 14,701. Motif spot-verified: 89 lines, 16 keys
  in canonical order, 0 em/en dashes, headline items
  present. Running corpus total: 14,702 records.

## Delta 2026-11-26 X analytics AM (landed 2026-11-26 morning CT)

- File: delta-2026-11-26-x-analytics-am.jsonl (26 records,
  21,027 B)
- Lane: x-analytics. Source section:
  goals/gse-advanced-metrics-benchmark-sweep hidden files
  x-intel-2026-11-26-09.md (appended to the Sports main
  benchmark archive at 95a16bc with 16 full-table CSVs).
- 20 ID-keyed, 6 slug-keyed; 10 duplicates skipped (all
  already in the corpus from the Nov 25 X-lane deltas).
- All verdicts INVENTORIED (analytics-lane convention).
- Strongest: @nflmcp CPOE allowed on no-hit/no-sack
  dropbacks (Rams -5.7, league avg +0.2; NFL MCP /
  nflfastR); @sfdata9ers QB scramble rushing EPA full
  table (Fantasy Points Data); @PattonAnalytics EPA per
  pressured dropback by time-to-pressure and blocking
  advantage. 9 records carry PARTIAL markers as printed.
- Skipped with reasons in the converter return: 7
  innovation-kernel bullets folded into matching records;
  CIN-WAS recap not transcribed; Young/Allen PRWR post
  not located; several OPEN/PARTIAL items with no values
  captured. True unique after this delta: 14,727. Motif
  spot-verified: 26 lines, 16 keys in canonical order,
  0 em/en dashes. Running corpus total: 14,728 records.

## Delta 2026-11-26 IG AM (landed 2026-11-26 morning CT)

- File: delta-2026-11-26-ig-am.jsonl (75 records, 53,697 B)
- Lane: ig-for-you. Source report:
  ig-for-you-sweep/reports/2026-11-26-AM.md.
- All 75 shortcode-keyed; 0 duplicates skipped.
- Verdicts: TEST 1, WATCH 1, LEARN-ONLY 3, CONTEXT-ONLY 70.
- Strongest: mobile-agent-testers
  (pierridotite/mobile-agent-testers, MIT) via
  @simplifyinai, verdict TEST - 20 AI phone testers on
  free GitHub runners, website mode fits Kit/GSE QA.
  QuantPad WATCH. Two verified news items graded
  LEARN-ONLY in the report's own notes (SpaceX Starmind
  approval, FIFA cyberattack).
- Zero inventory loss this run: all 55 inventoried-only
  posts saved with codes. True unique after this delta:
  14,802. Motif spot-verified: 75 lines, 16 keys in
  canonical order, 0 em/en dashes, headline items
  present. Running corpus total: 14,803 records.

## Delta 2026-11-26 X AM (landed 2026-11-26 morning CT)

- File: delta-2026-11-26-x-am.jsonl (66 records, 59,498 B)
- Lane: x-for-you. Source report:
  x-for-you-sweep/reports/2026-11-26-AM.md.
- All 66 ID-keyed; 4 duplicates skipped (cross-lane
  overlap with the same morning's x-analytics delta).
- Verdicts: TEST 8, LEARN-ONLY 11, WATCH 1, ADOPT 1,
  INVENTORIED 45.
- Strongest: MatchQuarters Coverage and Run Execution
  Indexes for CHI@DET Week 12 (TEST); Uber agent-skill
  evaluation at enterprise scale (TEST, highest fleet
  priority this run); QB pocket-escape rate x EPA on
  escape plays (TEST); net rest disadvantage (TEST);
  Deserve-to-Win GB@LA graded GB 55 / LA 45 in a 13-26
  loss (LEARN-ONLY); Hugging Face Learn free course
  catalog (ADOPT).
- Skipped: 6 health-list items and 96 inventoried feed
  rows, none carrying status IDs (the run's named NO-ID
  loss). True unique after this delta: 14,868. Motif
  spot-verified: 66 lines, 16 keys in canonical order,
  0 em/en dashes, headline items present. Running corpus
  total: 14,869 records.

## Delta 2026-11-26 IG PM (landed 2026-11-26 evening CT)

- File: delta-2026-11-26-ig-pm.jsonl (56 records, 37,679 B)
- Lane: ig-for-you. Source report:
  ig-for-you-sweep/reports/2026-11-26-PM.md.
- All 56 shortcode-keyed; 0 duplicates skipped.
- Verdicts: CONTEXT-ONLY 53, LEARN-ONLY 2, WATCH 1.
- Thin Thanksgiving run: 17 of 20 selected posts are
  holiday/weather/sports context. Substance: SpaceX
  Starmind FCC authorization (@abc7chicago, LEARN-ONLY;
  distinct post from the AM @nbcnews item, not a
  duplicate); CapCut Web Design Studio paid-partnership
  comparator for Kit/SMB product shots (WATCH, claim
  unverified); free River Oaks Christmas-lights cruise
  (LEARN-ONLY, Houston local).
- Zero inventory loss: all 35 inventoried-only posts
  saved with codes. True unique after this delta:
  14,924. Motif spot-verified: 56 lines, 16 keys in
  canonical order, 0 em/en dashes, headline items
  present. Running corpus total: 14,925 records.

## Delta 2026-11-26 X PM (landed 2026-11-26 evening CT)

- File: delta-2026-11-26-x-pm.jsonl (75 records, 64,307 B)
- Lane: x-for-you. Source report:
  x-for-you-sweep/reports/2026-11-26-PM.md.
- All 75 ID-keyed; 0 duplicates skipped.
- Verdicts: TEST 6, LEARN-ONLY 8, CONTEXT-ONLY 6,
  WATCH 2, ADOPT 1, INVENTORIED 52.
- Strongest: GUARD self-improving harness framework;
  PBP-reproducible behind-LOS throw-rate method
  (answers the Mahomes 33.6% claim from data);
  damaged-series conversion feature; Lakens free
  statistics textbook (ADOPT as reference). One
  sportsbook-promo inventoried item excluded.
  Named loss: 95 feed rows author+text only, no
  status IDs. True unique after this delta: 14,999.
  Motif spot-verified: 75 lines, 16 keys in canonical
  order, 0 em/en dashes, headline items present.
  Running corpus total: 15,000 records.

## Delta 2026-11-27 X analytics AM (landed 2026-11-27 morning CT)

- File: delta-2026-11-27-x-analytics-am.jsonl (32 records,
  30,221 B)
- Lane: x-analytics. Source: gse-analytics-sweep section-27
  (2026-11-27 AM; Sports main caabcf1, 21 CSVs).
- 20 ID-keyed, 12 slug-keyed; 9 duplicates skipped (gap-
  resolution items already captured by the X lanes:
  Evans SumerStar values, Composite QB, CIN-WAS recap,
  Thanksgiving Pie Chart, Flores blitz chart, others).
- All verdicts INVENTORIED. New: Gridiron Geeks
  (gridirongeeks.io) free public endpoint with printed
  EPA/SR/CPOE definitions on nflverse/FTN data; nflmcp
  CPOE-allowed update; Time To Throw full 32 (NGS).
  True unique after this delta: 15,031. Motif
  spot-verified: 32 lines, 16 keys in canonical order,
  0 em/en dashes, headline items present. Running
  corpus total: 15,032 records.

## Delta 2026-11-27 IG AM (landed 2026-11-27 morning CT)

- File: delta-2026-11-27-ig-am.jsonl (55 records, 40,986 B)
- Lane: ig-for-you. Source report:
  ig-for-you-sweep/reports/2026-11-27-AM.md.
- All 55 shortcode-keyed; 0 duplicates skipped.
- Verdicts: CONTEXT-ONLY 53, LEARN-ONLY 2.
- Thin holiday feed (weather + Rodgers waivers
  clusters). Substance is inventoried: Swiss NCSC
  confirmed AI-agent breaches of critical
  infrastructure (@thehackernews, LEARN-ONLY as
  printed; Family Shield / fleet security). Selected
  01: gated Claude prompt pack (@seb.ai, LEARN-ONLY,
  no primary source). Zero inventory loss. True
  unique after this delta: 15,086. Motif spot-verified:
  55 lines, 16 keys in canonical order, 0 em/en
  dashes, headline items present. Running corpus
  total: 15,087 records.

## Delta 2026-11-27 X AM (landed 2026-11-27 morning CT)

- File: delta-2026-11-27-x-am.jsonl (48 records, 44,475 B)
- Lane: x-for-you. Source report:
  x-for-you-sweep/reports/2026-11-27-AM.md.
- All 48 ID-keyed; 8 duplicates skipped (cross-lane
  overlap with the same morning's x-analytics delta).
- Verdicts: TEST 10, LEARN-ONLY 4, WATCH 2, ADOPT 1,
  CONTEXT-ONLY 2, INVENTORIED 29.
- Strongest: special teams converged across four
  sources as an engine gap (season ST EPA, preview
  split, PGWE/ST recaps); performance-divided-by-
  difficulty splits (QB EPA by defense tier, passer
  rating allowed, playoff DvP, stuffed rate vs box
  rate). Integrity flag: @nfl_simulator KC@BUF DTW
  appears as both 50/50 and 78/22, both UNVERIFIED.
  Named loss: 110 feed rows text-only, no status IDs;
  WalrusQuant post lost. True unique after this
  delta: 15,134. Motif spot-verified: 48 lines, 16
  keys in canonical order, 0 em/en dashes, headline
  items present. Running corpus total: 15,135 records.

## Delta 2026-11-27 IG PM (landed 2026-11-27 evening CT)

- File: delta-2026-11-27-ig-pm.jsonl (54 records, 37,884 B)
- Lane: ig-for-you. Source report:
  ig-for-you-sweep/reports/2026-11-27-PM.md.
- All 54 shortcode-keyed; 0 duplicates skipped.
- Verdicts: CONTEXT-ONLY 51, LEARN-ONLY 3.
- Third thin holiday feed on tools; substance is
  security news: USAF Cloud One breach (Reuters-
  verified core, control-plane flaw), Nvidia / Super
  Micro $510M diversion (WSJ/DOJ core; Puri and Chen
  uncharged), SAP GitHub-token incident (SAP-
  confirmed). Zero inventory loss. True unique after
  this delta: 15,188. Motif spot-verified: 54 lines,
  16 keys in canonical order, 0 em/en dashes,
  headline items present. Running corpus total:
  15,189 records.

## Delta 2026-11-27 X PM (landed 2026-11-27 evening CT)

- File: delta-2026-11-27-x-pm.jsonl (87 records, 77,359 B)
- Lane: x-for-you. Source report:
  x-for-you-sweep/reports/2026-11-27-PM.md.
- All 87 ID-keyed; 0 duplicates skipped.
- Verdicts: TEST 14, LEARN-ONLY 6, WATCH 2, ADOPT 1,
  CONTEXT-ONLY 2, INVENTORIED 62.
- Strongest: special-teams trilogy completes (returner
  decision rule, drive-start economy, ST EPA) -
  everything-else layer underweights ST and field
  position; cheapest fix is one nflverse pass.
  Patton neutral-situation band and Puckett leave-
  one-out Rank Tax head the test queue. Knowledge-
  graph blueprint is the meta-find. Named loss: 96
  unopened feed rows without IDs. True unique after
  this delta: 15,275. Motif spot-verified: 87 lines,
  16 keys in canonical order, 0 em/en dashes,
  headline items present. Running corpus total:
  15,276 records.

## Delta 2026-11-28 X analytics AM (landed 2026-11-28 morning CT)

- File: delta-2026-11-28-x-analytics-am.jsonl
  (10 records, 10,615 B)
- Lane: x-analytics. Source: 2026-11-28 section of
  docs/archive/AGENTS_HISTORY_2026_11.md (Sports main
  a1d082d); window after 2126330957926224005, new
  watermark 2126688366959681611.
- All 10 ID-keyed, verdict INVENTORIED; 11 duplicates
  skipped (mostly posts already landed by the
  2026-11-27 X PM lane).
- New: sfdata YAC/reception + 3rd-down receiver
  success + total QB EPA; Gridiron Aggressiveness +
  Passer Rating (NGS); PFF Air Yards Pct (Milton
  80.8%); sharpshotcalc schedule-adjusted defensive
  EPA/play; hawkblogger playoff odds (simulator
  probability, not bookmaker pricing). Gridiron
  NO-CIN matchup card has no ID - flagged for the
  next run. True unique after this delta: 15,285.
  Motif spot-verified: 10 lines, 16 keys in canonical
  order, 0 em/en dashes, headline items present.
  Running corpus total: 15,286 records.

## Delta 2026-11-28 X AM (landed 2026-11-28 morning CT)

- File: delta-2026-11-28-x-am.jsonl (40 records, 45,148 B)
- Lane: x-for-you. Source report:
  x-for-you-sweep/reports/2026-11-28-AM.md.
- All 40 ID-keyed; 39 duplicates skipped - every one
  already landed by the 2026-11-27 X PM conversion
  (the AM run's prose-based dedup universe missed
  them; process gap flagged to Garrett).
- Verdicts: TEST 17, INVENTORIED 14, LEARN-ONLY 6,
  WATCH 1, plus 2 compound verdicts as printed.
- Strongest: K-Dense scientific-agent-skills repo
  (MIT, 58,789 stars, GitHub-API verified); QB-
  behavior cluster (14-metric panel, drop/penalty-
  adjusted production, quick-throw share, Nix
  splits); explosive-pass matchup JAX/TEN (Sunday
  deadline test); MatchQuarters Under Front scheme-
  drift. True unique after this delta: 15,325. Motif
  spot-verified: 40 lines, 16 keys in canonical
  order, 0 em/en dashes, headline items present.
  Running corpus total: 15,326 records.
- 2026-11-28 X PM: 48 records (delta-2026-11-28-x-pm.jsonl) —
  TEST 8, LEARN-ONLY 7, INVENTORIED 33. Strongest: sfdata9ers
  ADOT vs Catchable, Early-Down First-Down Rate, Quick
  Pressure, Kickoff EPA; GridironInfo SEA-SF matchup card;
  STATYX defense-vs-position. Duplicates skipped: 5 (all in
  delta-2026-11-27-x-pm — the whole health list was a re-
  report of last night; Gratitude Index already landed).
  Named loss: 4 feed repo dossiers (phone-harness, awesome-
  osint-arsenal, production-agentic-rag-course, NVIDIA Auto
  Ontology) have no status ID or poster captured anywhere,
  so no corpus records could be built; seen-index only.
  True unique after this delta: 15,373. Motif spot-verified:
  48 lines, 16 keys in canonical order, sample item_keys
  occur exactly once across all feed and work files.
  Running corpus total: 15,374 records.
