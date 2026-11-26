import { describe, expect, it } from "vitest";
import {
  planAutonomyCycle,
  autonomyActionsAsJarvisNext,
  type AutonomyObservation,
} from "@/lib/autonomy/operating-kernel";
import {
  settlementsToLearningSamples,
  summarizeLearningBatch,
  sourceTrustDirective,
} from "@/lib/autonomy/settlement-learning";
import { probeStorefrontAndCloudHealth } from "@/lib/autonomy/storefront-and-cloud-probe";

function baseObs(over: Partial<AutonomyObservation> = {}): AutonomyObservation {
  return {
    observedAt: "2026-08-06T02:00:00.000Z",
    deploymentSha: "addbec0",
    databaseOk: true,
    ingestionOk: true,
    ingestionAgeMinutes: 30,
    settlementBand: "HEALTHY",
    settlementOverdue: 0,
    settlementCommenced: 40,
    topRcaCause: null,
    rcaHeadline: null,
    stpAutoEligible: 0,
    stpExceptions: 0,
    burnDraining: true,
    liveBoardEnabled: false,
    publicPicksEnabled: false,
    performanceStatsEnabled: false,
    publishLedgerEnabled: false,
    draftOnly: true,
    boardSuppressed: true,
    openPicks: 0,
    canonicalSettled: 12,
    minSettledForLearning: 100,
    ...over,
  };
}

describe("autonomy operating kernel", () => {
  it("P0 plan when settlement critically behind", () => {
    const plan = planAutonomyCycle(
      baseObs({
        settlementBand: "CRITICAL",
        settlementOverdue: 17,
        settlementCommenced: 50,
        topRcaCause: "OVERDUE_NO_SCORE",
        rcaHeadline: "17 overdue — top OVERDUE_NO_SCORE",
        burnDraining: false,
      }),
    );
    expect(plan.severity).toBe("P0");
    expect(plan.autonomousQueue.some((a) => a.kind === "RUN_FREE_SETTLE")).toBe(true);
    expect(plan.autonomousQueue.some((a) => a.kind === "ATTACK_RCA_WAVE_A")).toBe(true);
    expect(plan.introspection.refuseDefaultHeld).toBe(true);
    expect(plan.revenueReadiness.trackRecordReady).toBe(false);
    expect(plan.revenueReadiness.blockers.length).toBeGreaterThan(0);
  });

  it("never marks revenue ready with open public gates + empty sample", () => {
    const plan = planAutonomyCycle(
      baseObs({
        liveBoardEnabled: true,
        publicPicksEnabled: true,
        settlementBand: "CRITICAL",
        settlementOverdue: 9,
        boardSuppressed: true,
        canonicalSettled: 0,
      }),
    );
    expect(plan.ownerQueue.some((a) => a.kind === "HOLD_PUBLIC_GATES")).toBe(true);
    expect(plan.introspection.contradictions.length).toBeGreaterThan(0);
    expect(plan.introspection.honestyScore).toBeLessThan(80);
  });

  it("healthy refuse-default system still accumulates sample", () => {
    const plan = planAutonomyCycle(baseObs());
    expect(plan.severity === "P1" || plan.severity === "P2" || plan.severity === "OK").toBe(true);
    expect(plan.actions.some((a) => a.kind === "ACCUMULATE_SETTLED_SAMPLE")).toBe(true);
    expect(plan.introspection.refuseDefaultHeld).toBe(true);
    const jarvis = autonomyActionsAsJarvisNext(plan, 3);
    expect(jarvis.length).toBeGreaterThan(0);
    expect(jarvis[0]).toMatch(/^\[/);
  });

  it("path misconfig is owner P0", () => {
    const plan = planAutonomyCycle(
      baseObs({
        settlementBand: "CRITICAL",
        settlementOverdue: 6,
        topRcaCause: "PATH_MISCONFIG",
      }),
    );
    const fix = plan.ownerQueue.find((a) => a.kind === "FIX_PATH_MISCONFIG");
    expect(fix).toBeDefined();
    expect(fix!.requiresOwner).toBe(true);
  });

  // I2 freshness self-heal: age > 90m queues durable free-spine SUCCESS stamp (I3/I8).
  it("stale free-spine ingestion queues autonomous RUN_FREE_SPINE_HEALTH (I2/I8)", () => {
    const plan = planAutonomyCycle(
      baseObs({
        ingestionOk: true,
        ingestionAgeMinutes: 140,
        settlementBand: "HEALTHY",
        settlementOverdue: 0,
      }),
    );
    expect(plan.severity === "P1" || plan.severity === "P0").toBe(true);
    const spine = plan.autonomousQueue.find((a) => a.kind === "RUN_FREE_SPINE_HEALTH");
    expect(spine).toBeDefined();
    expect(spine!.autonomousSafe).toBe(true);
    expect(spine!.requiresOwner).toBe(false);
    expect(spine!.target).toBe("/api/cron/free-spine-health");
  });


  // I8: durable free-spine age alone (ingestion still green) queues spine act.
  it("stale freeSpineAgeMinutes queues RUN_FREE_SPINE_HEALTH even if ingestion fresh (I8)", () => {
    const plan = planAutonomyCycle(
      baseObs({
        ingestionOk: true,
        ingestionAgeMinutes: 20,
        freeSpineAgeMinutes: 150,
        settlementBand: "HEALTHY",
        settlementOverdue: 0,
      }),
    );
    const spine = plan.autonomousQueue.find((a) => a.kind === "RUN_FREE_SPINE_HEALTH");
    expect(spine).toBeDefined();
    expect(spine!.autonomousSafe).toBe(true);
    expect(spine!.detail).toMatch(/I8|120/);
  });

  it("missing freeSpineAgeMinutes null queues RUN_FREE_SPINE_HEALTH (I3 cold)", () => {
    const plan = planAutonomyCycle(
      baseObs({
        ingestionOk: true,
        ingestionAgeMinutes: 15,
        freeSpineAgeMinutes: null,
        settlementBand: "HEALTHY",
        settlementOverdue: 0,
      }),
    );
    const spine = plan.autonomousQueue.find((a) => a.kind === "RUN_FREE_SPINE_HEALTH");
    expect(spine).toBeDefined();
    expect(spine!.detail).toMatch(/No durable free-spine|never probed|I3/);
  });

  it("fresh freeSpineAgeMinutes does not force spine when ingestion healthy", () => {
    const plan = planAutonomyCycle(
      baseObs({
        ingestionOk: true,
        ingestionAgeMinutes: 20,
        freeSpineAgeMinutes: 30,
        settlementBand: "HEALTHY",
        settlementOverdue: 0,
        canonicalSettled: 100,
      }),
    );
    expect(plan.autonomousQueue.some((a) => a.kind === "RUN_FREE_SPINE_HEALTH")).toBe(false);
  });

  it("PUBLIC_PICKS open queues RUN_REFRESH_ODDS_FREE for kill-switch warmth", () => {
    const plan = planAutonomyCycle(
      baseObs({
        publicPicksEnabled: true,
        freeSpineAgeMinutes: 20,
        ingestionOk: true,
        ingestionAgeMinutes: 20,
        settlementBand: "HEALTHY",
        settlementOverdue: 0,
        canonicalSettled: 100,
      }),
    );
    const odds = plan.autonomousQueue.find((a) => a.kind === "RUN_REFRESH_ODDS_FREE");
    expect(odds).toBeDefined();
    expect(odds!.autonomousSafe).toBe(true);
    expect(odds!.target).toBe("/api/cron/refresh-odds");
    expect(odds!.detail).toMatch(/kill switch|oddsInserted|240/i);
  });

  // LAWS: never suggest flipping public gates from the autonomous queue.
  it("closed public gates stay HOLD only — no autonomous gate flip (LAWS)", () => {
    const plan = planAutonomyCycle(baseObs({ liveBoardEnabled: false, publicPicksEnabled: false }));
    expect(plan.introspection.refuseDefaultHeld).toBe(true);
    expect(
      plan.autonomousQueue.every(
        (a) =>
          a.kind !== "HOLD_PUBLIC_GATES" ||
          a.detail.includes("closed") ||
          a.severity === "OK",
      ),
    ).toBe(true);
    expect(plan.actions.some((a) => a.kind === "HOLD_PUBLIC_GATES" && a.requiresOwner)).toBe(
      false,
    );
  });

  describe("pregame cadence & integrity monitoring (ADR-0010)", () => {
    it("queues Three-Noon Master Locks with requiresOwner=true and autonomousSafe=false", () => {
      const wedPlan = planAutonomyCycle(
        baseObs({ pregameCadence: { wedNoonTnfLockDue: true } }),
      );
      const wedAct = wedPlan.ownerQueue.find((a) => a.kind === "SEAL_WED_NOON_TNF_LOCK");
      expect(wedAct).toBeDefined();
      expect(wedAct!.requiresOwner).toBe(true);
      expect(wedAct!.autonomousSafe).toBe(false);
      expect(wedPlan.autonomousQueue.some((a) => a.kind === "SEAL_WED_NOON_TNF_LOCK")).toBe(false);

      const friPlan = planAutonomyCycle(
        baseObs({ pregameCadence: { friNoonSundayLockDue: true } }),
      );
      const friAct = friPlan.ownerQueue.find((a) => a.kind === "SEAL_FRI_NOON_SUNDAY_LOCK");
      expect(friAct).toBeDefined();
      expect(friAct!.requiresOwner).toBe(true);
      expect(friAct!.autonomousSafe).toBe(false);
      expect(friPlan.autonomousQueue.some((a) => a.kind === "SEAL_FRI_NOON_SUNDAY_LOCK")).toBe(false);

      const sunPlan = planAutonomyCycle(
        baseObs({ pregameCadence: { sunNoonMnfLockDue: true } }),
      );
      const sunAct = sunPlan.ownerQueue.find((a) => a.kind === "SEAL_SUN_NOON_MNF_LOCK");
      expect(sunAct).toBeDefined();
      expect(sunAct!.requiresOwner).toBe(true);
      expect(sunAct!.autonomousSafe).toBe(false);
      expect(sunPlan.autonomousQueue.some((a) => a.kind === "SEAL_SUN_NOON_MNF_LOCK")).toBe(false);
    });

    it("queues T-90m inactives adjustment and DFS late swap with requiresOwner=true", () => {
      const plan = planAutonomyCycle(
        baseObs({
          pregameCadence: {
            t90mInactivesAdjustmentDue: true,
            lateSwapPacketsStale: true,
            activeSlot: "SUN_EARLY",
          },
        }),
      );
      const t90m = plan.ownerQueue.find((a) => a.kind === "RUN_T90M_INACTIVES_ADJUSTMENT");
      expect(t90m).toBeDefined();
      expect(t90m!.requiresOwner).toBe(true);
      expect(t90m!.autonomousSafe).toBe(false);
      expect(t90m!.detail).toContain("SUN_EARLY");

      const dfs = plan.ownerQueue.find((a) => a.kind === "REBUILD_DFS_LATE_SWAP_PACKETS");
      expect(dfs).toBeDefined();
      expect(dfs!.requiresOwner).toBe(true);
      expect(dfs!.autonomousSafe).toBe(false);
    });

    it("triggers P0 quarantine on engine integrity leak without flipping gates", () => {
      const plan = planAutonomyCycle(
        baseObs({
          pregameCadence: {
            engineIntegrityLeakDetected: true,
            integrityLeakDetail: "Frozen tau mismatch detected in week 10 projection",
          },
        }),
      );
      expect(plan.severity).toBe("P0");
      const q = plan.ownerQueue.find((a) => a.kind === "QUARANTINE_ENGINE_INTEGRITY_LEAK");
      expect(q).toBeDefined();
      expect(q!.requiresOwner).toBe(true);
      expect(q!.autonomousSafe).toBe(false);
      expect(q!.detail).toContain("Frozen tau mismatch");
      expect(plan.introspection.refuseDefaultHeld).toBe(true);
      expect(plan.introspection.contradictions.some((c) => c.includes("integrity leak"))).toBe(true);
    });
  });

  describe("compound-intelligence fabric & GSI ADR-0003 monitoring (Wave 14/16)", () => {
    it("queues autonomous P2 RUN_COMPOUND_FABRIC_AUDIT when index is stale or missing", () => {
      const stalePlan = planAutonomyCycle(
        baseObs({
          compoundFabricAgeMinutes: 400,
          gsiRuleInDoctrineHeld: true,
        }),
      );
      const staleAct = stalePlan.autonomousQueue.find((a) => a.kind === "RUN_COMPOUND_FABRIC_AUDIT");
      expect(staleAct).toBeDefined();
      expect(staleAct!.severity).toBe("P2");
      expect(staleAct!.autonomousSafe).toBe(true);
      expect(staleAct!.requiresOwner).toBe(false);
      expect(staleAct!.target).toBe("/api/cron/compound-fabric-audit");

      const missingPlan = planAutonomyCycle(
        baseObs({
          compoundFabricAgeMinutes: null,
          gsiRuleInDoctrineHeld: true,
        }),
      );
      expect(
        missingPlan.autonomousQueue.some((a) => a.kind === "RUN_COMPOUND_FABRIC_AUDIT"),
      ).toBe(true);
    });

    it("omits RUN_COMPOUND_FABRIC_AUDIT when compound-fabric age is fresh", () => {
      const freshPlan = planAutonomyCycle(
        baseObs({
          compoundFabricAgeMinutes: 15,
          gsiRuleInDoctrineHeld: true,
          canonicalSettled: 120,
        }),
      );
      expect(freshPlan.autonomousQueue.some((a) => a.kind === "RUN_COMPOUND_FABRIC_AUDIT")).toBe(
        false,
      );
      expect(freshPlan.severity).toBe("OK");
    });

    it("triggers P0 owner-only QUARANTINE_GSI_DOCTRINE_BREACH on ADR-0003 violation", () => {
      const breachPlan = planAutonomyCycle(
        baseObs({
          gsiRuleInDoctrineHeld: false,
          compoundFabricAgeMinutes: 10,
        }),
      );
      expect(breachPlan.severity).toBe("P0");
      const q = breachPlan.ownerQueue.find((a) => a.kind === "QUARANTINE_GSI_DOCTRINE_BREACH");
      expect(q).toBeDefined();
      expect(q!.requiresOwner).toBe(true);
      expect(q!.autonomousSafe).toBe(false);
      expect(
        breachPlan.autonomousQueue.some((a) => a.kind === "QUARANTINE_GSI_DOCTRINE_BREACH"),
      ).toBe(false);
      expect(breachPlan.introspection.contradictions.some((c) => c.includes("ADR-0003"))).toBe(
        true,
      );
    });
  });

  describe("structural storefront, Stage 0 roster, and epistemic drift monitors", () => {
    it("routes QUARANTINE_SETTLED_STOREFRONT_PACK (P0), REFRESH_STAGE0_ROSTER_ASOF (P1), and REVIEW_EPISTEMIC_CALIBRATION_DRIFT (P2) strictly to ownerQueue", () => {
      const plan = planAutonomyCycle(
        baseObs({
          pregameCadence: { stage0RosterAgeDays: 5 },
          storefrontAndCloud: {
            whopApiKeyPresent: true,
            whopPaidCheckoutGapCount: 0,
            settledPackStillForSaleCount: 1,
            aiGatewayKeyPresent: true,
            nousFreePromoExpiringOrExpired: false,
            cloudOrCronDriftDetected: false,
            cloudDriftDetail: null,
            imminentFilingDeadlines: [],
          },
          epistemicCalibrationDriftDetected: true,
          epistemicCalibrationDriftDetail: "wave44 placebo p=0.06786 on n=149",
        }),
      );
      expect(plan.severity).toBe("P0");
      for (const kind of [
        "QUARANTINE_SETTLED_STOREFRONT_PACK",
        "REFRESH_STAGE0_ROSTER_ASOF",
        "REVIEW_EPISTEMIC_CALIBRATION_DRIFT",
      ] as const) {
        const ownerAct = plan.ownerQueue.find((a) => a.kind === kind);
        expect(ownerAct).toBeDefined();
        expect(ownerAct!.requiresOwner).toBe(true);
        expect(ownerAct!.autonomousSafe).toBe(false);
        expect(plan.autonomousQueue.some((a) => a.kind === kind)).toBe(false);
      }
      expect(plan.introspection.contradictions.some((c) => c.includes("Settled FINAL pack"))).toBe(
        true,
      );
      expect(plan.introspection.refuseDefaultHeld).toBe(true);
    });

    it("surfaces PostHog ($50k, Nov 29) and Nova Higgsfield (218 credits, Dec 6) deadlines on 2026-11-23T16:30:00Z", () => {
      const sc = probeStorefrontAndCloudHealth({
        now: new Date("2026-11-23T16:30:00Z"),
        env: {},
      });
      expect(sc.imminentFilingDeadlines).toContain("PostHog-Startup-50k-Credits-Expiry-2026-11-29");
      expect(sc.imminentFilingDeadlines).toContain("Nova-Higgsfield-218-Credits-Expiry-2026-12-06");

      const plan = planAutonomyCycle(
        baseObs({
          observedAt: "2026-11-23T16:30:00.000Z",
          storefrontAndCloud: sc,
        }),
      );
      const alert = plan.ownerQueue.find((a) => a.kind === "ALERT_FILING_DEADLINE_IMMINENT");
      expect(alert).toBeDefined();
      expect(alert!.requiresOwner).toBe(true);
      expect(alert!.autonomousSafe).toBe(false);
      expect(alert!.detail).toContain("PostHog-Startup-50k-Credits-Expiry-2026-11-29");
      expect(alert!.detail).toContain("Nova-Higgsfield-218-Credits-Expiry-2026-12-06");
      expect(plan.autonomousQueue.some((a) => a.kind === "ALERT_FILING_DEADLINE_IMMINENT")).toBe(
        false,
      );
    });
  });
});

describe("settlement learning loop", () => {
  it("excludes push/void/disputed/seed from calibration eligibility", () => {
    const samples = settlementsToLearningSamples([
      {
        pickId: "1",
        sportKey: "nfl",
        pickType: "SPREAD",
        modelVersion: "v5.1.0",
        result: "WIN",
        confirmation: "CONFIRMED",
        modelEdge: 0.04,
        clv: 0.01,
        settledAtIso: "2026-08-01T00:00:00.000Z",
      },
      {
        pickId: "2",
        sportKey: "nba",
        pickType: "SPREAD",
        modelVersion: "v5.1.0",
        result: "LOSS",
        confirmation: "SINGLE_SOURCE",
        modelEdge: 0.02,
        clv: -0.01,
        settledAtIso: "2026-08-01T00:00:00.000Z",
      },
      {
        pickId: "3",
        sportKey: "nba",
        pickType: "TOTAL",
        modelVersion: "v5.1.0",
        result: "PUSH",
        confirmation: "CONFIRMED",
        modelEdge: 0.01,
        clv: 0,
        settledAtIso: "2026-08-01T00:00:00.000Z",
      },
      {
        pickId: "4",
        sportKey: "nba",
        pickType: "ML",
        modelVersion: "seed-demo",
        result: "WIN",
        confirmation: "CONFIRMED",
        modelEdge: 0.1,
        clv: 0.05,
        settledAtIso: "2026-08-01T00:00:00.000Z",
      },
      {
        pickId: "5",
        sportKey: "mlb",
        pickType: "SPREAD",
        modelVersion: "v5.1.0",
        result: "WIN",
        confirmation: "DISPUTED",
        modelEdge: 0.03,
        clv: 0.02,
        settledAtIso: "2026-08-01T00:00:00.000Z",
      },
    ]);
    const report = summarizeLearningBatch(samples);
    expect(report.nEligible).toBe(2);
    expect(report.winRateEligible).toBe(0.5);
    expect(report.directives.some((d) => d.includes("sample_floor"))).toBe(true);
  });

  it("flags high single-source share", () => {
    const rows = Array.from({ length: 10 }, (_, i) => ({
      pickId: String(i),
      sportKey: "nfl",
      pickType: "SPREAD",
      modelVersion: "v5.1.0",
      result: "WIN" as const,
      confirmation: (i < 6 ? "SINGLE_SOURCE" : "CONFIRMED") as "SINGLE_SOURCE" | "CONFIRMED",
      modelEdge: 0.02,
      clv: 0.01,
      settledAtIso: "2026-08-01T00:00:00.000Z",
    }));
    const d = sourceTrustDirective(rows);
    expect(d.singleSourceShare).toBe(0.6);
    expect(d.directive).toMatch(/high_single_source/);
  });

  it("emits owner-only advisory when live DFS sidecar or DK draftGroupId is unconfigured", () => {
    const plan = planAutonomyCycle(
      baseObs({
        mlSidecarConfigured: false,
        dfsDraftGroupConfigured: false,
      }),
    );
    const dfsAdv = plan.ownerQueue.find((a) => a.kind === "WIRE_LIVE_DFS_SALARY_OR_ML_SIDECAR");
    expect(dfsAdv).toBeDefined();
    expect(dfsAdv!.requiresOwner).toBe(true);
    expect(dfsAdv!.autonomousSafe).toBe(false);
    expect(plan.autonomousQueue.some((a) => a.kind === "WIRE_LIVE_DFS_SALARY_OR_ML_SIDECAR")).toBe(false);
  });

  it("emits owner-only advisory when 3-leg challenger model is eligible without flipping gates", () => {
    const plan = planAutonomyCycle(
      baseObs({
        threeLegChallengerEligible: true,
      }),
    );
    const promo = plan.ownerQueue.find((a) => a.kind === "PROMOTE_THREE_LEG_CHALLENGER_MODEL");
    expect(promo).toBeDefined();
    expect(promo!.requiresOwner).toBe(true);
    expect(promo!.autonomousSafe).toBe(false);
    expect(plan.introspection.refuseDefaultHeld).toBe(true);
  });

  it("routes REVIEW_AGENT_PLATFORM_GOVERNANCE_DRIFT (P1) and TRIM_MCP_CONNECTOR_TOKEN_BLOAT (P2) strictly to ownerQueue", () => {
    const scBloated = probeStorefrontAndCloudHealth({
      now: new Date("2026-11-26T18:00:00Z"),
      env: {
        WHOP_API_KEY: "whop_present",
        WHOP_CHECKOUT_PRIMETIME_STANDARD: "https://whop.com/p1",
        WHOP_CHECKOUT_SUNDAY_STANDARD: "https://whop.com/p2",
        WHOP_CHECKOUT_MEMBERSHIP_FOUNDING: "https://whop.com/p3",
        AI_GATEWAY_API_KEY: "gw_present",
        GSE_AGENT_PLATFORM_DRIFT: "true",
        GSE_AGENT_PLATFORM_DRIFT_DETAIL: "Model Armor EXECUTION_SKIPPED fail-open detected on us-central1",
        GSE_ACTIVE_MCP_CONNECTORS: "51",
      },
      catalog: [],
    });

    const plan = planAutonomyCycle(
      baseObs({
        observedAt: "2026-11-26T18:00:00.000Z",
        storefrontAndCloud: scBloated,
      }),
    );

    const agwAct = plan.ownerQueue.find((a) => a.kind === "REVIEW_AGENT_PLATFORM_GOVERNANCE_DRIFT");
    expect(agwAct).toBeDefined();
    expect(agwAct!.severity).toBe("P1");
    expect(agwAct!.requiresOwner).toBe(true);
    expect(agwAct!.autonomousSafe).toBe(false);
    expect(agwAct!.detail).toContain("Model Armor EXECUTION_SKIPPED");
    expect(plan.autonomousQueue.some((a) => a.kind === "REVIEW_AGENT_PLATFORM_GOVERNANCE_DRIFT")).toBe(false);
    expect(plan.introspection.contradictions.some((c) => c.includes("Agent Platform fail-closed"))).toBe(true);

    const mcpAct = plan.ownerQueue.find((a) => a.kind === "TRIM_MCP_CONNECTOR_TOKEN_BLOAT");
    expect(mcpAct).toBeDefined();
    expect(mcpAct!.severity).toBe("P2");
    expect(mcpAct!.requiresOwner).toBe(true);
    expect(mcpAct!.autonomousSafe).toBe(false);
    expect(mcpAct!.title).toContain("51/12");
    expect(plan.autonomousQueue.some((a) => a.kind === "TRIM_MCP_CONNECTOR_TOKEN_BLOAT")).toBe(false);

    const scTrimmed = probeStorefrontAndCloudHealth({
      now: new Date("2026-11-26T18:00:00Z"),
      env: {
        WHOP_API_KEY: "whop_present",
        WHOP_CHECKOUT_PRIMETIME_STANDARD: "https://whop.com/p1",
        WHOP_CHECKOUT_SUNDAY_STANDARD: "https://whop.com/p2",
        WHOP_CHECKOUT_MEMBERSHIP_FOUNDING: "https://whop.com/p3",
        AI_GATEWAY_API_KEY: "gw_present",
        GSE_ACTIVE_MCP_CONNECTORS: "8",
      },
      catalog: [],
    });
    const cleanPlan = planAutonomyCycle(baseObs({ storefrontAndCloud: scTrimmed }));
    expect(cleanPlan.actions.some((a) => a.kind === "TRIM_MCP_CONNECTOR_TOKEN_BLOAT")).toBe(false);
    expect(cleanPlan.actions.some((a) => a.kind === "REVIEW_AGENT_PLATFORM_GOVERNANCE_DRIFT")).toBe(false);
  });
});
