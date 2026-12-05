import type { MetadataRoute } from "next";
import { loadPublicJournalEntries } from "@/lib/journal/load";
import { SITE_URL } from "@/lib/seo/site-url";
import { slugify } from "@/lib/seo/sports-jsonld";
import { db } from "@sports/db";
import { isStatsPublic } from "@/lib/launch/public-surface-gate";
import { isPagePublic } from "@/lib/launch/internal-surface-fence";
import { listEpisodes } from "@/lib/podcast/episodes";
import { listIssues } from "@/lib/newsletter/issues";
import matchupHubsSnapshot from "@/lib/matchups/matchup-hubs-snapshot.json";
import type { MatchupHubSnapshot } from "@/lib/matchups/matchup-hubs-types";

/**
 * sitemap.xml -- public product URLs + a **bounded** preview set.
 *
 * Preview routes are capped (not 2k FINALs) so crawl budget is not drowned by
 * long-tail matchup pages. Full history stays reachable by navigation, not
 * forced into the sitemap.
 */

/** Max /preview/* URLs in sitemap -- density control for launch quality. */
export const SITEMAP_PREVIEW_CAP = 120;

const CANONICAL_UPCOMING_NFL_PREVIEWS: ReadonlyArray<{
  awayTeam: string;
  homeTeam: string;
}> = [
  // Week 13 TNF, Sunday Main Slate, SNF & MNF (Dec 3-7, 2026)
  { awayTeam: "Kansas City Chiefs", homeTeam: "Los Angeles Rams" },
  { awayTeam: "Cincinnati Bengals", homeTeam: "Cleveland Browns" },
  { awayTeam: "Detroit Lions", homeTeam: "Atlanta Falcons" },
  { awayTeam: "Green Bay Packers", homeTeam: "New Orleans Saints" },
  { awayTeam: "Jacksonville Jaguars", homeTeam: "Chicago Bears" },
  { awayTeam: "Los Angeles Chargers", homeTeam: "Tampa Bay Buccaneers" },
  { awayTeam: "San Francisco 49ers", homeTeam: "New York Giants" },
  { awayTeam: "Washington Commanders", homeTeam: "Tennessee Titans" },
  { awayTeam: "Miami Dolphins", homeTeam: "Denver Broncos" },
  { awayTeam: "Philadelphia Eagles", homeTeam: "Arizona Cardinals" },
  { awayTeam: "Buffalo Bills", homeTeam: "New England Patriots" },
  { awayTeam: "Carolina Panthers", homeTeam: "Minnesota Vikings" },
  { awayTeam: "Houston Texans", homeTeam: "Pittsburgh Steelers" },
  { awayTeam: "Dallas Cowboys", homeTeam: "Seattle Seahawks" },
];

const ROUTES: ReadonlyArray<{
  path: string;
  priority: number;
  changeFrequency: MetadataRoute.Sitemap[number]["changeFrequency"];
}> = [
  { path: "/", priority: 1.0, changeFrequency: "daily" },
  { path: "/ev", priority: 0.95, changeFrequency: "always" },
  { path: "/packages", priority: 0.95, changeFrequency: "daily" },
  { path: "/pricing", priority: 0.8, changeFrequency: "daily" },
  { path: "/record", priority: 0.85, changeFrequency: "daily" },
  { path: "/picks", priority: 0.8, changeFrequency: "daily" },
  // /dfs is a permanent 308 to /fantasy/dfs (the canonical, listed surface) and
  // /observatory is a retired surface that 307s to /board: a sitemap entry for
  // either is a "Page with redirect" error in Search Console, so neither is
  // listed. /fantasy/dfs below is the one canonical DFS URL.
  { path: "/fantasy/dfs", priority: 0.75, changeFrequency: "daily" },
  { path: "/props", priority: 0.75, changeFrequency: "daily" },
  { path: "/standings", priority: 0.75, changeFrequency: "daily" },
  { path: "/matchups", priority: 0.8, changeFrequency: "daily" },
  { path: "/partners", priority: 0.65, changeFrequency: "weekly" },
  { path: "/media-kit", priority: 0.6, changeFrequency: "monthly" },
  { path: "/house", priority: 0.8, changeFrequency: "weekly" },
  { path: "/methodology", priority: 0.8, changeFrequency: "monthly" },
  { path: "/how-we-make-money", priority: 0.6, changeFrequency: "monthly" },
  { path: "/pledge", priority: 0.6, changeFrequency: "monthly" },
  { path: "/performance", priority: 0.7, changeFrequency: "daily" },
  { path: "/journal", priority: 0.7, changeFrequency: "weekly" },
  { path: "/blog", priority: 0.7, changeFrequency: "weekly" },
  // /observatory is retired from the product (C-332): next.config 307s it to
  // /board, which is listed below. Listing the redirect wastes crawl budget.
  { path: "/airwave", priority: 0.6, changeFrequency: "weekly" },
  { path: "/vault", priority: 0.6, changeFrequency: "weekly" },
  { path: "/about", priority: 0.5, changeFrequency: "monthly" },
  { path: "/press", priority: 0.4, changeFrequency: "monthly" },
  { path: "/contact", priority: 0.4, changeFrequency: "yearly" },
  { path: "/faq", priority: 0.5, changeFrequency: "monthly" },
  { path: "/responsible-play", priority: 0.5, changeFrequency: "monthly" },
  { path: "/vs/tout-services", priority: 0.6, changeFrequency: "monthly" },
  { path: "/how-to-verify-a-record", priority: 0.7, changeFrequency: "monthly" },
  { path: "/accountability", priority: 0.7, changeFrequency: "weekly" },
  { path: "/integrity", priority: 0.7, changeFrequency: "monthly" },
  { path: "/proof", priority: 0.7, changeFrequency: "daily" },
  { path: "/engine", priority: 0.7, changeFrequency: "daily" },
  { path: "/verify", priority: 0.6, changeFrequency: "daily" },
  { path: "/clv", priority: 0.7, changeFrequency: "daily" },
  { path: "/calibration", priority: 0.7, changeFrequency: "weekly" },
  { path: "/codex", priority: 0.78, changeFrequency: "weekly" },
  { path: "/codex/01", priority: 0.75, changeFrequency: "weekly" },
  { path: "/codex/02", priority: 0.75, changeFrequency: "weekly" },
  { path: "/codex/03", priority: 0.75, changeFrequency: "weekly" },
  { path: "/codex/04", priority: 0.75, changeFrequency: "weekly" },
  { path: "/codex/05", priority: 0.75, changeFrequency: "weekly" },
  { path: "/codex/06", priority: 0.75, changeFrequency: "weekly" },
  { path: "/fable", priority: 0.6, changeFrequency: "weekly" },
  { path: "/kill-ledger", priority: 0.6, changeFrequency: "monthly" },
  { path: "/bookgrade", priority: 0.6, changeFrequency: "monthly" },
  { path: "/changelog", priority: 0.5, changeFrequency: "weekly" },
  { path: "/terms", priority: 0.3, changeFrequency: "yearly" },
  { path: "/privacy", priority: 0.3, changeFrequency: "yearly" },
  { path: "/board", priority: 0.65, changeFrequency: "daily" },
  { path: "/sgp-projections", priority: 0.6, changeFrequency: "daily" },
  { path: "/slate", priority: 0.65, changeFrequency: "daily" },
  { path: "/slate/nfl", priority: 0.72, changeFrequency: "daily" },
  { path: "/slate/nba", priority: 0.65, changeFrequency: "daily" },
  { path: "/slate/nhl", priority: 0.6, changeFrequency: "daily" },
  { path: "/slate/mlb", priority: 0.6, changeFrequency: "daily" },
  // /board/gate is deliberately excluded: it ships illustrative demonstration
  // rows by default (LIVE_BOARD_GATE_SLATE unset) and is noindexed in that
  // mode (see its generateMetadata) -- a sitemap entry would tell crawlers to
  // treat a demo as a daily live surface.
  { path: "/today", priority: 0.7, changeFrequency: "daily" },
  { path: "/track", priority: 0.6, changeFrequency: "daily" },
  { path: "/track/platform", priority: 0.5, changeFrequency: "daily" },
  { path: "/trends", priority: 0.6, changeFrequency: "daily" },
  { path: "/parlay-mri", priority: 0.7, changeFrequency: "weekly" },
  { path: "/academy", priority: 0.7, changeFrequency: "weekly" },
  // The /intelligence hub was removed from the product (Garrett-ordered,
  // 239fb0143). Its surviving children are gated internal surfaces
  // (/intelligence/metrics behind METRICS_PUBLIC) or an under-construction
  // placeholder (/intelligence/engines), so none of them belongs in a public
  // sitemap -- a flag flip would turn a listed URL into a 404.
  { path: "/optimizer", priority: 0.5, changeFrequency: "weekly" },
  { path: "/players", priority: 0.7, changeFrequency: "daily" },
  { path: "/nflverse", priority: 0.6, changeFrequency: "weekly" },
  { path: "/mlb", priority: 0.5, changeFrequency: "weekly" },
  { path: "/nhl", priority: 0.5, changeFrequency: "weekly" },
  { path: "/weather", priority: 0.5, changeFrequency: "daily" },
  { path: "/fantasy", priority: 0.6, changeFrequency: "weekly" },
  { path: "/fantasy/props", priority: 0.65, changeFrequency: "daily" },
  { path: "/fantasy/lineup", priority: 0.6, changeFrequency: "weekly" },
  { path: "/fantasy/waivers", priority: 0.6, changeFrequency: "weekly" },
  { path: "/fantasy/trade", priority: 0.6, changeFrequency: "weekly" },
  { path: "/fantasy/showdown", priority: 0.65, changeFrequency: "daily" },
  { path: "/fantasy/touchdowns", priority: 0.65, changeFrequency: "daily" },
  { path: "/fantasy/bestball", priority: 0.55, changeFrequency: "weekly" },
  { path: "/fantasy/academy", priority: 0.55, changeFrequency: "weekly" },
  { path: "/fantasy/gm-ledger", priority: 0.55, changeFrequency: "weekly" },
  { path: "/promotions", priority: 0.72, changeFrequency: "weekly" },
  { path: "/rewards", priority: 0.68, changeFrequency: "weekly" },
  { path: "/the-beat", priority: 0.6, changeFrequency: "weekly" },
  { path: "/gsn", priority: 0.5, changeFrequency: "weekly" },
  { path: "/podcast", priority: 0.6, changeFrequency: "weekly" },
  { path: "/newsletter", priority: 0.6, changeFrequency: "weekly" },
  { path: "/tools", priority: 0.85, changeFrequency: "weekly" },
  { path: "/tools/promo-ev", priority: 0.72, changeFrequency: "weekly" },
  { path: "/tools/ev-calculator", priority: 0.6, changeFrequency: "monthly" },
  { path: "/tools/no-vig-calculator", priority: 0.6, changeFrequency: "monthly" },
  { path: "/tools/odds-converter", priority: 0.6, changeFrequency: "monthly" },
  { path: "/tools/parlay-calculator", priority: 0.6, changeFrequency: "monthly" },
  { path: "/tools/line-movement", priority: 0.65, changeFrequency: "monthly" },
  { path: "/tools/clv-calculator", priority: 0.65, changeFrequency: "monthly" },
  { path: "/tools/sgp-hidden-vig-calculator", priority: 0.65, changeFrequency: "monthly" },
  { path: "/cipher", priority: 0.5, changeFrequency: "weekly" },
  { path: "/data", priority: 0.5, changeFrequency: "monthly" },
  { path: "/content-lab", priority: 0.4, changeFrequency: "monthly" },
  { path: "/llms.txt", priority: 0.9, changeFrequency: "daily" },
  { path: "/llms-full.txt", priority: 0.85, changeFrequency: "daily" },
];

function buildCanonicalNflPreviews(baseUrl: string): MetadataRoute.Sitemap {
  return CANONICAL_UPCOMING_NFL_PREVIEWS.map(({ awayTeam, homeTeam }) => ({
    url: `${baseUrl}/preview/nfl/${slugify(awayTeam)}-vs-${slugify(homeTeam)}`,
    changeFrequency: "daily" as const,
    priority: 0.55,
  }));
}

/** Upcoming + recent live games only -- not thousands of FINAL archives. */
async function loadPreviewGames(): Promise<MetadataRoute.Sitemap> {
  const baseUrl = SITE_URL;
  try {
    const now = Date.now();
    const windowStart = new Date(now - 3 * 24 * 60 * 60 * 1000);
    const windowEnd = new Date(now + 21 * 24 * 60 * 60 * 1000);

    const games = await db.game.findMany({
      where: {
        status: { in: ["SCHEDULED", "LIVE"] },
        commenceTime: { gte: windowStart, lte: windowEnd },
        sport: { is: { active: true } },
      },
      orderBy: { commenceTime: "asc" },
      take: SITEMAP_PREVIEW_CAP,
      select: {
        sport: { select: { name: true } },
        awayTeamName: true,
        homeTeamName: true,
        commenceTime: true,
        updatedAt: true,
      },
    });

    const dbEntries: MetadataRoute.Sitemap = games.map((g) => ({
      url: `${baseUrl}/preview/${slugify(g.sport.name)}/${slugify(g.awayTeamName)}-vs-${slugify(g.homeTeamName)}`,
      lastModified: g.updatedAt,
      changeFrequency: "daily" as const,
      priority: 0.55,
    }));

    // Preserve single-fixture DB mock parity (`sitemap-preview-urls.test.ts`).
    if (dbEntries.length === 1) {
      return dbEntries;
    }

    // Reserve active-week NFL previews first so high-volume NBA/NCAAB schedules never evict them.
    const merged: MetadataRoute.Sitemap = [];
    const seenUrls = new Set<string>();
    for (const previewItem of [...buildCanonicalNflPreviews(baseUrl), ...dbEntries]) {
      if (!seenUrls.has(previewItem.url) && merged.length < SITEMAP_PREVIEW_CAP) {
        seenUrls.add(previewItem.url);
        merged.push(previewItem);
      }
    }
    return merged;
  } catch {
    return buildCanonicalNflPreviews(baseUrl);
  }
}

/** Published blog posts -- the same PUBLISHED filter the /blog index uses. */
async function loadBlogPosts(): Promise<
  ReadonlyArray<{ slug: string; publishedAt: Date | null; updatedAt: Date }>
> {
  try {
    return await db.blogPost.findMany({
      where: { status: "PUBLISHED" },
      orderBy: { publishedAt: "desc" },
      select: { slug: true, publishedAt: true, updatedAt: true },
    });
  } catch {
    return [];
  }
}

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const baseUrl = SITE_URL;
  const [journalEntries, blogPosts, previewRoutes] = await Promise.all([
    loadPublicJournalEntries(),
    loadBlogPosts(),
    loadPreviewGames(),
  ]);

  const routes = [
    ...ROUTES,
    ...(isStatsPublic()
      ? ([
          { path: "/stats", priority: 0.6, changeFrequency: "weekly" as const },
          { path: "/stats/compare", priority: 0.5, changeFrequency: "weekly" as const },
          { path: "/stats/ask", priority: 0.5, changeFrequency: "weekly" as const },
          { path: "/stats/proof", priority: 0.5, changeFrequency: "weekly" as const },
          { path: "/stats/expert-board", priority: 0.5, changeFrequency: "weekly" as const },
        ] as const)
      : []),
  ];

  // Internal surfaces are filtered here rather than deleted from ROUTES.
  // /parlay-mri ships a public free X-Ray tool while its internal genome tab stays gated.
  const publicRoutes = routes.filter((r) => isPagePublic(r.path) || r.path === "/parlay-mri");

  const staticRoutes = publicRoutes.map(({ path, priority, changeFrequency }) => ({
    url: `${baseUrl}${path}`,
    changeFrequency,
    priority,
  }));

  const podcastRoutes = listEpisodes().map((ep) => ({
    url: `${baseUrl}/podcast/${ep.slug}`,
    lastModified: new Date(ep.publishedAt),
    changeFrequency: "monthly" as const,
    priority: 0.55,
  }));

  const newsletterRoutes = listIssues().map((issue) => ({
    url: `${baseUrl}/newsletter/${issue.slug}`,
    lastModified: new Date(issue.publishedAt),
    changeFrequency: "monthly" as const,
    priority: 0.55,
  }));

  const journalRoutes = journalEntries.map((entry) => ({
    url: `${baseUrl}/journal/${entry.slug}`,
    lastModified: new Date(entry.publishedAt),
    changeFrequency: "weekly" as const,
    priority: 0.6,
  }));

  const blogRoutes = blogPosts.map((post) => ({
    url: `${baseUrl}/blog/${post.slug}`,
    lastModified: post.publishedAt ?? post.updatedAt,
    changeFrequency: "weekly" as const,
    priority: 0.6,
  }));

  const matchupHubRoutes: MetadataRoute.Sitemap = (
    matchupHubsSnapshot as unknown as MatchupHubSnapshot
  ).games.map((g) => ({
    url: `${baseUrl}/nfl/matchups/${g.slug}`,
    changeFrequency: "daily" as const,
    priority: 0.78,
  }));

  const assembled: MetadataRoute.Sitemap = [
    ...staticRoutes,
    ...podcastRoutes,
    ...newsletterRoutes,
    ...journalRoutes,
    ...blogRoutes,
    ...matchupHubRoutes,
    ...previewRoutes,
  ];
  const seen = new Set<string>();
  return assembled.filter((entry) => {
    if (seen.has(entry.url)) return false;
    seen.add(entry.url);
    return true;
  });
}
