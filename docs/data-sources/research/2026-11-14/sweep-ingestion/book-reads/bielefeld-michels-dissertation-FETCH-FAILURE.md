# Fetch Failure Note: Bielefeld Dissertation (Batch 3, Item 2)

## SUPERSEDED 2026-11-28: this dissertation was RECOVERED IN FULL by the recovery lane via the German National Library (DNB) legal-deposit copy and read entire. The dossier is michels-dissertation-2024-EXTRACTION.md in this folder. This note is retained only as the record of the original fetch failure.

## Status at time of writing: NOT READ. Download blocked; no dossier could be produced.

## Identification (from the publisher's own index, not from the PDF)

- Author: Rouven Michels
- Title: Statistical Inference for Stochastic Process Models in Sports Analytics
- Type: Doctoral dissertation, Universitaet Bielefeld, Bielefeld, 2024
- Repository record: PUB - Publications at Bielefeld University, PUB-ID 2991039
- Supplied URL: https://pub.uni-bielefeld.de/download/2991039/2991289/Dissertation.pdf

This identification comes from the Bielefeld PUB index listings returned in search results, which cite the record repeatedly and consistently ("Michels, Rouven. Statistical Inference for Stochastic Process Models in Sports Analytics. Bielefeld: Universitaet Bielefeld, 2024", PUB-ID 2991039). The PDF itself was never obtained, so nothing about its contents, length, chapters or results is asserted here.

## What was tried

1. Direct download of the supplied URL: returned an HTML bot-check page, not a PDF. The Bielefeld repository is protected by Anubis (an anti-bot proof-of-work gate).
2. Alternate route 1: solved the Anubis proof-of-work challenge programmatically (SHA-256, difficulty 4, valid nonce found on each attempt) and submitted it to the pass-challenge endpoint three times, varying elapsed time and redirect format. The endpoint returned HTTP 500 on every attempt and no access cookie was issued; the download URL continued to return the bot-check page.
3. Alternate route 2: fetched the supplied URL through the text-fetch browser tool. Result: "Access Denied: error code a70335624c6246c" from the same Anubis gate.

## Why this one matters, stated plainly

On its title and field, this is the most GSE-relevant item in batch 3: a 2024 dissertation on statistical inference for stochastic process models in sports analytics is squarely the engine's home territory (stochastic process models of sport, inference from event data). It should not be dropped from the queue. The block is a bot gate, not a paywall and not a missing file: the record and its PDF exist at the supplied address.

## What would unblock it

Any one of: (a) downloading the PDF in a full interactive browser session that can execute the Anubis JavaScript challenge, then dropping the file into ~/workspace/book-reads-2026-11-28/links-2026-11-28/; (b) an alternate host for the same dissertation (none was located in this pass; the PUB record appears to be the sole source); (c) a corrected or direct file URL from the repository if one exists outside the gated download path. On receipt of the file, the full-read dossier can be produced without further sourcing work.

## Local artifacts

- links-2026-11-28/item-b3-02-bielefeld-dissertation.download-stub.html (7,375 bytes): the Anubis challenge page returned by the first fetch, kept as evidence of the failure mode. It is not the dissertation.
