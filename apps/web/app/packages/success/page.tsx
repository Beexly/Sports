import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { getPackageBySlug } from "@/lib/packages/catalog";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";
import { verifyPackagePurchase } from "@/lib/packages/verify-purchase";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: { absolute: "Purchase Confirmation & Member Unlock | Galaxy Sports Edge" },
  description:
    "Your Galaxy Sports Edge checkout confirmation. Jump directly to your unlocked NFL slate package, Sniper card, and DFS cores.",
  robots: { index: false, follow: false },
};

interface SuccessPageProps {
  searchParams: { [key: string]: string | string[] | undefined };
}

function pickParam(
  searchParams: { [key: string]: string | string[] | undefined },
  key: string,
): string | undefined {
  const val = searchParams[key];
  if (typeof val === "string" && val.trim()) return val.trim();
  if (Array.isArray(val) && typeof val[0] === "string" && val[0].trim()) return val[0].trim();
  return undefined;
}

export default async function PackageSuccessPage({
  searchParams,
}: SuccessPageProps): Promise<JSX.Element> {
  const sessionId = pickParam(searchParams, "session_id");
  const whopToken =
    pickParam(searchParams, "whop_token") ?? pickParam(searchParams, "membership_id");
  const rawSlug =
    pickParam(searchParams, "package") ??
    pickParam(searchParams, "slug") ??
    pickParam(searchParams, "pack") ??
    "sunday-full-slate-pack";

  const resolvedPkg = getPackageBySlug(rawSlug) ?? getPackageBySlug("sunday-full-slate-pack");
  const targetSlug = resolvedPkg?.slug ?? "sunday-full-slate-pack";
  const targetTitle = resolvedPkg?.title ?? "Weekly Sunday Full-Slate Pack";

  let verified = false;
  let authSource: "stripe" | "whop" | "none" = "none";
  if (sessionId || whopToken) {
    try {
      const check = await verifyPackagePurchase({
        sessionId: sessionId ?? null,
        whopToken: whopToken ?? null,
        slug: targetSlug,
      });
      verified = check.authorized;
      authSource = check.authSource;
    } catch {
      verified = false;
    }
  }

  const unlockParams = new URLSearchParams();
  if (sessionId) unlockParams.set("session_id", sessionId);
  if (whopToken) unlockParams.set("whop_token", whopToken);
  const queryStr = unlockParams.toString();
  const packageHref = `/packages/${encodeURIComponent(targetSlug)}${queryStr ? `?${queryStr}` : ""}`;
  const activeSlate = getActiveSlateMeta();

  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-3xl px-4 py-16 sm:px-6">
        <div
          data-testid="package-checkout-success"
          className="border border-verify/50 bg-eclipse p-6 sm:p-10"
        >
          <p className="font-numerals text-[11px] uppercase tracking-[0.22em] text-verify">
            {verified
              ? `Access Verified (${authSource.toUpperCase()})`
              : "Checkout Return Received"}
          </p>
          <h1 className="mt-3 font-display text-3xl text-ion-white sm:text-4xl">
            {verified ? "Your package is unlocked" : "Confirming your package access"}
          </h1>
          <p className="mt-4 text-base leading-7 text-ion-1">
            {verified
              ? `Your receipt for ${targetTitle} (${activeSlate.slateLabel}) is verified. Open your package page below to view the full game breakdown, 360 props board, correlated SGPs, and DraftKings DFS lineups.`
              : `Thank you for completing checkout for ${targetTitle}. Continue to your package page with your receipt attached to finish verification and reveal your unlocked board.`}
          </p>

          {sessionId ? (
            <div className="mt-5 border border-mineral bg-obsidian p-4 font-mono text-xs text-ion-1">
              Receipt Session ID:{" "}
              <span className="break-all text-ion-white">{sessionId}</span>
            </div>
          ) : null}

          <div className="mt-8 flex flex-wrap gap-3">
            <Link
              href={packageHref}
              data-testid="open-unlocked-package-cta"
              className="inline-flex min-h-[46px] items-center justify-center bg-plasma px-6 py-3 font-numerals text-xs font-bold uppercase tracking-[0.16em] text-plasma-ink transition-colors hover:bg-plasma-glow"
            >
              Open {targetTitle} -&gt;
            </Link>
            <Link
              href="/picks"
              className="inline-flex min-h-[46px] items-center justify-center border border-mineral-hi px-5 py-3 font-numerals text-xs uppercase tracking-[0.16em] text-ion-white transition-colors hover:border-plasma"
            >
              Sniper Card
            </Link>
            <Link
              href="/fantasy/dfs"
              className="inline-flex min-h-[46px] items-center justify-center border border-mineral-hi px-5 py-3 font-numerals text-xs uppercase tracking-[0.16em] text-ion-white transition-colors hover:border-plasma"
            >
              DFS Lineups
            </Link>
            <Link
              href="/packages"
              className="inline-flex min-h-[46px] items-center justify-center border border-mineral px-5 py-3 font-numerals text-xs uppercase tracking-[0.16em] text-ion-2 transition-colors hover:text-ion-white"
            >
              All Packages
            </Link>
          </div>
        </div>

        <section className="mt-8 border border-mineral bg-eclipse p-6 text-center">
          <h2 className="font-display text-lg text-ion-white">Need help with your receipt?</h2>
          <p className="mt-2 text-sm text-ion-1">
            Email{" "}
            <a
              href="mailto:support@galaxysportsedge.com"
              className="text-plasma underline"
            >
              support@galaxysportsedge.com
            </a>{" "}
            with your Stripe session ID or Whop membership token for immediate assistance.
          </p>
        </section>
      </main>
      <Footer />
    </div>
  );
}
