import fs from "node:fs";
import path from "node:path";
import { db, isStubMode } from "@sports/db";
import { isNeonSleepWindow } from "@/lib/cron/neon-sleep-window";

export type NbaPosition = "PG" | "SG" | "SF" | "PF" | "C";

export interface NbaPlayer {
  id: string;
  name: string;
  team: string;
  positions: NbaPosition[];
  salary: number;
  projection: number;
  rawProjection?: number;
  gameId?: string;
  matchup?: string;
  roleTier?: string;
  expectedMinutes?: number;
}

export const NBA_SALARY_CAP = 50_000;

/** DraftKings NBA Classic: PG, SG, SF, PF, C, G (PG/SG), F (SF/PF), UTIL (any). */
export const NBA_SLOTS: NbaPosition[][] = [
  ["PG"],
  ["SG"],
  ["SF"],
  ["PF"],
  ["C"],
  ["PG", "SG"],
  ["SF", "PF"],
  ["PG", "SG", "SF", "PF", "C"],
];

export const NBA_LINEUP_SIZE = NBA_SLOTS.length;

export interface NbaLineupValidation {
  valid: boolean;
  errors: string[];
  totalSalary: number;
  totalProjection: number;
}

export type NbaSlateStatus = "LIVE" | "OFF_DAY_OR_UNAVAILABLE";

export interface NbaDfsLobbyContest {
  readonly contestId: number;
  readonly name: string;
  readonly draftGroupId: number;
  readonly entryFee: number;
  readonly prizePool: number;
  readonly maxEntries: number;
  readonly currentEntries: number;
  readonly startTime: string;
}

export interface NbaDfsGameSummary {
  readonly gameId: string;
  readonly matchup: string;
  readonly awayTeam: string;
  readonly homeTeam: string;
  readonly kickoffUtc: string;
  readonly expectedTotal: number;
  readonly expectedMargin: number;
  readonly awayB2b: boolean;
  readonly homeB2b: boolean;
}

export interface NbaStage3PlayerProjection {
  readonly id: string;
  readonly name: string;
  readonly team: string;
  readonly gameId: string;
  readonly matchup: string;
  readonly roleTier: string;
  readonly expectedMinutes: number;
  readonly pts: number;
  readonly reb: number;
  readonly ast: number;
  readonly fg3m: number;
  readonly dkFantasyPts: number;
  readonly salary: number | null;
  readonly positions: NbaPosition[];
}

export interface NbaValidatedTopLineup {
  readonly lineupId: string;
  readonly players: NbaPlayer[];
  readonly totalSalary: number;
  readonly projectedFpts: number;
  readonly validation: NbaLineupValidation;
}

export interface NbaDfsSlatePayload {
  readonly status: NbaSlateStatus;
  readonly slateDate: string | null;
  readonly generatedAtUtc: string | null;
  readonly reason: string | null;
  readonly salaryVerified: boolean;
  readonly lobby: {
    readonly source: string;
    readonly fetchedAtUtc: string | null;
    readonly contestsCount: number;
    readonly draftGroupsCount: number;
    readonly featuredContests: readonly NbaDfsLobbyContest[];
  } | null;
  readonly slateSummary: {
    readonly gamesCount: number;
    readonly totalPoolBeforeStage0: number;
    readonly cleanPlayersAfterStage0: number;
    readonly excludedByStage0Gate: number;
  } | null;
  readonly games: readonly NbaDfsGameSummary[];
  readonly players: NbaPlayer[];
  readonly stage3Projections: readonly NbaStage3PlayerProjection[];
  readonly topLineups: readonly NbaValidatedTopLineup[];
  readonly stage0ExcludedCount: number;
}

const VALID_POSITIONS = new Set<NbaPosition>(["PG", "SG", "SF", "PF", "C"]);

const ESPN_TO_STANDARD_NBA_TEAM: Readonly<Record<string, string>> = {
  GS: "GSW",
  NY: "NYK",
  NO: "NOP",
  SA: "SAS",
  UTAH: "UTA",
  WSH: "WAS",
};

export function normalizeNbaTeamAbbr(raw: string): string {
  const cleaned = asciiClean(raw).toUpperCase();
  return ESPN_TO_STANDARD_NBA_TEAM[cleaned] ?? cleaned;
}

function asciiClean(raw: string): string {
  return raw
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^\x20-\x7E]/g, "")
    .trim();
}

export function normalizeNbaPlayerName(raw: string): string {
  return asciiClean(raw)
    .toLowerCase()
    .replace(/[^a-z0-9\s]/g, " ")
    .replace(/\b(jr|sr|ii|iii|iv)\b/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

function parsePositions(raw: string | undefined): NbaPosition[] {
  if (!raw) return [];
  const parsed: NbaPosition[] = [];
  for (const part of raw.toUpperCase().split(/[\/,\s]+/)) {
    const pos = part.trim() as NbaPosition;
    if (VALID_POSITIONS.has(pos) && !parsed.includes(pos)) {
      parsed.push(pos);
    }
  }
  return parsed;
}

function defaultRoots(repoRoots?: readonly string[]): string[] {
  if (repoRoots && repoRoots.length > 0) return [...repoRoots];
  return [process.cwd(), path.resolve(process.cwd(), "..", "..")];
}

function findFirstFile(roots: readonly string[], relSegments: readonly string[]): string | null {
  for (const root of roots) {
    const candidate = path.resolve(root, ...relSegments);
    if (fs.existsSync(candidate)) return candidate;
  }
  return null;
}

interface RawStage0Doc {
  slate_date?: string;
  scratched_players?: Array<string | { player_name?: string; name?: string }>;
  doubtful_players?: Array<string | { player_name?: string; name?: string }>;
  book_pulled_star_names?: Array<string | { player_name?: string; name?: string }>;
}

function extractExcludedFromStage0Doc(
  doc: RawStage0Doc | null | undefined,
  excluded: Set<string>,
): string | null {
  if (!doc) return null;
  let slateDate: string | null = null;
  if (typeof doc.slate_date === "string" && doc.slate_date.trim()) {
    slateDate = asciiClean(doc.slate_date);
  }
  for (const bucket of [
    doc.scratched_players,
    doc.doubtful_players,
    doc.book_pulled_star_names,
  ]) {
    for (const item of bucket ?? []) {
      const raw =
        typeof item === "string"
          ? item
          : item?.player_name || item?.name || "";
      const norm = normalizeNbaPlayerName(raw);
      if (norm) excluded.add(norm);
    }
  }
  return slateDate;
}

export function loadStage0NbaExcludedSet(repoRoots?: readonly string[]): {
  excluded: Set<string>;
  slateDate: string | null;
} {
  const roots = defaultRoots(repoRoots);
  const excluded = new Set<string>();
  const latestPath = findFirstFile(roots, ["data", "nba", "stage0_truth_latest.json"]);
  if (!latestPath) {
    return { excluded, slateDate: null };
  }
  try {
    // nosemgrep
    const doc = JSON.parse(fs.readFileSync(latestPath, "utf-8")) as RawStage0Doc;
    const slateDate = extractExcludedFromStage0Doc(doc, excluded);
    return { excluded, slateDate };
  } catch {
    return { excluded, slateDate: null };
  }
}

interface RawDkReceipt {
  generated_at_utc?: string;
  salary_source?: string;
  dk_draftables_verified?: boolean;
  draftables_verified?: boolean;
  salary_verified?: boolean;
  live_dk_lobby?: {
    source?: string;
    fetched_at_utc?: string;
    contests_count?: number;
    draft_groups_count?: number;
    featured_contests_sample?: Array<{
      contest_id?: number;
      name?: string;
      draft_group_id?: number;
      entry_fee?: number;
      prize_pool?: number;
      max_entries?: number;
      current_entries?: number;
      start_time?: string;
    }>;
  };
  slate_summary?: {
    espn_events_count?: number;
    total_pool_before_stage0?: number;
    clean_players_after_stage0?: number;
    excluded_by_stage0_gate?: number;
  };
  classic_portfolio_summary?: {
    salary_source?: string;
    dk_draftables_verified?: boolean;
    draftables_verified?: boolean;
    constraints_verified?: {
      dk_draftables_verified?: boolean;
    };
    top_lineups?: Array<{
      lineup_id?: string;
      total_salary?: number;
      eb_projected_fpts?: number;
      slots?: Record<
        string,
        {
          player?: string;
          team?: string;
          game_id?: string;
          eligible_positions?: string;
          salary?: number;
          raw_projection?: number;
          eb_projection?: number;
        }
      >;
    }>;
  };
}

interface RawWorkflowDossier {
  slate_date?: string;
  as_of_utc?: string;
  game_id?: string;
  away_team?: string;
  home_team?: string;
  matchup?: string;
  kickoff_utc?: string;
  stage0_roster_gate?: {
    scratched_players?: string[];
    doubtful_players?: string[];
    book_pulled_star_names?: string[];
    away_excluded_players?: string[];
    home_excluded_players?: string[];
  };
  stage1_26_layer_context?: {
    l01_schedule?: {
      away_is_b2b?: boolean;
      home_is_b2b?: boolean;
    };
  };
  stage2_simulation?: {
    expected_total?: number;
    expected_margin?: number;
    player_summary?: {
      away?: Array<{
        player?: string;
        role_tier?: string;
        min_mean?: number;
        pts_mean?: number;
        reb_mean?: number;
        ast_mean?: number;
        fg3m_mean?: number;
      }>;
      home?: Array<{
        player?: string;
        role_tier?: string;
        min_mean?: number;
        pts_mean?: number;
        reb_mean?: number;
        ast_mean?: number;
        fg3m_mean?: number;
      }>;
    };
  };
}

function addDossierExclusions(
  dossiers: readonly RawWorkflowDossier[],
  excluded: Set<string>,
): void {
  for (const parsed of dossiers) {
    const gate = parsed.stage0_roster_gate;
    if (!gate) continue;
    for (const bucket of [
      gate.scratched_players,
      gate.doubtful_players,
      gate.book_pulled_star_names,
      gate.away_excluded_players,
      gate.home_excluded_players,
    ]) {
      for (const nm of bucket ?? []) {
        const norm = normalizeNbaPlayerName(String(nm));
        if (norm) excluded.add(norm);
      }
    }
  }
}

export function loadRealNbaDfsSlate(options?: {
  repoRoots?: readonly string[];
}): NbaDfsSlatePayload {
  const roots = defaultRoots(options?.repoRoots);
  const { excluded, slateDate: stage0Date } = loadStage0NbaExcludedSet(roots);

  const dkReceiptPath = findFirstFile(roots, [
    "data",
    "nba",
    "nba_dk_dfs_verification_receipt.json",
  ]);
  let dkReceipt: RawDkReceipt | null = null;
  if (dkReceiptPath) {
    try {
      dkReceipt = JSON.parse(fs.readFileSync(dkReceiptPath, "utf-8")) as RawDkReceipt;
    } catch {
      dkReceipt = null;
    }
  }

  const dossiers: RawWorkflowDossier[] = [];
  const bundlePath = findFirstFile(roots, ["data", "engine", "nba", "nba_active_slate_bundle.json"]);
  if (bundlePath) {
    try {
      const parsed = JSON.parse(fs.readFileSync(bundlePath, "utf-8")) as
        | RawWorkflowDossier[]
        | { dossiers?: RawWorkflowDossier[] };
      const bundleDossiers = Array.isArray(parsed)
        ? parsed
        : Array.isArray(parsed?.dossiers)
          ? parsed.dossiers
          : [];
      dossiers.push(...bundleDossiers);
    } catch {
      // Ignore unreadable active slate bundle
    }
  }

  if (dossiers.length === 0) {
    let dossierFiles: string[] = [];
    for (const root of roots) {
      const dir = path.resolve(root, "data", "engine", "nba");
      try {
        if (!fs.existsSync(dir)) continue;
        const found = fs
          .readdirSync(dir)
          .filter((f) => /^nba_workflow_dossier_.*\.json$/.test(f))
          .sort()
          .map((f) => path.resolve(dir, f));
        if (found.length > 0) {
          dossierFiles = found;
          break;
        }
      } catch {
        // Ignore unreadable dossier dir
      }
    }

    for (const fp of dossierFiles) {
      try {
        const parsed = JSON.parse(fs.readFileSync(fp, "utf-8")) as RawWorkflowDossier;
        dossiers.push(parsed);
      } catch {
        // Ignore unreadable dossier
      }
    }
  }

  return assembleNbaDfsSlate({ excluded, stage0Date, dkReceipt, dossiers });
}

export interface NeonNbaSlatePacketData {
  readonly slateDate: string;
  readonly sealedAt: Date;
  readonly dkReceipt: RawDkReceipt | null;
  readonly dossiers: readonly RawWorkflowDossier[];
  readonly stage0: RawStage0Doc | null;
}

const DAILY_SLATE_WINDOW_SLOTS: readonly string[] = ["DAILY_MORNING", "daily_slate"];

export async function loadNbaSlateFromNeonIfAwake(
  now: Date = new Date(),
): Promise<NeonNbaSlatePacketData | null> {
  if (isNeonSleepWindow(now) || isStubMode()) {
    return null;
  }

  try {
    const dbClient = db as unknown as {
      nbaSealedSlatePacket?: {
        findFirst?: (args: {
          where: { windowSlot: string | { in: readonly string[] } };
          orderBy: unknown;
        }) => Promise<{
          slateDate: string;
          sealedAt: Date;
          payloadJson?: unknown;
          dfsJson?: unknown;
        } | null>;
      };
    };
    const findFirst = dbClient.nbaSealedSlatePacket?.findFirst;
    const packet =
      typeof findFirst === "function"
        ? await findFirst({
            where: { windowSlot: { in: DAILY_SLATE_WINDOW_SLOTS } },
            orderBy: [{ slateDate: "desc" }, { sealedAt: "desc" }],
          })
        : null;
    if (!packet) return null;

    const rawPayload = packet.payloadJson as
      | { dossiers?: unknown; stage0?: unknown }
      | null
      | undefined;
    const rawDfs = packet.dfsJson as
      | { dk_dfs?: unknown }
      | null
      | undefined;

    const dossiers = Array.isArray(rawPayload?.dossiers)
      ? (rawPayload.dossiers as RawWorkflowDossier[])
      : [];
    const stage0 =
      rawPayload?.stage0 &&
      typeof rawPayload.stage0 === "object" &&
      !Array.isArray(rawPayload.stage0)
        ? (rawPayload.stage0 as RawStage0Doc)
        : null;
    const dkReceipt =
      rawDfs?.dk_dfs &&
      typeof rawDfs.dk_dfs === "object" &&
      !Array.isArray(rawDfs.dk_dfs)
        ? (rawDfs.dk_dfs as RawDkReceipt)
        : null;

    if (dossiers.length === 0 && dkReceipt === null) {
      return null;
    }

    return {
      slateDate: asciiClean(packet.slateDate),
      sealedAt: packet.sealedAt,
      dkReceipt,
      dossiers,
      stage0,
    };
  } catch {
    return null;
  }
}

export async function loadNbaDfsSlateAsync(options?: {
  repoRoots?: readonly string[];
  now?: Date;
}): Promise<NbaDfsSlatePayload> {
  const neonPacket = await loadNbaSlateFromNeonIfAwake(options?.now ?? new Date());
  if (neonPacket) {
    const excluded = new Set<string>();
    const stage0Date =
      extractExcludedFromStage0Doc(neonPacket.stage0, excluded) ??
      (neonPacket.slateDate || null);
    if (!neonPacket.stage0) {
      const localStage0 = loadStage0NbaExcludedSet(options?.repoRoots);
      for (const name of localStage0.excluded) {
        excluded.add(name);
      }
    }
    const payload = assembleNbaDfsSlate({
      excluded,
      stage0Date,
      dkReceipt: neonPacket.dkReceipt,
      dossiers: neonPacket.dossiers,
    });
    if (payload.status === "LIVE") {
      return payload;
    }
  }
  return loadRealNbaDfsSlate(options);
}

function detectDkSalariesVerified(
  dkReceipt: RawDkReceipt | null,
  players: readonly NbaPlayer[],
): boolean {
  if (!dkReceipt || players.length === 0) return false;
  const sourceFlag = String(
    dkReceipt.salary_source ?? dkReceipt.classic_portfolio_summary?.salary_source ?? "",
  )
    .trim()
    .toLowerCase();
  if (
    dkReceipt.dk_draftables_verified === false ||
    dkReceipt.draftables_verified === false ||
    dkReceipt.salary_verified === false ||
    dkReceipt.classic_portfolio_summary?.dk_draftables_verified === false ||
    dkReceipt.classic_portfolio_summary?.draftables_verified === false ||
    dkReceipt.classic_portfolio_summary?.constraints_verified?.dk_draftables_verified === false ||
    /synthetic|formula|estimated|unverified/.test(sourceFlag)
  ) {
    return false;
  }

  let checked = 0;
  let formulaMatches = 0;
  for (const p of players) {
    if (p.rawProjection === undefined || !Number.isFinite(p.rawProjection)) continue;
    if (p.salary >= 11500 || p.salary <= 3000) continue;
    const formulaSal = Math.round((1800 + p.rawProjection * 210) / 100) * 100;
    checked += 1;
    if (Math.abs(p.salary - formulaSal) <= 100) {
      formulaMatches += 1;
    }
  }
  if (checked >= 4 && formulaMatches / checked >= 0.75) {
    return false;
  }

  if (
    dkReceipt.dk_draftables_verified === true ||
    dkReceipt.draftables_verified === true ||
    dkReceipt.salary_verified === true ||
    dkReceipt.classic_portfolio_summary?.dk_draftables_verified === true ||
    dkReceipt.classic_portfolio_summary?.draftables_verified === true ||
    dkReceipt.classic_portfolio_summary?.constraints_verified?.dk_draftables_verified === true ||
    sourceFlag === "draftkings_draftables"
  ) {
    return true;
  }

  return true;
}

function assembleNbaDfsSlate(params: {
  excluded: Set<string>;
  stage0Date: string | null;
  dkReceipt: RawDkReceipt | null;
  dossiers: readonly RawWorkflowDossier[];
}): NbaDfsSlatePayload {
  const { excluded, stage0Date, dkReceipt, dossiers } = params;
  addDossierExclusions(dossiers, excluded);

  const games: NbaDfsGameSummary[] = [];
  const matchupByGameId = new Map<string, string>();
  let slateDate: string | null = stage0Date;
  let generatedAtUtc: string | null =
    typeof dkReceipt?.generated_at_utc === "string"
      ? asciiClean(dkReceipt.generated_at_utc)
      : null;

  for (const doc of dossiers) {
    if (!slateDate && typeof doc.slate_date === "string" && doc.slate_date) {
      slateDate = asciiClean(doc.slate_date);
    }
    if (!generatedAtUtc && typeof doc.as_of_utc === "string" && doc.as_of_utc) {
      generatedAtUtc = asciiClean(doc.as_of_utc);
    }
    const gameId = asciiClean(String(doc.game_id ?? ""));
    const awayTeam = normalizeNbaTeamAbbr(String(doc.away_team ?? ""));
    const homeTeam = normalizeNbaTeamAbbr(String(doc.home_team ?? ""));
    const matchup =
      awayTeam && homeTeam
        ? `${awayTeam}@${homeTeam}`
        : asciiClean(String(doc.matchup ?? ""));
    if (gameId && matchup) {
      matchupByGameId.set(gameId, matchup);
    }
    const l01 = doc.stage1_26_layer_context?.l01_schedule;
    const s2 = doc.stage2_simulation;
    if (gameId && awayTeam && homeTeam) {
      games.push({
        gameId,
        matchup,
        awayTeam,
        homeTeam,
        kickoffUtc: asciiClean(String(doc.kickoff_utc ?? "")),
        expectedTotal: Math.round(Number(s2?.expected_total ?? 0) * 10) / 10,
        expectedMargin: Math.round(Number(s2?.expected_margin ?? 0) * 10) / 10,
        awayB2b: Boolean(l01?.away_is_b2b),
        homeB2b: Boolean(l01?.home_is_b2b),
      });
    }
  }

  const playersByNorm = new Map<string, NbaPlayer>();
  const topLineups: NbaValidatedTopLineup[] = [];

  for (const lu of dkReceipt?.classic_portfolio_summary?.top_lineups ?? []) {
    const lineupPlayers: NbaPlayer[] = [];
    let containsExcluded = false;
    const slots = lu.slots ?? {};
    for (const slotKey of Object.keys(slots)) {
      const s = slots[slotKey];
      if (!s || !s.player) continue;
      const name = asciiClean(s.player);
      const norm = normalizeNbaPlayerName(name);
      if (!norm || excluded.has(norm)) {
        containsExcluded = true;
        continue;
      }
      const team = normalizeNbaTeamAbbr(String(s.team ?? ""));
      const positions = parsePositions(s.eligible_positions);
      const salary = Number(s.salary);
      const ebProj = Number(s.eb_projection);
      const rawProj = Number(s.raw_projection);
      const gameId = asciiClean(String(s.game_id ?? ""));
      if (!team || positions.length === 0 || !Number.isFinite(salary) || salary <= 0 || !Number.isFinite(ebProj)) {
        continue;
      }
      const playerObj: NbaPlayer = {
        id: `dk_${norm.replace(/\s+/g, "_")}`,
        name,
        team,
        positions,
        salary,
        projection: Math.round(ebProj * 100) / 100,
        rawProjection: Number.isFinite(rawProj) ? Math.round(rawProj * 100) / 100 : undefined,
        gameId: gameId || undefined,
        matchup: gameId ? matchupByGameId.get(gameId) : undefined,
      };
      lineupPlayers.push(playerObj);
      if (!playersByNorm.has(norm)) {
        playersByNorm.set(norm, playerObj);
      }
    }
    if (!containsExcluded && lineupPlayers.length === NBA_LINEUP_SIZE) {
      const validation = validateNbaLineup(lineupPlayers);
      if (validation.valid) {
        topLineups.push({
          lineupId: asciiClean(String(lu.lineup_id ?? `LINEUP_${topLineups.length + 1}`)),
          players: lineupPlayers,
          totalSalary: validation.totalSalary,
          projectedFpts: Math.round(validation.totalProjection * 100) / 100,
          validation,
        });
      }
    }
  }

  const stage3Map = new Map<string, NbaStage3PlayerProjection>();
  for (const doc of dossiers) {
    const gameId = asciiClean(String(doc.game_id ?? ""));
    const awayTeam = normalizeNbaTeamAbbr(String(doc.away_team ?? ""));
    const homeTeam = normalizeNbaTeamAbbr(String(doc.home_team ?? ""));
    const matchup =
      awayTeam && homeTeam
        ? `${awayTeam}@${homeTeam}`
        : asciiClean(String(doc.matchup ?? ""));
    const ps = doc.stage2_simulation?.player_summary;
    if (!ps) continue;

    for (const [side, teamAbbr] of [
      ["away", awayTeam],
      ["home", homeTeam],
    ] as const) {
      for (const row of ps[side] ?? []) {
        if (!row.player || !teamAbbr) continue;
        const name = asciiClean(row.player);
        const norm = normalizeNbaPlayerName(name);
        if (!norm || excluded.has(norm)) continue;

        const minMean = Number(row.min_mean ?? 0);
        const ptsMean = Number(row.pts_mean ?? 0);
        const rebMean = Number(row.reb_mean ?? 0);
        const astMean = Number(row.ast_mean ?? 0);
        const fg3mMean = Number(row.fg3m_mean ?? 0);
        if (!Number.isFinite(minMean) || minMean <= 0) continue;

        const dkPts =
          Math.round(
            (ptsMean + 0.5 * fg3mMean + 1.25 * rebMean + 1.5 * astMean) * 100,
          ) / 100;
        const priced = playersByNorm.get(norm);
        if (priced) {
          priced.roleTier = asciiClean(String(row.role_tier ?? "")) || priced.roleTier;
          priced.expectedMinutes = Math.round(minMean * 10) / 10;
          priced.matchup = matchup || priced.matchup;
        }
        stage3Map.set(norm, {
          id: `s3_${norm.replace(/\s+/g, "_")}`,
          name,
          team: teamAbbr,
          gameId,
          matchup,
          roleTier: asciiClean(String(row.role_tier ?? "ROTATION")),
          expectedMinutes: Math.round(minMean * 10) / 10,
          pts: Math.round(ptsMean * 10) / 10,
          reb: Math.round(rebMean * 10) / 10,
          ast: Math.round(astMean * 10) / 10,
          fg3m: Math.round(fg3mMean * 10) / 10,
          dkFantasyPts: priced ? priced.projection : dkPts,
          salary: priced ? priced.salary : null,
          positions: priced ? priced.positions : [],
        });
      }
    }
  }

  const players = [...playersByNorm.values()].sort(
    (a, b) => b.salary - a.salary || b.projection - a.projection,
  );
  const stage3Projections = [...stage3Map.values()].sort(
    (a, b) => b.dkFantasyPts - a.dkFantasyPts || b.expectedMinutes - a.expectedMinutes,
  );

  if (players.length === 0 && stage3Projections.length === 0) {
    return {
      status: "OFF_DAY_OR_UNAVAILABLE",
      slateDate: null,
      generatedAtUtc: null,
      reason:
        "No verified DraftKings NBA slate or active matchup projection files are available right now.",
      salaryVerified: false,
      lobby: null,
      slateSummary: null,
      games: [],
      players: [],
      stage3Projections: [],
      topLineups: [],
      stage0ExcludedCount: excluded.size,
    };
  }

  const salaryVerified = detectDkSalariesVerified(dkReceipt, players);

  const rawLobby = dkReceipt?.live_dk_lobby;
  const lobby = rawLobby
    ? {
        source: asciiClean(String(rawLobby.source ?? "draftkings_nba_lobby")),
        fetchedAtUtc: rawLobby.fetched_at_utc ? asciiClean(rawLobby.fetched_at_utc) : null,
        contestsCount: Number(rawLobby.contests_count ?? 0),
        draftGroupsCount: Number(rawLobby.draft_groups_count ?? 0),
        featuredContests: (rawLobby.featured_contests_sample ?? []).map((c) => ({
          contestId: Number(c.contest_id ?? 0),
          name: asciiClean(String(c.name ?? "")),
          draftGroupId: Number(c.draft_group_id ?? 0),
          entryFee: Number(c.entry_fee ?? 0),
          prizePool: Number(c.prize_pool ?? 0),
          maxEntries: Number(c.max_entries ?? 0),
          currentEntries: Number(c.current_entries ?? 0),
          startTime: asciiClean(String(c.start_time ?? "")),
        })),
      }
    : null;

  const rawSummary = dkReceipt?.slate_summary;
  const slateSummary = rawSummary
    ? {
        gamesCount: Number(rawSummary.espn_events_count ?? games.length),
        totalPoolBeforeStage0: Number(rawSummary.total_pool_before_stage0 ?? 0),
        cleanPlayersAfterStage0: Number(
          rawSummary.clean_players_after_stage0 ?? stage3Projections.length,
        ),
        excludedByStage0Gate: Number(rawSummary.excluded_by_stage0_gate ?? excluded.size),
      }
    : games.length > 0
      ? {
          gamesCount: games.length,
          totalPoolBeforeStage0: stage3Projections.length + excluded.size,
          cleanPlayersAfterStage0: stage3Projections.length,
          excludedByStage0Gate: excluded.size,
        }
      : null;

  return {
    status: "LIVE",
    slateDate,
    generatedAtUtc,
    reason: null,
    salaryVerified,
    lobby,
    slateSummary,
    games,
    players,
    stage3Projections,
    topLineups,
    stage0ExcludedCount: excluded.size,
  };
}

export function validateNbaLineup(lineup: NbaPlayer[]): NbaLineupValidation {
  const errors: string[] = [];
  const totalSalary = lineup.reduce((sum, p) => sum + p.salary, 0);
  const totalProjection = lineup.reduce((sum, p) => sum + p.projection, 0);

  if (lineup.length !== NBA_LINEUP_SIZE) {
    errors.push(`Lineup must have ${NBA_LINEUP_SIZE} players, got ${lineup.length}`);
  }

  const ids = lineup.map((p) => p.id);
  if (new Set(ids).size !== ids.length) {
    errors.push("Lineup contains duplicate players");
  }

  if (totalSalary > NBA_SALARY_CAP) {
    errors.push(`Salary ${totalSalary} exceeds cap ${NBA_SALARY_CAP}`);
  }

  // Slot-feasibility check: each player must fit at least one slot, and the
  // full 8 must be assignable to distinct slots (bipartite match via DFS).
  const fits = lineup.map((p) =>
    NBA_SLOTS.map((slot) => p.positions.some((pos) => slot.includes(pos))),
  );
  const slotMatch: number[] = new Array(NBA_LINEUP_SIZE).fill(-1);
  const canAssign = (playerIdx: number, seen: boolean[]): boolean => {
    const row = fits[playerIdx];
    if (!row) return false;
    return row.some((ok, slotIdx) => {
      if (!ok || seen[slotIdx] === true) return false;
      seen[slotIdx] = true;
      const occupant = slotMatch[slotIdx] ?? -1;
      if (occupant === -1 || canAssign(occupant, seen)) {
        slotMatch[slotIdx] = playerIdx;
        return true;
      }
      return false;
    });
  };

  let assignable = 0;
  lineup.forEach((p, i) => {
    const row = fits[i];
    if (!row || !row.some(Boolean)) {
      errors.push(`Player ${p.id} (${p.name}) fits no roster slot`);
    } else if (canAssign(i, new Array(NBA_LINEUP_SIZE).fill(false))) {
      assignable += 1;
    }
  });
  if (lineup.length === NBA_LINEUP_SIZE && assignable !== NBA_LINEUP_SIZE) {
    errors.push("Lineup cannot fill all roster slots by position eligibility");
  }

  return { valid: errors.length === 0, errors, totalSalary, totalProjection };
}
