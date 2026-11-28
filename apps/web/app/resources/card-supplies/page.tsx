import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";

export const metadata: Metadata = {
  title: "Pro Card Supplies & Operator Resources | GSE",
  description:
    "Curated grading supplies, vault storage, studio desk hardware, and film study tools.",
};

import {
  buildAmazonAssociatesUrl,
  CARD_SUPPLY_ITEMS,
  CATEGORIES,
  type SupplyItem,
} from "@/lib/resources/card-supplies-catalog";

export type { SupplyItem };

export default function ResourcesCardSuppliesPage(): JSX.Element {
  return (
    <div className="relative min-h-screen w-full bg-[#0A0D14] text-[#F8FAFC]">
      <Nav />
      <main id="main-content" className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        {/* Header & Title Section (title <= 60 chars) */}
        <div className="rounded-2xl border-2 border-mineral bg-obsidian/90 p-6 sm:p-10 shadow-2xl">
          <div className="flex flex-col gap-4">
            <span className="inline-block w-fit rounded-md bg-caution/20 border border-caution/50 px-3 py-1 text-xs font-bold uppercase tracking-wider text-caution">
              OPERATOR RESOURCES &amp; DESK STACK
            </span>
            <h1 className="text-3xl font-extrabold tracking-tight text-white sm:text-4xl">
              Pro Card Supplies &amp; Operator Resources
            </h1>
            {/* One-sentence answer paragraph at top per §1E / W-72 */}
            <p className="text-base sm:text-lg leading-relaxed text-ion">
              A curated reference guide of tournament-grade grading supplies, vault cases, live breaking studio gear, and quantitative study tools used by Galaxy Sports Edge operators.
            </p>
          </div>

          {/* Prominent Affiliate Disclosure Banner per Rule R4 / §4.3 */}
          <div
            id="affiliate-disclosure"
            className="mt-6 rounded-xl border border-caution/30 bg-caution/40 p-4 text-xs sm:text-sm text-caution/90"
          >
            <p className="font-medium">
              Disclosure (#affiliate): As an Amazon Associate (tag: galaxysportse-20), Galaxy Sports Edge earns from qualifying purchases at no additional cost to you.
            </p>
          </div>
        </div>

        {/* Categories & 22 Live-Tagged Items */}
        <div className="mt-12 space-y-12">
          {CATEGORIES.map((category) => {
            const items = CARD_SUPPLY_ITEMS.filter((item) => item.category === category);
            return (
              <section key={category} className="space-y-6" aria-labelledby={`cat-${category.replace(/\s+/g, "-")}`}>
                <div className="border-b border-mineral pb-3">
                  <h2
                    id={`cat-${category.replace(/\s+/g, "-")}`}
                    className="text-2xl font-bold tracking-tight text-white"
                  >
                    {category}
                  </h2>
                  <p className="mt-1 text-sm text-ion-1">
                    Field-tested gear and verified specs for professional collectors and operators.
                  </p>
                </div>

                <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
                  {items.map((item) => {
                    const amazonUrl = buildAmazonAssociatesUrl(item.amazonQuery);
                    return (
                      <div
                        key={item.name}
                        className="flex flex-col justify-between rounded-xl border border-mineral bg-obsidian/60 p-5 hover:border-ion-2 transition-colors"
                      >
                        <div>
                          <div className="flex items-center justify-between gap-2">
                            <span className="rounded bg-titanium px-2 py-0.5 text-[11px] font-semibold text-ion-2">
                              {item.recommendedUse}
                            </span>
                          </div>
                          <h3 className="mt-3 text-lg font-semibold text-white">
                            {item.name}
                          </h3>
                          <p className="mt-2 text-sm text-ion-2 leading-relaxed">
                            {item.description}
                          </p>
                        </div>

                        <div className="mt-6 pt-4 border-t border-mineral/80">
                          <a
                            href={amazonUrl}
                            target="_blank"
                            rel="noopener noreferrer sponsored"
                            className="inline-flex w-full items-center justify-center rounded-lg border border-caution/40 bg-caution/10 px-4 py-2.5 text-sm font-semibold text-caution hover:bg-caution/20 hover:border-caution transition-colors"
                          >
                            Check Price on Amazon &rarr;
                          </a>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </section>
            );
          })}
        </div>

        {/* CTA section with >= 2 internal links to /packages and /fantasy/dfs */}
        <div className="mt-16 rounded-2xl border border-mineral bg-gradient-to-r from-eclipse to-obsidian p-8 text-center sm:p-12 shadow-xl">
          <h2 className="text-2xl font-bold text-white sm:text-3xl">
            Power Your Game Day Preparation
          </h2>
          <p className="mx-auto mt-3 max-w-2xl text-base text-ion-2">
            Combine verified operator hardware with institutional-grade football intelligence and mathematical simulation engines.
          </p>
          <div className="mt-8 flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link
              href="/packages"
              className="inline-flex items-center justify-center rounded-lg bg-caution px-6 py-3 text-sm font-bold text-obsidian hover:bg-caution transition-colors"
            >
              Galaxy Picks Storefront &rarr;
            </Link>
            <Link
              href="/fantasy/dfs"
              className="inline-flex items-center justify-center rounded-lg border-2 border-mineral-hi bg-titanium px-6 py-3 text-sm font-bold text-white hover:border-caution transition-colors"
            >
              DFS Lineup Builder &rarr;
            </Link>
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}
