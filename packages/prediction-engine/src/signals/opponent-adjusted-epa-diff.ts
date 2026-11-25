/**
 * opp_adj_epa_team - additive, flag-gated matchup differential adapter over
 * `computeOpponentAdjustedEpa` (`./opponent-adjusted-epa.ts`).
 *
 * WHY THIS ADAPTER EXISTS (BK-517 & BK-529)
 * -----------------------------------------
 * `opponent-adjusted-epa.ts` implements four-split iterative opponent netting
 * with FTN DAVE / HB Analytics early-season shrinkage and explicitly specifies:
 *   1. Pre-registered kill lines (a) dropback-vs-rush next-game correlation gap
 *      and (b) out-of-sample margin MAE + Brier improvement over same-day Elo.
 *      Executed in `BK-517` (`out_of_box_dpi_kickoff_fatigue_trade_killline_v59.py`)
 *      across 419 settled 2025-2026 NFL games (163 OOS 2026 W1-W11):
 *        - Kill-Line (a) SURVIVED: dropback split r = +0.34954 vs rush split
 *          r = +0.08075 (+0.26879 gap, 4.33x).
 *        - Kill-Line (b) SURVIVED: 2026 OOS MAE 9.77686 -> 9.75820 and OOS Brier
 *          0.218495 -> 0.216631 (-186.4 bps) using strictly 2025-fitted ridge
 *          weights [1.1480, 1.8550, -1.1063].
 *   2. Admissibility contract: inspect `solve.converged === true` and require
 *      non-null `rating` (>= minGames) on both teams (`NULL-NOT-NEUTRAL`).
 *
 * `opponent-adjusted-epa.ts` and `MODEL_VERSION` ("v5.3.1") remain 100%
 * untouched. When `OPP_ADJ_EPA_ENABLED` is off (default false), this adapter
 * returns `enabled: false` and null differentials.
 *
 * Pure, zero I/O.
 */

import {
  computeOpponentAdjustedEpa,
  type OpponentAdjustedEpaOptions,
  type OpponentAdjustedEpaRating,
  type OpponentAdjustedEpaSolve,
  type TeamGameEpaSplit,
} from "./opponent-adjusted-epa.js";

export const OPP_ADJ_EPA_FLAG = "OPP_ADJ_EPA_ENABLED";

/** Strictly 2025-fitted ridge weights verified OOS on 2026 W1-W11 in BK-517. */
export const BK517_FITTED_2025_RIDGE_WEIGHTS = {
  eloPredWeight: 1.148,
  dropbackNetWeight: 1.855,
  rushNetWeight: -1.1063,
} as const;

export interface OpponentAdjustedEpaDiffOptions extends OpponentAdjustedEpaOptions {
  /** OPP_ADJ_EPA_ENABLED. Default false so MODEL_VERSION stays frozen. */
  readonly enabled?: boolean;
  /** Optional baseline Elo margin prediction for coupled ridge delta evaluation. */
  readonly baselineEloMarginPts?: number;
}

export interface OpponentAdjustedEpaDiffResult {
  readonly enabled: boolean;
  readonly converged: boolean;
  readonly iterations: number;
  /**
   * Home net dropback advantage minus Away net dropback advantage (EPA/play):
   *   (home.ratedOffDropback - away.ratedOffDropback)
   *   - (home.ratedDefDropbackAllowed - away.ratedDefDropbackAllowed)
   * Null when disabled, unconverged, or either side is below minGames.
   */
  readonly dropbackNetDiff: number | null;
  /**
   * Home net rush advantage minus Away net rush advantage (EPA/play):
   *   (home.ratedOffRush - away.ratedOffRush)
   *   - (home.ratedDefRushAllowed - away.ratedDefRushAllowed)
   */
  readonly rushNetDiff: number | null;
  /**
   * Additive point-margin delta using BK-517 2025-fitted ridge weights.
   * Null whenever `dropbackNetDiff` or `rushNetDiff` is null.
   */
  readonly additiveMarginDeltaPts: number | null;
  readonly homeRating: OpponentAdjustedEpaRating | null;
  readonly awayRating: OpponentAdjustedEpaRating | null;
  readonly homeGames: number;
  readonly awayGames: number;
  readonly gaps: readonly string[];
}

export function computeOpponentAdjustedEpaDiffFromSolve(
  solve: OpponentAdjustedEpaSolve,
  homeTeam: string,
  awayTeam: string,
  options: Pick<OpponentAdjustedEpaDiffOptions, "enabled" | "baselineEloMarginPts"> = {},
): OpponentAdjustedEpaDiffResult {
  const enabled = options.enabled === true;
  if (!enabled) {
    return {
      enabled: false,
      converged: solve.converged,
      iterations: solve.iterations,
      dropbackNetDiff: null,
      rushNetDiff: null,
      additiveMarginDeltaPts: null,
      homeRating: null,
      awayRating: null,
      homeGames: 0,
      awayGames: 0,
      gaps: [`${OPP_ADJ_EPA_FLAG} is off`],
    };
  }

  const gaps: string[] = [];
  if (!solve.converged) {
    gaps.push(`computeOpponentAdjustedEpa did not converge in ${solve.iterations} iterations`);
  }

  const homeEntry = solve.results.find((r) => r.team === homeTeam);
  const awayEntry = solve.results.find((r) => r.team === awayTeam);
  const homeGames = homeEntry?.games ?? 0;
  const awayGames = awayEntry?.games ?? 0;
  const homeRating = homeEntry?.rating ?? null;
  const awayRating = awayEntry?.rating ?? null;

  if (!homeEntry) {
    gaps.push(`home ${homeTeam}: missing from schedule solve`);
  } else if (homeRating === null) {
    gaps.push(`home ${homeTeam}: insufficient sample (${homeGames} games < minGames)`);
  }

  if (!awayEntry) {
    gaps.push(`away ${awayTeam}: missing from schedule solve`);
  } else if (awayRating === null) {
    gaps.push(`away ${awayTeam}: insufficient sample (${awayGames} games < minGames)`);
  }

  if (!solve.converged || homeRating === null || awayRating === null) {
    return {
      enabled: true,
      converged: solve.converged,
      iterations: solve.iterations,
      dropbackNetDiff: null,
      rushNetDiff: null,
      additiveMarginDeltaPts: null,
      homeRating,
      awayRating,
      homeGames,
      awayGames,
      gaps,
    };
  }

  const dropbackNetDiff =
    homeRating.ratedOffDropbackEpaPerPlay -
    awayRating.ratedOffDropbackEpaPerPlay -
    (homeRating.ratedDefDropbackEpaPerPlayAllowed - awayRating.ratedDefDropbackEpaPerPlayAllowed);

  const rushNetDiff =
    homeRating.ratedOffRushEpaPerPlay -
    awayRating.ratedOffRushEpaPerPlay -
    (homeRating.ratedDefRushEpaPerPlayAllowed - awayRating.ratedDefRushEpaPerPlayAllowed);

  const eloScaleDelta =
    options.baselineEloMarginPts !== undefined
      ? (BK517_FITTED_2025_RIDGE_WEIGHTS.eloPredWeight - 1.0) * options.baselineEloMarginPts
      : 0.0;

  const additiveMarginDeltaPts =
    eloScaleDelta +
    BK517_FITTED_2025_RIDGE_WEIGHTS.dropbackNetWeight * dropbackNetDiff +
    BK517_FITTED_2025_RIDGE_WEIGHTS.rushNetWeight * rushNetDiff;

  return {
    enabled: true,
    converged: solve.converged,
    iterations: solve.iterations,
    dropbackNetDiff,
    rushNetDiff,
    additiveMarginDeltaPts,
    homeRating,
    awayRating,
    homeGames,
    awayGames,
    gaps,
  };
}

export function computeOpponentAdjustedEpaDiff(
  games: readonly TeamGameEpaSplit[],
  homeTeam: string,
  awayTeam: string,
  options: OpponentAdjustedEpaDiffOptions = {},
): OpponentAdjustedEpaDiffResult {
  if (options.enabled !== true) {
    return {
      enabled: false,
      converged: true,
      iterations: 0,
      dropbackNetDiff: null,
      rushNetDiff: null,
      additiveMarginDeltaPts: null,
      homeRating: null,
      awayRating: null,
      homeGames: 0,
      awayGames: 0,
      gaps: [`${OPP_ADJ_EPA_FLAG} is off`],
    };
  }
  const solve = computeOpponentAdjustedEpa(games, options);
  return computeOpponentAdjustedEpaDiffFromSolve(solve, homeTeam, awayTeam, options);
}
