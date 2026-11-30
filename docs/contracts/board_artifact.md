# Contract: slate board artifact

**Producer:** `scripts/ops/build_board_from_dk_live.py`, `refresh_live_dk_odds_and_props.py`
**Consumers:** Stage 5 (`gse_connected_game_workflow.py`), `autonomous_pregame_board.py`
**Cadence:** refreshed at every pregame window entry (T-95 and one T-60 refresh)

Required fields
- `schema` = `gse_slate_full_board_v2`
- `event.matchup`, `event.away`, `event.home`, `event.kickoff_utc`
- `props[]` each with `athlete`, `market`, `line`, `over_american`, `under_american`, `has_price`
- `two_sided_priced_count` must equal the count of rows with `has_price = true`

Guarantees
- lines are current as of `fetched_at_utc`
- no row is emitted with `has_price = true` unless both sides are finite

Failure mode this prevents: Stage 5 halting with `HALT_0_TWO_SIDED_PRICES`, or evaluating a three-week-old line snapshot.
