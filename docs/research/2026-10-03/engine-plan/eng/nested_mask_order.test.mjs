import { isNestedMask } from "./nested_mask_order.mjs";
import assert from "node:assert/strict";

function testFailClosedEmpty() {
  const r = isNestedMask([], [1]);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "invalid_mask_shape");
}

function testFailClosedMismatch() {
  const r = isNestedMask([1, 0], [1]);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "invalid_mask_shape");
}

function testFailClosedNonBinary() {
  const r = isNestedMask([1, 2], [1, 1]);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "non_binary_mask_prime");
}

function testNestedTrue() {
  // [1,0] ⪯ [1,1]
  const r = isNestedMask([1, 0], [1, 1]);
  assert.equal(r.ok, true);
  assert.equal(r.nested, true);
}

function testNestedFalse() {
  // [1,1] not ⪯ [1,0]
  const r = isNestedMask([1, 1], [1, 0]);
  assert.equal(r.ok, true);
  assert.equal(r.nested, false);
}

function testEqual() {
  const r = isNestedMask([0, 1], [0, 1]);
  assert.equal(r.ok, true);
  assert.equal(r.nested, true);
}

testFailClosedEmpty();
testFailClosedMismatch();
testFailClosedNonBinary();
testNestedTrue();
testNestedFalse();
testEqual();
console.log("6 tests passed");
