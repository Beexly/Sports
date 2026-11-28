/**
 * Disclosure boundary for /api/health.
 *
 * WHY THIS EXISTS. `/api/health` is anonymous, unauthenticated and
 * `force-dynamic` — `curl https://www.galaxysportsedge.com/api/health | jq`
 * from anywhere on the internet. It returned the full operator payload:
 * `checks[].detail`, `capabilities[].reason`, `capabilityGraph` and
 * `schedulerLiveness`. Those free-text fields are a live map of the
 * deployment's money-path misconfiguration and internal failure text:
 *
 *   • "Stripe secret present; no STRIPE_*_PRICE_ID envs — checkout depends on
 *      lookup_key resolution"                      (checkout probe, degraded)
 *   • "Stripe secret present but webhook secret missing — sessions may create
 *      without entitlements"                (revenue-checkout probe, degraded)
 *      ^ that one tells an anonymous caller the ENTITLEMENT GRANT PATH IS
 *        BROKEN — i.e. that a subscription can be paid for and not delivered.
 *   • `currency probe threw: ${err.message}` — RAW upstream error text, which
 *      routinely carries the upstream URL/host of the nflverse fetch.
 *
 * And these are not confined to `capabilities[].reason`: `provenanceReasons()`
 * in @sports/epistemic-twin's `op003ToOwnEvidence` pushes each leaf `reason`
 * verbatim into the composed evidence, so every one of those strings ALSO
 * surfaced in `capabilityGraph[].reasons`. Redacting one without the other
 * would have left the leak fully open.
 *
 * The pattern was already understood one file over: `live-capability-probes.ts`
 * deliberately downgrades a DB failure to the static string
 * `"database unreachable"` *"because its message discloses the internal
 * database host/port"*, and `capability-state.ts`'s `CapabilityState.reason`
 * doc says in as many words: "NEVER interpolate errors, hostnames, connection
 * strings, or other runtime values here — this module (like /api/health) is on
 * a public, unauthenticated surface." Stripe posture and the nflverse probe
 * error simply never got that treatment. Rather than police every future probe
 * author, this module makes the WIRE the boundary: free-text never crosses it
 * for an anonymous caller, whatever a probe decides to write.
 *
 * WHAT STAYS PUBLIC, and why exactly that:
 *   • `ok`, `status`, HTTP 200/503 — the entire uptime-monitor contract
 *     (post-deploy-smoke.mjs, synthetic-monitoring-runner.mjs, Sentinel).
 *   • `deployment.sha` — already public in `/api/ops/public-surface-truth`'s
 *     anonymous branch, and launch-preflight/impeccable-probe compare against it.
 *   • `checks[].status` and `capabilities[].status` / `.evidence` — bare health
 *     enums stay public (`detail: "public"`) for `launch-preflight.mjs` and
 *     anonymous synthetic monitors. Scalar freshness timestamps (`ageMinutes`,
 *     `lastSuccessAt`, `observedAt`) are omitted on anonymous requests (S4) so
 *     unauthenticated scrapers cannot time cache refreshes, and are returned only
 *     when `?detail=full` is authenticated via `INGEST_TOKEN`, `CRON_SECRET`, or
 *     an operator session (`scripts/prod-probe.mjs`, `scripts/ops/impeccable-probe.mjs`).
 *
 * ALLOWLIST, NOT DENYLIST. Both functions rebuild the object field by field
 * from a fixed list of known-safe keys. A field added to `HealthCheck` or
 * `CapabilityState` tomorrow is therefore NOT disclosed until someone
 * deliberately adds it here — the failure mode of forgetting is silence, not a
 * leak. `delete obj.detail` would have had the opposite failure mode.
 */

import type { CapabilityState } from "./capability-state";
import type { HealthCheck } from "./live-capability-probes";

/** `HealthCheck` minus free-text `detail`; timestamps included only when `?detail=full`. */
export type PublicHealthCheck = {
  readonly status: HealthCheck["status"];
  readonly lastSuccessAt?: string;
  readonly ageMinutes?: number;
};

/** `CapabilityState` minus free-text `reason`; `observedAt` included only when `?detail=full`. */
export type PublicCapabilityState = {
  readonly capabilityId: string;
  readonly status: CapabilityState["status"];
  readonly observedAt?: string;
  readonly evidence: CapabilityState["evidence"];
};

/** Marker echoed on the response so an operator or probe can see which payload it got. */
export type HealthDisclosureLevel = "public" | "full" | "operator";

/**
 * Strip `detail` from every check. By default (`includeTimestamps: false`, S4),
 * omits `lastSuccessAt` and `ageMinutes` so anonymous callers cannot time scrapes
 * between ingest runs; `?detail=full` opts into scalar freshness fields.
 */
export function redactHealthChecks(
  checks: Readonly<Record<string, HealthCheck>>,
  options?: { readonly includeTimestamps?: boolean },
): Record<string, PublicHealthCheck> {
  const includeTimestamps = Boolean(options?.includeTimestamps);
  const out: Record<string, PublicHealthCheck> = {};
  for (const [key, check] of Object.entries(checks)) {
    out[key] = {
      status: check.status,
      ...(includeTimestamps && check.lastSuccessAt !== undefined
        ? { lastSuccessAt: check.lastSuccessAt }
        : {}),
      ...(includeTimestamps && check.ageMinutes !== undefined
        ? { ageMinutes: check.ageMinutes }
        : {}),
    };
  }
  return out;
}

/** Strip `reason` from every capability, omitting `observedAt` unless `includeTimestamps` is true. */
export function redactCapabilities(
  capabilities: readonly CapabilityState[],
  options?: { readonly includeTimestamps?: boolean },
): PublicCapabilityState[] {
  const includeTimestamps = Boolean(options?.includeTimestamps);
  return capabilities.map((capability) => ({
    capabilityId: capability.capabilityId,
    status: capability.status,
    ...(includeTimestamps ? { observedAt: capability.observedAt } : {}),
    evidence: capability.evidence,
  }));
}
