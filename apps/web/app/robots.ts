import type { MetadataRoute } from "next";
import { SITE_URL } from "@/lib/seo/site-url";
import { isStatsPublic } from "@/lib/launch/public-surface-gate";
import { AI_CRAWLER_USER_AGENTS } from "@/lib/seo/ai-agent-and-search-seo";

/**
 * robots.txt
 *
 * Disallows internal operator surfaces and foundation-only public dark routes.
 * Complete public products stay crawlable.
 *
 * The `/stats` disallow is gated on the SAME `isStatsPublic()` helper the
 * sitemap uses to decide whether to submit `/stats*`. Both surfaces must agree
 * in BOTH flag states: an ungated disallow means that the moment
 * STATS_PUBLIC=true the sitemap advertises five URLs robots.txt forbids, and
 * Search Console reports "Submitted URL blocked by robots.txt" for every one.
 */

const TRAINING_SCRAPER_AGENTS = [
  "CCBot",
  "GPTBot",
  "Google-Extended",
  "ClaudeBot",
  "Applebot-Extended",
  "anthropic-ai",
];

const TRAINING_SCRAPER_SET = new Set(TRAINING_SCRAPER_AGENTS);

export default function robots(): MetadataRoute.Robots {
  const baseUrl = SITE_URL;
  const disallowed = [
    "/admin",
    "/admin/",
    "/cockpit",
    "/cockpit/",
    "/api/",
    "/auth/",
    // Use RFC 9309 end-anchor `/account$` + `/account/` so `/accountability` stays crawlable.
    "/account$",
    "/account/",
    "/dashboard",
    "/dashboard/",
    "/brief",
    "/go/",
    // StatKing foundation — public only with STATS_PUBLIC=true.
    // Kept in lockstep with the sitemap's isStatsPublic() gate.
    ...(isStatsPublic() ? [] : ["/stats", "/stats/"]),
  ];

  const searchAndAnswerAgents = AI_CRAWLER_USER_AGENTS.filter(
    (agent) => !TRAINING_SCRAPER_SET.has(agent),
  );

  return {
    rules: [
      {
        userAgent: "*",
        allow: [
          "/",
          "/api/og/",
          "/api/proof/",
          "/llms.txt",
          "/llms-full.txt",
          "/.well-known/ai-plugin.json",
        ],
        disallow: disallowed,
      },
      {
        userAgent: searchAndAnswerAgents,
        allow: [
          "/",
          "/api/og/",
          "/api/proof/",
          "/llms.txt",
          "/llms-full.txt",
          "/.well-known/ai-plugin.json",
        ],
        disallow: disallowed,
      },
      {
        userAgent: TRAINING_SCRAPER_AGENTS,
        disallow: "/",
      },
    ],
    sitemap: [`${baseUrl}/sitemap.xml`],
  };
}
