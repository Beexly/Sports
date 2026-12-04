import {
  POSTHOG_DEFAULT_HOST,
  resolvePostHogHost,
  resolvePostHogToken,
  sanitizePostHogFunnelProps,
  shouldInitPostHogClient,
} from "@/lib/analytics/posthog-config";

/**
 * Server-side non-blocking PostHog capture helper for NextAuth lifecycle events
 * (`member_signup`, `member_login`) and checkout webhooks (`checkout_completed`).
 * Never sends PII and never throws or blocks server handlers.
 */
export async function capturePostHogServerEvent(
  event: string,
  distinctId: string,
  properties: Record<string, unknown> = {},
  options?: { forceInTest?: boolean; timeoutMs?: number },
): Promise<void> {
  if (process.env["NODE_ENV"] === "test" && !options?.forceInTest) return;
  const cleanId = distinctId.trim();
  if (!cleanId) return;

  const token = resolvePostHogToken({
    NEXT_PUBLIC_POSTHOG_KEY: process.env["NEXT_PUBLIC_POSTHOG_KEY"],
    NEXT_PUBLIC_POSTHOG_PROJECT_TOKEN: process.env["NEXT_PUBLIC_POSTHOG_PROJECT_TOKEN"],
  });
  if (!shouldInitPostHogClient(process.env["NEXT_PUBLIC_ANALYTICS_ENABLED"], token)) {
    return;
  }

  const rawHost = resolvePostHogHost(process.env["NEXT_PUBLIC_POSTHOG_HOST"]);
  const host = rawHost.startsWith("/") ? POSTHOG_DEFAULT_HOST : rawHost;
  const safeProps = sanitizePostHogFunnelProps(properties);
  const timeoutMs = options?.timeoutMs ?? 2000;
  const signal =
    typeof AbortSignal !== "undefined" && typeof AbortSignal.timeout === "function"
      ? AbortSignal.timeout(timeoutMs)
      : undefined;

  try {
    await fetch(`${host}/capture/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        api_key: token,
        event,
        distinct_id: cleanId,
        properties: safeProps,
      }),
      ...(signal ? { signal } : {}),
    });
  } catch {
    // Observability is strictly non-blocking.
  }
}
