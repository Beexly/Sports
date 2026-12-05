import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { db, isStubDbUrl, isStubMode } from "@sports/db";
import {
  brierDecomposition,
  expectedCalibrationError,
  type CalibrationSample,
  type ClvVerdict,
} from "@sports/prediction-engine";
import {
  classifyAutopsy,
  type AutopsyClass,
  type AutopsyInput,
  type PickResult,
} from "@sports/prediction-engine/src/pick-autopsy";
import { isNeonSleepWindow } from "@/lib/cron/neon-sleep-window";
import {
  resolveRepoRoot,
  verifySealedBaselineSha256,
} from "@/lib/scorers/calibration-record-scorer";

const RAW_HEX_64_RE = /\b[0-9a-f]{64}\b/gi;
const MAX_DIGEST_CHARS = 1500;

export interface CalibrationMissItem {
  readonly pickId: string;
  readonly matchup: string;
  readonly p: number;
  readonly y: 0 | 1;
  readonly absError: number;
  readonly autopsyClass: AutopsyClass;
}

export interface DreamingConsolidationOptions {
  readonly sport?: string;
  readonly season?: number;
  readonly week?: number;
  readonly window?: string;
  readonly cwd?: string;
  readonly artifactPaths?: ReadonlyArray<string>;
  readonly sealedBaselinePath?: string;
  readonly skipSleepGuard?: boolean;
  readonly dryRun?: boolean;
  readonly now?: Date;
}

export interface DreamingConsolidationResult {
  readonly ok: boolean;
  readonly skipped: boolean;
  readonly skipReason: string | null;
  readonly sport: string;
  readonly season: number;
  readonly week: number | null;
  readonly slateWindowKey: string;
  readonly sealedBaselineSha256: string;
  readonly sealedBaselineUnchanged: boolean;
  readonly settledCount: number;
  readonly wins: number;
  readonly losses: number;
  readonly pushes: number;
  readonly brierScore: number | null;
  readonly eceScore: number | null;
  readonly clvMean: number | null;
  readonly calibrationMisses: ReadonlyArray<CalibrationMissItem>;
  readonly injuryReallocationLessons: ReadonlyArray<string>;
  readonly venueWeatherAnomalies: ReadonlyArray<string>;
  readonly autopsyClassCounts: Readonly<Record<string, number>>;
  readonly compactDigestText: string;
  readonly sourceHash: string;
  readonly persistedToDb: boolean;
  readonly artifactsConsumed: ReadonlyArray<string>;
}

interface NormalizedSettledPlay {
  readonly pickId: string;
  readonly matchup: string;
  readonly result: PickResult;
  readonly confidence: number | null;
  readonly modelProb: number | null;
  readonly clvVerdict: ClvVerdict | null;
  readonly clvValue: number | null;
}

function sanitizeDigestText(text: string): string {
  return text
    .replace(RAW_HEX_64_RE, "[hash-redacted]")
    .replace(/--+/g, ", ")
    .replace(/[\u2013\u2014]/g, ", ")
    .replace(/[^\x20-\x7E\n]/g, "")
    .trim();
}

function normalizePickResult(raw: unknown): PickResult {
  const s = String(raw ?? "").trim().toUpperCase();
  if (s === "WIN" || s === "W") return "WIN";
  if (s === "LOSS" || s === "L") return "LOSS";
  if (s === "PUSH" || s === "P") return "PUSH";
  if (s === "VOID") return "VOID";
  return "PENDING";
}

function normalizeClvVerdict(raw: unknown, clvVal: number | null): ClvVerdict | null {
  const s = String(raw ?? "").trim().toUpperCase();
  if (s === "BEAT_CLOSE" || s === "MATCHED_CLOSE" || s === "LOST_TO_CLOSE") {
    return s;
  }
  if (clvVal !== null && Number.isFinite(clvVal)) {
    if (clvVal > 1e-9) return "BEAT_CLOSE";
    if (clvVal < -1e-9) return "LOST_TO_CLOSE";
    return "MATCHED_CLOSE";
  }
  return null;
}

function parseConfidenceNumber(raw: unknown): number | null {
  if (typeof raw === "number" && Number.isFinite(raw)) {
    return raw;
  }
  if (typeof raw === "string") {
    const m = raw.match(/(\d{1,3})\s*\/\s*100/);
    if (m) return Number(m[1]);
    const n = Number(raw);
    if (Number.isFinite(n)) return n;
  }
  return null;
}

export function assertSealedBaselineUnchanged(
  sealedBaselinePath: string,
  expectedSha256?: string | null,
): string {
  const check = verifySealedBaselineSha256(sealedBaselinePath);
  if (!check.ok || !check.actualSha256) {
    throw new Error(`Sealed baseline integrity failed: ${check.error ?? "unknown"}`);
  }
  if (expectedSha256 && check.actualSha256 !== expectedSha256) {
    throw new Error(
      `Sealed baseline mutated during consolidation: expected ${expectedSha256}, got ${check.actualSha256}`,
    );
  }
  return check.actualSha256;
}

function discoverSettlementArtifacts(
  root: string,
  week: number | undefined,
  windowKey: string,
): string[] {
  const results = new Set<string>();
  const settlementsDir = path.join(root, "data/engine/settlements");
  const engineDir = path.join(root, "data/engine");

  const w13Tnf = path.join(settlementsDir, "week13_tnf_kc_lar_2026-12-03_settlement.json");
  if (existsSync(w13Tnf)) {
    results.add(w13Tnf);
  }

  if (existsSync(settlementsDir)) {
    for (const file of readdirSync(settlementsDir)) {
      if (!file.endsWith(".json")) continue;
      if (week !== undefined && !file.includes(`week${week}`)) continue;
      results.add(path.join(settlementsDir, file));
    }
  }

  if (existsSync(engineDir)) {
    for (const file of readdirSync(engineDir)) {
      if (!file.endsWith(".json") || !file.includes("settlement")) continue;
      if (week === 12 && file.startsWith("week12_")) {
        results.add(path.join(engineDir, file));
      } else if (week === 13 && file.startsWith("week13_")) {
        results.add(path.join(engineDir, file));
      } else if (week === undefined && (file.startsWith("week12_") || file.startsWith("week13_"))) {
        results.add(path.join(engineDir, file));
      }
    }
  }

  // If week 13 requested and no week 13 JSON exists yet, also check week13_tnf file explicitly
  if (week === 13 && windowKey.includes("tnf") && existsSync(w13Tnf)) {
    results.add(w13Tnf);
  }

  return Array.from(results).sort();
}

function parseSettlementArtifact(
  filePath: string,
  plays: NormalizedSettledPlay[],
  injuryLessons: Set<string>,
  weatherAnomalies: Set<string>,
): void {
  const raw = JSON.parse(readFileSync(filePath, "utf8")) as Record<string, unknown>; // nosemgrep
  const matchup =
    typeof raw["matchup"] === "string"
      ? raw["matchup"]
      : typeof raw["game"] === "string"
        ? raw["game"]
        : typeof (raw["game_meta"] as Record<string, unknown> | undefined)?.["matchup"] === "string"
          ? String((raw["game_meta"] as Record<string, unknown>)["matchup"])
          : path.basename(filePath);

  if (typeof raw["venue"] === "string") {
    const venue = raw["venue"];
    if (/(?:mph|rain|snow|wind|36F|outdoor|dome|turf)/i.test(venue)) {
      weatherAnomalies.add(`${matchup}: ${sanitizeDigestText(venue)}`);
    }
  }

  if (Array.isArray(raw["governance_findings"])) {
    for (const item of raw["governance_findings"]) {
      if (typeof item === "string" && item.trim()) {
        injuryLessons.add(sanitizeDigestText(item));
      }
    }
  }

  if (Array.isArray(raw["lessons_added"])) {
    for (const item of raw["lessons_added"]) {
      if (typeof item === "string" && item.trim()) {
        injuryLessons.add(`${matchup}: lesson ${sanitizeDigestText(item)}`);
      }
    }
  }

  const pushPlayArray = (arr: unknown): void => {
    if (!Array.isArray(arr)) return;
    for (const item of arr) {
      if (!item || typeof item !== "object") continue;
      const p = item as Record<string, unknown>;
      const pickId = String(p["pick_id"] ?? p["pickId"] ?? `${path.basename(filePath)}_${plays.length}`);
      const result = normalizePickResult(p["status"] ?? p["outcome"] ?? p["result"]);
      if (result !== "WIN" && result !== "LOSS" && result !== "PUSH") continue;
      const confidence = parseConfidenceNumber(p["confidence"]);
      const modelProb =
        typeof p["model_prob"] === "number"
          ? p["model_prob"]
          : typeof p["p"] === "number"
            ? p["p"]
            : null;
      const clvVal =
        typeof p["clv_value"] === "number"
          ? p["clv_value"]
          : typeof p["clvValue"] === "number"
            ? p["clvValue"]
            : typeof p["edge"] === "number"
              ? p["edge"]
              : null;
      plays.push({
        pickId,
        matchup: typeof p["matchup"] === "string" ? p["matchup"] : matchup,
        result,
        confidence,
        modelProb,
        clvVerdict: normalizeClvVerdict(p["clvVerdict"] ?? p["clv_verdict"], clvVal),
        clvValue: clvVal,
      });
    }
  };

  pushPlayArray(raw["official_play_tickets"]);
  pushPlayArray(raw["plays"]);

  const gradedSurfaces = raw["graded_surfaces"] as Record<string, unknown> | undefined;
  if (gradedSurfaces && typeof gradedSurfaces === "object") {
    for (const [surfaceName, surfaceVal] of Object.entries(gradedSurfaces)) {
      if (!surfaceVal || typeof surfaceVal !== "object") continue;
      if (surfaceName === "research_anchor_parlays") continue;
      const sObj = surfaceVal as Record<string, unknown>;
      pushPlayArray(sObj["plays"]);
    }
  }
}

export async function runPostSlateDreamingConsolidation(
  options: DreamingConsolidationOptions = {},
): Promise<DreamingConsolidationResult> {
  const root = resolveRepoRoot(options.cwd);
  const now = options.now ?? new Date();
  const sport = (options.sport ?? "NFL").trim().toUpperCase();
  const season = options.season ?? 2026;
  const week = options.week ?? null;
  const slateWindowKey = (
    options.window ??
    (week !== null ? `week${week}_slate` : "season_slate")
  ).trim();

  const sealedPath =
    options.sealedBaselinePath ??
    path.join(root, "data/engine/week9_tuesday_0400ct_sealed_baseline_2026.json");

  // Pre-consolidation sealed baseline SHA-256 verification
  const sealedShaBefore = assertSealedBaselineUnchanged(sealedPath);

  if (!options.skipSleepGuard && isNeonSleepWindow(now)) {
    const emptyDigest = sanitizeDigestText(
      `Dreaming skipped during Neon sleep window for ${sport} ${season} ${slateWindowKey}.`,
    );
    return {
      ok: true,
      skipped: true,
      skipReason: "neon_sleep_window_0230_0630_ct",
      sport,
      season,
      week,
      slateWindowKey,
      sealedBaselineSha256: sealedShaBefore,
      sealedBaselineUnchanged: true,
      settledCount: 0,
      wins: 0,
      losses: 0,
      pushes: 0,
      brierScore: null,
      eceScore: null,
      clvMean: null,
      calibrationMisses: [],
      injuryReallocationLessons: [],
      venueWeatherAnomalies: [],
      autopsyClassCounts: {},
      compactDigestText: emptyDigest,
      sourceHash: createHash("sha256").update(emptyDigest, "utf8").digest("hex"),
      persistedToDb: false,
      artifactsConsumed: [],
    };
  }

  const plays: NormalizedSettledPlay[] = [];
  const injuryLessons = new Set<string>();
  const weatherAnomalies = new Set<string>();
  const artifactsConsumed: string[] = [];

  // 1. Load DB settled rows + game signals when DB is reachable
  const dbActive = !isStubDbUrl(process.env["DATABASE_URL"]) && !isStubMode();
  if (dbActive) {
    try {
      const pickRows = await db.$queryRaw<
        Array<{
          pickId: string;
          matchup: string;
          result: string;
          confidence: number | null;
          clvVerdict: string | null;
          clvValue: number | null;
        }>
      >`
        SELECT p.id AS "pickId",
               CONCAT(g."awayTeamName", ' @ ', g."homeTeamName") AS matchup,
               p.result::text AS result,
               p.confidence,
               p."clvVerdict",
               p."clvValue"
        FROM picks p
        JOIN pick_settlement_events e ON e."pickId" = p.id
        JOIN games g ON g.id = p."gameId"
        JOIN sports s ON s.id = g."sportId"
        WHERE UPPER(s.key) LIKE ${`%${sport}%`}
          AND p.result::text IN ('WIN', 'LOSS', 'PUSH')
        ORDER BY p."settledAt" DESC NULLS LAST
        LIMIT 250
      `;

      for (const row of pickRows) {
        plays.push({
          pickId: row.pickId,
          matchup: row.matchup,
          result: normalizePickResult(row.result),
          confidence: row.confidence,
          modelProb: null,
          clvVerdict: normalizeClvVerdict(row.clvVerdict, row.clvValue),
          clvValue: row.clvValue,
        });
      }

      const signalRows = await db.$queryRaw<
        Array<{
          matchup: string;
          category: string;
          signalKey: string;
          signalValue: unknown;
        }>
      >`
        SELECT CONCAT(g."awayTeamName", ' @ ', g."homeTeamName") AS matchup,
               gs."sourceCategory"::text AS category,
               gs."signalKey",
               gs."signalValue"
        FROM game_signals gs
        JOIN games g ON g.id = gs."gameId"
        JOIN sports s ON s.id = g."sportId"
        WHERE UPPER(s.key) LIKE ${`%${sport}%`}
          AND gs."sourceCategory"::text IN ('INJURY', 'WEATHER', 'VENUE')
        ORDER BY gs."fetchedAt" DESC
        LIMIT 100
      `;

      for (const sig of signalRows) {
        const valText = sanitizeDigestText(JSON.stringify(sig.signalValue));
        const line = `${sig.matchup} ${sig.signalKey}: ${valText}`.slice(0, 180);
        if (sig.category === "INJURY") {
          injuryLessons.add(line);
        } else {
          weatherAnomalies.add(line);
        }
      }
    } catch {
      // Fall through cleanly to artifact consolidation if DB query fails in offline/local env
    }
  }

  // 2. Load verified post-window settlement JSON artifacts
  const artifactPaths = options.artifactPaths
    ? [...options.artifactPaths]
    : discoverSettlementArtifacts(root, week ?? undefined, slateWindowKey);

  for (const filePath of artifactPaths) {
    if (!existsSync(filePath)) continue;
    parseSettlementArtifact(filePath, plays, injuryLessons, weatherAnomalies);
    artifactsConsumed.push(path.relative(root, filePath));
  }

  // 3. Classify outcomes with 16-class pick-autopsy and compute Brier / ECE / misses
  let wins = 0;
  let losses = 0;
  let pushes = 0;
  const autopsyClassCounts: Record<string, number> = {};
  const calibrationSamples: CalibrationSample[] = [];
  const calibrationMisses: CalibrationMissItem[] = [];
  let clvSum = 0;
  let clvCount = 0;

  for (const play of plays) {
    if (play.result === "WIN") wins += 1;
    else if (play.result === "LOSS") losses += 1;
    else if (play.result === "PUSH") pushes += 1;

    const autopsyInput: AutopsyInput = {
      result: play.result,
      clvVerdict: play.clvVerdict,
      clvValue: play.clvValue,
      confidence: play.confidence,
    };
    const autopsy = classifyAutopsy(autopsyInput);
    autopsyClassCounts[autopsy.cls] = (autopsyClassCounts[autopsy.cls] ?? 0) + 1;

    if (typeof play.clvValue === "number" && Number.isFinite(play.clvValue)) {
      clvSum += play.clvValue;
      clvCount += 1;
    }

    if (play.result === "WIN" || play.result === "LOSS") {
      const p =
        play.modelProb !== null && Number.isFinite(play.modelProb)
          ? Math.max(0, Math.min(1, play.modelProb))
          : play.confidence !== null && Number.isFinite(play.confidence)
            ? Math.max(0, Math.min(1, play.confidence / 100))
            : null;
      if (p !== null) {
        const y: 0 | 1 = play.result === "WIN" ? 1 : 0;
        calibrationSamples.push({ p, y });
        const absError = Math.abs(p - y);
        if (absError >= 0.3) {
          calibrationMisses.push({
            pickId: play.pickId,
            matchup: play.matchup,
            p: Math.round(p * 10000) / 10000,
            y,
            absError: Math.round(absError * 10000) / 10000,
            autopsyClass: autopsy.cls,
          });
        }
      }
    }
  }

  const settledCount = wins + losses + pushes;
  const brierScore =
    calibrationSamples.length > 0 ? brierDecomposition(calibrationSamples, 10).brier : null;
  const eceScore =
    calibrationSamples.length > 0 ? expectedCalibrationError(calibrationSamples, 10) : null;
  const clvMean = clvCount > 0 ? Math.round((clvSum / clvCount) * 10000) / 10000 : null;

  const injuryArr = Array.from(injuryLessons).slice(0, 12);
  const weatherArr = Array.from(weatherAnomalies).slice(0, 12);

  // 4. Build compact cache-friendly episodic digest (<= 1,500 chars, pure ASCII, zero raw 64-hex)
  const topAutopsyClasses = Object.entries(autopsyClassCounts)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 4)
    .map(([cls, cnt]) => `${cls}=${cnt}`)
    .join(", ");

  const digestLines = [
    `GSE Episodic Digest | ${sport} ${season}${week !== null ? ` W${week}` : ""} | ${slateWindowKey}`,
    `Record: ${wins}-${losses}-${pushes} (${settledCount} settled) | Brier=${brierScore ?? "n/a"} | ECE=${eceScore ?? "n/a"} | CLV_mean=${clvMean ?? "n/a"}`,
    `Autopsy: ${topAutopsyClasses || "none"}`,
    `Calibration Misses (>=0.30): ${calibrationMisses.length}`,
    ...(injuryArr.length > 0 ? [`Lessons: ${injuryArr.slice(0, 3).join(" | ")}`] : []),
    ...(weatherArr.length > 0 ? [`Venue/Weather: ${weatherArr.slice(0, 2).join(" | ")}`] : []),
  ];
  let compactDigestText = sanitizeDigestText(digestLines.join("\n"));
  if (compactDigestText.length > MAX_DIGEST_CHARS) {
    compactDigestText = `${compactDigestText.slice(0, MAX_DIGEST_CHARS - 3)}...`;
  }

  const sourceHash = createHash("sha256")
    .update(
      JSON.stringify({
        sport,
        season,
        week,
        slateWindowKey,
        settledCount,
        wins,
        losses,
        pushes,
        artifactsConsumed,
        compactDigestText,
      }),
      "utf8",
    )
    .digest("hex");

  // 5. Post-consolidation sealed baseline SHA-256 verification
  const sealedShaAfter = assertSealedBaselineUnchanged(sealedPath, sealedShaBefore);

  // 6. Upsert SlateEpisodicSummary when DB is active and not dryRun
  let persistedToDb = false;
  if (dbActive && !options.dryRun) {
    await db.slateEpisodicSummary.upsert({
      where: {
        sport_season_slateWindowKey: {
          sport,
          season,
          slateWindowKey,
        },
      },
      create: {
        sport,
        season,
        week,
        slateWindowKey,
        sealedBaselineSha256: sealedShaAfter,
        settledCount,
        wins,
        losses,
        pushes,
        brierScore,
        eceScore,
        clvMean,
        calibrationMissesJson: calibrationMisses as unknown as object,
        injuryReallocationLessonsJson: injuryArr as unknown as object,
        venueWeatherAnomaliesJson: weatherArr as unknown as object,
        autopsyClassCountsJson: autopsyClassCounts as unknown as object,
        compactDigestText,
        sourceHash,
        consolidatedAt: now,
      },
      update: {
        week,
        sealedBaselineSha256: sealedShaAfter,
        settledCount,
        wins,
        losses,
        pushes,
        brierScore,
        eceScore,
        clvMean,
        calibrationMissesJson: calibrationMisses as unknown as object,
        injuryReallocationLessonsJson: injuryArr as unknown as object,
        venueWeatherAnomaliesJson: weatherArr as unknown as object,
        autopsyClassCountsJson: autopsyClassCounts as unknown as object,
        compactDigestText,
        sourceHash,
        consolidatedAt: now,
      },
    });
    persistedToDb = true;
  }

  return {
    ok: true,
    skipped: false,
    skipReason: null,
    sport,
    season,
    week,
    slateWindowKey,
    sealedBaselineSha256: sealedShaAfter,
    sealedBaselineUnchanged: sealedShaBefore === sealedShaAfter,
    settledCount,
    wins,
    losses,
    pushes,
    brierScore,
    eceScore,
    clvMean,
    calibrationMisses,
    injuryReallocationLessons: injuryArr,
    venueWeatherAnomalies: weatherArr,
    autopsyClassCounts,
    compactDigestText,
    sourceHash,
    persistedToDb,
    artifactsConsumed,
  };
}
