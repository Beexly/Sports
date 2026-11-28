"use client";

/**
 * PostHog client bootstrap (WP-5 telemetry + 9-event funnel route tracker).
 *
 * Uses posthog-js via lib/telemetry/posthog-client with
 * person_profiles: "identified_only" (US cloud, project 516325). Token
 * resolution, route-funnel mapping, and the explicit opt-out gate live in
 * lib/analytics/posthog-config.
 *
 * Subscribes to Next.js App Router `usePathname()` so client-side `<Link>` and
 * `router.push()` (`history.pushState` / `replaceState`) transitions emit
 * `landing_viewed`, `ev_scanner_opened`, `record_ledger_inspected`,
 * `calibration_proof_viewed`, and `checkout_completed` with route-key
 * deduplication, without requiring a `<Suspense>` boundary in `RootLayout`.
 */

import { useEffect, useRef } from "react";
import { usePathname } from "next/navigation";
import { createRouteFunnelTracker } from "@/lib/analytics/posthog-config";
import {
  capturePostHogFunnelEvent,
  initPostHogClient,
  identifyPostHogUser,
  postHogClientInitialized,
  resetPostHogIdentity,
} from "@/lib/telemetry/posthog-client";

const identityStorageKey = "posthog_identified_user_id";

type AuthSession = {
  user?: {
    id?: string;
    email?: string | null;
    name?: string | null;
    role?: string;
  };
};

export function PostHogClientInit(): null {
  const pathname = usePathname();
  const trackerRef = useRef(
    createRouteFunnelTracker((ev, props) => {
      capturePostHogFunnelEvent(ev, props);
    }),
  );

  useEffect(() => {
    const live = initPostHogClient();
    const syncCurrentLocation = () => {
      if (typeof window === "undefined") return;
      if (!live && !postHogClientInitialized()) return;
      trackerRef.current.onRouteChange(
        window.location.pathname || "/",
        window.location.search || "",
      );
    };
    syncCurrentLocation();
    window.addEventListener("popstate", syncCurrentLocation);
    return () => {
      window.removeEventListener("popstate", syncCurrentLocation);
    };
  }, []);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const live = postHogClientInitialized() || initPostHogClient();
    if (!live) return;
    trackerRef.current.onRouteChange(
      pathname || window.location.pathname || "/",
      window.location.search || "",
    );
  }, [pathname]);

  useEffect(() => {
    let cancelled = false;

    async function identifyAuthenticatedUser() {
      try {
        const previousUserId = sessionStorage.getItem(identityStorageKey);
        const hasSessionCookie =
          typeof document !== "undefined" &&
          /(?:next-auth|authjs)\.session-token=/.test(document.cookie);
        if (!hasSessionCookie && !previousUserId) {
          return;
        }
        const response = await fetch("/api/auth/session");
        if (!response.ok) return;
        const session = (await response.json()) as AuthSession;
        const user = session.user;
        if (cancelled) return;

        if (!user?.id) {
          if (previousUserId) {
            sessionStorage.removeItem(identityStorageKey);
            resetPostHogIdentity();
          }
          return;
        }

        identifyPostHogUser(user.id, {
          role: user.role ?? undefined,
        });
        sessionStorage.setItem(identityStorageKey, user.id);
      } catch {
        // The session endpoint is best-effort for analytics and must not affect auth.
      }
    }

    void identifyAuthenticatedUser();

    return () => {
      cancelled = true;
    };
  }, []);

  return null;
}