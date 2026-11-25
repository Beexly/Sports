# Completeness Audit: 60-Day Master Sweep (window 2026-09-25 to 2026-11-24)

Audit run: 2026-11-24 night. Question: did the four lane inventories (X, Instagram, books/PDFs, GitHub) miss anything in scope?

## MISSED

### M1. corpus-intelligence (GSE Intelligence Program, 2026-10-02) - books/papers lane
- Where: ~/workspace/corpus-intelligence/
- What: a full briefing program over the research paper corpus in the Sports docs tree, run 2026-10-02: 3,736 files, 16,472,730 bytes total. Contents: briefs/ 3,457 files (3,444 .brief.md paper briefs, 3,053 unique briefed documents after reader duplicates), chunks/ 130 files, deep/ 89 files (synthesis waves c03, c04, c09 with verified-claims, syntheses, challenges, buildable-systems), maps/ 11 files (c01 through c10 corpus maps), handoff/ 40 files (incl. gse-intelligence-program-2026-10-02.md, reasoning-depth-spec.md, HF open-models survey), intake/ 7 files, plus c04-status.md (300 of 300 c04 files briefed) and c09-filelist.txt (32,988 bytes).
- Coverage check: the string "corpus-intelligence" appears in none of the four lane files. Lane-books covers the library scan, extraction masters, the arXiv program (a separate tree in vendor/Sports/docs/arxiv-program), foundry Tier-B, the 603 OCR papers, and your_files PDFs. This Oct 2 briefing program is a distinct collection and is not inventoried anywhere in the sweep.

### M2. intel-profile-watch (2026-10-14) - Instagram lane
- Where: ~/workspace/intel-profile-watch/2026-10-14/
- What: an Instagram profile-watch pull dated 2026-10-14: 22 files, 38,882 bytes. 6 post pulls (post-1.json through post-6.json, with .err sidecars): AriaCodez x2, Wassim Younes x3, Carter Perez x1, full post JSON with comments and likes. 5 media-understanding files (mu-1.json through mu-5.json), 1 media item each with narrative summaries.
- Coverage check: the string "intel-profile-watch" appears in none of the four lane files, and the IG corpus feed holds 0 records with run_date 2026-10-14, so these pulls are not in the corpus either. The IG lane Source 4 covers the Oct 13-14 self-archive mining through the consolidated document, but this separate profile-watch directory is not named or counted anywhere in the sweep.

### M3. research-library (the book and PDF hunt work product, 2026-11-04 to 2026-11-07) - books/PDFs lane, with a GitHub component
- Where: ~/workspace/research-library/
- What: 1,118 files, 7,785,071,553 bytes. Holds 420 PDF files (2,816,293,362 bytes under pdfs/), 257 PNG, 90 JSON, 84 MD, 39 CSV, 22 R files. Documents include INDEX-BATCH-1/2/2B/3 and INDEX-MARKETING, GAP-HUNT-2026-11-05.md (13,537 bytes), HERMES-USE-CASES.md, lane files for deep books (lane-b-deep-books-2.md), patents and datasets (lane-c-patents2-datasets.md), and an SEO funnel lane, plus REPO-CATALOG.md (14,310 bytes, 21 github.com mentions).
- Coverage check: the string "research-library" appears in none of the four lane files. Lane-books inventories the separate full-library-2026-11-12 tree (218 PDFs); this Nov 4-7 collection of 420 PDFs is a different, larger tree and is not inventoried. This is also the work product of the research-library-book-and-pdf-hunt goal, whose own goal folder holds only GOAL.md.

### M4. research-pdfs-2026-10-30 (50 doctoral-grade papers) - books/PDFs lane
- Where: ~/workspace/research-pdfs-2026-10-30/
- What: 106 files, 117,172,491 bytes, all dated 2026-10-30: 50 PDF papers under pdfs/, 53 extracted text files under text/, dossiers.json, metadata.json, REPORT.md, dedupe and selection ID lists. REPORT.md states the order: 50 research PDFs, doctoral-grade provenance only, collected 2026-10-30.
- Coverage check: "research-pdfs" appears in no lane file; lane-books does not name this set. The 50 papers are not part of the library scan, the masters, the arXiv program, the foundry set, or the 603 as inventoried.

### M5. research-deep-wave2-2026-10-30 - books/PDFs lane
- Where: ~/workspace/research-deep-wave2-2026-10-30/
- What: 119 files, 275,318,496 bytes, dated 2026-10-30: 31 PDF papers under pdfs/, 50 dossier files under dossiers/, 33 text files, plus 00-SYNTHESIS.md, 01-CRITICAL-REGISTER.md, 02-NEW-PDF-INDEX.md, 03-GAP-AUDIT.md, 04-CRITIC-PASS-2.md.
- Coverage check: "research-deep-wave2" appears in no lane file. Not inventoried anywhere in the sweep.

### M6. eng-mine (October mining operation, 2026-10-03 to 2026-10-05) - books/papers lane
- Where: ~/workspace/eng-mine/
- What: 12,439 files, about 5.96 GB (includes a large Drive inventory pull). In-scope content: 361 PDF files, 445 JSONL files (knowledge/ mind_knowledge shards, distilled/ wave shards c01-c08, drive-inventory/, eq-extract/), 4,890 MD and 2,281 TXT extraction outputs, produced by agents_extract.py, fulldepth_extract.py, compintel_deep_extract.py, dataassets_inventory.py over the arXiv sweep corpus, the comp-intel feed, and Garrett Drive inventory.
- Coverage check: "eng-mine" appears in no lane file. Lane-books covers the later extraction-mandate program (2026-11-10) and foundry Tier-B; this earlier October extraction program is not inventoried. Some of its source corpora (arXiv sweep, comp-intel) are covered elsewhere, but the eng-mine outputs themselves are not counted anywhere in the sweep.

### M7. repo-batch-2026-11-07 (S150 repo batch review) - GitHub lane
- Where: ~/workspace/repo-batch-2026-11-07/
- What: 7 files, 91,316 bytes, dated 2026-11-07 to 2026-11-08: REVIEW.md plus cluster-a.md through cluster-f.md holding full dossiers on 34 GitHub repos, each verified at source (GitHub API facts plus README read) per the review header. Named finds include Orkas-AI/Orkas, BotHarness/DeepSeekBot, milind-soni/OpenMausBot.
- Coverage check: "repo-batch" appears in no lane file. Lane-github built its 469 from the sweep corpus, gse-repo-intel dossiers, the pinned dossier, standalone dissections, clones, and installed tools; this 34-repo hands-on review batch is not among its sources. Individual repos may coincide with corpus entries, but the batch dossiers are uninventoried.

### M8. skeleton-pull-2026-11-06 - X, Instagram, and GitHub lanes
- Where: ~/workspace/skeleton-pull-2026-11-06/
- What: 55 files, 524,730 bytes, dated 2026-11-06 to 2026-11-07: lane documents ig-lane.md, x-lane.md, repos-lane.md, social-topic-lane.md (231,025 bytes of MD total), raw-ig/ with 35 files, x-raw/ with 16 files.
- Coverage check: "skeleton-pull" appears in no lane file. The pull raw lanes and lane documents are not inventoried in lane-x, lane-instagram, or lane-github.

### M9. big-pull-2026-11-02 raw pool - X and Instagram lanes
- Where: ~/workspace/big-pull-2026-11-02/
- What: 101 files, 1,741,559 bytes, dated 2026-11-02: ig-batch-1 to 5.json, ig-pool.json, ig-pool-v2.json, ig-selection.json, ig-index.json (50 entries), x-batch JSONs, parts/ (ig-b1 to b5.md, x-b1 to b4.md), raw/, raw-b1/, raw-b2/ directories, 31 .err sidecars.
- Coverage check: lane-x inventories big-pull-2026-11-04 (Round 2) but not this Nov 2 tree; "big-pull-2026-11-02" appears in no lane file. The documents built from this pool (the Nov 2 IG documented-50 and the X 100-documented) are covered in the lanes, but the raw pool itself is not inventoried.

### M10. Workspace-root Instagram raw pull scatter - Instagram lane
- Where: ~/workspace/ root level, files ig-*.json
- What: 190 JSON files, 764,148 bytes total, file dates spanning 2026-09-28 to 2026-11-12: 123 ig-post-<code>.json, 28 ig-mu-<code>.json (media understanding), 12 ig-shared-<code>.json, 8 ig-ref-* (profile and posts pulls), 5 ig-comments-*.json, 4 ig-intel-*.json, 3 ig-reel-*.json, 2 ig-marc-*.json, plus ig-media, ig-enriched, and 3 ig-dd*.json files.
- Coverage check: lane-instagram names none of these root files (0 matches for its file pattern). The dossiers built from many of them (the Oct 13 notation dossiers, register dissections, the Oct 27 sweep) are covered as documents in lane-instagram Source 4, but the raw pull files themselves are not inventoried as a collection.

### M11. Root intel follow-up files - Instagram lane
- Where: ~/workspace/intel-watch-2026-10-11.json (14,730 bytes, 2026-10-11), ~/workspace/intel-aria-2026-10-18.json (2,107 bytes, 2026-10-18), ~/workspace/intel-wassim-2026-10-18.json (3,694 bytes, 2026-10-18)
- What: three standalone Instagram intel pulls, the same family as M2 (AriaCodez and Wassim Younes are two of the three authors in the Oct 14 profile watch).
- Coverage check: none of the three filenames appears in any lane file.

### M12. scratch-nfl-sweep (2026-09-28) - X and GitHub lanes
- Where: ~/workspace/scratch-nfl-sweep/
- What: 23 files, 6,896,232 bytes, dated 2026-09-28: keepers-all.json (202,844 bytes, 895 keeper entries), keepers1-5.json, repos-p1.json through repos-p10.json (30 repo entries total), 10 err-p*.txt files.
- Coverage check: "scratch-nfl-sweep" appears in no lane file.

### M13. arxiv-ledgers-2026-09-25 - books/papers lane
- Where: ~/workspace/arxiv-ledgers-2026-09-25/
- What: 8 files, 174,306 bytes, dated 2026-09-26: 7 arXiv paper dossier MDs (IDs 2601.14727, 2605.23597, 2607.00164, 2609.01337, 2609.07617, 2609.22497, 2609.23158) plus tracker-fragment.jsonl.
- Coverage check: "arxiv-ledgers" appears in no lane file. Lane-books covers the arXiv program tree in the Sports checkout (dossiers dated 2026-09-21 and its trackers); this separate Sep 25-26 root set is not named.

### M14. stealth-intel-upgrade-2026-11-06 - books/papers lane
- Where: ~/workspace/stealth-intel-upgrade-2026-11-06/
- What: 3 files, 77,098 bytes, dated 2026-11-06: arxiv-papers.md, books-pdfs.md, datasets.md, an upgrade research set naming papers, books/PDFs, and datasets.
- Coverage check: "stealth-intel" appears in no lane file.

### M15. dfs-training-data-hunt (2026-11-08) - books/PDFs lane, with a GitHub component
- Where: ~/workspace/dfs-training-data-hunt/
- What: 4,750 files, 326,008,651 bytes, all dated 2026-11-08. The library/ subtree holds 35 files: 16 research PDFs under library/pdfs/ (arXiv papers 1906.01760, 1802.00998, 2409.04889, 2403.14769, 2305.10262, 1906.11373, 2311.03490, 2406.16171, 2407.08508, 1601.04203, 2207.13747, an SSAC 2021 paper, the Newell 2017 and Selig 2018 theses, Think Stats 2, and BDA3 Gelman), text extracts under library/text/, MANIFEST.md and download logs. Lane documents: lane1-core-datasets.md, lane2-market-context.md, lane3-books-research.md, lane4-model-artifacts.md, S1/S2/S3 specs. A repos/ subtree holds 4 cloned repos (see Hunt 4 in CHECKED-CLEAN notes and M17 if confirmed absent from lane-github).
- Coverage check: "dfs-training-data-hunt" appears in none of the four lane files (0 matches in each).

### M16. user/files research PDFs - books/PDFs lane
- Where: ~/workspace/user/files/
- What: 4 PDF files handed over by Garrett, all with mtimes inside the window: The_Probabilistic_Relevance_Framework_BM25_and_Bey.pdf, PostHog_516325_Executive_HogQL_and_CopilotKit_OpenDots_Spaces.pdf, GSE_GSI_SEO_WCAG22_and_Hybrid_Cloud_Audit_2026_11_06.pdf, Unified_Quantitative_NFL_Projection_Architecture.pdf.
- Coverage check: lane-books Source 6 inventories only ~/workspace/your_files/ (5 PDFs). The separate ~/workspace/user/files/ directory is not named in any lane file.

### M17. Cloned repos absent from lane-github (clone hunt, origins read from .git/config) - GitHub lane
82 .git trees found under ~/workspace (maxdepth 4, vendor and node_modules excluded). Most are Beexly/Sports or Beexly/agent-bus worktrees, which lane-github covers as Garrett own repos. The following third-party clones have 0 mentions in lane-github.md:
- browser-use/jev-ultrafast at ~/workspace/jev-ultrafast (1,980 files, 68,302,113 bytes, checkout dates 2026-09-24 to 2026-09-25)
- agentscope-ai/DojoZero at ~/workspace/dojozero-teardown (369 files, 8,129,809 bytes, 2026-09-28; the tree carries a teardown REPORT.md)
- Shubhamsaboo/awesome-llm-apps at ~/workspace/awesome-apps-gse/awesome-llm-apps (tree 1,977 files, 161,853,719 bytes, 2026-09-29)
- XiaomiMiMo/verl at ~/workspace/mimo-verl (1,332 files, 15,063,600 bytes, 2026-10-02)
- CopilotKit/OpenDots at ~/workspace/opendots (90,240 files including dependencies, 815,798,234 bytes, 2026-10-06 to 2026-11-08)
- strelov1/freehire-mcp and strelov1/freehire-cli at ~/workspace/tests/freehire/ (tree 4,660 files, 120,029,845 bytes, 2026-10-30)
- jrakestr/nfl-edge and bpattypick/dfs_opto at ~/workspace/dk-dfs-sims-deepseek/repos/ (parent tree 1,252 files, 42,214,383 bytes, material through 2026-11-07; the parent also holds DeepSeek sim research docs including DS-4-github-repos.md, none of it named in any lane file)
- JoasASantos/REA-Prompts at ~/workspace/recon-stack/REA-Prompts (the rest of recon-stack, katana, nuclei, subfinder, sherlock, morluto/rea, IS in lane-github; REA-Prompts is not)
- greerreNFL/nfeloml and kv1514/Arbitrage-Engine at ~/workspace/dfs-training-data-hunt/repos/ (part of M15; the third clone there, sportsdataverse/sportsdataverse-py, IS mentioned once in lane-github, and the fourth directory, NFL-DFS-Tools, holds only CLONE-ATTEMPT-FAILED.md, no repo)
- The launches-2026-11-10 batch clones in M18 below.

### M18. launches-2026-11-10 repo batches 2 and 3 - GitHub lane
- Where: ~/workspace/launches-2026-11-10/ (whole tree 73,898 files, 2,505,681,739 bytes including dependency trees, dates 2026-11-06 to 2026-11-11)
- What: repos-batch-2/ holds DOSSIER.md plus clones OpenRaiser/PaperFit, River-Du/PeckTeX, csukingzq/dsh-pdf-translator; repos-batch-3/ holds DOSSIER.md plus clones Huoyuuu/zotero-ai-latex, SSD-new/LaTexVision. Sibling directories hold clones ProjectPhysX/FluidX3D (fluidx3d/repo), milind-soni/OpenMausBot (openmausbot/repo, the same repo dossiered in M7), and tontoko/jev-browser (jev-browser/src). The freeaskinternet, openscreen, and lima directories in the same tree hold only DOSSIER.md and prompt files, no clones.
- Coverage check: "launches-2026-11-10" and each of these owner/repo strings have 0 mentions in lane-github.md. This is a second and third repo review batch, sibling to the Nov 7 batch in M7, and neither batch is inventoried.

### M19. Two small X research sets - X lane
- ~/workspace/x-voice-study-2026-11-01/: 2 files, 38,960 bytes, dated 2026-11-01: HOW-HE-WRITES.md and SAMPLES.md, a study of Garrett own X writing voice built from his posts. X-derived material, named in no lane file.
- ~/workspace/nfl-deep-dive/: 8 files, 77,160 bytes, dated 2026-09-28: README.md, completeness-audit.md, keeper-deep-passes.md, orchestration-index.md, teardown-dojzero.md (companion to the DojoZero clone in M17), teardown-nfl-simulator-method.md, and related notes. Companion working set to the scratch-nfl-sweep in M12; named in no lane file.

### M20. dk-dfs-library - books/PDFs lane
- Where: ~/workspace/dk-dfs-library/
- What: 228 files, 19,210,158 bytes, dated 2026-11-07 to 2026-11-11: 9 PDF papers (5 under pdfs/: Getty et al 2018, Haugh and Singal 2019, Hunter Vielma Zaman arXiv 1604.01455, Mahoney 2023 arXiv 2309.15253, Mbeledogu 2023 SSAC), 7 paper dossiers under dossiers/, text extracts, MANIFEST.md, and a code/ subtree.
- Coverage check: "dk-dfs-library" appears in no lane file. Lane-github does carry the library 3 code clones (DimaKudosh/pydfs-lineup-optimizer, BenBrostoff/draftfast, drmbeledogu/RobustDFS, 1 mention each), but the library PDFs, dossiers, and texts are not inventoried in lane-books. One paper (Newell 2017) overlaps M15, held there in full and here as a partial dossier.

### M21. creator-intel work product (single-creator IG pull, 2026-09-25) - Instagram lane
- Where: ~/workspace/creator-intel/work/
- What: the tree ~/workspace/creator-intel/ is 6,805 files and 616,063,949 bytes, but nearly all of it is the pipeline .venv and code. The collected material is work/: 21 files holding a whole-account reverse-engineering pull of one Instagram creator, @artem.novitckii (reel audio .m4a files, per-reel transcript JSONs, downloaded mp4 reels including artem-jev.mp4 and artem-jev-full.mp4, frame captures, and transcripts), pulled 2026-09-25 per the README.
- Coverage check: "creator-intel" appears in no lane file, and this whole-account pull is not among lane-instagram Source 4 collections.

## CHECKED-CLEAN

- goals/research-library-book-and-pdf-hunt/ (Hunt 1): holds only GOAL.md (493 bytes, dated 2026-11-05) and empty agent_notes, briefs, crons, files, hidden_files directories plus an empty references/spaces directory. It is a goal definition with no collected material, so there is nothing in scope for it to add to any lane. (Its work product exists, but under ~/workspace/research-library/, which is M3.)
- Hunt 6, known side collections, all confirmed covered: the official X archive zip (51,805,782 bytes) in lane-x section 5; X engagement Round 1 X-SWEEP-150 (122 kept) and Round 2 X-SWEEP-200 (200 kept) in lane-x section 5; the X self-DM extraction (193 resolved saves) in lane-x section 5; the IG Nov 2 self-DM mining report in lane-instagram Source 4; IG-SWEEP-2026-10-27.md plus its 68-file raw collection in lane-instagram Source 4.
- Hunt 2, JSONL sweep: 2,271 JSONL files exist outside sweep-ingestion after pruning vendor, node_modules, and the covered extraction and library trees. The large groups are Sports repo worktree copies (scratch/, _scratch/, ci-diag-scratch/, friday-prepack-audit/, agy-verify, gse-build, qa-repo, sports-merge, sports-docs, ds-lane2-work, ds-lane3-work, each carrying the same repo docs and data JSONL), not sweep collections. x-intel-build/ (23 JSONL) and x-intel-build2/ (51 JSONL) are the 2026-10-15/16 build machinery for the x-intel ingestion that lane-x section 5 covers through its ingestion notes; their JSONL are signal census shadow ledgers, engine-internal records, not collected X items. The remaining JSONL groups (tests, tools, plan-v4-build, second-pass, equation-retrieval-build, wire-masters, lima-pilot, gse-rl and similar) are build, test, or engine trees. The genuinely uninventoried record-bearing trees found by this hunt are the ones listed in MISSED (eng-mine in M6, agent-bus-corpus arxiv copy below).
- arxiv-sweep/ (146 JSONL, batches and master) and its copy inside agent-bus-corpus/research/arxiv-sweep/ (including 4 fulltext PDFs): the material is dated 2026-09-21, before the window, and lane-books names arxiv-sweep in its arXiv program coverage. The Oct 2, 2026 log records the pair delivered as zips (corpus-intelligence 3,728 files, arxiv-sweep 1,374 files). Covered; the corpus-intelligence half of that pair is M1 because the lane files never name the local tree.
- comp-intel/ (3,227 files, 305,780,380 bytes, 2026-10-03): competitor website research (MASTER_MATRIX, blueprint, Wayback and API page captures). It is not an X, Instagram, book, PDF, or GitHub collection, so it sits outside the sweep five scopes; its own origin repo, Beexly/gse-competitive-intel, IS in lane-github. Its feed into eng-mine is part of M6.
- gse-intelligence-build/ (11,862 files, 2026-10-02): Garrett own engine code build tree, not a collection. Out of scope.
- Consolidation working papers: sweep-history-2026-11-11/ (7 files, lane raw sets for X intel, X For You, Instagram, other lanes and chats, plus a SiriusXM lane that is out of scope), ig-consolidation-work/ (15 files, index TSVs and parts behind the covered INSTAGRAM-ALL-SWEEPS-CONSOLIDATED), research-consolidation-work/ (3 files, X extract working parts). These restate collections the lanes already inventory; no new items were found in them.
- sweep-catalog-working/ (10 files): dated 2026-09-24, one day before the window opens. Pre-window.
- patent-mining/are-patent-ideas-2026-09-29.md (1 file, 25,658 bytes): an ideas memo, not a collected PDF or book set. Out of scope as a collection.
- brev-research/ (5 files, 2026-09-25): Brev platform and skills research, outside the five scopes.
- agy-claude-pull/: Claude chat exports with May and June 2026 dates in their filenames. Pre-window.
- google-ultra-sweep-2026-11-06.md (9,356 bytes): a sweep of Google product surfaces for GSE gains and credits, account research rather than any of the five scopes.
- Hunt 3, PDF sweep: 2,885 PDF files carry mtimes inside the window. Covered groups: extraction-mandate-2026-11-10 tree (1,185 in hermes-takeover plus 85 in extraction-output; lane-books extraction sources including the 603 closeout), full-library-2026-11-12/library (218, covered), your_files (2 of the covered 5 fall in the mtime window). Repo-copy groups: qa-repo/docs, gse-build/docs, ds-lane2-work/docs, agy-verify/docs (98 each, identical Sports repo docs sets) and the 8-per-worktree sets across scratch, _scratch, ci-diag-scratch, and friday-prepack trees are Sports repo content, not collections. Out-of-scope groups: goals/autonomous-revenue-engine print packs (21 PDFs, Garrett own printable products), the analytics goal SiriusXM transcript PDFs (13, audio lane, out of scope), agy-grind email-attachment PDFs (4, Charcuterie client files and a lineup card). Backing-material groups inside covered sweep trees: x-for-you-sweep/raw (48 PDFs) and ig-for-you-sweep/raw/2026-10-30-deepmath/pdfs (5 arXiv PDFs) sit inside the raw run directories the lanes already point to. The launches-2026-11-10 fixture PDFs (5) sit inside the M18 clone. Every other PDF group in the window is a MISSED item above (research-library, research-pdfs-2026-10-30, research-deep-wave2, eng-mine, dfs-training-data-hunt, dk-dfs-library, user/files).
- Hunt 4, clone sweep: 82 .git trees at maxdepth 4 plus a deeper pass over goals, your_files, tools, and repos paths that found nothing new. Covered: averygan/reclip and stablyai/orca (tools/), projectdiscovery/katana, nuclei, subfinder, sherlock-project/sherlock, morluto/rea (recon-stack; only REA-Prompts is missing, see M17), MemPalace/mempalace, the three dk-dfs-library code clones, sportsdataverse/sportsdataverse-py, Beexly/autonomous-revenue-engine, Beexly/gse-competitive-intel, and all Beexly/Sports and Beexly/agent-bus worktrees (scratch, _scratch, ci-diag-scratch, friday-prepack-audit, sports-merge, sports-docs, gse-build, qa-repo, agy-verify, plan-v4-build, mcp-bridge/bus-mirror, build/kit-lead, repos/autonomous-revenue-engine, agent-bus-corpus). Installed tools under ~/workspace/tools/ (katana, nuclei, subfinder, trufflehog, gitleaks, reclip, recordly) match lane-github installed-tool source class. NO-ORIGIN scratch worktrees are local Sports working copies.
- Pre-window trees confirmed by file dates and excluded: wiring-wave2 (2026-09-23), improve-ledger-work (2026-09-22), gse-lab (2026-09-21), dfs-research (2026-09-13, a single verify entry).
- Daily-log confirmations (Hunt 5): the 2026-10-01 Instagram creator/competitor sweep (about 40 accounts, landed in the Sports repo at docs/research/2026-10-01/ig-sweep/) is covered in lane-instagram Source 4. The 2026-10-02 repo-intel push (199 dossiers landed on Sports main under docs/research/2026-10-02/repo-intel/) matches lane-github gse-repo-intel dossier source. An October log line flagging unclassified directories (mimo-verl, wiring-wave2, improve-ledger-work, gse-lab, nfl-deep-dive, dfs-research) was chased item by item: mimo-verl is M17, nfl-deep-dive is M19, the rest are pre-window or out of scope as noted above. No other log-named in-scope collection in the window failed to resolve to either a lane source or a MISSED item.
- pdf-hunt-2026-11-02/: an empty directory (0 files). Nothing to inventory.

## METHOD NOTES

- Lane coverage was established by reading each lane file source sections, then verifying name absence with grep across all four lane files for every candidate (each MISSED item above had 0 mentions under its directory name and, where applicable, under its repo or file names).
- Counts come from find, wc, du, ls, and JSON parses run this pass; nothing is estimated. Byte sizes are du -sb tree totals unless a file size is stated.
- Clone origins were read as plain text from each tree .git/config file; no git commands were run inside third-party trees, and nothing was executed, built, or checked out.
- Window membership was judged by file dates (mtimes and dated directory names) against 2026-09-25 to 2026-11-24.
- The first (dead) attempt at this audit wrote nothing; this run created the file first and appended each finding as it was confirmed, per the re-run brief.
- Known limit: the .git hunt ran to maxdepth 4 from ~/workspace plus a deeper targeted pass over goals, your_files, tools, and repos paths. A clone buried deeper inside another tree (for example inside extraction-mandate or a goal hidden_files folder) could escape both passes.

