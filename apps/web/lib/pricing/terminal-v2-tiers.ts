/**
 * Terminal V2 Gated Pricing Tiers ($0 Open Field / $39 ($299/yr) Pro / $79 ($599/yr) Elite).
 *
 * Gated behind NEXT_PUBLIC_TERMINAL_V2_PRICING_ENABLED === "true" (defaults false) so existing
 * live pricing phases and checkout flows remain untouched until live Stripe price_* IDs are wired.
 *
 * CTA routing (2026-12-04): no annual checkout product exists, so the view's paid-tier CTAs
 * land on the live monthly membership checkout (GSE_PRO -> plan=founding-monthly $39/mo,
 * GSE_ELITE -> plan=standard-monthly $79/mo). The annual figures below stay display-only
 * inside this default-off experiment; /packages does not read ?tier/&interval= params.
 */

export type TerminalV2TierId = "OPEN_FIELD" | "GSE_PRO" | "GSE_ELITE";
export type TerminalV2Interval = "month" | "year";

export interface TerminalV2TierSpec {
  readonly id: TerminalV2TierId;
  readonly name: string;
  readonly monthlyUsd: number;
  readonly annualUsd: number;
  readonly annualSavingsUsd: number;
  readonly effectiveMonthlyFromAnnualUsd: number;
  readonly stripeDescriptor: string;
  readonly tagline: string;
  readonly features: readonly string[];
}

export const STRIPE_AUP_SOFTWARE_DESCRIPTOR =
  "Quantitative Sports Simulation & Analytics Software - Information Publishing Only; No Wagers Accepted";

export const TERMINAL_V2_TIERS: readonly TerminalV2TierSpec[] = [
  {
    id: "OPEN_FIELD",
    name: "Open Field",
    monthlyUsd: 0,
    annualUsd: 0,
    annualSavingsUsd: 0,
    effectiveMonthlyFromAnnualUsd: 0,
    stripeDescriptor: STRIPE_AUP_SOFTWARE_DESCRIPTOR,
    tagline: "Free interactive probability tools, public /record verification, and one unlocked slate preview.",
    features: [
      "SGP Frechet-Hoeffding Hidden-Vig Calculator",
      "1 Full Game-of-the-Slate physics & matchup breakdown per slate",
      "Public recomputed /record and calibration transparency ledger",
    ],
  },
  {
    id: "GSE_PRO",
    name: "GSE Pro",
    monthlyUsd: 39,
    annualUsd: 299,
    annualSavingsUsd: 169,
    effectiveMonthlyFromAnnualUsd: 24.92,
    stripeDescriptor: STRIPE_AUP_SOFTWARE_DESCRIPTOR,
    tagline: "Full NFL, CFB, NBA, NHL, and MLS matchup boards, prop evaluations, and conserved usage projections.",
    features: [
      "4.3 Months Free on Annual ($299/yr vs $468/yr monthly)",
      "Full NFL Playoffs, 12-Team CFP, NBA, NHL, March Madness & MLS coverage",
      "Conserved target/carry/minute redistribution updates on late scratches",
      "Embedded instant browser unlock with zero checkout redirects",
    ],
  },
  {
    id: "GSE_ELITE",
    name: "GSE Elite",
    monthlyUsd: 79,
    annualUsd: 599,
    annualSavingsUsd: 349,
    effectiveMonthlyFromAnnualUsd: 49.92,
    stripeDescriptor: STRIPE_AUP_SOFTWARE_DESCRIPTOR,
    tagline: "Complete 150-MME late-swap optimizer, field-concentration evasion, and Discord/Telegram priority alerts.",
    features: [
      "4.4 Months Free on Annual ($599/yr vs $948/yr monthly)",
      "Event-driven <40s 150-MME late-swap DFS CSV exports (manual CSV upload fallback included)",
      "Field-concentration stampede evasion on late injury news",
      "Priority Discord & Telegram member sync",
    ],
  },
] as const;

export function isTerminalV2PricingEnabled(
  env: Record<string, string | undefined> = process.env,
): boolean {
  return env["NEXT_PUBLIC_TERMINAL_V2_PRICING_ENABLED"] === "true";
}

export function resolveTerminalV2StripePriceId(
  tier: Exclude<TerminalV2TierId, "OPEN_FIELD">,
  interval: TerminalV2Interval,
  env: Record<string, string | undefined> = process.env,
): string | null {
  const key =
    tier === "GSE_PRO"
      ? interval === "year"
        ? "STRIPE_V2_PRO_ANNUAL_PRICE_ID"
        : "STRIPE_V2_PRO_MONTHLY_PRICE_ID"
      : interval === "year"
        ? "STRIPE_V2_ELITE_ANNUAL_PRICE_ID"
        : "STRIPE_V2_ELITE_MONTHLY_PRICE_ID";
  const raw = env[key]?.trim();
  return raw ? raw : null;
}
