"""Clean-room Phase P0-P5 platform warehouse, scoring, optimizer, and audit engines."""

from .audit_and_narrative import (
    AccuracyReport,
    SettledPickRecord,
    WeatherSnapshot,
    build_plain_english_prop_card,
    compute_settled_accuracy,
    parse_nws_hourly_forecast,
)
from .data_spine import (
    CanonicalPlayerInput,
    ExternalPlayerRecord,
    XrefCoverageReport,
    ingest_roster_and_xrefs,
    normalize_player_name,
    resolve_player_xrefs,
)
from .dfs_optimizer import (
    GeneratedLineup,
    OptimizerConfig,
    export_lineups_to_dk_csv,
    generate_dfs_lineups,
)
from .dfs_rules import (
    ALLOWED_DFS_RULE_TYPES,
    DfsRuleSpec,
    LineupValidationResult,
    RosterPlayer,
    canonical_rule_params_hash,
    validate_lineup_rules,
)
from .draft_recommender import (
    DraftRecommendation,
    ProspectCard,
    TradeEvaluation,
    evaluate_draft_trade,
    pick_trade_value,
    rank_draft_board,
    score_prospect_for_pick,
)
from .public_sources import (
    APPROVED_PUBLIC_FEEDS,
    PublicFeedSpec,
    build_player_xref_record,
    validate_feed_registry,
)
from .quantiles import (
    PropQuantileResult,
    compute_prop_quantiles,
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
    "ALLOWED_DFS_RULE_TYPES",
    "APPROVED_PUBLIC_FEEDS",
    "CANONICAL_SCHEMA_TABLES",
    "AccuracyReport",
    "CanonicalPlayerInput",
    "CompositeRatingBreakdown",
    "DfsRuleSpec",
    "DraftRecommendation",
    "EdgeStakingResult",
    "ExternalPlayerRecord",
    "GeneratedLineup",
    "LineupValidationResult",
    "OptimizerConfig",
    "PropQuantileResult",
    "ProspectCard",
    "PublicFeedSpec",
    "RosterPlayer",
    "SettledPickRecord",
    "TradeEvaluation",
    "WeatherSnapshot",
    "XrefCoverageReport",
    "american_to_implied_prob",
    "bootstrap_duckdb_warehouse",
    "build_plain_english_prop_card",
    "build_player_xref_record",
    "canonical_rule_params_hash",
    "clamp_model_probability",
    "compute_composite_prop_rating",
    "compute_edge_and_quarter_kelly",
    "compute_prop_quantiles",
    "compute_settled_accuracy",
    "devig_two_way_probs",
    "evaluate_draft_trade",
    "export_lineups_to_dk_csv",
    "export_tables_to_parquet",
    "generate_dfs_lineups",
    "import_parquet_into_duckdb",
    "ingest_roster_and_xrefs",
    "list_warehouse_tables",
    "normalize_player_name",
    "parse_nws_hourly_forecast",
    "pick_trade_value",
    "rank_draft_board",
    "resolve_player_xrefs",
    "score_prospect_for_pick",
    "seal_ledger_payload_sha256",
    "validate_feed_registry",
    "validate_lineup_rules",
]
