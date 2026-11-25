#!/usr/bin/env node
/**
 * CI Anti-Staleness, Neon Sleep-Window & Honesty Guard (Operational Guardrail #1).
 *
 * Fails CI if:
 *  1. `stage5-gate.ts` re-introduces synthetic `week11_360_cycle16_prop_` rows.
 *  2. Key storefront/SEO files emit stale "FanDuel", "WEEK 10 NFL DESK", or
 *     "No Monthly Subscription Needed Right Now" copy.
 *  3. `apps/web/vercel.json` or `workers/data-refresh/wrangler.jsonc` schedules
 *     any cron during UTC hours 8..12 (02:30-06:30 CT Neon sleep window).
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const ROOT = resolve(process.cwd());
const failures = [];

function checkNoForbiddenStrings(relPath, patterns) {
  const full = resolve(ROOT, relPath);
  const raw = readFileSync(full, "utf8");
  // Ignore block/line comments so rule documentation does not trigger false positives.
  const content = raw
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .replace(/^\s*\/\/.*$/gm, "");
  for (const { label, regex } of patterns) {
    if (regex.test(content)) {
      failures.push(`${relPath}: forbidden stale/synthetic pattern detected (${label})`);
    }
  }
}

checkNoForbiddenStrings("apps/web/lib/packages/stage5-gate.ts", [
  { label: "synthetic cycle16 prop rows", regex: /week11_360_cycle16_prop_/ },
]);

for (const relPath of [
  "apps/web/app/pricing/page.tsx",
  "apps/web/app/packages/page.tsx",
  "apps/web/app/packages/_components/two-door-checkout.tsx",
  "apps/web/app/ev/page.tsx",
  "apps/web/components/redline/redline-world.tsx",
  "apps/web/app/fantasy/dfs/page.tsx",
  "apps/web/lib/seo/ai-agent-and-search-seo.ts",
]) {
  checkNoForbiddenStrings(relPath, [
    { label: "unbacked FanDuel claim", regex: /\bFanDuel\b/ },
    { label: "stale Week 10 desk banner", regex: /WEEK\s+10\s+NFL\s+DESK/i },
    { label: "stale Week 11 desk banner", regex: /WEEK\s+11\s+NFL\s+DESK/i },
    { label: "math jargon Copula on customer UI", regex: /Gaussian\s+Copula|Inspect\s+Copula/i },
    { label: "stale no-monthly-subscription banner", regex: /No Monthly Subscription Needed Right Now/i },
  ]);
}

function cronHitsSleepHours(expr) {
  const parts = String(expr || "").trim().split(/\s+/);
  if (parts.length < 5) return false;
  const hourField = parts[1];
  if (hourField === "*") return true;
  if (hourField.startsWith("*/")) return true;
  const sleepHours = new Set([8, 9, 10, 11, 12]);
  for (const token of hourField.split(",")) {
    if (token.includes("-")) {
      const [a, b] = token.split("-").map((x) => Number.parseInt(x, 10));
      for (let h = a; h <= b; h += 1) {
        if (sleepHours.has(h)) return true;
      }
    } else {
      const h = Number.parseInt(token, 10);
      if (sleepHours.has(h)) return true;
    }
  }
  return false;
}

const vercelCfg = JSON.parse(readFileSync(resolve(ROOT, "apps/web/vercel.json"), "utf8"));
for (const c of vercelCfg.crons || []) {
  if (cronHitsSleepHours(c.schedule)) {
    failures.push(`apps/web/vercel.json: cron ${c.path} (${c.schedule}) fires during 08:30-12:30 UTC Neon sleep window`);
  }
}

const wranglerCfg = JSON.parse(readFileSync(resolve(ROOT, "workers/data-refresh/wrangler.jsonc"), "utf8"));
for (const expr of wranglerCfg.triggers?.crons || []) {
  if (cronHitsSleepHours(expr)) {
    failures.push(`workers/data-refresh/wrangler.jsonc: cron (${expr}) fires during 08:30-12:30 UTC Neon sleep window`);
  }
}

if (failures.length > 0) {
  console.error("[anti-staleness-and-honesty-guard] FAIL:");
  for (const f of failures) console.error(`  - ${f}`);
  process.exit(1);
}

console.log("[anti-staleness-and-honesty-guard] OK - 0 synthetic rows, 0 stale banners, 0 Neon sleep-window crons.");
