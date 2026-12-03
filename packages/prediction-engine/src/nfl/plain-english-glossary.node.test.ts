import test from "node:test";
import assert from "node:assert/strict";
import {
  PLAIN_ENGLISH_GLOSSARY,
  WORKED_COMPOSITE_SCORE_EXAMPLES,
  computeFleschKincaidGrade,
  explainCompositeScore,
  getGlossaryById,
} from "./plain-english-glossary.js";
import { buildTeamCompositeScoreExplainers } from "./redline-echarts-specs.js";

const REQUIRED_IDS = [
  "epa",
  "dvoa",
  "cpoe",
  "clv",
  "alt_line",
  "cashout",
  "first_quarter_half",
  "sgp",
  "correlation",
  "vig_juice",
  "ats",
  "push",
  "receiver_cushion",
  "surprise_risk",
  "healthy_roster_value",
  "turnover_luck",
  "clock_iq",
  "pass_rush_win_rate",
  "separation",
  "yprr",
  "adot",
  "rpo",
  "play_action",
  "disguise",
];

test("glossary holds exactly 50 unique entries meeting <=12 word and <=6.5 FK grade ceilings", () => {
  assert.equal(PLAIN_ENGLISH_GLOSSARY.length, 50);
  const ids = new Set(PLAIN_ENGLISH_GLOSSARY.map((e) => e.id));
  assert.equal(ids.size, 50);

  for (const req of REQUIRED_IDS) {
    assert.ok(getGlossaryById(req), `Missing required glossary id: ${req}`);
  }

  for (const entry of PLAIN_ENGLISH_GLOSSARY) {
    assert.match(entry.shortDefinition, /^[\x20-\x7E]+$/);
    assert.match(entry.plainLabel, /^[\x20-\x7E]+$/);
    assert.ok(!entry.shortDefinition.includes("\u2014"));
    assert.ok(!entry.plainLabel.toLowerCase().includes("open room"), `Banned 'open room' in ${entry.id}`);
    assert.ok(entry.source.trim().length >= 5, `Missing citation on ${entry.id}`);

    const wordCount = entry.shortDefinition.trim().split(/\s+/).length;
    assert.ok(
      wordCount <= 12,
      `Definition too long (${wordCount} words > 12) for ${entry.id}: ${entry.shortDefinition}`,
    );

    const fk = computeFleschKincaidGrade(entry.shortDefinition);
    assert.ok(
      fk <= 6.5,
      `Definition FK grade ${fk} > 6.5 for ${entry.id}: ${entry.shortDefinition}`,
    );
  }
});

test("explainCompositeScore returns 3-part Fuzzy-Trace structure and handles edge cases", () => {
  assert.equal(WORKED_COMPOSITE_SCORE_EXAMPLES.length, 5);
  const top = WORKED_COMPOSITE_SCORE_EXAMPLES[0];
  assert.ok(top);
  assert.equal(top.score, 88);
  assert.equal(top.scoreBand, "elite_top5");
  assert.match(top.plainEnglishGist, /88\/100/);
  assert.match(top.whyThisNumber, /Why 88\/100:/);
  assert.ok(top.howToUseIt.length > 20);

  const clampedFallback = explainCompositeScore(Number.NaN, "Dallas EPA", ["CPOE"], "   ");
  assert.equal(clampedFallback.score, 50);
  assert.equal(clampedFallback.scoreBand, "nfl_average");
  assert.ok(!clampedFallback.plainEnglishGist.includes("EPA"));
  assert.ok(!clampedFallback.plainEnglishGist.includes("against ."));
  assert.ok(!clampedFallback.whyThisNumber.includes("CPOE"));

  const wired = buildTeamCompositeScoreExplainers({
    awayAbbr: "DAL",
    homeAbbr: "SEA",
    surpriseRisk: 64,
    awayHealthyCapPct: 87,
    homeHealthyCapPct: 90,
    ratings: {
      away: { offense: 76, defense: 44, specialTeams: 55, clockIq: 57 },
      home: { offense: 71, defense: 88, specialTeams: 66, clockIq: 52 },
    },
    quarters: {
      awayScored: [7, 6, 7, 4],
      homeScored: [3, 10, 7, 7],
    },
    cushion: {
      awayPlayerLabel: "C. Lamb",
      awayYards: 3.1,
      homePlayerLabel: "J. Smith-Njigba",
      homeYards: 2.9,
    },
    turnoverLuck: {
      awayActualInts: 8,
      awayAlmostPicked: 11,
      homeActualInts: 7,
      homeAlmostPicked: 9,
    },
  });
  assert.equal(wired.awayOffense.score, 76);
  assert.equal(wired.homeDefense.score, 88);
  assert.ok(wired.surpriseRiskNote.split(/\s+/).length <= 12);
});
