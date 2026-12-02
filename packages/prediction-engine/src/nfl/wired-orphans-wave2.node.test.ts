import test from "node:test";
import assert from "node:assert/strict";

import * as echartsSpecs from "./redline-echarts-specs.js";
import * as reasoningTrace from "../reasoning-trace.js";
import * as jackknifePlus from "../calibration/jackknife-plus.js";
import * as multicalibAuditPatch from "../calibration/multicalib-audit-patch.js";
import * as shadowEprocess from "../shadow-calibration-eprocess.js";
import * as zipHurdle from "../edge-lab/kernel/slots/zip-hurdle.js";
import * as betaBinomial from "../edge-lab/kernel/slots/beta-binomial.js";
import * as negBinomial from "../edge-lab/kernel/slots/neg-binomial.js";
import * as lognormalTail from "../edge-lab/kernel/slots/lognormal-tail.js";
import * as censoredCount from "../edge-lab/kernel/slots/censored-count.js";
import * as essSlot from "../edge-lab/kernel/slots/ess.js";
import * as gmmEm from "../edge-lab/kernel/gmm-em.js";
import * as closeTruth from "../edge-lab/close-truth.js";
import * as linePathFeatures from "../edge-lab/line-path-features.js";
import * as drawdownGovernors from "../decision/drawdown-governors.js";
import * as leakageAntipatterns from "../guards/leakage-antipatterns.js";
import * as clvFeasibility from "../clv-feasibility.js";
import * as marketLieDetector from "../market-lie-detector.js";
import * as hfaBiasAudit from "../ratings/hfa-bias-audit.js";
import * as expectedInfoGain from "../expected-info-gain.js";

test("wave-2 wired modules and echarts semantic specs expose live exports", () => {
  const loaded = {
    echartsSpecs,
    reasoningTrace,
    jackknifePlus,
    multicalibAuditPatch,
    shadowEprocess,
    zipHurdle,
    betaBinomial,
    negBinomial,
    lognormalTail,
    censoredCount,
    essSlot,
    gmmEm,
    closeTruth,
    linePathFeatures,
    drawdownGovernors,
    leakageAntipatterns,
    clvFeasibility,
    marketLieDetector,
    hfaBiasAudit,
    expectedInfoGain,
  };
  for (const [name, mod] of Object.entries(loaded)) {
    assert.ok(Object.keys(mod).length > 0, `Module ${name} has zero runtime exports`);
  }
});
