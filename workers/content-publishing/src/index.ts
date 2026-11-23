/**
 * Content publishing worker — hard kill switch.
 *
 * The legacy auto-publisher is DISABLED. This file exists only to:
 *   - declare the INTERNAL_CALIBRATION_ONLY gate (default ON)
 *   - record refusedByInternalCalibrationGates whenever the worker is
 *     asked to publish
 *   - never write a published timestamp or flip status to PUBLISHED
 *
 * Restoring auto-publish requires explicit operator action AND flipping
 * the gate. Until then, this worker is a no-op.
 */

const CONTENT_WORKER_ENABLED = process.env["CONTENT_WORKER_ENABLED"] === "true";
const INTERNAL_CALIBRATION_ONLY = process.env["INTERNAL_CALIBRATION_ONLY"] !== "false";

interface PublishRequest {
  readonly id: string;
  readonly kind: string;
}

interface PublishResult {
  readonly id: string;
  readonly status: "REFUSED" | "QUEUED";
  readonly refusedByInternalCalibrationGates: boolean;
  readonly note: string;
}

export async function runContentPublisher(
  reqs: ReadonlyArray<PublishRequest>
): Promise<ReadonlyArray<PublishResult>> {
  if (INTERNAL_CALIBRATION_ONLY) {
    return reqs.map((r) => ({
      id: r.id,
      status: "REFUSED",
      refusedByInternalCalibrationGates: true,
      note: "INTERNAL_CALIBRATION_ONLY is on — auto-publish is disabled.",
    }));
  }
  // When the gate is OFF we still don't auto-publish from this worker;
  // we just record the request and require a separate operator action.
  return reqs.map((r) => ({
    id: r.id,
    status: "QUEUED",
    refusedByInternalCalibrationGates: false,
    note: "Queued for operator review. No automatic publish from this worker.",
  }));
}

export interface SocialFunnelDraft {
  readonly id: string;
  readonly channel: "X_GALAXYSPORTSHQ";
  readonly headline: string;
  readonly body: string;
  readonly ctaUrl: string;
  readonly draftOnly: true;
  readonly publishAllowed: false;
}

/**
 * Plain-English game-environment & Thanksgiving funnel copy templates (paywall-safe,
 * strictly draft-only until an explicit operator approves publishing).
 */
export function buildThanksgivingAndDailySocialDrafts(
  siteUrl: string = "https://www.galaxysportsedge.com",
): ReadonlyArray<SocialFunnelDraft> {
  return [
    {
      id: "mnf-cin-was-env-2026-11-23",
      channel: "X_GALAXYSPORTSHQ",
      headline: "MNF Environment Check: CIN at WAS",
      body:
        "Protection stress and indoor neutral pace point toward clean situational leverage on Monday Night Football. Free game environment notes and transparent pass discipline are live.",
      ctaUrl: `${siteUrl}/dfs`,
      draftOnly: true,
      publishAllowed: false,
    },
    {
      id: "thanksgiving-week12-5game-pack-2026-11-26",
      channel: "X_GALAXYSPORTSHQ",
      headline: "Thanksgiving Week 12 Five-Game Slate",
      body:
        "Early-access Thanksgiving pack covering GB at LAR, CHI at DET, PHI at DAL, KC at BUF, and DEN at PIT -- backed by our 30-Day Positive-CLV Pledge.",
      ctaUrl: `${siteUrl}/packages`,
      draftOnly: true,
      publishAllowed: false,
    },
  ];
}

async function main(): Promise<void> {
  if (!CONTENT_WORKER_ENABLED) {
    // eslint-disable-next-line no-console
    console.log(
      "[content-publisher] CONTENT_WORKER_ENABLED is not 'true' — worker is idle."
    );
    return;
  }
  // eslint-disable-next-line no-console
  console.log(
    INTERNAL_CALIBRATION_ONLY
      ? "[content-publisher] CONTENT_WORKER_ENABLED=true but kill switch ON — refusing all publish requests."
      : "[content-publisher] CONTENT_WORKER_ENABLED=true and kill switch OFF — queueing only, never auto-publishing."
  );
}

if (typeof require !== "undefined" && require.main === module) {
  void main();
}
