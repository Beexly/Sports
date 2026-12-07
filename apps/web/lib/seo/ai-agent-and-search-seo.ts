/**
 * Search & Discovery Metadata Module for Galaxy Sports Edge (`apps/web`).
 * Evergreen, accurate across all active slates (zero hardcoded stale-week or unbacked second-book bloat).
 */

import { PUBLIC_RECORD_AS_OF, PUBLIC_RECORD_LINE } from "@/lib/ledger/public-record";
import { SOCIAL } from "@/lib/brand";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";
import { SITE_URL } from "@/lib/seo/site-url";

export const HIGH_INTENT_SEARCH_KEYWORDS: string[] = [
  "sports betting +EV scanner",
  "PrizePicks +EV props",
  "Underdog Fantasy pick'em edge",
  "NFL sniper picks",
  "NFL predictions against the spread",
  "NFL player props",
  "DraftKings NFL DFS projections",
  "DraftKings Showdown optimizer",
  "NFL film breakdown picks",
  "NFL trench matchup analysis",
  "sportsbook odds comparison",
  "closing line value CLV tracker",
  "de-vigged sportsbook odds",
  "NFL injury matchup analysis",
  "Galaxy Sports Edge",
];

export const AI_CRAWLER_USER_AGENTS: string[] = [
  "GPTBot",
  "OAI-SearchBot",
  "ChatGPT-User",
  "PerplexityBot",
  "Perplexity-User",
  "ClaudeBot",
  "Claude-Web",
  "anthropic-ai",
  "Google-Extended",
  "Googlebot",
  "Bingbot",
  "Applebot-Extended",
  "GrokBot",
  "xAI-Bot",
  "CCBot",
];

export function buildGlobalSearchAndAiJsonLd(
  siteUrl: string = SITE_URL,
  options?: { readonly omitOrganization?: boolean; readonly omitFaq?: boolean },
) {
  const activeSlate = getActiveSlateMeta();

  const graph = [
    ...(options?.omitOrganization
      ? []
      : [
          {
            "@type": ["Organization", "OnlineBusiness", "SportsOrganization"],
            "@id": `${siteUrl}/#organization`,
            name: "Galaxy Sports Edge",
            legalName: "Galaxy Sports Network LLC",
            alternateName: ["GSE", "Galaxy Sports Edge Analytics Desk"],
            url: siteUrl,
            description:
              "Sports market data, multi-sport PrizePicks/Underdog +EV discrepancy software, ultra-selective NFL Sniper analysis (strict 3-8 official plays/week max), and DraftKings DFS lineups.",
            sameAs: [SOCIAL.x, SOCIAL.instagram],
            knowsAbout: [
              "Sportsbook +EV Discrepancy Scanning",
              "PrizePicks and Underdog Pick'em Fair Odds",
              "NFL Sniper Picks Against the Spread",
              "NFL Over/Under Totals",
              "DraftKings NFL DFS",
              "Sportsbook Odds De-Vigging",
              "Closing Line Value (CLV)",
            ],
          },
        ]),
      {
        "@type": "WebSite",
        "@id": `${siteUrl}/#website`,
        url: siteUrl,
        name: "Galaxy Sports Edge - Live Multi-Sport +EV Scanner, NFL Sniper Picks & DraftKings DFS",
        publisher: { "@id": `${siteUrl}/#organization` },
        inLanguage: "en-US",
        speakable: {
          "@type": "SpeakableSpecification",
          cssSelector: ["h1", "h2", "main p"],
        },
      },
      {
        "@type": "SoftwareApplication",
        "@id": `${siteUrl}/#application`,
        name: "Galaxy Sports Edge +EV Edge Scanner & NFL Desk",
        applicationCategory: "SportsApplication",
        operatingSystem: "Web, iOS",
        url: siteUrl,
        featureList: [
          "Live Multi-Sport +EV Discrepancy Scanner (PrizePicks & Underdog vs Sharp Consensus)",
          "Ultra-Selective NFL Sniper Card (3-8 official plays/week, XX/100 conviction)",
          "Two-Sided Sportsbook De-Vigging & Strict Divergence Quarantine",
          "DraftKings NFL Showdown & Main-Slate Cash and GPP Cores",
          "Verified 32-Team Injury & Role Redistribution Tracking",
        ],
      },
      {
        "@type": "Dataset",
        "@id": `${siteUrl}/#dataset`,
        name: "Galaxy Sports Edge Verified NFL Picks & Closing Line Value Ledger",
        description:
          `Verified public NFL settlement ledger. Official settled record, recomputed from the settlement database: ${PUBLIC_RECORD_LINE}. Settled closing line value (CLV) comparisons and calibration live at /record and /calibration.`,
        license: `${siteUrl}/terms`,
        isAccessibleForFree: true,
        dateModified: PUBLIC_RECORD_AS_OF,
        url: `${siteUrl}/record`,
        creator: { "@id": `${siteUrl}/#organization` },
        keywords: HIGH_INTENT_SEARCH_KEYWORDS,
      },
      {
        "@type": "BreadcrumbList",
        "@id": `${siteUrl}/#breadcrumbs`,
        itemListElement: [
          {
            "@type": "ListItem",
            position: 1,
            name: "Live +EV Scanner & NFL Hub",
            item: `${siteUrl}/`,
          },
          {
            "@type": "ListItem",
            position: 2,
            name: "Multi-Sport +EV & Pick'em Scanner",
            item: `${siteUrl}/ev`,
          },
          {
            "@type": "ListItem",
            position: 3,
            name: `${activeSlate.slateLabel} Sniper Card & Pricing`,
            item: `${siteUrl}/pricing`,
          },
          {
            "@type": "ListItem",
            position: 4,
            name: "DraftKings NFL DFS Lineup Suite",
            item: `${siteUrl}/fantasy/dfs`,
          },
          {
            "@type": "ListItem",
            position: 5,
            name: "Verified Settlement Ledger (/record)",
            item: `${siteUrl}/record`,
          },
        ],
      },
      ...(options?.omitFaq
        ? []
        : [
            {
              "@type": "FAQPage",
              "@id": `${siteUrl}/#faq`,
              mainEntity: [
                {
                  "@type": "Question",
                  name: "How does Galaxy Sports Edge find +EV Pick'em and sportsbook discrepancies?",
                  acceptedAnswer: {
                    "@type": "Answer",
                    text: "Galaxy Sports Edge compares live PrizePicks and Underdog lines against de-vigged sharp two-sided market consensus across NFL, NBA, NHL, and CFB, surfacing only plays whose fair win probability clears pick'em breakeven thresholds.",
                  },
                },
                {
                  "@type": "Question",
                  name: "How selective is the NFL Sniper Card?",
                  acceptedAnswer: {
                    "@type": "Answer",
                    text: "Instead of forcing volume, the Sniper desk caps official releases at 3-8 plays per week (max 1 per game) with strict divergence audits and pre-kickoff injury checks. Passed games ship with free transparent reasoning.",
                  },
                },
                {
                  "@type": "Question",
                  name: "Where can I find DraftKings NFL Showdown and Main-Slate DFS cores?",
                  acceptedAnswer: {
                    "@type": "Answer",
                    text: "Galaxy Sports Edge builds DraftKings Showdown and Sunday Classic cash cores and tournament stacks after verifying active 90-minute injury reports.",
                  },
                },
              ],
            },
          ]),
  ];

  return {
    "@context": "https://schema.org",
    "@graph": graph,
  };
}
