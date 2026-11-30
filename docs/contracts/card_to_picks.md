# Contract: published card -> picks

**Producer:** `scripts/ops/ingest_card_to_picks.py`
**Consumers:** settlement runner (`apps/web/lib/data-sources/free-settlement-runner.ts`), `/record`
**Cadence:** once per card publication, dev branch first

Required fields per row
- `id` (deterministic `card_<sha256 prefix>` for new rows, existing id when upserting)
- `gameId` resolving to `games.id`
- `pickType` in `(SPREAD, TOTAL, MONEYLINE)`
- `selection`, `line`, `confidence`, `reasoning`, `modelVersion = GSE_CARD_INGEST_V1`
- `isPublished = true`, `result = 'PENDING'`

Guarantees
- `UNIQUE (gameId, pickType)`: the card upserts on that pair, never on its own id
- rows with `isPublished = false` are the only ones overwritten; published or graded history is preserved
- a snapshot row is written before any overwrite (SCD2)

Failure mode this prevents: settlement grading a ghost board that never matched the card.
