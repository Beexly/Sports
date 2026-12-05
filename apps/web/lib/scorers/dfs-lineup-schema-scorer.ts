import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import type {
  SnapCountsSnapshot,
  StartingLineupsSnapshot,
  TdReportSnapshot,
} from "@/lib/nfl-analytics/types";
import { americanToImpliedProb } from "@/lib/ledger/verify-math";
import { resolveRepoRoot } from "./calibration-record-scorer";

const DK_CLASSIC_CAP = 50_000;
const EXCLUDED_DFS_STATUSES = new Set(["O", "IR", "D"]);
const VALID_LINEUP_STATUSES = new Set(["CONFIRMED", "EXPECTED", "QUESTIONABLE", "OUT"]);

export interface DfsPoolPlayerInput {
  readonly name: string;
  readonly pos: string;
  readonly team: string;
  readonly salary: number;
  readonly status?: string | null;
  readonly proj?: number | null;
  readonly slateIds?: ReadonlyArray<number>;
}

export interface DfsPoolSlateInput {
  readonly draftGroupId: number;
  readonly slateLabel: string;
  readonly gameType: string;
  readonly uniquePlayersCount?: number;
}

export interface DfsPoolInput {
  readonly season: number;
  readonly week: number;
  readonly generatedUtc: string;
  readonly slates: ReadonlyArray<DfsPoolSlateInput>;
  readonly confirmedQb1?: Readonly<Record<string, string>>;
  readonly players: ReadonlyArray<DfsPoolPlayerInput>;
}

export interface DfsLineupSchemaScorerOptions {
  readonly maxSnapshotAgeHours?: number;
  readonly now?: Date;
  readonly cwd?: string;
  readonly dfsPoolOverride?: DfsPoolInput;
  readonly stage0TruthOverride?: {
    readonly confirmed_qb1?: Readonly<Record<string, string>>;
  };
  readonly snapCountsOverride?: SnapCountsSnapshot;
  readonly startingLineupsOverride?: StartingLineupsSnapshot;
  readonly tdReportOverride?: TdReportSnapshot;
}

export interface DfsLineupSchemaScorerResult {
  readonly ok: boolean;
  readonly scorer: "dfs_lineup_schema";
  readonly violations: ReadonlyArray<string>;
  readonly warnings: ReadonlyArray<string>;
  readonly summary: {
    readonly classicSlatesChecked: number;
    readonly minClassic9SlotSalary: number | null;
    readonly qb1TeamsChecked: number;
    readonly snapRowsChecked: number;
    readonly lineupGamesChecked: number;
    readonly tdRowsChecked: number;
    readonly tdQuotedRowsChecked: number;
  };
}

function checkFreshness(
  label: string,
  generatedUtc: string | undefined,
  maxAgeHours: number,
  now: Date,
  violations: string[],
): void {
  if (!generatedUtc || typeof generatedUtc !== "string") {
    violations.push(`${label}_missing_generatedUtc`);
    return;
  }
  const ts = Date.parse(generatedUtc);
  if (!Number.isFinite(ts)) {
    violations.push(`${label}_invalid_generatedUtc:${generatedUtc}`);
    return;
  }
  const ageHours = (now.getTime() - ts) / 3_600_000;
  if (ageHours > maxAgeHours) {
    violations.push(
      `${label}_stale_snapshot:${ageHours.toFixed(1)}h>max_${maxAgeHours}h`,
    );
  }
}

function minClassicNineSlotSalary(players: readonly DfsPoolPlayerInput[]): number | null {
  const active = players.filter(
    (p) =>
      Number.isFinite(p.salary) &&
      p.salary > 0 &&
      !EXCLUDED_DFS_STATUSES.has((p.status ?? "").trim().toUpperCase()) &&
      (p.status ?? "").trim().toUpperCase() !== "BYE",
  );
  const byPos = (pos: string) =>
    active
      .filter((p) => p.pos === pos)
      .sort((a, b) => a.salary - b.salary);

  const qbs = byPos("QB");
  const rbs = byPos("RB");
  const wrs = byPos("WR");
  const tes = byPos("TE");
  const dsts = byPos("DST");

  if (qbs.length < 1 || rbs.length < 2 || wrs.length < 3 || tes.length < 1 || dsts.length < 1) {
    return null;
  }

  const flexCandidates = [
    ...rbs.slice(2),
    ...wrs.slice(3),
    ...tes.slice(1),
  ].sort((a, b) => a.salary - b.salary);

  if (flexCandidates.length < 1) {
    return null;
  }

  return (
    qbs[0]!.salary +
    rbs[0]!.salary +
    rbs[1]!.salary +
    wrs[0]!.salary +
    wrs[1]!.salary +
    wrs[2]!.salary +
    tes[0]!.salary +
    flexCandidates[0]!.salary +
    dsts[0]!.salary
  );
}

export function scoreDfsAndLineupSchemas(
  options: DfsLineupSchemaScorerOptions = {},
): DfsLineupSchemaScorerResult {
  const root = resolveRepoRoot(options.cwd);
  const maxAgeHours = options.maxSnapshotAgeHours ?? 336;
  const now = options.now ?? new Date();
  const violations: string[] = [];
  const warnings: string[] = [];

  const loadJson = <T>(relPath: string): T => {
    const abs = path.join(root, relPath);
    if (!existsSync(abs)) {
      throw new Error(`Missing required artifact: ${abs}`);
    }
    return JSON.parse(readFileSync(abs, "utf8")) as T; // nosemgrep
  };

  // 1. Active DK NFL Pool + Stage-0 QB1 alignment
  const pool =
    options.dfsPoolOverride ??
    loadJson<DfsPoolInput>("apps/web/lib/fantasy/active-dk-nfl-pool.json");
  const stage0 =
    options.stage0TruthOverride ??
    loadJson<{ confirmed_qb1?: Readonly<Record<string, string>> }>(
      "data/nflverse/stage0_truth_s2026_w13.json",
    );

  checkFreshness("dfs_pool", pool.generatedUtc, maxAgeHours, now, violations);

  // Zero O/IR/D excluded players with proj > 0
  for (const p of pool.players) {
    const status = (p.status ?? "").trim().toUpperCase();
    const proj = typeof p.proj === "number" ? p.proj : 0;
    if (EXCLUDED_DFS_STATUSES.has(status) && proj > 0) {
      violations.push(`dfs_excluded_player_nonzero_proj:${p.team}:${p.name}:${status}:${proj}`);
    }
  }

  // $50,000 Classic cap feasibility across 9 slots (QB, 2 RB, 3 WR, TE, FLEX, DST)
  const populatedClassicSlates = pool.slates.filter(
    (s) =>
      s.gameType === "Classic" &&
      (s.uniquePlayersCount === undefined || s.uniquePlayersCount > 0),
  );
  let minClassic9SlotSalaryFound: number | null = null;
  if (populatedClassicSlates.length === 0) {
    violations.push("dfs_no_populated_classic_slates");
  } else {
    for (const slate of populatedClassicSlates) {
      const slatePlayers = pool.players.filter(
        (p) => !p.slateIds || p.slateIds.includes(slate.draftGroupId),
      );
      const minSal = minClassicNineSlotSalary(slatePlayers);
      if (minSal === null) {
        violations.push(`dfs_classic_9slot_infeasible:${slate.draftGroupId}:${slate.slateLabel}`);
      } else {
        if (minClassic9SlotSalaryFound === null || minSal < minClassic9SlotSalaryFound) {
          minClassic9SlotSalaryFound = minSal;
        }
        if (minSal > DK_CLASSIC_CAP) {
          violations.push(
            `dfs_classic_9slot_exceeds_50k_cap:${slate.draftGroupId}:${minSal}>${DK_CLASSIC_CAP}`,
          );
        }
      }
    }
  }

  // confirmed_qb1 alignment with stage0_truth_s2026_w13.json
  const poolQb1 = pool.confirmedQb1 ?? {};
  const s0Qb1 = stage0.confirmed_qb1 ?? {};
  const qbTeams = Object.keys(s0Qb1);
  if (qbTeams.length === 0) {
    violations.push("stage0_missing_confirmed_qb1");
  } else {
    for (const team of qbTeams) {
      const expectedQb = s0Qb1[team];
      const actualQb = poolQb1[team];
      if (!actualQb || actualQb !== expectedQb) {
        violations.push(
          `confirmed_qb1_mismatch:${team}:pool=${actualQb ?? "MISSING"}:stage0=${expectedQb ?? "MISSING"}`,
        );
      }
    }
  }

  // 2. Snap counts snapshot validation
  const snaps =
    options.snapCountsOverride ??
    loadJson<SnapCountsSnapshot>("apps/web/lib/nfl-analytics/snap-counts-snapshot.json");
  checkFreshness("snap_counts", snaps.meta?.generatedUtc, maxAgeHours, now, violations);
  if (!Number.isInteger(snaps.meta?.season) || snaps.meta.season < 2020) {
    violations.push(`snap_counts_invalid_season:${String(snaps.meta?.season)}`);
  }
  if (!Number.isInteger(snaps.meta?.week) || snaps.meta.week < 1 || snaps.meta.week > 22) {
    violations.push(`snap_counts_invalid_week:${String(snaps.meta?.week)}`);
  }
  for (const row of snaps.rows) {
    for (const [winKey, metrics] of Object.entries(row.windows ?? {})) {
      if (!metrics) continue;
      if (
        typeof metrics.snapPct !== "number" ||
        !Number.isFinite(metrics.snapPct) ||
        metrics.snapPct < 0 ||
        metrics.snapPct > 100
      ) {
        violations.push(
          `snap_pct_out_of_range:${row.team}:${row.name}:${winKey}:${String(metrics.snapPct)}`,
        );
      }
    }
  }

  // 3. Starting lineups snapshot validation
  const lineups =
    options.startingLineupsOverride ??
    loadJson<StartingLineupsSnapshot>(
      "apps/web/lib/nfl-analytics/starting-lineups-snapshot.json",
    );
  checkFreshness("starting_lineups", lineups.meta?.generatedUtc, maxAgeHours, now, violations);
  if (!Number.isInteger(lineups.meta?.season) || lineups.meta.season < 2020) {
    violations.push(`starting_lineups_invalid_season:${String(lineups.meta?.season)}`);
  }
  if (!Number.isInteger(lineups.meta?.week) || lineups.meta.week < 1 || lineups.meta.week > 22) {
    violations.push(`starting_lineups_invalid_week:${String(lineups.meta?.week)}`);
  }
  for (const game of lineups.games) {
    for (const side of [game.away, game.home] as const) {
      const seenSlots = new Set<string>();
      for (const starter of side.starters) {
        if (!VALID_LINEUP_STATUSES.has(starter.statusBadge)) {
          violations.push(
            `invalid_starter_status:${game.matchup}:${side.team}:${starter.slotLabel}:${String(starter.statusBadge)}`,
          );
        }
        if (seenSlots.has(starter.slotLabel)) {
          violations.push(
            `duplicate_starter_slot:${game.matchup}:${side.team}:${starter.slotLabel}`,
          );
        }
        seenSlots.add(starter.slotLabel);
      }
    }
  }

  // 4. TD report snapshot validation
  const tdReport =
    options.tdReportOverride ??
    loadJson<TdReportSnapshot>("apps/web/lib/nfl-analytics/td-report-snapshot.json");
  checkFreshness("td_report", tdReport.meta?.generatedUtc, maxAgeHours, now, violations);
  if (!Number.isInteger(tdReport.meta?.season) || tdReport.meta.season < 2020) {
    violations.push(`td_report_invalid_season:${String(tdReport.meta?.season)}`);
  }
  if (!Number.isInteger(tdReport.meta?.week) || tdReport.meta.week < 1 || tdReport.meta.week > 22) {
    violations.push(`td_report_invalid_week:${String(tdReport.meta?.week)}`);
  }

  let tdQuotedRowsChecked = 0;
  for (const row of tdReport.rows) {
    if (
      !Number.isFinite(row.rzCarries) ||
      row.rzCarries < 0 ||
      !Number.isFinite(row.rzTargets) ||
      row.rzTargets < 0 ||
      !Number.isFinite(row.inside5) ||
      row.inside5 < 0
    ) {
      violations.push(`td_negative_redzone_usage:${row.team}:${row.name}`);
    }
    for (const [rankKey, rankVal] of [
      ["defTdRankL2", row.defTdRankL2],
      ["defTdRankL4", row.defTdRankL4],
      ["defTdRankSeason", row.defTdRankSeason],
    ] as const) {
      if (!Number.isFinite(rankVal) || rankVal < 1 || rankVal > 32) {
        violations.push(`td_invalid_def_rank:${row.team}:${row.name}:${rankKey}:${rankVal}`);
      }
    }

    if (row.priceStatus === "QUOTED") {
      tdQuotedRowsChecked += 1;
      const oddsChecks: Array<readonly [string, number | null, number | null]> = [
        ["anytime", row.anytimeBookOdds, row.vegasAnytimeProb],
        ["firstTd", row.firstTdBookOdds, row.vegasFirstTdProb],
        ["twoPlusTd", row.twoPlusTdBookOdds, row.vegasTwoPlusTdProb],
      ];
      let hasAnyValidQuote = false;
      for (const [kind, odds, vegasProb] of oddsChecks) {
        if (odds !== null) {
          hasAnyValidQuote = true;
          if (!Number.isFinite(odds) || Math.abs(odds) < 100) {
            violations.push(`td_quoted_invalid_american_odds:${row.name}:${kind}:${odds}`);
          } else {
            const implied = americanToImpliedProb(odds);
            if (implied === null || !Number.isFinite(implied) || implied <= 0 || implied >= 1) {
              violations.push(`td_quoted_invalid_implied_prob:${row.name}:${kind}:${String(implied)}`);
            }
          }
        }
        if (vegasProb !== null) {
          if (!Number.isFinite(vegasProb) || vegasProb <= 0 || vegasProb >= 1) {
            violations.push(`td_quoted_invalid_vegas_prob:${row.name}:${kind}:${vegasProb}`);
          }
        }
      }
      if (!hasAnyValidQuote) {
        violations.push(`td_quoted_missing_book_odds:${row.name}`);
      }
    }
  }
  if (tdQuotedRowsChecked === 0) {
    warnings.push("td_report_zero_quoted_rows_in_public_feed");
  }

  return {
    ok: violations.length === 0,
    scorer: "dfs_lineup_schema",
    violations,
    warnings,
    summary: {
      classicSlatesChecked: populatedClassicSlates.length,
      minClassic9SlotSalary: minClassic9SlotSalaryFound,
      qb1TeamsChecked: qbTeams.length,
      snapRowsChecked: snaps.rows.length,
      lineupGamesChecked: lineups.games.length,
      tdRowsChecked: tdReport.rows.length,
      tdQuotedRowsChecked,
    },
  };
}
