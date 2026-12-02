/**
 * Hybrid Deterministic Code Review & Modern Web Guidance Gate
 * Modeled locally on open-code-review (deterministic sorted batching + path-scoped rules),
 * modern-web-guidance-src (web rule checks), and FalkorDB fail-closed drift guards.
 * Zero network calls, zero LLM calls, pure local static enforcement.
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

export function parseBatchStrategy(strategy) {
  const norm = String(strategy || "").trim().toLowerCase();
  if (norm === "by-language" || norm === "by-directory") {
    return norm;
  }
  return "none";
}

function batchKey(relPath, strategy) {
  const norm = String(relPath).replace(/\\/g, "/");
  if (strategy === "by-language") {
    const ext = path.posix.extname(norm).toLowerCase();
    return ext || "<no-ext>";
  }
  if (strategy === "by-directory") {
    const idx = norm.indexOf("/");
    return idx === -1 ? "<root>" : norm.slice(0, idx);
  }
  return "<all>";
}

export function groupBatches(items, strategy = "by-directory", batchSize = 10) {
  if (!Array.isArray(items) || items.length === 0) {
    return [];
  }
  const strat = parseBatchStrategy(strategy);
  const buckets = new Map();
  for (const item of items) {
    const key = batchKey(item, strat);
    if (!buckets.has(key)) {
      buckets.set(key, []);
    }
    buckets.get(key).push(item);
  }
  const keys = Array.from(buckets.keys()).sort();
  const out = [];
  const size = Number.isFinite(batchSize) && batchSize > 0 ? Math.floor(batchSize) : 0;
  for (const key of keys) {
    const group = buckets.get(key);
    if (size === 0) {
      out.push({ key, items: [...group] });
    } else {
      for (let i = 0; i < group.length; i += size) {
        out.push({ key, items: group.slice(i, i + size) });
      }
    }
  }
  return out;
}

const CLINICAL_BAN_RE =
  /\b(?:concussion|subconcussive|head impact|tbi|traumatic brain|cte|fda 21 cfr|866\.5830|sepsis|hospital|clinical)\b/i;

export function auditFileRules(relPath, content) {
  const norm = String(relPath).replace(/\\/g, "/");
  const violations = [];

  if (norm.startsWith("docs/") && /[\u2013\u2014]/.test(content)) {
    violations.push({ file: norm, rule: "docs-no-unicode-dash", message: "Unicode en/em-dash found in docs" });
  }
  if (norm.startsWith("docs/") && /[^\x00-\x7f]/.test(content)) {
    violations.push({ file: norm, rule: "docs-pure-ascii", message: "Non-ASCII byte found in docs" });
  }
  if (
    (norm.startsWith("docs/engine/research/2026-12-02/") ||
      norm.startsWith("docs/predictions/research/2026-12-02/") ||
      norm.startsWith("docs/ops/")) &&
    CLINICAL_BAN_RE.test(content)
  ) {
    if (!norm.endsWith("DEEP-RESEARCH-WIRING-WEIGHTING-CALIBRATION-2026-12-02.md")) {
      violations.push({ file: norm, rule: "docs-clean-room", message: "Clinical term forbidden on Sports track" });
    }
  }
  if (norm.startsWith("apps/mobile/src/lib/entitlements") && /\bfrom\s+["']react["']/.test(content)) {
    violations.push({ file: norm, rule: "mobile-entitlements-presentational-only", message: "Do not import react/UI state in mobile entitlements" });
  }
  if (norm.startsWith("apps/web/") && /\btransition\s*:\s*all\b/i.test(content)) {
    violations.push({ file: norm, rule: "modern-web-no-transition-all", message: "Avoid transition: all; animate explicit compositor properties" });
  }
  if (
    norm.startsWith("apps/web/") &&
    /^['"]use client['"]/m.test(content) &&
    /from\s+["']@sports\/db["']|process\.env\.[A-Z_]*SECRET/.test(content)
  ) {
    violations.push({
      file: norm,
      rule: "rsc-client-secret-boundary",
      message: "Client components must never import @sports/db or server secret env vars",
    });
  }
  if (norm.startsWith("packages/prediction-engine/") && /AWS\.Bedrock|@aws-sdk\/client-bedrock|dashscope\.aliyuncs/i.test(content)) {
    violations.push({ file: norm, rule: "zero-blocked-providers", message: "Blocked cloud provider SDK reference detected" });
  }
  if (norm.startsWith("brain/feeds/2026-12-02/") && norm.endsWith(".jsonl")) {
    if (/[^\x00-\x7f]/.test(content)) {
      violations.push({ file: norm, rule: "feed-pure-ascii", message: "Non-ASCII character in 2026-12-02 brain feed" });
    }
    if (CLINICAL_BAN_RE.test(content)) {
      violations.push({ file: norm, rule: "feed-clean-room", message: "Clinical term in Sports brain feed" });
    }
  }

  return violations;
}

export function runAudit(repoRoot, relFiles, strategy = "by-directory", batchSize = 20) {
  const batches = groupBatches(relFiles, strategy, batchSize);
  const violations = [];
  for (const batch of batches) {
    for (const rel of batch.items) {
      const full = path.join(repoRoot, rel);
      if (!fs.existsSync(full) || !fs.statSync(full).isFile()) {
        continue;
      }
      const content = fs.readFileSync(full, "utf8");
      violations.push(...auditFileRules(rel, content));
    }
  }
  return {
    scanned: relFiles.length,
    batches: batches.length,
    violations,
    ok: violations.length === 0,
  };
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url));
if (isMain) {
  const args = process.argv.slice(2);
  const filesIdx = args.indexOf("--files");
  const files = filesIdx >= 0 ? args.slice(filesIdx + 1) : [];
  const report = runAudit(process.cwd(), files);
  console.log(JSON.stringify(report, null, 2));
  process.exit(report.ok ? 0 : 1);
}
