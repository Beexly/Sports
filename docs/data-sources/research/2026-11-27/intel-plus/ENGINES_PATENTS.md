# How the engine is actually built - from the patents

One paragraph: two granted filings give the pricing engine in prose, with claims that spell out the mechanism.
DraftKings prices live same-game parlays by **Monte-Carlo simulation of the live event** and counting joint
occurrences, not by a correlation matrix; and the live micro-market family (SimpleBet-lineage) ingests raw
sporting data through capture devices and re-prices off the aggregated feed. Both are readable, citable, and more
informative than any bundle string.

## 1. Simulation, not correlation - US20240202391A1 (DraftKings)

Claim 1, verbatim:

> "receiving ... a first selection of a first candidate outcome for a first conditional event to occur during a live
> event and a second selection of a second candidate outcome for a second conditional event to occur during the
> live event, the second conditional event occurring subsequent to the first conditional event; determining ... a
> first number of a plurality of simulations of the live event having respective results that indicate both the
> first candidate outcome and the second candidate outcome occur; generating ... an odds value based on the first
> number and a total number of the plurality of simulations of the live event"

**Why it matters.** A correlation matrix is a two-leg approximation and breaks at three legs; a simulator handles
N legs, sequencing, and clock state natively. It also explains the observed DK pricing: the advertised
"Anytime TD Superstars" SGP at +2000 against an independence product of +2248 is a simulator saying the legs are
*more* likely together than the product, because they co-occur in the simulated game scripts. Anyone pricing SGPs
with a phi matrix is competing against a distribution, not a number.

## 2. Capture-device ingestion - US12354446B2

The abstract describes input capture devices feeding a server platform that aggregates live raw data and prices
from it. This is the micro-market pipeline: sensor or operator input -> normalized event stream -> re-price. It is
the same shape as the Kalshi `settlement_timer_seconds` idea, one layer down.

**Why it matters.** Micro-markets are a latency product, not an odds product. A book without a capture path cannot
compete on 30-second markets regardless of its model quality.

## What a competitor copies

1. Price parlays by simulation over game scripts, not by pairwise phi. Keep the phi as a sanity floor.
2. Keep a capture path (even manual operator input) so micro-markets are possible.
3. Publish the settlement source in the market object, as Kalshi does - the patent family assumes machine-checkable
   outcomes, and a human-readable source is the fallback when the machine path fails.

## Artefacts

`docs/patents/US20240202391A1.txt` (abstract + all 20 claims), `docs/patents/US12354446B2.txt` (abstract, claims,
description excerpt). Search path: `patents.google.com/xhr/query?url=q%3D...%26assignee%3D...`.
