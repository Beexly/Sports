import { tournamentFullConformalQuantile } from "./tournament_full_conformal_quantile.mjs";

function assert(cond, msg) {
  if (!cond) throw new Error(msg || "assertion failed");
}

const scores = [1, 3, 2, 5, 4];
const alpha = 0.2;
const r = tournamentFullConformalQuantile(scores, alpha);
assert(r.ok === true, "should ok");
assert(typeof r.quantile === "number", "quantile number");
assert(r.n === 5, "n");

const bad = tournamentFullConformalQuantile([], 0.1);
assert(bad.ok === false, "empty fails closed");
assert(bad.reason === "empty_scores", "reason");

const badAlpha = tournamentFullConformalQuantile(scores, 1.5);
assert(badAlpha.ok === false, "bad alpha fails closed");

const nanScore = tournamentFullConformalQuantile([1, NaN], 0.1);
assert(nanScore.ok === false, "nan fails closed");

console.log("tests passed: 4");
