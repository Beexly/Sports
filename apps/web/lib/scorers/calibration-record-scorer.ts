import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { db, isStubDbUrl, isStubMode } from "@sports/db";
import {
  brierDecomposition,
  expectedCalibrationError,
  type CalibrationSample,
} from "@sports/prediction-engine";
import { isNeonSleepWindow } from "@/lib/cron/neon-sleep-window";
import {
  PUBLIC_RECORD_LINE,
  PUBLIC_RECORD_NORMALIZED_BANNER,
  PUBLIC_RECORD_POLICY,
} from "@/lib/ledger/public-record";
import { CALIBRATION_TARGET } from "@/lib/ledger/verify-math";
import {
  verifiedLedger,
  type VerifiedLedger,
} from "@/lib/ledger/verified-ledger-view";

const RAW_HEX_64_RE = /\b[0-9a-f]{64}\b/i;

export interface SealedBaselineCheckResult {
  readonly ok: boolean;
  readonly path: string;
  readonly expectedSha256: string | null;
  readonly actualSha256: string | null;
  readonly error: string | null;
}

export interface CalibrationCsvMetrics {
  readonly present: boolean;
  readonly sampleSize: number;
  readonly exactBrier: number | null;
  readonly murphyBrier: number | null;
  readonly reliability: number | null;
  readonly resolution: number | null;
  readonly uncertainty: number | null;
  readonly ece: number | null;
  readonly drift: number | null;
}

export interface DbLedgerParityResult {
  readonly checked: boolean;
  readonly skippedReason: string | null;
  readonly settledCount: number | null;
  readonly wins: number | null;
  readonly losses: number | null;
  readonly pushes: number | null;
  readonly brierScore: number | null;
  readonly eceScore: number | null;
}

export interface CalibrationRecordScorerOptions {
  readonly verifyDb?: boolean;
  readonly cwd?: string;
  readonly ledgerOverride?: VerifiedLedger;
  readonly publicStringsOverride?: {
    readonly publicRecordLine?: string;
    readonly publicRecordPolicy?: string;
    readonly publicRecordNormalizedBanner?: string;
  };
  readonly sealedBaselinePath?: string;
  readonly settledCsvPath?: string;
  readonly confidenceTierLedgerPath?: string;
  readonly forceDuringNeonSleep?: boolean;
  readonly now?: Date;
}

export interface CalibrationRecordScorerResult {
  readonly ok: boolean;
  readonly scorer: "calibration_record_integrity";
  readonly violations: ReadonlyArray<string>;
  readonly warnings: ReadonlyArray<string>;
  readonly summary: {
    readonly officialWlp: string;
    readonly pipelineSettled: number;
    readonly clvBackedSettled: number;
    readonly gateTarget: number;
    readonly gateUnlocked: boolean;
    readonly csvMetrics: CalibrationCsvMetrics;
    readonly sealedBaselineVerified: boolean;
    readonly dbParity: DbLedgerParityResult;
  };
}

export function resolveRepoRoot(cwd: string = process.cwd()): string {
  if (existsSync(path.join(cwd, "apps/web")) && existsSync(path.join(cwd, "data/engine"))) {
    return cwd;
  }
  const upTwo = path.resolve(cwd, "../..");
  if (existsSync(path.join(upTwo, "apps/web")) && existsSync(path.join(upTwo, "data/engine"))) {
    return upTwo;
  }
  return cwd;
}

type JsonAstNode =
  | string
  | { readonly __raw: string }
  | ReadonlyArray<JsonAstNode>
  | { readonly [key: string]: JsonAstNode };

function parseJsonPreservingNumberLexemes(src: string): Record<string, JsonAstNode> {
  let i = 0;

  function skipWs(): void {
    while (i < src.length && /\s/.test(src[i]!)) {
      i += 1;
    }
  }

  function parseString(): string {
    const start = i;
    i += 1;
    while (i < src.length) {
      const ch = src[i]!;
      if (ch === "\\") {
        i += 2;
        continue;
      }
      if (ch === "\"") {
        i += 1;
        return JSON.parse(src.slice(start, i)) as string;
      }
      i += 1;
    }
    throw new Error("Unterminated JSON string");
  }

  function parseValue(): JsonAstNode {
    skipWs();
    const ch = src[i];
    if (ch === "{") {
      i += 1;
      const obj: Record<string, JsonAstNode> = {};
      skipWs();
      if (src[i] === "}") {
        i += 1;
        return obj;
      }
      while (true) {
        skipWs();
        const key = parseString();
        skipWs();
        if (src[i] !== ":") {
          throw new Error(`Expected ':' at offset ${i}`);
        }
        i += 1;
        obj[key] = parseValue();
        skipWs();
        if (src[i] === "}") {
          i += 1;
          return obj;
        }
        if (src[i] !== ",") {
          throw new Error(`Expected ',' at offset ${i}`);
        }
        i += 1;
      }
    }
    if (ch === "[") {
      i += 1;
      const arr: JsonAstNode[] = [];
      skipWs();
      if (src[i] === "]") {
        i += 1;
        return arr;
      }
      while (true) {
        arr.push(parseValue());
        skipWs();
        if (src[i] === "]") {
          i += 1;
          return arr;
        }
        if (src[i] !== ",") {
          throw new Error(`Expected ',' at offset ${i}`);
        }
        i += 1;
      }
    }
    if (ch === "\"") {
      return parseString();
    }
    if (src.startsWith("true", i)) {
      i += 4;
      return { __raw: "true" };
    }
    if (src.startsWith("false", i)) {
      i += 5;
      return { __raw: "false" };
    }
    if (src.startsWith("null", i)) {
      i += 4;
      return { __raw: "null" };
    }
    const start = i;
    while (i < src.length && /[-0-9eE.+]/.test(src[i]!)) {
      i += 1;
    }
    if (start === i) {
      throw new Error(`Unexpected token '${ch ?? "EOF"}' at offset ${i}`);
    }
    return { __raw: src.slice(start, i) };
  }

  const parsed = parseValue();
  if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed) || "__raw" in parsed) {
    throw new Error("Expected top-level JSON object");
  }
  return parsed as Record<string, JsonAstNode>;
}

function formatPythonCanonicalJson(node: JsonAstNode): string {
  if (typeof node === "string") {
    return JSON.stringify(node);
  }
  if (typeof node === "object" && node !== null && "__raw" in node && typeof node.__raw === "string") {
    return node.__raw;
  }
  if (Array.isArray(node)) {
    return `[${node.map(formatPythonCanonicalJson).join(", ")}]`;
  }
  const record = node as Record<string, JsonAstNode>;
  const keys = Object.keys(record).sort();
  return `{${keys.map((k) => `${JSON.stringify(k)}: ${formatPythonCanonicalJson(record[k]!)}`).join(", ")}}`;
}

export function verifySealedBaselineSha256(
  baselinePath: string,
): SealedBaselineCheckResult {
  if (!existsSync(baselinePath)) {
    return {
      ok: false,
      path: baselinePath,
      expectedSha256: null,
      actualSha256: null,
      error: `sealed_baseline_missing:${baselinePath}`,
    };
  }
  try {
    const rawText = readFileSync(baselinePath, "utf8"); // nosemgrep
    const parsed = JSON.parse(rawText) as { baseline_sha256?: unknown };
    const expected = typeof parsed.baseline_sha256 === "string" ? parsed.baseline_sha256 : null;
    if (!expected || !/^[0-9a-f]{64}$/i.test(expected)) {
      return {
        ok: false,
        path: baselinePath,
        expectedSha256: expected,
        actualSha256: null,
        error: "sealed_baseline_missing_sha256",
      };
    }
    const ast = parseJsonPreservingNumberLexemes(rawText);
    delete ast["baseline_sha256"];
    const canonicalBody = formatPythonCanonicalJson(ast);
    const actual = createHash("sha256").update(canonicalBody, "utf8").digest("hex");
    if (actual !== expected) {
      return {
        ok: false,
        path: baselinePath,
        expectedSha256: expected,
        actualSha256: actual,
        error: "sealed_baseline_sha256_mismatch",
      };
    }
    return {
      ok: true,
      path: baselinePath,
      expectedSha256: expected,
      actualSha256: actual,
      error: null,
    };
  } catch (err) {
    return {
      ok: false,
      path: baselinePath,
      expectedSha256: null,
      actualSha256: null,
      error: `sealed_baseline_parse_error:${err instanceof Error ? err.message : String(err)}`,
    };
  }
}

function loadCsvSamples(csvPath: string): CalibrationSample[] {
  const raw = readFileSync(csvPath, "utf8").trim(); // nosemgrep
  if (!raw) return [];
  const lines = raw.split(/\r?\n/);
  const header = lines[0]!.split(",").map((h) => h.trim());
  const iP = header.indexOf("p");
  const iY = header.indexOf("y");
  if (iP < 0 || iY < 0) {
    throw new Error(`CSV missing p/y columns: ${csvPath}`);
  }
  const samples: CalibrationSample[] = [];
  for (let idx = 1; idx < lines.length; idx += 1) {
    const line = lines[idx]?.trim();
    if (!line) continue;
    const cols = line.split(",");
    const p = Number(cols[iP]);
    const y = Number(cols[iY]);
    if (Number.isFinite(p) && (y === 0 || y === 1)) {
      samples.push({ p, y });
    }
  }
  return samples;
}

function computeExactBrierAndEce(samples: readonly CalibrationSample[], bins = 10): {
  exactBrier: number;
  exactEce: number;
} {
  const n = samples.length;
  if (n === 0) return { exactBrier: 0, exactEce: 0 };
  let brierSum = 0;
  const binCount = new Array<number>(bins).fill(0);
  const binForecastSum = new Array<number>(bins).fill(0);
  const binOutcomeSum = new Array<number>(bins).fill(0);
  for (const s of samples) {
    brierSum += (s.p - s.y) ** 2;
    const clamped = Math.max(0, Math.min(1, s.p));
    const bin = Math.min(bins - 1, Math.floor(clamped * bins));
    binCount[bin] = (binCount[bin] ?? 0) + 1;
    binForecastSum[bin] = (binForecastSum[bin] ?? 0) + s.p;
    binOutcomeSum[bin] = (binOutcomeSum[bin] ?? 0) + s.y;
  }
  let ece = 0;
  for (let b = 0; b < bins; b += 1) {
    const nk = binCount[b] ?? 0;
    if (nk === 0) continue;
    const fk = (binForecastSum[b] ?? 0) / nk;
    const ok = (binOutcomeSum[b] ?? 0) / nk;
    ece += (nk / n) * Math.abs(fk - ok);
  }
  return { exactBrier: brierSum / n, exactEce: ece };
}

export async function scoreCalibrationAndRecordIntegrity(
  options: CalibrationRecordScorerOptions = {},
): Promise<CalibrationRecordScorerResult> {
  const root = resolveRepoRoot(options.cwd);
  const ledger = options.ledgerOverride ?? verifiedLedger;
  const violations: string[] = [];
  const warnings: string[] = [];

  // 1. W-L-P arithmetic checks on both pipeline and official blocks
  const pWlp = ledger.pipeline.wlp;
  if (pWlp.wins + pWlp.losses + pWlp.pushes !== pWlp.settled) {
    violations.push(
      `pipeline_wlp_mismatch:${pWlp.wins}+${pWlp.losses}+${pWlp.pushes}!=${pWlp.settled}`,
    );
  }
  const oWlp = ledger.official.wlp;
  if (oWlp.wins + oWlp.losses + oWlp.pushes !== oWlp.settled) {
    violations.push(
      `official_wlp_mismatch:${oWlp.wins}+${oWlp.losses}+${oWlp.pushes}!=${oWlp.settled}`,
    );
  }

  // 2. Calibration gate and 200-bet milestone lock checks
  const gate = ledger.official.gate;
  if (gate.target !== CALIBRATION_TARGET) {
    violations.push(`calibration_target_mismatch:${gate.target}!=${CALIBRATION_TARGET}`);
  }
  if (gate.clvBackedSettled < 0) {
    violations.push(`negative_clv_backed_settled:${gate.clvBackedSettled}`);
  }
  if (gate.clvBackedSettled > pWlp.settled) {
    violations.push(
      `clv_backed_exceeds_pipeline_settled:${gate.clvBackedSettled}>${pWlp.settled}`,
    );
  }
  const officialCoverageCeiling = Math.max(
    oWlp.settled,
    ledger.official.units.coveredPicks ?? oWlp.settled,
  );
  if (gate.clvBackedSettled > officialCoverageCeiling) {
    violations.push(
      `clv_backed_exceeds_official_settled:${gate.clvBackedSettled}>${officialCoverageCeiling}`,
    );
  } else if (gate.clvBackedSettled > oWlp.settled) {
    warnings.push(
      `official_gate_clv_exceeds_official_wlp_settled:${gate.clvBackedSettled}>${oWlp.settled}_within_covered_picks_${officialCoverageCeiling}`,
    );
  }

  if (gate.clvBackedSettled < CALIBRATION_TARGET) {
    if (gate.unlocked !== false || gate.winRate !== null) {
      violations.push(
        `milestone_lock_violated:clvBackedSettled=${gate.clvBackedSettled},unlocked=${String(gate.unlocked)},winRate=${String(gate.winRate)}`,
      );
    }
  }

  // 3. Public record string checks (no % win rate while locked, zero raw 64-hex hashes)
  const recordLine = options.publicStringsOverride?.publicRecordLine ?? PUBLIC_RECORD_LINE;
  const recordPolicy = options.publicStringsOverride?.publicRecordPolicy ?? PUBLIC_RECORD_POLICY;
  const recordBanner =
    options.publicStringsOverride?.publicRecordNormalizedBanner ?? PUBLIC_RECORD_NORMALIZED_BANNER;

  if (gate.clvBackedSettled < CALIBRATION_TARGET && /\d+(?:\.\d+)?%/.test(recordLine)) {
    violations.push("public_record_line_leaks_win_rate_percent_while_locked");
  }
  for (const [label, strVal] of [
    ["PUBLIC_RECORD_LINE", recordLine],
    ["PUBLIC_RECORD_POLICY", recordPolicy],
    ["PUBLIC_RECORD_NORMALIZED_BANNER", recordBanner],
  ] as const) {
    if (RAW_HEX_64_RE.test(strVal)) {
      violations.push(`raw_hex64_exposed_in_${label}`);
    }
    if (strVal.includes("--") || /[\u2013\u2014]/.test(strVal)) {
      violations.push(`disallowed_dash_in_${label}`);
    }
  }

  // 4. Murphy Brier score & ECE decomposition over settled CSV
  const csvPath =
    options.settledCsvPath ??
    path.join(root, "apps/web/__tests__/calibration-audit/evidence/prod-settled-sample-full.csv");
  let csvMetrics: CalibrationCsvMetrics = {
    present: false,
    sampleSize: 0,
    exactBrier: null,
    murphyBrier: null,
    reliability: null,
    resolution: null,
    uncertainty: null,
    ece: null,
    drift: null,
  };

  if (existsSync(csvPath)) {
    const samples = loadCsvSamples(csvPath);
    if (samples.length === 0) {
      violations.push(`settled_csv_empty:${csvPath}`);
    } else {
      const murphy = brierDecomposition(samples, 10);
      const ecePkg = expectedCalibrationError(samples, 10);
      const { exactBrier, exactEce } = computeExactBrierAndEce(samples, 10);
      const roundedBrier = Math.round(exactBrier * 10000) / 10000;
      const roundedEce = Math.round(exactEce * 10000) / 10000;
      const brierDrift = Math.abs(murphy.brier - roundedBrier);
      const eceDrift = Math.abs(ecePkg - roundedEce);
      const drift = Math.max(brierDrift, eceDrift);
      if (drift >= 1e-6) {
        violations.push(`csv_brier_or_ece_drift_exceeds_tol:${drift.toExponential(3)}`);
      }
      csvMetrics = {
        present: true,
        sampleSize: samples.length,
        exactBrier,
        murphyBrier: murphy.brier,
        reliability: murphy.reliability,
        resolution: murphy.resolution,
        uncertainty: murphy.uncertainty,
        ece: ecePkg,
        drift,
      };
    }
  } else {
    warnings.push(`settled_csv_absent:${csvPath}`);
  }

  // 5. Optional confidence_tier_calibration_ledger.json consistency check
  const tierLedgerCandidates = [
    options.confidenceTierLedgerPath,
    path.join(root, "confidence_tier_calibration_ledger.json"),
    path.join(root, "data/calibration/confidence_tier_calibration_ledger.json"),
    path.join(root, "data/engine/confidence_tier_calibration_ledger.json"),
  ].filter((p): p is string => Boolean(p));
  for (const candidate of tierLedgerCandidates) {
    if (!existsSync(candidate)) continue;
    try {
      const tierJson = JSON.parse(readFileSync(candidate, "utf8")) as Record<string, unknown>; // nosemgrep
      const storedBrier =
        typeof tierJson["brier"] === "number"
          ? tierJson["brier"]
          : typeof tierJson["brier_score"] === "number"
            ? tierJson["brier_score"]
            : null;
      const storedEce =
        typeof tierJson["ece"] === "number"
          ? tierJson["ece"]
          : typeof tierJson["ece_score"] === "number"
            ? tierJson["ece_score"]
            : null;
      if (storedBrier !== null && csvMetrics.murphyBrier !== null) {
        if (Math.abs(storedBrier - csvMetrics.murphyBrier) >= 1e-6) {
          violations.push(
            `confidence_tier_ledger_brier_drift:${storedBrier}vs${csvMetrics.murphyBrier}`,
          );
        }
      }
      if (storedEce !== null && csvMetrics.ece !== null) {
        if (Math.abs(storedEce - csvMetrics.ece) >= 1e-6) {
          violations.push(`confidence_tier_ledger_ece_drift:${storedEce}vs${csvMetrics.ece}`);
        }
      }
    } catch (err) {
      violations.push(
        `confidence_tier_ledger_parse_error:${err instanceof Error ? err.message : String(err)}`,
      );
    }
    break;
  }

  // 6. Week 9 Tuesday 04:00 CT sealed baseline SHA-256 verification
  const sealedPath =
    options.sealedBaselinePath ??
    path.join(root, "data/engine/week9_tuesday_0400ct_sealed_baseline_2026.json");
  const sealedCheck = verifySealedBaselineSha256(sealedPath);
  if (!sealedCheck.ok) {
    violations.push(sealedCheck.error ?? "sealed_baseline_verification_failed");
  }

  // 7. Optional live Postgres DB parity check
  let dbParity: DbLedgerParityResult = {
    checked: false,
    skippedReason: "verify_db_false",
    settledCount: null,
    wins: null,
    losses: null,
    pushes: null,
    brierScore: null,
    eceScore: null,
  };

  if (options.verifyDb) {
    const now = options.now ?? new Date();
    const dbUrl = process.env["DATABASE_URL"];
    if (!options.forceDuringNeonSleep && isNeonSleepWindow(now)) {
      dbParity = {
        ...dbParity,
        skippedReason: "neon_sleep_window_0230_0630_ct",
      };
    } else if (isStubDbUrl(dbUrl) || isStubMode()) {
      dbParity = {
        ...dbParity,
        skippedReason: "database_url_unset_or_stub",
      };
    } else {
      try {
        const rows = await db.$queryRaw<
          Array<{
            result: string;
            event_result: string;
            confidence: number | null;
          }>
        >`
          SELECT p.result::text AS result,
                 e.result::text AS event_result,
                 p.confidence
          FROM picks p
          JOIN pick_settlement_events e ON e."pickId" = p.id
          WHERE p.result::text IN ('WIN', 'LOSS', 'PUSH')
        `;
        let wins = 0;
        let losses = 0;
        let pushes = 0;
        let mismatches = 0;
        const dbSamples: CalibrationSample[] = [];
        for (const r of rows) {
          if (r.result !== r.event_result) mismatches += 1;
          if (r.result === "WIN") wins += 1;
          else if (r.result === "LOSS") losses += 1;
          else if (r.result === "PUSH") pushes += 1;
          if (
            (r.result === "WIN" || r.result === "LOSS") &&
            typeof r.confidence === "number" &&
            Number.isFinite(r.confidence)
          ) {
            dbSamples.push({
              p: Math.max(0, Math.min(1, r.confidence / 100)),
              y: r.result === "WIN" ? 1 : 0,
            });
          }
        }
        const settledCount = wins + losses + pushes;
        if (mismatches > 0) {
          violations.push(`db_pick_event_result_mismatches:${mismatches}`);
        }
        const dbMurphy = dbSamples.length > 0 ? brierDecomposition(dbSamples, 10) : null;
        const dbEce = dbSamples.length > 0 ? expectedCalibrationError(dbSamples, 10) : null;
        if (dbMurphy !== null && dbSamples.length > 0) {
          const { exactBrier } = computeExactBrierAndEce(dbSamples, 10);
          const rounded = Math.round(exactBrier * 10000) / 10000;
          if (Math.abs(dbMurphy.brier - rounded) >= 1e-6) {
            violations.push(`db_brier_recompute_drift:${dbMurphy.brier}vs${rounded}`);
          }
        }
        dbParity = {
          checked: true,
          skippedReason: null,
          settledCount,
          wins,
          losses,
          pushes,
          brierScore: dbMurphy?.brier ?? null,
          eceScore: dbEce,
        };
      } catch (err) {
        violations.push(
          `db_parity_query_failed:${err instanceof Error ? err.message : String(err)}`,
        );
      }
    }
  }

  return {
    ok: violations.length === 0,
    scorer: "calibration_record_integrity",
    violations,
    warnings,
    summary: {
      officialWlp: `${oWlp.wins}-${oWlp.losses}-${oWlp.pushes}`,
      pipelineSettled: pWlp.settled,
      clvBackedSettled: gate.clvBackedSettled,
      gateTarget: gate.target,
      gateUnlocked: gate.unlocked,
      csvMetrics,
      sealedBaselineVerified: sealedCheck.ok,
      dbParity,
    },
  };
}
