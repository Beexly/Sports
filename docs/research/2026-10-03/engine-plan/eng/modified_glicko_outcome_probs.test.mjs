import assert from "node:assert/strict";
import { modifiedGlickoOutcomeProbs } from "./modified_glicko_outcome_probs.mjs";

let passed = 0;
function check(name, fn) {
  fn();
  passed += 1;
  console.log("ok", name);
}

const alphas = { crowd: 0.1, logistic: 0.05, a1: 0.0, a2: 0.0 };
const betas = { b0: 0.0, b1: 0.0, b2: 0.0 };

check("eq 10-12 equal teams home win > draw when x=1", () => {
  const r = modifiedGlickoOutcomeProbs(0, 0, 1, 0, alphas, betas);
  assert.equal(r.ok, true);
  assert.ok(r.pWin > r.pDraw);
  assert.ok(Math.abs(r.pWin + r.pLoss + r.pDraw - 1) < 1e-10);
});

check("neutral x=0 equal teams equal win loss", () => {
  const r = modifiedGlickoOutcomeProbs(0, 0, 0, 0, alphas, betas);
  assert.equal(r.ok, true);
  assert.ok(Math.abs(r.pWin - r.pLoss) < 1e-10);
});

check("non-finite theta fails closed", () => {
  const r = modifiedGlickoOutcomeProbs(NaN, 0, 1, 0, alphas, betas);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "non_finite_theta_i");
});

check("invalid venue fails closed", () => {
  const r = modifiedGlickoOutcomeProbs(0, 0, 2, 0, alphas, betas);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "invalid_venue_x");
});

check("invalid alphas fails closed", () => {
  const r = modifiedGlickoOutcomeProbs(0, 0, 1, 0, {}, betas);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "invalid_alphas");
});

console.log("TEST_COUNT", passed);
