# The counterfactual replay — Ledger 2, built

The historical record was produced by a weaker engine. It must not be rewritten (no re-labelling after outcomes), but
it can be *replayed*. That replay is Ledger 2: clearly hypothetical, never merged into a live record, and useful in
exactly one way — showing what the current gates would have done differently.

`epoch_audit.py` walks every settled row, scores it with the present per-market model and calibration, and sorts it
into bet / pass / blacklisted. Output, on 1,812 settled rows:

```
would bet   137 (7.6 %)   record 60-77
would pass 1585           790 of those were losses
blacklisted  90           (NBA spreads)
```

## What it says and what it does not

- **It is selective**: 7.6 % of the board survives a 0.05 edge gate. A legacy feed that fired far more often was firing
  into coin flips.
- **It is a longshot book**: 60-77 is a 0.438 hit rate, consistent with the edges being concentrated at big prices.
- **The avoided-loss rate among passes is 0.498** — essentially half. That is the honest read: the gate stops half the
  losses and half the wins, and its value is the *price* it takes them at, not the count.
- It is not proof of profitability. Only the sealed live ledger is.

## The three-ledger frame this fits

| ledger | here | rule |
|---|---|---|
| Epoch 1 — legacy picks | frozen, untouched, no re-labelling | zero scrubbing |
| Epoch 2 — counterfactual replay | `epoch_audit.py` output, badged hypothetical | never merged into live W/L |
| Epoch 3 — clean live record | starts at the v6 launch date, sealed pre-game | Merkle hash + captured price + CLV |

## What to add before this can certify anything

1. Seal each pass/bet decision with a pre-game timestamp and hash, so the replay is reproducible rather than a script
   re-run.
2. Attach a promotion gate: paired Brier/log-loss superiority on identical events, plus CLV non-inferiority, before any
   market leaves shadow.
3. Keep the blacklist (NBA spreads) enforced inside the live publisher, not just inside this audit.
