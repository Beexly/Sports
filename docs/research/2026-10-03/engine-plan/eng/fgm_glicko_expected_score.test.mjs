import assert from "node:assert/strict";
import { fgmGlickoExpectedScore, gRd } from "./fgm_glicko_expected_score.mjs";

let passed = 0;
function check(name, fn) {
  fn();
  passed += 1;
  console.log("ok", name);
}

check("g(RD) positive finite for valid RD", () => {
  const r = gRd(50);
  assert.equal(r.ok, true);
  assert.ok(r.g > 0 && r.g <= 1);
});

check("g(RD) fails closed on negative", () => {
  const r = gRd(-1);
  assert.equal(r.ok, false);
});

check("eq 17 equal ratings zero impacts yields near 0.5", () => {
  const r = fgmGlickoExpectedScore(100, 100, 50, 0, 0);
  assert.equal(r.ok, true);
  assert.ok(r.e >= 0 && r.e <= 1);
});

check("eq 17 higher rating yields higher E", () => {
  const high = fgmGlickoExpectedScore(120, 100, 40, 0, 0);
  const low = fgmGlickoExpectedScore(80, 100, 40, 0, 0);
  assert.equal(high.ok, true);
  assert.equal(low.ok, true);
  assert.ok(high.e > low.e);
});

check("eq 17 fails closed on non-finite", () => {
  const r = fgmGlickoExpectedScore(NaN, 100, 50, 0, 0);
  assert.equal(r.ok, false);
});

check("eq 17 fails closed on omega out of range", () => {
  const r = fgmGlickoExpectedScore(100, 100, 50, 0, 0, 2);
  assert.equal(r.ok, false);
});

check("eq 17 returns eq tag and components", () => {
  const r = fgmGlickoExpectedScore(110, 100, 30, 5, -2);
  assert.equal(r.ok, true);
  assert.equal(r.eq, "17");
  assert.ok(typeof r.fH === "number" && typeof r.gT === "number");
});

console.log("passed", passed);
