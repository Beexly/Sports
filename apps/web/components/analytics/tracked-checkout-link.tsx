"use client";

import React from "react";
import { capturePostHogEvent } from "@/lib/telemetry/posthog-client";

export interface TrackedCheckoutLinkProps
  extends React.AnchorHTMLAttributes<HTMLAnchorElement> {
  readonly eventName?: string;
  readonly surface: string;
  readonly packageSlug?: string;
  readonly plan?: string;
  readonly ctaLabel: string;
}

/**
 * Non-blocking PostHog conversion CTA link.
 * Captures `checkout_cta_clicked` (or custom event) before standard browser navigation
 * so funnel drop-off between `/`, `/packages`, `/ev`, and Whop checkout is visible in PostHog.
 */
export function TrackedCheckoutLink({
  eventName = "checkout_cta_clicked",
  surface,
  packageSlug,
  plan,
  ctaLabel,
  onClick,
  children,
  ...rest
}: TrackedCheckoutLinkProps): JSX.Element {
  return (
    <a
      {...rest}
      onClick={(e) => {
        capturePostHogEvent(eventName, {
          surface,
          package_slug: packageSlug ?? null,
          plan: plan ?? null,
          cta_label: ctaLabel,
          destination: rest.href ?? null,
        });
        onClick?.(e);
      }}
    >
      {children}
    </a>
  );
}
