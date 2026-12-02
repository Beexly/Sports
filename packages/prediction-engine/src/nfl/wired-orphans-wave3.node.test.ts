import test from "node:test";
import assert from "node:assert/strict";

import * as signalRegistry from "../signal-registry.js";
import * as emissionGateHarness from "../edge-lab/emission-gate-harness.js";
import * as literatureGrader from "../literature/literature-concept-grader.js";
import * as realSignalAdapters from "../engine/real-signal-adapters.js";
import * as rankFirstGate from "../evaluation/2609-19354-rank-first-gate.js";
import * as arxivHnswBridge from "../literature/arxiv-hnsw-bridge.js";
import * as extendedSignalAdapters from "../engine/extended-signal-adapters.js";
import * as mveModelJs from "../research/mve-model-js.js";
import * as reasoningResponsiveness from "../engine/reasoning-responsiveness.js";
import * as edgeType from "../edge-type.js";
import * as ingameSoccer from "../ingame-soccer.js";
import * as engineRecommendation from "../engine-recommendation.js";
import * as riskSeekingSymreg from "../invention/1912-04871v4-risk-seeking-symreg.js";
import * as reasoningTraceRender from "../reasoning-trace-render.js";
import * as calibrationFitSlot from "../edge-lab/kernel/slots/calibration-fit.js";
import * as pickAutopsy from "../pick-autopsy.js";
import * as nflIncentiveCalendar from "../edge-lab/features/nfl-incentive-calendar.js";
import * as publishTimeMarketP from "../publish-time-market-p.js";
import * as marketGravityTemporal from "../market-gravity-temporal.js";
import * as tradeAnalyzer from "../fantasy/trade-analyzer.js";
import * as sovereignEdgeIndex from "../sovereign-edge-index.js";
import * as instrumentedEprocess from "../instrumented-eprocess.js";
import * as preSealSamplers from "../gse-pre-seal/samplers.js";
import * as preSealDevigHelper from "../gse-pre-seal/devig-helper.js";
import * as ruinSafety from "../decision/ruin-safety.js";
import * as sitrepVetoes from "../sitrep-vetoes.js";
import * as steamBaselines from "../edge-lab/steam-baselines.js";
import * as draftCopilot from "../fantasy/draft-copilot.js";
import * as gseMethodSpec from "../gse-method-spec.js";
import * as empiricalRateTeacher from "../empirical-rate-teacher.js";
import * as narrativeSignal from "../narrative-signal.js";
import * as discoveryEngine from "../discovery-engine.js";
import * as poissonIts from "../edge-lab/poisson-its.js";
import * as isotonicCalibration from "../calibration/isotonic-calibration.js";
import * as suppressionCurve from "../suppression-curve.js";
import * as blockBootstrapSlot from "../edge-lab/kernel/slots/block-bootstrap.js";
import * as mmcContribution from "../edge-lab/features/mmc-contribution.js";
import * as filmBacktest2024 from "../film-features/backtest/film-backtest-2024.js";
import * as epaContext from "../reasoning/epa-context.js";
import * as crpsCompare from "../edge-lab/kernel/crps-compare.js";

test("wave-3 wired orphan batch (40 pure TS modules) expose live exports", () => {
  const mods = {
    signalRegistry,
    emissionGateHarness,
    literatureGrader,
    realSignalAdapters,
    rankFirstGate,
    arxivHnswBridge,
    extendedSignalAdapters,
    mveModelJs,
    reasoningResponsiveness,
    edgeType,
    ingameSoccer,
    engineRecommendation,
    riskSeekingSymreg,
    reasoningTraceRender,
    calibrationFitSlot,
    pickAutopsy,
    nflIncentiveCalendar,
    publishTimeMarketP,
    marketGravityTemporal,
    tradeAnalyzer,
    sovereignEdgeIndex,
    instrumentedEprocess,
    preSealSamplers,
    preSealDevigHelper,
    ruinSafety,
    sitrepVetoes,
    steamBaselines,
    draftCopilot,
    gseMethodSpec,
    empiricalRateTeacher,
    narrativeSignal,
    discoveryEngine,
    poissonIts,
    isotonicCalibration,
    suppressionCurve,
    blockBootstrapSlot,
    mmcContribution,
    filmBacktest2024,
    epaContext,
    crpsCompare,
  };
  for (const [name, mod] of Object.entries(mods)) {
    assert.ok(Object.keys(mod).length > 0, `Wave-3 module ${name} has zero runtime exports`);
  }
});
