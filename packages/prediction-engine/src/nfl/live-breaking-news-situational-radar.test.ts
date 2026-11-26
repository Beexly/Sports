import { describe, expect, it } from "vitest";
import {
  LIVE_SITUATIONAL_SIGNAL_CATALOG,
  evaluateMatchupLiveSituationalDisruption,
  evaluateTeamLiveSituationalDisruption,
} from "./live-breaking-news-situational-radar.js";
import { runMasterSituationalReasoningOverlay } from "./master-situational-reasoning-aggregator.js";

describe("Live Breaking News & 37-Signal Universal 9-Family Situational Radar", () => {
  it("contains all 37 signals spanning all 9 families", () => {
    const keys = Object.keys(LIVE_SITUATIONAL_SIGNAL_CATALOG);
    expect(keys.length).toBe(37);
    const families = new Set(Object.values(LIVE_SITUATIONAL_SIGNAL_CATALOG).map((s) => s.family));
    expect(families).toEqual(
      new Set([
        "QB_AVAILABILITY",
        "COACHING_LOCKER_ROOM",
        "DISCIPLINE_OFF_FIELD",
        "SKILL_TRENCH_SHOCKS",
        "POSITIVE_ACTIVATIONS",
        "SPECIAL_TEAMS",
        "SCHEDULE_TRAVEL_FATIGUE",
        "NARRATIVE_STAKES_REGIME",
        "WEATHER_ATMOSPHERE",
      ]),
    );
  });

  it("routes DC firing strictly to defense EPA and prevents BAL depth-QB waiver false positive", () => {
    const ari = evaluateTeamLiveSituationalDisruption({
      team: "ARI",
      headlines: ["Cardinals fire DC Nick Rallis; Teryl Austin takes over on interim basis"],
    });
    expect(ari.flags).toContain("DC_FIRED_OR_INTERIM_DC_TAKEOVER");
    expect(ari.offEpaDelta).toBe(0);
    expect(ari.defEpaDelta).toBeGreaterThan(0.02);

    const balDepth = evaluateTeamLiveSituationalDisruption({
      team: "BAL",
      knownQb1: "Jacoby Brissett",
      transactions: [{ description: "Waived QB Kedon Slovis and WR LaJohntay Wester." }],
    });
    expect(balDepth.flags).not.toContain("QB1_RELEASED_OR_CUT_MIDWEEK");
    expect(balDepth.auditIgnoredTransactions.length).toBeGreaterThan(0);

    const gbBoost = evaluateTeamLiveSituationalDisruption({
      team: "GB",
      transactions: [{ description: "Reinstated DE Micah Parsons from the PUP list." }],
    });
    expect(gbBoost.flags).toContain("STARTER_REINSTATED_FROM_IR_PUP");
    expect(gbBoost.defEpaDelta).toBeLessThan(0);
    expect(gbBoost.defSackRateMultDelta).toBeGreaterThan(0.05);
  });

  it("integrates into runMasterSituationalReasoningOverlay and blocks CRITICAL circuit breaker", () => {
    const matchup = evaluateMatchupLiveSituationalDisruption({
      away: { team: "DEN" },
      home: {
        team: "PIT",
        knownQb1: "Aaron Rodgers",
        transactions: [{ description: "PIT: Released QB Aaron Rodgers." }],
        headlines: ["Mike McCarthy defends himself amid accusations from Aaron Rodgers on McAfee podcast"],
        schedule: { isShortWeekKickoff: true },
      },
      backedSide: "home",
    });
    expect(matchup.anyCriticalCircuitBreaker).toBe(true);
    expect(matchup.blockBackingTeam).toBe(true);

    const overlay = runMasterSituationalReasoningOverlay({
      familyDeltas: { qbSkillScript: 0.01 },
      marketAnchorProb: 0.52,
      independentEdgeDecision: "SPEAK",
      liveBreakingNewsRadarInput: {
        away: { team: "DEN" },
        home: {
          team: "PIT",
          knownQb1: "Aaron Rodgers",
          transactions: [{ description: "PIT: Released QB Aaron Rodgers." }],
          headlines: ["Mike McCarthy defends himself amid accusations from Aaron Rodgers on McAfee podcast"],
          schedule: { isShortWeekKickoff: true },
        },
        backedSide: "home",
      },
    });
    expect(overlay.liveBreakingNewsRadar?.blockBackingTeam).toBe(true);
    expect(overlay.publishAllowed).toBe(false);
    expect(
      overlay.streamCalls.some(
        (c) => c.stream === "15N:evaluateMatchupLiveSituationalDisruption" && c.called,
      ),
    ).toBe(true);
  });
});
