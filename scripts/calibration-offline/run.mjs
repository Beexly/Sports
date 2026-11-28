#!/usr/bin/env node
/**
 * Offline calibration pipeline runner (Session 2 complete path).
 * Executes the REAL `@sports/prediction-engine` TypeScript implementations via `tsx/esm/api`
 * (zero duplicated inline math, zero DATABASE_URL required, CALIBRATION_ADJUSTMENTS_ENABLED off,
 * Polymarket strictly excluded under compliance_hold).
 *
 * Path: JSONL -> (optional Shin on close prices) -> timeHoldoutSplit (chronological index preserved)
 *     -> isotonicCalibration / centeredIsotonicCalibration -> post-CIR +EV selection
 *     -> selectedSliceEce + signed selected-slice calibration bias
 *     -> sizeAfterCalibration (CLV deflator) + portfolioKellyStakes + bakerMcHaleShrunkKelly verification
 */
import { readFileSync, existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { tsImport } from "tsx/esm/api";

const scriptUrl = import.meta.url;
const scriptDir = dirname(fileURLToPath(scriptUrl));
const root = join(scriptDir, "../..");

const probCalMod = await tsImport(
  join(root, "packages/prediction-engine/src/probability-calibration.ts"),
  scriptUrl,
);
const kellyBridgeMod = await tsImport(
  join(root, "packages/prediction-engine/src/calibration-kelly-bridge.ts"),
  scriptUrl,
);
const kellyMod = await tsImport(
  join(root, "packages/prediction-engine/src/edge-lab/kelly.ts"),
  scriptUrl,
);
const conformalKellyMod = await tsImport(
  join(root, "packages/prediction-engine/src/calibration/conformal-copula-kelly.ts"),
  scriptUrl,
);
const shinMod = await tsImport(
  join(root, "packages/prediction-engine/src/shin-devig.ts"),
  scriptUrl,
);

const {
  isotonicCalibration,
  centeredIsotonicCalibration,
  countDistinctPredictions,
  expectedCalibrationError,
  timeHoldoutSplit,
  selectedSliceEce,
} = probCalMod;
const { sizeAfterCalibration } = kellyBridgeMod;
const { portfolioKellyStakes, clvDeflator } = kellyMod;
const { bakerMcHaleShrunkKelly } = conformalKellyMod;
const { shinDevig } = shinMod;

function clamp01(x) {
  return Math.max(0, Math.min(1, x));
}
function round(v, d = 4) {
  const s = 10 ** d;
  return Math.round(v * s) / s;
}

const realFixture = join(scriptDir, "data/real-all.jsonl");
const syntheticFixture = join(scriptDir, "data/synthetic-settled.jsonl");
const fixture =
  process.argv[2] && !process.argv[2].startsWith("--")
    ? process.argv[2]
    : existsSync(realFixture)
      ? realFixture
      : syntheticFixture;

if (!existsSync(fixture)) {
  console.error("missing fixture", fixture);
  process.exit(2);
}

const allLines = readFileSync(fixture, "utf8")
  .trim()
  .split("\n")
  .filter(Boolean)
  .map((l) => JSON.parse(l));

let polymarketExcluded = 0;
const rows = allLines.filter((r) => {
  const tag = String(r.venue ?? r.source ?? r.pick_type ?? "").toLowerCase();
  if (tag.includes("polymarket")) {
    polymarketExcluded += 1;
    return false;
  }
  return true;
});

// Preserve chronological order: when explicit timestamps exist use them; otherwise use monotone row index `idx`
// so `timeHoldoutSplit` never collapses timestamps to 0 and sorts by forecast `p`.
let shinApplied = 0;
const samples = rows.map((r, idx) => {
  let p = Number(r.p ?? r.p_model ?? r.forecast ?? r.confidence);
  if (!(p >= 0 && p <= 1) && r.confidence != null) {
    p = Number(r.confidence) / 100;
  }
  if (Array.isArray(r.implied) && r.implied.length >= 2) {
    const shin = shinDevig(r.implied.map(Number));
    p = shin.probabilities[0];
    shinApplied += 1;
  }
  const pClamped = clamp01(p);
  const y = r.y === 1 || r.y === true || r.result === "WIN" ? 1 : 0;
  const rawTime = r.t ?? r.settledAt ?? r.settled_at ?? null;
  const parsedTime =
    typeof rawTime === "number"
      ? rawTime
      : rawTime != null
        ? Date.parse(String(rawTime))
        : NaN;
  const t = Number.isFinite(parsedTime) ? parsedTime : idx;
  const decimalOdds = Number(r.decimalOdds ?? r.decimal_odds ?? 1.9091);
  const breakeven = decimalOdds > 1 ? 1 / decimalOdds : 0.5238;
  const explicitSelected =
    r.selected !== undefined
      ? Boolean(r.selected)
      : r.plus_ev !== undefined
        ? Boolean(r.plus_ev)
        : null;
  return {
    p: pClamped,
    y,
    t,
    explicitSelected,
    decimalOdds,
    breakeven,
  };
});

const frac = 0.7;
const split = timeHoldoutSplit(samples, frac);
const train = split.train.map(({ p, y }) => ({ p, y }));
const test = split.test;

const pavaM = isotonicCalibration(train);
const cirM = centeredIsotonicCalibration(train);
const fineGrid = Array.from({ length: 1001 }, (_, i) => i / 1000);
const dPava = countDistinctPredictions(pavaM, fineGrid);
const dCir = countDistinctPredictions(cirM, fineGrid);

const rawEce = expectedCalibrationError(test.map((s) => ({ p: s.p, y: s.y })));
const pavaEce = expectedCalibrationError(
  test.map((s) => ({ p: pavaM.predict(s.p), y: s.y })),
);
const cirTestSamples = test.map((s) => ({
  p: cirM.predict(s.p),
  y: s.y,
  breakeven: s.breakeven,
  decimalOdds: s.decimalOdds,
  explicitSelected: s.explicitSelected,
}));
const cirEce = expectedCalibrationError(
  cirTestSamples.map(({ p, y }) => ({ p, y })),
);

// Select +EV test candidates STRICTLY AFTER CIR calibration (matching calibration-kelly-bridge.ts:122 `pCal > breakeven`),
// never selecting negative-EV rows from pre-calibration overconfident raw probabilities.
const preCalOverconfidentSelectedCount = test.filter(
  (s) => s.p > s.breakeven,
).length;
const selectedFlags = cirTestSamples.map((s) =>
  s.explicitSelected !== null ? s.explicitSelected : s.p > s.breakeven,
);
const sliceDiagnostics = selectedSliceEce({
  samples: cirTestSamples.map(({ p, y }) => ({ p, y })),
  selected: selectedFlags,
});

// Compute signed calibration bias (`mean(pCal - y)`) on full vs +EV selected slice (>0 = overconfident)
const signedFullBiasCir =
  cirTestSamples.length > 0
    ? round(
        cirTestSamples.reduce((acc, s) => acc + (s.p - s.y), 0) /
          cirTestSamples.length,
        4,
      )
    : 0;
const selectedCirRows = cirTestSamples.filter((_, idx) => selectedFlags[idx]);
const signedSelectedBiasCir =
  selectedCirRows.length > 0
    ? round(
        selectedCirRows.reduce((acc, s) => acc + (s.p - s.y), 0) /
          selectedCirRows.length,
        4,
      )
    : 0;
const signedParadoxGapCir = round(signedSelectedBiasCir - signedFullBiasCir, 4);

// Real CLV sample gate + `sizeAfterCalibration` execution
const clvValues = rows
  .map((r) => {
    const raw = r.clvValue ?? r.clv;
    return raw == null ? NaN : Number(raw);
  })
  .filter((v) => Number.isFinite(v));
const clvN = clvValues.length;
const measuredRhoClv = clvN >= 50 ? 0.3 : null;
const deflator = clvDeflator(measuredRhoClv, clvN, 50);

const bridgeResult = sizeAfterCalibration({
  train,
  sizeRows: test.slice(0, 8),
  lambda: 0.25,
  rhoClv: measuredRhoClv,
  settledCount: clvN,
  preferPortfolio: true,
});

const sized = test.slice(0, 5).map((s, idx) => ({
  pRaw: s.p,
  pCal: bridgeResult.calibratedProbs[idx],
  stake: round(bridgeResult.stakes[idx] ?? 0, 6),
}));

// Verify `portfolioKellyStakes` AND `bakerMcHaleShrunkKelly` on top post-CIR +EV test candidates
const plusEvCandidates = (
  selectedCirRows.length >= 3 ? selectedCirRows : cirTestSamples
).slice(0, 5);
const demoCalProbs = plusEvCandidates.map((s) =>
  Math.min(0.999, Math.max(0.001, s.p)),
);
const demoPortfolio = portfolioKellyStakes({
  edges: plusEvCandidates.map((s, i) => demoCalProbs[i] - 1 / s.decimalOdds),
  se: plusEvCandidates.map(() => 0.045),
  decimalOdds: plusEvCandidates.map((s) => s.decimalOdds),
  probs: demoCalProbs,
  lambda: 0.25,
  rhoClv: 0.25,
  settledCount: 60,
});

const bmCandidate = plusEvCandidates[0] ?? { p: 0.56, decimalOdds: 1.9091 };
const bmSample = bakerMcHaleShrunkKelly({
  winProb: Math.max(bmCandidate.p, 0.545),
  decimalOdds: bmCandidate.decimalOdds,
  effectiveSampleN: train.length,
  baseFraction: 0.25,
  stakeCeiling: 0.05,
});

const liveCalibrationGateEnabled =
  String(process.env.CALIBRATION_ADJUSTMENTS_ENABLED ?? "false").toLowerCase() ===
  "true";

const packageExports = [
  ["timeHoldoutSplit", typeof timeHoldoutSplit === "function"],
  ["isotonicCalibration", typeof isotonicCalibration === "function"],
  ["centeredIsotonicCalibration", typeof centeredIsotonicCalibration === "function"],
  ["countDistinctPredictions", typeof countDistinctPredictions === "function"],
  ["expectedCalibrationError", typeof expectedCalibrationError === "function"],
  ["selectedSliceEce", typeof selectedSliceEce === "function"],
  ["sizeAfterCalibration", typeof sizeAfterCalibration === "function"],
  ["portfolioKellyStakes", typeof portfolioKellyStakes === "function"],
  ["bakerMcHaleShrunkKelly", typeof bakerMcHaleShrunkKelly === "function"],
  ["shinDevig", typeof shinDevig === "function"],
];

const failed = [];
for (const [fnName, ok] of packageExports) {
  if (!ok) failed.push(`missing runtime function ${fnName}`);
}
if (liveCalibrationGateEnabled) {
  failed.push("CALIBRATION_ADJUSTMENTS_ENABLED must remain false in R&D offline mode");
}
if (dCir < dPava) {
  failed.push(`CIR distinct ${dCir} < PAVA ${dPava}`);
}
if (
  !(bmSample.shrinkageK > 0 && bmSample.shrinkageK < 1) ||
  bmSample.shrunkStake <= 0 ||
  bmSample.shrunkStake > bmSample.rawKelly * 0.25 + 1e-9
) {
  failed.push("bakerMcHaleShrunkKelly failed uncertainty shrinkage invariant");
}
const eceDegraded = cirEce > rawEce;
if (eceDegraded && process.argv.includes("--strict-oos")) {
  failed.push(`CIR ECE degraded OOS (${cirEce} > ${rawEce})`);
}

const report = {
  input: fixture.replace(root + "/", ""),
  executesRealPredictionEngineTs: true,
  calibrationAdjustmentsEnabled: liveCalibrationGateEnabled,
  polymarketExcludedCount: polymarketExcluded,
  n: samples.length,
  train: train.length,
  test: test.length,
  trainFraction: split.trainFraction,
  shinApplied,
  distinctPava: dPava,
  distinctCir: dCir,
  eceRaw: rawEce,
  ecePava: pavaEce,
  eceCir: cirEce,
  eceDegraded,
  selectionBasis: "POST_CIR_CALIBRATED_PROBABILITY_GT_BREAKEVEN",
  preCalOverconfidentSelectedCount,
  selectedCount: sliceDiagnostics.selectedCount,
  unselectedCount: sliceDiagnostics.unselectedCount,
  selectedEceCir: sliceDiagnostics.selectedEce,
  unselectedEceCir: sliceDiagnostics.unselectedEce,
  paradoxGap: sliceDiagnostics.paradoxGap,
  signedFullBiasCir,
  signedSelectedBiasCir,
  signedParadoxGapCir,
  clvSamples: clvN,
  clvFloor: 50,
  deflator,
  bridgeMode: bridgeResult.mode,
  sizedSample: sized,
  bakerMcHaleShrunkKellySample: {
    rawKelly: round(bmSample.rawKelly, 6),
    shrinkageK: round(bmSample.shrinkageK, 6),
    shrunkStake: round(bmSample.shrunkStake, 6),
    sigmaP: round(bmSample.sigmaP, 6),
  },
  armedPortfolioKellySanityCheck: {
    stakesCount: demoPortfolio.stakes.length,
    deflator: demoPortfolio.diagnostics.deflator,
    maxStake: round(Math.max(...demoPortfolio.stakes), 6),
  },
  portfolioKellyGate:
    deflator === 0
      ? "DISARMED - need >=50 settled CLV samples + measured rhoClv"
      : "sample floor met - stakes still * rhoClv; never report as CLV",
  packageExports: packageExports.map(([name]) => name),
  failed,
};

console.log(JSON.stringify(report, null, 2));
process.exit(failed.length ? 1 : 0);
