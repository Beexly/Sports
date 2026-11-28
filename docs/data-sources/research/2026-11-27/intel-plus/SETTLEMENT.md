# Settlement sources - 560 series audited

One paragraph: of 560 live Kalshi series, **232 (41.4 %) have a settlement source that fetches cleanly**.
The rest are paywalled (159, 28.4 %), degraded (90, 16.1 %) or dead (79, 14.1 %) - meaning a trader cannot
independently verify the number the contract settles on, and in 250 cases (44.6 %) the rules name more than
one source, so the deciding text is ambiguous by construction. The audit is reproducible with
`engines/settlement_audit.py --limit 560`.

| grade | n | share | meaning |
|---|---|---|---|
| OK | 232 | 41.4 % | 200 with body, fetchable |
| PAYWALL | 159 | 28.4 % | 401/402/403 - source exists but the number is behind a login |
| DEGRADED | 90 | 16.1 % | 200 with a shell or redirect, no data |
| DEAD | 79 | 14.1 % | DNS failure, 404, or timeout |
| multi-source | 250 | 44.6 % | rules name >=2 sources, so which one binds is unstated |

## Why it matters

A market whose settlement source is paywalled prices in two extra risks the ladder does not show: the
trader cannot check the number before the fact, and cannot contest it after. That is a real, measurable
discount on every such contract - and it is the exact thing a competing exchange can advertise against.

## Worst offenders

`engines/settlement_audit.csv` carries the URL and HTTP code per series. Filter `grade=DEAD` for sources
that will never resolve, and `gameable_flag=multi-source` for the 250 where a settlement dispute has two
places to land.

## Method

`settlement_audit.py` pulls `/series?status=open`, then `/series/{ticker}` for `settlement_sources`, probes
each URL once with a 12 s timeout and a browser UA, and grades from status + first 2 KB. A 200 with under
200 bytes counts as DEGRADED, not OK. Nothing is graded from headers alone.
