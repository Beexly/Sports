import { describe, expect, it, vi } from "vitest";
import {
  planAutonomyCycle,
  type AutonomyObservation,
} from "@/lib/autonomy/operating-kernel";
import {
  executeAutonomyCycle,
  executableRequestFor,
  executableTargetFor,
  selectExecutableActions,
  EXECUTABLE_CRON_TARGETS,
} from "@/lib/autonomy/execute-autonomy-cycle";

function baseObs(over: Partial<AutonomyObservation> = {}): AutonomyObservation {
  return {
    observedAt: "2026-08-06T02:00:00.000Z",
    deploymentSha: "testsha",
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

describe("autonomy executor mapping", () => {
  it("maps free-spine and settle kinds to cron paths", () => {
    const plan = planAutonomyCycle(
      baseObs({
        ingestionOk: false,
        ingestionAgeMinutes: 200,
        settlementBand: "CRITICAL",
        settlementOverdue: 12,
      }),
    );
    const spine = plan.autonomousQueue.find((a) => a.kind === "RUN_FREE_SPINE_HEALTH");
    const settle = plan.autonomousQueue.find((a) => a.kind === "RUN_FREE_SETTLE");
    expect(spine && executableTargetFor(spine)).toBe(
      EXECUTABLE_CRON_TARGETS.RUN_FREE_SPINE_HEALTH,
    );
    expect(settle && executableTargetFor(settle)).toBe(
      EXECUTABLE_CRON_TARGETS.RUN_FREE_SETTLE,
    );
    // The request the executor actually sends takes the FREE branch. Without
    // the query the route runs the paid branch whenever THE_ODDS_API_KEY is
    // present, which is why the planner's "free settle" never ran the free
    // path in production (2026-09-02).
    expect(settle && executableRequestFor(settle)).toBe("/api/cron/settle-picks?path=free");
    expect(spine && executableRequestFor(spine)).toBe(EXECUTABLE_CRON_TARGETS.RUN_FREE_SPINE_HEALTH);
  });

  it("invokes settle-picks with ?path=free when settlement is behind", async () => {
    const urls: string[] = [];
    const fetchImpl = vi.fn(async (input: string) => {
      urls.push(String(input));
      return new Response(JSON.stringify({ ok: true }), { status: 200 });
    });
    const plan = planAutonomyCycle(
      baseObs({
        ingestionOk: true,
        ingestionAgeMinutes: 5,
        settlementBand: "CRITICAL",
        settlementOverdue: 92,
      }),
    );
    const result = await executeAutonomyCycle({
      plan,
      baseUrl: "https://www.galaxysportsedge.com",
      cronSecret: "test-secret",
      dryRun: false,
      maxActions: 4,
      fetchImpl: fetchImpl as unknown as typeof fetch,
    });
    const settleUrl = urls.find((u) => u.includes("/api/cron/settle-picks"));
    expect(settleUrl).toBeDefined();
    expect(settleUrl).toContain("/api/cron/settle-picks?path=free");
    expect(result.acts.some((a) => a.target === "/api/cron/settle-picks?path=free")).toBe(true);
  });

  it("never maps owner FIX_PATH_MISCONFIG to a cron", () => {
    const plan = planAutonomyCycle(
      baseObs({
        settlementBand: "CRITICAL",
        settlementOverdue: 6,
        topRcaCause: "PATH_MISCONFIG",
      }),
    );
    const fix = plan.ownerQueue.find((a) => a.kind === "FIX_PATH_MISCONFIG");
    expect(fix).toBeDefined();
    expect(executableTargetFor(fix!)).toBeNull();
  });

  it("dedupes settle path when Wave A and RUN_FREE_SETTLE both present", () => {
    const plan = planAutonomyCycle(
      baseObs({
        settlementBand: "CRITICAL",
        settlementOverdue: 17,
        topRcaCause: "OVERDUE_NO_SCORE",
      }),
    );
    const selected = selectExecutableActions(plan, 3);
    const paths = selected.map((a) => executableTargetFor(a));
    const settleCount = paths.filter(
      (p) => p === EXECUTABLE_CRON_TARGETS.RUN_FREE_SETTLE,
    ).length;
    expect(settleCount).toBe(1);
  });
});

describe("executeAutonomyCycle", () => {
  it("dryRun does not call fetch", async () => {
    const fetchImpl = vi.fn();
    const plan = planAutonomyCycle(
      baseObs({
        ingestionAgeMinutes: 200,
        ingestionOk: false,
        settlementBand: "CRITICAL",
        settlementOverdue: 9,
      }),
    );
    const result = await executeAutonomyCycle({
      plan,
      baseUrl: "https://www.galaxysportsedge.com",
      cronSecret: "test-secret",
      dryRun: true,
      fetchImpl,
    });
    expect(fetchImpl).not.toHaveBeenCalled();
    expect(result.dryRun).toBe(true);
    expect(result.executedCount).toBe(0);
    expect(result.acts.some((a) => a.status === "skipped_dry_run")).toBe(true);
  });

  it("executes free-spine when ingestion stale and execute enabled", async () => {
    const fetchImpl = vi.fn(async (input: string) => {
      expect(String(input)).toContain("/api/cron/free-spine-health");
      return new Response(JSON.stringify({ ok: true }), { status: 200 });
    });
    const plan = planAutonomyCycle(
      baseObs({
        ingestionAgeMinutes: 200,
        ingestionOk: false,
        settlementBand: "HEALTHY",
        settlementOverdue: 0,
      }),
    );
    const result = await executeAutonomyCycle({
      plan,
      baseUrl: "https://www.galaxysportsedge.com",
      cronSecret: "test-secret",
      dryRun: false,
      maxActions: 1,
      fetchImpl: fetchImpl as unknown as typeof fetch,
    });
    expect(fetchImpl).toHaveBeenCalledTimes(1);
    expect(result.executedCount).toBe(1);
    expect(result.failedCount).toBe(0);
    expect(result.acts.some((a) => a.status === "executed" && a.httpStatus === 200)).toBe(
      true,
    );
  });

  it("records failed when cron returns 401", async () => {
    const fetchImpl = vi.fn(
      async () => new Response(JSON.stringify({ error: "Unauthorized" }), { status: 401 }),
    );
    const plan = planAutonomyCycle(
      baseObs({
        settlementBand: "CRITICAL",
        settlementOverdue: 10,
      }),
    );
    const result = await executeAutonomyCycle({
      plan,
      baseUrl: "https://www.galaxysportsedge.com",
      cronSecret: "bad",
      dryRun: false,
      maxActions: 1,
      fetchImpl: fetchImpl as unknown as typeof fetch,
    });
    expect(result.failedCount).toBeGreaterThanOrEqual(1);
    expect(result.acts.some((a) => a.status === "failed" && a.httpStatus === 401)).toBe(
      true,
    );
  });

  it("skips owner actions even if mistakenly passed in autonomous queue", async () => {
    const plan = planAutonomyCycle(
      baseObs({
        settlementBand: "CRITICAL",
        settlementOverdue: 6,
        topRcaCause: "PATH_MISCONFIG",
      }),
    );
    const result = await executeAutonomyCycle({
      plan,
      baseUrl: "https://www.galaxysportsedge.com",
      cronSecret: "x",
      dryRun: true,
    });
    expect(result.acts.some((a) => a.kind === "FIX_PATH_MISCONFIG")).toBe(true);
    expect(
      result.acts
        .filter((a) => a.kind === "FIX_PATH_MISCONFIG")
        .every((a) => a.status === "skipped_owner"),
    ).toBe(true);
  });

  it("maps RUN_COMPOUND_FABRIC_AUDIT to /api/cron/compound-fabric-audit and executes idempotently", async () => {
    const fetchImpl = vi.fn(async (input: string) => {
      expect(String(input)).toContain("/api/cron/compound-fabric-audit");
      return new Response(JSON.stringify({ ok: true, idempotent: true }), { status: 200 });
    });
    const plan = planAutonomyCycle(
      baseObs({
        compoundFabricAgeMinutes: 420,
        gsiRuleInDoctrineHeld: true,
        canonicalSettled: 120,
      }),
    );
    const audit = plan.autonomousQueue.find((a) => a.kind === "RUN_COMPOUND_FABRIC_AUDIT");
    expect(audit).toBeDefined();
    expect(executableTargetFor(audit!)).toBe(EXECUTABLE_CRON_TARGETS.RUN_COMPOUND_FABRIC_AUDIT);
    expect(executableRequestFor(audit!)).toBe("/api/cron/compound-fabric-audit");

    const result = await executeAutonomyCycle({
      plan,
      baseUrl: "https://www.galaxysportsedge.com",
      cronSecret: "test-secret",
      dryRun: false,
      maxActions: 1,
      fetchImpl: fetchImpl as unknown as typeof fetch,
    });
    expect(fetchImpl).toHaveBeenCalledTimes(1);
    expect(result.executedCount).toBe(1);
    expect(
      result.acts.some(
        (a) =>
          a.kind === "RUN_COMPOUND_FABRIC_AUDIT" &&
          a.status === "executed" &&
          a.target === "/api/cron/compound-fabric-audit",
      ),
    ).toBe(true);
  });

  it("refuses autonomous execution for QUARANTINE_GSI_DOCTRINE_BREACH", async () => {
    const plan = planAutonomyCycle(
      baseObs({
        gsiRuleInDoctrineHeld: false,
        compoundFabricAgeMinutes: 10,
      }),
    );
    const breach = plan.ownerQueue.find((a) => a.kind === "QUARANTINE_GSI_DOCTRINE_BREACH");
    expect(breach).toBeDefined();
    expect(executableTargetFor(breach!)).toBeNull();

    const result = await executeAutonomyCycle({
      plan,
      baseUrl: "https://www.galaxysportsedge.com",
      cronSecret: "x",
      dryRun: true,
    });
    expect(
      result.acts
        .filter((a) => a.kind === "QUARANTINE_GSI_DOCTRINE_BREACH")
        .every((a) => a.status === "skipped_owner"),
    ).toBe(true);
  });

  it("enforces defense-in-depth Neon Sleep Window (02:30-06:30 CT / 08:30-12:30 UTC) without waking DB", async () => {
    const fetchImpl = vi.fn(async () => new Response(JSON.stringify({ ok: true }), { status: 200 }));
    const plan = planAutonomyCycle(
      baseObs({
        ingestionAgeMinutes: 200,
        ingestionOk: false,
        settlementBand: "CRITICAL",
        settlementOverdue: 8,
        storefrontAndCloud: {
          whopApiKeyPresent: true,
          whopPaidCheckoutGapCount: 0,
          aiGatewayKeyPresent: true,
          nousFreePromoExpiringOrExpired: false,
          cloudOrCronDriftDetected: false,
          cloudDriftDetail: null,
          imminentFilingDeadlines: [],
          agentPlatformGovernanceDriftDetected: true,
          agentPlatformGovernanceDriftDetail: "UAP V2 drift",
          activeMcpConnectorCount: 51,
        },
      }),
    );

    // 2026-11-26T09:30:00Z == 03:30 America/Chicago (inside 02:30-06:30 CT sleep window)
    const sleepResult = await executeAutonomyCycle({
      plan,
      baseUrl: "https://www.galaxysportsedge.com",
      cronSecret: "test-secret",
      dryRun: false,
      now: new Date("2026-11-26T09:30:00.000Z"),
      fetchImpl: fetchImpl as unknown as typeof fetch,
    });
    expect(fetchImpl).not.toHaveBeenCalled();
    expect(sleepResult.executedCount).toBe(0);
    expect(sleepResult.acts.some((a) => a.status === "skipped_sleep_window")).toBe(true);
    expect(
      sleepResult.acts
        .filter(
          (a) =>
            a.kind === "REVIEW_AGENT_PLATFORM_GOVERNANCE_DRIFT" ||
            a.kind === "TRIM_MCP_CONNECTOR_TOKEN_BLOAT",
        )
        .every((a) => a.status === "skipped_owner"),
    ).toBe(true);
  });
});
