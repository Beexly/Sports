import test from "node:test";
import assert from "node:assert/strict";
import {
  SEMANTIC_METRIC_GLOSSARY,
  buildAllMatchupChartOptions,
  buildTeamCompositeScoreExplainers,
  type MatchupChartTelemetry,
} from "./redline-echarts-specs.js";

test("redline-echarts-specs builds all 6 plain-English chart payloads cleanly", () => {
  const sample: MatchupChartTelemetry = {
    awayAbbr: "DAL",
    homeAbbr: "SEA",
    surpriseRisk: 40,
    awayHealthyCapPct: 82,
    homeHealthyCapPct: 88,
    ratings: {
      away: { offense: 90, defense: 44, specialTeams: 70, clockIq: 57 },
      home: { offense: 79, defense: 88, specialTeams: 94, clockIq: 52 },
    },
    quarters: {
      awayScored: [6.0, 7.6, 5.2, 6.2],
      homeScored: [6.0, 9.7, 5.1, 4.9],
    },
    cushion: {
      awayPlayerLabel: "Lamb",
      awayYards: 3.1,
      homePlayerLabel: "Smith-Njigba",
      homeYards: 2.3,
    },
    turnoverLuck: {
      awayActualInts: 10,
      awayAlmostPicked: 14,
      homeActualInts: 9,
      homeAlmostPicked: 10,
    },
  };

  const charts = buildAllMatchupChartOptions(sample);
  assert.deepEqual(Object.keys(charts), [
    "surpriseGauge",
    "healthyPayroll",
    "teamRatings",
    "quarterRhythm",
    "receiverCushion",
    "turnoverLuck",
  ]);
  assert.equal(Object.keys(SEMANTIC_METRIC_GLOSSARY).length, 6);
  const serialized = JSON.stringify(charts);
  assert.ok(!/\b(?:epa|cpoe|dvoa|sinkhorn|concussion|tbi)\b/i.test(serialized));

  // Verify NaN clamp + jargon firewall sanitization
  const dirty: MatchupChartTelemetry = {
    ...sample,
    awayAbbr: "Venn-Abers EPA",
    surpriseRisk: Number.NaN,
    awayHealthyCapPct: Number.POSITIVE_INFINITY,
    quarters: {
      awayScored: [Number.NaN, 7, 3, -5],
      homeScored: [Number.POSITIVE_INFINITY, 10, 7, 3],
    },
    cushion: {
      awayPlayerLabel: "Lamb",
      awayYards: Number.NaN,
      homePlayerLabel: "Smith-Njigba",
      homeYards: 2.3,
    },
    ratings: {
      away: { offense: 90, defense: 44, specialTeams: 70, clockIq: Number.NaN },
      home: { offense: 79, defense: Number.POSITIVE_INFINITY, specialTeams: 94, clockIq: 52 },
    },
  };
  const cleanCharts = buildAllMatchupChartOptions(dirty);
  assert.ok(!JSON.stringify(cleanCharts).includes("Venn-Abers"));
  assert.ok(!JSON.stringify(cleanCharts).includes("NaN"));
  const cleanExplainers = buildTeamCompositeScoreExplainers(dirty);
  const serializedExplainers = JSON.stringify(cleanExplainers);
  assert.ok(!serializedExplainers.includes("NaN"));
  assert.ok(!serializedExplainers.includes("Infinity"));
  assert.ok(!serializedExplainers.includes("EPA"));
});
