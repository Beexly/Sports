import Link from "next/link";
import type { Metadata } from "next";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { RiskDisclosure } from "@/components/ui/risk-disclosure";
import { Reveal } from "@/components/motion/reveal";
import {
  CREDIT_BACK_POLICY_COPY,
  FTC_REFERRAL_DISCLOSURE,
} from "@/lib/rewards/referral-ladder";
import { RewardsClient } from "./rewards-client";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: { absolute: "Referral Ladder & Credit-Back Slate Pass Terms | Galaxy Sports Edge" },
  description:
    "Invite verified friends through the Galaxy Sports Edge referral ladder and review objective Credit-Back Replacement Slate Pass settlement terms and FTC 16 CFR 255 disclosures.",
  alternates: { canonical: "/rewards" },
};

interface RewardsPageProps {
  readonly searchParams?: {
    readonly ref?: string;
    readonly token?: string;
  };
}

export default function RewardsPage({ searchParams }: RewardsPageProps): JSX.Element {
  const initialRefCode =
    typeof searchParams?.ref === "string" ? searchParams.ref.trim().slice(0, 64) : "";
  const initialVerifyToken =
    typeof searchParams?.token === "string" ? searchParams.token : "";

  return (
    <div className="flex min-h-screen w-full flex-col overflow-x-hidden bg-obsidian">
      <Nav />
      <main id="main-content" className="flex-1">
        <section className="px-4 py-16 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-5xl">
            <Reveal>
              <p className="font-mono text-xs uppercase tracking-[0.18em] text-orbital-cyan">
                Member Rewards &amp; Store Credit Terms
              </p>
            </Reveal>
            <Reveal delay={80}>
              <h1 className="mt-4 font-display text-display-lg text-balance tracking-tight text-ion-white">
                Referral ladder and credit-back slate policy
              </h1>
            </Reveal>
            <Reveal delay={150}>
              <p className="mt-4 max-w-3xl text-base leading-7 text-ion-1">
                Earn slate credits and Door 1 upgrade credits as friends complete verified
                double-opt-in enrollment, or review the exact settlement arithmetic behind our
                Credit-Back Replacement Slate Pass.
              </p>
            </Reveal>
          </div>
        </section>

        <section className="px-4 pb-12 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-5xl">
            <RewardsClient
              initialRefCode={initialRefCode}
              initialReferredBy={initialRefCode || undefined}
              initialVerifyToken={initialVerifyToken}
            />
          </div>
        </section>

        {/* Credit-Back Replacement Slate Pass Contractual Terms */}
        <section
          aria-labelledby="credit-back-terms-heading"
          className="px-4 py-12 sm:px-6 lg:px-8"
        >
          <div className="mx-auto max-w-5xl">
            <div className="surface-card border border-orbital-cyan/30 p-6 sm:p-8">
              <p className="font-mono text-xs uppercase tracking-[0.18em] text-orbital-cyan">
                Contractual Store-Credit Terms
              </p>
              <h2
                id="credit-back-terms-heading"
                className="mt-2 font-display text-2xl text-ion-white sm:text-3xl"
              >
                {CREDIT_BACK_POLICY_COPY.headline}
              </h2>
              <p className="mt-4 text-sm leading-6 text-ion-1">
                {CREDIT_BACK_POLICY_COPY.summary}
              </p>
              <div className="mt-6 grid gap-4 sm:grid-cols-3">
                <div className="rounded-lg border border-mineral bg-carbon/50 p-4">
                  <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-ion-2">
                    Settlement Trigger
                  </p>
                  <p className="mt-1 text-lg font-semibold text-ion-white">
                    Net &lt;= 0.00u (flat 1u)
                  </p>
                </div>
                <div className="rounded-lg border border-mineral bg-carbon/50 p-4">
                  <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-ion-2">
                    Option A: Replacement Credit
                  </p>
                  <p className="mt-1 text-lg font-semibold text-ion-white">
                    100% Next Slate Credit
                  </p>
                </div>
                <div className="rounded-lg border border-mineral bg-carbon/50 p-4">
                  <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-ion-2">
                    Option B: Door 1 Upgrade
                  </p>
                  <p className="mt-1 text-lg font-semibold text-ion-white">
                    $35 Season Pass Credit
                  </p>
                </div>
              </div>
              <p className="mt-5 text-xs leading-5 text-ion-2">
                {CREDIT_BACK_POLICY_COPY.disclaimer}
              </p>
              <div className="mt-6 flex flex-wrap gap-3">
                <Link href="/packages" className="btn btn-primary">
                  View Slate Packs &amp; Door 1
                </Link>
                <Link href="/tools/promo-ev" className="btn btn-ghost">
                  Open Free Promo EV Calculator
                </Link>
              </div>
            </div>
          </div>
        </section>

        <section className="px-4 pb-20 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-5xl space-y-4">
            <p className="text-xs leading-5 text-ion-2">{FTC_REFERRAL_DISCLOSURE}</p>
            <RiskDisclosure variant="compact" />
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
