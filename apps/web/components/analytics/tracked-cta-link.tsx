"use client";

import React from "react";
import Link, { type LinkProps } from "next/link";
import { capturePostHogCtaClick } from "@/lib/telemetry/posthog-client";

export interface TrackedCtaLinkProps
  extends Omit<React.AnchorHTMLAttributes<HTMLAnchorElement>, keyof LinkProps>,
    LinkProps {
  readonly surface: string;
  readonly ctaId: string;
  readonly destination?: string;
  readonly variant?: string;
  readonly children: React.ReactNode;
}

/**
 * Thin client Link wrapper so Server Components (e.g. DoctrineBoardView,
 * CalculatorUpgradeCta) emit canonical `cta_clicked` without opting the
 * parent tree out of server rendering.
 */
export function TrackedCtaLink({
  surface,
  ctaId,
  destination,
  variant,
  onClick,
  children,
  ...rest
}: TrackedCtaLinkProps): JSX.Element {
  const dest =
    destination ?? (typeof rest.href === "string" ? rest.href : rest.href.pathname ?? "");
  return (
    <Link
      {...rest}
      onClick={(e) => {
        capturePostHogCtaClick({
          surface,
          cta_id: ctaId,
          destination: dest,
          ...(variant ? { variant } : {}),
        });
        onClick?.(e);
      }}
    >
      {children}
    </Link>
  );
}
