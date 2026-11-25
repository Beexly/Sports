#!/usr/bin/env node
/**
 * Slate freshness canary.
 *
 * Compares what the storefront catalog and redline field showcase claim
 * against the live NFL week from ESPN and exits non-zero on a mismatch,
 * so staleness fails loudly instead of quietly selling expired games.
 *
 * Usage: node scripts/guardrails/slate-freshness-canary.mjs [--json]
 * Exit: 0 fresh, 1 stale/mismatch, 2 could not determine.
 */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const HERE = dirname(fileURLToPath(import.meta.url));
const CATALOG = join(HERE, "..", "..", "apps", "web", "lib", "packages", "catalog.ts");
const REDLINE_WORLD = join(HERE, "..", "..", "apps", "web", "components", "redline", "redline-world.tsx");

function catalogWeek() {
  const src = readFileSync(CATALOG, "utf8");
  const windowConst = src.match(/const WEEK\d+_SLATE_WINDOW_LABEL\s*=\s*"Week (\d+)/);
  if (windowConst) return Number(windowConst[1]);
  const propConst = src.match(/slateWindowLabel:\s*"Week (\d+)/);
  return propConst ? Number(propConst[1]) : null;
}

function findStalePublicSurfaceWeek(liveWk) {
  const src = readFileSync(CATALOG, "utf8");
  const redline = readFileSync(REDLINE_WORLD, "utf8");
  const hits = [];
  for (const m of redline.matchAll(/WEEK\s+(\d+)\s+NFL\s+DESK/gi)) {
    const wk = Number(m[1]);
    if (wk < liveWk) hits.push(`redline-world.tsx: WEEK ${wk} NFL DESK (< live Week ${liveWk})`);
  }
  const activeIdx = src.indexOf("sunday-nfl-5pct-slate");
  if (activeIdx >= 0) {
    const tail = src.slice(activeIdx);
    for (const m of tail.matchAll(/Week (\d+)\b/gi)) {
      const wk = Number(m[1]);
      if (wk > 1 && wk < liveWk) {
        hits.push(`catalog.ts active offer references Week ${wk} (< live Week ${liveWk})`);
        break;
      }
    }
  }
  return hits;
}

async function liveWeek() {
  const base =
    "https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/seasons";
  const now = Date.now();
  for (const year of [new Date().getUTCFullYear(), new Date().getUTCFullYear() - 1]) {
    for (let w = 1; w <= 25; w += 1) {
      let d;
      try {
        const res = await fetch(`${base}/${year}/types/2/weeks/${w}`);
        if (!res.ok) break;
        d = await res.json();
      } catch {
        break;
      }
      const start = Date.parse(d.startDate ?? "");
      const end = Date.parse(d.endDate ?? "");
      if (!Number.isFinite(start) || !Number.isFinite(end)) continue;
      if (now >= start && now <= end) return { week: w, year };
      if (now < start) return { week: w, year };
    }
  }
  return null;
}

const claimed = catalogWeek();
const live = await liveWeek();

if (claimed === null) {
  console.error("CANARY FAIL: could not read slateWindowLabel from catalog.ts");
  process.exit(2);
}
if (live === null) {
  console.error("CANARY FAIL: could not determine the live NFL week from ESPN");
  process.exit(2);
}

const acceptable = new Set([live.week, live.week + 1]);
const staleSurfaceHits = findStalePublicSurfaceWeek(live.week);
const ok = acceptable.has(claimed) && staleSurfaceHits.length === 0;
const payload = {
  catalogWeek: claimed,
  liveWeek: live.week,
  acceptableWeeks: [...acceptable],
  staleSurfaceHits,
  season: live.year,
  status: ok ? "fresh" : "STALE",
  message: !acceptable.has(claimed)
    ? claimed < live.week
      ? `catalog advertises Week ${claimed}, which has already finished (live week ${live.week})`
      : `catalog advertises Week ${claimed}, beyond the next scheduled week ${live.week + 1}`
    : staleSurfaceHits.length > 0
      ? `stale storefront surface reference: ${staleSurfaceHits.join("; ")}`
      : `catalog week ${claimed} is current or next (live week ${live.week})`,
};

if (process.argv.includes("--json")) {
  console.log(JSON.stringify(payload, null, 2));
} else {
  console.log(`${ok ? "PASS" : "CANARY FAIL"}: ${payload.message}`);
}

process.exit(ok ? 0 : 1);
