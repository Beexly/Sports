"use client";

import { useEffect, useState } from "react";

export const GSI_CLIENT_SRC = "https://accounts.google.com/gsi/client";

export interface GoogleCredentialResponse {
  readonly credential?: string;
  readonly select_by?: string;
  readonly clientId?: string;
}

export interface GooglePromptMomentNotification {
  isNotDisplayed(): boolean;
  getNotDisplayedReason(): string;
  isSkippedMoment(): boolean;
  getSkippedReason(): string;
  isDismissedMoment(): boolean;
  getDismissedReason(): string;
}

export interface GoogleAccountsIdApi {
  initialize(config: {
    readonly client_id: string;
    readonly callback: (response: GoogleCredentialResponse) => void;
    readonly nonce?: string;
    readonly auto_select?: boolean;
    readonly cancel_on_tap_outside?: boolean;
    readonly context?: "signin" | "signup" | "use";
    readonly ux_mode?: "popup" | "redirect";
    readonly itp_support?: boolean;
  }): void;
  renderButton(
    parent: HTMLElement,
    options: {
      readonly theme?: "outline" | "filled_blue" | "filled_black";
      readonly size?: "large" | "medium" | "small";
      readonly type?: "standard" | "icon";
      readonly shape?: "rectangular" | "pill" | "circle" | "square";
      readonly text?: "signin_with" | "signup_with" | "continue_with" | "signin";
      readonly logo_alignment?: "left" | "center";
      readonly width?: number | string;
    },
  ): void;
  prompt(listener?: (notification: GooglePromptMomentNotification) => void): void;
  cancel(): void;
  disableAutoSelect(): void;
  revoke(hint: string, callback?: (done: { successful: boolean; error?: string }) => void): void;
}

declare global {
  interface Window {
    google?: {
      readonly accounts?: {
        readonly id?: GoogleAccountsIdApi;
      };
    };
  }
}

/**
 * Deterministically loads the Google Identity Services (GIS) SDK via onload
 * event listeners rather than setInterval polling or deprecated gapi.auth2.
 */
export function useGoogleIdentityScript(): boolean {
  const [isLoaded, setIsLoaded] = useState<boolean>(() =>
    typeof window !== "undefined" ? Boolean(window.google?.accounts?.id) : false,
  );

  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }
    if (window.google?.accounts?.id) {
      setIsLoaded(true);
      return;
    }

    const onLoad = () => {
      setIsLoaded(true);
    };

    const existingScript = document.querySelector<HTMLScriptElement>(
      `script[src="${GSI_CLIENT_SRC}"]`,
    );
    if (existingScript) {
      if (existingScript.dataset["gsiLoaded"] === "true") {
        setIsLoaded(true);
        return;
      }
      existingScript.addEventListener("load", onLoad);
      return () => {
        existingScript.removeEventListener("load", onLoad);
      };
    }

    const script = document.createElement("script");
    script.src = GSI_CLIENT_SRC;
    script.async = true;
    script.defer = true;
    const handleNewLoad = () => {
      script.dataset["gsiLoaded"] = "true";
      onLoad();
    };
    script.addEventListener("load", handleNewLoad);
    document.head.appendChild(script);

    return () => {
      script.removeEventListener("load", handleNewLoad);
    };
  }, []);

  return isLoaded;
}

export function disableGoogleAutoSelect(): void {
  if (typeof window === "undefined") {
    return;
  }
  window.google?.accounts?.id?.disableAutoSelect();
}

export async function signOutWithGoogleCleanup(
  redirectTo = "/auth/signin?signedOut=1",
): Promise<void> {
  disableGoogleAutoSelect();
  try {
    await fetch("/api/auth/logout", {
      method: "POST",
      credentials: "same-origin",
      cache: "no-store",
    });
  } catch {
    // Proceed to sign-in surface even if network teardown was interrupted.
  }
  if (typeof window !== "undefined") {
    window.location.assign(redirectTo);
  }
}
