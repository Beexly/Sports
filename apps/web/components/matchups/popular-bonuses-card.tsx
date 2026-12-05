import React from "react";
import Link from "next/link";
import { HELPLINE } from "@/lib/brand";
import type { ClientPartnerBookInfo } from "@/lib/affiliate/affiliates";
import { PartnerLink } from "@/components/ui/partner-link-disclosure";

export interface PopularBonusesCardProps {
  readonly books: readonly ClientPartnerBookInfo[];
  readonly regionLabel?: string;
}

export function PopularBonusesCard({
  books,
  regionLabel = "US",
}: PopularBonusesCardProps): JSX.Element {
  return (
    <section
      aria-labelledby="popular-bonuses-heading"
      className="rounded-xl border border-mineral bg-eclipse p-6 space-y-4"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-mineral pb-3">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
            Regional Sportsbook Availability ({regionLabel})
          </p>
          <h2
            id="popular-bonuses-heading"
            className="mt-1 font-display text-xl uppercase tracking-tight text-ion-white"
          >
            Popular Partner Offers
          </h2>
        </div>
        <Link
          href="/how-we-make-money"
          className="font-mono text-[11px] text-plasma hover:text-ion-white underline"
        >
          How we make money
        </Link>
      </div>

      {books.length === 0 ? (
        <p className="text-sm leading-relaxed text-ion-1">
          Partner sportsbook promotions are currently awaiting operator activation in your
          region. Compare market lines and calculate payouts above with zero partner redirects
          until verified links are enabled.
        </p>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {books.map((book) => (
            <div
              key={book.slug}
              className="flex flex-col justify-between gap-3 rounded-lg border border-mineral bg-carbon/80 p-4"
            >
              <div>
                <div className="font-mono text-xs uppercase tracking-[0.14em] text-ion-2">
                  {book.displayName}
                </div>
                <div className="mt-1 text-base font-semibold text-ion-white">
                  {book.bonusSummary}
                </div>
                {book.partnerCode ? (
                  <div className="mt-1 font-mono text-xs text-verify">
                    Partner Code: {book.partnerCode}
                  </div>
                ) : null}
              </div>

              <PartnerLink
                href={`/go/${book.slug}`}
                target="_blank"
                rel="sponsored noopener noreferrer"
                className="inline-flex items-center justify-center rounded border border-plasma/60 bg-plasma/15 px-3 py-2 font-mono text-xs font-semibold uppercase tracking-[0.12em] text-ion-white hover:bg-plasma/25"
              >
                Visit {book.displayName}
              </PartnerLink>
            </div>
          ))}
        </div>
      )}

      <p className="border-t border-mineral pt-3 font-mono text-[11px] text-ion-2">
        21+ Gamble Responsibly. Availability varies by state. Need help? Call {HELPLINE.number} or
        visit{" "}
        <Link href="/responsible-play" className="underline hover:text-ion-white">
          Responsible Play
        </Link>
        .
      </p>
    </section>
  );
}
