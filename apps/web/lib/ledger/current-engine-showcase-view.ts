/**
 * Serverless-safe static loader and plain-English formatters for the objective
 * current-engine pre-kickoff replay and multi-sport out-of-sample showcase.
 * Strictly separate from the Live Sealed Record (`verified-ledger.json`).
 */

import rawShowcase from "./current-engine-calibration-showcase.json";

export interface ReplayGroupSummary {
  readonly total: number;
  readonly wins: number;
  readonly losses: number;
  readonly pushes: number;
  readonly decided: number;
  readonly wlp: string;
  readonly hit_rate_pct: number | null;
  readonly flat_1u_units: number;
  readonly scaled_units: number;
}

export interface CalibratedTierSummary extends ReplayGroupSummary {
  readonly tier: string;
}

export interface WeekReplayComparison {
  readonly legacy: ReplayGroupSummary;
  readonly current_process: ReplayGroupSummary;
  readonly current_core_games: ReplayGroupSummary;
}

export interface Nfl10SeasonTopConviction {
  readonly sport: string;
  readonly title: string;
  readonly seasons_span: string;
  readonly evaluated_games: number;
  readonly top_5pct_evaluated: number;
  readonly top_5pct_accuracy_pct: number;
}

export interface NhlGamesBenchmark {
  readonly sport: string;
  readonly title: string;
  readonly model_label: string;
  readonly evaluated: number;
  readonly accuracy_pct: number;
  readonly winner_accuracy_pct: number;
  readonly calibration_error_pct: number;
}

export interface NflHurdlePropsBenchmark {
  readonly sport: string;
  readonly evaluated_legs: number;
  readonly calibration_error_pct: number;
}

export interface OosBenchmarks {
  readonly total_oos_evaluations: number;
  readonly nfl_10season_top_conviction: Nfl10SeasonTopConviction;
  readonly nfl_games: {
    readonly sport: string;
    readonly title: string;
    readonly model_label: string;
    readonly evaluated: number;
    readonly wins: number;
    readonly losses: number;
    readonly accuracy_pct: number;
    readonly calibration_error_pct: number;
  };
  readonly nfl_props: {
    readonly sport: string;
    readonly title: string;
    readonly model_label: string;
    readonly evaluated: number;
    readonly wins: number | null;
    readonly losses: number | null;
    readonly accuracy_pct: number;
    readonly calibration_error_pct: number;
  };
  readonly nfl_hurdle_props: NflHurdlePropsBenchmark;
  readonly cfb_games: {
    readonly sport: string;
    readonly title: string;
    readonly model_label: string;
    readonly evaluated: number;
    readonly wins: number | null;
    readonly losses: number | null;
    readonly accuracy_pct: number;
    readonly calibration_error_pct: number;
  };
  readonly nba_games_and_props: {
    readonly sport: string;
    readonly title: string;
    readonly model_label: string;
    readonly evaluated_games: number;
    readonly game_accuracy_pct: number;
    readonly game_calibration_error_pct: number;
    readonly evaluated_props: number;
    readonly prop_accuracy_pct: number;
    readonly prop_calibration_error_pct: number;
  };
  readonly nhl_games: NhlGamesBenchmark;
  readonly legacy_release_gate_audit: {
    readonly evaluated_legacy_sides: number;
    readonly legacy_wins: number;
    readonly legacy_losses: number;
    readonly approved_by_current_gate: number;
    readonly filtered_losses: number;
    readonly avoided_loss_pct: number;
  };
}

export interface MultisportPaperCardsSummary {
  readonly count: number;
  readonly wlp: {
    readonly wins: number;
    readonly losses: number;
    readonly pushes: number;
    readonly decided: number;
  };
  readonly hit_rate: number | null;
  readonly quoted_odds_count: number;
  readonly quoted_wlp: {
    readonly wins: number;
    readonly losses: number;
    readonly pushes: number;
    readonly decided: number;
  };
  readonly flat_1u_units: number;
  readonly items: readonly {
    readonly sport: string;
    readonly date: string;
    readonly matchup: string;
    readonly selection: string;
    readonly odds: number;
    readonly confidence: number;
    readonly outcome: string;
    readonly has_quoted_book_odds: boolean;
    readonly flat_1u_pnl: number | null;
    readonly source?: string;
  }[];
}

export interface CurrentEngineShowcaseData {
  readonly schema: string;
  readonly generated_at_utc: string;
  readonly merged_into_live_record: false;
  readonly zero_lookahead_verified: true;
  readonly disclosure_banner: string;
  readonly recovery_summary: {
    readonly legacy_cli_base_count: number;
    readonly deduplicated_recovered_total: number;
    readonly recovered_picks_added_count: number;
    readonly missing_confidence_backfilled_count: number;
    readonly picks_with_pregame_confidence: number;
  };
  readonly replay_comparison: {
    readonly before_legacy_unfiltered: ReplayGroupSummary;
    readonly after_current_process_all: ReplayGroupSummary;
    readonly after_current_process_core_games: ReplayGroupSummary;
    readonly after_current_process_game_and_half_lines: ReplayGroupSummary;
    readonly after_current_process_stage5_card: ReplayGroupSummary;
    readonly after_current_process_props: ReplayGroupSummary;
    readonly rejected_count: number;
    readonly blocked_losses_count: number;
    readonly blocked_wins_count: number;
    readonly by_week: Readonly<Record<string, WeekReplayComparison>>;
    readonly by_market_family: Readonly<Record<string, ReplayGroupSummary>>;
    readonly by_calibrated_tier: readonly CalibratedTierSummary[];
  };
  readonly oos_benchmarks: OosBenchmarks;
  readonly multisport_paper_cards: MultisportPaperCardsSummary;
  readonly artifact_sha256: string;
}

export const currentEngineShowcase: CurrentEngineShowcaseData =
  rawShowcase as CurrentEngineShowcaseData;

const MARKET_DISPLAY_LABELS: Readonly<Record<string, string>> = {
  spread: "Spreads",
  total: "Game totals",
  moneyline: "Moneylines",
  period_1h: "First-half lines",
  team_total: "Team totals",
  rec_yds: "Receiving yards",
  rush_yds: "Rushing yards",
  rush_att: "Rushing attempts",
  receptions: "Catches",
  anytime_td: "Anytime touchdowns",
  pass_tds: "Passing touchdowns",
  pass_ints: "Interceptions",
  pass_yds: "Passing yards",
  pass_comp: "Completions",
  pass_att: "Pass attempts",
  kicking: "Kicking",
  rush_rec_yds: "Rush + receiving yards",
};

/** Format signed unit total cleanly for flat or conviction-scaled displays. */
export function formatSignedUnits(value: number): string {
  const prefix = value >= 0 ? "+" : "";
  return `${prefix}${value.toFixed(2)}u`;
}

/** Format replay hit rate percentage cleanly without mixing into live sealed totals. */
export function formatReplayRate(value: number | null): string {
  if (value === null || !Number.isFinite(value)) return "--";
  return `${value.toFixed(1)}%`;
}

/** Format market identifiers in everyday US sportsbook language. */
export function formatMarketLabel(marketKey: string): string {
  return MARKET_DISPLAY_LABELS[marketKey] ?? marketKey.replace(/_/g, " ");
}
