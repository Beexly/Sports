/**
 * PostHog client configuration — pure resolution + gating helpers.
 *
 * Extracted from components/observability/PostHogClientInit.tsx so the token
 * precedence, host default and init gate are unit-testable without a DOM.
 *
 * GATING DECISION (documented per the telemetry wiring task):
 * The legacy layout gate `shouldRenderPostHogAnalytics` requires
 * NEXT_PUBLIC_ANALYTICS_ENABLED === "true". That flag is unset by default in
 * this repo, which would leave PostHog dead by default even though a safe,
 * founder-provided NEXT_PUBLIC project token is embedded below. PostHog is
 * cookieless-capable and configured with person_profiles: "identified_only",
 * so the client init gate defaults ON whenever a token resolves, while still
 * honouring an EXPLICIT opt-out (NEXT_PUBLIC_ANALYTICS_ENABLED === "false").
 * The legacy `shouldRenderPostHogAnalytics` is intentionally left unchanged
 * (other providers and existing regression tests depend on its semantics).
 */

/**
 * Founder-provided default project token (PostHog project 516325, US cloud).
 * Safe to embed: NEXT_PUBLIC project API keys are write-only capture keys,
 * designed to be shipped in browser bundles.
 */
export const POSTHOG_FALLBACK_PROJECT_TOKEN =
  "phc_AohQmcGuJoe7FxGD4y4wqWoyGBoMoiaJDRxsaBMuyP2k";

/** Known 1-character typo (`Fx6D4y` vs `FxGD4y`) seen in stale env configs. */
const POSTHOG_KNOWN_TYPO_PROJECT_TOKEN =
  "phc_AohQmcGuJoe7Fx6D4y4wqWoyGBoMoiaJDRxsaBMuyP2k";

export const POSTHOG_DEFAULT_HOST = "https://us.i.posthog.com";

function trimmed(value: string | undefined): string | undefined {
  if (typeof value !== "string") return undefined;
  const t = value.trim();
  return t.length > 0 ? t : undefined;
}

/**
 * Token precedence: NEXT_PUBLIC_POSTHOG_KEY, then
 * NEXT_PUBLIC_POSTHOG_PROJECT_TOKEN, then the embedded fallback. Blank or
 * whitespace-only env values are treated as absent (never emit "undefined").
 */
export function resolvePostHogToken(env: {
  NEXT_PUBLIC_POSTHOG_KEY?: string | undefined;
  NEXT_PUBLIC_POSTHOG_PROJECT_TOKEN?: string | undefined;
}): string {
  const token =
    trimmed(env.NEXT_PUBLIC_POSTHOG_KEY) ??
    trimmed(env.NEXT_PUBLIC_POSTHOG_PROJECT_TOKEN) ??
    POSTHOG_FALLBACK_PROJECT_TOKEN;
  return token === POSTHOG_KNOWN_TYPO_PROJECT_TOKEN
    ? POSTHOG_FALLBACK_PROJECT_TOKEN
    : token;
}

/** Host override with the US-cloud default; trailing slashes are stripped. */
export function resolvePostHogHost(host: string | undefined): string {
  return (trimmed(host) ?? POSTHOG_DEFAULT_HOST).replace(/\/+$/, "");
}

/**
 * Whether the PostHog client should initialise.
 * - No (blank) token => never init.
 * - Explicit master opt-out ("false") => never init.
 * - Otherwise (flag unset, "true", or anything else) => init when a token
 *   resolves. Defaults ON with a token, unlike the legacy layout gate.
 */
export function shouldInitPostHogClient(
  analyticsEnabled: string | undefined,
  resolvedToken: string | undefined,
): boolean {
  if (!trimmed(resolvedToken)) return false;
  if (trimmed(analyticsEnabled)?.toLowerCase() === "false") return false;
  return true;
}

const AUTOMATED_CLIENT_UA_RE =
  /googlebot|bingbot|oai-searchbot|chatgpt-user|gptbot|perplexitybot|claudebot|claude-searchbot|headlesschrome|playwright|puppeteer|lighthouse|sentryuptimebot|uptimerobot|pingdom|curl\/|python-requests/i;

/**
 * Suppress PostHog capture for automated search/AI crawlers and headless QA
 * harnesses so opening crawlability never burns PostHog event or replay quota.
 */
export function isAutomatedCrawlerOrHeadlessClient(
  userAgent: string | undefined,
  webdriver?: boolean,
): boolean {
  if (webdriver === true) return true;
  const ua = trimmed(userAgent);
  if (!ua) return false;
  return AUTOMATED_CLIENT_UA_RE.test(ua);
}

/**
 * Build PostHog init options aligned with project 516325 console settings:
 * session recording enabled with masked inputs (`maskAllInputs: true`) unless
 * explicitly disabled, heatmaps/dead-clicks off, and client rate limiting on.
 */
export function buildPostHogZeroWasteInitOptions(
  host: string,
  env: {
    NEXT_PUBLIC_POSTHOG_SESSION_REPLAY_ENABLED?: string | undefined;
    NEXT_PUBLIC_POSTHOG_ERROR_TRACKING_ENABLED?: string | undefined;
  } = {},
) {
  const replayDisabled =
    trimmed(env.NEXT_PUBLIC_POSTHOG_SESSION_REPLAY_ENABLED)?.toLowerCase() === "false";
  const errorTrackingDisabled =
    trimmed(env.NEXT_PUBLIC_POSTHOG_ERROR_TRACKING_ENABLED)?.toLowerCase() === "false";
  return {
    api_host: host,
    ui_host: "https://us.posthog.com",
    person_profiles: "identified_only" as const,
    capture_pageview: "history_change" as const,
    capture_pageleave: true,
    // Prevent dynamic remote <script> injection on Mobile Safari / ITP blockers.
    disable_external_dependency_loading: true,
    disable_session_recording: replayDisabled,
    session_recording: {
      maskAllInputs: true,
    },
    capture_exceptions: errorTrackingDisabled
      ? (false as const)
      : {
          capture_unhandled_errors: true,
          capture_unhandled_rejections: true,
          capture_console_errors: false,
        },
    capture_dead_clicks: false,
    capture_heatmaps: false,
    rate_limiting: {
      events_per_second: 10,
      events_burst_limit: 50,
    },
    // First-party reverse proxy (/ingest) handles privacy-safe analytics collection.
    respect_dnt: false,
  };
}

/**
 * Canonical 9-step PostHog conversion & proof-discovery funnel (zero PII).
 * Maps landing -> live +EV preview -> sealed ledger -> calibration -> free
 * Promo EV calculator -> package selection -> checkout start -> checkout
 * completion -> member referral share.
 */
export const POSTHOG_9_FUNNEL_EVENTS = [
  "landing_viewed",
  "ev_scanner_opened",
  "record_ledger_inspected",
  "calibration_proof_viewed",
  "promo_ev_calculated",
  "package_selected",
  "checkout_initiated",
  "checkout_completed",
  "referral_reward_shared",
] as const;

export type PostHogFunnelEvent = (typeof POSTHOG_9_FUNNEL_EVENTS)[number];

export const POSTHOG_CTA_EVENT = "cta_clicked" as const;
export const POSTHOG_CTA_ALLOWED_PROP_KEYS = [
  "surface",
  "cta_id",
  "destination",
  "variant",
] as const;

const CTA_ALLOWED_SET = new Set<string>(POSTHOG_CTA_ALLOWED_PROP_KEYS);

const FORBIDDEN_PII_PROP_KEYS = new Set([
  "email",
  "phone",
  "ip",
  "ip_address",
  "name",
  "full_name",
  "address",
  "userid",
  "user_id",
]);

export function isPostHogFunnelEvent(name: string): name is PostHogFunnelEvent {
  return (POSTHOG_9_FUNNEL_EVENTS as readonly string[]).includes(name);
}

export function sanitizePostHogFunnelProps(
  raw: Readonly<Record<string, unknown>> = {},
): Record<string, string | number | boolean> {
  const clean: Record<string, string | number | boolean> = {};
  for (const [k, v] of Object.entries(raw)) {
    if (FORBIDDEN_PII_PROP_KEYS.has(k.trim().toLowerCase())) continue;
    if (typeof v === "string" || typeof v === "number" || typeof v === "boolean") {
      clean[k] = v;
    }
  }
  return clean;
}

export function sanitizePostHogCtaProps(
  raw: Readonly<Record<string, unknown>> = {},
): Record<string, string | number | boolean> {
  const clean: Record<string, string | number | boolean> = {};
  for (const [k, v] of Object.entries(raw)) {
    const keyNorm = k.trim();
    const keyLower = keyNorm.toLowerCase();
    if (FORBIDDEN_PII_PROP_KEYS.has(keyLower) || !CTA_ALLOWED_SET.has(keyNorm)) continue;
    if (typeof v === "string" || typeof v === "number" || typeof v === "boolean") {
      clean[keyNorm] = v;
    }
  }
  return clean;
}

/**
 * Resolve automatic zero-PII route-entry funnel events from a URL pathname +
 * query string (`landing_viewed`, `ev_scanner_opened`, `record_ledger_inspected`,
 * `calibration_proof_viewed`, and `checkout_completed` on Whop/Stripe return).
 */
export function resolveRouteFunnelEvents(
  pathname: string,
  search = "",
): PostHogFunnelEvent[] {
  const events: PostHogFunnelEvent[] = [];
  const cleanPath = (pathname || "/").replace(/\/+$/, "") || "/";

  if (cleanPath === "/") {
    events.push("landing_viewed");
  } else if (cleanPath === "/ev" || cleanPath.startsWith("/ev/")) {
    events.push("ev_scanner_opened");
  } else if (cleanPath === "/record") {
    events.push("record_ledger_inspected");
  } else if (cleanPath === "/calibration") {
    events.push("calibration_proof_viewed");
  } else if (
    cleanPath === "/checkout/success" ||
    cleanPath === "/packages/unlock" ||
    cleanPath === "/packages/success"
  ) {
    events.push("checkout_completed");
  }

  const params = new URLSearchParams(search.startsWith("?") ? search.slice(1) : search);
  if (
    !events.includes("checkout_completed") &&
    (params.get("checkout") === "success" ||
      params.get("status") === "completed" ||
      params.get("unlocked") === "1")
  ) {
    events.push("checkout_completed");
  }

  return events;
}

export interface RouteFunnelTracker {
  onRouteChange: (pathname: string, search?: string) => PostHogFunnelEvent[];
}

/**
 * Stateful deduplicating SPA route-funnel tracker for Next.js App Router.
 * Emits route-entry funnel events whenever `(pathname, search)` transitions to a
 * new route key, and suppresses duplicate fires on identical consecutive keys.
 */
export function createRouteFunnelTracker(
  emit: (
    event: PostHogFunnelEvent,
    props: Record<string, string | number | boolean>,
  ) => void,
): RouteFunnelTracker {
  let lastRouteKey: string | null = null;
  return {
    onRouteChange(pathname: string, search = ""): PostHogFunnelEvent[] {
      const cleanPath = (pathname || "/").replace(/\/+$/, "") || "/";
      const cleanSearch = search.startsWith("?") ? search.slice(1) : search;
      const routeKey = `${cleanPath}?${cleanSearch}`;
      if (routeKey === lastRouteKey) {
        return [];
      }
      lastRouteKey = routeKey;
      const matched = resolveRouteFunnelEvents(cleanPath, cleanSearch);
      for (const ev of matched) {
        emit(ev, { path: cleanPath });
      }
      return matched;
    },
  };
}