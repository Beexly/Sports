"""Clean-room Phase P6 end-to-end platform cycle and distribution-shift gate."""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

import duckdb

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
    resolve_player_xrefs,
)
from .dfs_optimizer import (
    GeneratedLineup,
    OptimizerConfig,
    export_lineups_to_dk_csv,
    generate_dfs_lineups,
)
from .dfs_rules import DfsRuleSpec, RosterPlayer, canonical_rule_params_hash
from .public_sources import APPROVED_PUBLIC_FEEDS, validate_feed_registry
from .quantiles import PropQuantileResult, compute_prop_quantiles
from .scoring import (
    CompositeRatingBreakdown,
    EdgeStakingResult,
    compute_composite_prop_rating,
    compute_edge_and_quarter_kelly,
)
from .warehouse import export_tables_to_parquet, seal_ledger_payload_sha256

ShiftStatus = Literal["CLEAR", "QUARANTINED_SHIFT"]
MarketSide = Literal["over", "under"]
SlateStyle = Literal["classic", "showdown"]


def _require_text(val: str, name: str) -> str:
    if not isinstance(val, str) or not val.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return val.strip()


def _require_iso_timestamp(val: str, name: str) -> str:
    cleaned = _require_text(val, name)
    normalized = cleaned[:-1] + "+00:00" if cleaned.endswith(("Z", "z")) else cleaned
    datetime.fromisoformat(normalized)
    return cleaned


def _to_json_ready(val: Any) -> Any:
    if isinstance(val, Mapping):
        return {str(k): _to_json_ready(v) for k, v in sorted(val.items(), key=lambda x: str(x[0]))}
    if isinstance(val, (tuple, list)):
        return [_to_json_ready(item) for item in val]
    return val


def _require_finite(val: float, name: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"{name} must be numeric, not bool")
    num = float(val)
    if not math.isfinite(num):
        raise ValueError(f"{name} must be finite (got {val!r})")
    return num


def _require_int(
    val: int, name: str, *, allow_zero: bool = True, min_val: int | None = None
) -> int:
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValueError(f"{name} must be an integer, not {type(val).__name__}")
    if not allow_zero and val == 0:
        raise ValueError(f"{name} cannot be 0")
    if min_val is not None and val < min_val:
        raise ValueError(f"{name} must be >= {min_val} (got {val})")
    return val


@dataclass(frozen=True)
class PropCandidateInput:
    """Validated candidate player prop input for an end-to-end Phase P6 cycle."""

    market_id: str
    game_id: str
    player_id: str
    player_name: str
    book: str
    market_type: str
    market_label: str
    side: MarketSide
    line: float
    over_odds: int
    under_odds: int
    game_total: float
    defensive_rank: int
    l5_over_hit_rate: float
    season_over_hit_rate: float
    season_avg: float
    l5_avg: float
    raw_model_prob: float
    prob_samples: tuple[float, ...]
    prob_std: float
    captured_at: str
    rho_initial: float = 0.0004
    rho_disturbance: float = 0.0004
    is_indoor_dome: bool = False
    nws_payload: Mapping[str, Any] | None = None

    def __post_init__(self) -> None:
        """Validate identifiers, odds, sample sequence, and shift inputs."""
        for attr in (
            "market_id",
            "game_id",
            "player_id",
            "player_name",
            "book",
            "market_type",
            "market_label",
        ):
            object.__setattr__(self, attr, _require_text(getattr(self, attr), attr))
        object.__setattr__(
            self, "captured_at", _require_iso_timestamp(self.captured_at, "captured_at")
        )

        if self.side not in ("over", "under"):
            raise ValueError(f"Unsupported side: {self.side!r}")
        _require_int(self.over_odds, "over_odds", allow_zero=False)
        _require_int(self.under_odds, "under_odds", allow_zero=False)
        _require_int(self.defensive_rank, "defensive_rank", min_val=1)

        for attr in (
            "line",
            "game_total",
            "l5_over_hit_rate",
            "season_over_hit_rate",
            "season_avg",
            "l5_avg",
        ):
            object.__setattr__(self, attr, _require_finite(getattr(self, attr), attr))

        raw_p = _require_finite(self.raw_model_prob, "raw_model_prob")
        if raw_p < 0.0 or raw_p > 1.0:
            raise ValueError(f"raw_model_prob must lie in [0, 1] (got {raw_p})")
        object.__setattr__(self, "raw_model_prob", raw_p)

        if not self.prob_samples:
            raise ValueError("prob_samples must be non-empty")
        clean_samples = tuple(_require_finite(x, "prob_samples[]") for x in self.prob_samples)
        object.__setattr__(self, "prob_samples", clean_samples)

        for attr in ("prob_std", "rho_initial", "rho_disturbance"):
            val = _require_finite(getattr(self, attr), attr)
            if val < 0.0:
                raise ValueError(f"{attr} must be >= 0.0 (got {val})")
            object.__setattr__(self, attr, val)

        if not isinstance(self.is_indoor_dome, bool):
            raise ValueError("is_indoor_dome must be bool")
        if self.nws_payload is not None and not isinstance(self.nws_payload, Mapping):
            raise ValueError("nws_payload must be a mapping when provided")


@dataclass(frozen=True)
class ShiftGateAssessment:
    """Clean-room Gelbrich-Wasserstein CVaR shift-gate outcome for a candidate prop."""

    status: ShiftStatus
    nominal_prob: float
    market_devig_prob: float
    worst_case_prob_lower: float
    required_prob: float
    cvar_upper_loss: float
    rho_total: float
    delta: float
    min_buffer: float


@dataclass(frozen=True)
class EvaluatedPropCard:
    """Full scoring, quantile, shift-gate, weather, and plain-English prop card."""

    market_id: str
    player_id: str
    player_name: str
    side: MarketSide
    line: float
    composite_score: float
    breakdown: CompositeRatingBreakdown
    quantiles: PropQuantileResult
    edge_result: EdgeStakingResult
    shift_gate: ShiftGateAssessment
    weather: WeatherSnapshot | None
    card_text: str


@dataclass(frozen=True)
class PipelineCycleConfig:
    """Configuration controlling one full Phase P6 end-to-end slate cycle."""

    slate_id: str
    slate_date: str
    generated_at: str
    dfs_source: str = "draftkings"
    dfs_style: SlateStyle = "classic"
    num_lineups: int = 20
    optimizer_config: OptimizerConfig = field(default_factory=OptimizerConfig)
    shift_delta: float = 0.10
    shift_min_buffer: float = 0.015
    require_p1_xref_gate: bool = True
    kelly_multiplier: float = 0.25
    max_prob_delta: float = 0.20
    export_parquet_dir: Path | None = None

    def __post_init__(self) -> None:
        """Validate slate metadata, optimizer style alignment, and gate bounds."""
        for attr in ("slate_id", "slate_date", "dfs_source"):
            object.__setattr__(self, attr, _require_text(getattr(self, attr), attr))
        object.__setattr__(
            self, "generated_at", _require_iso_timestamp(self.generated_at, "generated_at")
        )
        if self.dfs_style not in ("classic", "showdown"):
            raise ValueError(f"Unsupported dfs_style: {self.dfs_style!r}")
        if self.dfs_style != self.optimizer_config.slate_mode:
            raise ValueError(
                f"dfs_style={self.dfs_style!r} mismatches optimizer_config.slate_mode="
                f"{self.optimizer_config.slate_mode!r}"
            )
        _require_int(self.num_lineups, "num_lineups", min_val=1)
        delta_f = _require_finite(self.shift_delta, "shift_delta")
        if delta_f <= 0.0 or delta_f >= 1.0:
            raise ValueError(f"shift_delta must lie in (0, 1) (got {delta_f})")
        buf_f = _require_finite(self.shift_min_buffer, "shift_min_buffer")
        if buf_f < 0.0 or buf_f >= 1.0:
            raise ValueError(f"shift_min_buffer must lie in [0, 1) (got {buf_f})")
        object.__setattr__(self, "shift_delta", delta_f)
        object.__setattr__(self, "shift_min_buffer", buf_f)
        km = _require_finite(self.kelly_multiplier, "kelly_multiplier")
        if km <= 0.0 or km > 0.25:
            raise ValueError(f"kelly_multiplier must lie in (0, 0.25] (got {km})")
        mpd = _require_finite(self.max_prob_delta, "max_prob_delta")
        if mpd < 0.0 or mpd > 1.0:
            raise ValueError(f"max_prob_delta must lie in [0, 1] (got {mpd})")
        object.__setattr__(self, "kelly_multiplier", km)
        object.__setattr__(self, "max_prob_delta", mpd)
        if not isinstance(self.require_p1_xref_gate, bool):
            raise ValueError("require_p1_xref_gate must be bool")


@dataclass(frozen=True)
class PipelineCycleArtifacts:
    """Immutable outputs, receipts, and seal digests returned by a P6 pipeline run."""

    slate_id: str
    feed_registry_summary: dict[str, object]
    xref_report: XrefCoverageReport
    evaluated_props: tuple[EvaluatedPropCard, ...]
    cleared_market_ids: tuple[str, ...]
    quarantined_market_ids: tuple[str, ...]
    lineups: tuple[GeneratedLineup, ...]
    dk_csv: str
    accuracy_report: AccuracyReport | None
    ledger_seal_id: str
    ledger_content_hash: str
    exported_parquet: dict[str, Path]


def assess_distribution_shift(
    *,
    nominal_win_prob: float,
    prob_std: float,
    market_devig_prob: float,
    rho_initial: float,
    rho_disturbance: float,
    delta: float = 0.10,
    min_buffer: float = 0.015,
) -> ShiftGateAssessment:
    """Evaluate Gelbrich-Wasserstein CVaR worst-case win probability under distribution shift."""
    from intelligence.calibration.disko_gelbrich_cvar_gate import evaluate_disko_shift_gate

    nom = _require_finite(nominal_win_prob, "nominal_win_prob")
    std = _require_finite(prob_std, "prob_std")
    mkt = _require_finite(market_devig_prob, "market_devig_prob")
    rho_0 = _require_finite(rho_initial, "rho_initial")
    rho_d = _require_finite(rho_disturbance, "rho_disturbance")
    delta_f = _require_finite(delta, "delta")
    buf_f = _require_finite(min_buffer, "min_buffer")

    if nom < 0.0 or nom > 1.0:
        raise ValueError(f"nominal_win_prob must lie in [0, 1] (got {nom})")
    if mkt < 0.0 or mkt > 1.0:
        raise ValueError(f"market_devig_prob must lie in [0, 1] (got {mkt})")
    if std < 0.0 or rho_0 < 0.0 or rho_d < 0.0:
        raise ValueError("prob_std, rho_initial, and rho_disturbance must be >= 0.0")
    if delta_f <= 0.0 or delta_f >= 1.0:
        raise ValueError(f"delta must lie in (0, 1) (got {delta_f})")
    if buf_f < 0.0 or buf_f >= 1.0:
        raise ValueError(f"min_buffer must lie in [0, 1) (got {buf_f})")

    nom_clamped = min(max(nom, 1e-9), 1.0 - 1e-9)
    mkt_clamped = min(max(mkt, 1e-9), 1.0 - 1e-9)
    gate = evaluate_disko_shift_gate(
        nominal_win_prob=nom_clamped,
        prob_std=std,
        market_breakeven=mkt_clamped,
        rho_initial=rho_0,
        rho_disturbance=rho_d,
        delta=delta_f,
        min_buffer=buf_f,
    )
    rho_total = float(gate["rho_total"])
    worst_case_prob_lower = float(gate["worst_case_prob_lower"])
    required_prob = float(gate["required_prob"])
    cvar_upper_loss = (
        (1.0 - nom)
        + math.sqrt((1.0 - delta_f) / delta_f) * std
        + math.sqrt(rho_total / delta_f)
    )
    status: ShiftStatus = "CLEAR" if gate["status"] == "CLEAR" else "QUARANTINED_SHIFT"
    return ShiftGateAssessment(
        status=status,
        nominal_prob=round(nom, 6),
        market_devig_prob=round(mkt, 6),
        worst_case_prob_lower=round(worst_case_prob_lower, 6),
        required_prob=round(required_prob, 6),
        cvar_upper_loss=round(cvar_upper_loss, 6),
        rho_total=round(rho_total, 6),
        delta=delta_f,
        min_buffer=buf_f,
    )


def _persist_prop_card(
    conn: duckdb.DuckDBPyConnection,
    cand: PropCandidateInput,
    card: EvaluatedPropCard,
    weather: WeatherSnapshot | None,
) -> None:
    conn.execute(
        """
        INSERT INTO prop_market (
            market_id, game_id, player_id, book, market_type,
            line, over_odds, under_odds, captured_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT (market_id) DO UPDATE SET
            line = EXCLUDED.line,
            over_odds = EXCLUDED.over_odds,
            under_odds = EXCLUDED.under_odds,
            captured_at = EXCLUDED.captured_at
        """,
        [
            cand.market_id,
            cand.game_id,
            cand.player_id,
            cand.book,
            cand.market_type,
            cand.line,
            cand.over_odds,
            cand.under_odds,
            cand.captured_at,
        ],
    )

    prob_over = (
        card.edge_result.clamped_prob
        if cand.side == "over"
        else round(1.0 - card.edge_result.clamped_prob, 6)
    )
    components_payload = json.dumps(
        {
            "side": cand.side,
            "composite_score": card.composite_score,
            "shift_status": card.shift_gate.status,
            "worst_case_prob_lower": card.shift_gate.worst_case_prob_lower,
            "quarter_kelly_fraction": card.edge_result.quarter_kelly_fraction,
        },
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    conn.execute(
        """
        INSERT INTO prop_rating (
            rating_id, market_id, computed_at, prob_over,
            edge_vs_devig, composite_score, components_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT (rating_id) DO UPDATE SET
            computed_at = EXCLUDED.computed_at,
            prob_over = EXCLUDED.prob_over,
            edge_vs_devig = EXCLUDED.edge_vs_devig,
            composite_score = EXCLUDED.composite_score,
            components_json = EXCLUDED.components_json
        """,
        [
            f"rat_{cand.market_id}",
            cand.market_id,
            cand.captured_at,
            prob_over,
            card.edge_result.edge if cand.side == "over" else -card.edge_result.edge,
            card.composite_score,
            components_payload,
        ],
    )

    if weather is not None:
        forecast_json = json.dumps(
            {
                "impact_label": weather.impact_label,
                "short_forecast": weather.short_forecast,
                "is_indoor_dome": weather.is_indoor_dome,
                "precip_prob_pct": weather.precip_prob_pct,
            },
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        conn.execute(
            """
            INSERT INTO fact_weather (
                game_id, fetched_at, temp_f, wind_mph, precip_in, forecast_24h_json
            ) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT (game_id, fetched_at) DO UPDATE SET
                temp_f = EXCLUDED.temp_f,
                wind_mph = EXCLUDED.wind_mph,
                precip_in = EXCLUDED.precip_in,
                forecast_24h_json = EXCLUDED.forecast_24h_json
            """,
            [
                cand.game_id,
                cand.captured_at,
                weather.temperature_f,
                weather.wind_mph,
                None,
                forecast_json,
            ],
        )


def _persist_dfs_outputs(
    conn: duckdb.DuckDBPyConnection,
    config: PipelineCycleConfig,
    dfs_pool: Sequence[RosterPlayer],
    dfs_rules: Sequence[DfsRuleSpec],
    lineups: Sequence[GeneratedLineup],
    cards_by_player: Mapping[str, EvaluatedPropCard],
) -> None:
    slots = "QB,RB,RB,WR,WR,WR,TE,FLEX,DST" if config.dfs_style == "classic" else "CPT,FLEX*5"
    conn.execute(
        """
        INSERT INTO dfs_slate (slate_id, source, date, style, salary_cap, roster_slots)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT (slate_id) DO UPDATE SET
            salary_cap = EXCLUDED.salary_cap,
            roster_slots = EXCLUDED.roster_slots
        """,
        [
            config.slate_id,
            config.dfs_source,
            config.slate_date,
            config.dfs_style,
            config.optimizer_config.salary_cap,
            slots,
        ],
    )

    for player in dfs_pool:
        card = cards_by_player.get(player.player_id)
        ceiling = round(player.projection * 1.25, 2)
        floor = round(player.projection * 0.75, 2)
        confidence = round(card.composite_score, 2) if card else 0.0
        conn.execute(
            """
            INSERT INTO dfs_salary (
                slate_id, player_id, salary, proj_pts, ceiling, floor, confidence, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (slate_id, player_id) DO UPDATE SET
                salary = EXCLUDED.salary,
                proj_pts = EXCLUDED.proj_pts,
                ceiling = EXCLUDED.ceiling,
                floor = EXCLUDED.floor,
                confidence = EXCLUDED.confidence
            """,
            [
                config.slate_id,
                player.player_id,
                player.salary,
                player.projection,
                ceiling,
                floor,
                confidence,
                player.position,
            ],
        )

    params_hash = canonical_rule_params_hash(dfs_rules)
    rule_json = json.dumps(
        [{"rule_type": r.rule_type, "params": _to_json_ready(r.params)} for r in dfs_rules],
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    conn.execute(
        """
        INSERT INTO dfs_rule_config (rule_id, slate_id, rule_json)
        VALUES (?, ?, ?)
        ON CONFLICT (rule_id) DO UPDATE SET
            rule_json = EXCLUDED.rule_json
        """,
        [f"rules_{config.slate_id}_{params_hash[:12]}", config.slate_id, rule_json],
    )

    opt_sig = hashlib.sha256(
        json.dumps(
            {
                "num_lineups": config.num_lineups,
                "slate_mode": config.optimizer_config.slate_mode,
                "salary_cap": config.optimizer_config.salary_cap,
                "max_global_exposure": config.optimizer_config.max_global_exposure,
                "min_unique_players": config.optimizer_config.min_unique_players,
                "seed": config.optimizer_config.seed,
                "projection_noise_std": config.optimizer_config.projection_noise_std,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("ascii")
    ).hexdigest()
    batch_id = f"batch_{config.slate_id}_{params_hash[:8]}_{opt_sig[:8]}"
    conn.execute(
        """
        INSERT INTO lineup_batch (batch_id, slate_id, generated_at, n_lineups, params_hash)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT (batch_id) DO UPDATE SET
            generated_at = EXCLUDED.generated_at,
            n_lineups = EXCLUDED.n_lineups,
            params_hash = EXCLUDED.params_hash
        """,
        [batch_id, config.slate_id, config.generated_at, len(lineups), params_hash],
    )
    conn.execute("DELETE FROM lineup WHERE batch_id = ?", [batch_id])

    exposures: dict[str, int] = {}
    for lu in lineups:
        for player in lu.players:
            exposures[player.player_id] = exposures.get(player.player_id, 0) + 1
    denom = float(len(lineups)) if lineups else 1.0
    exposures_json = json.dumps(
        {pid: round(cnt / denom, 4) for pid, cnt in sorted(exposures.items())},
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )

    for lu in lineups:
        players_json = json.dumps(
            [p.player_id for p in lu.players],
            separators=(",", ":"),
            allow_nan=False,
        )
        conn.execute(
            """
            INSERT INTO lineup (
                batch_id, idx, players_json, total_salary, proj_pts, exposures_json
            ) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT (batch_id, idx) DO UPDATE SET
                players_json = EXCLUDED.players_json,
                total_salary = EXCLUDED.total_salary,
                proj_pts = EXCLUDED.proj_pts,
                exposures_json = EXCLUDED.exposures_json
            """,
            [
                batch_id,
                lu.rank,
                players_json,
                lu.total_salary,
                round(lu.total_projection, 4),
                exposures_json,
            ],
        )


def run_end_to_end_platform_cycle(
    *,
    conn: duckdb.DuckDBPyConnection,
    config: PipelineCycleConfig,
    primary_roster: Sequence[CanonicalPlayerInput],
    external_records: Sequence[ExternalPlayerRecord],
    external_source_name: str,
    prop_candidates: Sequence[PropCandidateInput],
    dfs_pool: Sequence[RosterPlayer],
    dfs_rules: Sequence[DfsRuleSpec] = (),
    settled_records: Sequence[SettledPickRecord] = (),
) -> PipelineCycleArtifacts:
    """Execute one complete clean-room Phase P0-P6 slate cycle and persist receipts."""
    feed_summary = validate_feed_registry(APPROVED_PUBLIC_FEEDS)

    seen_market_ids: set[str] = set()
    for cand in prop_candidates:
        if cand.market_id in seen_market_ids:
            raise ValueError(f"Duplicate market_id in prop_candidates: {cand.market_id!r}")
        seen_market_ids.add(cand.market_id)

    seen_seal_ids: set[str] = set()
    for rec in settled_records:
        if rec.seal_id in seen_seal_ids:
            raise ValueError(f"Duplicate seal_id in settled_records: {rec.seal_id!r}")
        seen_seal_ids.add(rec.seal_id)

    xref_pairs, xref_report = resolve_player_xrefs(
        primary_roster,
        external_records,
        external_source_name,
        require_p1_gate=config.require_p1_xref_gate,
    )

    evaluated: list[EvaluatedPropCard] = []
    cleared_ids: list[str] = []
    quarantined_ids: list[str] = []
    cards_by_player: dict[str, EvaluatedPropCard] = {}

    for cand in prop_candidates:
        breakdown = compute_composite_prop_rating(
            side=cand.side,
            game_total=cand.game_total,
            defensive_rank=cand.defensive_rank,
            l5_over_hit_rate=cand.l5_over_hit_rate,
            season_over_hit_rate=cand.season_over_hit_rate,
            season_avg=cand.season_avg,
            l5_avg=cand.l5_avg,
            line=cand.line,
        )
        quantiles = compute_prop_quantiles(cand.prob_samples)
        side_odds = cand.over_odds if cand.side == "over" else cand.under_odds
        opp_odds = cand.under_odds if cand.side == "over" else cand.over_odds
        edge_result = compute_edge_and_quarter_kelly(
            raw_model_prob=cand.raw_model_prob,
            side_odds=side_odds,
            opposite_odds=opp_odds,
            kelly_multiplier=config.kelly_multiplier,
            max_prob_delta=config.max_prob_delta,
        )
        shift_gate = assess_distribution_shift(
            nominal_win_prob=edge_result.clamped_prob,
            prob_std=cand.prob_std,
            market_devig_prob=edge_result.market_devig_prob,
            rho_initial=cand.rho_initial,
            rho_disturbance=cand.rho_disturbance,
            delta=config.shift_delta,
            min_buffer=config.shift_min_buffer,
        )
        weather: WeatherSnapshot | None = None
        if cand.is_indoor_dome or cand.nws_payload is not None:
            weather = parse_nws_hourly_forecast(
                cand.nws_payload or {},
                is_indoor_dome=cand.is_indoor_dome,
            )
        card_text = build_plain_english_prop_card(
            player_name=cand.player_name,
            market_label=cand.market_label,
            line=cand.line,
            side=cand.side,
            breakdown=breakdown,
            quantiles=quantiles,
            edge_result=edge_result,
            weather=weather,
        )
        card = EvaluatedPropCard(
            market_id=cand.market_id,
            player_id=cand.player_id,
            player_name=cand.player_name,
            side=cand.side,
            line=cand.line,
            composite_score=breakdown.composite_score,
            breakdown=breakdown,
            quantiles=quantiles,
            edge_result=edge_result,
            shift_gate=shift_gate,
            weather=weather,
            card_text=card_text,
        )
        evaluated.append(card)
        cards_by_player.setdefault(cand.player_id, card)
        if shift_gate.status == "CLEAR":
            cleared_ids.append(cand.market_id)
        else:
            quarantined_ids.append(cand.market_id)

    lineups: list[GeneratedLineup] = []
    dk_csv = ""
    if dfs_pool:
        lineups = generate_dfs_lineups(
            dfs_pool,
            dfs_rules,
            num_lineups=config.num_lineups,
            config=config.optimizer_config,
        )
        dk_csv = export_lineups_to_dk_csv(lineups, slate_mode=config.dfs_style)

    accuracy_report: AccuracyReport | None = (
        compute_settled_accuracy(settled_records) if settled_records else None
    )

    cleared_cards = sorted(
        (c for c in evaluated if c.shift_gate.status == "CLEAR"),
        key=lambda card: card.market_id,
    )
    seal_payload: dict[str, Any] = {
        "slate_id": config.slate_id,
        "slate_date": config.slate_date,
        "generated_at": config.generated_at,
        "cleared_picks": [
            {
                "market_id": c.market_id,
                "player_id": c.player_id,
                "side": c.side,
                "line": c.line,
                "composite_score": c.composite_score,
                "clamped_prob": c.edge_result.clamped_prob,
                "worst_case_prob_lower": c.shift_gate.worst_case_prob_lower,
                "quarter_kelly": c.edge_result.quarter_kelly_fraction,
            }
            for c in cleared_cards
        ],
        "quarantined_count": len(quarantined_ids),
        "lineup_count": len(lineups),
    }
    ledger_hash, ledger_payload_json = seal_ledger_payload_sha256(seal_payload)
    ledger_seal_id = f"seal_{config.slate_id}"
    existing_seal = conn.execute(
        "SELECT content_hash FROM ledger_seal WHERE seal_id = ?",
        [ledger_seal_id],
    ).fetchone()
    if existing_seal is not None and str(existing_seal[0]) != ledger_hash:
        raise ValueError(
            f"Ledger seal conflict for {ledger_seal_id!r}: existing seal hash differs"
        )

    ingest_roster_and_xrefs(conn, primary_roster, xref_pairs)
    conn.begin()
    try:
        for cand, card in zip(prop_candidates, evaluated, strict=True):
            _persist_prop_card(conn, cand, card, card.weather)
        if dfs_pool:
            _persist_dfs_outputs(conn, config, dfs_pool, dfs_rules, lineups, cards_by_player)
        if accuracy_report is not None:
            for rec in settled_records:
                if rec.settled_at is not None and rec.settled_at.strip() and rec.outcome in (0, 1):
                    conn.execute(
                        """
                        INSERT INTO calibration_check (
                            seal_id, settled_at, predicted_p, outcome,
                            roi_delta, band_low, band_high
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT (seal_id) DO UPDATE SET
                            settled_at = EXCLUDED.settled_at,
                            predicted_p = EXCLUDED.predicted_p,
                            outcome = EXCLUDED.outcome,
                            roi_delta = EXCLUDED.roi_delta,
                            band_low = EXCLUDED.band_low,
                            band_high = EXCLUDED.band_high
                        """,
                        [
                            rec.seal_id,
                            rec.settled_at.strip(),
                            rec.model_prob,
                            float(rec.outcome),
                            rec.unit_pnl,
                            accuracy_report.wilson_low_95,
                            accuracy_report.wilson_high_95,
                        ],
                    )
        if existing_seal is None:
            conn.execute(
                """
                INSERT INTO ledger_seal (seal_id, published_at, content_hash, payload_json)
                VALUES (?, ?, ?, ?)
                ON CONFLICT (seal_id) DO NOTHING
                """,
                [
                    ledger_seal_id,
                    config.generated_at,
                    ledger_hash,
                    ledger_payload_json,
                ],
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    exported_parquet: dict[str, Path] = {}
    if config.export_parquet_dir is not None:
        exported_parquet = export_tables_to_parquet(conn, config.export_parquet_dir)

    return PipelineCycleArtifacts(
        slate_id=config.slate_id,
        feed_registry_summary=feed_summary,
        xref_report=xref_report,
        evaluated_props=tuple(evaluated),
        cleared_market_ids=tuple(cleared_ids),
        quarantined_market_ids=tuple(quarantined_ids),
        lineups=tuple(lineups),
        dk_csv=dk_csv,
        accuracy_report=accuracy_report,
        ledger_seal_id=ledger_seal_id,
        ledger_content_hash=ledger_hash,
        exported_parquet=exported_parquet,
    )
