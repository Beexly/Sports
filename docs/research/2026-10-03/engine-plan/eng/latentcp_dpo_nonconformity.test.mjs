import assert from "node:assert/strict";
import { latentcpDpoNonconformity } from "./latentcp_dpo_nonconformity.mjs";

let passed = 0;
function check(name, fn) {
  fn();
  passed += 1;
  console.log("ok", name);
}

check("eq 6 score is -log of pilot probability", () => {
  const r = latentcpDpoNonconformity(0.5);
  assert.equal(r.ok, true);
  assert.ok(Math.abs(r.score - (-Math.log(0.5))) < 1e-12);
  assert.equal(r.pilotProb, 0.5);
});

check("probability 1 yields zero nonconformity", () => {
  const r = latentcpDpoNonconformity(1);
  assert.equal(r.ok, true);
  assert.equal(r.score, 0);
});

check("non-finite probability fails closed", () => {
  const r = latentcpDpoNonconformity(NaN);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "non_finite_pilot_prob");
  assert.equal(r.score, undefined);
});

check("zero probability fails closed", () => {
  const r = latentcpDpoNonconformity(0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "pilot_prob_out_of_unit_interval");
});

check("probability greater than 1 fails closed", () => {
  const r = latentcpDpoNonconformity(1.1);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "pilot_prob_out_of_unit_interval");
});

console.log("tests_passed", passed);
