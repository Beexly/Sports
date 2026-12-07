import type { Metadata } from "next";
import { cookies } from "next/headers";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { getPackageBySlug } from "@/lib/packages/catalog";
import { resolveStorefrontPackCopy } from "@/lib/packages/slate-aware-copy";
import { scrubOfferingCopy } from "@/lib/packages/copy-fence";
import { verifyPackagePurchase } from "@/lib/packages/verify-purchase";
import { verifyUnlockCookie } from "@/lib/packages/unlock-cookie";
import { auth } from "@/lib/auth";
import { getUserEntitlements } from "@/lib/entitlements";
import { checkPurchaseLedgerAccess } from "@/lib/packages/purchase-ledger";
import { loadVerifiedMemberSniperCardAsync } from "@/lib/packages/member-sniper-card-server";
import {
  WEEK12_SUNDAY_COACH_WRITEUPS,
  WEEK13_SUNDAY_COACH_WRITEUPS,
  filterWriteupsForWindowSlot,
  getActiveUpcomingWriteups,
  type CoachGameWriteup,
} from "@/lib/writeups/coach-writeup-engine";
import { PackageSuccessUnlockViewer } from "@/components/packages/package-success-unlock-viewer";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: { absolute: "Order Confirmation & Member Unlock | Galaxy Sports Edge" },
  description:
    "Instant access to your unlocked current NFL slate Sniper releases, 360 player prop projections, correlated parlay constructions, and game-by-game coach writeups.",
  robots: { index: false, follow: false },
};

interface SuccessPageProps {
  searchParams?: { [key: string]: string | string[] | undefined };
}

function firstParam(
  searchParams: { [key: string]: string | string[] | undefined } | undefined,
  keys: readonly string[],
): string | null {
  if (!searchParams) return null;
  for (const key of keys) {
    const raw = searchParams[key];
    const str = Array.isArray(raw) ? raw[0] : raw;
    if (typeof str === "string") {
      const trimmed = str.trim();
      if (trimmed && trimmed !== "{CHECKOUT_SESSION_ID}") {
        return trimmed;
      }
    }
  }
  return null;
}

const eyebrow = "font-numerals text-[11px] uppercase tracking-[0.22em]";

export default async function PackageCheckoutSuccessPage({
  searchParams,
}: SuccessPageProps) {
  const requestedSlug =
    firstParam(searchParams, ["package", "slug", "packageSlug"]) ??
    "sunday-full-slate-pack";
  const sessionId = firstParam(searchParams, ["session_id", "sessionId"]);
  const whopToken = firstParam(searchParams, ["whop_token", "token", "receipt_id"]);

  const fallbackPkg = getPackageBySlug("sunday-full-slate-pack")!;
  const rawPkg = getPackageBySlug(requestedSlug) ?? fallbackPkg;
  const cleanPkg = scrubOfferingCopy(resolveStorefrontPackCopy(rawPkg));

  let rawUnlockCookie: string | null = null;
  try {
    const cookieStore = await cookies();
    rawUnlockCookie = cookieStore.get(`gse_unlock_${cleanPkg.slug}`)?.value ?? null;
  } catch {
    rawUnlockCookie = null;
  }
  const verifiedCookie = verifyUnlockCookie(rawUnlockCookie, cleanPkg.slug);
  const cookieToken = verifiedCookie.valid ? verifiedCookie.sessionId : null;
  const effectiveSessionId =
    sessionId || (cookieToken && cookieToken.startsWith("cs_") ? cookieToken : null);
  const effectiveWhopToken =
    whopToken || (cookieToken && !cookieToken.startsWith("cs_") ? cookieToken : null);

  let initialUnlocked = false;
  try {
    const session = await auth().catch(() => null);
    const userEmail = session?.user?.email ?? null;
    const userId = session?.user?.id ?? null;

    if (userId || userEmail) {
      const [entitlements, ledger] = await Promise.all([
        userId ? getUserEntitlements(userId, userEmail).catch(() => null) : Promise.resolve(null),
        checkPurchaseLedgerAccess({
          slug: cleanPkg.slug,
          email: userEmail,
          userId,
        }).catch(() => ({ unlocked: false })),
      ]);
      if (
        ledger.unlocked ||
        entitlements?.canSeePremiumPicks ||
        entitlements?.canUseFantasyFull
      ) {
        initialUnlocked = true;
      }
    }

    if (!initialUnlocked && (effectiveSessionId || effectiveWhopToken)) {
      const verification = await verifyPackagePurchase({
        sessionId: effectiveSessionId,
        whopToken: effectiveWhopToken,
        slug: cleanPkg.slug,
        email: session?.user?.email ?? null,
        userId: session?.user?.id ?? null,
      });
      initialUnlocked = verification.authorized;
    }
  } catch {
    initialUnlocked = false;
  }

  const initialMemberSlate = initialUnlocked ? await loadVerifiedMemberSniperCardAsync(true) : null;
  let initialWriteups: CoachGameWriteup[] = [];
  if (initialUnlocked) {
    const activePool = getActiveUpcomingWriteups();
    const filtered = filterWriteupsForWindowSlot(
      activePool.length > 0 ? activePool : WEEK13_SUNDAY_COACH_WRITEUPS,
      cleanPkg.windowSlot,
    );
    const week13Fallback =
      filtered.length > 0
        ? filtered
        : filterWriteupsForWindowSlot(WEEK13_SUNDAY_COACH_WRITEUPS, cleanPkg.windowSlot);
    initialWriteups =
      week13Fallback.length > 0
        ? week13Fallback
        : filterWriteupsForWindowSlot(WEEK12_SUNDAY_COACH_WRITEUPS, cleanPkg.windowSlot);
  }

  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto w-full max-w-5xl px-4 pb-20 pt-10 sm:px-6 lg:px-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Link
            href="/packages"
            className={`${eyebrow} text-plasma transition-colors hover:text-plasma-glow`}
          >
            &lt;- Back to Pick Packages
          </Link>
          <Link
            href="/record"
            className={`${eyebrow} text-ion-2 transition-colors hover:text-plasma`}
          >
            Public Verified Record -&gt;
          </Link>
        </div>

        <header className="mt-6 border-b border-mineral pb-6">
          <p className={`${eyebrow} text-plasma`}>Galaxy Sports Edge - Member Desk</p>
          <h1 className="mt-2 font-display text-3xl text-ion-white sm:text-4xl">
            Pack Checkout &amp; Instant Member Delivery
          </h1>
          <p className="mt-2 max-w-3xl text-sm leading-6 text-ion-1">
            Selected package: <span className="font-semibold text-ion-white">{cleanPkg.title}</span>.
            Every graded play and documented pass is tracked transparently at{" "}
            <Link href="/record" className="text-plasma underline">
              /record
            </Link>
            .
          </p>
        </header>

        <PackageSuccessUnlockViewer
          packageSlug={cleanPkg.slug}
          packageTitle={cleanPkg.title}
          sessionId={sessionId}
          whopToken={whopToken}
          initialUnlocked={initialUnlocked}
          initialMemberSlate={initialMemberSlate}
          initialWriteups={initialWriteups}
        />
      </main>
      <Footer />
    </div>
  );
}
