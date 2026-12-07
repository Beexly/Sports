"use client";

import { useEffect, useRef, useState } from "react";
import { useGoogleIdentityScript } from "@/lib/auth/google-gsi-client";

interface GoogleIdentitySignInProps {
  readonly clientId: string | null;
  readonly callbackUrl?: string;
  readonly autoSelect?: boolean;
}

interface NonceResponse {
  readonly enabled?: boolean;
  readonly nonce?: string | null;
  readonly authenticated?: boolean;
}

interface BffAuthResponse {
  readonly ok?: boolean;
  readonly redirectTo?: string;
  readonly error?: string;
}

/**
 * Pattern A (Backend For Frontend) Google Identity Services Sign-In + One Tap.
 * Fetches a single-use HttpOnly-cookie-bound nonce from GET /api/auth/google,
 * initializes GIS without localStorage/sessionStorage token persistence, and
 * forwards received ID token credentials to POST /api/auth/google.
 */
export function GoogleIdentitySignIn({
  clientId,
  callbackUrl,
  autoSelect = false,
}: GoogleIdentitySignInProps) {
  const buttonContainerRef = useRef<HTMLDivElement | null>(null);
  const [nonce, setNonce] = useState<string | null>(null);
  const [alreadyAuthenticated, setAlreadyAuthenticated] = useState<boolean>(false);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const isScriptLoaded = useGoogleIdentityScript();

  useEffect(() => {
    if (!clientId) {
      return;
    }
    let cancelled = false;
    fetch("/api/auth/google", {
      method: "GET",
      credentials: "same-origin",
      cache: "no-store",
    })
      .then((res) => (res.ok ? (res.json() as Promise<NonceResponse>) : null))
      .then((data) => {
        if (!cancelled && data?.enabled && typeof data.nonce === "string" && data.nonce.length > 0) {
          setAlreadyAuthenticated(Boolean(data.authenticated));
          setNonce(data.nonce);
        }
      })
      .catch(() => {
        // Classic OAuth server-action fallback remains available below.
      });

    return () => {
      cancelled = true;
    };
  }, [clientId]);

  useEffect(() => {
    if (!clientId || !nonce || !isScriptLoaded) {
      return;
    }
    const gsi = window.google?.accounts?.id;
    if (!gsi) {
      return;
    }

    let unmounted = false;

    gsi.initialize({
      client_id: clientId,
      nonce,
      auto_select: autoSelect,
      itp_support: true,
      context: "signin",
      ux_mode: "popup",
      callback: async (response) => {
        const credential = response?.credential?.trim() ?? "";
        if (!credential || unmounted) {
          return;
        }
        setIsSubmitting(true);
        setStatusError(null);
        try {
          const res = await fetch("/api/auth/google", {
            method: "POST",
            credentials: "same-origin",
            cache: "no-store",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              credential,
              ...(callbackUrl ? { callbackUrl } : {}),
            }),
          });
          const data = (await res.json().catch(() => ({}))) as BffAuthResponse;
          if (!res.ok || !data.ok) {
            setStatusError(
              data.error ?? "Google sign-in verification did not succeed. Try the redirect button below.",
            );
            setIsSubmitting(false);
            return;
          }
          window.location.assign(data.redirectTo || "/dashboard");
        } catch {
          setStatusError("Network error while verifying Google sign-in. Please retry.");
          setIsSubmitting(false);
        }
      },
    });

    const container = buttonContainerRef.current;
    if (container) {
      container.replaceChildren();
      gsi.renderButton(container, {
        theme: "filled_black",
        size: "large",
        shape: "pill",
        text: "signin_with",
        logo_alignment: "left",
        width: 320,
      });
    }

    if (!alreadyAuthenticated) {
      try {
        gsi.prompt();
      } catch {
        // One Tap prompt may be suppressed by browser cooldown or user settings.
      }
    }

    return () => {
      unmounted = true;
    };
  }, [alreadyAuthenticated, autoSelect, callbackUrl, clientId, isScriptLoaded, nonce]);

  if (!clientId) {
    return null;
  }

  return (
    <div className="mb-4" data-testid="gis-bff-panel">
      {statusError && (
        <div role="alert" className="mb-3 rounded-lg border border-alert/40 bg-alert/10 px-3 py-2">
          <p className="text-center text-xs text-alert">{statusError}</p>
        </div>
      )}
      {isSubmitting && (
        <p className="mb-2 text-center text-xs text-orbital-cyan" aria-live="polite">
          Verifying Google session...
        </p>
      )}
      <div
        ref={buttonContainerRef}
        className="flex min-h-[44px] w-full items-center justify-center"
        data-testid="gis-button-slot"
      />
    </div>
  );
}
