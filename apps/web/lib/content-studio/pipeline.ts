import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import {
  scoreWriteupAndSocialCandidate,
  type WriteupGroundingContext,
  type WriteupJudgeFn,
  type WriteupJudgeResult,
} from "@/lib/scorers/writeup-judge-scorer";
import { scanForBannedPhrases } from "@/lib/trust-claims";
import { scanCommercialCopy } from "@/lib/revenue/banned-copy";
import { scanStudioContent } from "@/lib/studio/build-assets";
import {
  sanitizePlainFootballText,
  type CoachGameWriteup,
} from "@/lib/writeups/coach-writeup-engine";
import type { MatchupHubGame, MatchupHubSnapshot } from "@/lib/matchups/matchup-hubs-types";

export interface ContentStudioMetricTile {
  readonly label: string;
  readonly value: string;
  readonly tone: "neutral" | "ember" | "mint";
}

export interface DarkModeEditorialVisualSpec {
  readonly canvasBg: "#08090C";
  readonly panelBg: "#12141A";
  readonly elevatedBg: "#191C23";
  readonly hairlineBorder: "#23262E";
  readonly textPrimary: "#EDE8E0";
  readonly textSecondary: "#C4BFB6";
  readonly accentEmber: "#FF4D2E";
  readonly verifyMint: "#5FD9A3";
  readonly fontDisplay: "Syne";
  readonly fontBody: "Geist";
  readonly tabularNums: true;
  readonly layoutDensity: "terminal_editorial_compact";
  readonly allowGoldCasinoAccents: false;
  readonly tiles: readonly ContentStudioMetricTile[];
}

export interface ContentStudioGameCardInput {
  readonly id: string;
  readonly gameId: string;
  readonly matchup: string;
  readonly awayTeam: string;
  readonly homeTeam: string;
  readonly kickoffUtc: string;
  readonly headlineHint?: string;
  readonly thesisFacts: readonly string[];
  readonly sideLabel: string;
  readonly totalLabel: string;
  readonly projectedScore: string;
  readonly convictionScore: number;
  readonly expectedNumbers: Readonly<Record<string, number>>;
  readonly activePlayers: readonly string[];
  readonly excludedPlayers: readonly string[];
  readonly metricTiles: readonly ContentStudioMetricTile[];
  readonly sealedBaselineSha256?: string;
  readonly sourceReceiptSha256?: string;
  readonly overrideHeadline?: string;
  readonly overrideThesis?: string;
  readonly overrideSocialDraft?: string;
}

export interface ContentStudioNarrative {
  readonly headline: string;
  readonly thesis: string;
  readonly keyNumbers: readonly string[];
  readonly socialDraft: string;
  readonly convictionScore: number;
  readonly plainEnglishOnly: true;
  readonly doubleDashFree: boolean;
  readonly hexHashFree: boolean;
}

export interface ContentStudioBackendTelemetry {
  readonly sealedBaselineSha256: string;
  readonly sourceReceiptSha256: string;
  readonly inputDigestSha256: string;
}

export interface ContentStudioGateReport {
  readonly ok: boolean;
  readonly violations: readonly string[];
  readonly hallucinations: readonly string[];
  readonly bannedPhraseHits: readonly string[];
  readonly studioFlags: readonly string[];
  readonly commercialFlags: readonly string[];
  readonly writeupJudge: WriteupJudgeResult;
  readonly socialJudge: WriteupJudgeResult;
}

export interface ContentStudioPipelineOutput {
  readonly id: string;
  readonly gameId: string;
  readonly matchup: string;
  readonly draftOnly: true;
  readonly autoPostEnabled: false;
  readonly stageStatus: "STAGED_VERIFIED" | "BLOCKED_BY_SCORER";
  readonly narrative: ContentStudioNarrative;
  readonly visualSpec: DarkModeEditorialVisualSpec;
  readonly backendTelemetry: ContentStudioBackendTelemetry;
  readonly gateReport: ContentStudioGateReport;
}

export interface RunContentStudioOptions {
  readonly env?: Record<string, string | undefined>;
  readonly judgeFn?: WriteupJudgeFn;
}

const GSE_FIELD_DARK_TOKENS = {
  canvasBg: "#08090C",
  panelBg: "#12141A",
  elevatedBg: "#191C23",
  hairlineBorder: "#23262E",
  textPrimary: "#EDE8E0",
  textSecondary: "#C4BFB6",
  accentEmber: "#FF4D2E",
  verifyMint: "#5FD9A3",
  fontDisplay: "Syne",
  fontBody: "Geist",
  tabularNums: true,
  layoutDensity: "terminal_editorial_compact",
  allowGoldCasinoAccents: false,
} as const;

function sha256Hex(raw: string): string {
  return createHash("sha256").update(raw, "utf8").digest("hex");
}

function cleanSourceCopy(raw: string): string {
  if (!raw) return "";
  return sanitizePlainFootballText(raw)
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[\u2014\u2013]/g, ", ")
    .replace(/--+/g, ", ")
    .replace(/\b[a-f0-9]{64}\b/gi, "")
    .replace(/(\d+(?:\.\d+)?)\s*%/g, "$1 percent")
    .replace(/[^\x20-\x7E]/g, " ")
    .replace(/\s{2,}/g, " ")
    .trim();
}

function extractTrailingNumber(text: string): number | null {
  const m = text.match(/([+-]?\d+(?:\.\d+)?)/);
  if (!m?.[1]) return null;
  const n = Number(m[1]);
  return Number.isFinite(n) ? n : null;
}

function parseConvictionScore(raw: string | number | undefined, fallback = 58): number {
  if (typeof raw === "number" && Number.isFinite(raw)) {
    return Math.max(0, Math.min(100, Math.round(raw)));
  }
  if (typeof raw === "string") {
    const m = raw.match(/(\d{1,3})\s*\/\s*100/);
    if (m?.[1]) {
      const n = Number(m[1]);
      if (Number.isFinite(n)) return Math.max(0, Math.min(100, Math.round(n)));
    }
  }
  return fallback;
}

function clampTextLength(text: string, maxLen: number): string {
  if (text.length <= maxLen) return text;
  const sliced = text.slice(0, Math.max(0, maxLen - 3));
  const lastSpace = sliced.lastIndexOf(" ");
  const base = lastSpace > 40 ? sliced.slice(0, lastSpace) : sliced;
  return `${base.trimEnd()}...`;
}

export function buildFieldDarkModeVisualSpec(
  tiles: readonly ContentStudioMetricTile[],
): DarkModeEditorialVisualSpec {
  return {
    ...GSE_FIELD_DARK_TOKENS,
    tiles: tiles.map((tile) => ({
      label: cleanSourceCopy(tile.label),
      value: cleanSourceCopy(tile.value),
      tone: tile.tone,
    })),
  };
}

export function fromCoachGameWriteup(writeup: CoachGameWriteup): ContentStudioGameCardInput {
  const sideConv = parseConvictionScore(writeup.sideTotalCall.sideConfidence, 55);
  const totalConv = parseConvictionScore(writeup.sideTotalCall.totalConfidence, 55);
  const convictionScore = Math.max(sideConv, totalConv);

  const thesisFacts = [
    cleanSourceCopy(writeup.schemeMatchup.coverageShell),
    cleanSourceCopy(writeup.schemeMatchup.blitzRateVsPressureToSack),
    cleanSourceCopy(writeup.sideTotalCall.rationale),
  ].filter((line) => line.length > 0);

  const activePlayers = Array.from(
    new Set([
      ...writeup.topProps.map((p) => cleanSourceCopy(p.playerName)),
      ...writeup.dfsStacks.cashCore.map((p) => cleanSourceCopy(p.player)),
    ].filter((n) => n.length > 0)),
  );

  const sideLabel = cleanSourceCopy(
    `${writeup.sideTotalCall.sideSelection} (${writeup.sideTotalCall.sideDecision})`,
  );
  const totalLabel = cleanSourceCopy(
    `${writeup.sideTotalCall.totalSelection} (${writeup.sideTotalCall.totalDecision})`,
  );
  const paceValue = `${writeup.paceOfPlay.neutralSecPerSnap.toFixed(1)} sec/snap`;
  const projectedScore = cleanSourceCopy(writeup.paceOfPlay.notes.slice(0, 96)) || "See market anchor";

  const metricTiles: ContentStudioMetricTile[] = [
    {
      label: "Neutral Pace",
      value: paceValue,
      tone: "neutral",
    },
    {
      label: "Side Read",
      value: cleanSourceCopy(`${writeup.sideTotalCall.sideSelection} ${writeup.sideTotalCall.sideConfidence}`),
      tone: writeup.sideTotalCall.sideDecision === "PLAY" ? "ember" : "neutral",
    },
    {
      label: "Total Read",
      value: cleanSourceCopy(`${writeup.sideTotalCall.totalSelection} ${writeup.sideTotalCall.totalConfidence}`),
      tone: writeup.sideTotalCall.totalDecision === "PLAY" ? "mint" : "neutral",
    },
  ];

  const expectedNumbers: Record<string, number> = {
    neutral_pace: writeup.paceOfPlay.neutralSecPerSnap,
    conviction: convictionScore,
  };
  const sideNum = extractTrailingNumber(writeup.sideTotalCall.sideSelection);
  if (sideNum !== null) expectedNumbers["side_read"] = sideNum;
  const totalNum = extractTrailingNumber(writeup.sideTotalCall.totalSelection);
  if (totalNum !== null) expectedNumbers["total_read"] = totalNum;

  return {
    id: cleanSourceCopy(writeup.id),
    gameId: cleanSourceCopy(writeup.gameId),
    matchup: cleanSourceCopy(writeup.matchup),
    awayTeam: cleanSourceCopy(writeup.awayTeam),
    homeTeam: cleanSourceCopy(writeup.homeTeam),
    kickoffUtc: cleanSourceCopy(writeup.kickoff),
    headlineHint: `${cleanSourceCopy(writeup.awayTeam)} at ${cleanSourceCopy(writeup.homeTeam)}: Trench & Pace Breakdown`,
    thesisFacts,
    sideLabel,
    totalLabel,
    projectedScore,
    convictionScore,
    expectedNumbers,
    activePlayers,
    excludedPlayers: [],
    metricTiles,
    sealedBaselineSha256: sha256Hex(`${writeup.id}:${writeup.gameId}:${writeup.kickoff}`),
    sourceReceiptSha256: sha256Hex(JSON.stringify({
      id: writeup.id,
      side: writeup.sideTotalCall.sideSelection,
      total: writeup.sideTotalCall.totalSelection,
    })),
  };
}

export function fromMatchupHubItem(game: MatchupHubGame): ContentStudioGameCardInput {
  const awayOverview = cleanSourceCopy(game.editorial.awayOverview.summary);
  const homeOverview = cleanSourceCopy(game.editorial.homeOverview.summary);
  const preview = cleanSourceCopy(game.editorial.matchupPreview);
  const edgeParagraphs = game.editorial.featuredEdge.paragraphs.map(cleanSourceCopy).filter(Boolean);

  const thesisFacts = [preview, ...edgeParagraphs.slice(0, 2), awayOverview, homeOverview].filter(
    (line) => line.length > 0,
  );

  const activePlayers = Array.from(
    new Set([cleanSourceCopy(game.awayQb1), cleanSourceCopy(game.homeQb1)].filter(Boolean)),
  );

  const spreadTileValue = cleanSourceCopy(
    `${game.homeTeam} ${game.bestOdds.spread.homeLine} (${game.bestOdds.spread.homeOdds})`,
  );
  const totalTileValue = cleanSourceCopy(
    `Total ${game.bestOdds.total.line} (Open ${game.bestOdds.total.openLine})`,
  );
  const projectedScore = cleanSourceCopy(game.editorial.featuredEdge.projectedScore || "");

  const metricTiles: ContentStudioMetricTile[] = [
    {
      label: "Market Spread",
      value: spreadTileValue,
      tone: "ember",
    },
    {
      label: "Market Total",
      value: totalTileValue,
      tone: "neutral",
    },
    {
      label: "Model Projection",
      value: projectedScore || cleanSourceCopy(game.editorial.featuredEdge.label),
      tone: "mint",
    },
  ];

  const convictionScore = 60;
  const expectedNumbers: Record<string, number> = {
    conviction: convictionScore,
  };
  if (Number.isFinite(game.bestOdds.spread.homeLineNum)) {
    expectedNumbers["market_spread"] = game.bestOdds.spread.homeLineNum;
  }
  if (Number.isFinite(game.bestOdds.total.lineNum)) {
    expectedNumbers["market_total"] = game.bestOdds.total.lineNum;
  }

  return {
    id: cleanSourceCopy(game.gameId),
    gameId: cleanSourceCopy(game.gameId),
    matchup: cleanSourceCopy(game.matchup),
    awayTeam: cleanSourceCopy(game.awayName),
    homeTeam: cleanSourceCopy(game.homeName),
    kickoffUtc: cleanSourceCopy(game.kickoffUtc),
    headlineHint: `${cleanSourceCopy(game.awayName)} at ${cleanSourceCopy(game.homeName)}: Matchup Hub Read`,
    thesisFacts,
    sideLabel: spreadTileValue,
    totalLabel: totalTileValue,
    projectedScore,
    convictionScore,
    expectedNumbers,
    activePlayers,
    excludedPlayers: [],
    metricTiles,
    sealedBaselineSha256: game.starterFingerprintSha256,
    sourceReceiptSha256: sha256Hex(`${game.gameId}:${game.starterFingerprintSha256}`),
  };
}

export function loadMatchupHubSnapshot(snapshotPath?: string): MatchupHubSnapshot {
  const candidates = snapshotPath
    ? [path.resolve(snapshotPath)]
    : [
        path.resolve(process.cwd(), "lib", "matchups", "matchup-hubs-snapshot.json"),
        path.resolve(process.cwd(), "apps", "web", "lib", "matchups", "matchup-hubs-snapshot.json"),
      ];
  for (const candidate of candidates) {
    if (fs.existsSync(candidate)) { // nosemgrep
      return JSON.parse(fs.readFileSync(candidate, "utf-8")) as MatchupHubSnapshot; // nosemgrep
    }
  }
  throw new Error("Could not locate matchup-hubs-snapshot.json");
}

function buildKeyNumbers(input: ContentStudioGameCardInput): string[] {
  const numbers: string[] = [];
  for (const tile of input.metricTiles) {
    numbers.push(`${cleanSourceCopy(tile.label)}: ${cleanSourceCopy(tile.value)}`);
  }
  numbers.push(`Conviction: ${Math.round(input.convictionScore)}/100`);
  return numbers;
}

export async function runBrandLockedContentStudio(
  input: ContentStudioGameCardInput,
  options: RunContentStudioOptions = {},
): Promise<ContentStudioPipelineOutput> {
  const convictionScore = Math.max(0, Math.min(100, Math.round(input.convictionScore)));
  const defaultHeadline = cleanSourceCopy(
    input.headlineHint ?? `${input.awayTeam} at ${input.homeTeam}: Matchup & Market Read`,
  );
  const leadFacts = input.thesisFacts.slice(0, 2).map(cleanSourceCopy).filter(Boolean);
  const defaultThesis =
    leadFacts.length > 0
      ? leadFacts.join(" ")
      : `${input.matchup} market profile centers on ${cleanSourceCopy(input.sideLabel)} and ${cleanSourceCopy(input.totalLabel)}.`;
  const keyNumbers = buildKeyNumbers(input);

  const summarySnippet = clampTextLength(
    leadFacts[0] ?? `${input.matchup} opens at ${cleanSourceCopy(input.sideLabel)}.`,
    155,
  );
  const defaultSocialDraft = cleanSourceCopy(
    `${input.matchup}: ${summarySnippet} Conviction ${convictionScore}/100. Full tape breakdown on Galaxy Sports Edge.`,
  );

  const headline = input.overrideHeadline !== undefined ? input.overrideHeadline : defaultHeadline;
  const thesis = input.overrideThesis !== undefined ? input.overrideThesis : defaultThesis;
  const socialDraft =
    input.overrideSocialDraft !== undefined ? input.overrideSocialDraft : defaultSocialDraft;

  const visualSpec = buildFieldDarkModeVisualSpec(input.metricTiles);

  const grounding: WriteupGroundingContext = {
    expectedNumbers: input.expectedNumbers,
    activePlayers: input.activePlayers,
    excludedPlayers: input.excludedPlayers,
    allowConvictionNumbers: true,
  };

  const [writeupJudge, socialJudge] = await Promise.all([
    scoreWriteupAndSocialCandidate(
      {
        id: `${input.id}:writeup`,
        matchup: input.matchup,
        title: headline,
        body: `${headline}\n\n${thesis}`,
        surface: "writeup",
      },
      grounding,
      options,
    ),
    scoreWriteupAndSocialCandidate(
      {
        id: `${input.id}:social`,
        matchup: input.matchup,
        body: socialDraft,
        surface: "social",
      },
      grounding,
      options,
    ),
  ]);

  const visualTileCopy = visualSpec.tiles.map((t) => `${t.label}: ${t.value}`).join(" | ");
  const combinedPublicCopy = [headline, thesis, socialDraft, ...keyNumbers, visualTileCopy].join(
    "\n",
  );

  const doubleDashFree =
    !/--/.test(combinedPublicCopy) && !/[\u2014\u2013]/.test(combinedPublicCopy);
  const hexHashFree = !/\b[a-f0-9]{64}\b/i.test(
    `${combinedPublicCopy}\n${JSON.stringify(visualSpec)}`,
  );
  const pureAscii = !/[^\x00-\x7F]/.test(combinedPublicCopy);

  const bannedPhraseHits = scanForBannedPhrases(combinedPublicCopy).map(
    (h) => `${h.claimId}:${h.phrase}`,
  );
  const commercialScan = scanCommercialCopy(combinedPublicCopy);
  const commercialFlags = [
    ...commercialScan.blockedTerms.map((t) => `commercial.blocked:${t}`),
    ...commercialScan.evidenceRequiredTerms.map((t) => `commercial.evidence:${t}`),
  ];

  const newsletterScan = scanStudioContent("NEWSLETTER_BLOCK", `${headline}\n\n${thesis}`);
  const socialScan = scanStudioContent("X_THREAD", socialDraft);
  const studioFlags = [
    ...newsletterScan.flags
      .filter((f) => f.severity === "block")
      .map((f) => `studio.newsletter:${f.id}`),
    ...socialScan.flags
      .filter((f) => f.severity === "block")
      .map((f) => `studio.social:${f.id}`),
  ];

  const structuralViolations: string[] = [];
  if (!doubleDashFree) structuralViolations.push("FORMAT_DOUBLE_OR_EM_DASH");
  if (!hexHashFree) structuralViolations.push("PRIVACY_RAW_64_HEX_HASH_IN_PUBLIC_COPY");
  if (!pureAscii) structuralViolations.push("FORMAT_NON_ASCII_CHARACTER");

  const allViolations = Array.from(
    new Set([
      ...writeupJudge.violations,
      ...socialJudge.violations,
      ...bannedPhraseHits,
      ...commercialFlags,
      ...studioFlags,
      ...structuralViolations,
    ]),
  );
  const allHallucinations = Array.from(
    new Set([...writeupJudge.hallucinations, ...socialJudge.hallucinations]),
  );

  const gateOk =
    writeupJudge.ok &&
    socialJudge.ok &&
    allViolations.length === 0 &&
    allHallucinations.length === 0;

  const backendTelemetry: ContentStudioBackendTelemetry = {
    sealedBaselineSha256:
      input.sealedBaselineSha256 ?? sha256Hex(`${input.id}:${input.gameId}:baseline`),
    sourceReceiptSha256:
      input.sourceReceiptSha256 ?? sha256Hex(`${input.id}:${input.kickoffUtc}:receipt`),
    inputDigestSha256: sha256Hex(
      JSON.stringify({
        id: input.id,
        gameId: input.gameId,
        matchup: input.matchup,
        convictionScore,
      }),
    ),
  };

  return {
    id: input.id,
    gameId: input.gameId,
    matchup: input.matchup,
    draftOnly: true,
    autoPostEnabled: false,
    stageStatus: gateOk ? "STAGED_VERIFIED" : "BLOCKED_BY_SCORER",
    narrative: {
      headline,
      thesis,
      keyNumbers,
      socialDraft,
      convictionScore,
      plainEnglishOnly: true,
      doubleDashFree,
      hexHashFree,
    },
    visualSpec,
    backendTelemetry,
    gateReport: {
      ok: gateOk,
      violations: allViolations,
      hallucinations: allHallucinations,
      bannedPhraseHits,
      studioFlags,
      commercialFlags,
      writeupJudge,
      socialJudge,
    },
  };
}
