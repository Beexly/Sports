# VAN BOMMEL & BORNN NBA ARENA SCOREKEEPER BIAS FIREWALL (RULE 6)

- **Date:** 2026-12-08
- **Doctrine:** `INGEST-AND-LEARN` (NBA Stage-0/Stage-1 Prop Firewall)
- **Skill:** `literature-search-arxiv`
- **Primary Source:** Matthew van Bommel and Luke Bornn (2016) - *Adjusting for Scorekeeper Bias in NBA Box Scores* ([`https://arxiv.org/abs/1602.08754`](https://arxiv.org/abs/1602.08754), `v2`, `DOI: 10.1007/s10618-017-0497-y`, 19 pages extracted)
- **Existing Estimator:** [`intelligence/nba/referees/nba_referee_and_scorekeeper_eb.py`](file:///home/antigravity/Beexly/Sports/intelligence/nba/referees/nba_referee_and_scorekeeper_eb.py) (`get_effective_scorekeeper_multiplier`)
- **Wired Firewall:** [`intelligence/nba/nba_trap_and_gravity_firewalls.py`](file:///home/antigravity/Beexly/Sports/intelligence/nba/nba_trap_and_gravity_firewalls.py) (`audit_nba_prop_candidate_traps`, Rule 6)

## 1. Empirical & Contextual Mechanism (`arXiv:1602.08754v2`)

Home-team hired arena scorekeepers systematically diverge on subjective box-score assignments - primarily **assists (`AST`)** and **blocks (`BLK`)** - creating measurable arena-level multiplicative inflation or suppression relative to true optical-tracking baselines (whereas objective events like field-goal attempts and rebounds vary minimally by crew). Because sportsbooks price raw historical season box-score totals that bake in a player's home-arena scorekeeper regime, cross-venue games (road visits to stingy arenas or home games hosted in generous arenas) create false perceived edges if unadjusted.

## 2. Firewall Rule 6 Specification

Inside [`audit_nba_prop_candidate_traps`](file:///home/antigravity/Beexly/Sports/intelligence/nba/nba_trap_and_gravity_firewalls.py#L175-L222):

1. **Applicable Markets:** `assists`, `ast`, `player_assists`, `blocks`, `blk`, `player_blocks`.
2. **Causal Resolution Order:**
   - First accepts an explicit finite `scorekeeper_multiplier` if supplied on the candidate dict.
   - Otherwise resolves dynamically from `candidate["scorekeeper_artifacts"]` and `candidate["home_team"]` via [`get_effective_scorekeeper_multiplier`](file:///home/antigravity/Beexly/Sports/intelligence/nba/referees/nba_referee_and_scorekeeper_eb.py), passing `arena=home_team`, `is_home` (`candidate["is_home"]` or inferred from `candidate["team"] == home_team`), `stat` (`"AST"` or `"BLK"`), and `position=candidate.get("position")`.
3. **Trap Triggers:**
   - `lean == "OVER"` and `resolved_scorekeeper_multiplier <= 0.96`: appends **`TRAP_NBA_STINGY_SCOREKEEPER_OVER`** (`Stingy Home Scorekeeper Headwind`).
   - `lean == "UNDER"` and `resolved_scorekeeper_multiplier >= 1.04`: appends **`TRAP_NBA_GENEROUS_SCOREKEEPER_UNDER`** (`Generous Home Scorekeeper Tailwind`).
4. **Telemetry Output:** Exposes `resolved_scorekeeper_multiplier` rounded to 4 decimal places alongside Rules 1-5 (`resolved_minutes`, `resolved_usage_pct`, `adverse_steam_pts`, `l4_over_hits`).

## 3. Related NBA Valuation Additions

In parallel, Zach Rosenof's dynamic valuation framework (`2307.02188v5`, `2409.09884v1`, `2501.00933v1`) is compiled in [`intelligence/nba/rosenof_fantasy_basketball_valuation.py`](file:///home/antigravity/Beexly/Sports/intelligence/nba/rosenof_fantasy_basketball_valuation.py) for NBA season-long/DFS portfolio risk modeling; see the DFS & valuation spec in `docs/dfs/research/2026-12-08/`.
