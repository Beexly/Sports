import type { Metadata, Viewport } from "next";
import Script from "next/script";
import { jsonLdScript } from "@/lib/seo/json-ld";
import { SITE_URL } from "@/lib/seo/site-url";
import {
  HIGH_INTENT_SEARCH_KEYWORDS,
  buildGlobalSearchAndAiJsonLd,
} from "@/lib/seo/ai-agent-and-search-seo";
import { Big_Shoulders_Display, IBM_Plex_Sans } from "next/font/google";
import "./globals.css";
import {
  BRAND_META,
  BRAND_NAME,
  BRAND_TAGLINE,
  SOCIAL,
  SUPPORT_EMAIL,
} from "@/lib/brand";
import { CommandPalette } from "@/components/ui/command-palette";
import { SentryClientInit } from "@/components/observability/SentryClientInit";
import { PostHogClientInit } from "@/components/observability/PostHogClientInit";
import { AdSenseLoader } from "@/components/observability/AdSenseLoader";
import { SpeculationRules } from "@/components/navigation/speculation-rules";
import {
  resolveGa4MeasurementId,
  shouldRenderCloudflareAnalytics,
  shouldRenderGa4Analytics,
  shouldRenderMicrosoftClarity,
} from "@/lib/analytics/provider-gating";

// TWO FAMILIES — design contract Law 1: evidence sets the rendering.
//
// A figure and its sample size must sit at the SAME optical size at n=10-29, so
// the claim and its weakness are read in one glance. IBM Plex Sans carries every
// body/data role; tabular figures are enabled globally on `body` in
// styles/design-tokens.css, which is what the numerals role actually needed —
// column alignment, not a second typeface.
//
// Big Shoulders carries DISPLAY HEADLINES ONLY via the EXISTING --f-cond binding,
// which --f-display resolves to in styles/design-tokens.css. The wordmark
// variable --f-word is PRESERVED, but as a plain alias to the display face
// (declared in design-tokens.css) rather than a third fetched family.
//
// Only --f-body and --f-cond are bound here. The remaining family vars
// (--f-display, --f-arch, --f-display-tech, --f-numerals, --f-mono,
// --f-editorial) derive from them in styles/design-tokens.css, so the 245 files
// using font-display / font-mono / font-numerals / font-arch need no change.
//
// Next 14.2.35 exposes no bare `Big_Shoulders` export — the display cut ships as
// `Big_Shoulders_Display`. Retiring Inter, Barlow Condensed and Chakra Petch also
// removes their per-route Google font downloads.
const bodyFont = IBM_Plex_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--f-body",
  display: "swap",
});

// Big Shoulders — DISPLAY HEADLINES ONLY (--f-cond -> --f-display). The wordmark
// (--f-word) is this same face, aliased in styles/design-tokens.css; no third
// family is fetched.
const displayFont = Big_Shoulders_Display({
  subsets: ["latin"],
  weight: ["500", "600", "700", "800", "900"],
  variable: "--f-cond",
  display: "swap",
});

export const viewport: Viewport = {
  themeColor: "#08090C",
  width: "device-width",
  initialScale: 1,
};

/**
 * Root layout.
 *
 * Fonts are loaded through next/font and bound directly to the design-system
 * CSS variables consumed by `styles/design-tokens.css` and Tailwind:
 *   --f-body (IBM Plex Sans) and --f-cond (Big Shoulders) are loaded here;
 *   --f-display, --f-arch, --f-numerals, --f-mono, --f-editorial and --f-word
 *   are aliases in design-tokens.css so each family is fetched exactly once.
 *
 * SEO foundation:
 *  - Per-page <title>/<description> override the defaults below via each
 *    page.tsx exporting its own `metadata`.
 *  - JSON-LD (Organization + WebSite) is rendered in <head> so search engines
 *    have a verified entity to attach signals to from day one.
 *  - X handle wired in twitter.site/creator so attribution survives reshares.
 */

// SITE_URL is the single canonical base (lib/seo/site-url.ts): NEXT_PUBLIC_APP_URL
// when set, else the www host. metadataBase + per-page canonicals resolve off it.
const ORG_HANDLE = "@GalaxySportsHQ";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: BRAND_META.defaultTitle,
    template: BRAND_META.titleTemplate,
  },
  description: BRAND_META.description,
  keywords: [
    ...HIGH_INTENT_SEARCH_KEYWORDS,
    "sports analytics platform",
    "transparent sports picks",
    "audited sports picks",
    "calibrated betting confidence",
    "sports betting intelligence",
    "sports pick reasoning",
    "quantitative sports analytics",
    "anti-tout sports model",
  ],
  alternates: {
    canonical: "/",
    types: {
      "application/rss+xml": [
        { url: "/podcast/feed.xml", title: "GSE Board Meeting podcast" },
        { url: "/journal/rss.xml", title: "GSE Journal" },
      ],
    },
  },
  openGraph: {
    type: "website",
    title: BRAND_META.defaultTitle,
    description: BRAND_TAGLINE,
    siteName: BRAND_NAME,
    // No url here on purpose: children inherit this whole object, and a
    // hardcoded og:url would stamp every page's share card with the homepage
    // URL. metadataBase + per-page canonicals resolve og:url correctly.
    images: [
      {
        url: "/opengraph-image",
        width: 1200,
        height: 630,
        alt: `${BRAND_NAME} · ${BRAND_TAGLINE}`,
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: BRAND_META.defaultTitle,
    description: BRAND_TAGLINE,
    site: ORG_HANDLE,
    creator: ORG_HANDLE,
    images: ["/opengraph-image"],
  },
  icons: {
    // Official chrome emblem (Brand Bible v1.0) is the primary app/tab icon;
    // the SVG fallback keeps a vector tab icon for browsers that prefer it.
    icon: [
      { url: "/brand/gse-emblem-64.png", type: "image/png", sizes: "64x64" },
      { url: "/brand/gse-emblem.png", type: "image/png", sizes: "512x512" },
      { url: "/favicon.svg", type: "image/svg+xml" },
    ],
    apple: [{ url: "/brand/gse-emblem-180.png", sizes: "180x180" }],
  },
  manifest: "/site.webmanifest",
};

// ──────────────────────────────────────────────────────────────────────────
// JSON-LD — Organization + WebSite
// ──────────────────────────────────────────────────────────────────────────

const organizationJsonLd = {
  "@context": "https://schema.org",
  "@type": "Organization",
  name: BRAND_NAME,
  alternateName: "GSE",
  url: SITE_URL,
  logo: `${SITE_URL}/brand/gse-emblem.png`,
  description: BRAND_META.description,
  sameAs: [
    SOCIAL.x,
    SOCIAL.instagram,
    SOCIAL.threads,
    SOCIAL.facebook,
    SOCIAL.linkedin,
  ].filter(Boolean),
  contactPoint: {
    "@type": "ContactPoint",
    contactType: "customer support",
    email: SUPPORT_EMAIL,
    availableLanguage: ["en"],
  },
};

// No SearchAction: we do not ship a site-wide search endpoint. Pointing Google
// at /picks would be dishonest while PUBLIC_PICKS is gated (503 feature_gate).
const websiteJsonLd = {
  "@context": "https://schema.org",
  "@type": "WebSite",
  name: BRAND_NAME,
  url: SITE_URL,
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  // Two families: IBM Plex Sans for body/data (--f-body); Big Shoulders for
  // headlines + the wordmark alias (--f-cond -> --f-display, --f-word). Every
  // other family token derives from --f-body in styles/design-tokens.css.
  const fontVariables = `${bodyFont.variable} ${displayFont.variable}`;
  const ga4MeasurementId = resolveGa4MeasurementId(
    process.env["NEXT_PUBLIC_GA4_MEASUREMENT_ID"] ??
      process.env["NEXT_PUBLIC_GA_MEASUREMENT_ID"],
  );

  return (
    <html lang="en" className={`scroll-smooth ${fontVariables}`}>
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="" />
        <meta name="google-adsense-account" content="ca-pub-8151105906877749" />
        <AdSenseLoader src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-8151105906877749" />
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{
            __html: jsonLdScript(organizationJsonLd),
          }}
        />
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{
            __html: jsonLdScript(websiteJsonLd),
          }}
        />
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{
            __html: jsonLdScript(buildGlobalSearchAndAiJsonLd(SITE_URL)),
          }}
        />
        <link rel="alternate" type="text/plain" href="/llms.txt" title="Search & Answer Engine Discovery Guide" />
        <link rel="alternate" type="text/plain" href="/llms-full.txt" title="NFL Matchup, Props, Parlays & DFS Guide" />
        <SpeculationRules />
      </head>
      <body className="min-h-screen antialiased">
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-[200] focus:rounded-md focus:bg-white focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-black"
        >
          Skip to content
        </a>
        {children}
        <CommandPalette />
        {/* GalaxyCursor (FE-17) is mounted on the home hero only
            (app/page.tsx), not globally — a custom cursor overlay on
            data-dense surfaces (dashboard, board, stats) is a distraction
            this product's "math you can read" positioning does not need. */}
        {/* SentientShell (GhostJarvis "machine thoughts", a coin-flip "data
            uncertainty" glitch, dream mode, thermal toggle) is no longer mounted
            on public routes: first-person machine narration and a random
            interference effect that claims uncertainty without a data signal
            contradict "not AI, math you can read" and rule 1 (no fabricated
            signals). The components remain for /cockpit use. */}
        {/* Field: Nova explainer launcher hidden - chrome fought the instrument look */}
        <SentryClientInit />

        {/* ── Free analytics (prod-only, cookieless / consent-free) ────────── */}
        {/* Each provider gates on its OWN identifier, not just the master flag
            (OP-004): a missing token must fail that provider silently, never
            emit a malformed request (e.g. a Clarity tag literally named
            "undefined") and never take down a sibling provider whose token
            IS configured. See lib/analytics/provider-gating.ts. */}
        {shouldRenderCloudflareAnalytics(
          process.env["NEXT_PUBLIC_ANALYTICS_ENABLED"],
          process.env["NEXT_PUBLIC_CF_BEACON_TOKEN"],
        ) && (
          <Script
            id="cf-beacon"
            src="https://static.cloudflareinsights.com/beacon.min.js"
            data-cf-beacon={`{"token":"${process.env["NEXT_PUBLIC_CF_BEACON_TOKEN"]}"}`}
            strategy="afterInteractive"
          />
        )}

        {shouldRenderMicrosoftClarity(
          process.env["NEXT_PUBLIC_ANALYTICS_ENABLED"],
          process.env["NEXT_PUBLIC_CLARITY_PROJECT_ID"],
        ) && (
          <Script id="ms-clarity" strategy="afterInteractive">
            {`(function(c,l,a,r,i,t,y){
                c[a]=c[a]||function(){(c[a].q=c[a].q||[]).push(arguments)};
                t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;
                y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);
              })(window,document,"clarity","script","${process.env["NEXT_PUBLIC_CLARITY_PROJECT_ID"]}");`}
          </Script>
        )}

        {shouldRenderGa4Analytics(
          process.env["NEXT_PUBLIC_ANALYTICS_ENABLED"],
          ga4MeasurementId,
        ) && (
          <>
            <Script
              id="ga4-gtag-src"
              src={`https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(ga4MeasurementId)}`}
              strategy="afterInteractive"
            />
            <Script id="ga4-gtag-init" strategy="afterInteractive">
              {`window.dataLayer = window.dataLayer || [];
                function gtag(){dataLayer.push(arguments);}
                gtag('js', new Date());
                gtag('config', '${ga4MeasurementId}');`}
            </Script>
          </>
        )}

        {/* PostHog (WP-5): posthog-js with person_profiles="identified_only",
            US cloud project 516325. Token + opt-out gating live in
            lib/analytics/posthog-config; the component is a no-op when
            analytics is disabled. Replaces the legacy inline snippet so the
            SDK is initialised exactly once. */}
        <PostHogClientInit />
      </body>
    </html>
  );
}
