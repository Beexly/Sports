# INTAKE CHECKLIST - 2026-11-28 night session

Coverage audit built 2026-11-28 (late night) from the conversation intake list, cross-checked against the actual files on disk in ~/workspace/book-reads-2026-11-28/, its links-2026-11-28/ and text/ subfolders, ~/workspace/user/files/, and ~/workspace/signal-coverage-2026-11-28/. Every artifact path below was found by listing those folders, not guessed. Statuses are as of the audit moment; most lanes were still mid-flight.

## ORPHANS

NONE. Every unique source Garrett supplied tonight has an owner lane. Three sources have an owner but a failed or stub-only download so far; they are flagged in the AT-RISK section below, not here, because the lanes own them and are still working.

## AT-RISK (owned, but no usable full text on disk yet)

| Source | Owner | Problem found on disk |
|---|---|---|
| Bielefeld Dissertation.pdf | Batch 3 (f881da99) | Only artifact is an HTML stub: links-2026-11-28/item-b3-02-bielefeld-dissertation.download-stub.html (7,375 B, HTML document, lane itself renamed it .download-stub.html). No PDF, no extracted text. |
| Shadish, Cook and Campbell, Experimental and Quasi-Experimental Designs | Batch 3 (f881da99) | Only artifact is an HTML stub: links-2026-11-28/item-b3-03-shadish-cook-campbell.download-stub.html (1,139 B, HTML document). No PDF, no extracted text. |
| Brumback, Fundamentals of Causal Inference with R | Batch 1 (1473e488) | links-2026-11-28/item06-brumback-rg.pdf (20,187 B) is an HTML document, not a PDF. links-2026-11-28/item06-brumback-gbv.pdf (157,869 B) is a real PDF but only 4 pages: an excerpt, not the book. No extracted text yet. |
| Carey resources page inventory file | Resources lane (62088833) | The lane is actively downloading ingests (see its row), but no inventory markdown file exists yet anywhere under book-reads-2026-11-28. Sub-ingest stubs inside that lane: jackson-thesis.pdf is 0 bytes, jutamulia-thesis.pdf is 1,515 B, casi-efron-hastie.pdf is 7,074 B (stub-sized; its lane ownership versus Batch 6 is unconfirmed). |
| arXiv 2301.04001 (Batch 6) | Batch 6 lane | No confirmed artifact in the folders yet. The only candidate, links-2026-11-28/casi-efron-hastie.pdf (7,074 B), is stub-sized and may belong to the Carey lane instead. |

## MASTER CHECKLIST - unique supplied sources

| # | Source | Batch / lane owner | Status | Artifact evidence on disk |
|---|---|---|---|---|
| 1 | Seeking order in football match complexity (upload a; also Batch 1 item 0 and the ResearchGate link, item 12, same work) | Batch 1 (1473e488) | Reading | Upload: ~/workspace/user/files/Seeking_order_in_football_match_complexity_from_ca.pdf (4,233,489 B). Text: text/links-item00-football-complexity.txt (90,814 B). No dossier yet. |
| 2 | Hernan and Robins, Causal Inference: What If, 2jan25 version (upload b; also Batch 2 item) | Batch 2 (49b3c456) | Reading | Upload: ~/workspace/user/files/42D791A1-0E94-49B6-91A0-F6297326DD64-hernanrobins_WhatIf_2jan25.pdf (11,196,295 B). Lane copy: links-2026-11-28/item05-hernanrobins-whatif-2jan25.pdf (11,196,295 B). Text: text/item05-hernanrobins-whatif-2jan25.txt (1,720,770 B). No dossier yet. |
| 3 | Cunningham, Causal Inference: The Mixtape, jwmason PDF (verify edition only; book already read in book-program batch 1) | Batch 1 (1473e488) | Dossier done (edition check is the lane's remaining step) | links-2026-11-28/item01-mixtape-jwmason.pdf (20,357,477 B); pdf/mixtape-jwmason.pdf (20,357,477 B); text/mixtape.txt (1,176,960 B); dossier mixtape-EXTRACTION.md (21,260 B). |
| 4 | Wager, causal_inf_book.pdf (Stanford draft) | Batch 1 (1473e488) | Reading | links-2026-11-28/item02-wager-causal-inf-book.pdf (1,653,054 B); text/links-item02-wager.txt (727,803 B). No dossier yet. |
| 5 | arXiv 2505.11841 (HTML paper) | Batch 1 (1473e488) | Reading | links-2026-11-28/item03-arxiv-2505.11841.html (157,437 B); text/links-item03-arxiv.txt (55,214 B). No dossier yet. |
| 6 | OAPEN book, ISBN 9789819614455 | Batch 1 (1473e488) | Reading (original OAPEN fetch was a stub; lane pulled the book under a second filename) | links-2026-11-28/item04-oapen-9789819614455.pdf is only 4,363 B and is an HTML document. Lane's working copy: links-2026-11-28/item04-fujii-ml-sports.pdf (5,220,994 B); text/links-item04-fujii.txt (415,025 B). No dossier yet. |
| 7 | Entropy paper (Hanze repository PDF) | Batch 1 (1473e488) | Reading | links-2026-11-28/item05-entropy-hanze.pdf (661,221 B); text/links-item05-entropy-tmle.txt (99,593 B). No dossier yet. |
| 8 | Brumback, Fundamentals of Causal Inference with R | Batch 1 (1473e488) | Downloading - AT RISK (see above) | item06-brumback-rg.pdf (HTML, 20,187 B); item06-brumback-gbv.pdf (real PDF, 4 pages only, 157,869 B). No extracted text. |
| 9 | Semantic Scholar paper (a03f PDF) | Batch 1 (1473e488) | Reading | links-2026-11-28/item07-semanticscholar.pdf (544,636 B); text/links-item07-semanticscholar.txt (86,001 B). No dossier yet. |
| 10 | Liverpool repository paper S1048984323000048 | Batch 1 (1473e488) | Reading | links-2026-11-28/item08-liverpool.pdf (896,478 B); text/links-item08-liverpool.txt (165,212 B). No dossier yet. Link sent twice by Garrett; single read. |
| 11 | PMC article PMC12457826 | Batch 1 (1473e488) | Reading | links-2026-11-28/item09-pmc12457826.html (244,879 B); text/links-item09-pmc.txt (70,168 B). No dossier yet. |
| 12 | NESSIS 2025 paper, Ben-Jenkins | Batch 1 (1473e488) | Reading | links-2026-11-28/item10-nessis-ben-jenkins.pdf (1,601,347 B); text/links-item10-nessis.txt (31,943 B). No dossier yet. Link sent three times by Garrett; single read. |
| 13 | SMU honours thesis, Raymond Simon 2025 | Batch 1 (1473e488); Batch 2 copy marked dup, skip | Reading | links-2026-11-28/item11-smu-honours.pdf (4,359,126 B); text/links-item11-smu.txt (48,932 B). No dossier yet. Link sent four times by Garrett; single read. |
| 14 | CLIPP paper (website-files CDN) - same document as the Sloan Sports Conference offensive linemen paper in Batch 5: identical byte sizes prove it (PDF 1,249,275 B both; text 23,605 B both) | Batch 2 (49b3c456), with Batch 5 lane on the Sloan copy | Reading | links-2026-11-28/item02-clipp.pdf (1,249,275 B); text/item02-clipp.txt (23,605 B). Batch 5 copies: links-2026-11-28/sloan-clipp-offensive-linemen.pdf (1,249,275 B), sloan-ol-page.html (56,348 B), text/sloan-clipp-offensive-linemen.txt (23,605 B). Cross-batch duplicate: the two lanes should merge to one dossier. No dossier yet. |
| 15 | Swartz, throw-ins paper (SFU) | Batch 2 (49b3c456) | Reading | links-2026-11-28/item03-swartz-throwins.pdf (361,031 B); text/item03-swartz-throwins.txt (55,809 B). No dossier yet. |
| 16 | CausalML book (2022 full book PDF) | Batch 2 (49b3c456) | Reading | links-2026-11-28/item04-causalml-book.pdf (20,359,345 B); text/item04-causalml-book.txt (1,404,522 B); working notes notes-causalml-a.md (58,117 B). No dossier yet. Link sent twice in one message; single read. |
| 17 | CausalML chapter 2 standalone PDF (compare-and-dedupe against row 16) | Batch 2 (49b3c456) | Downloaded, compare/dedupe pending | links-2026-11-28/item04b-causalml-chap2-standalone.pdf (4,366,623 B). |
| 18 | Korb and Nicholson, Bayesian Artificial Intelligence, 2nd edition | Batch 3 (f881da99) | Reading | links-2026-11-28/item-b3-01-bayesian-ai-korb-nicholson.pdf (3,467,472 B); text/bayesian-ai-korb-nicholson.txt (1,246,562 B). No dossier yet. |
| 19 | Bielefeld dissertation | Batch 3 (f881da99) | Downloading - AT RISK (see above) | Stub only: item-b3-02-bielefeld-dissertation.download-stub.html (7,375 B, HTML). |
| 20 | Shadish, Cook and Campbell, Experimental and Quasi-Experimental Designs for Generalized Causal Inference | Batch 3 (f881da99) | Downloading - AT RISK (see above) | Stub only: item-b3-03-shadish-cook-campbell.download-stub.html (1,139 B, HTML). |
| 21 | UCLA primer-complete-2019.pdf | Batch 4 (80c5b0cd) | Reading | links-2026-11-28/primer-complete-2019.pdf (2,792,774 B); text/primer-complete-2019.txt (500,903 B). No dossier yet. |
| 22 | David Carey resources page (david-carey.github.io/resources) - inventory plus new ingests | Resources lane (62088833) | In progress: ingests downloading, inventory file not yet written | Ingest artifacts in links-2026-11-28/: decroos-thesis.pdf (10,277,925 B), dmu-kochenderfer.pdf (12,380,714 B), jackson-thesis.pdf (0 B, failed so far), jutamulia-thesis.pdf (1,515 B, stub-sized), casi-efron-hastie.pdf (7,074 B, stub-sized, ownership unconfirmed). No inventory markdown on disk yet. |
| 23 | SAGE Handbook of Sports Economics, ch. 29, NFL economics | Batch 5 lane | Queued | No artifact in the folders yet; lane was spawned in parallel with this audit. |
| 24 | arXiv 2301.04001 (HTML paper) | Batch 6 lane | Queued / downloading, no confirmed artifact | See AT-RISK note: only candidate file is stub-sized casi-efron-hastie.pdf, ownership unconfirmed. |
| 25 | Pageplace preview PDF, ISBN 9781139632997 (Pearl, Causality, 2nd edition preview; completeness check ordered) | Batch 7 lane | Dossier done | links-2026-11-28/item-b7-01-pageplace-9781139632997.pdf (2,870,111 B); dossier pearl-causality-2e-preview-EXTRACTION.md (17,559 B). |
| 26 | Springer reference entry, DOI 10.1007/978-3-030-93954-0_22-1 | Batch 7 lane | Queued | No artifact in the folders yet; lane was spawned in parallel with this audit. |
| 27 | NESSIS 2017 paper, Yam_adj.pdf (Yam and Lopez, fourth down) - distinct from the NESSIS 2025 paper in row 12 | Batch 8 lane | Dossier done | links-2026-11-28/Yam_adj.pdf (826,615 B); dossier yam-lopez-fourth-down-EXTRACTION.md (12,699 B). |
| 28 | Cambridge Stats Lab causal inference lecture notes (causal-2026, qz280) | Batch 9 lane | Downloaded, reading | links-2026-11-28/cambridge-causal-2026-lecture-notes.pdf (4,623,350 B). No text extraction or dossier yet. |
| 29 | Arena attachments S3 PDF (id 2228750, content unidentified until opened) | Batch 10 lane | Downloaded, reading | links-2026-11-28/arena-2228750.pdf (10,336,159 B). No text extraction or dossier yet. |

## WORKSTREAMS (not supplied sources, tracked so nothing falls between lanes)

| Workstream | Lane owner | Status | Evidence |
|---|---|---|---|
| Wave 6 dig: dead-scan OCR recovery plus calibration/testing deep dig | Wave 6 lane (458b98e0) | In progress | Working files ~/workspace/signal-coverage-2026-11-28/work/wave6-calibration.md (32,807 B) and work/wave6-testing.md (21,729 B). Final DEEP-DIG-WAVE6 file not yet written. |
| Wave 7 dig: CS / engineering / forecasting / data manipulation / DFS | Wave 7 lane (91d0d7f4) | Dossier written (file present and still growing between audit checks, 32,947 B then 63,457 B) | ~/workspace/signal-coverage-2026-11-28/DEEP-DIG-WAVE7-CS-FORECAST-DFS-2026-11-28.md (63,457 B at last check). |

## DUPLICATES SENT AND DEDUPED (no extra reads)

- Liverpool repository link: sent twice. One read (row 10).
- NESSIS 2025 Ben-Jenkins link: sent three times. One read (row 12).
- SMU honours link: sent four times (Batch 1, Batch 2, and twice more). One read (row 13); Batch 2 marked it dup, skip.
- Wager causal_inf_book link: sent twice. One read (row 4).
- Mixtape jwmason link: sent twice. One read (row 3).
- CausalML book link: sent twice in one message. One read (row 16).
- ResearchGate football complexity link: duplicate of the uploaded PDF. One read (row 1).
- Sloan offensive linemen paper (Batch 5) versus CLIPP.pdf (Batch 2): not a Garrett re-send, but the audit found the two downloads are byte-identical in size (PDF 1,249,275 B; extracted text 23,605 B). Counted once (row 14); the two lanes should produce one dossier between them.

## COMPLETED BOOK-PROGRAM DOSSIERS - verified on disk

| Dossier | File | Size |
|---|---|---|
| Cunningham, Causal Inference: The Mixtape | mixtape-EXTRACTION.md | 21,260 B |
| Muthukrishnan, Data Streams (author writeup version) | data-streams-EXTRACTION.md | 15,989 B |
| Grinstead and Snell, Introduction to Probability | grinstead-snell-EXTRACTION.md | 54,993 B |
| Galton, Natural Inheritance | galton-natural-inheritance-EXTRACTION.md | 39,815 B |
| Montgomery, Applied Statistics and Probability for Engineers 6e | montgomery-aspe-EXTRACTION.md | 94,014 B |
| Csiszar and Shields, Information Theory and Statistics: A Tutorial | csiszar-shields-EXTRACTION.md | 45,466 B |
| Drive inventory (25 needed books checked against Google Drive) | DRIVE-INVENTORY-2026-11-28.md | 10,408 B |

Supporting book-program files also on disk: pdf/mixtape-jwmason.pdf (20,357,477 B), pdf/grinstead-snell.pdf (2,993,135 B), pdf/data-streams-citeseerx.pdf (293,735 B), drive-intake/montgomery-applied-statistics-and-probability-for-engineers-6e.pdf (16,177,342 B), and the seven Montgomery chapter-notes files (notes-ch03-04 through notes-ch15-back).

## COUNTS

- Unique supplied sources: 29 (rows 1-29; CLIPP and the Sloan paper counted once after the byte-size match; CausalML chapter 2 counted as its own row because Garrett supplied it separately as a compare item).
- Dossier done: 3 (Mixtape, Pearl Causality preview, Yam and Lopez NESSIS 2017).
- Reading (full text on disk, dossier in progress): 18 (rows 1, 2, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 18, 21, plus Cambridge notes and Arena PDF downloaded and being read).
- Downloaded, compare/dedupe pending: 1 (CausalML chapter 2).
- In progress, inventory pending: 1 (Carey resources page).
- Queued, owner lane assigned, no artifact yet: 3 (SAGE ch. 29, Springer entry, arXiv 2301.04001 - the last with an unconfirmed stub candidate).
- At-risk downloads (owned, stub or excerpt only): 3 (Brumback, Bielefeld, Shadish and Cook and Campbell).
- Orphans: NONE.
- Workstreams: Wave 6 in progress; Wave 7 dossier file written.
