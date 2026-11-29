"use client";

/**
 * PostHog client bootstrap (WP-5 telemetry).
 *
 * Uses posthog-js via lib/telemetry/posthog-client with
 * person_profiles: "identified_only" (US cloud, project 516325). Token
 * resolution and the explicit opt-out gate live in lib/analytics/posthog-config
 * so they are unit-testable without a DOM.
 *
 * Identity: authenticated users are identified from /api/auth/session so
 * person profiles exist only for identified users. Sign-out resets identity.
 * Everything here is strictly non-blocking for auth and rendering.
 */

import { useEffect } from "react";
import {
  initPostHogClient,
  identifyPostHogUser,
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
  useEffect(() => {
    let cancelled = false;

    // posthog-js captures initial + History API SPA $pageview events (capture_pageview: "history_change").
    const clientReady = initPostHogClient();
    if (!clientReady) {
      return;
    }

    async function identifyAuthenticatedUser() {
      let previousUserId: string | null = null;
      try {
        previousUserId = sessionStorage.getItem(identityStorageKey);
      } catch {
        previousUserId = null;
      }

      try {
        // Session cookies are HttpOnly, so query /api/auth/session directly on mount.
        const response = await fetch("/api/auth/session", {
          credentials: "same-origin",
          cache: "no-store",
        });
        if (!response.ok) return;
        const session = (await response.json()) as AuthSession | null;
        const user = session?.user;
        if (cancelled) return;

        if (!user?.id) {
          if (previousUserId) {
            try {
              sessionStorage.removeItem(identityStorageKey);
            } catch {
              // Ignore restricted storage environments.
            }
            resetPostHogIdentity();
          }
          return;
        }

        identifyPostHogUser(user.id, {
          role: user.role ?? undefined,
        });
        try {
          sessionStorage.setItem(identityStorageKey, user.id);
        } catch {
          // Ignore restricted storage environments.
        }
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