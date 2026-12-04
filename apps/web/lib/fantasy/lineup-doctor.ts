/**
 * Stage-0-Verified DraftKings Lineup Doctor (`Classic $50K 2-TE` & `Showdown CPT`).
 *
 * Audits a submitted lineup in <50ms against active `stage0_truth_active.json` +
 * `active-dk-nfl-pool.json` exclusions, confirmed QB1 starters, BYE/TNF status,
 * $50,000 salary cap, roster slot geometry (including legal 2-TE Classic Flex +
 * latest-kickoff FLEX placement), and computes an optimal salary-legal repair for
 * EXCLUDED, BACKUP_QB, and UNRESOLVED slots while redacting paid repairs for FREE viewers.
 */

import fs from "node:fs";
import path from "node:path";
import activeDkPoolData from "@/lib/fantasy/active-dk-nfl-pool.json";
import { SALARY_CAP, type DfsPos } from "@/lib/fantasy/dfs-slate";
import {
  EntityResolver,
  normalizePlayerKey,
  resolveDstTeamCode,
} from "@/lib/fantasy/entity-resolver";

export { normalizePlayerKey };

export type ContestFormat = "classic" | "showdown";

export interface Stage0ExcludedEntry {
  readonly name: string;
  readonly team: string;
  readonly position: string;
  readonly reason: string;
}

export interface Stage0TruthSnapshot {
  readonly season: number;
  readonly week: number;
  readonly confirmedQb1: Readonly<Record<string, string>>;
  readonly excludedPlayers: readonly Stage0ExcludedEntry[];
  readonly kickoffByTeam: Readonly<Record<string, string>>;
}

export interface LineupDoctorPoolPlayer {
  readonly id: string;
  readonly name: string;
  readonly pos: DfsPos;
  readonly team: string;
  readonly opp: string;
  readonly salary: number;
  readonly projectedPoints: number;
  readonly kickoffUtc: string;
  readonly status?: string;
}

export interface LineupDoctorSubmittedPlayer {
  readonly name: string;
  readonly slot?: string;
  readonly salary?: number;
}

export interface LineupDoctorInput {
  readonly contestType: ContestFormat;
  readonly players: readonly (string | LineupDoctorSubmittedPlayer)[];
}

export interface LineupDoctorSlotResult {
  readonly assignedSlot: string;
  readonly inputName: string;
  readonly resolvedName: string;
  readonly pos: DfsPos | "UNKNOWN";
  readonly team: string;
  readonly salary: number;
  readonly projectedPoints: number;
  readonly kickoffUtc: string;
  readonly status: "OK" | "EXCLUDED" | "BACKUP_QB" | "UNRESOLVED";
  readonly warning: string | null;
}

export interface LineupDoctorRepairMove {
  readonly slot: string;
  readonly dropName: string;
  readonly dropSalary: number;
  readonly addName: string;
  readonly addPos: DfsPos;
  readonly addTeam: string;
  readonly addSalary: number;
  readonly projectedGain: number;
}

export interface LineupDoctorReport {
  readonly ok: boolean;
  readonly contestType: ContestFormat;
  readonly season: number;
  readonly week: number;
  readonly totalSalary: number;
  readonly salaryCap: number;
  readonly remainingSalary: number;
  readonly teamCount: number;
  readonly lateSwapOptimal: boolean;
  readonly recommendedFlexPlayer: string | null;
  readonly issues: readonly string[];
  readonly slots: readonly LineupDoctorSlotResult[];
  readonly projectedPoints: number | null;
  readonly suggestedSwaps: readonly LineupDoctorRepairMove[] | null;
  readonly repairedLineup: readonly LineupDoctorSlotResult[] | null;
  readonly requiresUpgradeForRepairs: boolean;
}

const CLASSIC_SLOT_ORDER: readonly string[] = [
  "QB",
  "RB",
  "RB",
  "WR",
  "WR",
  "WR",
  "TE",
  "FLEX",
  "DST",
];

function parseSeasonWeekSortKey(filename: string): number {
  const m = /s(\d{4})_w(\d{1,2})/.exec(filename);
  if (!m) return 0;
  return Number(m[1]) * 100 + Number(m[2]);
}

function resolveRepoPath(rel: string): string | null {
  const candidates = [
    path.resolve(process.cwd(), rel),
    path.resolve(process.cwd(), "../..", rel),
  ];
  for (const cand of candidates) {
    if (fs.existsSync(cand)) return cand;
  }
  return null;
}

/**
 * Loads the active Stage-0 truth file (`data/published/stage0_truth_active.json`
 * first, falling back to `data/nflverse/stage0_truth_s2026_w13.json` or the
 * latest `stage0_truth_s*_w*.json`) and merges the statically bundled live
 * DraftKings pool (`active-dk-nfl-pool.json`) so serverless builds always resolve.
 */
export function loadActiveStage0AndDfsPool(): {
  readonly stage0: Stage0TruthSnapshot;
  readonly pool: readonly LineupDoctorPoolPlayer[];
} {
  let season = activeDkPoolData.season ?? 2026;
  let week = activeDkPoolData.week ?? 13;
  let confirmedQb1: Record<string, string> = { ...(activeDkPoolData.confirmedQb1 ?? {}) };
  const excludedPlayers: Stage0ExcludedEntry[] = [];
  const kickoffByTeam: Record<string, string> = {};

  for (const g of activeDkPoolData.games ?? []) {
    if (g.homeTeam && g.kickoffUtc) kickoffByTeam[g.homeTeam] = g.kickoffUtc;
    if (g.awayTeam && g.kickoffUtc) kickoffByTeam[g.awayTeam] = g.kickoffUtc;
  }

  try {
    let targetPath =
      resolveRepoPath("data/published/stage0_truth_active.json") ??
      resolveRepoPath("data/nflverse/stage0_truth_s2026_w13.json");
    if (!targetPath) {
      const dir = resolveRepoPath("data/nflverse");
      if (dir) {
        const files = fs
          .readdirSync(dir)
          .filter((f) => /^stage0_truth_s\d{4}_w\d{1,2}\.json$/.test(f))
          .sort((a, b) => parseSeasonWeekSortKey(b) - parseSeasonWeekSortKey(a));
        if (files[0]) {
          targetPath = path.join(dir, files[0]);
        }
      }
    }
    if (targetPath) {
      const raw = JSON.parse(fs.readFileSync(targetPath, "utf8")) as Record<string, unknown>;
      if (typeof raw["season"] === "number") season = raw["season"];
      if (typeof raw["week"] === "number") week = raw["week"];
      const qbMap = raw["confirmed_qb1"];
      if (qbMap && typeof qbMap === "object") {
        confirmedQb1 = { ...confirmedQb1, ...(qbMap as Record<string, string>) };
      }
      const exList = raw["excluded_players"];
      if (Array.isArray(exList)) {
        for (const item of exList) {
          if (typeof item === "string") {
            excludedPlayers.push({ name: item, team: "", position: "UNKNOWN", reason: "Stage-0 OUT/IR" });
          } else if (item && typeof item === "object") {
            const rec = item as Record<string, unknown>;
            if (typeof rec["name"] === "string") {
              excludedPlayers.push({
                name: rec["name"],
                team: typeof rec["team"] === "string" ? rec["team"] : "",
                position: typeof rec["position"] === "string" ? rec["position"] : "UNKNOWN",
                reason: typeof rec["reason"] === "string" ? rec["reason"] : "Stage-0 excluded",
              });
            }
          }
        }
      }
      const events = raw["events"];
      if (Array.isArray(events)) {
        for (const ev of events) {
          if (!ev || typeof ev !== "object") continue;
          const rec = ev as Record<string, unknown>;
          const kickoff = typeof rec["kickoff_utc"] === "string" ? rec["kickoff_utc"] : "";
          const teams = Array.isArray(rec["teams"]) ? rec["teams"] : [];
          for (const tm of teams) {
            if (typeof tm === "string" && kickoff) {
              kickoffByTeam[tm.toUpperCase()] = kickoff;
            }
          }
        }
      }
    }
  } catch {
    // Safe fallback to bundled pool metadata when filesystem is restricted.
  }

  const byKey = new Map<string, LineupDoctorPoolPlayer>();
  for (const p of activeDkPoolData.players) {
    if (!["QB", "RB", "WR", "TE", "DST"].includes(p.pos)) continue;
    const key = `${normalizePlayerKey(p.name)}|${p.pos}|${p.team}`;
    if (!byKey.has(key)) {
      byKey.set(key, {
        id: p.id,
        name: p.name,
        pos: p.pos as DfsPos,
        team: p.team,
        opp: p.opp,
        salary: p.salary,
        projectedPoints: p.proj,
        kickoffUtc: p.kickoffUtc || kickoffByTeam[p.team] || "2026-12-06T18:00:00Z",
        status: p.status,
      });
    }
  }

  return {
    stage0: { season, week, confirmedQb1, excludedPlayers, kickoffByTeam },
    pool: Array.from(byKey.values()),
  };
}

function inferRepairTargetPos(
  broken: LineupDoctorSlotResult,
  index: number,
  contestType: ContestFormat,
): DfsPos {
  if (broken.pos !== "UNKNOWN") return broken.pos;
  const slot = broken.assignedSlot.toUpperCase();
  if (slot === "QB" || slot === "RB" || slot === "WR" || slot === "TE" || slot === "DST") {
    return slot;
  }
  if (resolveDstTeamCode(broken.inputName) !== null) return "DST";
  if (contestType === "classic") {
    const expected = CLASSIC_SLOT_ORDER[index];
    if (expected === "QB" || expected === "RB" || expected === "WR" || expected === "TE" || expected === "DST") {
      return expected;
    }
  }
  return "WR";
}

function isInactiveStatus(status: string | undefined): string | null {
  if (!status) return null;
  const u = status.trim().toUpperCase();
  if (u === "BYE") return "is on BYE this week";
  if (u === "TNF") return "already kicked off on Thursday Night Football";
  if (u === "O" || u === "OUT") return "is ruled OUT";
  if (u === "IR") return "is on Injured Reserve";
  if (u === "D") return "is listed Doubtful";
  return null;
}

/**
 * Pure, sub-50ms Stage-0 lineup audit + salary-legal repair engine.
 */
export function auditAndRepairDfsLineup(
  input: LineupDoctorInput,
  stage0: Stage0TruthSnapshot,
  pool: readonly LineupDoctorPoolPlayer[],
): LineupDoctorReport {
  const expectedCount = input.contestType === "showdown" ? 6 : 9;
  const issues: string[] = [];

  if (input.players.length !== expectedCount) {
    issues.push(
      `Expected ${expectedCount} players for ${input.contestType} mode, received ${input.players.length}.`,
    );
  }

  const excludedMap = new Map<string, Stage0ExcludedEntry>();
  for (const entry of stage0.excludedPlayers) {
    excludedMap.set(normalizePlayerKey(entry.name), entry);
  }

  const resolver = new EntityResolver(pool);
  const seenKeys = new Set<string>();
  const resolvedSlots: LineupDoctorSlotResult[] = [];
  const teamsSeen = new Set<string>();

  for (let i = 0; i < input.players.length; i++) {
    const rawItem = input.players[i]!;
    const rawName = typeof rawItem === "string" ? rawItem : rawItem.name;
    const explicitSlot = typeof rawItem === "string" ? undefined : rawItem.slot?.toUpperCase();
    const explicitSalary = typeof rawItem === "string" ? undefined : rawItem.salary;

    const normKey = normalizePlayerKey(rawName);
    if (!normKey) {
      issues.push(`Slot ${i + 1} is empty.`);
      continue;
    }

    const preferredPos =
      explicitSlot && ["QB", "RB", "WR", "TE", "DST"].includes(explicitSlot)
        ? explicitSlot
        : input.contestType === "classic" && i < CLASSIC_SLOT_ORDER.length && CLASSIC_SLOT_ORDER[i] !== "FLEX"
          ? CLASSIC_SLOT_ORDER[i]
          : undefined;

    const matchRes = resolver.resolve(rawName, preferredPos);
    const matched = matchRes.entity;
    const dedupeKey = matched ? `${normalizePlayerKey(matched.name)}|${matched.pos}` : normKey;
    if (seenKeys.has(dedupeKey)) {
      issues.push(`Duplicate player in lineup: ${matched?.name ?? rawName}.`);
    }
    seenKeys.add(dedupeKey);

    const resolvedName = matched?.name ?? rawName.trim();
    const team = matched?.team ?? "";
    const pos: DfsPos | "UNKNOWN" = matched?.pos ?? "UNKNOWN";
    const baseSalary = explicitSalary ?? matched?.salary ?? 0;
    const isCaptain =
      input.contestType === "showdown" &&
      (explicitSlot === "CPT" || (explicitSlot === undefined && i === 0));
    const effectiveSalary = isCaptain ? Math.round(baseSalary * 1.5) : baseSalary;
    const effectiveProj = isCaptain
      ? Number(((matched?.projectedPoints ?? 0) * 1.5).toFixed(2))
      : matched?.projectedPoints ?? 0;
    const kickoffUtc = matched?.kickoffUtc ?? stage0.kickoffByTeam[team] ?? "2026-12-06T18:00:00Z";

    if (team && team !== "NFL") {
      teamsSeen.add(team);
    }

    let status: LineupDoctorSlotResult["status"] = matched ? "OK" : "UNRESOLVED";
    let warning: string | null = matched
      ? null
      : matchRes.matchType === "ambiguous" && matchRes.ambiguousCandidates
        ? `Ambiguous player '${rawName.trim()}' (did you mean ${matchRes.ambiguousCandidates.join(", ")}?).`
        : `Player '${rawName.trim()}' was not found on the active Week ${stage0.week} pool.`;

    const excluded = excludedMap.get(normalizePlayerKey(resolvedName)) ?? excludedMap.get(normKey);
    const inactiveReason = isInactiveStatus(matched?.status);
    if (excluded) {
      status = "EXCLUDED";
      warning = `${resolvedName} is Stage-0 excluded (${excluded.reason}).`;
      issues.push(warning);
    } else if (inactiveReason) {
      status = "EXCLUDED";
      warning = `${resolvedName} ${inactiveReason}.`;
      issues.push(warning);
    } else if (pos === "QB" && team && stage0.confirmedQb1[team]) {
      const expectedQb = stage0.confirmedQb1[team]!;
      if (normalizePlayerKey(expectedQb) !== normalizePlayerKey(resolvedName)) {
        status = "BACKUP_QB";
        warning = `${resolvedName} is not confirmed ${team} QB1 (starter is ${expectedQb}).`;
        issues.push(warning);
      }
    }

    if (status === "UNRESOLVED" && warning) {
      issues.push(warning);
    }

    resolvedSlots.push({
      assignedSlot:
        explicitSlot ??
        (input.contestType === "showdown"
          ? i === 0
            ? "CPT"
            : "FLEX"
          : pos !== "UNKNOWN"
            ? pos
            : CLASSIC_SLOT_ORDER[i] ?? "FLEX"),
      inputName: rawName.trim(),
      resolvedName,
      pos,
      team,
      salary: effectiveSalary,
      projectedPoints: effectiveProj,
      kickoffUtc,
      status,
      warning,
    });
  }

  let recommendedFlexPlayer: string | null = null;
  let lateSwapOptimal = true;

  if (input.contestType === "classic" && resolvedSlots.length > 0) {
    const qbCount = resolvedSlots.filter((s) => s.pos === "QB").length;
    const rbCount = resolvedSlots.filter((s) => s.pos === "RB").length;
    const wrCount = resolvedSlots.filter((s) => s.pos === "WR").length;
    const teCount = resolvedSlots.filter((s) => s.pos === "TE").length;
    const dstCount = resolvedSlots.filter((s) => s.pos === "DST").length;
    const unknownCount = resolvedSlots.filter((s) => s.pos === "UNKNOWN").length;

    // P0 Fix: never skip Classic roster shape validation when unknownCount > 0.
    const validClassicShape =
      unknownCount === 0 &&
      qbCount === 1 &&
      dstCount === 1 &&
      rbCount >= 2 &&
      rbCount <= 3 &&
      wrCount >= 3 &&
      wrCount <= 4 &&
      teCount >= 1 &&
      teCount <= 2 &&
      rbCount + wrCount + teCount === 7;

    if (!validClassicShape) {
      issues.push(
        `Classic requires 1 QB, 2-3 RB, 3-4 WR, 1-2 TE, 1 DST (received QB:${qbCount} RB:${rbCount} WR:${wrCount} TE:${teCount} DST:${dstCount}${unknownCount > 0 ? ` UNRESOLVED:${unknownCount}` : ""}).`,
      );
    }

    // Compute late-swap FLEX recommendation even if another slot is unresolved.
    const flexCandidates = resolvedSlots.filter(
      (s) =>
        (s.pos === "RB" && rbCount > 2) ||
        (s.pos === "WR" && wrCount > 3) ||
        (s.pos === "TE" && teCount > 1),
    );
    if (flexCandidates.length > 0) {
      const latest = [...flexCandidates].sort((a, b) =>
        b.kickoffUtc.localeCompare(a.kickoffUtc),
      )[0]!;
      recommendedFlexPlayer = latest.resolvedName;
      const currentFlex = resolvedSlots.find((s) => s.assignedSlot === "FLEX");
      if (currentFlex && currentFlex.kickoffUtc < latest.kickoffUtc) {
        lateSwapOptimal = false;
      }
      let flexAssigned = false;
      for (let idx = 0; idx < resolvedSlots.length; idx++) {
        const slot = resolvedSlots[idx]!;
        if (!flexAssigned && slot.resolvedName === latest.resolvedName) {
          resolvedSlots[idx] = { ...slot, assignedSlot: "FLEX" };
          flexAssigned = true;
        } else if (slot.pos !== "UNKNOWN") {
          resolvedSlots[idx] = { ...slot, assignedSlot: slot.pos };
        }
      }
    }
  }

  const totalSalary = resolvedSlots.reduce((acc, s) => acc + s.salary, 0);
  if (totalSalary > SALARY_CAP) {
    issues.push(
      `Lineup salary $${totalSalary.toLocaleString("en-US")} exceeds $50,000 DraftKings cap.`,
    );
  }

  if (resolvedSlots.length >= 2 && teamsSeen.size < 2) {
    issues.push("DraftKings lineups must include players from at least 2 NFL teams.");
  }

  // Compute salary-legal 1-swap repair suggestions for EXCLUDED, BACKUP_QB, and UNRESOLVED slots.
  const swaps: LineupDoctorRepairMove[] = [];
  const repaired = resolvedSlots.map((s) => ({ ...s }));
  const brokenIndices = resolvedSlots
    .map((s, idx) =>
      s.status === "EXCLUDED" || s.status === "BACKUP_QB" || s.status === "UNRESOLVED"
        ? idx
        : -1,
    )
    .filter((idx) => idx >= 0);

  if (brokenIndices.length > 0) {
    const usedRepairKeys = new Set(seenKeys);
    let runningSalary = totalSalary;

    const minActiveSalaryForPos = (pos: DfsPos, mult: number): number => {
      let minSal = Infinity;
      for (const cand of pool) {
        if (cand.pos !== pos || cand.salary <= 0 || cand.projectedPoints <= 0) continue;
        if (isInactiveStatus(cand.status) !== null) continue;
        const k = `${normalizePlayerKey(cand.name)}|${cand.pos}`;
        if (usedRepairKeys.has(k) || excludedMap.has(normalizePlayerKey(cand.name))) continue;
        const s = Math.round(cand.salary * mult);
        if (s < minSal) minSal = s;
      }
      return Number.isFinite(minSal) ? minSal : 0;
    };

    for (let bIdx = 0; bIdx < brokenIndices.length; bIdx++) {
      const idx = brokenIndices[bIdx]!;
      const broken = repaired[idx]!;
      const targetPos = inferRepairTargetPos(broken, idx, input.contestType);
      const isCpt = broken.assignedSlot === "CPT";
      const mult = isCpt ? 1.5 : 1;

      // Reserve minimum cap for any subsequent broken slots still awaiting repair
      let reserveForRemaining = 0;
      for (let j = bIdx + 1; j < brokenIndices.length; j++) {
        const nextIdx = brokenIndices[j]!;
        const nextBroken = repaired[nextIdx]!;
        const nextPos = inferRepairTargetPos(nextBroken, nextIdx, input.contestType);
        const nextMult = nextBroken.assignedSlot === "CPT" ? 1.5 : 1;
        const minNeeded = minActiveSalaryForPos(nextPos, nextMult);
        reserveForRemaining += Math.max(0, minNeeded - nextBroken.salary);
      }

      const budgetForSlot = SALARY_CAP - (runningSalary - broken.salary) - reserveForRemaining;

      const candidates = pool
        .filter((cand) => {
          const k = `${normalizePlayerKey(cand.name)}|${cand.pos}`;
          if (usedRepairKeys.has(k) || excludedMap.has(normalizePlayerKey(cand.name))) {
            return false;
          }
          if (isInactiveStatus(cand.status) !== null) return false;
          if (cand.pos !== targetPos) return false;
          if (cand.salary <= 0) return false;
          if (cand.pos === "QB" && stage0.confirmedQb1[cand.team]) {
            if (
              normalizePlayerKey(stage0.confirmedQb1[cand.team]!) !==
              normalizePlayerKey(cand.name)
            ) {
              return false;
            }
          }
          return Math.round(cand.salary * mult) <= budgetForSlot && cand.projectedPoints > 0;
        })
        .sort((a, b) => b.projectedPoints - a.projectedPoints);

      const best = candidates[0];
      if (best) {
        const addSal = Math.round(best.salary * mult);
        const addProj = Number((best.projectedPoints * mult).toFixed(2));
        usedRepairKeys.add(`${normalizePlayerKey(best.name)}|${best.pos}`);
        runningSalary = runningSalary - broken.salary + addSal;
        swaps.push({
          slot: broken.assignedSlot,
          dropName: broken.resolvedName,
          dropSalary: broken.salary,
          addName: best.name,
          addPos: best.pos,
          addTeam: best.team,
          addSalary: addSal,
          projectedGain: Number((addProj - broken.projectedPoints).toFixed(2)),
        });
        repaired[idx] = {
          assignedSlot: broken.assignedSlot,
          inputName: best.name,
          resolvedName: best.name,
          pos: best.pos,
          team: best.team,
          salary: addSal,
          projectedPoints: addProj,
          kickoffUtc: best.kickoffUtc,
          status: "OK",
          warning: null,
        };
      }
    }
  }

  const totalProjected = Number(
    resolvedSlots.reduce((acc, s) => acc + s.projectedPoints, 0).toFixed(2),
  );

  return {
    ok: issues.length === 0,
    contestType: input.contestType,
    season: stage0.season,
    week: stage0.week,
    totalSalary,
    salaryCap: SALARY_CAP,
    remainingSalary: SALARY_CAP - totalSalary,
    teamCount: teamsSeen.size,
    lateSwapOptimal,
    recommendedFlexPlayer,
    issues: Array.from(new Set(issues)),
    slots: resolvedSlots,
    projectedPoints: totalProjected,
    suggestedSwaps: swaps,
    repairedLineup: swaps.length > 0 ? repaired : null,
    requiresUpgradeForRepairs: false,
  };
}

/**
 * Redacts proprietary projection sums and optimal repair swaps on the server
 * for unentitled FREE viewers while preserving free Stage-0 safety diagnostics.
 */
export function redactLineupDoctorForFreeViewer(
  report: LineupDoctorReport,
  hasFullAccess: boolean,
): LineupDoctorReport {
  if (hasFullAccess) return report;
  const redactedSlots = report.slots.map((s) => ({
    ...s,
    projectedPoints: 0,
  }));
  return {
    ...report,
    slots: redactedSlots,
    projectedPoints: null,
    suggestedSwaps: null,
    repairedLineup: null,
    requiresUpgradeForRepairs: true,
  };
}
