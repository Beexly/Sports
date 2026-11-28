# The process engine - one workflow, every stage measured

The bundle is not a pile of scripts; it is a pipeline with a verdict at each stage. Each stage has a pass condition
and a recorded failure mode.

| # | stage | engine | pass condition |
|---|---|---|---|
| 1 | capture | `tape.py`, `ladders.py`, `an_periods.py`, `actionnetwork.py` | rows land, no 429 storm |
| 2 | fair value | `ladder_cdf.py`, `pinnacle_periods.py` | fair from book/order flow, never de-vigged from the target |
| 3 | reproduce the line | `manufacture.py` | our posted number within the hold of theirs |
| 4 | detect movement | `move_detect_v2.py` | z >= 2.0, precision >= 0.85 on the truth set |
| 5 | grade the edge | `arb.py`, `caesars_break.py` | edge survives both fees and the hold |
| 6 | settle honestly | `final.py`, `settle.py` | result from ESPN final, CLV `n/a` when no rung exists |
| 7 | learn | `dataset.py` | every row labelled, no leakage, label balance reported |
| 8 | size it | `hold.csv`, `divergence` splits | hold and public skew known before any stake |

Rules that hold across the pipeline: fair value never comes from the book being beaten; a pass that dies in the
hold is a no-bet; every stage writes its failure, not just its success; the label is built from the result, never
from a later price.
