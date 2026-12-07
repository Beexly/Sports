/**
 * PostHog client wiring (WP-5 telemetry).
 *
 * Uses posthog-js (not the raw /capture fetch) with:
 *  - person_profiles: "identified_only" (no anonymous person profiles)
 *  - US cloud host (project 516325)
 *  - token resolution + opt-out gating from lib/analytics/posthog-config
 *
 * The init is idempotent and strictly non-blocking: analytics must never
 * affect auth, checkout, or page rendering. Server-side renders are a no-op.
 */

import posthog from "posthog-js";
import "posthog-js/dist/posthog-recorder";
import "posthog-js/dist/exception-autocapture";
import {
  POSTHOG_CTA_EVENT,
  buildPostHogZeroWasteInitOptions,
  isAutomatedCrawlerOrHeadlessClient,
  isPostHogFunnelEvent,
  resolvePostHogHost,
  resolvePostHogToken,
  sanitizePostHogCtaProps,
  sanitizePostHogFunnelProps,
  shouldInitPostHogClient,
  type PostHogFunnelEvent,
} from "@/lib/analytics/posthog-config";

let initialized = false;

/** True once posthog-js has been initialised in this browser session. */
export function postHogClientInitialized(): boolean {
  return initialized;
}

/**
 * Initialise posthog-js exactly once. Returns true when analytics is live.
 * Safe to call from any client component effect; never throws.
 */
export function initPostHogClient(): boolean {
  if (typeof window === "undefined") return false;
  if (initialized) return true;
  if (
    isAutomatedCrawlerOrHeadlessClient(
      window.navigator?.userAgent,
      window.navigator?.webdriver,
    )
  ) {
    return false;
  }

  const token = resolvePostHogToken({
    NEXT_PUBLIC_POSTHOG_KEY: process.env.NEXT_PUBLIC_POSTHOG_KEY,
    NEXT_PUBLIC_POSTHOG_PROJECT_TOKEN: process.env.NEXT_PUBLIC_POSTHOG_PROJECT_TOKEN,
  });
  const host = resolvePostHogHost(process.env.NEXT_PUBLIC_POSTHOG_HOST?.trim() || "/ingest");
  if (!shouldInitPostHogClient(process.env.NEXT_PUBLIC_ANALYTICS_ENABLED, token)) {
    return false;
  }

  try {
    posthog.init(
      token,
      buildPostHogZeroWasteInitOptions(host, {
        NEXT_PUBLIC_POSTHOG_SESSION_REPLAY_ENABLED:
          process.env.NEXT_PUBLIC_POSTHOG_SESSION_REPLAY_ENABLED,
        NEXT_PUBLIC_POSTHOG_ERROR_TRACKING_ENABLED:
          process.env.NEXT_PUBLIC_POSTHOG_ERROR_TRACKING_ENABLED,
      }),
    );
    initialized = true;
    return true;
  } catch {
    // Observability is strictly non-blocking.
    return false;
  }
}

/** Capture an event only when the client is live; never throws. */
export function capturePostHogEvent(
  event: string,
  properties: Record<string, unknown> = {},
): void {
  if (!initialized) return;
  try {
    const safeProps = isPostHogFunnelEvent(event)
      ? sanitizePostHogFunnelProps(properties)
      : properties;
    posthog.capture(event, safeProps);
  } catch {
    // Non-blocking.
  }
}

export type PostHogMoneyEvent =
  | "packages_viewed"
  | "checkout_started"
  | "checkout_completed"
  | "member_signup"
  | "member_login";

/**
 * Validated, PII-sanitized emitter for GSE storefront money-moment events.
 * Always strips forbidden PII keys before forwarding to posthog.capture.
 */
export function capturePostHogMoneyEvent(
  event: PostHogMoneyEvent,
  properties: Record<string, unknown> = {},
): { event: PostHogMoneyEvent; properties: Record<string, string | number | boolean> } {
  const cleanProps = sanitizePostHogFunnelProps(properties);
  capturePostHogEvent(event, cleanProps);
  return { event, properties: cleanProps };
}

/**
 * Validated, zero-PII canonical CTA emitter (`cta_clicked`) restricted strictly to
 * surface, cta_id, destination, and variant.
 */
export function capturePostHogCtaClick(
  properties: Record<string, unknown> = {},
): { event: typeof POSTHOG_CTA_EVENT; properties: Record<string, string | number | boolean> } {
  const cleanProps = sanitizePostHogCtaProps(properties);
  capturePostHogEvent(POSTHOG_CTA_EVENT, cleanProps);
  return { event: POSTHOG_CTA_EVENT, properties: cleanProps };
}

/** Read a PostHog feature flag synchronously when initialized; fail-safe undefined otherwise. */
export function getPostHogFeatureFlag(flagKey: string): string | boolean | undefined {
  if (!initialized) return undefined;
  try {
    const getter = (posthog as unknown as { getFeatureFlag?: (k: string) => string | boolean | undefined })
      .getFeatureFlag;
    return typeof getter === "function" ? getter(flagKey) : undefined;
  } catch {
    return undefined;
  }
}

/** Subscribe to PostHog feature flag loads; returns an idempotent unsubscribe handle. */
export function onPostHogFeatureFlags(callback: () => void): () => void {
  if (!initialized) return () => undefined;
  try {
    const sub = (posthog as unknown as { onFeatureFlags?: (cb: () => void) => (() => void) | void })
      .onFeatureFlags;
    if (typeof sub === "function") {
      const unsub = sub(callback);
      return typeof unsub === "function" ? unsub : () => undefined;
    }
  } catch {
    // Non-blocking.
  }
  return () => undefined;
}

/**
 * Validated, PII-sanitized emitter for the 9 canonical PostHog conversion &
 * proof-discovery funnel events. Returns the sanitized payload for testability.
 */
export function capturePostHogFunnelEvent(
  event: PostHogFunnelEvent,
  properties: Record<string, unknown> = {},
): { event: PostHogFunnelEvent; properties: Record<string, string | number | boolean> } | null {
  if (!isPostHogFunnelEvent(event)) return null;
  const cleanProps = sanitizePostHogFunnelProps(properties);
  capturePostHogEvent(event, cleanProps);
  return { event, properties: cleanProps };
}

/** Identify an authenticated user (creates the person profile). */
export function identifyPostHogUser(
  userId: string,
  traits: Record<string, unknown> = {},
): void {
  if (!initialized) return;
  try {
    posthog.identify(userId, traits);
  } catch {
    // Non-blocking.
  }
}

/** Capture an exception when PostHog client is available; strictly non-blocking. */
export function capturePostHogException(
  error: unknown,
  properties: Record<string, unknown> = {},
): void {
  if (typeof window === "undefined") return;
  const live = postHogClientInitialized() || initPostHogClient();
  if (!live) return;
  try {
    const safeProps = sanitizePostHogFunnelProps(properties);
    const ph = posthog as unknown as {
      captureException?: (err: unknown, props?: Record<string, unknown>) => unknown;
    };
    if (typeof ph.captureException === "function") {
      ph.captureException(error, safeProps);
      return;
    }
    posthog.capture("$exception", {
      $exception_message: error instanceof Error ? error.message : String(error),
      $exception_type: error instanceof Error ? error.name : typeof error,
      ...safeProps,
    });
  } catch {
    // Observability is strictly non-blocking.
  }
}

/** Register first-touch super properties once per session without PII. */
export function registerPostHogSuperPropertiesOnce(
  properties: Record<string, unknown>,
): void {
  if (!initialized) return;
  try {
    const safeProps = sanitizePostHogFunnelProps(properties);
    if (Object.keys(safeProps).length === 0) return;
    const ph = posthog as unknown as {
      register_once?: (props: Record<string, unknown>) => unknown;
    };
    if (typeof ph.register_once === "function") {
      ph.register_once(safeProps);
    }
  } catch {
    // Observability is strictly non-blocking.
  }
}

/** Reset identity on sign-out so the next user is not merged. */
export function resetPostHogIdentity(): void {
  if (!initialized) return;
  try {
    posthog.reset();
  } catch {
    // Non-blocking.
  }
}