import { ssmJointLogDensity } from "./ssm_joint_law.mjs";
import assert from "node:assert/strict";

// Fail-closed tests
assert.deepEqual(ssmJointLogDensity([], [], []), { ok: false, reason: "empty_initial" });
assert.deepEqual(ssmJointLogDensity([0], null, []), { ok: false, reason: "non_array_inputs" });
assert.deepEqual(ssmJointLogDensity([NaN], [], []), { ok: false, reason: "non_finite_initial" });
assert.deepEqual(ssmJointLogDensity([0], [Infinity], []), { ok: false, reason: "non_finite_transition" });
assert.deepEqual(ssmJointLogDensity([0], [0], [-Infinity]), { ok: false, reason: "non_finite_observation" });

// Success case: log density is sum
const result = ssmJointLogDensity([-1, -2], [-0.5, -0.5], [-3]);
assert.equal(result.ok, true);
assert.equal(result.logDensity, -7);

console.log("all tests passed");
