"use client";

import React from "react";
import posthog from "posthog-js";
import {
  POSTHOG_CTA_EVENT,
  isAutomatedCrawlerOrHeadlessClient,
  resolvePostHogHost,
  resolvePostHogToken,
  sanitizePostHogCtaProps,
  sanitizePostHogFunnelProps,
  shouldInitPostHogClient,
} from "@/lib/analytics/posthog-config";
import { readStoredAttribution } from "@/lib/analytics/utm-attribution";
import { postHogClientInitialized } from "@/lib/telemetry/posthog-client";

export interface TrackedCheckoutLinkProps
  extends React.AnchorHTMLAttributes<HTMLAnchorElement> {
  readonly eventName?: string;
  readonly surface: string;
  readonly packageSlug?: string;
  readonly packageName?: string;
  readonly plan?: string;
  readonly price?: number;
  readonly week?: number;
  readonly ctaLabel: string;
}

function sendCheckoutBeacon(
  eventName: string,
  properties: Record<string, unknown>,
): void {
  if (typeof window === "undefined") return;
  if (
    isAutomatedCrawlerOrHeadlessClient(
      window.navigator?.userAgent,
      window.navigator?.webdriver,
    )
  ) {
    return;
  }

  const token = resolvePostHogToken({
    NEXT_PUBLIC_POSTHOG_KEY: process.env.NEXT_PUBLIC_POSTHOG_KEY,
    NEXT_PUBLIC_POSTHOG_PROJECT_TOKEN: process.env.NEXT_PUBLIC_POSTHOG_PROJECT_TOKEN,
  });
  if (!shouldInitPostHogClient(process.env.NEXT_PUBLIC_ANALYTICS_ENABLED, token)) {
    return;
  }

  const host = resolvePostHogHost(
    process.env.NEXT_PUBLIC_POSTHOG_HOST?.trim() || "/ingest",
  );
  const endpoint = `${host}/capture/`;
  const attribution = readStoredAttribution();
  const safeMergedProps = sanitizePostHogFunnelProps({
    ...(attribution ?? {}),
    ...properties,
  });

  let distinctId = "anonymous";
  try {
    const storedId = sessionStorage.getItem("posthog_identified_user_id");
    if (storedId) {
      distinctId = storedId;
    } else if (postHogClientInitialized()) {
      distinctId = posthog.get_distinct_id() || "anonymous";
    }
  } catch {
    if (postHogClientInitialized()) {
      try {
        distinctId = posthog.get_distinct_id() || "anonymous";
      } catch {
        distinctId = "anonymous";
      }
    }
  }

  const payload = JSON.stringify({
    api_key: token,
    event: eventName,
    distinct_id: distinctId,
    properties: {
      ...safeMergedProps,
      $current_url: window.location.href,
    },
  });

  try {
    if (typeof navigator !== "undefined" && typeof navigator.sendBeacon === "function") {
      const queued = navigator.sendBeacon(
        endpoint,
        new Blob([payload], { type: "text/plain" }),
      );
      if (queued) return;
    }
  } catch {
    // Fall through to keepalive fetch.
  }

  try {
    if (typeof fetch === "function") {
      void fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: payload,
        keepalive: true,
      }).catch(() => undefined);
    }
  } catch {
    // Analytics must never block outbound checkout navigation.
  }
}

/**
 * Non-blocking PostHog conversion CTA link.
 * Dispatches `checkout_cta_clicked` (or custom event) plus canonical `cta_clicked`
 * via `navigator.sendBeacon` (with `fetch(..., { keepalive: true })` fallback).
 */
export function TrackedCheckoutLink({
  eventName = "checkout_cta_clicked",
  surface,
  packageSlug,
  packageName,
  plan,
  price,
  week,
  ctaLabel,
  onClick,
  children,
  ...rest
}: TrackedCheckoutLinkProps): JSX.Element {
  return (
    <a
      {...rest}
      onClick={(e) => {
        const props = {
          surface,
          package_slug: packageSlug ?? null,
          package_name: packageName ?? packageSlug ?? null,
          plan: plan ?? null,
          ...(typeof price === "number" ? { price } : {}),
          ...(typeof week === "number" ? { week } : {}),
          cta_label: ctaLabel,
          destination: rest.href ?? null,
        };
        sendCheckoutBeacon(eventName, props);
        sendCheckoutBeacon(
          POSTHOG_CTA_EVENT,
          sanitizePostHogCtaProps({
            surface,
            cta_id: ctaLabel,
            destination: rest.href ?? "",
            variant: plan ?? packageSlug ?? "checkout",
          }),
        );
        if (
          eventName === "checkout_cta_clicked" &&
          typeof rest.href === "string" &&
          (rest.href.includes("/api/packages/checkout") || rest.href.includes("whop.com/checkout"))
        ) {
          sendCheckoutBeacon("checkout_started", props);
        }
        onClick?.(e);
      }}
    >
      {children}
    </a>
  );
}
