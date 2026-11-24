import { pinballLoss } from "./pinball_loss.mjs";

function assert(cond, msg) {
  if (!cond) throw new Error(msg);
}

const good = pinballLoss(1.5, 1.0, 0.1);
assert(good.ok && Math.abs(good.loss - 0.05) < 1e-12, "under residual positive");

const over = pinballLoss(0.5, 1.0, 0.1);
assert(over.ok && Math.abs(over.loss - 0.45) < 1e-12, "over residual negative");

const badAlpha = pinballLoss(1, 1, 0);
assert(!badAlpha.ok && badAlpha.reason === "alpha_out_of_unit_interval", "alpha fail closed");

const badY = pinballLoss(NaN, 1, 0.5);
assert(!badY.ok && badY.reason === "non_finite_y", "y fail closed");

console.log("pinball_loss tests passed");
