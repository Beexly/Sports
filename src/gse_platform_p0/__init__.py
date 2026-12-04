"""Clean-room Phase P0 foundation package for the Galaxy Sports Edge platform."""

from .public_sources import (
    APPROVED_PUBLIC_FEEDS,
    PublicFeedSpec,
    build_player_xref_record,
    validate_feed_registry,
)
from .scoring import (
    CompositeRatingBreakdown,
    EdgeStakingResult,
    american_to_implied_prob,
    clamp_model_probability,
    compute_composite_prop_rating,
    compute_edge_and_quarter_kelly,
    devig_two_way_probs,
)
from .warehouse import (
    CANONICAL_SCHEMA_TABLES,
    bootstrap_duckdb_warehouse,
    export_tables_to_parquet,
    import_parquet_into_duckdb,
    list_warehouse_tables,
    seal_ledger_payload_sha256,
)

__all__ = [
    "APPROVED_PUBLIC_FEEDS",
    "CANONICAL_SCHEMA_TABLES",
    "CompositeRatingBreakdown",
    "EdgeStakingResult",
    "PublicFeedSpec",
    "american_to_implied_prob",
    "bootstrap_duckdb_warehouse",
    "build_player_xref_record",
    "clamp_model_probability",
    "compute_composite_prop_rating",
    "compute_edge_and_quarter_kelly",
    "devig_two_way_probs",
    "export_tables_to_parquet",
    "import_parquet_into_duckdb",
    "list_warehouse_tables",
    "seal_ledger_payload_sha256",
    "validate_feed_registry",
]
