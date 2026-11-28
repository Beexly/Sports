import Link from "next/link";
import type { Metadata } from "next";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { RiskDisclosure } from "@/components/ui/risk-disclosure";
import { Reveal } from "@/components/motion/reveal";
import { FormulaPlaque } from "@/components/tools/formula-plaque";
import { HonestyNote } from "@/components/tools/honesty-note";
import { CalculatorUpgradeCta } from "@/components/tools/calculator-upgrade-cta";
import { PROMO_EV_FORMULAS } from "@/lib/tools/promo-ev";
import { PromoEvCalculatorClient, PromoEvClient } from "./promo-ev-client";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Promo EV Calculator: Bonus Bets, Profit Boosts & Rollover",
  description:
    "Free deterministic promo expected-value calculator for Bonus Bets (SNR), Profit Boosts, Second-Chance bets, Deposit Match rollovers, and pasted offer summaries. No account, no paywall, no affiliate links.",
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
                Promo EV calculator
              </h1>
            </Reveal>
            <Reveal delay={150}>
              <p className="mt-4 max-w-2xl text-base leading-7 text-ion-1">
                Sportsbook promos carry different rules: stake-not-returned bonus
                bets, capped profit boosts, bonus-bet refunds on loss, and
                rollover handle requirements. Switch between all four modes or
                paste an offer summary below to see exact expected cash value and
                the formula behind it.
              </p>
            </Reveal>
          </div>
        </section>

        <section className="px-4 pb-8 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-3xl space-y-6">
            <Reveal>
              <PromoEvCalculatorClient />
            </Reveal>
            <Reveal delay={60}>
              <PromoEvClient />
            </Reveal>
            <Reveal delay={80}>
              <HonestyNote className="mt-4">
                Promo arithmetic is deterministic on the odds, fair probability,
                and hold drag inputs you provide. This page carries zero
                sportsbook affiliate links and zero paywalls.
              </HonestyNote>
            </Reveal>
          </div>
        </section>

        <section className="px-4 py-12 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-3xl space-y-6">
            <Reveal>
              <h2 className="font-display text-2xl tracking-tight text-ion-white sm:text-3xl">
                How each promo is computed
              </h2>
            </Reveal>
            <FormulaPlaque
              label="1. Bonus Bet (Stake Not Returned / SNR)"
              formula={PROMO_EV_FORMULAS.bonusBetSnr}
            />
            <FormulaPlaque
              label="2. Profit Boost"
              formula={PROMO_EV_FORMULAS.profitBoost}
            />
            <FormulaPlaque
              label="3. Second-Chance / No-Sweat Bet"
              formula={PROMO_EV_FORMULAS.secondChance}
            />
            <FormulaPlaque
              label="4. Deposit Match with Rollover"
              formula={PROMO_EV_FORMULAS.depositMatch}
            />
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
                <Link href="/tools/parlay-calculator" className="btn btn-ghost">
                  Parlay calculator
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
