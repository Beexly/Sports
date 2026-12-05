/**
 * Sim-Driven Multi-Lineup DFS Optimizer (`POST /api/fantasy/sim-optimize`).
 *
 * Combines `dfs-exact.ts` (branch-and-bound optimal anchor) and
 * `dfs-correlation.ts` (correlated Monte Carlo game-script distributions)
 * over the statically bundled Week 13 DraftKings active pool (`active-dk-nfl-pool.json`)
 * or user-uploaded custom CSV slates. Zero DB wakeups (Neon sleep-window safe).
 */

import { NextResponse } from "next/server";
import { z } from "zod";
import activeDkPoolData from "@/lib/fantasy/active-dk-nfl-pool.json";
import { clientIp, consumeRateLimit } from "@/lib/api/rate-limit";
import { getViewerEntitlements } from "@/lib/pricing/tier-access";
import { SALARY_CAP, type DfsPlayer, type DfsPos } from "@/lib/fantasy/dfs-slate";
import { optimizeExact } from "@/lib/fantasy/dfs-exact";
import { mulberry32, simulateLineups } from "@/lib/fantasy/dfs-correlation";
import { bestShowdownLineups, type ShowdownPlayer } from "@/lib/fantasy/showdown";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const CustomPlayerSchema = z.object({
  id: z.string().min(1),
  name: z.string().min(1),
  pos: z.enum(["QB", "RB", "WR", "TE", "DST"]),
  team: z.string().min(2).max(5),
  opp: z.string().default(""),
  salary: z.number().int().nonnegative(),
  proj: z.number().nonnegative(),
  floor: z.number().nonnegative().default(0),
  ceiling: z.number().nonnegative().default(0),
  own: z.number().nonnegative().default(0.08),
  kickoffUtc: z.string().optional(),
  draftableId: z.number().int().optional(),
  playerDkId: z.number().int().optional(),
});

const AdjustmentSchema = z.object({
  proj: z.number().nonnegative().max(100).optional(),
  minExp: z.number().min(0).max(100).optional(),
  maxExp: z.number().min(0).max(100).optional(),
});

const RequestSchema = z.object({
  draftGroupId: z.number().int().default(157298),
  mode: z.enum(["classic", "showdown"]).optional(),
  objective: z.enum(["cash", "gpp", "leverage"]).default("gpp"),
  numLineups: z.number().int().min(1).max(150).default(20),
  minSalaryPct: z.number().min(70).max(100).default(92),
  minUniques: z.number().int().min(1).max(8).default(2),
  qbStackCount: z.number().int().min(0).max(2).default(1),
  bringBack: z.boolean().default(true),
  pinnedIds: z.array(z.string()).max(9).default([]),
  excludedIds: z.array(z.string()).max(400).default([]),
  likedIds: z.array(z.string()).max(100).default([]),
  adjustments: z.record(z.string(), AdjustmentSchema).default({}),
  customPlayers: z.array(CustomPlayerSchema).max(750).optional(),
  seed: z.number().int().min(0).default(202613),
});

interface EnrichedPoolPlayer extends DfsPlayer {
  readonly kickoffUtc: string;
  readonly draftableId: number;
  readonly playerDkId: number;
  readonly cptDraftableId?: number;
  readonly cptSalary?: number;
  readonly isStarter: boolean;
  readonly status: string;
  readonly minExp: number;
  readonly maxExp: number;
}

export interface SimOptimizedSlot {
  readonly slot: string;
  readonly id: string;
  readonly name: string;
  readonly pos: DfsPos;
  readonly team: string;
  readonly opp: string;
  readonly salary: number;
  readonly proj: number;
  readonly floor: number;
  readonly ceiling: number;
  readonly own: number;
  readonly kickoffUtc: string;
  readonly draftableId: number;
  readonly playerDkId: number;
}

export interface SimOptimizedLineup {
  readonly lineupIndex: number;
  readonly mode: "classic" | "showdown";
  readonly totalSalary: number;
  readonly totalProj: number;
  readonly totalFloor: number;
  readonly totalCeiling: number;
  readonly ownSumPct: number;
  readonly simMean: number;
  readonly simP90: number;
  readonly ceilEV: number;
  readonly dupRisk: number;
  readonly top1PctEquity: number;
  readonly simRoiPct: number;
  readonly stackSummary: string;
  readonly slots: readonly SimOptimizedSlot[];
}

function assignLatestKickoffFlex(players: readonly EnrichedPoolPlayer[]): SimOptimizedSlot[] {
  const qbs = players.filter((p) => p.pos === "QB");
  const rbs = players.filter((p) => p.pos === "RB");
  const wrs = players.filter((p) => p.pos === "WR");
  const tes = players.filter((p) => p.pos === "TE");
  const dsts = players.filter((p) => p.pos === "DST");

  const flexPool: EnrichedPoolPlayer[] = [];
  if (rbs.length > 2) flexPool.push(...rbs);
  if (wrs.length > 3) flexPool.push(...wrs);
  if (tes.length > 1) flexPool.push(...tes);

  const flexCandidate = [...flexPool].sort((a, b) =>
    b.kickoffUtc.localeCompare(a.kickoffUtc),
  )[0];

  const ordered: Array<{ slot: string; player: EnrichedPoolPlayer }> = [];
  for (const qb of qbs.slice(0, 1)) ordered.push({ slot: "QB", player: qb });

  let flexUsed = false;
  const takePos = (list: EnrichedPoolPlayer[], baseNeed: number, label: string) => {
    let taken = 0;
    for (const p of list) {
      if (!flexUsed && flexCandidate && p.id === flexCandidate.id) {
        flexUsed = true;
        continue;
      }
      if (taken < baseNeed) {
        ordered.push({ slot: label, player: p });
        taken += 1;
      }
    }
  };

  takePos(rbs, 2, "RB");
  takePos(wrs, 3, "WR");
  takePos(tes, 1, "TE");
  if (flexCandidate) ordered.push({ slot: "FLEX", player: flexCandidate });
  for (const d of dsts.slice(0, 1)) ordered.push({ slot: "DST", player: d });

  return ordered.map(({ slot, player }) => ({
    slot,
    id: player.id,
    name: player.name,
    pos: player.pos,
    team: player.team,
    opp: player.opp,
    salary: player.salary,
    proj: player.proj,
    floor: player.floor,
    ceiling: player.ceiling,
    own: player.own,
    kickoffUtc: player.kickoffUtc,
    draftableId: player.draftableId,
    playerDkId: player.playerDkId,
  }));
}

function buildStackSummary(slots: readonly SimOptimizedSlot[]): string {
  const qb = slots.find((s) => s.pos === "QB");
  if (!qb) {
    const cpt = slots.find((s) => s.slot === "CPT");
    return cpt ? `CPT ${cpt.name} (${cpt.team})` : "Balanced Showdown";
  }
  const mates = slots.filter(
    (s) => s.id !== qb.id && s.team === qb.team && (s.pos === "WR" || s.pos === "TE"),
  );
  const bringBacks = slots.filter(
    (s) => s.team === qb.opp && (s.pos === "RB" || s.pos === "WR" || s.pos === "TE"),
  );
  const matePart = mates.map((m) => m.name.split(" ").pop()).join("+");
  const bbPart = bringBacks.length > 0 ? ` <- ${bringBacks[0]!.name.split(" ").pop()}` : "";
  if (mates.length === 0) {
    return `${qb.name} (${qb.team}) | Solo QB${bbPart}`;
  }
  return `${qb.name} (${qb.team}) + ${matePart}${bbPart}`;
}

function buildClassicCandidate(
  pool: readonly EnrichedPoolPlayer[],
  byPos: Record<DfsPos, EnrichedPoolPlayer[]>,
  pinned: readonly EnrichedPoolPlayer[],
  usage: ReadonlyMap<string, number>,
  totalTarget: number,
  objective: "cash" | "gpp" | "leverage",
  minSalary: number,
  qbStackCount: number,
  bringBack: boolean,
  rand: () => number,
): EnrichedPoolPlayer[] | null {
  const minSal = pool.reduce((m, p) => Math.min(m, p.salary), SALARY_CAP);
  const scorePlayer = (p: EnrichedPoolPlayer, bonus = 0): number => {
    const base =
      objective === "cash"
        ? p.proj
        : objective === "gpp"
          ? p.ceiling * 0.6 + p.proj * 0.4
          : p.ceiling / (p.own * 100 + 1.5) * 4.5 + p.ceiling * 0.35;
    const usedRatio = (usage.get(p.id) ?? 0) / Math.max(1, totalTarget);
    const noise = (rand() - 0.5) * (objective === "cash" ? 1.4 : 4.2);
    return base + bonus - usedRatio * 6.5 + noise;
  };

  const chosen: EnrichedPoolPlayer[] = [];
  const usedIds = new Set<string>();
  const counts: Record<DfsPos, number> = { QB: 0, RB: 0, WR: 0, TE: 0, DST: 0 };

  for (const p of pinned) {
    if (usedIds.has(p.id)) continue;
    chosen.push(p);
    usedIds.add(p.id);
    counts[p.pos] += 1;
  }

  const pickBest = (
    cands: readonly EnrichedPoolPlayer[],
    budget: number,
    topK = 5,
    bonusFn?: (p: EnrichedPoolPlayer) => number,
  ): EnrichedPoolPlayer | null => {
    const valid = cands
      .filter((c) => !usedIds.has(c.id) && c.salary <= budget)
      .map((c) => ({ c, s: scorePlayer(c, bonusFn ? bonusFn(c) : 0) }))
      .sort((a, b) => b.s - a.s);
    if (valid.length === 0) return null;
    const slice = valid.slice(0, Math.min(topK, valid.length));
    return slice[Math.floor(rand() * slice.length)]!.c;
  };

  // 1. QB
  if (counts.QB === 0) {
    const maxBudget = SALARY_CAP - chosen.reduce((s, p) => s + p.salary, 0) - minSal * 7;
    const qb = pickBest(byPos.QB, maxBudget, objective === "cash" ? 2 : 6);
    if (!qb) return null;
    chosen.push(qb);
    usedIds.add(qb.id);
    counts.QB = 1;
  }

  const qb = chosen.find((p) => p.pos === "QB")!;
  const stackBonus = (p: EnrichedPoolPlayer): number => {
    if (p.team === qb.team && (p.pos === "WR" || p.pos === "TE")) return qbStackCount > 0 ? 12 : 0;
    if (bringBack && p.team === qb.opp && (p.pos === "WR" || p.pos === "TE" || p.pos === "RB")) {
      return 6.5;
    }
    return 0;
  };

  // 2. Enforce QB stack pass-catchers early when requested
  let currentStack = chosen.filter(
    (p) => p.team === qb.team && (p.pos === "WR" || p.pos === "TE"),
  ).length;
  while (currentStack < qbStackCount) {
    const slotsLeft = 9 - chosen.length - 1;
    const maxBudget = SALARY_CAP - chosen.reduce((s, p) => s + p.salary, 0) - minSal * slotsLeft;
    const matePool = [...byPos.WR, ...byPos.TE].filter(
      (p) =>
        p.team === qb.team &&
        !usedIds.has(p.id) &&
        ((p.pos === "WR" && counts.WR < 4) || (p.pos === "TE" && counts.TE < 2)),
    );
    const mate = pickBest(matePool, maxBudget, 3, stackBonus);
    if (!mate) break;
    chosen.push(mate);
    usedIds.add(mate.id);
    counts[mate.pos] += 1;
    currentStack += 1;
  }

  // 3. Enforce optional bring-back
  if (bringBack && qb.opp) {
    const hasBringBack = chosen.some(
      (p) => p.team === qb.opp && (p.pos === "RB" || p.pos === "WR" || p.pos === "TE"),
    );
    if (!hasBringBack && chosen.length < 8) {
      const slotsLeft = 9 - chosen.length - 1;
      const maxBudget = SALARY_CAP - chosen.reduce((s, p) => s + p.salary, 0) - minSal * slotsLeft;
      const bbPool = [...byPos.WR, ...byPos.RB, ...byPos.TE].filter(
        (p) =>
          p.team === qb.opp &&
          !usedIds.has(p.id) &&
          ((p.pos === "RB" && counts.RB < 3) ||
            (p.pos === "WR" && counts.WR < 4) ||
            (p.pos === "TE" && counts.TE < 2)),
      );
      const bb = pickBest(bbPool, maxBudget, 3);
      if (bb) {
        chosen.push(bb);
        usedIds.add(bb.id);
        counts[bb.pos] += 1;
      }
    }
  }

  // 4. DST
  if (counts.DST === 0) {
    const slotsLeft = 9 - chosen.length - 1;
    const maxBudget = SALARY_CAP - chosen.reduce((s, p) => s + p.salary, 0) - minSal * slotsLeft;
    const dst = pickBest(
      byPos.DST.filter((d) => d.team !== qb.opp),
      maxBudget,
      5,
    ) ?? pickBest(byPos.DST, maxBudget, 5);
    if (!dst) return null;
    chosen.push(dst);
    usedIds.add(dst.id);
    counts.DST = 1;
  }

  // 5. Fill minimums: 2 RB, 3 WR, 1 TE
  const fillPos = (pos: "RB" | "WR" | "TE", target: number): boolean => {
    while (counts[pos] < target) {
      const slotsLeft = 9 - chosen.length - 1;
      const maxBudget = SALARY_CAP - chosen.reduce((s, p) => s + p.salary, 0) - minSal * slotsLeft;
      const cand = pickBest(byPos[pos], maxBudget, 4, stackBonus);
      if (!cand) return false;
      chosen.push(cand);
      usedIds.add(cand.id);
      counts[pos] += 1;
    }
    return true;
  };
  if (!fillPos("RB", 2) || !fillPos("WR", 3) || !fillPos("TE", 1)) return null;

  // 6. Fill FLEX
  if (chosen.length === 8) {
    const maxBudget = SALARY_CAP - chosen.reduce((s, p) => s + p.salary, 0);
    const flexPool = [...byPos.RB, ...byPos.WR, ...byPos.TE];
    const flex = pickBest(flexPool, maxBudget, 5, stackBonus);
    if (!flex) return null;
    chosen.push(flex);
    usedIds.add(flex.id);
    counts[flex.pos] += 1;
  }

  if (chosen.length !== 9) return null;
  let totalSal = chosen.reduce((s, p) => s + p.salary, 0);
  if (totalSal > SALARY_CAP) return null;

  // 7. Upgrade any low-salary skill slot if remaining cap allows & below minSalary
  if (totalSal < minSalary) {
    for (let idx = 0; idx < chosen.length; idx++) {
      const cur = chosen[idx]!;
      if (pinned.some((p) => p.id === cur.id) || cur.pos === "QB" || cur.pos === "DST") continue;
      const headRoom = SALARY_CAP - totalSal + cur.salary;
      const upgrade = byPos[cur.pos]
        .filter((c) => !usedIds.has(c.id) && c.salary > cur.salary && c.salary <= headRoom)
        .sort((a, b) => b.proj - a.proj)[0];
      if (upgrade) {
        usedIds.delete(cur.id);
        usedIds.add(upgrade.id);
        chosen[idx] = upgrade;
        totalSal = chosen.reduce((s, p) => s + p.salary, 0);
        if (totalSal >= minSalary) break;
      }
    }
  }

  return totalSal <= SALARY_CAP && totalSal >= minSalary * 0.9 ? chosen : null;
}

export async function POST(request: Request): Promise<NextResponse> {
  const rl = consumeRateLimit("fantasy-sim-optimize", clientIp(request), 30, 60_000);
  if (!rl.ok) {
    return NextResponse.json(
      { error: "Rate limit exceeded. Retry shortly." },
      { status: 429, headers: { "retry-after": String(rl.retryAfterSec) } },
    );
  }

  const viewer = await getViewerEntitlements();
  if (!viewer.canUseFantasyFull) {
    return NextResponse.json(
      {
        ok: false,
        error: "Members-only DFS optimizer. Sign in or upgrade to build lineups.",
        upgradeUrl: "/packages",
      },
      { status: 403 },
    );
  }

  let bodyRaw: unknown;
  try {
    bodyRaw = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid JSON payload" }, { status: 400 });
  }

  const parsed = RequestSchema.safeParse(bodyRaw);
  if (!parsed.success) {
    return NextResponse.json(
      { error: "Invalid optimizer configuration", details: parsed.error.flatten() },
      { status: 400 },
    );
  }

  const req = parsed.data;
  const maxAllowed = 150;
  const targetCount = Math.min(req.numLineups, maxAllowed);

  const slateMeta = activeDkPoolData.slates.find((s) => s.draftGroupId === req.draftGroupId);
  const inferredMode: "classic" | "showdown" =
    req.mode ??
    (slateMeta && slateMeta.gameType.toLowerCase().includes("showdown") ? "showdown" : "classic");

  const excludedSet = new Set(req.excludedIds);
  const pinnedSet = new Set(req.pinnedIds);
  const likedSet = new Set(req.likedIds);

  const activePool: EnrichedPoolPlayer[] = [];

  if (req.customPlayers && req.customPlayers.length > 0) {
    for (const p of req.customPlayers) {
      if (excludedSet.has(p.id) || p.salary <= 0) continue;
      const adj = req.adjustments[p.id];
      const baseProj = adj?.proj ?? p.proj;
      const boost = likedSet.has(p.id) ? 1.12 : 1.0;
      const proj = Number((baseProj * boost).toFixed(1));
      if (proj <= 0 && !pinnedSet.has(p.id)) continue;
      activePool.push({
        id: p.id,
        name: p.name,
        pos: p.pos,
        team: p.team.toUpperCase(),
        opp: p.opp.toUpperCase(),
        salary: p.salary,
        proj,
        floor: p.floor > 0 ? p.floor : Number((proj * 0.55).toFixed(1)),
        ceiling: p.ceiling > 0 ? p.ceiling : Number((proj * 1.65).toFixed(1)),
        own: Math.max(0.005, p.own),
        kickoffUtc: p.kickoffUtc ?? "2026-12-06T18:00:00Z",
        draftableId: p.draftableId ?? 0,
        playerDkId: p.playerDkId ?? 0,
        isStarter: true,
        status: "S",
        minExp: adj?.minExp ?? 0,
        maxExp: adj?.maxExp ?? 100,
      });
    }
  } else {
    const dgKey = String(req.draftGroupId);
    for (const raw of activeDkPoolData.players) {
      const slateIds = raw.slateIds as readonly number[];
      if (!slateIds.includes(req.draftGroupId)) continue;
      if (!["QB", "RB", "WR", "TE", "DST"].includes(raw.pos)) continue;
      if (excludedSet.has(raw.id)) continue;
      if (["O", "IR", "D", "BYE", "TNF"].includes(raw.status) && !pinnedSet.has(raw.id)) continue;

      const dgMap = raw.draftableByDg as Record<
        string,
        { draftableId?: number; salary?: number; cptDraftableId?: number; cptSalary?: number }
      >;
      const dgInfo = dgMap[dgKey];
      const salary =
        inferredMode === "showdown"
          ? dgInfo?.salary ?? raw.showdownSalary ?? raw.salary
          : dgInfo?.salary ?? raw.salary;
      if (salary <= 0) continue;

      const adj = req.adjustments[raw.id];
      const baseProj = adj?.proj ?? raw.proj;
      const boost = likedSet.has(raw.id) ? 1.12 : 1.0;
      const proj = Number((baseProj * boost).toFixed(1));
      if (proj <= 0 && !pinnedSet.has(raw.id)) continue;

      const ratio = raw.proj > 0 ? proj / raw.proj : 1;
      activePool.push({
        id: raw.id,
        name: raw.name,
        pos: raw.pos as DfsPos,
        team: raw.team,
        opp: raw.opp,
        salary,
        proj,
        floor: Number((raw.floor * ratio).toFixed(1)),
        ceiling: Number((raw.ceiling * ratio).toFixed(1)),
        own: Math.max(0.005, raw.projOwn || 0.01),
        kickoffUtc: raw.kickoffUtc,
        draftableId: dgInfo?.draftableId ?? raw.draftableId,
        playerDkId: raw.playerDkId,
        cptDraftableId: dgInfo?.cptDraftableId,
        cptSalary: dgInfo?.cptSalary ?? raw.cptSalary,
        isStarter: raw.isStarter,
        status: raw.status,
        minExp: adj?.minExp ?? 0,
        maxExp: adj?.maxExp ?? 100,
      });
    }
  }

  if (activePool.length < (inferredMode === "showdown" ? 6 : 9)) {
    return NextResponse.json(
      { error: "Not enough active eligible players in the selected slate." },
      { status: 422 },
    );
  }

  // Showdown mode path
  if (inferredMode === "showdown") {
    const sdPlayers: ShowdownPlayer[] = activePool.map((p) => ({
      id: p.id,
      name: p.name,
      pos: p.pos,
      team: p.team,
      salary: p.salary,
      proj: p.proj,
      ceiling: p.ceiling,
    }));
    const sdRes = bestShowdownLineups(sdPlayers, Math.min(targetCount, 25));
    if (sdRes.lineups.length === 0) {
      return NextResponse.json(
        { error: sdRes.reason ?? "No feasible Showdown lineups found." },
        { status: 422 },
      );
    }

    const byId = new Map(activePool.map((p) => [p.id, p]));
    const simInputs = sdRes.lineups.map((lu) => [
      { ...byId.get(lu.captain.id)!, salary: Math.round(lu.captain.salary * 1.5), proj: lu.captain.proj * 1.5, floor: byId.get(lu.captain.id)!.floor * 1.5, ceiling: byId.get(lu.captain.id)!.ceiling * 1.5 },
      ...lu.flex.map((f) => byId.get(f.id)!),
    ]);
    const simStats = simulateLineups(simInputs, { sims: 1000, seed: req.seed });

    const outLineups: SimOptimizedLineup[] = sdRes.lineups.map((lu, idx) => {
      const cptOrig = byId.get(lu.captain.id)!;
      const sim = simStats[idx]!;
      const slots: SimOptimizedSlot[] = [
        {
          slot: "CPT",
          id: cptOrig.id,
          name: cptOrig.name,
          pos: cptOrig.pos,
          team: cptOrig.team,
          opp: cptOrig.opp,
          salary: cptOrig.cptSalary ?? Math.round(cptOrig.salary * 1.5),
          proj: Number((cptOrig.proj * 1.5).toFixed(1)),
          floor: Number((cptOrig.floor * 1.5).toFixed(1)),
          ceiling: Number((cptOrig.ceiling * 1.5).toFixed(1)),
          own: cptOrig.own,
          kickoffUtc: cptOrig.kickoffUtc,
          draftableId: cptOrig.cptDraftableId ?? cptOrig.draftableId,
          playerDkId: cptOrig.playerDkId,
        },
        ...lu.flex.map((f) => {
          const orig = byId.get(f.id)!;
          return {
            slot: "FLEX",
            id: orig.id,
            name: orig.name,
            pos: orig.pos,
            team: orig.team,
            opp: orig.opp,
            salary: orig.salary,
            proj: orig.proj,
            floor: orig.floor,
            ceiling: orig.ceiling,
            own: orig.own,
            kickoffUtc: orig.kickoffUtc,
            draftableId: orig.draftableId,
            playerDkId: orig.playerDkId,
          };
        }),
      ];
      return {
        lineupIndex: idx + 1,
        mode: "showdown",
        totalSalary: lu.salary,
        totalProj: Number(lu.proj.toFixed(1)),
        totalFloor: Number(slots.reduce((s, x) => s + x.floor, 0).toFixed(1)),
        totalCeiling: Number(lu.ceiling.toFixed(1)),
        ownSumPct: Number((slots.reduce((s, x) => s + x.own * 100, 0)).toFixed(1)),
        simMean: sim.mean,
        simP90: sim.p90,
        ceilEV: sim.ceilEV,
        dupRisk: sim.dupRisk,
        top1PctEquity: Number(Math.max(0.2, Math.min(18, (sim.ceilEV / 110) * (1 - sim.dupRisk * 0.45) * 2.4)).toFixed(2)),
        simRoiPct: Number(Math.max(-45, Math.min(240, (sim.score - 85) * 2.1)).toFixed(1)),
        stackSummary: buildStackSummary(slots),
        slots,
      };
    });

    const expMap = new Map<string, { name: string; pos: DfsPos; team: string; count: number; projOwn: number }>();
    for (const lu of outLineups) {
      for (const s of lu.slots) {
        const cur = expMap.get(s.id) ?? { name: s.name, pos: s.pos, team: s.team, count: 0, projOwn: s.own };
        cur.count += 1;
        expMap.set(s.id, cur);
      }
    }

    return NextResponse.json({
      ok: true,
      mode: "showdown",
      draftGroupId: req.draftGroupId,
      entitled: viewer.canUseFantasyFull,
      maxAllowed,
      requested: req.numLineups,
      generated: outLineups.length,
      lineups: outLineups,
      exposure: Array.from(expMap.entries())
        .map(([id, v]) => ({
          id,
          name: v.name,
          pos: v.pos,
          team: v.team,
          count: v.count,
          pct: Math.round((v.count / outLineups.length) * 100),
          projOwnPct: Number((v.projOwn * 100).toFixed(1)),
        }))
        .sort((a, b) => b.count - a.count),
      stacksBreakdown: [],
    });
  }

  // Classic mode: seed #1 anchor with exact branch-and-bound (`dfs-exact.ts`), then build diversified portfolio
  const minSalary = Math.round((SALARY_CAP * req.minSalaryPct) / 100);
  const maxOverlap = Math.max(1, 9 - req.minUniques);
  const pinnedPlayers = activePool.filter((p) => pinnedSet.has(p.id));

  // Keep exact search fast (<60ms) by taking top ~110 active players + pinned
  const topForExact = [
    ...pinnedPlayers,
    ...activePool
      .filter((p) => !pinnedSet.has(p.id))
      .sort((a, b) => b.proj - a.proj)
      .slice(0, 110),
  ];

  const exactRes = optimizeExact(
    {
      mode: req.objective,
      locks: pinnedSet,
      excludes: excludedSet,
      minStack: req.qbStackCount,
    },
    topForExact,
  );

  const byId = new Map(activePool.map((p) => [p.id, p]));
  const rawLineups: EnrichedPoolPlayer[][] = [];
  const seenKeys = new Set<string>();
  const usage = new Map<string, number>();

  const registerLineup = (lu: EnrichedPoolPlayer[]): boolean => {
    const key = lu.map((p) => p.id).sort().join("|");
    if (seenKeys.has(key)) return false;
    // Enforce minUniques vs existing lineups (allow slight relaxation only after many attempts)
    const idSet = new Set(lu.map((p) => p.id));
    for (const prev of rawLineups) {
      let overlap = 0;
      for (const p of prev) if (idSet.has(p.id)) overlap += 1;
      if (overlap > maxOverlap) return false;
    }
    seenKeys.add(key);
    rawLineups.push(lu);
    for (const p of lu) usage.set(p.id, (usage.get(p.id) ?? 0) + 1);
    return true;
  };

  if (exactRes.lineup) {
    const mapped = exactRes.lineup.map((p) => byId.get(p.id)).filter((p): p is EnrichedPoolPlayer => Boolean(p));
    if (mapped.length === 9) {
      registerLineup(mapped);
    }
  }

  const rand = mulberry32(req.seed);
  const maxAttempts = targetCount * 35;
  for (let attempt = 0; attempt < maxAttempts && rawLineups.length < targetCount; attempt += 1) {
    // Exclude players who hit their maxExp cap
    const filteredPool = activePool.filter((p) => {
      if (pinnedSet.has(p.id)) return true;
      const usedCount = usage.get(p.id) ?? 0;
      return (usedCount / targetCount) * 100 < p.maxExp;
    });

    const byPos: Record<DfsPos, EnrichedPoolPlayer[]> = {
      QB: [],
      RB: [],
      WR: [],
      TE: [],
      DST: [],
    };
    for (const p of filteredPool) byPos[p.pos].push(p);

    // Force under-exposed minExp players into candidate pinned list when needed
    const forcedMin = filteredPool.filter((p) => {
      if (pinnedSet.has(p.id) || p.minExp <= 0) return false;
      const curPct = ((usage.get(p.id) ?? 0) / targetCount) * 100;
      return curPct < p.minExp && rand() < 0.65;
    });
    const combinedPinned = [...pinnedPlayers];
    for (const fm of forcedMin) {
      if (combinedPinned.length < 4 && !combinedPinned.some((x) => x.id === fm.id)) {
        combinedPinned.push(fm);
      }
    }

    const cand = buildClassicCandidate(
      filteredPool,
      byPos,
      combinedPinned,
      usage,
      targetCount,
      req.objective,
      minSalary,
      req.qbStackCount,
      req.bringBack,
      rand,
    );
    if (cand) {
      registerLineup(cand);
    }
  }

  if (rawLineups.length === 0) {
    return NextResponse.json(
      { error: "No feasible Classic lineups satisfy the current pins, exclusions, and cap filters." },
      { status: 422 },
    );
  }

  const simCount = rawLineups.length <= 30 ? 1500 : 800;
  const simStats = simulateLineups(rawLineups, { sims: simCount, seed: req.seed });

  const outLineups: SimOptimizedLineup[] = rawLineups.map((lu, idx) => {
    const slots = assignLatestKickoffFlex(lu);
    const sim = simStats[idx]!;
    const totalSal = slots.reduce((s, x) => s + x.salary, 0);
    const totalProj = Number(slots.reduce((s, x) => s + x.proj, 0).toFixed(1));
    const totalFloor = Number(slots.reduce((s, x) => s + x.floor, 0).toFixed(1));
    const totalCeiling = Number(slots.reduce((s, x) => s + x.ceiling, 0).toFixed(1));
    const ownSumPct = Number(slots.reduce((s, x) => s + x.own * 100, 0).toFixed(1));
    const top1PctEquity = Number(
      Math.max(0.15, Math.min(16.0, ((sim.ceilEV - 130) / 38) * (1 - sim.dupRisk * 0.45) * 1.9)).toFixed(2),
    );
    const simRoiPct = Number(
      Math.max(-42, Math.min(260, (sim.score - 132) * 3.1)).toFixed(1),
    );

    return {
      lineupIndex: idx + 1,
      mode: "classic",
      totalSalary: totalSal,
      totalProj,
      totalFloor,
      totalCeiling,
      ownSumPct,
      simMean: sim.mean,
      simP90: sim.p90,
      ceilEV: sim.ceilEV,
      dupRisk: sim.dupRisk,
      top1PctEquity,
      simRoiPct,
      stackSummary: buildStackSummary(slots),
      slots,
    };
  });

  // Sort by simulated tournament score or cash projection
  outLineups.sort((a, b) =>
    req.objective === "cash"
      ? b.totalProj - a.totalProj
      : b.simRoiPct - a.simRoiPct || b.ceilEV - a.ceilEV,
  );
  const renumbered = outLineups.map((lu, i) => ({ ...lu, lineupIndex: i + 1 }));

  const expMap = new Map<
    string,
    { name: string; pos: DfsPos; team: string; count: number; projOwn: number }
  >();
  const stackAgg = new Map<
    string,
    { qbName: string; team: string; count: number; sumRoi: number; sumCeil: number }
  >();

  for (const lu of renumbered) {
    for (const s of lu.slots) {
      const cur = expMap.get(s.id) ?? {
        name: s.name,
        pos: s.pos,
        team: s.team,
        count: 0,
        projOwn: s.own,
      };
      cur.count += 1;
      expMap.set(s.id, cur);
    }
    const qb = lu.slots.find((s) => s.pos === "QB");
    if (qb) {
      const sk = stackAgg.get(qb.id) ?? {
        qbName: qb.name,
        team: qb.team,
        count: 0,
        sumRoi: 0,
        sumCeil: 0,
      };
      sk.count += 1;
      sk.sumRoi += lu.simRoiPct;
      sk.sumCeil += lu.ceilEV;
      stackAgg.set(qb.id, sk);
    }
  }

  return NextResponse.json({
    ok: true,
    mode: "classic",
    draftGroupId: req.draftGroupId,
    entitled: viewer.canUseFantasyFull,
    maxAllowed,
    requested: req.numLineups,
    generated: renumbered.length,
    lineups: renumbered,
    exposure: Array.from(expMap.entries())
      .map(([id, v]) => ({
        id,
        name: v.name,
        pos: v.pos,
        team: v.team,
        count: v.count,
        pct: Math.round((v.count / renumbered.length) * 100),
        projOwnPct: Number((v.projOwn * 100).toFixed(1)),
      }))
      .sort((a, b) => b.count - a.count),
    stacksBreakdown: Array.from(stackAgg.values())
      .map((s) => ({
        qbName: s.qbName,
        team: s.team,
        count: s.count,
        pct: Math.round((s.count / renumbered.length) * 100),
        avgSimRoi: Number((s.sumRoi / s.count).toFixed(1)),
        avgCeilEV: Number((s.sumCeil / s.count).toFixed(1)),
      }))
      .sort((a, b) => b.count - a.count),
  });
}
