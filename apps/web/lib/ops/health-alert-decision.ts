/**
 * Pure decision logic for the health-alert cron.
 * Alert on healthy→unhealthy transition, or every QUIET_MS while still unhealthy.
 */

export const HEALTH_ALERT_QUIET_MS = 4 * 60 * 60 * 1000; // 4 hours

/**
 * Post-publish calibration drift, as the durable marker exposes it
 * (lib/ops/calibration-eligibility-durable.ts, scope ops.calibration.drift).
 * Structural on purpose: this module stays pure and free of database imports.
 */
export type HealthAlertCalibrationDrift = {
  /** First observation of the open drift (ISO). */
  readonly since: string;
  readonly previousStatus: string;
  readonly currentStatus: string;
  readonly failingFloors: readonly string[];
};

/**
 * The Odds API quota, as a THREE-state reading.
 *
 * The bug this type exists to prevent: `OddsCreditTruth.remaining` is null both
 * when the ledger has never recorded a reading and when the database could not
 * be read at all. `isLowQuota(null)` is false by design ("a header-less
 * response is not a zero"), so a health surface that reported the boolean
 * straight reported **"quota fine" while the database was down**. An
 * unmeasured quota must be reported as unmeasured, which needs three states,
 * not two.
 */
export type HealthAlertOddsQuota = {
  /** True only when a real reading backs the verdict. */
  readonly measurable: boolean;
  /**
   * Tri-state on purpose: null when unmeasurable. A `false` here is a claim
   * that the quota was measured and found fine; null is a claim that it was
   * not measured at all. They are not interchangeable.
   */
  readonly lowQuota: boolean | null;
  /** True when the READ failed (database unreachable/erroring) — as opposed to an empty ledger. */
  readonly readFailed: boolean;
  /** Human-readable provenance, surfaced in the alert reason. */
  readonly reason: string;
};

/**
 * Turn a credit-ledger read into a three-state quota reading.
 *
 * `lowQuotaWhenMeasured` is the caller's existing `isLowQuota(...)` verdict; it
 * is only consulted when a reading actually exists. `readFailed` is the
 * distinction that matters operationally — a failed read is a broken signal and
 * escalates the alert, while a genuinely-never-observed quota on a fresh
 * install is merely unknown and does not page anyone.
 */
export function assessOddsQuota(input: {
  readonly remaining: number | null;
  readonly readFailed: boolean;
  readonly lowQuotaWhenMeasured: boolean;
}): HealthAlertOddsQuota {
  // readFailed is checked FIRST and unconditionally. A partial read that failed
  // one of its two queries is not evidence of a healthy quota, so a remaining
  // number must never promote a failed read back to "measured and fine" — that
  // is the same silent failure one layer down.
  if (input.readFailed) {
    return {
      measurable: false,
      lowQuota: null,
      readFailed: true,
      reason:
        "quota=unreadable: the odds credit ledger could not be read (database unreachable or erroring); remaining is unknown, NOT fine",
    };
  }
  if (input.remaining === null) {
    return {
      measurable: false,
      lowQuota: null,
      readFailed: false,
      reason:
        "quota=unknown: no odds credit reading has ever been recorded; remaining is unknown, NOT fine",
    };
  }
  return {
    measurable: true,
    lowQuota: input.lowQuotaWhenMeasured,
    readFailed: false,
    reason: `quota=measured: ${input.remaining} remaining`,
  };
}

export type HealthAlertSnapshot = {
  readonly unhealthy: boolean;
  readonly reason: string;
  readonly ingestionAgeMinutes: number | null;
  readonly settlementUnavailable: boolean;
  /**
   * Open post-publish calibration drift, or null/absent when none. Optional so
   * callers that never load the marker (and older snapshots) keep compiling.
   */
  readonly calibrationDrift?: HealthAlertCalibrationDrift | null;
  /**
   * The Odds API quota reading. Optional for backward compatibility, but a
   * caller that reports quota MUST pass it — see `assessOddsQuota`.
   */
  readonly quota?: HealthAlertOddsQuota | null;
};

export type HealthAlertState = {
  readonly lastAlertAt: string | null;
  readonly lastUnhealthy: boolean;
  readonly lastReason: string | null;
};

export type HealthAlertDecision = {
  readonly shouldAlert: boolean;
  readonly reason: string;
};

export function decideHealthAlert(
  snap: HealthAlertSnapshot,
  state: HealthAlertState,
  nowMs: number = Date.now(),
): HealthAlertDecision {
  if (!snap.unhealthy) {
    return { shouldAlert: false, reason: "healthy" };
  }

  // Transition: was healthy (or never alerted) → now unhealthy
  if (!state.lastUnhealthy) {
    return { shouldAlert: true, reason: `transition: ${snap.reason}` };
  }

  // Still unhealthy — re-alert only after quiet window
  if (!state.lastAlertAt) {
    return { shouldAlert: true, reason: `first-alert: ${snap.reason}` };
  }

  const last = Date.parse(state.lastAlertAt);
  if (!Number.isFinite(last) || nowMs - last >= HEALTH_ALERT_QUIET_MS) {
    return { shouldAlert: true, reason: `still-unhealthy: ${snap.reason}` };
  }

  return {
    shouldAlert: false,
    reason: `quiet-window (${Math.round((HEALTH_ALERT_QUIET_MS - (nowMs - last)) / 60000)}m remaining)`,
  };
}

export function classifyHealthAlertSnapshot(input: {
  checks: Record<string, {
    status: string;
    ageMinutes?: number;
    /**
     * Age with the declared Neon quiet window discounted (see
     * lib/data-reliability/refresh-sla.ts). When present it is the number the
     * 90m paging threshold is applied to; `ageMinutes` stays raw for the
     * reason string. Absent means the producer did not compute it.
     */
    effectiveAgeMinutes?: number;
    detail?: string;
  }>;
  capabilities: ReadonlyArray<{ capabilityId: string; status: string; reason?: string }>;
  /** Open post-publish calibration drift marker; omit or null when none is open. */
  calibrationDrift?: HealthAlertCalibrationDrift | null;
  /** Three-state quota reading from `assessOddsQuota`; omit or null when not loaded. */
  quota?: HealthAlertOddsQuota | null;
}): HealthAlertSnapshot {
  const checkErrors = Object.entries(input.checks)
    .filter(([, c]) => c.status !== "ok")
    .map(([k, c]) => `${k}:${c.detail ?? c.status}`);

  const ingestionAge =
    typeof input.checks["ingestion"]?.ageMinutes === "number"
      ? input.checks["ingestion"].ageMinutes!
      : null;
  // The paging verdict uses the quiet-window-aware age when the producer
  // supplies one. Without this, the declared 02:30-06:30 CT gap (no refresh
  // cron runs inside it) tripped the 90m threshold and paged every night for a
  // pipeline that was on schedule. A real outage outside the window still
  // trips it, because there the effective age equals the raw age.
  const ingestionEffectiveAge =
    typeof input.checks["ingestion"]?.effectiveAgeMinutes === "number"
      ? input.checks["ingestion"].effectiveAgeMinutes!
      : ingestionAge;

  const settlement = input.capabilities.find((c) => c.capabilityId === "settlement");
  const settlementUnavailable =
    settlement?.status === "unavailable" ||
    (settlement?.reason?.toLowerCase().includes("critically behind") ?? false);

  const drift = input.calibrationDrift ?? null;
  const quota = input.quota ?? null;

  // A quota whose ledger read FAILED is a broken signal, and a broken signal
  // that the snapshot calls healthy is the silent failure: the DB ping can be
  // green while this one query is denied, timing out, or the table is missing.
  // A quota that is merely never-observed does NOT escalate — an unknown
  // reading is honest, a failed read is an outage.
  const quotaUnreadable = quota !== null && quota.readFailed === true;

  // Unhealthy if any check fails, ingestion > 90m, settlement critically behind,
  // a published calibration claim has drifted below its floors, or the odds
  // credit ledger could not be read.
  const ingestionStale = ingestionEffectiveAge !== null && ingestionEffectiveAge > 90;
  const unhealthy =
    checkErrors.length > 0 ||
    ingestionStale ||
    settlementUnavailable ||
    drift !== null ||
    quotaUnreadable;

  const parts: string[] = [];
  if (checkErrors.length) parts.push(`checks=[${checkErrors.join("; ")}]`);
  if (ingestionStale) {
    parts.push(
      ingestionEffectiveAge !== ingestionAge
        ? `ingestionAge=${ingestionAge}m (effective ${ingestionEffectiveAge}m outside the 02:30-06:30 CT quiet window)`
        : `ingestionAge=${ingestionAge}m`,
    );
  }
  if (settlementUnavailable) parts.push(`settlement=${settlement?.reason ?? "unavailable"}`);
  if (drift) {
    parts.push(
      `calibrationDrift=${drift.previousStatus}->${drift.currentStatus} since ${drift.since} floors=[${drift.failingFloors.join("; ")}]`,
    );
  }
  if (quotaUnreadable) parts.push("oddsQuota=unreadable");

  return {
    unhealthy,
    reason: parts.join(" | ") || "ok",
    ingestionAgeMinutes: ingestionAge,
    settlementUnavailable,
    calibrationDrift: drift,
    quota,
  };
}

/* ────────────────────────────────────────────────────────────────────────────
 * STATELESS ESCALATION LADDER
 *
 * WHY THIS EXISTS. `decideHealthAlert` above needs a `HealthAlertState` that
 * survives between runs. The health-alert cron is a *serverless* function: the
 * route held that state in a module-level `let`, which lives only as long as one
 * isolate. Vercel creates and discards isolates freely, so a cold start restores
 * `lastUnhealthy: false` and the very next line of `decideHealthAlert` returns
 * `transition: …` — a fresh page. During a sustained outage the cron fires 96
 * times a day and each cold isolate believes it is watching the outage begin.
 * The 4h quiet window was never enforced in production; it only ever worked in
 * the unit tests, which pass state in by hand.
 *
 * The honest fix without persistence is to stop trying to remember when we last
 * alerted and instead derive it from something already observable. Two ladders:
 *
 *   AGE LADDER — for staleness, `ingestionAgeMinutes` *is* the outage duration.
 *   Rungs at 90m (the unhealthy threshold itself), 6h, 24h, then daily. A tick
 *   alerts when it observes a higher rung than a tick one interval earlier would
 *   have, so each rung fires exactly once per outage. No memory required.
 *
 *   CLOCK LADDER — a failed `database` check or an unavailable settlement probe
 *   carries no duration, so there is nothing to ladder against. Fall back to
 *   quantised wall-clock: the first tick of each 4h UTC block. Bounded at 6/day.
 *
 * BOUND: a permanently-broken deployment pages at most ~9 times a day (3 age
 * rungs + 6 clock blocks) instead of 96, and a 24h ingestion stall pages exactly
 * 3 times. Alerting is bounded by construction rather than by remembered state.
 *
 * KNOWN LIMITATION, stated rather than hidden: a transition detected only by the
 * clock ladder waits up to 4h for the next block. In practice the failure modes
 * that matter also stall ingestion, so the age ladder fires within one tick of
 * the 90m threshold. Closing that gap properly needs durable state — the right
 * home is a `source: "health_alert"` row in `ControlEventLedger`, whose comment
 * already anticipates new sources and which carries both needed indexes. That is
 * a production-data write and therefore an owner-gated decision, not one to make
 * inside a bug fix.
 * ──────────────────────────────────────────────────────────────────────────── */

/** Cron interval for `/api/cron/health-alert` — `*​/15 * * * *` in vercel.json. */
export const HEALTH_ALERT_TICK_MINUTES = 15;

/** Wall-clock block for the no-duration fallback ladder. */
export const HEALTH_ALERT_CLOCK_BLOCK_MINUTES = 4 * 60;

/**
 * Rung index for an ingestion age. Monotonic non-decreasing in `ageMinutes`:
 * 0 below the 90m unhealthy threshold, then 90m / 6h / 24h, then one per day.
 */
export function healthAlertAgeRung(ageMinutes: number): number {
  if (!Number.isFinite(ageMinutes) || ageMinutes < 90) return 0;
  if (ageMinutes < 360) return 1;
  if (ageMinutes < 1440) return 2;
  return 2 + Math.floor(ageMinutes / 1440);
}

/** Which 4h UTC block a moment falls in. */
export function healthAlertClockRung(nowMs: number): number {
  return Math.floor(nowMs / 60_000 / HEALTH_ALERT_CLOCK_BLOCK_MINUTES);
}

/**
 * Rung index for an open calibration drift, by minutes since the marker's
 * `since`. Unlike ingestion there is no healthy band: rung 1 starts at age 0,
 * so the first tick after the marker is written crosses 0 to 1 and pages at
 * onset; then 6h, 24h, then one per day. Negative or non-finite age (clock skew,
 * unparsable `since`) is rung 0 and never fires on its own; the clock ladder
 * still covers it.
 */
export function healthAlertDriftRung(ageMinutes: number): number {
  if (!Number.isFinite(ageMinutes) || ageMinutes < 0) return 0;
  if (ageMinutes < 360) return 1;
  if (ageMinutes < 1440) return 2;
  return 2 + Math.floor(ageMinutes / 1440);
}

/** Minutes since a drift marker's `since`; null when it does not parse. */
export function calibrationDriftAgeMinutes(
  drift: HealthAlertCalibrationDrift | null | undefined,
  nowMs: number,
): number | null {
  if (!drift) return null;
  const since = Date.parse(drift.since);
  if (!Number.isFinite(since)) return null;
  return (nowMs - since) / 60_000;
}

/**
 * Stateless replacement for `decideHealthAlert`. Same shape, no `state` argument.
 *
 * Healthy snapshots never alert. An unhealthy snapshot alerts when this tick
 * crosses an age rung, or opens a new wall-clock block.
 */
export function decideHealthAlertStateless(
  snap: HealthAlertSnapshot,
  nowMs: number = Date.now(),
): HealthAlertDecision {
  if (!snap.unhealthy) {
    return { shouldAlert: false, reason: "healthy" };
  }

  const tickMs = HEALTH_ALERT_TICK_MINUTES * 60_000;
  const age = snap.ingestionAgeMinutes;

  if (age !== null) {
    const rung = healthAlertAgeRung(age);
    const prev = healthAlertAgeRung(age - HEALTH_ALERT_TICK_MINUTES);
    if (rung > prev) {
      return { shouldAlert: true, reason: `age-rung ${prev}→${rung} (${age}m): ${snap.reason}` };
    }
  }

  // DRIFT LADDER: the marker's `since` is the outage clock for a post-publish
  // calibration fall, so it ladders like ingestion age (onset, 6h, 24h, daily).
  const driftAge = calibrationDriftAgeMinutes(snap.calibrationDrift, nowMs);
  if (driftAge !== null) {
    const rung = healthAlertDriftRung(driftAge);
    const prev = healthAlertDriftRung(driftAge - HEALTH_ALERT_TICK_MINUTES);
    if (rung > prev) {
      return {
        shouldAlert: true,
        reason: `drift-rung ${prev}→${rung} (${Math.round(driftAge)}m): ${snap.reason}`,
      };
    }
  }

  const block = healthAlertClockRung(nowMs);
  if (block > healthAlertClockRung(nowMs - tickMs)) {
    return { shouldAlert: true, reason: `clock-block ${block}: ${snap.reason}` };
  }

  return { shouldAlert: false, reason: `laddered-quiet: ${snap.reason}` };
}
