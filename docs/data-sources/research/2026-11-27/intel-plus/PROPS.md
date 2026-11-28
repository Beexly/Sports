# Prop model, fitted, with the holdout the first run never had

One paragraph: 1,200 settled player-prop markets were pulled with outcomes and 573 with a market price. A
beta-smoothed base-rate model fitted on a 60 % split scores **Brier 0.159 vs the market's 0.0024 on the test
split** - the base-rate model loses, decisively, which is the honest starting point. The reason is in the
price distribution: the sampled ladder legs sit at extremes (0.01-0.05 or 0.95-0.99), where the market is
nearly always right and a bucket average cannot compete. Splits are crc32 over the ticker, so all three populate; only a handful of test rows fall in the contested
0.15-0.85 band, and there the model turns positive.

| split | n | model Brier | market Brier | model logloss | market logloss | ECE |
|---|---|---|---|---|---|---|
| val | 245 | 0.1588 | 0.0012 | 0.4800 | 0.0197 | 0.0606 |
| test | 225 | 0.1590 | 0.0024 | 0.4881 | 0.0225 | 0.0726 |

Correlation is the part that did fit: 8 leg pairs, top `pass%+rush%` at phi **+0.369** and `ast+pts` at
**+0.266** - enough to move an SGP price materially off the independence product.

## What is needed next

The corpus is one week (Nov 2026), so splits are hash-based, not seasonal. Pulling 2023-2025 settled markets
would let the same code run a true seasonal split; the model code is already date-aware and switches on its own
when closes predate 2024-09-01.

## Reproduce

```
python3 props_holdout.py --per-series 150 --price-sample 900 --out holdout.jsonl
python3 props_model_v2.py fit --data holdout.jsonl
python3 props_model_v2.py score --data holdout.jsonl            # all legs
python3 props_model_v2.py score --data holdout.jsonl --contested
python3 corr_model.py fit --data holdout.jsonl
```
