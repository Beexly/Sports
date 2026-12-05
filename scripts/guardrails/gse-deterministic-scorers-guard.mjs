#!/usr/bin/env node
/**
 * Guardrail: gse-deterministic-scorers
 *
 * Fast (<2s) zero-network, zero-DB deterministic static + artifact scorer:
 *   1. Calibration & Record Integrity (verified-ledger.json math, 200-CLV gate,
 *      Tuesday 04:00 CT baseline SHA-256 seal, public-record.ts leak checks).
 *   2. DFS / Lineup / TD Snapshots (schema, Classic cap feasibility, zero O/IR/D
 *      with proj > 0, confirmed_qb1 parity vs stage0_truth_s2026_w13.json).
 *   3. Partner-Code Config Invariants (all 17 operators in affiliates.ts, valid
 *      domains, promo params, RG & FTC disclosures, fail-closed enabled posture
 *      matching operator-registry.ts).
 *   4. Editorial Bar Check (WEEK13_SUNDAY_COACH_WRITEUPS and
 *      LIVE_SLATE_COACH_WRITEUPS clean of `--`, em-dashes, `%` conviction,
 *      banned internal jargon, and raw 64-hex hashes).
 */

import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");

const failures = [];
function fail(file, detail) {
  failures.push(`${file}: ${detail}`);
}

function readJson(relPath) {
  const full = path.join(REPO_ROOT, relPath);
  if (!fs.existsSync(full)) { // nosemgrep
    fail(relPath, "missing required artifact");
    return null;
  }
  try {
    return JSON.parse(fs.readFileSync(full, "utf8")); // nosemgrep
  } catch (err) {
    fail(relPath, `invalid JSON (${err instanceof Error ? err.message : String(err)})`);
    return null;
  }
}

// Raw-number-preserving parser so Python float tokens like `0.0` stay `0.0` for SHA-256 parity.
function parseRawJsonTree(src) {
  let i = 0;
  function ws() {
    while (i < src.length && /\s/.test(src[i])) i++;
  }
  function rawStr() {
    const start = i;
    i++;
    while (i < src.length) {
      if (src[i] === "\\") {
        i += 2;
        continue;
      }
      if (src[i] === '"') {
        i++;
        break;
      }
      i++;
    }
    return src.slice(start, i);
  }
  function val() {
    ws();
    const c = src[i];
    if (c === "{") {
      i++;
      ws();
      const obj = {};
      if (src[i] === "}") {
        i++;
        return { t: "o", v: obj };
      }
      while (true) {
        ws();
        const k = JSON.parse(rawStr());
        ws();
        i++;
        obj[k] = val();
        ws();
        if (src[i] === "}") {
          i++;
          break;
        }
        i++;
      }
      return { t: "o", v: obj };
    }
    if (c === "[") {
      i++;
      ws();
      const arr = [];
      if (src[i] === "]") {
        i++;
        return { t: "a", v: arr };
      }
      while (true) {
        arr.push(val());
        ws();
        if (src[i] === "]") {
          i++;
          break;
        }
        i++;
      }
      return { t: "a", v: arr };
    }
    if (c === '"') return { t: "r", v: rawStr() };
    const start = i;
    while (i < src.length && !/[,\]\}\s]/.test(src[i])) i++;
    return { t: "r", v: src.slice(start, i) };
  }
  return val();
}

function serializePyCanonical(node) {
  if (node.t === "r") return node.v;
  if (node.t === "a") return "[" + node.v.map(serializePyCanonical).join(", ") + "]";
  const keys = Object.keys(node.v).sort();
  return "{" + keys.map((k) => `${JSON.stringify(k)}: ${serializePyCanonical(node.v[k])}`).join(", ") + "}";
}

function stripTsComments(src) {
  return src
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .replace(/(^|\s)\/\/.*$/gm, "$1");
}

// ---------------------------------------------------------------------------
// 1. Calibration & Record Integrity
// ---------------------------------------------------------------------------
function checkCalibrationAndRecord() {
  const ledgerPath = "apps/web/lib/ledger/verified-ledger.json";
  const ledger = readJson(ledgerPath);
  if (ledger) {
    for (const scopeKey of ["pipeline", "official"]) {
      const wlp = ledger[scopeKey]?.wlp;
      if (!wlp || typeof wlp.wins !== "number" || typeof wlp.losses !== "number" || typeof wlp.pushes !== "number" || typeof wlp.settled !== "number") {
        fail(ledgerPath, `${scopeKey}.wlp missing numeric wins/losses/pushes/settled`);
      } else if (wlp.wins + wlp.losses + wlp.pushes !== wlp.settled) {
        fail(ledgerPath, `${scopeKey}.wlp math mismatch: ${wlp.wins}+${wlp.losses}+${wlp.pushes} !== ${wlp.settled}`);
      }
    }
    const gate = ledger.official?.gate;
    if (!gate || typeof gate.clvBackedSettled !== "number") {
      fail(ledgerPath, "official.gate.clvBackedSettled missing");
    } else if (gate.clvBackedSettled < 200) {
      if (gate.winRate !== null) {
        fail(ledgerPath, `official.gate.winRate must be null when clvBackedSettled (${gate.clvBackedSettled}) < 200`);
      }
      if (gate.unlocked !== false) {
        fail(ledgerPath, `official.gate.unlocked must be false when clvBackedSettled (${gate.clvBackedSettled}) < 200`);
      }
    }
  }

  const baselineRel = "data/engine/week9_tuesday_0400ct_sealed_baseline_2026.json";
  const baselineFull = path.join(REPO_ROOT, baselineRel);
  if (!fs.existsSync(baselineFull)) { // nosemgrep
    fail(baselineRel, "missing Tuesday 04:00 CT baseline JSON");
  } else {
    try {
      const raw = fs.readFileSync(baselineFull, "utf8"); // nosemgrep
      JSON.parse(raw);
      const tree = parseRawJsonTree(raw);
      const shaNode = tree.v?.baseline_sha256;
      if (!shaNode || shaNode.t !== "r") {
        fail(baselineRel, "missing baseline_sha256 field");
      } else {
        const expectedSha = JSON.parse(shaNode.v);
        if (typeof expectedSha !== "string" || !/^[0-9a-f]{64}$/.test(expectedSha)) {
          fail(baselineRel, "baseline_sha256 is not a valid 64-hex digest");
        } else {
          delete tree.v.baseline_sha256;
          const computed = crypto.createHash("sha256").update(serializePyCanonical(tree)).digest("hex");
          if (computed !== expectedSha) {
            fail(baselineRel, `SHA-256 mismatch: computed=${computed} expected=${expectedSha}`);
          }
        }
      }
    } catch (err) {
      fail(baselineRel, `failed baseline parse/hash (${err instanceof Error ? err.message : String(err)})`);
    }
  }

  const pubRecRel = "apps/web/lib/ledger/public-record.ts";
  const pubRecFull = path.join(REPO_ROOT, pubRecRel);
  if (!fs.existsSync(pubRecFull)) { // nosemgrep
    fail(pubRecRel, "missing public-record.ts");
  } else {
    const codeOnly = stripTsComments(fs.readFileSync(pubRecFull, "utf8")); // nosemgrep
    if (/\d+(?:\.\d+)?%/.test(codeOnly)) {
      fail(pubRecRel, "found disallowed % win-rate literal in code");
    }
    if (/\b[0-9a-f]{64}\b/i.test(codeOnly)) {
      fail(pubRecRel, "found raw 64-hex hash leak in code");
    }
  }
}

// ---------------------------------------------------------------------------
// 2. DFS / Lineup / TD Snapshots
// ---------------------------------------------------------------------------
function checkDfsAndAnalyticsSnapshots() {
  const poolRel = "apps/web/lib/fantasy/active-dk-nfl-pool.json";
  const pool = readJson(poolRel);
  const stage0Rel = "data/nflverse/stage0_truth_s2026_w13.json";
  const stage0 = readJson(stage0Rel);

  if (pool) {
    if (pool.schema !== "gse-active-dk-nfl-pool-v1") {
      fail(poolRel, `unexpected schema=${String(pool.schema)}`);
    }
    if (!Array.isArray(pool.slates) || pool.slates.length === 0) {
      fail(poolRel, "slates must be a non-empty array");
    }
    if (!Array.isArray(pool.players) || pool.players.length === 0) {
      fail(poolRel, "players must be a non-empty array");
    } else {
      const excludedWithProj = pool.players.filter((p) => {
        const st = String(p.status ?? "").trim().toUpperCase();
        return (st === "O" || st === "IR" || st === "D" || st === "OUT" || st === "DOUBTFUL") && Number(p.proj ?? 0) > 0;
      });
      if (excludedWithProj.length > 0) {
        fail(
          poolRel,
          `found ${excludedWithProj.length} O/IR/D players with proj > 0 (${excludedWithProj.slice(0, 3).map((p) => p.name).join(", ")})`,
        );
      }

      const mainClassic = pool.slates.find(
        (s) => s.gameType === "Classic" && Number(s.uniquePlayersCount ?? 0) >= 9,
      );
      if (mainClassic) {
        const dgId = mainClassic.draftGroupId;
        const salaries = pool.players
          .filter((p) => Array.isArray(p.slateIds) && p.slateIds.includes(dgId) && Number(p.salary) > 0)
          .map((p) => Number(p.salary))
          .sort((a, b) => a - b);
        if (salaries.length < 9) {
          fail(poolRel, `Classic slate ${dgId} has < 9 priced players (${salaries.length})`);
        } else {
          const min9 = salaries.slice(0, 9).reduce((acc, s) => acc + s, 0);
          if (min9 > 50000) {
            fail(poolRel, `Classic slate ${dgId} infeasible under 50000 cap (min 9 salary sum=${min9})`);
          }
        }
      }
    }

    if (stage0 && stage0.confirmed_qb1 && pool.confirmedQb1) {
      for (const [team, qb] of Object.entries(pool.confirmedQb1)) {
        if (Object.prototype.hasOwnProperty.call(stage0.confirmed_qb1, team)) {
          if (stage0.confirmed_qb1[team] !== qb) {
            fail(
              poolRel,
              `confirmedQb1 mismatch for ${team}: pool="${qb}" vs stage0="${stage0.confirmed_qb1[team]}"`,
            );
          }
        }
      }
    } else {
      fail(poolRel, "missing confirmedQb1 parity map against stage0_truth_s2026_w13.json");
    }
  }

  const tdRel = "apps/web/lib/nfl-analytics/td-report-snapshot.json";
  const td = readJson(tdRel);
  if (td) {
    if (!td.meta || !Array.isArray(td.rows) || td.rows.length === 0) {
      fail(tdRel, "missing meta or non-empty rows");
    } else {
      const badTd = td.rows.find(
        (r) => typeof r.name !== "string" || typeof r.team !== "string" || !(r.anytimeTdProb >= 0 && r.anytimeTdProb <= 1),
      );
      if (badTd) fail(tdRel, `invalid TD row for ${String(badTd.name)}`);
    }
  }

  const snapRel = "apps/web/lib/nfl-analytics/snap-counts-snapshot.json";
  const snap = readJson(snapRel);
  if (snap) {
    if (!snap.meta || !Array.isArray(snap.windows) || !Array.isArray(snap.rows) || snap.rows.length === 0) {
      fail(snapRel, "missing meta, windows, or non-empty rows");
    } else {
      const badSnap = snap.rows.find((r) => !r.windows || !r.windows.Season);
      if (badSnap) fail(snapRel, `missing Season window on snap row for ${String(badSnap.name)}`);
    }
  }

  const lineupsRel = "apps/web/lib/nfl-analytics/starting-lineups-snapshot.json";
  const lineups = readJson(lineupsRel);
  if (lineups) {
    if (!lineups.meta || !Array.isArray(lineups.games) || lineups.games.length === 0) {
      fail(lineupsRel, "missing meta or non-empty games");
    } else {
      const badGame = lineups.games.find(
        (g) => !Array.isArray(g.away?.starters) || !Array.isArray(g.home?.starters),
      );
      if (badGame) fail(lineupsRel, `game ${String(badGame.matchup)} missing away/home starters`);
    }
  }
}

// ---------------------------------------------------------------------------
// 3. Partner-Code Config Invariants
// ---------------------------------------------------------------------------
function checkPartnerConfigInvariants() {
  const affRel = "apps/web/config/affiliates.ts";
  const regRel = "apps/web/lib/cockpit/operator-registry.ts";
  const affFull = path.join(REPO_ROOT, affRel);
  const regFull = path.join(REPO_ROOT, regRel);

  if (!fs.existsSync(affFull)) { // nosemgrep
    fail(affRel, "missing affiliates.ts");
    return;
  }
  if (!fs.existsSync(regFull)) { // nosemgrep
    fail(regRel, "missing operator-registry.ts");
    return;
  }

  const affTxt = fs.readFileSync(affFull, "utf8"); // nosemgrep
  const regTxt = fs.readFileSync(regFull, "utf8"); // nosemgrep

  if (!affTxt.includes("FTC 16 CFR Part 255")) {
    fail(affRel, "missing FTC 16 CFR Part 255 disclosure constant");
  }
  if (!affTxt.includes("1-800-GAMBLER")) {
    fail(affRel, "missing 1-800-GAMBLER responsible gaming constant");
  }

  const arrStart = affTxt.indexOf("export const AFFILIATE_PARTNERS");
  const arrEnd = affTxt.indexOf("] as const;", arrStart);
  if (arrStart === -1 || arrEnd === -1) {
    fail(affRel, "unable to locate AFFILIATE_PARTNERS array");
    return;
  }
  const block = affTxt.slice(arrStart, arrEnd);

  // Split partner entries at top-level `{ ... }` blocks inside AFFILIATE_PARTNERS
  const slugMatches = [...block.matchAll(/\bslug:\s*"([^"]+)"/g)];
  if (slugMatches.length !== 17) {
    fail(affRel, `expected 17 operators in AFFILIATE_PARTNERS, found ${slugMatches.length}`);
  }

  const enabledCount = [...block.matchAll(/\benabled:\s*(true|false)/g)];
  if (enabledCount.length !== slugMatches.length) {
    fail(affRel, "mismatch between slug count and enabled flag count");
  }
  for (const m of enabledCount) {
    if (m[1] !== "false") {
      fail(affRel, "all affiliate entries must stay dark-launched (enabled: false) by default");
    }
  }

  const promoParams = [...block.matchAll(/\bpromoParam:\s*"([^"]+)"/g)];
  if (promoParams.length !== slugMatches.length) {
    fail(affRel, "missing promoParam on one or more operators");
  }
  for (const m of promoParams) {
    if (!["promo", "promocode", "ref", "btag"].includes(m[1])) {
      fail(affRel, `invalid promoParam "${m[1]}"`);
    }
  }

  const baseUrls = [...block.matchAll(/\bbaseUrl:[\s\S]*?"(https:\/\/[a-z0-9.-]+\.[a-z]{2,}[^"]*)"/g)];
  if (baseUrls.length !== slugMatches.length) {
    fail(affRel, `expected ${slugMatches.length} valid https baseUrl domains, found ${baseUrls.length}`);
  }

  const termsUrls = [...block.matchAll(/\btermsUrl:\s*"(https:\/\/[a-z0-9.-]+\.[a-z]{2,}[^"]*)"/g)];
  if (termsUrls.length !== slugMatches.length) {
    fail(affRel, `expected ${slugMatches.length} valid https termsUrl domains, found ${termsUrls.length}`);
  }

  const disclosures = [...block.matchAll(/\bdisclosureText:\s*STANDARD_DISCLOSURE_TEXT\b/g)];
  const rgTexts = [...block.matchAll(/\bresponsibleGamingText:\s*STANDARD_RG_TEXT\b/g)];
  if (disclosures.length !== slugMatches.length || rgTexts.length !== slugMatches.length) {
    fail(affRel, "every operator must bind STANDARD_DISCLOSURE_TEXT and STANDARD_RG_TEXT");
  }

  // Fail-closed posture check against operator-registry.ts
  const approvedRegistryEntries = [...regTxt.matchAll(/operatorClass:\s*"APPROVED_PARTNER"/g)];
  if (approvedRegistryEntries.length > 0) {
    fail(regRel, "unexpected APPROVED_PARTNER entry while affiliate partners are dark-launched");
  }
  if (!regTxt.includes("affiliate?.enabled === true")) {
    fail(regRel, "operator-registry.ts must gate affiliate publish clearance on affiliate?.enabled === true");
  }
}

// ---------------------------------------------------------------------------
// 4. Editorial Bar Check
// ---------------------------------------------------------------------------
function scanWriteupSegment(relPath, lines, startLineIdx) {
  const bannedJargonRe = /\b(JEV|Sinkhorn|Cholesky|HMNN|DropConnect|tau_hat|Romano CQR|10,000 worlds)\b/i;
  const hex64Re = /\b[0-9a-f]{64}\b/i;
  const pctConfRe = /"(?:confidence|sideConfidence|totalConfidence)"\s*:\s*"[^"]*%[^"]*"/;

  for (let idx = startLineIdx; idx < lines.length; idx++) {
    const line = lines[idx];
    const trimmed = line.trim();
    if (trimmed.startsWith("//") || trimmed.startsWith("*")) continue;

    if (line.includes("--")) {
      fail(`${relPath}:${idx + 1}`, "disallowed double-dash `--` in coach writeup copy");
    }
    if (line.includes("\u2014") || line.includes("\u2013")) {
      fail(`${relPath}:${idx + 1}`, "disallowed em-dash/en-dash in coach writeup copy");
    }
    if (pctConfRe.test(line)) {
      fail(`${relPath}:${idx + 1}`, "disallowed % inside confidence score");
    }
    const jargonMatch = bannedJargonRe.exec(line);
    if (jargonMatch) {
      fail(`${relPath}:${idx + 1}`, `banned internal jargon "${jargonMatch[1]}"`);
    }
    if (hex64Re.test(line)) {
      fail(`${relPath}:${idx + 1}`, "raw 64-hex hash leak in coach writeup copy");
    }
  }
}

function checkEditorialBar() {
  const engineRel = "apps/web/lib/writeups/coach-writeup-engine.ts";
  const engineFull = path.join(REPO_ROOT, engineRel);
  if (!fs.existsSync(engineFull)) { // nosemgrep
    fail(engineRel, "missing coach-writeup-engine.ts");
  } else {
    const lines = fs.readFileSync(engineFull, "utf8").split("\n"); // nosemgrep
    const liveStart = lines.findIndex((l) => l.includes("export const LIVE_SLATE_COACH_WRITEUPS"));
    const liveEnd = lines.findIndex((l, idx) => idx > liveStart && l.includes("export function getActiveCoachWriteups"));
    if (liveStart === -1) {
      fail(engineRel, "missing LIVE_SLATE_COACH_WRITEUPS export");
    } else {
      const sliceEnd = liveEnd === -1 ? lines.length : liveEnd;
      scanWriteupSegment(engineRel, lines.slice(0, sliceEnd), liveStart);
    }
  }

  const w13Rel = "apps/web/lib/writeups/week13-sunday-writeups.ts";
  const w13Full = path.join(REPO_ROOT, w13Rel);
  if (!fs.existsSync(w13Full)) { // nosemgrep
    fail(w13Rel, "missing week13-sunday-writeups.ts");
  } else {
    const lines = fs.readFileSync(w13Full, "utf8").split("\n"); // nosemgrep
    const w13Start = lines.findIndex((l) => l.includes("export const WEEK13_SUNDAY_COACH_WRITEUPS"));
    if (w13Start === -1) {
      fail(w13Rel, "missing WEEK13_SUNDAY_COACH_WRITEUPS export");
    } else {
      scanWriteupSegment(w13Rel, lines, w13Start);
    }
  }
}

checkCalibrationAndRecord();
checkDfsAndAnalyticsSnapshots();
checkPartnerConfigInvariants();
checkEditorialBar();

if (failures.length > 0) {
  console.error(`[gse-deterministic-scorers] FAIL (${failures.length} violations):`);
  for (const f of failures) {
    console.error(`  - ${f}`);
  }
  process.exit(1);
}

console.log("[gse-deterministic-scorers] OK: calibration/record, DFS/TD snapshots, 17 partner configs, and editorial bar verified.");
