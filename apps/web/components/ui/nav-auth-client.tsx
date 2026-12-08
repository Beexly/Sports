"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { MobileNav } from "@/components/ui/mobile-nav";
import { TrackedCheckoutLink } from "@/components/analytics/tracked-checkout-link";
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
        <TrackedCheckoutLink
          href="/packages"
          surface="global_nav_compact"
          ctaLabel="nav_compact_get_picks"
          className="world-header-cta"
        >
          Get Picks -&gt;
        </TrackedCheckoutLink>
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
            {state?.tier === "FREE" ? (
              <TrackedCheckoutLink
                href="/packages"
                surface="global_nav_desktop"
                ctaLabel="nav_free_tier_get_todays_picks"
                className="btn btn-primary btn-sm"
              >
                Get Today&apos;s Picks
              </TrackedCheckoutLink>
            ) : (
              <Link href="/dashboard" className="btn btn-primary btn-sm">
                {`${state?.tier ?? "MEMBER"} DESK`}
              </Link>
            )}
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
            <TrackedCheckoutLink
              href="/packages"
              surface="global_nav_desktop"
              ctaLabel="nav_get_todays_picks"
              className="btn btn-primary btn-sm"
            >
              Get Today&apos;s Picks
            </TrackedCheckoutLink>
          </>
        )}
      </div>

      <MobileNav isFounder={isFounder} isSignedIn={isSignedIn} onSignOut={handleSignOut} />
    </div>
  );
}
