/**
 * Interactive Apache ECharts option builders + Superset-style semantic metric registry
 * mirroring the 6 visual charts from the approved 1-page GSE Matchup Guide.
 * Pure TypeScript, zero banned math/medical jargon, strictly public paywall-safe telemetry.
 */

import {
  explainCompositeScore,
  getGlossaryById,
  type CompositeScoreExplanation,
} from "./plain-english-glossary.js";

export interface SemanticMetricDef {
  readonly id: string;
  readonly label: string;
  readonly unit: string;
  readonly nflAverage: number | string;
  readonly plainEnglishDefinition: string;
  readonly publicAllowed: true;
}

export const SEMANTIC_METRIC_GLOSSARY = {
  surprise_risk: {
    id: "surprise_risk",
    label: "Late-Game Surprise Risk",
    unit: "0-100 score",
    nflAverage: 50,
    plainEnglishDefinition: "0 = predictable script; 100 = wild swing risk from weather, turnovers, or injuries.",
    publicAllowed: true,
  },
  healthy_roster_value: {
    id: "healthy_roster_value",
    label: "Healthy Roster Value",
    unit: "% active cap",
    nflAverage: "84%",
    plainEnglishDefinition: "Share of expected healthy starter cap available on the field.",
    publicAllowed: true,
  },
  team_rating_0_100: {
    id: "team_rating_0_100",
    label: "Team Ratings vs. NFL Average",
    unit: "0-100 rating",
    nflAverage: 50,
    plainEnglishDefinition: "50 = NFL avg; 75+ = playoff level; 85+ = elite top-5 (Clock IQ = final 2 mins).",
    publicAllowed: true,
  },
  quarter_rhythm: {
    id: "quarter_rhythm",
    label: "Scoring Rhythm by Quarter",
    unit: "avg points",
    nflAverage: "11.5 per quarter",
    plainEnglishDefinition: "Combined Q1 through Q4 scoring rhythm showing which quarter peaks.",
    publicAllowed: true,
  },
  receiver_cushion: {
    id: "receiver_cushion",
    label: "Receiver Cushion",
    unit: "yards",
    nflAverage: 2.8,
    plainEnglishDefinition: "Average yards from nearest defender on catches (~2.8 is NFL avg).",
    publicAllowed: true,
  },
  turnover_luck_gap: {
    id: "turnover_luck_gap",
    label: "Turnover Luck Gap",
    unit: "passes",
    nflAverage: 0,
    plainEnglishDefinition: "Actual interceptions compared against almost-picked passes.",
    publicAllowed: true,
  },
} as const satisfies Record<string, SemanticMetricDef>;

export interface MatchupChartTelemetry {
  awayAbbr: string;
  homeAbbr: string;
  surpriseRisk: number;
  awayHealthyCapPct: number;
  homeHealthyCapPct: number;
  ratings: {
    away: { offense: number; defense: number; specialTeams: number; clockIq: number };
    home: { offense: number; defense: number; specialTeams: number; clockIq: number };
  };
  quarters: {
    awayScored: [number, number, number, number];
    homeScored: [number, number, number, number];
  };
  cushion: {
    awayPlayerLabel: string;
    awayYards: number;
    homePlayerLabel: string;
    homeYards: number;
  };
  turnoverLuck: {
    awayActualInts: number;
    awayAlmostPicked: number;
    homeActualInts: number;
    homeAlmostPicked: number;
  };
}

export type EChartsOptionPayload = Record<string, unknown>;

// Banned voided_nov_5_batch legacy strings - never cite
const JARGON_CHECK_RE =
  /\b(?:epa|cpoe|ryoe|yacoe|proe|dvoa|sinkhorn|cholesky|romano|smece|tau_hat|jev|62-23-1|31-11|14-6|16-5|72\.9%)\b|venn-?abers|10,000\s+worlds|log-?odds/i;
const CLINICAL_CHECK_RE =
  /\b(?:concussion|subconcussive|head impact|tbi|traumatic brain|cte|fda 21 cfr|sepsis|hospital|clinical)\b/i;

function sanitizeText(raw: string): string {
  const s = String(raw || "")
    .replace(/\u2014/g, "--")
    .replace(/\u2013/g, "-")
    .replace(/[^\x20-\x7E]/g, " ")
    .trim();
  if (JARGON_CHECK_RE.test(s) || CLINICAL_CHECK_RE.test(s)) {
    return "Public Matchup Metric";
  }
  return s;
}

function clamp(n: number, lo: number, hi: number): number {
  if (!Number.isFinite(n)) {
    return lo;
  }
  return Math.max(lo, Math.min(hi, n));
}

export function buildSurpriseGaugeOption(surpriseRisk: number): EChartsOptionPayload {
  const score = Math.round(clamp(surpriseRisk, 0, 100));
  const label = score >= 65 ? "HIGH SWING" : score >= 45 ? "BALANCED" : "STEADY SCRIPT";
  return {
    title: { text: SEMANTIC_METRIC_GLOSSARY.surprise_risk.label },
    series: [
      {
        type: "gauge",
        min: 0,
        max: 100,
        startAngle: 180,
        endAngle: 0,
        data: [{ value: score, name: label }],
      },
    ],
  };
}

export function buildHealthyPayrollDonutOption(
  awayAbbr: string,
  awayHealthyCapPct: number,
  homeAbbr: string,
  homeHealthyCapPct: number,
): EChartsOptionPayload {
  const aw = clamp(Math.round(awayHealthyCapPct), 0, 100);
  const hm = clamp(Math.round(homeHealthyCapPct), 0, 100);
  return {
    title: { text: SEMANTIC_METRIC_GLOSSARY.healthy_roster_value.label },
    series: [
      {
        name: `${sanitizeText(awayAbbr)} Active`,
        type: "pie",
        radius: ["55%", "75%"],
        center: ["30%", "54%"],
        data: [
          { value: aw, name: `${sanitizeText(awayAbbr)} Active` },
          { value: 100 - aw, name: "Out" },
        ],
      },
      {
        name: `${sanitizeText(homeAbbr)} Active`,
        type: "pie",
        radius: ["55%", "75%"],
        center: ["70%", "54%"],
        data: [
          { value: hm, name: `${sanitizeText(homeAbbr)} Active` },
          { value: 100 - hm, name: "Out" },
        ],
      },
    ],
  };
}

export function buildTeamRatingsMirrorOption(t: MatchupChartTelemetry): EChartsOptionPayload {
  const aw = sanitizeText(t.awayAbbr);
  const hm = sanitizeText(t.homeAbbr);
  return {
    title: { text: SEMANTIC_METRIC_GLOSSARY.team_rating_0_100.label },
    yAxis: {
      type: "category",
      data: ["Offense", "Defense", "Special Teams", "2-Min Clock IQ"],
    },
    xAxis: { type: "value", min: 0, max: 100 },
    series: [
      {
        name: aw,
        type: "bar",
        data: [
          clamp(t.ratings.away.offense, 0, 100),
          clamp(t.ratings.away.defense, 0, 100),
          clamp(t.ratings.away.specialTeams, 0, 100),
          clamp(t.ratings.away.clockIq, 0, 100),
        ],
        markLine: { data: [{ xAxis: 50, name: "50 (NFL Avg)" }] },
      },
      {
        name: hm,
        type: "bar",
        data: [
          clamp(t.ratings.home.offense, 0, 100),
          clamp(t.ratings.home.defense, 0, 100),
          clamp(t.ratings.home.specialTeams, 0, 100),
          clamp(t.ratings.home.clockIq, 0, 100),
        ],
      },
    ],
  };
}

export function buildQuarterScoringStackOption(t: MatchupChartTelemetry): EChartsOptionPayload {
  return {
    title: { text: SEMANTIC_METRIC_GLOSSARY.quarter_rhythm.label },
    xAxis: { type: "category", data: ["Q1", "Q2", "Q3", "Q4"] },
    yAxis: { type: "value" },
    series: [
      {
        name: sanitizeText(t.awayAbbr),
        type: "bar",
        stack: "pts",
        data: t.quarters.awayScored.map((v) => clamp(v, 0, 60)),
      },
      {
        name: sanitizeText(t.homeAbbr),
        type: "bar",
        stack: "pts",
        data: t.quarters.homeScored.map((v) => clamp(v, 0, 60)),
      },
    ],
  };
}

export function buildReceiverCushionOption(t: MatchupChartTelemetry): EChartsOptionPayload {
  return {
    title: { text: SEMANTIC_METRIC_GLOSSARY.receiver_cushion.label },
    xAxis: { type: "value", min: 0, max: 4 },
    yAxis: {
      type: "category",
      data: [sanitizeText(t.cushion.awayPlayerLabel), sanitizeText(t.cushion.homePlayerLabel)],
    },
    series: [
      {
        type: "scatter",
        symbolSize: 12,
        data: [
          [clamp(t.cushion.awayYards, 0, 4), 0],
          [clamp(t.cushion.homeYards, 0, 4), 1],
        ],
        markLine: { data: [{ xAxis: 2.8, name: "2.8 NFL Avg" }] },
      },
    ],
  };
}

export function buildTurnoverLuckOption(t: MatchupChartTelemetry): EChartsOptionPayload {
  return {
    title: { text: SEMANTIC_METRIC_GLOSSARY.turnover_luck_gap.label },
    yAxis: {
      type: "category",
      data: [sanitizeText(t.awayAbbr), sanitizeText(t.homeAbbr)],
    },
    xAxis: { type: "value", min: 0 },
    series: [
      {
        name: "Actual INTs",
        type: "scatter",
        data: [
          [clamp(t.turnoverLuck.awayActualInts, 0, 50), 0],
          [clamp(t.turnoverLuck.homeActualInts, 0, 50), 1],
        ],
      },
      {
        name: "Almost-Picked Passes",
        type: "scatter",
        data: [
          [clamp(t.turnoverLuck.awayAlmostPicked, 0, 50), 0],
          [clamp(t.turnoverLuck.homeAlmostPicked, 0, 50), 1],
        ],
      },
    ],
  };
}

export function buildAllMatchupChartOptions(t: MatchupChartTelemetry): Record<string, EChartsOptionPayload> {
  return {
    surpriseGauge: buildSurpriseGaugeOption(t.surpriseRisk),
    healthyPayroll: buildHealthyPayrollDonutOption(
      t.awayAbbr,
      t.awayHealthyCapPct,
      t.homeAbbr,
      t.homeHealthyCapPct,
    ),
    teamRatings: buildTeamRatingsMirrorOption(t),
    quarterRhythm: buildQuarterScoringStackOption(t),
    receiverCushion: buildReceiverCushionOption(t),
    turnoverLuck: buildTurnoverLuckOption(t),
  };
}

export function buildTeamCompositeScoreExplainers(
  t: MatchupChartTelemetry,
): {
  awayOffense: CompositeScoreExplanation;
  homeDefense: CompositeScoreExplanation;
  surpriseRiskNote: string;
} {
  const aw = sanitizeText(t.awayAbbr);
  const hm = sanitizeText(t.homeAbbr);
  const awCushion = clamp(t.cushion.awayYards, 0, 15);
  const awCap = clamp(t.awayHealthyCapPct, 0, 100);
  const awClock = Math.round(clamp(t.ratings.away.clockIq, 0, 100));
  const hmCap = clamp(t.homeHealthyCapPct, 0, 100);
  const hmAlmost = Math.round(clamp(t.turnoverLuck.homeAlmostPicked, 0, 60));
  const hmClock = Math.round(clamp(t.ratings.home.clockIq, 0, 100));

  return {
    awayOffense: explainCompositeScore(
      clamp(t.ratings.away.offense, 0, 100),
      `${aw} Offense`,
      [
        `${awCushion.toFixed(1)} yds receiver cushion`,
        `${awCap.toFixed(0)}% healthy starter cap on field`,
        `${awClock}/100 final-2-min clock IQ`,
      ],
      hm,
    ),
    homeDefense: explainCompositeScore(
      clamp(t.ratings.home.defense, 0, 100),
      `${hm} Defense`,
      [
        `${hmCap.toFixed(0)}% healthy starter cap on field`,
        `${hmAlmost} almost-picked throws forced`,
        `${hmClock}/100 final-2-min clock IQ`,
      ],
      aw,
    ),
    surpriseRiskNote:
      getGlossaryById("surprise_risk")?.shortDefinition ??
      "Risk of wild late swings from weather or turnovers.",
  };
}
