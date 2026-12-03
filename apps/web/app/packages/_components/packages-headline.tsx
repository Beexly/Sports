"use client";

import { useEffect, useRef, useState } from "react";
import {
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

  useEffect(() => {
    initPostHogClient();

    const applyFlag = () => {
      const flagVal = getPostHogFeatureFlag("packages-headline-test");
      if (
        flagVal === true ||
        flagVal === "test" ||
        flagVal === "variant" ||
        flagVal === "variant-a"
      ) {
        setHeadline(VARIANT_HEADLINE);
      } else {
        setHeadline(defaultHeadline);
      }
    };

    applyFlag();
    const unsub = onPostHogFeatureFlags(applyFlag);

    if (!viewedRef.current) {
      viewedRef.current = true;
      capturePostHogMoneyEvent("packages_viewed", {
        path: "/packages",
        slate: slateLabel,
        week,
        official_play_count: officialPlayCount,
        checkout_enabled: checkoutEnabled,
      });
    }

    return () => {
      unsub();
    };
  }, [checkoutEnabled, defaultHeadline, officialPlayCount, slateLabel, week]);

  return (
    <h1 className="mt-4 max-w-3xl font-display text-4xl leading-[1.05] text-gse-white sm:text-6xl">
      {headline}
    </h1>
  );
}
