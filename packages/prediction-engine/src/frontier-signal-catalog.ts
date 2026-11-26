/**
 * Frontier Signal Catalog - canonical on-main registry of high-leverage NFL
 * team strength, trench pressure, QB EPA+CPOE, turnover regression, and CLV
 * signals linked directly to verified modules in `packages/prediction-engine/src/`.
 *
 * Pure data + lookup helpers. Zero I/O, zero MODEL_VERSION mutation.
 */

export const SIGNAL_WEIGHT_FLOOR = 0.05;
export const SIGNAL_WEIGHT_CANDIDATE = 0.25;

export interface FrontierSignalSpec {
  readonly id: string;
  readonly domain: "team_strength" | "trench" | "quarterback" | "turnovers" | "market_clv";
  readonly modulePath: string;
  readonly testPath: string;
  readonly flagName: string | null;
  readonly lineFreeTrack1: boolean;
  readonly shrinkageMethod: string;
}

export const FRONTIER_SIGNAL_CATALOG: readonly FrontierSignalSpec[] = [
  {
    id: "strength.opp_adj_epa",
    domain: "team_strength",
    modulePath: "packages/prediction-engine/src/signals/opponent-adjusted-epa-diff.ts",
    testPath: "packages/prediction-engine/src/signals/__tests__/opponent-adjusted-epa-diff.test.ts",
    flagName: "OPP_ADJ_EPA_ENABLED",
    lineFreeTrack1: true,
    shrinkageMethod: "Iterative opponent schedule netting + DAVE preseason prior decay (BK-517 OOS verified)",
  },
  {
    id: "trench.pressure_matchup",
    domain: "trench",
    modulePath: "packages/prediction-engine/src/signals/pressure-matchup.ts",
    testPath: "packages/prediction-engine/src/signals/__tests__/pressure-matchup.test.ts",
    flagName: "PRESSURE_MATCHUP_ENABLED",
    lineFreeTrack1: true,
    shrinkageMethod: "EB 120-dropback log-odds interaction + weak-link OL + STRAIN + silent-count",
  },
  {
    id: "qb.epa_cpoe_composite",
    domain: "quarterback",
    modulePath: "packages/prediction-engine/src/signals/qb-epa-cpoe.ts",
    testPath: "packages/prediction-engine/src/signals/__tests__/qb-epa-cpoe.test.ts",
    flagName: "QB_EPA_CPOE_ENABLED",
    lineFreeTrack1: true,
    shrinkageMethod: "EB 180-dropback shrinkage + 0.972 weekly decay + 0.58x backup switch damping",
  },
  {
    id: "turnovers.expected_diff",
    domain: "turnovers",
    modulePath: "packages/prediction-engine/src/signals/expected-turnover-diff.ts",
    testPath: "packages/prediction-engine/src/signals/__tests__/expected-turnover-diff.test.ts",
    flagName: "EXPECTED_TURNOVER_DIFF_ENABLED",
    lineFreeTrack1: true,
    shrinkageMethod: "50/50 fumble recovery binomial regression + INT occurrence separation",
  },
  {
    id: "market.clv_features",
    domain: "market_clv",
    modulePath: "packages/prediction-engine/src/market-clv-features.ts",
    testPath: "packages/prediction-engine/src/__tests__/market-clv-features.test.ts",
    flagName: "MARKET_CLV_FEATURES_ENABLED",
    lineFreeTrack1: false,
    shrinkageMethod: "De-vigged open-vs-close CLV basis points (Track-2 post-anchor evaluation)",
  },
] as const;

export function findFrontierSignal(id: string): FrontierSignalSpec | undefined {
  return FRONTIER_SIGNAL_CATALOG.find((s) => s.id === id);
}
