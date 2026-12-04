import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { RiskDisclosure } from "@/components/ui/risk-disclosure";
import { BRAND_NAME } from "@/lib/brand";
import {
  AFFILIATE_FREE_PLEDGE,
  PLEDGE_STATEMENT,
  PLEDGE_VIOLATION,
  PLEDGE_WHY,
} from "@/lib/pledge/affiliate-free";
import { jsonLdScript } from "@/lib/seo/json-ld";
import { SITE_URL } from "@/lib/seo/site-url";

const PLEDGE_DESCRIPTION =
  "Editorial Independence & Disclosed Partner Policy: subscription-first model, CI-enforced structural separation, and FTC 16 CFR Part 255 partner disclosure.";

export const metadata: Metadata = {
  title: { absolute: `${AFFILIATE_FREE_PLEDGE.policyTitle} · ${BRAND_NAME}` },
  description: PLEDGE_DESCRIPTION,
  alternates: { canonical: "/pledge" },
  openGraph: {
    title: `${AFFILIATE_FREE_PLEDGE.policyTitle} · ${BRAND_NAME}`,
    description: PLEDGE_DESCRIPTION,
    url: "/pledge",
    type: "website",
  },
  twitter: {
    card: "summary",
    title: `${AFFILIATE_FREE_PLEDGE.policyTitle} · ${BRAND_NAME}`,
    description: PLEDGE_DESCRIPTION,
  },
};

const pledgeJsonLd = {
  "@context": "https://schema.org",
  "@type": "WebPage",
  name: `${AFFILIATE_FREE_PLEDGE.policyTitle} · ${BRAND_NAME}`,
  description: PLEDGE_DESCRIPTION,
  url: `${SITE_URL}/pledge`,
};

export default function PledgePage(): JSX.Element {
  return (
    <div className="relative isolate min-h-screen bg-carbon text-ion">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: jsonLdScript(pledgeJsonLd) }}
      />
      <Nav />
      <main id="main-content" className="mx-auto flex max-w-3xl flex-col gap-10 px-4 py-12 sm:px-6 lg:px-8">
        <header className="border-b border-mineral pb-10">
          <p className="font-mono text-xs font-semibold uppercase tracking-[0.22em] text-orbital-cyan">
            Policy update · retired {AFFILIATE_FREE_PLEDGE.retiredAt} (prior pledge {AFFILIATE_FREE_PLEDGE.since})
          </p>
          <h1 className="mt-4 text-4xl font-black tracking-tight text-ion-white sm:text-5xl">
            {AFFILIATE_FREE_PLEDGE.policyTitle}.
          </h1>
          <p data-testid="pledge-statement" className="mt-5 text-base leading-7 text-ion-1">
            {PLEDGE_STATEMENT}
          </p>
        </header>

        <section>
          <h2 className="text-xl font-bold text-ion-white">What changed on {AFFILIATE_FREE_PLEDGE.retiredAt}</h2>
          <p className="mt-3 text-sm leading-6 text-ion-1">
            {BRAND_NAME} is subscription-first. Rather than maintaining a blanket
            categorical ban, approved and state-eligible partner relationships
            across sportsbooks, daily fantasy, pick&apos;em, and sports-data tools
            are permitted only when structurally separated from picks and model
            research, compliant with 21+ and US state rules, and clearly labeled
            under FTC 16 CFR Part 255. Full revenue details live on{" "}
            <Link href="/how-we-make-money" className="text-orbital-cyan underline">
              How we make money
            </Link>{" "}
            and{" "}
            <Link href="/partners" className="text-orbital-cyan underline">
              Partner standards
            </Link>
            .
          </p>
        </section>

        <section>
          <h2 className="text-xl font-bold text-ion-white">Editorial independence &amp; CI enforcement</h2>
          <p data-testid="pledge-why" className="mt-3 text-sm leading-6 text-ion-1">
            {PLEDGE_WHY} Partners cannot influence picks, model grades,
            rankings, or pass decisions. An automated CI check fails any build
            that couples prediction or ingestion code with partner or revenue
            modules.
          </p>
        </section>

        <section>
          <h2 className="text-xl font-bold text-ion-white">Compliance &amp; accountability</h2>
          <p data-testid="pledge-violation" className="mt-3 text-sm leading-6 text-ion-1">
            {PLEDGE_VIOLATION}. No violations have been published.
          </p>
        </section>

        <section className="rounded-2xl border border-mineral bg-eclipse/40 p-5">
          <p className="font-mono text-[10px] font-semibold uppercase tracking-[0.16em] text-ion-3">
            Machine-readable
          </p>
          <p className="mt-2 text-sm text-ion-1">
            Status <span className="font-numerals">{AFFILIATE_FREE_PLEDGE.status}</span> · Category{" "}
            <span className="font-numerals">{AFFILIATE_FREE_PLEDGE.category}</span>.
            Enforcement: {AFFILIATE_FREE_PLEDGE.enforcement}. JSON at{" "}
            <Link href="/api/pledge/affiliate-free" className="text-orbital-cyan underline">
              /api/pledge/affiliate-free
            </Link>
            .
          </p>
        </section>

        <RiskDisclosure variant="compact" className="text-center" />
      </main>
      <Footer />
    </div>
  );
}
