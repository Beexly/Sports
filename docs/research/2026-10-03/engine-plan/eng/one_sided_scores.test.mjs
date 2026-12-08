import { oneSidedScores } from "./one_sided_scores.mjs";

function assert(cond, msg) {
  if (!cond) throw new Error(msg);
}

const good = oneSidedScores(1.5, 1.0, 2.0);
assert(good.ok && Math.abs(good.sLo - 0.5) < 1e-12 && Math.abs(good.sHi - (-0.5)) < 1e-12, "basic scores");

const badY = oneSidedScores(NaN, 1, 2);
assert(!badY.ok && badY.reason === "non_finite_y", "y fail closed");

const badLo = oneSidedScores(1, Infinity, 2);
assert(!badLo.ok && badLo.reason === "non_finite_ylo", "ylo fail closed");

const badHi = oneSidedScores(1, 0, NaN);
assert(!badHi.ok && badHi.reason === "non_finite_yhi", "yhi fail closed");

console.log("one_sided_scores tests passed");
