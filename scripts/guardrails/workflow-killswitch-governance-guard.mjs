#!/usr/bin/env node
/**
 * Guardrail: workflow-killswitch-governance
 *
 * Scans every `.github/workflows/*.yml` and `apps/web/app/api/cron/** /route.ts`
 * in pure Node (no external YAML deps, <1s runtime) and asserts:
 *   1. Every job in every `.github/workflows/*.yml` declares `timeout-minutes`.
 *   2. Unattended operational workflows declare `GSE_GLOBAL_KILL_SWITCH`,
 *      `GSE_MAX_COST_USD`, and `GSE_MAX_LOOP_TURNS`.
 *   3. Protected workflows declare top-level `concurrency:`.
 *   4. Every `apps/web/app/api/cron/** /route.ts` exports `maxDuration`.
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const WORKFLOWS_DIR = path.join(REPO_ROOT, ".github/workflows");
const CRON_DIR = path.join(REPO_ROOT, "apps/web/app/api/cron");

const UNATTENDED_OPERATIONAL_WORKFLOWS = [
  "ev-live-snapshot-publisher.yml",
  "nba-daily-slate-refresh.yml",
  "nba-pinnacle-487-paper-loop.yml",
  "nfl-nba-hands-off-automation.yml",
  "external-cron.yml",
  "gse-connected-5stage-gameday-orchestrator.yml",
  "gse-nightly-self-learning.yml",
  "gse-site-wide-autonomous-fabric.yml",
  "daily-smoke.yml",
  "weekly-comparison.yml",
];

const CONCURRENCY_REQUIRED_WORKFLOWS = new Set([
  "external-watchdog.yml",
  "gse-nightly-self-learning.yml",
  "gse-site-wide-autonomous-fabric.yml",
  "gse-security-and-dns-guard.yml",
  "self-site-security-audit.yml",
  "weekly-comparison.yml",
  "epistemic_gate.yml",
  "fable-evidence.yml",
  "codeql.yml",
]);

const failures = [];
function fail(target, detail) {
  failures.push(`${target}: ${detail}`);
}

function parseWorkflowJobs(yamlText) {
  const lines = yamlText.split(/\r?\n/);
  let inJobs = false;
  let jobsIndent = -1;
  let currentJob = null;
  let currentJobIndent = -1;
  const jobs = new Map();

  for (const rawLine of lines) {
    if (/^\s*(#|$)/.test(rawLine)) continue;
    const indent = rawLine.match(/^ */)[0].length;
    const trimmed = rawLine.trim();

    if (!inJobs) {
      if (/^jobs\s*:/.test(trimmed) && indent === 0) {
        inJobs = true;
        jobsIndent = indent;
      }
      continue;
    }

    if (indent <= jobsIndent) {
      break;
    }

    if (currentJob === null || indent <= currentJobIndent) {
      const m = trimmed.match(/^([A-Za-z0-9_-]+)\s*:/);
      if (m) {
        currentJob = m[1];
        currentJobIndent = indent;
        jobs.set(currentJob, { hasTimeout: false, timeoutMinutes: null });
      }
      continue;
    }

    const toMatch = trimmed.match(/^timeout-minutes\s*:\s*(\d+)/);
    if (toMatch && indent > currentJobIndent) {
      const rec = jobs.get(currentJob);
      if (rec) {
        rec.hasTimeout = true;
        rec.timeoutMinutes = Number.parseInt(toMatch[1], 10);
      }
    }
  }
  return jobs;
}

if (!fs.existsSync(WORKFLOWS_DIR)) { // nosemgrep
  fail(".github/workflows", "missing workflows directory");
} else {
  const files = fs
    .readdirSync(WORKFLOWS_DIR) // nosemgrep
    .filter((f) => f.endsWith(".yml") || f.endsWith(".yaml"))
    .sort();

  for (const file of files) {
    const rel = `.github/workflows/${file}`;
    const body = fs.readFileSync(path.join(WORKFLOWS_DIR, file), "utf8"); // nosemgrep
    const jobs = parseWorkflowJobs(body);
    if (jobs.size === 0) {
      fail(rel, "no jobs parsed under top-level jobs:");
      continue;
    }
    for (const [jobId, info] of jobs.entries()) {
      if (!info.hasTimeout || !(info.timeoutMinutes > 0)) {
        fail(rel, `job "${jobId}" is missing positive timeout-minutes`);
      }
    }
    if (CONCURRENCY_REQUIRED_WORKFLOWS.has(file) && !/^concurrency\s*:/m.test(body)) {
      fail(rel, "missing top-level concurrency block");
    }
  }

  for (const wf of UNATTENDED_OPERATIONAL_WORKFLOWS) {
    const full = path.join(WORKFLOWS_DIR, wf);
    const rel = `.github/workflows/${wf}`;
    if (!fs.existsSync(full)) { // nosemgrep
      fail(rel, "missing unattended operational workflow");
      continue;
    }
    const body = fs.readFileSync(full, "utf8"); // nosemgrep
    for (const key of ["GSE_GLOBAL_KILL_SWITCH", "GSE_MAX_COST_USD", "GSE_MAX_LOOP_TURNS"]) {
      if (!new RegExp(`\\b${key}\\s*:`).test(body)) { // nosemgrep
        fail(rel, `missing required governance env key ${key}`);
      }
    }
  }
}

function collectCronRoutes(dir) {
  const out = [];
  if (!fs.existsSync(dir)) return out; // nosemgrep
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) { // nosemgrep
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      out.push(...collectCronRoutes(full));
    } else if (entry.isFile() && entry.name === "route.ts") {
      out.push(full);
    }
  }
  return out;
}

const cronRoutes = collectCronRoutes(CRON_DIR).sort();
if (cronRoutes.length === 0) {
  fail("apps/web/app/api/cron", "no cron route.ts files found");
} else {
  for (const full of cronRoutes) {
    const rel = path.relative(REPO_ROOT, full).replace(/\\/g, "/");
    const body = fs.readFileSync(full, "utf8"); // nosemgrep
    if (!/export\s+const\s+maxDuration\s*=\s*\d+/.test(body)) {
      fail(rel, "missing `export const maxDuration = <seconds>`");
    }
  }
}

if (failures.length > 0) {
  console.error(`[workflow-killswitch-governance] FAIL (${failures.length} violations):`);
  for (const f of failures) {
    console.error(`  - ${f}`);
  }
  process.exit(1);
}

console.log(
  `[workflow-killswitch-governance] OK: all workflow timeouts/concurrency/kill-switches and ${cronRoutes.length} cron maxDuration exports verified.`,
);
