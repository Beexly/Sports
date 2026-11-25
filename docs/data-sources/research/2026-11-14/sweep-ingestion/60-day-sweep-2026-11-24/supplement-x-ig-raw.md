# Supplement C: X and Instagram Raw Collections

Companion to the 60-day master sweep (window 2026-09-25 to 2026-11-24). The completeness audit found raw X and Instagram collections that the four lane inventories did not inventory. This supplement inventories them collection by collection. Counts are counted from the files in this pass, never estimated. For each collection, the relationship to the covered corpus is stated: whether its items already appear as corpus records in ~/workspace/sweep-ingestion/feeds/*.jsonl or in the seen indexes, or whether the collection is raw material inventoried nowhere until now.

Collections covered: M2 intel-profile-watch, M8 skeleton-pull-2026-11-06, M9 big-pull-2026-11-02, M10 workspace-root ig-*.json scatter, M11 root intel follow-ups, M12 scratch-nfl-sweep, M19 x-voice-study-2026-11-01 and nfl-deep-dive, M21 creator-intel work product.

## M2. intel-profile-watch, 2026-10-14 pull (Instagram lane)

Where: ~/workspace/intel-profile-watch/2026-10-14/
Verified count: 22 files, 38,882 bytes total. 11 JSON files and 11 empty .err sidecars (0 bytes each).

The 6 post pulls (each a full post JSON in social_posts_v1 format with caption, likes, comments, author bio; all six posts were published 2026-10-13 and pulled 2026-10-14):
- post-1.json: @ariacodez (AriaCodez), video, "You can talk directly with AI in your files": WorkBuddy AI, Tencent AI workspace (471 likes, 253 comments).
- post-2.json: @ariacodez, video, "One free tool gives access to 34 AI providers for your coding agent": FreeLLMAPI, about 7.4 billion free tokens a month (3,694 likes, 3,347 comments).
- post-3.json: @wassimyounes_ (Wassim Younes), video, "A hidden recording device inside OpenAI. An FBI arrest" (12 likes, 0 comments).
- post-4.json: @wassimyounes_, video, "OpenAI says its own AI helped identify an employee accused" of planting the recording device (199 likes, 11 comments).
- post-5.json: @wassimyounes_, video, "Claude visual demos, Meta benchmark debate and AI impact" news roundup (340 likes, 4 comments).
- post-6.json: @carterperez.dev (Carter Perez), carousel, "Comment OPEN and I will send you every link": the ArtCraft list, one developer rebuilding the Adobe suite in Rust with AI assistance (341 likes, 71 comments). This file carries 11 media fbids and has no matching media-understanding file.

The 5 media-understanding files (mu-1.json through mu-5.json), each holding one media item with a narrative summary, matched to posts by media_id:
- mu-1.json: media 18115960331096720, the WorkBuddy AI video (post-1).
- mu-2.json: media 17987633939878051, the FreeLLMAPI video (post-2).
- mu-3.json: media 18012270593978129, the OpenAI recording device video (post-3).
- mu-4.json: media 18012871865959791, the OpenAI employee identified video (post-4).
- mu-5.json: media 18135077092646910, the AI news roundup video (post-5).

Relationship to the covered corpus: NEWLY INVENTORIED. Spot check in this pass: the IG corpus feed holds 0 records with run_date 2026-10-14, and none of these six posts appears as a corpus record at any date. The corpus does hold other posts by the same three creators on other dates (17 records mention @ariacodez, 7 mention @wassimyounes_, 2 are by @carterperez.dev, all from 2026-10-29 onward runs), but the Oct 14 profile-watch pull itself, its six post JSONs, and its five media-understanding files were inventoried nowhere until now.

## M8. skeleton-pull-2026-11-06 (X, Instagram, and GitHub lanes)

Where: ~/workspace/skeleton-pull-2026-11-06/
Verified count: 55 files, 524,730 bytes total, dated 2026-11-06 to 2026-11-07. A parallel research pull for the stealth-skeleton program (GSE and GSI own LLM effort): 4 lane documents totaling 231,025 bytes, plus raw-ig/ with 35 files and x-raw/ with 16 files.

Lane documents:
- ig-lane.md (64,525 bytes). Instagram lane. Method stated inside: the connector cannot read the ranked home timeline, so discovery ran through social search in 3 topical batches, giving 150 unique candidate posts (candidates.tsv in raw-ig holds 150 rows), 149 new after dedupe against 1,172 seen shortcodes. 24 posts fully dissected (post fetch, comments batch, media-understanding on 16 of 24), 23 new items and 1 duplicate re-sighting (SK-11, Opik). Dossiers SK-01 through SK-23 in house 8-section format, each with engine-training value and skeleton value and a verdict (TEST, WATCH, LEARN-ONLY, CONTEXT-ONLY, ADOPT); SK-19 is a count note, not an item, and SK-07 folds into SK-23.
- x-lane.md (66,312 bytes). X lane. Headline count stated inside: COUNTED 20, made of 12 X post dossiers (X1 to X12, including @sundarpichai on the Gemini 4 Carbon launch, @karansdalal on TTT-E2E, @SemiAnalysis_ on the GDPx benchmark, four @natolambert post-training items) plus 8 primary-source dossiers traced from X posts (P1 to P8: PostTrainBench, SDFT, oxRL, Ripple-65B Preview, HF Official Benchmarks, AIMap leaderboard, FrontierCode 2.0, and a TTS post-training essay). 6 further bonus dossiers (B1 to B6), a lane synthesis, and a gap audit.
- repos-lane.md (47,404 bytes). GitHub lane. 9 full repo dossiers: EleutherAI/lm-evaluation-harness, huggingface/trl, allenai/open-instruct, modelscope/ms-swift, axolotl-ai-cloud/axolotl, arcee-ai/mergekit, Metaculus/metac-bot-template plus Metaculus/forecasting-tools, BerriAI/litellm, unclecode/crawl4ai, each classed by skeleton component (benchmark harness, post-training, merging, forecasting client, gateway, ingestion), with a ranked synthesis and gap audit.
- social-topic-lane.md (52,784 bytes). Cross-platform topic lane (X, Facebook, Threads, and web sources). 25 numbered dossiers on self-improving agents, continual learning, and forecasting (Stanford CS329A, Prime Agent, RRSI, HALO, SEAL, TTPO, In-Place Test-Time Training, SIA, Anthropic Dreaming, CereFin and ForecastBench checks, Semantic Calibration, the RLHF Book, and others), plus an inventoried-not-dossiered section, a synthesis, and a gap audit.

Raw directories:
- raw-ig/, 35 files: 24 post-<shortcode>.json files (the 24 dissected posts), mu-batch1.json, mu-batch2.json, mu-batch3.json (media-understanding batches), comments-batch.json, candidates.tsv (150 rows), new-codes.json (149 new shortcodes), seen-codes.txt (1,172 lines), and 5 empty .err sidecars.
- x-raw/, 16 files: the topic-search machinery and its output: run_pull.py, run_pull2.py, run.log, run2.log, and per-topic pulls for 5 topics (benchmarks, continual, forecasting, retrieval, training), each with a .json result file and a -full.txt text dump plus .err sidecars. topic-forecasting.json is the largest at 29,968 bytes; topic-benchmarks.json is 3,601 bytes; the continual, retrieval, and training full-text dumps are small (103 to 130 bytes), matching the x-lane doc route-stop note.

Relationship to the covered corpus: MIXED.
- Instagram side: PARTIALLY IN THE CORPUS AS STUBS. Spot check in this pass: all 24 dissected post shortcodes exist as corpus records (lane ig_for_you, run_date 2026-11-06, run_slot OTHER), but those records carry author only, with empty title and empty verdict; the dossiers themselves, with verdicts and engine-training value, exist only in ig-lane.md. The other 125 of the 149 new candidate codes are not in the corpus at all and exist only in raw-ig/new-codes.json and candidates.tsv.
- X side: NEWLY INVENTORIED. Spot check: the X-lane signature items (GDPx, PostTrainBench, Spurious Advantage in GRPO, TTT-E2E) return 0 corpus records, and the X corpus records dated 2026-11-06 come only from the regular AM and PM runs, the seen index, and x-intel, with no OTHER-slot records. The x-raw topic pulls are likewise inventoried nowhere else.
- GitHub side: NEWLY INVENTORIED. Spot check: all 9 repos-lane repos return 0 mentions in lane-github.md, so none of the 469 counted repos comes from this batch, and the dossiers are new.
- Social-topic lane: NEWLY INVENTORIED as a document; its 25 dossiers were never converted to corpus records (several subjects, such as the RLHF Book and TTPO, also appear in the corpus through other runs, but not from this pull).

## M9. big-pull-2026-11-02 raw pool (X and Instagram lanes)

Where: ~/workspace/big-pull-2026-11-02/
Verified count: 101 files, 1,741,559 bytes total, dated 2026-11-02, including 31 .err sidecars. This is the raw pool behind the Nov 2 documented sets (the IG documented-50 and the X 100-documented).

Instagram side:
- ig-pool.json: the master pool, a dict with two keys: inventory, a dict of 65 shortcode-keyed entries, and dm, a list of 56 shortcodes from Garrett self-DM saves.
- ig-pool-v2.json: 152 shortcode-keyed entries, the expanded pool.
- ig-index.json: 50 entries, the documented-50 index; each entry carries creator, id (shortcode), URL, verdict, and a payload summary (first entry: @vyzual.ai, DfM7Zv-DRBn, verdict TEST, the Vercel Labs agent-desktop register item S136).
- ig-selection.json: the 50 selected items (code, creator, kind, source, URL).
- ig-batch-1.json through ig-batch-5.json: the 50 selections split into 5 batches of 10.
- Raw pulls: raw/ holds 10 post JSONs plus 6 matching -mu.json media-understanding files; raw-b1/ holds 10 post JSONs plus a combined media-understanding.json; raw-b2/ holds 10 post JSONs. 30 raw post JSONs in total.

X side:
- x-batch-1.json through x-batch-8.json: 8 batch files, each with items and reserves; across the 8 batches, 100 items and 15 reserves.
- x-selection.json: 100 selected and 15 reserves, matching the batch totals.
- x-index.json: 101 entries, each with creator, numeric status id, URL, verdict, and payload summary (first entry: @run_the_sims, QB Pressure vs EPA chart, verdict LEARN-ONLY). The index holds 101 entries against 100 selected, one more than the selection.
- x-pool.txt: 1,291 lines, the plain-text X candidate pool.

Working parts: parts/ holds 13 dossier part files: ig-b1.md through ig-b5.md (5 files, 31,857 to 49,738 bytes each) and x-b1.md through x-b8.md (8 files, 29,186 to 66,468 bytes each). Note: the completeness audit described the X parts as x-b1 to b4; the directory actually holds x-b1 to b8, and this count governs.

Relationship to the covered corpus: MIXED, mostly converted on the IG side, raw-only on the X side.
- IG: spot check in this pass: all 50 ig-index shortcodes exist as corpus records (lane ig_for_you, run_date 2026-11-02, run_slot OTHER, item_type inventory, sourced from seen-index.md inventory-recovery), carrying the payload summary but empty title and verdict fields. 151 of the 152 ig-pool-v2 codes are also keyed in the corpus. So the IG pool content reached the corpus as inventory stubs; the pool files themselves (batches, selection, raw post JSONs, parts) were inventoried nowhere as a collection until now.
- X: only 22 of the 101 x-index status IDs match a corpus item_key exactly. The sample ID checked (2116829431879127447, @run_the_sims QB Pressure vs EPA) does exist in the corpus, but keyed by its full status URL and dated 2026-11-01, from the regular run route. The X documented-100 document built from this pool is covered in lane-x, but the raw pool (batches, selection, index, x-pool.txt, parts) is newly inventoried here.

## M10. Workspace-root Instagram raw pull scatter (Instagram lane)

Where: ~/workspace/ root level, files matching ig-*.json.
Verified count: 190 JSON files, 764,148 bytes total, file dates spanning 2026-09-28 to 2026-11-12. Count by prefix class:
- ig-post-<code>.json: 123 (full post pulls, including a few with a -mu suffix variant holding the media understanding for the same post)
- ig-mu-<code>.json: 28 (media-understanding files)
- ig-shared-<code>.json: 12 (shared-post pulls and their -understanding companions)
- ig-ref-*: 8 (profile and posts reference pulls for named accounts: godnotthisgirlagain, yung.planet, itslilypod, notthatgirl, plus ig-ref-mu.json)
- ig-comments-*.json: 5
- ig-intel-*.json: 4 (ig-intel-post, ig-intel-post2, ig-intel-comments, ig-intel-media)
- ig-reel-*.json: 3
- ig-marc-*.json: 2 (ig-marc-profile, ig-marc-posts)
- Singles: ig-media-DdweG3txUWI.json, ig-enriched-gbp.json, and 3 ig-dd<code>.json files (ig-dd1rXXwsCE9, ig-ddQmSNiCkE2, ig-ddZO_cJqt_w)

Three files sampled in this pass:
- ig-post-DNvzXipXtoK.json: a social_posts_v1 post pull, one post by Tobias Kai'uth (trading creator, 150,387 followers), the "NEO Formula" numerology and astrology trading video, with full caption, likes (339), comments (26), author bio, and a retrieved_at stamp of 2026-09-30. A typical ig-post file: one post, full connector JSON.
- ig-mu-Dd10cOlujGD.json: a media-understanding file holding one media item (media_id 18624043354063209) with a narrative_summary and a semantic_understanding section (a hotel-lobby selfie video about Abacus AI), retrieved 2026-09-29.
- ig-shared-DfDL926Em0o-understanding.json: the understanding companion for a shared post, semantic_understanding of a carousel claiming an ex-NFL player went viral for an exposé, retrieved 2026-11-06; its narrative_summary field is null and the content sits in the semantic section.

Relationship to the covered corpus: NEWLY INVENTORIED as a collection, and mostly not in the corpus at item level either. Spot check in this pass: 172 of the 190 files carry an extractable shortcode in the filename; only 16 of those 172 shortcodes are corpus item_keys. The dossiers built from some of these pulls (the Oct 13 notation dossiers, register dissections, the Oct 27 sweep documents) are covered in lane-instagram Source 4 as documents, but the raw files themselves, and the large majority of the posts they hold, were inventoried nowhere until now.

## M11. Root intel follow-up files (Instagram lane)

Where: ~/workspace/ root level. Three standalone Instagram intel pulls, the same family as M2 (the Oct 14 profile watch), verified sizes and dates:
- intel-watch-2026-10-11.json (14,730 bytes, 2026-10-11): a media-understanding file holding 4 media items, each with a narrative summary: (1) media 18113378567023789, the "DISCOUNTS METHOD, Powerful Tricks You Should NOT Know (Part 344)" screen-recording tutorial (using ChatGPT to find and test discount codes on Levi jackets); (2) media 17947883961067207, a man in a black hoodie speaking over GitHub screen recordings; (3) media 18118994254919337, a man in a car delivering a rapid-fire AI news roundup; (4) media 18077345243424534, a young man in a dark room wearing a black hoodie and white headphones. No post JSONs accompany it.
- intel-aria-2026-10-18.json (2,107 bytes, 2026-10-18): one full post pull (social_posts_v1) of @ariacodez, a reel published 2026-10-17, "You can make drone-style videos without flying a drone" (Google Earth as reference), reel shortcode DenBA33S0G-, 468 comments.
- intel-wassim-2026-10-18.json (3,694 bytes, 2026-10-18): one full post pull of @wassimyounes_, a reel published 2026-10-17, "Claude investigates a decades-old cryptography mystery, DeepSeek updates its coding model, and OpenCode discloses..." news roundup, reel shortcode Dem7ytJtNDg.

Relationship to the covered corpus: NEWLY INVENTORIED, with one post-level exception. Spot check in this pass: the intel-watch media IDs (18113378567023789 and the other three) and the "DISCOUNTS METHOD / Part 344" subject return 0 corpus records, and the Aria reel DenBA33S0G- is neither a corpus item_key nor in the IG seen index. The Wassim reel Dem7ytJtNDg is the exception: it is a corpus item_key and appears once in the IG seen index, and the same post is also held as a raw post JSON in the M9 big-pull raw-b1 directory. The three follow-up files themselves were named in no lane file.

## M12. scratch-nfl-sweep, 2026-09-28 (X and GitHub lanes)

Where: ~/workspace/scratch-nfl-sweep/
Verified count: 23 files, 6,896,232 bytes total, all dated 2026-09-28. A GitHub repo sweep for NFL and sports tooling, run 2026-09-28. Despite the directory name, the content is GitHub search output, not X posts.

Contents:
- repos-p1.json through repos-p10.json: 10 GitHub search API response files (about 640 KB each), each with total_count 23,941, incomplete_results, and 100 items. That is 1,000 repo search-result entries across the 10 pages. Correction to the completeness audit: the audit described these as "30 repo entries total"; the files actually hold 100 items each, 1,000 total, and this verified count governs. First item of page 1: levine26/nfl-forecast-model.
- keepers-all.json (202,844 bytes): a list of 895 keeper entries, all 895 with unique full_name values. Each entry is a compact repo record: full_name, stars, pushed date, language, license, fork flag, description, size_kb. Three samples: nflverse/nfldata (364 stars, R, "NFL Data (by Lee Sharpe)"); sportsdataverse/sportsdataverse-py (118 stars, Python, MIT); sportsdataverse/sportsdataverse-js (86 stars, TypeScript, MIT, multi-league data retrieval).
- keepers1-5.json (104,519 bytes): 463 keeper entries in the same compact format, the keepers from the first five search pages, a subset of keepers-all.
- shortlist.json (162,281 bytes): 701 entries in the same format; all 701 full_names also appear in keepers-all, so the shortlist is a filtered cut of the keepers.
- err-p1.txt through err-p10.txt: 10 empty error sidecars (0 bytes each).

Relationship to the covered corpus: NEWLY INVENTORIED. Spot check in this pass: of the 895 keeper repo names, only 3 are mentioned anywhere in lane-github.md, and the sweep itself is named in no lane file. The keepers are raw search-and-filter output (no dossiers, no verdicts), so even the 3 overlapping names are covered elsewhere only as corpus-surfaced repos, not from this pull. The companion working set for this sweep is nfl-deep-dive (M19 below).

## M19. Two small research sets (X lane family)

### x-voice-study-2026-11-01

Where: ~/workspace/x-voice-study-2026-11-01/
Verified count: 2 files, 38,960 bytes total, dated 2026-11-01.
- SAMPLES.md (30,617 bytes): verbatim samples of Garrett own writing. Header states the pull: read-only from Garrett own Facebook timeline via the Facebook connector on 2026-11-01, 240 of his posts (2016 to 2026), 106 with text; 26 samples (S1 to S26) are reproduced with source URLs and a "what it teaches" note each.
- HOW-HE-WRITES.md (8,343 bytes): the distillation, a voice analysis grounded in those 26 samples (reader-first openings, feeling stated in short plain words, one concrete image doing the work of adjectives, burst rhythm, punctuation and emoji habits, dry self-deprecating humor).
Note on sourcing: the completeness audit described this set as a study of Garrett X writing voice. The files themselves state the samples come from his Facebook timeline, not X; the study is the voice reference the X and social operation writes from. This description follows the files.

### nfl-deep-dive

Where: ~/workspace/nfl-deep-dive/
Verified count: 8 files, 77,160 bytes total, dated 2026-09-28. The second pass over the M12 scratch-nfl-sweep, ordered the same day ("double-check the morning sweep, go deeper").
- README.md (1,381 bytes): the index and corrections summary.
- completeness-audit.md (13,966 bytes): 6 re-cut searches covering 1,094 repos; 30 class-(a) misses and 34 marginals the first pass could not see (recency bias and the GitHub 1,000-result cap).
- keeper-deep-passes.md (17,173 bytes): one level deeper on all 10 top keepers, with core file paths, extracted implementation detail, the single most portable idea for GSE per keeper, and 4 corrections to first-pass labels.
- orchestration-index.md (11,521 bytes): keeper by GSE lane by build directive by license gate, with a corrections log.
- teardown-pydfs-lineup-optimizer.md (12,601 bytes): full method teardown of the canonical open DFS optimizer against GSE own fantasy stack.
- teardown-dojzero.md (9,246 bytes): agentscope-ai/DojoZero teardown (companion to the DojoZero clone, audit item M17).
- teardown-pgatour-ai.md (6,596 bytes): verdict REAL, no license, method-only.
- teardown-nfl-simulator-method.md (4,676 bytes): dgrifka/nfl_simulator deserve-to-win math pipeline and its reproducibility protocol.

Relationship to the covered corpus: NEWLY INVENTORIED. Neither directory is named in any lane file. Spot checks in this pass: DojoZero, nfl-simulator, and pgatour return 0 mentions in lane-github.md (the DojoZero clone itself is audit item M17, also missed); pydfs-lineup-optimizer appears once in lane-github, through the dk-dfs-library code-clone class, not from this teardown. The voice study is a document set, not corpus material; nothing in it was ever converted to corpus records.

## M21. creator-intel work product, single-creator pull 2026-09-25 (Instagram lane)

Where: ~/workspace/creator-intel/work/
Verified count: 21 files, 2,504,609 bytes total, dated 2026-09-25. The collected material of the Creator Intel Pipeline (per the README in ~/workspace/creator-intel/: pull every reel from a creator, transcribe, label topic, hook, structure, and CTA per sentence, chart patterns against engagement). The subject is one Instagram creator, @artem.novitckii, whose Jev reel Garrett flagged on 2026-09-25.

Enumeration by type (21 files):
- 8 JSON: reels.json plus 7 per-reel transcript JSONs.
- 8 M4A audio: artem-jev.m4a plus 7 per-reel audio files named by media ID.
- 2 MP4 video: artem-jev.mp4 (1,195,964 bytes) and artem-jev-full.mp4 (243,620 bytes), the flagged Jev reel in two cuts.
- 1 PNG: artem-frame.png (278,278 bytes), a frame capture from the Jev reel.
- 1 TXT: artem-jev-transcript.txt (11 bytes), holding only the stub line "[0.0-7.0] .", effectively an empty transcript for the flagged reel.
- 1 HTML: index.html (24,280 bytes), the chart dashboard, inside the creator subdirectory.

Layout: 5 files sit at work/ top level (the two mp4s, artem-jev.m4a, artem-frame.png, artem-jev-transcript.txt). The other 16 sit in work/artem.novitckii/: 7 reel audio files with a matching transcript JSON each, named by media ID (17893206966611015, 18091628141190458, 18101495849376197, 18102884482632115, 18113109427641384, 18476119000115659, 18621352966055816), plus reels.json and index.html.
- reels.json: a list of 7 reels with post_id, URL, and caption. The 7 reel shortcodes: DdsvOZTslHy (the Jev reel: "Comment JEV for the exact system + setup guide. Jev, the new AI model, analysed all of Hormozi reels and showed me which hooks actually work"), DdsiipcsxUK, DdrCJ8wsZsk, DdqW7M1srXV, DdqPIL1MwQq, DU8fVycjKdD, DTutIX_E5NK.
- Transcript JSONs hold language, duration, and timed segments. Honest state of the transcripts: only 2 of the 7 carry real content (17893206966611015 at 1,357 bytes, a 37.4-second reel whose transcript describes the Jev hook-analysis system itself; 18091628141190458 at 204 bytes). The other 5 are 51-byte stubs with no segments.

Relationship to the covered corpus: NEWLY INVENTORIED, entirely. Spot check in this pass: the only corpus record matching "artem" is a false positive (an @houstontips post about Artemis rovers, 2026-11-20 PM); no corpus record and no IG seen-index entry names @artem.novitckii or any of the 7 reel shortcodes. This whole-account pull, the first dated collection in the window (2026-09-25), was inventoried nowhere until now.

## Supplement summary

| Collection | Verified count | In the covered corpus? |
| --- | --- | --- |
| M2 intel-profile-watch (2026-10-14) | 22 files, 38,882 B; 6 post pulls, 5 media-understanding | No. Newly inventoried; the six posts appear nowhere in the corpus |
| M8 skeleton-pull-2026-11-06 | 55 files, 524,730 B; 4 lane docs, raw-ig 35 files, x-raw 16 files | Mixed. IG: the 24 dissected posts exist as stub records (author only, no title or verdict); the dossiers are new. X, repos, social-topic: newly inventoried |
| M9 big-pull-2026-11-02 | 101 files, 1,741,559 B; IG pool 152 codes, IG index 50, X index 101, X batches 100 items + 15 reserves | Mixed. IG pool content reached the corpus as inventory stubs (50 of 50 index codes, 151 of 152 pool codes); the raw pool files are new. X: only 22 of 101 index IDs match corpus keys exactly; the raw pool is new |
| M10 root ig-*.json scatter | 190 files, 764,148 B, 2026-09-28 to 2026-11-12 | No as a collection; only 16 of 172 filename shortcodes are corpus item_keys |
| M11 root intel follow-ups | 3 files, 20,531 B combined | No, except the Wassim reel Dem7ytJtNDg, which is a corpus item_key |
| M12 scratch-nfl-sweep (2026-09-28) | 23 files, 6,896,232 B; 895 keepers, 1,000 search items | No. Only 3 of 895 keeper repo names are mentioned in lane-github |
| M19 x-voice-study-2026-11-01 | 2 files, 38,960 B | No. Document set, never converted |
| M19 nfl-deep-dive (2026-09-28) | 8 files, 77,160 B | No. The teardowns and deep passes are new; one subject repo (pydfs-lineup-optimizer) is in lane-github through another source |
| M21 creator-intel/work (2026-09-25) | 21 files, 2,504,609 B; 7 reels indexed | No. Zero corpus records and zero seen-index entries for the creator |
