# CAR @ TB — MNF brief (kickoff 2026-12-01T01:15Z, Raymond James, outdoors)

Assembled 2026-11-30 23:18Z from live sources + committed artifacts. Read the gate column,
not the model column: nothing here is publishable until the coverage gate passes.

## Market (DraftKings via ESPN, fetched 22:32Z; Pinnacle second book on game lines)

| | |
|---|---|
| Spread | TB −3.5 |
| Total | 43.5 (over −109 / under −110) |
| Moneyline | CAR +156 / TB −185 |
| Venue / weather | Raymond James Stadium, **outdoor**, 69°F, gust 7 mph, 40%+ precip, 7 officials assigned |

## Verdicts

| Surface | State | Why |
|---|---|---|
| Full-game total | **QUARANTINED** | `TOTALS_CALIBRATION_QUARANTINE` — Week-12 bias was dome-driven, the artifact is in-sample, no roof conditioning. Structural, not a judgement call |
| Sides / ML | GATED | Last dossier's only cleared line, `CAR +3.0`, had calibration skill −0.1146 (Brier 0.2767 vs 0.2483). The skill gate now blocks it |
| Player props | **0 publishable** | 0 of 89 cleared on the stale dossier; the prop head is at base-rate parity (0.2477 vs 0.2474 constant) |
| Kickers (McLaughlin, Fitzgerald) | READY | Families wired, n=204 each, Brier 0.2439/0.2424/0.2463 — they evaluate for the first time instead of returning `unmapped, n=0` |
| Period markets | PROJECTION ONLY | Pinnacle returned 0 CAR@TB period markets; the DK period rows carry no prices |
| Showdown DFS | NOT BUILT | No DK draftables/salaries feed reachable (Akamai 403) |

## The binding constraint: coverage

The live board carries 169 prop rows, of which **28 have real two-sided prices** (Pinnacle:
11 receptions, 5 rec yards, 3 carries, and a scatter of passing/INT markets). That is
**17% against a 95% gate**. The DK feed supplies lines but no prices from ESPN's payload, and
DK's own API is Akamai-blocked here.

So the honest bottom line: **no card tonight on free sources.** Not because the model said
pass — because the board cannot be priced to the standard the gate enforces. Lowering the
gate to 17% would publish, at the cost of exactly the invariant that caught tonight's stale
`CAR +3.0`.

## Live context that matters

Outdoor at 69°F with a 7 mph gust and 40%+ precipitation probability keeps the rock-fight
prior and the dome-shootout correction out of scope. **Bobby Okereke is OUT for CAR** — one
of the two IDPs named in the doctrine; the tackle ladder for CAR shifts to Josiah Trotter
and Derrick Brown.

## Commands awaiting owner sign-off

```bash
export OPENROUTER_API_KEY=***            # the one hard blocker
GSE_OPERATOR_APPROVED_SIM_WEEKS=12 python scripts/ops/build_week12_sunday_jev_spines.py --force --games "CAR@TB"
GSE_OPERATOR_APPROVED_SIM_WEEKS=12 python scripts/ops/gse_connected_game_workflow.py --away CAR --home TB --week 12
python scripts/ops/autonomous_pregame_board.py --game CAR TB --week 12 --force
```

Neon `main` writes: none issued. `picks_snapshot` / `picks` promotion one-liners are blocked
until a run produces something worth promoting, and they stay read-only until then.
