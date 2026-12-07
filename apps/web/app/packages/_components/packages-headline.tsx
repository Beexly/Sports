"use client";

import { useEffect, useRef, useState } from "react";
import {
  capturePostHogEvent,
  capturePostHogMoneyEvent,
  getPostHogFeatureFlag,
  initPostHogClient,
  onPostHogFeatureFlags,
} from "@/lib/telemetry/posthog-client";

export interface PackagesHeadlineProps {
  readonly defaultHeadline: string;
  readonly slateLabel: string;
  readonly week: number;
  readonly officialPlayCount: number;
  readonly checkoutEnabled: boolean;
}

const VARIANT_HEADLINE = "One verified standard. Two clear ways in.";

export function PackagesHeadline({
  defaultHeadline,
  slateLabel,
  week,
  officialPlayCount,
  checkoutEnabled,
}: PackagesHeadlineProps): JSX.Element {
  const [headline, setHeadline] = useState(defaultHeadline);
  const viewedRef = useRef(false);
  const exposedVariantRef = useRef<string | null>(null);

  useEffect(() => {
    initPostHogClient();

    const resolveVariant = (flagVal: string | boolean | undefined): "variant" | "control" =>
      flagVal === true || flagVal === "test" || flagVal === "variant" || flagVal === "variant-a"
        ? "variant"
        : "control";

    const applyFlag = () => {
      const flagVal = getPostHogFeatureFlag("packages-headline-test");
      const variant = resolveVariant(flagVal);
      setHeadline(variant === "variant" ? VARIANT_HEADLINE : defaultHeadline);
      if (flagVal !== undefined && exposedVariantRef.current !== variant) {
        exposedVariantRef.current = variant;
        capturePostHogEvent("experiment_headline_exposed", {
          experiment_key: "packages-headline-test",
          variant,
          path: "/packages",
          slate: slateLabel,
          week,
        });
      }
    };

    applyFlag();
    const unsub = onPostHogFeatureFlags(applyFlag);

    if (!viewedRef.current) {
      viewedRef.current = true;
      const initialVariant = resolveVariant(getPostHogFeatureFlag("packages-headline-test"));
      capturePostHogMoneyEvent("packages_viewed", {
        path: "/packages",
        slate: slateLabel,
        week,
        official_play_count: officialPlayCount,
        checkout_enabled: checkoutEnabled,
        headline_variant: initialVariant,
      });
    }

    return () => {
      unsub();
    };
  }, [checkoutEnabled, defaultHeadline, officialPlayCount, slateLabel, week]);

  return (
    <h1 className="mt-4 max-w-3xl text-balance font-display text-4xl leading-[1.02] tracking-[-0.02em] text-ion-white sm:text-6xl">
      {headline}
    </h1>
  );
}
