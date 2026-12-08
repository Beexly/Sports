import { statfsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url)); // apps/web
const repoRoot = path.resolve(here, "../..");

/** @type {import('next').NextConfig} */
const nextConfig = {
  // Typecheck is enforced in CI (`npm run typecheck`); full monorepo tsc inside
  // `next build` OOMs on constrained builders. Keep eslint on for ship blockers.
  typescript: { ignoreBuildErrors: true },
  eslint: { ignoreDuringBuilds: false },
  // Do not advertise the framework identity to attackers (drops the
  // `X-Powered-By: Next.js` header). Security hardening, P13-05.
  poweredByHeader: false,
  skipTrailingSlashRedirect: true,
  transpilePackages: [
    "@sports/ai-council",
    "@sports/compliance",
    "@sports/db",
    "@sports/feature-store",
    "@sports/governed",
    "@sports/stats-api",
    "@sports/stealth-skeleton-provider",
    "@sports/types",
    "@sports/prediction-engine",
    "@sports/data-ingestion",
    "@sports/ingestion-pipeline",
    "@sports/epistemic-twin",
    "@sports/quote-plane",
    "@sports/util",
  ],
  experimental: {
    serverComponentsExternalPackages: ["@prisma/client"],
    // Next 14.x: instrumentation.ts (server-startup hook that founder-gates the
    // live graded projections provider) requires this flag. Stable in Next 15.
    instrumentationHook: true,
    // The StatKing surfaces read JSON snapshots from the repo-root `data/` tree
    // via fs at request time. On Vercel's serverless bundle those files are not
    // included unless traced explicitly. Root is the monorepo root so the
    // `../../data` globs resolve; includes cover every route whose server code
    // calls the StatKing loaders (lib/statking/product.ts).
    outputFileTracingRoot: repoRoot,
    outputFileTracingExcludes: {
      "*": [
        "./public/**",
        "./__tests__/**",
        "./**/*.test.*",
        "./*.log",
        "./tsconfig.tsbuildinfo",
        "../../.git/**",
        "../../apps/web/public/**",
        "../../apps/mobile/**",
        "../../packages/**/dist/**",
        "../../packages/**/__tests__/**",
        "../../packages/**/*.test.*",
        "../../docs/research/**",
        "../../docs/arxiv-program/**",
        "../../docs/data-sources/**",
        "../../docs/engine/**",
        "../../docs/predictions/**",
        "../../docs/props/**",
        "../../docs/dfs/**",
        "../../docs/fantasy/**",
        "../../data/nflverse/*.parquet",
        "../../data/nflverse/*.csv",
        "../../data/nflverse/*.csv.*",
        "../../data/nflverse/*.rds",
        "../../data/nflverse/*.bak*",
        "../../data/nflverse/*.jsonl",
        "../../data/nflverse/pbp/**",
        "../../data/nflverse/cache_*/**",
        "../../data/nflverse/evidence/**",
        "../../data/nflverse/gse_master_compendium_*.json",
        "../../data/nflverse/week*_*.json",
        "../../data/nflverse/yacoe_*.json",
        "../../data/nflverse/stage0_truth_s2026_w10.json",
        "../../data/nflverse/stage0_truth_s2026_w11.json",
        "../../packages/prediction-engine/data/MIND_CORPUS_3000.jsonl",
        "../../data/engine/thousand_equation_matrix_2026.json",
        "../../data/engine/drive_300k_word_equation_audit_ledger_2026_11_23.json",
        "../../data/engine/espn_nfl_injuries_*.json",
        "../../data/market/**",
        "../../data/datasets/**",
        "../../data/reasoning/**",
        "../../data/gse-dataset/participation-*",
        "../../data/gse-dataset/pbp-*",
        "../../data/gse-dataset/injuries-*",
        "../../data/gse-dataset/rosters-*",
        "../../data/gse-dataset/player_stats-*",
        "../../data/gse-dataset/ftn_charting-*",
        "../../data/gse-dataset/current/*.csv",
        "../../data/gse-dataset/current/*.jsonl",
        "../../data/gse-dataset/current/*.bak*",
        "../../data/engine/connected_workflow_dossier_*.json",
        "../../data/engine/tnf_*_connected_workflow_*.json",
        "../../data/engine/jev_full_game_spine_*.json",
        "../../data/engine/*jev_full_game_spine*.json",
        "../../data/engine/reasoning_traces/**",
        "../../data/engine/nfl_2026_w8_jev_full_game_spine.json",
        "../../data/engine/firecrawl_alexandria_live_w8_feed.json",
        "../../data/coach-brain/**",
        "../../data/content-os/**",
        "../../data/llm/**",
        "../../data/snapshots/**",
        "../../data/nba/lake/**",
        "../../data/nba/nba_coach_mind_profiles.json",
        "../../intelligence/**",
        "../../brain/**",
        "../../artifacts/**",
        "../../reports/**",
        "../../reconciliation/**",
        "../../.ds-sync/**",
        "../../ds-bundle/**",
        "../../node_modules/@swc/**",
        "../../node_modules/@next/swc-*/**",
        "../../node_modules/typescript/**",
        "../../node_modules/playwright-core/**",
        "../../node_modules/@mediapipe/**",
        "../../node_modules/three/**",
        "../../node_modules/three-stdlib/**",
        "../../node_modules/hls.js/**",
        "../../node_modules/stats-gl/**",
        "../../node_modules/webpack/**",
      ],
    },
    outputFileTracingIncludes: {
      "/sgp-projections": ["./data/sgp-projections.json"],
      "/stats/**": ["../../data/statking/**/*", "../../data/source-atlas/**/*"],
      "/stats/injuries": [
        "../../data/statking/**/*",
        "../../data/source-atlas/**/*",
        "../../data/engine/week12_sunday_calibrated_sniper_card_2026_11_29.json",
        "../../data/nflverse/stage0_truth_s2026_w13.json",
        "../../data/nflverse/stage0_truth_s2026_w12.json",
      ],
      "/tools/line-movement": [
        "../../data/engine/week12_sunday_calibrated_sniper_card_2026_11_29.json",
      ],
      "/admin/statking/**": ["../../data/statking/**/*", "../../data/source-atlas/**/*"],
      "/fable": ["../../docs/fable/**/*"],
      // MEASURED 2026-09-27 on dpl_DU9K91tetxKe8oa5YdLvKBaBRJd7 (the deploy
      // carrying the #928 path fix): board-fill and generate-signal-slate STILL
      // returned 500 with "bridge-premises.jsonl is missing at
      // /var/task/apps/web/data/gse-dataset/...". The #928 fix was correct about
      // PATH ARITHMETIC and irrelevant about the real problem: the file is not in
      // the serverless bundle at all. Webpack cannot trace a runtime `fs` read
      // of a path built with `join()` + `existsSync()`, so nothing pulls
      // data/gse-dataset/ into the function. The walk-up then correctly fails and
      // falls back to cwd, which reports the honest path and takes the board down
      // These two crons are the ONLY consumers of that dataset, so they are
      // the only routes that need it traced. The glob is deliberately the ONE
      // FILE, not `data/gse-dataset/**`: that directory is 445MB, dominated by
      // participation-*.jsonl (42MB each, 7 of them) which neither route reads.
      // Tracing the directory produced a 467.65MB serverless function and Vercel
      // rejected it (measured on dpl_HNMeSEoLgQnvWgKUYzvTcBnJzPEj, 2026-09-28:
      // "exceeds the maximum uncompressed size limit of 250mb"). The guard reads
      // exactly one file, so exactly one file is traced — 85,924 bytes.
      "/api/cron/board-fill": ["../../data/gse-dataset/bridge-premises.jsonl"],
      "/api/cron/generate-signal-slate": ["../../data/gse-dataset/bridge-premises.jsonl"],
      "/packages": ["../../data/published/active_sniper_card.json"],
      "/packages/success": [
        "../../data/published/active_sniper_card.json",
        "../../data/published/active_member_delivery_manifest.json",
        "../../data/published/active_member_360_bundle.json",
        "../../data/engine/week13_sunday_calibrated_sniper_card_2026_12_06.json",
        "../../data/engine/week13_sunday_merkle_commitment_2026_12_06.json",
        "../../data/engine/week13_tnf_calibrated_sniper_card_2026_12_03.json",
        "../../data/engine/week13_tnf_merkle_commitment.json",
        "../../data/engine/week12_sunday_calibrated_sniper_card_2026_11_29.json",
        "../../data/engine/week12_sunday_pack_2026_11_29.json",
        "../../data/engine/week12_sunday_merkle_commitment.json",
        "../../data/engine/sniper_merkle_commitment_latest.json",
      ],
      "/packages/**": [
        "../../data/published/active_sniper_card.json",
        "../../data/published/active_member_delivery_manifest.json",
        "../../data/published/active_member_360_bundle.json",
        "../../data/engine/week13_sunday_calibrated_sniper_card_2026_12_06.json",
        "../../data/engine/week13_sunday_merkle_commitment_2026_12_06.json",
        "../../data/engine/week13_tnf_calibrated_sniper_card_2026_12_03.json",
        "../../data/engine/week13_tnf_merkle_commitment.json",
        "../../data/engine/week12_thanksgiving_calibrated_sniper_card_2026_11_26.json",
        "../../data/engine/week12_thanksgiving_merkle_commitment.json",
        "../../data/engine/week12_sunday_calibrated_sniper_card_2026_11_29.json",
        "../../data/engine/week12_sunday_merkle_commitment.json",
        "../../data/engine/sniper_merkle_commitment_latest.json",
      ],
      "/packages/[slug]": [
        "../../data/published/active_sniper_card.json",
        "../../data/published/active_member_delivery_manifest.json",
        "../../data/published/active_member_360_bundle.json",
        "../../data/engine/week13_sunday_calibrated_sniper_card_2026_12_06.json",
        "../../data/engine/week13_sunday_merkle_commitment_2026_12_06.json",
        "../../data/engine/week13_tnf_calibrated_sniper_card_2026_12_03.json",
        "../../data/engine/week13_tnf_merkle_commitment.json",
        "../../data/engine/week12_thanksgiving_calibrated_sniper_card_2026_11_26.json",
        "../../data/engine/week12_thanksgiving_merkle_commitment.json",
        "../../data/engine/week12_sunday_calibrated_sniper_card_2026_11_29.json",
        "../../data/engine/week12_sunday_pack_2026_11_29.json",
        "../../data/engine/week12_sunday_merkle_commitment.json",
        "../../data/engine/sniper_merkle_commitment_latest.json",
      ],
      "/picks": [
        "../../data/published/active_sniper_card.json",
        "../../data/published/active_member_delivery_manifest.json",
        "../../data/engine/week13_sunday_calibrated_sniper_card_2026_12_06.json",
        "../../data/engine/week13_sunday_merkle_commitment_2026_12_06.json",
        "../../data/engine/week13_tnf_calibrated_sniper_card_2026_12_03.json",
        "../../data/engine/week13_tnf_merkle_commitment.json",
        "../../data/engine/week12_thanksgiving_calibrated_sniper_card_2026_11_26.json",
        "../../data/engine/week12_thanksgiving_merkle_commitment.json",
        "../../data/engine/week12_sunday_calibrated_sniper_card_2026_11_29.json",
        "../../data/engine/week12_sunday_pack_2026_11_29.json",
        "../../data/engine/week12_sunday_merkle_commitment.json",
        "../../data/engine/sniper_merkle_commitment_latest.json",
      ],
      "/pricing": ["../../data/published/active_sniper_card.json"],
      "/api/packages/checkout": ["../../data/published/active_sniper_card.json"],
      "/api/packages/unlock": [
        "../../data/published/active_sniper_card.json",
        "../../data/published/active_member_delivery_manifest.json",
        "../../data/published/active_member_360_bundle.json",
        "../../data/engine/week13_sunday_calibrated_sniper_card_2026_12_06.json",
        "../../data/engine/week13_sunday_merkle_commitment_2026_12_06.json",
        "../../data/engine/week13_tnf_calibrated_sniper_card_2026_12_03.json",
        "../../data/engine/week13_tnf_merkle_commitment.json",
        "../../data/engine/week12_thanksgiving_calibrated_sniper_card_2026_11_26.json",
        "../../data/engine/week12_thanksgiving_merkle_commitment.json",
        "../../data/engine/week12_sunday_calibrated_sniper_card_2026_11_29.json",
        "../../data/engine/week12_sunday_pack_2026_11_29.json",
        "../../data/engine/week12_sunday_merkle_commitment.json",
        "../../data/engine/sniper_merkle_commitment_latest.json",
      ],
      "/api/webhooks/telegram": [
        "../../data/published/active_sniper_card.json",
        "../../data/published/active_member_delivery_manifest.json",
        "../../data/published/active_member_360_bundle.json",
        "../../data/engine/week13_sunday_calibrated_sniper_card_2026_12_06.json",
        "../../data/engine/week13_sunday_merkle_commitment_2026_12_06.json",
        "../../data/engine/week13_tnf_calibrated_sniper_card_2026_12_03.json",
        "../../data/engine/week13_tnf_merkle_commitment.json",
        "../../data/engine/week12_sunday_calibrated_sniper_card_2026_11_29.json",
        "../../data/engine/week12_sunday_merkle_commitment.json",
        "../../data/engine/sniper_merkle_commitment_latest.json",
      ],
      "/api/dfs/lineup-doctor": [
        "../../data/nflverse/stage0_truth_s2026_w13.json",
        "../../data/nflverse/stage0_truth_s2026_w12.json",
        "../../data/published/stage0_truth_active.json",
        "../../data/dfs/week13_dk_salaries_active.json",
      ],
      "/ev": [
        "../../data/ev/live_ev_board.json",
        "../../data/nflverse/stage0_truth_s2026_w13.json",
        "../../data/nflverse/stage0_truth_s2026_w12.json",
        "../../data/nba/stage0_truth_latest.json",
      ],
      "/api/ev/stream": [
        "../../data/ev/live_ev_board.json",
        "../../data/nflverse/stage0_truth_s2026_w13.json",
        "../../data/nflverse/stage0_truth_s2026_w12.json",
        "../../data/nba/stage0_truth_latest.json",
      ],
      "/api/ev": [
        "../../data/ev/live_ev_board.json",
        "../../data/nflverse/stage0_truth_s2026_w13.json",
        "../../data/nflverse/stage0_truth_s2026_w12.json",
        "../../data/nba/stage0_truth_latest.json",
      ],
      "/fantasy/nba": [
        "../../data/nba/stage0_truth_latest.json",
        "../../data/nba/nba_dk_dfs_verification_receipt.json",
        "../../data/engine/nba/nba_active_slate_bundle.json",
      ],
      "/props": [
        "../../data/nba/stage0_truth_latest.json",
        "../../data/nba/nba_360_board_sample_receipt.json",
        "../../data/engine/nba/nba_connected_workflow_latest_summary.json",
        "../../data/engine/nba/nba_active_slate_bundle.json",
      ],
      "/api/props/nba": [
        "../../data/nba/stage0_truth_latest.json",
        "../../data/nba/nba_360_board_sample_receipt.json",
        "../../data/nba/nba_player_l10_logs.json",
        "../../data/engine/nba/nba_connected_workflow_latest_summary.json",
        "../../data/engine/nba/nba_active_slate_bundle.json",
      ],
      "/api/cron/refresh-nba-slate": [
        "../../data/nba/stage0_truth_latest.json",
        "../../data/engine/nba/nba_connected_workflow_latest_summary.json",
        "../../data/engine/nba/nba_pretipoff_gate_latest.json",
        "../../data/calibration/nba_model_health.json",
        "../../data/calibration/nba_phase2_distillation_and_fusion_report.json",
      ],
      "/board": [
        "../../data/published/active_sniper_card.json",
        "../../data/published/active_member_delivery_manifest.json",
        "../../data/engine/week12_sunday_calibrated_sniper_card_2026_11_29.json",
        "../../data/engine/week12_sunday_merkle_commitment.json",
        "../../data/engine/sniper_merkle_commitment_latest.json",
        "../../data/nflverse/stage0_truth_s2026_w12.json",
      ],
      "/api/board": [
        "../../data/published/active_sniper_card.json",
        "../../data/published/active_member_delivery_manifest.json",
        "../../data/engine/week12_sunday_calibrated_sniper_card_2026_11_29.json",
        "../../data/engine/week12_sunday_merkle_commitment.json",
        "../../data/engine/sniper_merkle_commitment_latest.json",
        "../../data/nflverse/stage0_truth_s2026_w12.json",
      ],
      "/api/engine/connected-workflow": [
        "../../data/engine/week12_sunday_calibrated_sniper_card_2026_11_29.json",
        "../../data/engine/week12_sunday_merkle_commitment.json",
        "../../data/engine/sniper_merkle_commitment_latest.json",
        "../../data/nflverse/stage0_truth_s2026_w12.json",
      ],
      "/record": ["../../data/audits/epoch1_counterfactual_vs_v6_audit_2026_11_28.json"],
      "/api/proof/epochs": ["../../data/audits/epoch1_counterfactual_vs_v6_audit_2026_11_28.json"],
      "/weather": [
        "../../data/weather/week13_historic_outdoor_verification_2026_12_07.json",
        "../../data/weather/weathernext_50m_active_slate.json",
        "../../data/published/stage0_truth_active.json",
      ],
      "/": ["../../data/weather/weathernext_50m_active_slate.json"],
    },
  },
  webpack: (config, { dev, isServer, nextRuntime }) => {
    config.resolve.alias = {
      ...(config.resolve.alias ?? {}),
      "@": path.resolve(here),
    };

    if (dev) {
      try {
        const fsStats = statfsSync(here);
        const freeBytes = Number(fsStats.bavail) * Number(fsStats.bsize);
        if (Number.isFinite(freeBytes) && freeBytes < 10 * 1024 * 1024 * 1024) {
          config.cache = false;
        }
      } catch {
        // Ignore statfs errors on unsupported filesystems; keep default cache.
      }
    }

    // Client and Edge builds cannot import node:* builtins (e.g. from
    // @sports/prediction-engine barrels or shared server/edge helpers). Shim
    // the node: scheme on Client and Edge builds; Node.js server builds keep
    // the real builtins.
    if (!isServer || nextRuntime === "edge") {
      const fsShim = path.resolve(here, "lib/shims/empty-fs.js");
      const pathShim = path.resolve(here, "lib/shims/empty-path.js");
      config.plugins.push({
        apply(compiler) {
          compiler.hooks.normalModuleFactory.tap("shim-node-corpus", (nmf) => {
            nmf.hooks.beforeResolve.tap("shim-node-corpus", (data) => {
              if (!data?.request) return;
              if (data.request === "node:path") data.request = pathShim;
              else if (data.request.startsWith("node:")) data.request = fsShim;
            });
          });
        },
      });
    }

    // Resolve .js extension imports to .ts source files for transpiled workspace packages.
    // Workspace packages use ESM-style `.js` extension imports in TypeScript source,
    // which webpack can't find without this alias.
    config.resolve.extensionAlias = {
      ".js": [".ts", ".tsx", ".js"],
      ".jsx": [".tsx", ".jsx"],
    };
    return config;
  },
  images: {
    formats: ["image/avif", "image/webp"],
    domains: ["avatars.githubusercontent.com", "lh3.googleusercontent.com"],
    dangerouslyAllowSVG: true,
    contentDispositionType: "attachment",
    contentSecurityPolicy: "default-src 'self'; script-src 'none'; sandbox;",
  },
  async rewrites() {
    return [
      {
        source: "/ingest/static/:path*",
        destination: "https://us-assets.i.posthog.com/static/:path*",
      },
      {
        source: "/ingest/:path*",
        destination: "https://us.i.posthog.com/:path*",
      },
    ];
  },
  async redirects() {
    // Common auth aliases → NextAuth sign-in (preserves ?callbackUrl when present)
    // Money path UX: /checkout is not a page — Stripe Checkout is created from
    // /pricing SubscribeButton → POST /api/subscriptions/checkout. Soft alias so
    // capability graph + human muscle-memory never 404 the revenue entry.
    return [
      { source: "/signup", destination: "/auth/signin", permanent: false },
      { source: "/register", destination: "/auth/signin", permanent: false },
      { source: "/login", destination: "/auth/signin", permanent: false },
      { source: "/signin", destination: "/auth/signin", permanent: false },
      { source: "/checkout", destination: "/pricing", permanent: false },
      { source: "/subscribe", destination: "/pricing", permanent: false },
      { source: "/packs", destination: "/packages", permanent: true },
      { source: "/dfs", destination: "/fantasy/dfs", permanent: true },
      { source: "/nba", destination: "/fantasy/nba", permanent: true },
      { source: "/injuries", destination: "/stats/injuries", permanent: false },
      { source: "/injury-report", destination: "/stats/injuries", permanent: false },
      { source: "/depth-chart", destination: "/stats/depth", permanent: false },
      { source: "/movement", destination: "/tools/line-movement", permanent: false },
      { source: "/boosts", destination: "/promotions", permanent: false },
      // C-329: the ten legacy player-lab aliases live here so they are REAL HTTP
      // redirects. They already had `redirect()` stubs in app/players/<view>/page.tsx,
      // but `app/players/loading.tsx` exists — the segment needs it for the hub's own
      // loading state — and a segment-level loading boundary makes Next STREAM the
      // skeleton instead of returning a status, so a document request to
      // /players/snaps answered 200 with 109 characters of "Loading players ..." and
      // no data. Measured on production 2026-09-11. The identical stubs under
      // /intelligence and /stats DO return 307, and the only difference is that those
      // segments have no loading.tsx. Config redirects are evaluated before the
      // filesystem routes, so these answer 307 at the routing layer, never render the
      // shell, and are correct for crawlers and no-JS clients. The page stubs are left
      // in place deliberately: unreachable while this list stands, and a working
      // fallback if it is ever trimmed.
      { source: "/players/combine", destination: "/players?view=combine", permanent: false },
      { source: "/players/dfs", destination: "/players?view=dfs", permanent: false },
      { source: "/players/edge", destination: "/players?view=edge", permanent: false },
      { source: "/players/injuries", destination: "/players?view=injuries", permanent: false },
      { source: "/players/market", destination: "/players?view=market", permanent: false },
      { source: "/players/opportunity", destination: "/players?view=opportunity", permanent: false },
      { source: "/players/qbr", destination: "/players?view=qbr", permanent: false },
      { source: "/players/snaps", destination: "/players?view=snaps", permanent: false },
      { source: "/players/trenches", destination: "/players?view=trenches", permanent: false },
      // C-332: the Edge Map / Galaxy Twin surface is retired from the product for now. The
      // page remains in the tree so this is reversible, but nothing links it and the
      // pricing catalog no longer calls it live.
      { source: "/observatory", destination: "/board", permanent: false },
      // Takeover build: /games/[gameId] was a shallow duplicate of the richer
      // /room/[gameId] (Game Intelligence Room). /slate/[sport] now links to the room;
      // this redirect keeps old deep links resolving into the good surface. The page
      // file stays in the tree as a working fallback if this list is ever trimmed,
      // mirroring the players-lab alias pattern above.
      { source: "/games/:gameId", destination: "/room/:gameId", permanent: false },
    ];
  },
  async headers() {
    // CSP is strict in production (HTTPS expected, upgrade-insecure-requests
    // forces all mixed traffic to TLS). In dev the server runs on plain HTTP
    // (localhost:3000) and upgrade-insecure-requests would rewrite every
    // /_next/* chunk + img src to https://localhost:3000, which has no TLS —
    // the JS chunks 404, React never hydrates, and client event handlers
    // (e.g. SubscribeButton) are silently dead. We drop the directive in dev
    // so the e2e browser can load the bundle over HTTP.
    const isDev = process.env["NODE_ENV"] !== "production";
    // `unsafe-eval` is needed only for `next dev`'s eval-source-map source maps
    // (the production bundle has zero `eval(` / `new Function(` calls). Splitting
    // it out of the production `script-src` is the security fix — see P13-05.
    const scriptSrcProd =
      "'self' 'unsafe-inline' https://accounts.google.com/gsi/client https://www.clarity.ms https://scripts.clarity.ms https://js.stripe.com https://static.cloudflareinsights.com https://us-assets.i.posthog.com https://www.googletagmanager.com https://pagead2.googlesyndication.com https://www.googletagservices.com https://partner.googleadservices.com https://tpc.googlesyndication.com https://ep2.adtrafficquality.google";
    const scriptSrcDev = `${scriptSrcProd} 'unsafe-eval'`;
    // Sentry + PostHog client-side telemetry: connect-src must allow Sentry ingest
    // and PostHog US cloud endpoints or client DSN / $pageview transport silently
    // fails in production (and triggers CSP rejections on Mobile Safari).
    const connectSrc =
      "'self' https://accounts.google.com/gsi/ https://accounts.google.com https://www.clarity.ms https://*.clarity.ms https://*.vercel-insights.com https://api.stripe.com https://*.ingest.sentry.io https://*.ingest.us.sentry.io https://cloudflareinsights.com https://us.i.posthog.com https://us-assets.i.posthog.com https://www.googletagmanager.com https://www.google-analytics.com https://region1.google-analytics.com https://pagead2.googlesyndication.com https://*.g.doubleclick.net https://ep1.adtrafficquality.google https://ep2.adtrafficquality.google";
    const baseCsp = [
      "default-src 'self'",
      "base-uri 'self'",
      "form-action 'self' https://accounts.google.com",
      "object-src 'none'",
      "frame-ancestors 'self'",
      `script-src ${isDev ? scriptSrcDev : scriptSrcProd}`,
      "style-src 'self' 'unsafe-inline' https://accounts.google.com/gsi/style",
      "img-src 'self' data: blob: https:",
      "font-src 'self' data: https:",
      `connect-src ${connectSrc}`,
      "frame-src https://accounts.google.com/gsi/ https://accounts.google.com https://js.stripe.com https://googleads.g.doubleclick.net https://tpc.googlesyndication.com https://www.google.com https://ep2.adtrafficquality.google",
      "worker-src 'self' blob:",
    ];
    const cspValue = isDev
      ? [...baseCsp].join("; ")
      : [...baseCsp, "upgrade-insecure-requests"].join("; ");
    return [
      // Free embed widgets (DEC-017) — iframe distribution. Framing is allowed
      // here via CSP frame-ancestors; the X-Frame-Options entry below is scoped
      // to exclude /embed so the two never land on the same response.
      {
        source: "/embed/:path*",
        headers: [
          { key: "Content-Security-Policy", value: "frame-ancestors *" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          {
            key: "Strict-Transport-Security",
            value: "max-age=63072000; includeSubDomains; preload",
          },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          {
            key: "Permissions-Policy",
            value: "camera=(), microphone=(), geolocation=()",
          },
        ],
      },
      // X-Frame-Options: DENY on every route EXCEPT /embed. Next applies every
      // matching source, so a broad "/(.*)" would re-add DENY to the embed
      // response — shipping DENY alongside "frame-ancestors *". Browsers that
      // implement CSP2 ignore XFO when frame-ancestors is present, so the embed
      // still framed, but anything honouring XFO (older WebViews, scanners,
      // proxies) would refuse it. Excluding /embed here is what actually makes
      // the free Edge Index badge embeddable.
      {
        source: "/((?!embed$|embed/).*)",
        headers: [
          { key: "Content-Security-Policy", value: cspValue },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          {
            key: "Strict-Transport-Security",
            value: "max-age=63072000; includeSubDomains; preload",
          },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          {
            key: "Cross-Origin-Opener-Policy",
            value: "same-origin-allow-popups",
          },
          {
            key: "Permissions-Policy",
            value:
              'camera=(), microphone=(), geolocation=(), payment=(self "https://js.stripe.com"), identity-credentials-get=(self "https://accounts.google.com")',
          },
        ],
      },
    ];
  },
};

export default nextConfig;
