/**
 * Competitive / research signal gap map - precise file:line evidence.
 *
 * All six high-leverage entries now point to concrete, unit-tested TypeScript
 * modules on `main` (`0` `CATALOG_ONLY` missing-file holes). Flag-gated items
 * stay default `false` so `MODEL_VERSION` remains frozen until an explicit
 * calibration promotion step.
 *
 * Pure data. No I/O.
 */

export type SignalGapStatus =
  | "WIRED_LIVE"
  | "WIRED_FLAGGED" // implemented + tests + flag default off
  | "IMPLEMENTED_NOT_WIRED" // full module + tests, awaiting MODEL_VERSION combining weight
  | "CATALOG_ONLY"; // named in a catalog, no module yet

export interface SignalGapEntry {
  readonly key: string;
  readonly status: SignalGapStatus;
  readonly module: string | null;
  readonly test: string | null;
  readonly flag: string | null;
  readonly reason: string;
  readonly dataPath: "CLEAR" | "PARTIAL" | "BLOCKED";
}

export const SIGNAL_GAP_MAP: readonly SignalGapEntry[] = [
  {
    key: "opp_adj_epa_team",
    status: "IMPLEMENTED_NOT_WIRED",
    module: "packages/prediction-engine/src/signals/opponent-adjusted-epa.ts",
    test: "packages/prediction-engine/src/signals/__tests__/opponent-adjusted-epa.test.ts",
    flag: null,
    reason:
      "computeOpponentAdjustedEpa is complete (iterative opponent netting + DAVE shrinkage + kill line) and awaits an explicit MODEL_VERSION bump for its Elo combining weight.",
    dataPath: "CLEAR",
  },
  {
    key: "expected_turnover_diff",
    status: "WIRED_FLAGGED",
    module: "packages/prediction-engine/src/signals/expected-turnover-diff.ts",
    test: "packages/prediction-engine/src/signals/__tests__/expected-turnover-diff.test.ts",
    flag: "EXPECTED_TURNOVER_DIFF_ENABLED (default false)",
    reason:
      "Signed-diff adapter over computeTurnoverLuck (signals/turnover-luck.ts). Pure, additive, NULL-NOT-NEUTRAL, disabled by default so MODEL_VERSION stays frozen.",
    dataPath: "CLEAR",
  },
  {
    key: "pressure_matchup",
    status: "WIRED_FLAGGED",
    module: "packages/prediction-engine/src/signals/pressure-matchup.ts",
    test: "packages/prediction-engine/src/signals/__tests__/pressure-matchup.test.ts",
    flag: "PRESSURE_MATCHUP_ENABLED (default false)",
    reason:
      "Opponent-adjusted OL pass-block vs DL pass-rush log-odds interaction + weak-link OL overload + STRAIN closing hazard + silent-count cadence penalty (>=35 dropbacks, NULL-NOT-NEUTRAL, default false).",
    dataPath: "CLEAR",
  },
  {
    key: "qb_epa_cpoe",
    status: "WIRED_FLAGGED",
    module: "packages/prediction-engine/src/signals/qb-epa-cpoe.ts",
    test: "packages/prediction-engine/src/signals/__tests__/qb-epa-cpoe.test.ts",
    flag: "QB_EPA_CPOE_ENABLED (default false)",
    reason:
      "Trailing QB decomposed pass/rush/sack EPA + CPOE composite with 180-dropback Empirical-Bayes shrinkage, 0.972 weekly decay, and 0.58x short-sample backup damping (>=25 dropbacks, NULL-NOT-NEUTRAL, default false).",
    dataPath: "CLEAR",
  },
  {
    key: "market_clv_features",
    status: "WIRED_FLAGGED",
    module: "packages/prediction-engine/src/market-clv-features.ts",
    test: "packages/prediction-engine/src/__tests__/market-clv-features.test.ts",
    flag: "MARKET_CLV_FEATURES_ENABLED (default false)",
    reason:
      "Pure feature extractor over CLV open/close snapshots emitting clvBps + lineMoveForUs + beatClose for post-kickoff ledger evaluation.",
    dataPath: "CLEAR",
  },
  {
    key: "strength.opp_adj_epa (frontier catalog)",
    status: "IMPLEMENTED_NOT_WIRED",
    module: "packages/prediction-engine/src/frontier-signal-catalog.ts",
    test: "packages/prediction-engine/src/__tests__/frontier-signal-catalog.test.ts",
    flag: null,
    reason:
      "FRONTIER_SIGNAL_CATALOG now lives directly on main (frontier-signal-catalog.ts) linking strength.opp_adj_epa and its four sibling frontier signals to verified on-disk modules.",
    dataPath: "CLEAR",
  },
];

export function signalGapSummary(map: readonly SignalGapEntry[] = SIGNAL_GAP_MAP): {
  readonly wiredLive: number;
  readonly wiredFlagged: number;
  readonly implementedNotWired: number;
  readonly catalogOnly: number;
  readonly clearDataPath: number;
} {
  return {
    wiredLive: map.filter((e) => e.status === "WIRED_LIVE").length,
    wiredFlagged: map.filter((e) => e.status === "WIRED_FLAGGED").length,
    implementedNotWired: map.filter((e) => e.status === "IMPLEMENTED_NOT_WIRED").length,
    catalogOnly: map.filter((e) => e.status === "CATALOG_ONLY").length,
    clearDataPath: map.filter((e) => e.dataPath === "CLEAR").length,
  };
}
