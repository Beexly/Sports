import { execFileSync } from "node:child_process";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { removeCrossSpawnWaiverFromDependencyAuditText } from "./check_and_bump_cross_spawn_waiver.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..", "..");

test("check_and_bump_cross_spawn_waiver --dry-run runs cleanly and sees current waiver", () => {
  const out = execFileSync(
    process.execPath,
    [path.join(REPO_ROOT, "scripts/ops/check_and_bump_cross_spawn_waiver.mjs"), "--dry-run"],
    { cwd: REPO_ROOT, encoding: "utf8" }
  );
  const parsed = JSON.parse(out);
  assert.equal(parsed.schema, "gse.cross_spawn_waiver_check.v1");
  assert.equal(parsed.dry_run, true);
  assert.equal(parsed.status, "OK");
});

test("removeCrossSpawnWaiverFromDependencyAuditText strips only cross-spawn waiver cleanly", () => {
  const prevCwd = process.cwd();
  process.chdir(REPO_ROOT);
  let realAudit;
  try {
    realAudit = fs.readFileSync("scripts/guardrails/dependency-audit.mjs", "utf8");
  } finally {
    process.chdir(prevCwd);
  }
  const res = removeCrossSpawnWaiverFromDependencyAuditText(realAudit);
  assert.equal(res.changed, true);
  assert.equal(res.text.includes('package: "cross-spawn"'), false);
  assert.equal(res.text.includes('package: "next"'), true);
  assert.equal(res.text.includes('package: "zod"'), true);
  // Idempotent on second call
  const res2 = removeCrossSpawnWaiverFromDependencyAuditText(res.text);
  assert.equal(res2.changed, false);
});
