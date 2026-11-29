/**
 * End-to-End Verification Suite for:
 *  1. Sovereign V61 + 9-Stage DAG + 5-Gate -> apps/web execution_receipt bridge
 *  2. Adversarial fail-closed tampering rejection (gates_1_to_5_pass, ESS > 12.42,
 *     55/100 filler injection, SHA-256 mismatch, Jacobs inactive guard)
 *  3. /record Sniper 5 Era vs collapsed Pre-Turnaround Dev Archive separation
 *  4. 9-route Whop checkout mapping + OpenGraph /api/og + Trust-Gate copy fence
 */

import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import {
  CANONICAL_9_STAGE_DAG,
  SovereignExecutionReceiptError,
  loadVerifiedWeek12SovereignSlate,
  verifySovereignExecutionReceipt,
} from "../../apps/web/lib/slate/sovereign-week12-loader";
import {
  PUBLIC_STOREFRONT_AND_OG_PATHS,
  WHOP_CHECKOUT_PLAN_MAP,
  isPublicStorefrontOrPreviewRoute,
  normalizePublicSlateHeading,
  resolveWhopCheckoutTarget,
} from "../../apps/web/lib/conversion/week12-primetime-config";

const repoRoot = path.resolve(__dirname, "..", "..");

// 1. Verify live compiled Sovereign V61 Week 12 web slate & cryptographic receipt
const slate = loadVerifiedWeek12SovereignSlate();
assert(slate !== null, "Expected week12-sovereign-sealed-slate.json to exist and load");
assert.equal(slate.season, 2026);
assert.equal(slate.week, 12);
assert.equal(slate.window_label, "Sealed Member Slate (2026 Week 12 Sunday Main Slate & MNF)");
assert.equal(slate.execution_receipt.gates_1_to_5_pass, true);
assert.ok(slate.execution_receipt.kernels_invoked_count >= 556);
assert.ok(slate.execution_receipt.equations_verified_count >= 10298);
assert.deepEqual(slate.execution_receipt.dag_stages_executed, [...CANONICAL_9_STAGE_DAG]);
assert.equal(slate.execution_receipt.sinkhorn_scratched_jacobs_mass, 0);
assert.ok(slate.execution_receipt.sinkhorn_l1_residual <= 1e-12);
assert.ok(slate.execution_receipt.n_over_ess_ratio <= 12.42);
assert.equal(slate.execution_receipt.josh_jacobs_excluded, true);
assert.equal(slate.execution_receipt.parsons_franklin_active_guarded, true);
assert.equal(slate.execution_receipt.zero_55_filler_enforced, true);
assert.equal(slate.counts.publish_public_unredacted, 0);
assert.ok(slate.documented_passes.length >= 4);

// 2. Verify adversarial tampering fails closed immediately
assert.throws(
  () =>
    verifySovereignExecutionReceipt({
      ...slate.execution_receipt,
      gates_1_to_5_pass: false,
    }),
  SovereignExecutionReceiptError,
);
assert.throws(
  () =>
    verifySovereignExecutionReceipt({
      ...slate.execution_receipt,
      n_over_ess_ratio: 15.0,
    }),
  SovereignExecutionReceiptError,
);
assert.throws(
  () =>
    verifySovereignExecutionReceipt({
      ...slate.execution_receipt,
      josh_jacobs_excluded: false,
    }),
  SovereignExecutionReceiptError,
);
assert.throws(
  () =>
    verifySovereignExecutionReceipt({
      ...slate.execution_receipt,
      kernels_invoked_count: 557, // mutating payload without updating receipt_sha256
    }),
  SovereignExecutionReceiptError,
);

// 3. Verify all 9 Whop checkout routes resolve to exact plan_* URLs
const expectedRoutes: Array<[string, string | undefined, string]> = [
  ["primetime-showdown-pack", undefined, "plan_0hpAyNY6P0kCg"],
  ["thanksgiving-5game-pack", undefined, "plan_7PAdKsKwd0I4e"],
  ["sunday-full-slate-pack", undefined, "plan_dtbuLS510yf7z"],
  ["season-membership", "founding-monthly", "plan_38ybjdK4BU88I"],
  ["gse-pro-founding", undefined, "plan_38ybjdK4BU88I"],
  ["season-membership", "standard-monthly", "plan_RfS7KJHdLIbA3"],
  ["gse-elite", undefined, "plan_RfS7KJHdLIbA3"],
  ["season-membership", "rest-of-season", "plan_uQBNjfb1VOsWu"],
  ["gse-pro-rest-of-season", undefined, "plan_uQBNjfb1VOsWu"],
];
for (const [slug, plan, expectedPlanId] of expectedRoutes) {
  const url = resolveWhopCheckoutTarget(slug, plan);
  assert(
    url === `https://whop.com/checkout/${expectedPlanId}`,
    `Expected ${slug} (${plan ?? "default"}) -> ${expectedPlanId}, got ${url}`,
  );
}
assert.equal(Object.keys(WHOP_CHECKOUT_PLAN_MAP).length, 10);

// 4. Verify public storefront & social preview bot allow-list + Week 12 label normalizer
for (const route of PUBLIC_STOREFRONT_AND_OG_PATHS) {
  assert.equal(isPublicStorefrontOrPreviewRoute(route), true, `Expected ${route} public`);
}
assert.equal(isPublicStorefrontOrPreviewRoute("/admin"), false);
assert.equal(isPublicStorefrontOrPreviewRoute("/cockpit"), false);
assert.equal(
  normalizePublicSlateHeading("Sealed Member Slate (2026 Week 11)"),
  "Sealed Member Slate (2026 Week 12 Holiday Window)",
);

// 5. Verify /record, /calibration, /research, and /performance exclude obsolete dev/scraper pipeline counts
const recordSrc = fs.readFileSync(
  path.join(repoRoot, "apps/web/app/record/page.tsx"),
  "utf-8",
);
const calibrationSrc = fs.readFileSync(
  path.join(repoRoot, "apps/web/app/calibration/page.tsx"),
  "utf-8",
);
const researchSrc = fs.readFileSync(
  path.join(repoRoot, "apps/web/app/research/page.tsx"),
  "utf-8",
);
const performanceSrc = fs.readFileSync(
  path.join(repoRoot, "apps/web/app/performance/page.tsx"),
  "utf-8",
);

assert(recordSrc.includes('data-testid="sniper5-era-cutover"'));
assert(recordSrc.includes('data-testid="official-published-record"'));
assert(recordSrc.includes("PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS"));
assert(!recordSrc.includes("ledger.pipeline"), "Un-published dev/scraper pipeline counts (2388-2029-32 / -324.28u) must never appear on /record");
assert(!recordSrc.includes("Full settlement pipeline"), "Giant un-gated pipeline hero must be retired");
assert(!recordSrc.includes("commitments.samples"), "July 2026 MLB dev-test sample rows must not render on /record");
assert(!recordSrc.includes("recentSettlements.rows"), "Un-published -1020 NBA/NCAAB background rows must not render on /record");
assert(!calibrationSrc.includes("ledger.pipeline"), "Un-published dev/scraper pipeline counts must never appear on /calibration");
assert(!researchSrc.includes("PUBLIC_PIPELINE_SETTLED"), "Un-published dev/scraper pipeline counts must never appear on /research");
assert(performanceSrc.includes("MODEL_VERSION"), "/performance must filter summaries to the active MODEL_VERSION");

console.log(
  JSON.stringify(
    {
      status: "PASS",
      verified_receipt_sha256: slate.execution_receipt.receipt_sha256,
      kernels_invoked: slate.execution_receipt.kernels_invoked_count,
      dag_stages: slate.execution_receipt.dag_stages_executed.length,
      gates_1_to_5_pass: slate.execution_receipt.gates_1_to_5_pass,
      whop_routes_verified: expectedRoutes.length,
      zero_obsolete_pipeline_record_verified: true,
    },
    null,
    2,
  ),
);
