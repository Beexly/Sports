/**
 * OP-004: analytics providers must fail independently. Each provider renders
 * only when the master flag is on AND that provider's own identifier is
 * present — a missing token must never emit a malformed request (e.g. a
 * Clarity tag literally named "undefined") and must never disable a sibling
 * provider whose token IS configured. This module is pure so the gating
 * logic is unit-testable without rendering the layout component.
 */

function isPresentEnvValue(value: string | undefined): value is string {
  return typeof value === "string" && value.trim().length > 0;
}

export function isAnalyticsMasterEnabled(analyticsEnabled: string | undefined): boolean {
  return analyticsEnabled === "true";
}

export function shouldRenderCloudflareAnalytics(
  analyticsEnabled: string | undefined,
  beaconToken: string | undefined,
): boolean {
  return isAnalyticsMasterEnabled(analyticsEnabled) && isPresentEnvValue(beaconToken);
}

export function shouldRenderMicrosoftClarity(
  analyticsEnabled: string | undefined,
  clarityProjectId: string | undefined,
): boolean {
  return isAnalyticsMasterEnabled(analyticsEnabled) && isPresentEnvValue(clarityProjectId);
}

export function shouldRenderPostHogAnalytics(
  analyticsEnabled: string | undefined,
  posthogProjectKey: string | undefined,
): boolean {
  return isAnalyticsMasterEnabled(analyticsEnabled) && isPresentEnvValue(posthogProjectKey);
}

export const GA4_DEFAULT_MEASUREMENT_ID = "G-X3K91S6GFJ";

export function resolveGa4MeasurementId(envValue: string | undefined): string {
  return isPresentEnvValue(envValue) ? envValue.trim() : GA4_DEFAULT_MEASUREMENT_ID;
}

/**
 * GA4 site-wide gating: mirrors shouldInitPostHogClient so G-X3K91S6GFJ loads
 * cleanly in production unless analytics are explicitly opted out ("false") or
 * the measurement ID is blank.
 */
export function shouldRenderGa4Analytics(
  analyticsEnabled: string | undefined,
  measurementId: string | undefined,
): boolean {
  if (!isPresentEnvValue(measurementId)) return false;
  if (typeof analyticsEnabled === "string" && analyticsEnabled.trim().toLowerCase() === "false") {
    return false;
  }
  return true;
}

/**
 * CopilotKit / OpenDots Telemetry Gate (`docs/SETUP-TELEMETRY.md` & `docs.copilotkit.ai/telemetry`):
 * Telemetry is disabled whenever `DO_NOT_TRACK` is `"true"` or `"1"`, or when
 * `COPILOTKIT_TELEMETRY_DISABLED` is `"true"` or `"1"`.
 */
export function shouldEnableCopilotKitTelemetry(
  doNotTrack: string | undefined,
  copilotKitTelemetryDisabled: string | undefined,
): boolean {
  const dnt = (doNotTrack ?? "").trim().toLowerCase();
  const disabled = (copilotKitTelemetryDisabled ?? "").trim().toLowerCase();
  if (dnt === "true" || dnt === "1") {
    return false;
  }
  if (disabled === "true" || disabled === "1") {
    return false;
  }
  return true;
}
