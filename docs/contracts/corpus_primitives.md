# Contract: corpus primitives

**Producer:** `scripts/corpus/extract_data_engineering_canon.py` plus the foundry extraction lanes
**Consumers:** `corpus_derived_prop_gates.py`, `gse_data_tests.py` canon coverage
**Cadence:** append-only

Required fields
- `primitive_id`, `book_id`, `payload` with `name`, `statement`, `source`, `domain`
- synthesis entries also carry `gse_rule`, `enforcement`, `severity`, `layer`

Guarantees
- verbatim primitives quote the source text exactly
- synthesis primitives are labelled `provenance: synthesis` and never claim to be quotes
- every primitive names an enforcement point that resolves on disk

Failure mode this prevents: a gate threshold with no citation, and a rule that is documented but never executed.
