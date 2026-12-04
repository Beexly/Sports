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
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_ROOT = path.resolve(__dirname, "..", "..");

const args = new Set(process.argv.slice(2));
const hasDryRun = args.has("--dry-run");
const hasApply = args.has("--apply");
const dryRun = hasDryRun || !hasApply;

function readTextSafe(relPath) {
  const fullPath = path.join(REPO_ROOT, relPath);
  if (!fs.existsSync(fullPath)) {
    return { exists: false, text: "", path: relPath };
  }
  return { exists: true, text: fs.readFileSync(fullPath, "utf8"), path: relPath };
}

function isVersionAtLeast710(versionStr) {
  const m = String(versionStr || "").match(/^(\d+)\.(\d+)\.(\d+)/);
  if (!m) return false;
  const major = Number(m[1]);
  const minor = Number(m[2]);
  const patch = Number(m[3]);
  if (major > 7) return true;
  if (major < 7) return false;
  if (minor > 1) return true;
  if (minor < 1) return false;
  return patch >= 0;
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
    status: expired && !hasDryRun ? "WAIVER_EXPIRED" : "OK",
  };
}

export function removeCrossSpawnWaiverFromDependencyAuditText(sourceText) {
  const blockRegex = /\n?[ \t]*\{\s*\n?[ \t]*package:\s*"cross-spawn"[\s\S]*?\n[ \t]*\},?[ \t]*\n?/;
  if (!blockRegex.test(sourceText)) {
    return { changed: false, text: sourceText };
  }
  const updated = sourceText.replace(blockRegex, "\n");
  return { changed: updated !== sourceText, text: updated };
}

function removeCrossSpawnWaiverIfApplied() {
  const prevCwd = process.cwd();
  process.chdir(REPO_ROOT);
  try {
    const raw = fs.readFileSync("scripts/guardrails/dependency-audit.mjs", "utf8");
    const result = removeCrossSpawnWaiverFromDependencyAuditText(raw);
    if (result.changed) {
      fs.writeFileSync("scripts/guardrails/dependency-audit.mjs", result.text, "utf8");
    }
    return result.changed;
  } finally {
    process.chdir(prevCwd);
  }
}

function applyCrossSpawnBump() {
  const pkgPath = path.join(REPO_ROOT, "package.json");
  const pkgRaw = fs.readFileSync(pkgPath, "utf8");
  const pkgJson = JSON.parse(pkgRaw);
  const currentOverrides =
    pkgJson.overrides && typeof pkgJson.overrides === "object" ? pkgJson.overrides : {};
  pkgJson.overrides = {
    ...currentOverrides,
    "cross-spawn": ">=7.1.0",
  };
  fs.writeFileSync(pkgPath, `${JSON.stringify(pkgJson, null, 2)}\n`, "utf8");

  execFileSync(
    "npm",
    ["install", "--package-lock-only", "--no-audit", "--ignore-scripts"],
    { cwd: REPO_ROOT, encoding: "utf8", stdio: "pipe" }
  );

  const preAudit = inspectCrossSpawn();
  const allPatched =
    preAudit.lockfile_cross_spawn_entries.length > 0 &&
    preAudit.lockfile_cross_spawn_entries.every((e) => isVersionAtLeast710(e.version));

  let waiverRemoved = false;
  if (allPatched) {
    waiverRemoved = removeCrossSpawnWaiverIfApplied();
  }

  const updated = inspectCrossSpawn();
  const cleanState = allPatched && !updated.waiver_found;

  return {
    ...updated,
    waiver_removed: waiverRemoved,
    action_taken: cleanState
      ? "APPLIED_OVERRIDE_LOCK_AND_REMOVED_WAIVER"
      : allPatched
        ? "APPLIED_OVERRIDE_AND_LOCK_BUMP_WAIVER_PRESENT"
        : "APPLIED_OVERRIDE_LOCK_UNVERIFIED",
    status: updated.waiver_expired
      ? "WAIVER_EXPIRED"
      : cleanState
        ? "OK"
        : "BUMP_INCOMPLETE",
  };
}

const isCliMain =
  process.argv[1] && path.resolve(process.argv[1]) === path.resolve(__filename);

if (isCliMain) {
  let report;
  let exitCode = 0;

  if (!dryRun && hasApply) {
    try {
      report = applyCrossSpawnBump();
      if (report.waiver_expired || report.status !== "OK") {
        exitCode = 1;
      }
    } catch (err) {
      report = {
        ...inspectCrossSpawn(),
        action_taken: "APPLY_FAILED",
        status: "APPLY_FAILED",
        error: err instanceof Error ? err.message : String(err),
      };
      exitCode = 1;
    }
  } else {
    report = inspectCrossSpawn();
    if (report.waiver_expired && !hasDryRun) {
      exitCode = 1;
    }
  }

  console.log(JSON.stringify(report, null, 2));
  process.exit(exitCode);
}
