# Week 11 MNF (`CIN 20 @ WAS 22`) Complete Free-First Settlement, `32`-Team Master Pack Wiring & Scale-Bug Closure (`Phase 124`, `BK-445..BK-448`)

- **2026 W1-W11 Settled NFL Games (`BK-445`):** `163` (`max_settled_week = 11`, `0` market columns)
- **Week 11 Master Pack 32-Team Normalizer (`BK-446`):** `32/32` canonical NFL teams resolved (`filtered_non_team_rows = ['2TM']`)
- **MNF `CIN @ WAS` Pending Rows Settled (`BK-447`):** `33 -> 0` (`WAS 22, CIN 20`; `1Q: 0-0`, `1H: CIN 10 - WAS 7`, `SF ML + CIN@WAS U55.0` `WON`)
- **Probability Scale Bug Fix (`BK-448`):** `max_slate_avg_model_prob = 0.6647` (was `62.511`), `min_slate_calibration_gap = -0.3314` (was `-61.9587`)
- **Causal Post-Game Lesson:** In `2026_11_CIN_WAS`, `75` combined pass attempts (`Burrow 40`, `Daniels 35`) inflated secondary TE/RB receiving yards (`Gesicki 77`, `Perine 71`, `Okonkwo 66`, `Antonio Williams 122`), confirming why un-catalyzed `UNDER` prop spraying in competitive one-score games fails while full-game/1H pace totals (`U55.0`, `1H U27.0`) and `WAS +3.5 / ML` cashed.
