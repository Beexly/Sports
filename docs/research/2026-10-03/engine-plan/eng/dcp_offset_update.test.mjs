import { dcpOffsetUpdate } from "./dcp_offset_update.mjs";

function assert(cond, msg) {
  if (!cond) throw new Error(msg);
}

const good = dcpOffsetUpdate(0, 1, 0.1, 0.05);
assert(good.ok && good.b === 0.045, "miss increases offset");

const good2 = dcpOffsetUpdate(0.045, 0, 0.1, 0.05);
assert(good2.ok && Math.abs(good2.b - 0.04) < 1e-12, "hit decreases offset");

const badE = dcpOffsetUpdate(0, 0.5, 0.1, 0.05);
assert(!badE.ok && badE.reason === "e_not_binary", "non-binary e fails closed");

const badAlpha = dcpOffsetUpdate(0, 1, 1.5, 0.05);
assert(!badAlpha.ok && badAlpha.reason === "alpha_not_in_open_unit_interval", "bad alpha fails closed");

const badEta = dcpOffsetUpdate(0, 1, 0.1, -0.01);
assert(!badEta.ok && badEta.reason === "etaB_not_nonnegative_finite", "negative eta fails closed");

const badB = dcpOffsetUpdate(NaN, 1, 0.1, 0.05);
assert(!badB.ok && badB.reason === "b_not_finite", "non-finite b fails closed");

console.log("dcp_offset_update tests passed: 6");
