# Lane inventory: Books / PDFs / papers
## 60-day master sweep, window 2026-09-25 to 2026-11-24
## Compiled 2026-11-24. Every count below was produced by reading or counting the files on this machine (wc, grep, find, python json parses), not copied from a brief.

## Headline counts (verified)

- Full library scan (2026-11-12): 218 library PDF files acquired, 204 unique by sha256, 190 in scope to deep-read, 68 library books deep-read and verified at 1,042,957 lines, plus the books-38 set read complete at 38 of 38 items and 89,610 lines. 122 in-scope library books not yet deep-read.
- Extraction masters (2026-11-10): EQUATIONS-MASTER.jsonl = 940,102 rows, 468,211,399 bytes. SITUATIONAL-MASTER.jsonl = 102,082 rows, 58,686,423 bytes.
- arXiv program (state directory in the Sports checkout): 1,511 dossier files in arxiv-deep (count verified by find). Ledger tracker (750 set): 1,251 records = 1,203 ADAPT + 48 ADOPT + 0 REJECT. Full ledger tracker: 607 records = 342 ADAPT + 23 ADOPT + 145 REJECT + 97 with no verdict field.
- Foundry Tier-B extraction (local records, ~/workspace/motif-foundry/): 222 artifact files on disk = 201 content artifacts + 21 refusal artifacts. Total primitives across all artifacts = 6,991 (counted by parsing every artifact JSON).
- 603 OCR papers (2026-11-11/12): 603 records in ocr_by_paper.jsonl, 40,879,580 bytes, 11,781 pages. Quality census: 494 clean, 99 mixed, 10 damaged.
- Other PDFs in ~/workspace/your_files/: 5 PDF files total (one is a symlink into a goal folder). Mission deck and grants material exists as HTML and Google Doc text extracts, no PDFs.

---

## Source 1: The full library scan

Location: ~/workspace/full-library-2026-11-12/ (PROGRESS.md, SCAN-LOCATIONS.md, library/, text/, books-38/, indra-full/, reviews-library/, reviews-38/). Program ran 2026-11-12 and was stopped by Garrett's order at 09:47 CT that day.

What it is: a cover-to-cover deep-read program over Garrett's book library. Original PDFs sit in library/ in five subfolders (books-a-sports, books-b-medical, books-c-systems, books-d-models, books-must-have). Extracted text of every PDF sits in text/ (218 files, about 237.9M chars, 82,610 pages per SCAN-LOCATIONS.md). Per-file hashes, page counts and char counts are in extraction-index.json; the Drive manifest is library-manifest.json.

Verified counts (recounted this pass):
- 218 PDF files on disk in library/ (find count: 218). 218 extracted text files in text/ (find count: 218). 38 files in books-38/ (ls count: 38).
- 204 unique books by sha256; 13 duplicate groups (14 extra files, cross-folder copies). Per PROGRESS.md.
- 213 files have a text layer; 5 are image scans with no text layer: Halmos (Measure Theory), Tolman (Purposive Behavior), Hull (Principles of Behavior), Wiener (Human Use of Human Beings), Dixon and Coles 1997. MinerU OCR texts of the same books exist in books-38/, and clean Indra re-OCR copies sit in indra-full/ (5 markdown files).
- Scope: 190 library books to deep-read plus the 38-set. 13 library books were already covered via their books-38 copies.
- Deep-read verified total: 68 library books, 1,042,957 lines. Recomputed this pass by summing lines_covered over all 68 records in reviews-library/lane-*.jsonl (merged lane files only, lane-28 part files excluded as duplicates): the sum is exactly 1,042,957.
- books-38: 38 of 38 items, 89,610 lines, zero unread (lanes A to D: 17,835 + 19,588 + 29,854 + 22,333 lines).

### The 68 deep-read library books (from reviews-library records, with lines covered of lines total)

1. OpenStax, Anatomy and Physiology (2013) - 59,005 / 59,005 (lane-01)
2. Laplace, Philosophical Essay on Probabilities (1814) - 8,700 / 8,700 (lane-02)
3. Benezet, Three Years of Football at Dartmouth (1904) - 9,294 / 9,294 (lane-02)
4. Clemente (ed.), Training Load, Well-Being and Readiness volume, MDPI (2022) - 5,201 / 5,201 (lane-02)
5. Rockne, The Four Winners (1925) - 8,359 / 8,359 (lane-02)
6. Fujii, Machine Learning in Sports, Springer (2025) - 5,993 / 5,993 (lane-02)
7. NCAA Official Football Guide, Rules and Record Book (1922) - 24,592 / 24,592 (lane-04)
8. Mavroudis and Ciobica (eds.), Traumatic Brain Injury: Recent Advances and Challenges (2025) - 8,424 / 8,424 (lane-06)
9. Barroso, Holzle and Ranganathan, The Datacenter as a Computer, 3e (2018) - 7,407 / 7,407 (lane-06)
10. Rockne, Coaching: The Way of the Winner (1925) - 9,722 / 9,722 (lane-06)
11. Reed, Football for Public and Player (1913) - 10,282 / 10,282 (lane-06)
12. Stagg, Touchdown (1927) - 10,410 / 10,410 (lane-06)
13. Camp and Deland, Football (1896) - 19,913 / 19,913 (lane-07)
14. Spielman, Spectral and Algebraic Graph Theory (2023 draft) - 18,544 / 18,544 (lane-07)
15. Goncalves, Bravo and Folgado (eds.), Training Methods, Sports Performance and Health volume, MDPI (2022) - 10,025 / 10,025 (lane-08)
16. Sherrington, The Integrative Action of the Nervous System (1906) - 15,772 / 15,772 (lane-08)
17. Clemente and Sarmento (eds.), Fitness Assessment, Monitoring and Training in Team Sports volume, MDPI (2022) - 15,287 / 15,287 (lane-09)
18. Armstrong (ed.), Principles of Forecasting (2001) - 36,172 / 36,172 (lane-10)
19. Shalev-Shwartz and Ben-David, Understanding Machine Learning (2014) - 22,184 / 22,184 (lane-11)
20. Morters and Peres, Brownian Motion (2010) - 22,649 / 22,649 (lane-11)
21. Gelman et al., Bayesian Data Analysis, 3rd ed. (2013) - 34,692 / 34,692 (lane-12)
22. Congelio, Introduction to NFL Analytics with R (2023) - 13,830 / 13,830 (lane-13)
23. Nielsen, Neural Networks and Deep Learning (2015) - 9,182 / 9,182 (lane-13)
24. Edwards, Football Days (1916) - 13,868 / 13,868 (lane-13)
25. Bailis, Coordination Avoidance in Distributed Databases, dissertation (2015) - 9,161 / 9,161 (lane-13)
26. von Neumann and Morgenstern, Theory of Games and Economic Behavior (1944) - 46,010 / 46,010 (lane-14)
27. Pavlov, Conditioned Reflexes (1927) - 18,788 / 18,788 (lane-15)
28. Hopcroft and Ullman, Automata Theory, Languages and Computation (1979) - 20,128 / 20,128 (lane-15)
29. Easley and Kleinberg, Networks, Crowds, and Markets (2010) - 34,497 / 34,497 (lane-16; manifest said 34,498, final-line counting difference noted in PROGRESS.md)
30. Davis, Football: The American Intercollegiate Game (1911) - 20,322 / 20,322 (lane-17)
31. NASEM, Traumatic Brain Injury: A Roadmap for Accelerating Progress (2022) - 14,252 / 14,252 (lane-17)
32. Shumway and Stoffer, Time Series Analysis and Its Applications, 4e (2017) - 36,330 / 36,330 (lane-18)
33. Skinner, Science and Human Behavior (1953) - 18,743 / 18,743 (lane-19)
34. Rasmussen and Williams, Gaussian Processes for Machine Learning (2006) - 14,679 / 14,679 (lane-19)
35. Kochenderfer and Wheeler, Algorithms for Optimization, 2e - 31,822 / 31,822 (lane-20)
36. Cavanaugh, Inside Football (1919) - 10,741 / 10,741 (lane-21)
37. Bronstein et al., Geometric Deep Learning (2021) - 7,401 / 7,401 (lane-21)
38. Robinson, Webber and Eifrem, Graph Databases, 2e (2015) - 8,347 / 8,347 (lane-21)
39. Camp, Football Facts and Figures (1894) - 10,354 / 10,354 (lane-21)
40. Zhou (ed.), TBI: Neurobiology, Diagnosis and Treatment (2019) - 8,065 / 8,065 (lane-21)
41. Hatcher, Algebraic Topology (2002) - 27,787 / 27,787 (lane-22)
42. Shoham and Leyton-Brown, Multiagent Systems (2009) - 26,334 / 26,334 (lane-23; uncorrected manuscript, not the printed edition)
43. Devroye, Non-Uniform Random Variate Generation (1986) - 39,874 / 39,874 (lane-24; manifest said 39,873, final-line counting)
44. Williamson and Shmoys, The Design of Approximation Algorithms (2011) - 27,245 / 27,245 (lane-25)
45. Lattimore and Szepesvari, Bandit Algorithms (2020) - 31,385 / 31,385 (lane-26)
46. Agrawal (ed.), Brain Injury: Functional Aspects, Rehabilitation and Prevention (2012) - 10,838 / 10,838 (lane-27)
47. Oliveira and Brito (eds.), Wellness, Fitness and Performance Monitoring in Athletes volume, MDPI (2023) - 8,351 / 8,351 (lane-27)
48. Agarwal et al., Reinforcement Learning: Theory and Algorithms, working draft June 2026 - 12,204 / 12,204 (lane-27; cited as draft)
49. O'Neil et al., VA ESP report, Complications of Mild TBI (2013) - 2,476 / 2,476 (lane-28)
50. Fleuret, The Little Book of Deep Learning (2023) - 6,886 / 6,886 (lane-28)
51. Camp, Football Without a Coach (1920) - 5,232 / 5,232 (lane-28)
52. Lewis, A Primer of College Football (1896) - 5,400 / 5,400 (lane-28)
53. Shalev-Shwartz, Online Learning and Online Convex Optimization (2012) - 3,722 / 3,722 (lane-28)
54. Camp, American Football (1891) - 4,608 / 4,608 (lane-28)
55. Settles, Active Learning (2012) - 2,630 / 2,630 (lane-28)
56. NICE, Head Injury guideline NG232 (2023) - 3,458 / 3,458 (lane-28)
57. Kolmogorov, Foundations of the Theory of Probability (1933) - 2,953 / 2,953 (lane-28)
58. Luo, Understanding Diffusion Models (2022) - 1,501 / 1,501 (lane-28)
59. Kreps, I Heart Logs (2014) - 1,906 / 1,906 (lane-28)
60. Berry, The Forward Pass in Football (1921) - 1,253 / 1,253 (lane-28)
61. Camp, Football for the Spectator (1911) - 33 / 33 (lane-28; the file itself is 33 lines of boilerplate over blank pages, see NOT COVERED)
62. VA/DoD Clinical Practice Guideline, Post-Acute mTBI (2021) - 6,566 / 6,566 (lane-29)
63. Olson, The Logic of Collective Action (1965) - 7,824 / 7,824 (lane-29)
64. Tropp, An Introduction to Matrix Concentration Inequalities (2015) - 8,864 / 8,864 (lane-29)
65. Hazan, Introduction to Online Convex Optimization (2022) - 10,567 / 10,567 (lane-29)
66. Bach, Learning Theory from First Principles (2024) - 24,054 / 24,054 (lane-30)
67. Mohri, Rostamizadeh and Talwalkar, Foundations of Machine Learning, 2e (2018) - 24,742 / 24,742 (lane-31)
68. Levin, Peres and Wilmer, Markov Chains and Mixing Times, 2e (2017) - 25,117 / 25,117 (lane-32)

### The books-38 set (all 38 read, 89,610 lines, from reviews-38 records)

Lane A (2 records, 17,835 lines):
- James, The Principles of Psychology, Vol. 2 (1890)
- Tolman, Purposive Behavior in Animals and Men (1932)

Lane B (4 records, 19,588 lines):
- Galton, Natural Inheritance (1889)
- Hull, Principles of Behavior (1943)
- Knight, Risk, Uncertainty and Profit (1921)
- Wiener, The Human Use of Human Beings (1950)

Lane C (7 records, 29,854 lines):
- Dixon and Coles, Modelling Association Football Scores and Inefficiencies in the Football Betting Market, Applied Statistics 46(2), 1997
- Roper, Winning Football (1920)
- Daly, American Football (1921)
- Yost, Football for Player and Spectator (1905)
- Camp, The Book of College Sports (1900)
- Halmos, Measure Theory (1950)
- Spalding's Official Foot Ball Guide, 1915, ed. Walter Camp

Lane D (25 records, 22,333 lines): 24 patent documents plus one paper.
- Amazon US6029141, Customer Referral System
- Amazon US6266649, Item-to-Item Collaborative Filtering
- Better Collective US11681937, Real-Time Bet Win Probability
- Bprotocol US11107049, Exchanging and Evaluating Virtual Currency
- Catapult US10372975, Managing Mechanical Stress
- Google US8572075, Evaluating Search Scoring Functions
- Google US8938463, Implicit Feedback and Presentation Bias
- IBM US7483986, Self-Organizing Multi-Agent Topology
- Intel US11049031, Predict Sports Injuries
- Intellions US7330839, Dynamic Pricing
- MIT US7599876, Electronic Market Maker
- Microsoft US7664735, Search Diversity Ranking
- SAP US7437703, Enterprise Multi-Agent System
- Sony US11244457, Image Processing
- Sportzco US7715982, Monitoring Sports
- Stanford US6285999, PageRank
- Stats US12299852, Body Pose Tracking in Broadcast
- Stats US8482612, Location Tracking
- Stats LLC US12367244, Spatial Data Sports Predictions
- Weather Company US12025768, Airport Capacity Probabilistic
- Weather Company US12631787, Probabilistic Weather Scenarios
- Whoop US9743848, HRV with Sleep Detection
- Xsens US10222450, Inertial Tracking Position Aiding
- Yahoo US10967281, Fantasy Sports Data Analysis
- Thorp, The Kelly Criterion paper (2006)

---

## Source 2: The extraction masters

Location: /home/hatch/workspace/extraction-mandate-2026-11-10/extraction-output/. Built 2026-11-10 by the extraction mandate lanes (E1 to E6, P2 to P5, R1 to R5) and the final fold of 2026-11-10 about 14:33 CT, per that folder's PROGRESS.md.

Verified counts (wc -l and stat this pass):
- EQUATIONS-MASTER.jsonl: 940,102 rows; 468,211,399 bytes. Gzipped copy: 27,038,721 bytes. Pre-fold copy (EQUATIONS-MASTER.jsonl.PRE-FINAL-FOLD): 321,834,361 bytes.
- SITUATIONAL-MASTER.jsonl: 102,082 rows; 58,686,423 bytes. Gzipped copy: 9,322,674 bytes. Pre-fold copy (SITUATIONAL-MASTER.jsonl.PRE-FINAL-FOLD): 58,654,090 bytes.

What they contain: one JSON record per extracted item. Equation records carry book, author, year, source file path, md5, page, section, the equation text span, a description, domain tags and the producing lane. Situational records carry book, author, year, file, md5, page, a statement, a kind (for example theorem), the situation framing, domain tags and lane. The masters consolidate every lane output file in the same folder; the per-lane inputs and their row counts (wc -l this pass) are:

Equations inputs: equations-from-books-a 71,261; equations-from-books-b 1,438; equations-from-books-b2 38,156; equations-from-drive-books 3,415; equations-from-imagemath 76; equations-from-layout 38; equations-from-mind 6,555; equations-from-ocr 6; equations-from-papers 145,586; equations-from-pdfs 91,828; equations-from-programpapers 159,666; equations-from-reassembly 119,949; equations-from-repocode 664; equations-from-repos 702; equations-from-sportsdocs 5,803; equations-genuine-consolidated 4,708; p2a-equations 101,768; p2b-equations 215,926.

Situational inputs: situational-from-books-a 12,666; situational-from-books-b 1,189; situational-from-books-b2 35,641; situational-from-drive-books 1,662; situational-from-imagemath 50; situational-from-layout 148; situational-from-mind 18,839; situational-from-ocr 4; situational-from-papers 2,120; situational-from-papers-part2 869 (paper metadata, deliberately not folded); situational-from-pdfs 22,142; situational-from-reassembly 3,717; situational-from-repocode 117; situational-from-repos 104; situational-from-sportsdocs 3,712; p2a-situational 759 and p2b-situational 586 (paper metadata, deliberately not folded); situational-dossiers.jsonl 1,251 (the arXiv program dossiers, see Source 3).

Also in the folder: fold staging at extraction-output/recovery/ (7.5 GB, lanes A to F recovered material, not folded into the masters), chunk tally files, lane reports (lane-e1 to e6, lane-p1, p3, p4, lane-r1 to r5), and arxiv-unique-ids.json with 2,726 entries.

---

## Source 3: The arXiv program

State directory (found by workspace search): ~/workspace/vendor/Sports/docs/arxiv-program/research/2026-09-21/arxiv-program/state/, inside the Sports checkout. The research tree root is ~/workspace/vendor/Sports/docs/arxiv-program/research/2026-09-21/, which also holds drive-deep, full-tables, nextgenstats-profile, nfl-protocols, notes, whalelay-lab and wiring folders from the same 2026-09-21 research program. Working copies of the tracker also exist at ~/workspace/arxiv-second-pass/ledger-tracker-750.jsonl and ~/workspace/arxiv-sweep/ledger-tracker-750.jsonl.

Verified counts (find and python parses this pass):
- Dossier files: 1,511 markdown files in ~/workspace/vendor/Sports/docs/arxiv-program/research/2026-09-21/arxiv-deep/ (find count: 1,511, all files in that folder are .md). The prior audit figure of 1,511 arxiv-deep dossiers is confirmed against the files. 14 of the dossier filenames carry REJECT in the name.
- Ledger tracker, 750 set (state/ledger-tracker-750.jsonl): 1,251 records, all with verdicts: ADAPT 1,203, ADOPT 48, REJECT 0. This matches the consolidated dossier records in extraction-output/situational-dossiers.jsonl (1,251 rows, ADAPT 1,203, ADOPT 48, counted this pass).
- The arxiv-second-pass copy of the same tracker holds 1,252 records (ADAPT 1,204, ADOPT 48, all 1,252 IDs unique): one record more than the state copy.
- Full ledger tracker (state/ledger-tracker.jsonl): 607 records: ADAPT 342, ADOPT 23, REJECT 145, and 97 records with no verdict field.
- Other state files (wc -l): master.jsonl 865; manifest-500.jsonl 500; reserve-100.jsonl 97; fetch-queue.jsonl 432; fetch-queue2.jsonl 524; done-ids.txt 1,493 lines.
- Phase 2 material under arxiv-program/phase2/: 6 markdown files, including 2 quarantined dossiers (1028-google-research-football-rl-environment, 1029-node-classification-integrated-reject-option).

---

## Source 4: Foundry Tier-B extraction (Motif lane)

Local records: ~/workspace/motif-foundry/ (BRIEF.md with the gatekeeper contract, logs/verified.md, logs/motif_swarm.md, artifacts/, manifests/MANIFEST-BATCH-01.md through MANIFEST-BATCH-40.md). The lane ran 2026-11-14 to 2026-11-17 and landed on Sports branch motif/foundry-tierb-2026-11-14 per the parent record (201 books, 6,991 primitives, 204 remote files).

Verified from the local files this pass (parsed every artifact JSON):
- 222 artifact files in artifacts/.
- 201 artifacts carry extracted content: 199 with source_status COMPLETE, 1 with source_status FULL_TEXT (Garnett, Bayesian Optimization, book_id 623378888a8bcf05), 1 with no source_status field (Gray, Entropy and Information Theory, book_id 6e242c689b7979a1). Both of those two are logged as gatekeeper PASS in verified.md.
- Total primitives across all 222 artifacts: 6,991. The 199 COMPLETE-status artifacts alone hold 6,921; the FULL_TEXT and unfielded artifacts hold the remaining 70. This matches the landed figure of 6,991 primitives and 201 books exactly.
- 21 refusal artifacts: 18 INSUFFICIENT_SOURCE_ACCESS and 3 INSUFFICIENT_OCR (titles in the refusal list below).
- Log counts (grep this pass): logs/verified.md has 171 lines tagged VERIFIED and 20 tagged REFUSAL, plus a 34-row PASS table dated 2026-11-16. logs/motif_swarm.md has 227 COMPLETE lines and 23 REFUSAL lines covering 195 distinct book_ids in COMPLETE lines; the swarm log records more refusal events (23) than refusal artifacts on disk (21) because two swarm refusals (Tolman 1932, Hull 1943) were later superseded by completed extractions through the Indra and books-38 full texts, per the notes in verified.md.
- foundry.db in the motif-foundry folder is 0 bytes (an empty placeholder file, not a database).

### The 21 refusal records (from the artifact files, with status)

INSUFFICIENT_SOURCE_ACCESS (18, assigned file absent from the local library, no substitution made):
1. Pearl, Causality: Models, Reasoning, and Inference, 2nd ed. (2009)
2. Bertsekas, Dynamic Programming and Optimal Control, Vol. I, 4th ed. (2017)
3. Murphy, Probabilistic Machine Learning: An Introduction (2022)
4. Cover and Thomas, Elements of Information Theory, 2nd ed. (2006)
5. Wasserman, All of Statistics (2004)
6. Billingsley, Probability and Measure, Anniversary Edition (2012)
7. Goodfellow, Bengio and Courville, Deep Learning (2016)
8. Koller and Friedman, Probabilistic Graphical Models (2009)
9. Casella and Berger, Statistical Inference, 2nd ed. (2002)
10. Durrett, Probability: Theory and Examples, 5th ed. (2019)
11. Efron and Hastie, Computer Age Statistical Inference (2016)
12. Haigh, Taking Chances, 2nd ed. (2013)
13. Abu-Mostafa, Magdon-Ismail and Lin, Learning from Data (2012)
14. Nocedal and Wright, Numerical Optimization, 2nd ed. (2006)
15. Osborne and Rubinstein, A Course in Game Theory (1994)
16. Feller, An Introduction to Probability Theory and Its Applications, Vol. 1, 3rd ed. (1968)
17. Grimmett and Stirzaker, Probability and Random Processes, 3rd ed. (2001)
18. Ripley, Pattern Recognition and Neural Networks (1996)

INSUFFICIENT_OCR (3, image-only scans whose shipped text is front matter or form feeds only):
19. Galton, Natural Inheritance (1889): shipped text 3,316 bytes of Google Books front matter only; PDF is an image-only scan of 287 pages.
20. James, The Principles of Psychology, Vol. 2 (1890): shipped text 3,755 bytes of Google Books front matter only; 726-page image-only scan.
21. Camp, Football for the Spectator (1911): shipped text 3,099 bytes of Google Books front matter only; 70-page image-only scan; no books-38 or indra-full full text of this title on disk.

---

## Source 5: The 603 OCR papers closeout

Closeout document: ~/workspace/your_files/OCR-603-CLOSEOUT-2026-11-12.md. Working folder: ~/workspace/extraction-mandate-2026-11-10/ocr603-closeout/ (ocr_by_paper.jsonl, census.json, summary.json, problem-pages.jsonl, math-failures.jsonl, correctness-sample.md, five reviews-*.jsonl and reviews-*.md pairs, hf-math-shelf-check.md, gpu-package/). The OCR itself was a DeepSeek batch run by Hermes; all 603 papers were deep-reviewed on 2026-11-11/12.

Verified counts:
- ocr_by_paper.jsonl: 603 records (wc -l), 40,879,580 bytes, one record per paper with full OCR text and page markers, 11,781 pages, 39,468,802 characters inside page markers (per the closeout).
- Reviewed kind census (all 603, from the closeout): other methods (statistics, OR, general methods) 185; equations and pure math 163; methods, machine learning 82; feelings and psychology 69; physics 35; other or out-of-corpus 30; sports science 25; situations 14. Total 603.
- OCR quality census (reviewer-graded): clean 494, mixed 99, damaged 10.
- Damaged papers, by paper number: 39, 126, 218, 249, 251, 298, 336, 364, 439, 502. Named causes in the closeout: 251 contains only its table of contents (body missing); 502 is truncated at page 40 (conclusions absent); 39 and 126 are old scans where pages came back as blank-page descriptions; 364 has a column-scrambled results table; 298 has garbled wording with synonym substitutions.
- Problem pages: 225 short pages (under 200 characters) across 89 papers, listed in problem-pages.jsonl.
- Correctness sample (30 papers checked against published sources): 25 MATCH, 4 WRONG, 1 UNCHECKABLE. The one true OCR reading error: paper 365, author "Veliov" read as "Veliev". Two wrongs are filing errors (papers 2 and 272 are entire reprint books or journal topic volumes filed under a single article name). One wrong is version drift (paper 450 reproduces the 2022 preprint; the 2026 published version changed its abstract). Uncheckable: paper 504, a Slovenian master's thesis with no indexed source.
- Formula validation: 85,158 math segments extracted; 5,278 evaluated, 7,269 parsed-symbolic, 72,611 unsupported by the local executor (the closeout states this measures executor narrowness against inline math, not OCR accuracy).
- Container records flagged for the fold: 2, 272, 310, 429, 464 (books or volumes filed as articles) and 537 (a full magazine issue). Contamination items that stay cataloged but are not engine material: a 1997 student newspaper (12), a railway engineering paper (547), a Clemson game-day program (330), a full magazine issue (537), plus nanomedicine, dementia biomarker and EV-charging items.

---

## Source 6: Other PDFs and document collections

~/workspace/your_files/ holds exactly 5 PDF files (find count this pass):
1. Week-2-DFS-Complete-Dossier.pdf: a symlink into ~/workspace/goals/draftkings-week-2-dfs-lineup/files/; the target file is a real PDF of 208,357 bytes (the 75-byte figure a plain ls shows is the symlink itself).
2. gse-social-media-playbook/gse-social-media-playbook.pdf: 2,918,588 bytes.
3. agy-handoff-2026-10-16/12-uploads/Billing___Payments_-_Vytalus_Medical_Group.pdf: 84,525 bytes.
4. agy-handoff-2026-10-16/12-uploads/GSE-Week2-Lineup-Card.pdf: 18,267 bytes.
5. job-search-autoapply-2026-11-13/Garrett-Baxley-Resume-2026-11-13.pdf: 62,904 bytes.

Mission deck and grants material: no PDFs exist. The mission deck is an HTML file (~/workspace/mission-deck-2026-11-20/mission-deck.html) and the two Google Docs behind it were extracted to text in the same folder (execution-pack.txt and grants-doc.txt, with .json and .err sidecars), plus RUN-SHEET.md and a bus note.

---

## NOT COVERED (gap audit)

Library scan gaps (from PROGRESS.md and SCAN-LOCATIONS.md, state at the 2026-11-12 stop):
- 122 of the 190 in-scope unique library books have not been deep-read. The scan was stopped by Garrett's order on 2026-11-12; nothing is running.
- Six lanes were stopped mid-read and produced no verified records; their partial notes are preserved in reviews-library/notes/: LaValle, Planning Algorithms; Polyanskiy and Wu, Information Theory; Arora and Barak, Computational Complexity; Anderson, Guionnet and Zeitouni, Random Matrices; a 7-book mixed lane; Yeung, Information Theory and Network Coding. (Separate from the library scan, the foundry lane later produced gatekeeper-passed extractions for several of these same works: LaValle, Polyanskiy and Wu, Arora and Barak, Anderson et al., and Yeung all appear in the foundry verified log.)
- Camp, Football for the Spectator (1911): the library file is 33 lines of boilerplate over blank pages; the lane-28 record covers only those 33 lines. Closer named in PROGRESS.md: an Internet Archive scan. The foundry lane also refused this title as INSUFFICIENT_OCR.
- O'Neil et al. VA ESP report: appendices A to G are absent from the text file; closer named: fetch the complete VA ESP report.
- Halmos and Dixon-Coles: display math blank in the MinerU books-38 texts (GPU re-pass queued, not run). Halmos Indra pass has displays present but symbol-corrupted (the intersection symbol misread three ways on one page); never to enter the masters unverified. Dixon and Coles page 10 displays garbled in both OCR engines.
- Camp (books-38 copy): page 297 appendix missing from the source extraction. Spalding 1915 guide: pages 288-290 and 293-295 are character salad (about 8 pages, targeted re-OCR named as the closer).
- NCAA 1922 guide: rules pages 42-43 absent from the text layer, plus rotated record tables and a rotated directory block; an Indra page-pass is the named closer.
- Davis 1911: pages 309-310 plate-noise loss noted (the 1908 result was recovered from narrative).
- Devroye: a named OCR-unsafe display set flagged for verification before master use.
- Hatcher: Adem coefficients not character-exact; the record is reference-only for production.
- Wiener library extracted text is a 130-byte stub and the Hull shipped text is 428 bytes of form feeds (both books are image-only scans; full OCR texts exist via books-38 and indra-full, and both were deep-read from those).
- A GPU fidelity re-pass for trust-grade Halmos displays and the 603 damaged pages was built as a package but not run. Fold staging of the library deep-read records into the masters was not started.

Extraction mandate gaps (from extraction-output/PROGRESS.md, remaining gaps at the final fold):
- P1 OCR lane: 0 of 39 books and 5,343 pages extracted (pipeline built and resumable in ocr-work/; 3 Dixon and Coles pages banked; blocked on host CPU at the time).
- E1 slice: 13 OCR-needed PDFs totaling 4,781 pages, including Luce and Raiffa (538 pages, 0 characters extracted).
- E5 slice: 26 image-only PDFs (mostly USPTO patent scans); Dixon and Coles 1997 and Thorp 2006 confirmed image-only in both local copies.
- R2 geometry remainder: 18,437 suspect pages across 297 sources never geometry-processed (checkpoint preserved in r2-work/).
- P3: 26,968 flattened-display groups still skipped, itemized in lane-p3-still-skipped.jsonl (26,968 rows, counted this pass); Frontiers-2024 DBSI Equation 1 lost to a back-matter filter bug.
- R4 program papers: 41 pdf-only papers and 4 HTTP 404 papers unextracted; program coverage 1,199 of 1,251 papers (95.8 percent); 7 verified zero-math papers.
- P2 e-print lane final state: downloaded 627, extracted 586, failed 44 (39 pdf-only source, 3 HTTP 404, 2 truncated-download EOFError).
- R5: Nielsen image-embedded math: 1,604 missed entries and 1,686 preserved crops; 134 display crops closable by a math-specialized OCR pass, not run.
- R3: 100 of 208 MANIFEST repos triage-untargeted; 18 targeted repos zero-yield with reasons.
- Paper metadata records deliberately not folded into the situational master: p2a-situational 759, p2b-situational 586, situational-from-papers-part2 869.
- No zero-byte book or paper files were found on this pass: a find for zero-size files across the library, books-38 and text trees returned nothing. The only zero-byte file in the extraction tree is a driver log (part2p2-eprint-driver.out), not content. The download failures the records name are image-only scans, front-matter-only stub texts (Galton 3,316 bytes; James Vol. 2 3,755 bytes; Camp 1911 3,099 bytes; Tolman 495 bytes of form feeds; Hull 428 bytes of form feeds) and the HTTP 404 and truncated-download failures counted above.

arXiv program gaps:
- ledger-tracker.jsonl (the full tracker) has 97 of 607 records with no verdict field.
- The state copy of ledger-tracker-750.jsonl (1,251 records) and the arxiv-second-pass copy (1,252 records) differ by one record (one extra ADAPT in the second-pass copy); which record is the extra one was not diffed in this pass.
- 14 arxiv-deep dossier files carry REJECT in the filename while the 750-set tracker records 0 REJECT verdicts; the REJECT verdicts live in the full tracker (145) instead. The two trackers are separate sets and were not reconciled line by line in this pass.

603 papers gaps (from the closeout gap audit):
- GPU re-pass not run: the package is complete and page-exact (gpu-package/ in the closeout folder); the run needs source PDFs staged and one of three GPU routes; nothing was deployed.
- Rung 0 automated source recovery failed as scripted: the OpenAlex title check returned 0 of 89 problem papers (a matcher method failure; the hand-run sample found published sources for 29 of 30 papers the same night). The DOI-first redo (396 of the 603 records carry DOIs) is folded into the fold step, not done.
- The fold of the 603 into the masters is assigned to Hermes' lane; nothing from the 603 was folded by the closeout lane. The equations-from-ocr and situational-from-ocr files in the masters folder hold only 6 and 4 rows respectively.
- Long theses in the 603 were reviewed on front matter, methods and conclusions, not chapter by chapter (about dozens of 40-page theses); chapter-level audit remains undone.
- Indra OCR was untested at closeout (a test protocol exists in the GPU package manifest); it was later run for the library's five scanned books (indra-full/) but the 603 short-page test rung is not recorded as run.
- Efron and Hastie (MathTime Pro glyph class) untouched; still a CTAN-decode item in Hermes' scope.

Foundry gaps:
- The 21 refusal artifacts listed above are unextracted works: 18 titles absent from the local library entirely, 3 image-only scans needing a full-book OCR pass. Galton 1889 and James Vol. 2 were read in the library program via their books-38 OCR texts, but no gatekeeper-grade foundry extraction exists for them; Camp 1911 has no complete text on disk anywhere.
- foundry.db is a 0-byte placeholder; the lane's records are the artifact JSONs and the two logs, not a database.
