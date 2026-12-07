"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { MobileNav } from "@/components/ui/mobile-nav";
import { signOutWithGoogleCleanup } from "@/lib/auth/google-gsi-client";

interface WhoAmIResponse {
  readonly authenticated?: boolean;
  readonly isFounder?: boolean;
  readonly role?: string;
  readonly tier?: string;
  readonly user?: {
    readonly name?: string | null;
    readonly email?: string | null;
    readonly image?: string | null;
  } | null;
}

export function NavAuthClient({ compact = false }: { readonly compact?: boolean }) {
  const [state, setState] = useState<WhoAmIResponse | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetch("/api/auth/whoami", {
      method: "GET",
      credentials: "same-origin",
      cache: "no-store",
    })
      .then((res) => (res.ok ? (res.json() as Promise<WhoAmIResponse>) : null))
      .then((data) => {
        if (!cancelled && data) {
          setState(data);
        }
      })
      .catch(() => {
        // Keep anonymous fallback cleanly if offline/stubbed.
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const isSignedIn = Boolean(state?.authenticated && state?.user);
  const isFounder = Boolean(isSignedIn && state?.isFounder);
  const displayName =
    state?.user?.name?.trim() || state?.user?.email?.trim() || "Member";
  const handleSignOut = () => {
    void signOutWithGoogleCleanup();
  };

  if (compact) {
    if (isFounder) {
      return (
        <div className="flex items-center gap-2">
          <Link
            href="/cockpit"
            data-testid="nav-founder-cockpit"
            className="world-header-cta"
          >
            FOUNDER · COCKPIT
          </Link>
          <MobileNav isFounder={isFounder} isSignedIn={isSignedIn} onSignOut={handleSignOut} />
        </div>
      );
    }
    if (isSignedIn) {
      return (
        <div className="flex items-center gap-2">
          <Link
            href={state?.tier === "FREE" ? "/packages" : "/dashboard"}
            className="world-header-cta"
          >
            {displayName}
          </Link>
          <MobileNav isFounder={isFounder} isSignedIn={isSignedIn} onSignOut={handleSignOut} />
        </div>
      );
    }
    return (
      <div className="flex items-center gap-2">
        <Link href="/auth/signin" className="btn btn-ghost btn-sm">
          Sign in
        </Link>
        <Link href="/packages" className="world-header-cta">
          Get Picks -&gt;
        </Link>
        <MobileNav isFounder={isFounder} isSignedIn={isSignedIn} onSignOut={handleSignOut} />
      </div>
    );
  }

  return (
    <div className="nav-right">
      <div className="desktop-auth">
        {isFounder ? (
          <>
            <Link
              href="/cockpit"
              data-testid="nav-founder-cockpit"
              className="btn btn-primary btn-sm"
            >
              FOUNDER · COCKPIT
            </Link>
            <Link href="/dashboard" className="btn btn-ghost btn-sm">
              {displayName}
            </Link>
            <button
              type="button"
              onClick={handleSignOut}
              data-testid="nav-signout-button"
              className="btn btn-ghost btn-sm"
            >
              Sign out
            </button>
          </>
        ) : isSignedIn ? (
          <>
            <Link
              href={state?.tier === "FREE" ? "/packages" : "/dashboard"}
              className="btn btn-ghost btn-sm"
            >
              {displayName}
            </Link>
            <Link
              href={state?.tier === "FREE" ? "/packages" : "/dashboard"}
              className="btn btn-primary btn-sm"
            >
              {state?.tier === "FREE" ? "Get Today's Picks" : `${state?.tier ?? "MEMBER"} DESK`}
            </Link>
            <button
              type="button"
              onClick={handleSignOut}
              data-testid="nav-signout-button"
              className="btn btn-ghost btn-sm"
            >
              Sign out
            </button>
          </>
        ) : (
          <>
            <Link href="/auth/signin" className="btn btn-ghost btn-sm">
              Sign in
            </Link>
            <Link href="/packages" className="btn btn-primary btn-sm">
              Get Today&apos;s Picks
            </Link>
          </>
        )}
      </div>

      <MobileNav isFounder={isFounder} isSignedIn={isSignedIn} onSignOut={handleSignOut} />
    </div>
  );
}
