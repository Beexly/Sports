import Link from "next/link";
import type { Metadata } from "next";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { RiskDisclosure } from "@/components/ui/risk-disclosure";
import { Reveal } from "@/components/motion/reveal";
import { HonestyNote } from "@/components/tools/honesty-note";
import { RewardsClient } from "./rewards-client";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Referral Milestones & Credit-Back Slate Pass | Galaxy Sports Edge",
  description:
    "Double-opt-in referral milestones and contractual Credit-Back Replacement Slate Pass rules on Galaxy Sports Edge. Zero affiliate links and transparent settlement math.",
  alternates: { canonical: "/rewards" },
};

export default function RewardsPage({
  searchParams,
}: {
  searchParams?: { ref?: string };
}): JSX.Element {
  const incomingRef =
    typeof searchParams?.ref === "string" && searchParams.ref.trim().length > 0
      ? searchParams.ref.trim().slice(0, 64)
      : undefined;

  return (
    <div className="flex min-h-screen w-full flex-col overflow-x-hidden bg-obsidian">
      <Nav />
      <main id="main-content" className="flex-1">
        <section className="px-4 py-16 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-3xl">
            <Reveal>
              <p className="font-mono text-xs uppercase tracking-[0.18em] text-orbital-cyan">
                Community rewards
              </p>
            </Reveal>
            <Reveal delay={80}>
              <h1 className="mt-4 font-display text-display-lg text-balance tracking-tight text-ion-white">
                Share the free calculators. Earn verified slate passes.
              </h1>
            </Reveal>
            <Reveal delay={150}>
              <p className="mt-4 max-w-2xl text-base leading-7 text-ion-1">
                Every calculator under{" "}
                <Link href="/tools" className="text-orbital-cyan hover:underline">
                  /tools
                </Link>{" "}
                is open with no login wall. When friends verify their email for
                the Morning Market Brief through your referral link, you unlock
                extended comparison screens and single-slate passes.
              </p>
            </Reveal>
          </div>
        </section>

        <section className="px-4 pb-20 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-3xl">
            <Reveal>
              <RewardsClient initialReferredBy={incomingRef} />
            </Reveal>
            <Reveal delay={80}>
              <HonestyNote className="mt-6">
                The Credit-Back Replacement Slate Pass is a store-credit refund
                rule on settled net units (&lt;= 0.00u at published prices), not
                a prediction of future sports outcomes. All sports wagers carry
                risk of loss, and zero sportsbook affiliate links appear on
                Galaxy Sports Edge.
              </HonestyNote>
              <RiskDisclosure variant="compact" className="mt-8" />
            </Reveal>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
