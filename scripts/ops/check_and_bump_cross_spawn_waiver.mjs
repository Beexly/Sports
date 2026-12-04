#!/usr/bin/env node
/**
 * scripts/ops/check_and_bump_cross_spawn_waiver.mjs
 *
 * Inspects package.json, package-lock.json, scripts/guardrails/dependency-audit.mjs,
 * and scripts/guardrails/dependency-audit.test.mjs for any cross-spawn CVE waiver
 * or 2026-12-06 cooldown/expiry reference and reports status cleanly.
 *
 * Strictly read-only in --dry-run mode (exits 0).
 * Pure 7-bit ASCII ONLY.
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_ROOT = path.resolve(__dirname, "..", "..");

const args = new Set(process.argv.slice(2));
const dryRun = args.has("--dry-run") || !args.has("--apply");

function readTextSafe(relPath) {
  const fullPath = path.join(REPO_ROOT, relPath);
  if (!fs.existsSync(fullPath)) {
    return { exists: false, text: "", path: relPath };
  }
  return { exists: true, text: fs.readFileSync(fullPath, "utf8"), path: relPath };
}

function inspectCrossSpawn() {
  const pkgFile = readTextSafe("package.json");
  const lockFile = readTextSafe("package-lock.json");
  const auditFile = readTextSafe("scripts/guardrails/dependency-audit.mjs");
  const auditTestFile = readTextSafe("scripts/guardrails/dependency-audit.test.mjs");

  const lockVersions = [];
  if (lockFile.exists) {
    try {
      const lockJson = JSON.parse(lockFile.text);
      const packages = lockJson.packages || {};
      for (const [pkgPath, meta] of Object.entries(packages)) {
        if (pkgPath === "node_modules/cross-spawn" || pkgPath.endsWith("/node_modules/cross-spawn")) {
          lockVersions.push({
            path: pkgPath,
            version: meta && meta.version ? String(meta.version) : "unknown",
            resolved: meta && meta.resolved ? String(meta.resolved) : null,
          });
        }
      }
    } catch {
      // Fallback regex scan if lockfile is non-JSON
      const matches = lockFile.text.match(/cross-spawn[^\n"]{0,60}/g) || [];
      for (const m of matches.slice(0, 10)) {
        lockVersions.push({ path: "text_match", version: m, resolved: null });
      }
    }
  }

  let waiverFound = false;
  let waiverReviewBy = null;
  let has20261206Ref = false;
  if (auditFile.exists) {
    const waiverMatch = auditFile.text.match(
      /\{\s*package:\s*"cross-spawn"[\s\S]*?reviewBy:\s*"(\d{4}-\d{2}-\d{2})"[\s\S]*?\}/
    );
    if (waiverMatch) {
      waiverFound = true;
      waiverReviewBy = waiverMatch[1];
    }
    if (auditFile.text.includes("2026-12-06")) {
      has20261206Ref = true;
    }
  }

  const testMentionsCrossSpawn = auditTestFile.exists && auditTestFile.text.includes("cross-spawn");
  const testMentions20261206 = auditTestFile.exists && auditTestFile.text.includes("2026-12-06");
  const pkgMentionsCrossSpawn = pkgFile.exists && pkgFile.text.includes("cross-spawn");

  const todayIso = new Date().toISOString().slice(0, 10);
  const expired = waiverReviewBy ? todayIso > waiverReviewBy : false;

  return {
    schema: "gse.cross_spawn_waiver_check.v1",
    dry_run: dryRun,
    checked_at_utc: new Date().toISOString(),
    files_inspected: [
      "package.json",
      "package-lock.json",
      "scripts/guardrails/dependency-audit.mjs",
      "scripts/guardrails/dependency-audit.test.mjs",
    ],
    package_json_mentions_cross_spawn: pkgMentionsCrossSpawn,
    lockfile_cross_spawn_entries: lockVersions,
    waiver_found: waiverFound,
    waiver_review_by: waiverReviewBy,
    cooldown_2026_12_06_found: has20261206Ref || testMentions20261206,
    dependency_audit_test_mentions_cross_spawn: testMentionsCrossSpawn,
    waiver_expired: expired,
    action_taken: dryRun ? "READ_ONLY_DRY_RUN" : "INSPECT_ONLY",
    status: "OK",
  };
}

const report = inspectCrossSpawn();
console.log(JSON.stringify(report, null, 2));
process.exit(0);
