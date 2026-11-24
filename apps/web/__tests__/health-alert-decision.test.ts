import { describe, it, expect } from "vitest";
import {
  classifyHealthAlertSnapshot,
  decideHealthAlert,
  HEALTH_ALERT_QUIET_MS,
  decideHealthAlertStateless,
  assessOddsQuota,
} from "@/lib/ops/health-alert-decision";

describe("classifyHealthAlertSnapshot", () => {
  it("is healthy when checks ok and settlement fine", () => {
    const snap = classifyHealthAlertSnapshot({
      checks: {
        database: { status: "ok" },
        ingestion: { status: "ok", ageMinutes: 30 },
      },
      capabilities: [{ capabilityId: "settlement", status: "healthy" }],
    });
    expect(snap.unhealthy).toBe(false);
  });

  it("is unhealthy when ingestion age > 90", () => {
    const snap = classifyHealthAlertSnapshot({
      checks: {
        database: { status: "ok" },
        ingestion: { status: "error", ageMinutes: 120, detail: "stale" },
      },
      capabilities: [],
    });
    expect(snap.unhealthy).toBe(true);
    expect(snap.ingestionAgeMinutes).toBe(120);
  });

  it("does NOT page for raw age inside the declared quiet window", () => {
    // The nightly gap: raw age 297m at 12:45Z, but 240m of it was the
    // 02:30-06:30 CT window no refresh cron runs inside. Effective age 57m.
    const snap = classifyHealthAlertSnapshot({
      checks: {
        database: { status: "ok" },
        ingestion: {
          status: "ok",
          ageMinutes: 297,
          effectiveAgeMinutes: 57,
          detail: "quiet window",
        },
      },
      capabilities: [],
    });
    expect(snap.unhealthy).toBe(false);
    // Raw age is still reported, so nothing is hidden.
    expect(snap.ingestionAgeMinutes).toBe(297);
  });

  it("pages when the effective age (not the raw one) is genuinely stale", () => {
    const snap = classifyHealthAlertSnapshot({
      checks: {
        database: { status: "ok" },
        ingestion: {
          status: "error",
          ageMinutes: 462,
          effectiveAgeMinutes: 222,
          detail: "stale",
        },
      },
      capabilities: [],
    });
    expect(snap.unhealthy).toBe(true);
    expect(snap.reason).toContain("ingestionAge=462m");
    expect(snap.reason).toContain("effective 222m");
  });

  it("is unhealthy when settlement critically behind", () => {
    const snap = classifyHealthAlertSnapshot({
      checks: {
        database: { status: "ok" },
        ingestion: { status: "ok", ageMinutes: 10 },
      },
      capabilities: [
        {
          capabilityId: "settlement",
          status: "unavailable",
          reason: "settlement is critically behind on commenced picks",
        },
      ],
    });
    expect(snap.unhealthy).toBe(true);
    expect(snap.settlementUnavailable).toBe(true);
  });
});

describe("decideHealthAlert", () => {
  const unhealthy = {
    unhealthy: true,
    reason: "ingestion stale",
    ingestionAgeMinutes: 200,
    settlementUnavailable: false,
  };

  it("alerts on transition to unhealthy", () => {
    const d = decideHealthAlert(unhealthy, {
      lastAlertAt: null,
      lastUnhealthy: false,
      lastReason: null,
    });
    expect(d.shouldAlert).toBe(true);
    expect(d.reason).toMatch(/transition/);
  });

  it("stays quiet inside the 4h window", () => {
    const now = Date.now();
    const d = decideHealthAlert(
      unhealthy,
      {
        lastAlertAt: new Date(now - 60_000).toISOString(),
        lastUnhealthy: true,
        lastReason: "ingestion stale",
      },
      now,
    );
    expect(d.shouldAlert).toBe(false);
    expect(d.reason).toMatch(/quiet-window/);
  });

  it("re-alerts after quiet window", () => {
    const now = Date.now();
    const d = decideHealthAlert(
      unhealthy,
      {
        lastAlertAt: new Date(now - HEALTH_ALERT_QUIET_MS - 1).toISOString(),
        lastUnhealthy: true,
        lastReason: "ingestion stale",
      },
      now,
    );
    expect(d.shouldAlert).toBe(true);
    expect(d.reason).toMatch(/still-unhealthy/);
  });

  it("does not alert when healthy", () => {
    const d = decideHealthAlert(
      {
        unhealthy: false,
        reason: "ok",
        ingestionAgeMinutes: 10,
        settlementUnavailable: false,
      },
      { lastAlertAt: null, lastUnhealthy: false, lastReason: null },
    );
    expect(d.shouldAlert).toBe(false);
  });
});

describe("decideHealthAlertStateless — bounded alerting without persistence", () => {
  const unhealthy = (ageMinutes: number | null) => ({
    unhealthy: true,
    reason: "ingestion stale",
    ingestionAgeMinutes: ageMinutes,
    settlementUnavailable: false,
  });
  const T0 = Date.parse("2026-08-19T00:00:00Z");
  const TICK = 15 * 60_000;
  // 02:07Z — comfortably inside the 00:00-04:00 block, and not within one tick
  // of either edge, so healthAlertClockRung is identical for now and now-TICK.
  const MID_BLOCK = Date.parse("2026-08-19T02:07:00Z");

  it("never alerts when healthy", () => {
    const d = decideHealthAlertStateless(
      { unhealthy: false, reason: "ok", ingestionAgeMinutes: 3, settlementUnavailable: false },
      T0 + TICK,
    );
    expect(d.shouldAlert).toBe(false);
  });

  it("fires exactly once as ingestion age crosses the 90m threshold", () => {
    // The crossing tick is whichever lands in [90, 105) — one tick wide, so
    // exactly one real tick per outage sees it.
    expect(decideHealthAlertStateless(unhealthy(88), MID_BLOCK).shouldAlert).toBe(false);
    expect(decideHealthAlertStateless(unhealthy(92), MID_BLOCK).shouldAlert).toBe(true);
    expect(decideHealthAlertStateless(unhealthy(104), MID_BLOCK).shouldAlert).toBe(true);
    // Past the window: age-15 is already above the rung, so no re-fire.
    expect(decideHealthAlertStateless(unhealthy(130), MID_BLOCK).shouldAlert).toBe(false);
    expect(decideHealthAlertStateless(unhealthy(300), MID_BLOCK).shouldAlert).toBe(false);
  });

  it("THE REGRESSION: a 24h ingestion outage pages 3 times, not 96", () => {
    // Step a full day in 15-minute ticks with NO state carried between them —
    // exactly what a cold serverless isolate sees. The old module-level `lastState`
    // made every one of these 96 ticks read as a fresh transition.
    let alerts = 0;
    for (let tick = 1; tick <= 96; tick += 1) {
      // Hold the wall clock still mid-block so the clock ladder cannot fire and
      // this test measures the age ladder alone; 4h blocks are covered below.
      if (decideHealthAlertStateless(unhealthy(tick * 15), MID_BLOCK).shouldAlert) {
        alerts += 1;
      }
    }
    expect(alerts).toBe(3); // 90m, 6h, 24h
  });

  it("falls back to 4h wall-clock blocks when no age is observable", () => {
    const noAge = {
      unhealthy: true,
      reason: "checks=[database:down]",
      ingestionAgeMinutes: null,
      settlementUnavailable: false,
    };
    const blockStart = Date.parse("2026-08-19T04:00:00Z");
    expect(decideHealthAlertStateless(noAge, blockStart).shouldAlert).toBe(true);
    expect(decideHealthAlertStateless(noAge, blockStart + TICK).shouldAlert).toBe(false);
    expect(decideHealthAlertStateless(noAge, blockStart + 4 * 60 * 60_000).shouldAlert).toBe(true);
  });

  it("bounds a permanently-broken deployment to <= 9 pages/day", () => {
    const noAge = {
      unhealthy: true,
      reason: "checks=[database:down]",
      ingestionAgeMinutes: null,
      settlementUnavailable: false,
    };
    let alerts = 0;
    for (let tick = 0; tick < 96; tick += 1) {
      if (decideHealthAlertStateless(noAge, T0 + tick * TICK).shouldAlert) alerts += 1;
    }
    expect(alerts).toBe(6); // one per 4h UTC block
  });
});

// ── F1: a quota that could not be read must not read as "fine" ─────────────
// The regression this locks down: the health-alert cron derived
// `oddsApiLowQuota` straight from `isLowQuota(remaining)`, and `remaining` is
// null both for an empty ledger and for a database that could not be read. So
// a total outage emitted `oddsApiLowQuota: false` — a green quota reading
// produced by a dead database.
describe("assessOddsQuota", () => {
  it("a measured reading passes its low-quota verdict straight through", () => {
    const healthy = assessOddsQuota({
      remaining: 842,
      readFailed: false,
      lowQuotaWhenMeasured: false,
    });
    expect(healthy.measurable).toBe(true);
    expect(healthy.lowQuota).toBe(false);
    expect(healthy.readFailed).toBe(false);
    expect(healthy.reason).toContain("842");
  });

  it("a measured low reading reports low, not unknown", () => {
    const low = assessOddsQuota({ remaining: 4, readFailed: false, lowQuotaWhenMeasured: true });
    expect(low.measurable).toBe(true);
    expect(low.lowQuota).toBe(true);
  });

  // The core fix: null is not false.
  it("an unreadable quota is UNMEASURABLE, never 'fine'", () => {
    const q = assessOddsQuota({ remaining: null, readFailed: true, lowQuotaWhenMeasured: false });
    expect(q.measurable).toBe(false);
    expect(q.lowQuota).toBeNull();
    expect(q.readFailed).toBe(true);
    expect(q.reason).toMatch(/unreadable/i);
  });

  it("a never-observed quota is unmeasurable but NOT a read failure", () => {
    const q = assessOddsQuota({ remaining: null, readFailed: false, lowQuotaWhenMeasured: false });
    expect(q.measurable).toBe(false);
    expect(q.lowQuota).toBeNull();
    expect(q.readFailed).toBe(false);
    expect(q.reason).toMatch(/unknown/i);
  });

  it("a zero reading is measured — 0 is a number, not a missing value", () => {
    const q = assessOddsQuota({ remaining: 0, readFailed: false, lowQuotaWhenMeasured: true });
    expect(q.measurable).toBe(true);
    expect(q.lowQuota).toBe(true);
  });
});

describe("classifyHealthAlertSnapshot — quota", () => {
  const healthyDb = () => ({
    checks: {
      database: { status: "ok" },
      ingestion: { status: "ok", ageMinutes: 5 },
    },
    capabilities: [{ capabilityId: "settlement", status: "healthy" }],
    calibrationDrift: null,
  });

  it("an unreadable quota is UNHEALTHY even when every check is green", () => {
    // The nastiest version of the bug: the DB ping succeeds while the one
    // query that reads the quota is denied, timing out, or missing its table.
    const snap = classifyHealthAlertSnapshot({
      ...healthyDb(),
      quota: assessOddsQuota({ remaining: null, readFailed: true, lowQuotaWhenMeasured: false }),
    });
    expect(snap.unhealthy).toBe(true);
    expect(snap.reason).toContain("oddsQuota=unreadable");
  });

  it("a never-observed quota does NOT page a fresh install", () => {
    const snap = classifyHealthAlertSnapshot({
      ...healthyDb(),
      quota: assessOddsQuota({ remaining: null, readFailed: false, lowQuotaWhenMeasured: false }),
    });
    expect(snap.unhealthy).toBe(false);
    expect(snap.reason).toBe("ok");
  });

  it("a measured healthy quota keeps the snapshot green", () => {
    const snap = classifyHealthAlertSnapshot({
      ...healthyDb(),
      quota: assessOddsQuota({ remaining: 842, readFailed: false, lowQuotaWhenMeasured: false }),
    });
    expect(snap.unhealthy).toBe(false);
    expect(snap.quota?.lowQuota).toBe(false);
  });

  it("a caller that omits the quota entirely still classifies as before", () => {
    expect(classifyHealthAlertSnapshot(healthyDb()).unhealthy).toBe(false);
  });

  it("a failed read is unreadable even when a reading came back", () => {
    // The two ledger queries run in parallel; a partial failure must not be
    // promoted to "measured and fine" just because one of them returned.
    const q = assessOddsQuota({ remaining: 842, readFailed: true, lowQuotaWhenMeasured: false });
    expect(q.measurable).toBe(false);
    expect(q.lowQuota).toBeNull();
    expect(q.readFailed).toBe(true);
    const snap = classifyHealthAlertSnapshot({ ...healthyDb(), quota: q });
    expect(snap.unhealthy).toBe(true);
  });

  it("the escalation reaches the stateless decision, so a webhook actually fires", () => {
    const snap = classifyHealthAlertSnapshot({
      ...healthyDb(),
      quota: assessOddsQuota({ remaining: null, readFailed: true, lowQuotaWhenMeasured: false }),
    });
    expect(snap.unhealthy).toBe(true);
    // decideHealthAlertStateless is bounded by design — it fires when a rung
    // crosses or a 4h block opens, then goes quiet. The quota failure must
    // reach the same ladder every other cause reaches, not be swallowed on the
    // way, and it must inherit the same bound rather than page every tick.
    const TICK = 15 * 60_000;
    const T0 = Date.parse("2026-08-19T00:00:00Z");
    expect(decideHealthAlertStateless(snap, T0).shouldAlert).toBe(true); // opens the block
    expect(decideHealthAlertStateless(snap, T0 + TICK).shouldAlert).toBe(false); // quiet
    expect(decideHealthAlertStateless(snap, T0 + 4 * 60 * 60_000).shouldAlert).toBe(true); // next block
  });
});
