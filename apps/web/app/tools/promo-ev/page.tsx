import Link from "next/link";
import type { Metadata } from "next";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { RiskDisclosure } from "@/components/ui/risk-disclosure";
import { Reveal } from "@/components/motion/reveal";
import { FormulaPlaque } from "@/components/tools/formula-plaque";
import { HonestyNote } from "@/components/tools/honesty-note";
import { CalculatorUpgradeCta } from "@/components/tools/calculator-upgrade-cta";
import { PromoEvClient } from "./promo-ev-client";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Promo EV & Rollover Calculator: Price Any Bonus Offer",
  description:
    "Free sportsbook and casino promotion EV calculator. Paste an offer summary to compute rollover cost, conversion value, and expected value per $100 of bonus with zero affiliate links.",
  alternates: { canonical: "/tools/promo-ev" },
};

export default function PromoEvCalculatorPage(): JSX.Element {
  return (
    <div className="flex min-h-screen w-full flex-col overflow-x-hidden bg-obsidian">
      <Nav />
      <main id="main-content" className="flex-1">
        <section className="px-4 py-16 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-3xl">
            <Reveal>
              <p className="font-mono text-xs uppercase tracking-[0.18em] text-orbital-cyan">
                <Link href="/tools" className="hover:underline">
                  Free calculators
                </Link>{" "}
                / Promo EV
              </p>
            </Reveal>
            <Reveal delay={80}>
              <h1 className="mt-4 font-display text-display-lg text-balance tracking-tight text-ion-white">
                Promo EV &amp; rollover calculator
              </h1>
            </Reveal>
            <Reveal delay={150}>
              <p className="mt-4 max-w-2xl text-base leading-7 text-ion-1">
                Headline bonus numbers hide the rollover cost. Paste a promotion
                summary to see what remains after subtracting expected book hold
                across every required playthrough pass.
              </p>
            </Reveal>
          </div>
        </section>

        <section className="px-4 pb-8 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-3xl">
            <Reveal>
              <PromoEvClient />
            </Reveal>
            <Reveal delay={80}>
              <HonestyNote className="mt-4">
                Measured default assumptions: 5.0% sports hold, 4.5% casino
                hold, 1.00 conversion on withdrawable cash, and 0.70 conversion
                on stake-not-returned bonus bets. Always read the operator&apos;s
                full terms for minimum odds and expiration windows. Zero
                affiliate links appear on this page.
              </HonestyNote>
            </Reveal>
          </div>
        </section>

        <section className="px-4 py-12 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-3xl">
            <Reveal>
              <h2 className="font-display text-2xl tracking-tight text-ion-white sm:text-3xl">
                Why larger headline bonuses often cost money
              </h2>
              <p className="mt-3 text-sm leading-6 text-ion-1">
                Each required playthrough pass exposes the bonus to the house
                margin. At a 0.70 bonus conversion and 5.0% sports hold, 14x
                rollover consumes the entire 70% value (14 * 0.05 = 0.70), and
                35x casino rollover at 4.5% hold costs 157.5% of the bonus.
              </p>
              <FormulaPlaque
                className="mt-4"
                label="Breakeven rollover"
                formula={"rolls_breakeven = conversion / hold\n                = 0.70 / 0.05 = 14x (sports)"}
              />
            </Reveal>
          </div>
        </section>

        <section className="px-4 pb-20 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-3xl">
            <Reveal>
              <div className="flex flex-wrap gap-3">
                <Link href="/tools/ev-calculator" className="btn btn-ghost">
                  EV calculator
                </Link>
                <Link href="/tools/no-vig-calculator" className="btn btn-ghost">
                  No-vig calculator
                </Link>
                <Link href="/rewards" className="btn btn-ghost">
                  Referral milestones
                </Link>
              </div>
              <CalculatorUpgradeCta className="mt-6" />
              <RiskDisclosure variant="compact" className="mt-8" />
            </Reveal>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
