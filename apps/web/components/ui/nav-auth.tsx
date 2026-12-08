import Link from "next/link";
import Image from "next/image";
import { auth, isAdminEmail } from "@/lib/auth";
import { MobileNav } from "@/components/ui/mobile-nav";
import { TrackedCheckoutLink } from "@/components/analytics/tracked-checkout-link";
import { getReadinessGates } from "@sports/prediction-engine";

function isEnvTrue(name: string): boolean {
  return process.env[name]?.trim().toLowerCase() === "true";
}

/**
 * "Live Board" is a public trust claim. Only render when both:
 *   - LIVE_BOARD founder gate is on
 *   - canExposePublicPicks readiness gate is open
 * Otherwise hide — empty/off is honest; a green live chip while gated off is not.
 */
export function shouldShowLiveBoardChip(): boolean {
  if (!isEnvTrue("LIVE_BOARD")) return false;
  return getReadinessGates().canExposePublicPicks;
}

/**
 * NavAuth — the session-aware right rail of the Nav bar.
 */
export async function NavAuth() {
  const session = await auth().catch(() => null);
  const user = session?.user ?? null;
  const role = (user as { role?: string } | null | undefined)?.role;
  const isFounder = Boolean(user && (role === "ADMIN" || (isAdminEmail?.(user.email) ?? false)));

  return (
    <div className="nav-right">
      <div className="desktop-auth">
        {user ? (
          <Link
            href={isFounder ? "/cockpit" : "/packages"}
            className={isFounder ? "btn btn-primary btn-sm" : "btn btn-ghost btn-sm"}
            style={{ display: "inline-flex", alignItems: "center", gap: 8 }}
          >
            <span
              style={{
                display: "inline-flex",
                width: 22,
                height: 22,
                borderRadius: "50%",
                overflow: "hidden",
                background: "var(--titanium)",
              }}
            >
              {user.image ? (
                <Image
                  src={user.image}
                  alt={user.name ?? "User avatar"}
                  width={22}
                  height={22}
                  style={{ width: "100%", height: "100%", objectFit: "cover" }}
                />
              ) : (
                <span
                  style={{
                    display: "flex",
                    width: "100%",
                    height: "100%",
                    alignItems: "center",
                    justifyContent: "center",
                    color: "var(--ion-white)",
                    fontSize: 11,
                    fontWeight: 600,
                  }}
                >
                  {user.name?.[0]?.toUpperCase() ?? user.email?.[0]?.toUpperCase() ?? "U"}
                </span>
              )}
            </span>
            <span>{isFounder ? "FOUNDER · COCKPIT" : (user.name ?? user.email)}</span>
          </Link>
        ) : (
          <>
            <Link href="/auth/signin" className="btn btn-ghost btn-sm">
              Sign in
            </Link>
            <TrackedCheckoutLink
              href="/packages"
              surface="global_nav_server"
              ctaLabel="nav_get_todays_picks"
              className="btn btn-primary btn-sm"
            >
              Get Today&apos;s Picks
            </TrackedCheckoutLink>
          </>
        )}
      </div>

      <MobileNav />
    </div>
  );
}

/**
 * NavAuthFallback — shown by Suspense while NavAuth resolves auth().
 */
export function NavAuthFallback() {
  return (
    <div className="nav-right">
      <div className="desktop-auth">
        <>
          <Link href="/auth/signin" className="btn btn-ghost btn-sm">
            Sign in
          </Link>
          <TrackedCheckoutLink
            href="/packages"
            surface="global_nav_server"
            ctaLabel="nav_get_todays_picks"
            className="btn btn-primary btn-sm"
          >
            Get Today&apos;s Picks
          </TrackedCheckoutLink>
        </>
      </div>

      <MobileNav />
    </div>
  );
}
