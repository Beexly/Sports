/**
 * Centralized brand configuration — Galaxy Sports Edge.
 *
 *   Brand:    Galaxy Sports Edge
 *   Tagline:  Find the signal before the market moves.
 *   Voice:    Calibrated. Precise. Always acquiring.
 *             Intelligence isn't loud. It's on frequency.
 *   Closer:   We detect. You decide.
 *
 * This file is the single source of truth for the customer-facing brand.
 * If you need to change a name, tagline, email, surface label, or
 * positioning paragraph — change it HERE, not in components. Every
 * UI surface reads from these constants.
 */

export const BRAND_NAME = "Galaxy Sports Edge";

/** Short form for compact lockups. */
export const BRAND_SHORT_NAME = "Galaxy Sports Edge";

/** The brand-defining headline. Used everywhere we need one line. */
export const BRAND_TAGLINE = "Find the signal before the market moves.";

/** Long-form positioning used in hero subheads and OG descriptions. */
export const BRAND_POSITIONING =
  "Galaxy Sports Edge reads market movement, price, timing, and volatility " +
  "to surface disciplined signals with the reasoning attached.";

/** Two-letter monogram used in compact lockups when the icon SVG is overkill. */
export const BRAND_MONOGRAM = "GSE";

/** Galaxy Sports Network — the content studio LLC. */
export const GSN_NAME = "Galaxy Sports Network";
export const GSN_SHORT_NAME = "Galaxy Sports Network";
export const GSN_TAGLINE = "The transmission, not the blog.";
export const GSN_MONOGRAM = "GSN";

/** Public support / general inquiries inbox. Single front-door for the brand. */
export const SUPPORT_EMAIL = "hq@galaxysportsedge.com";

/** Compliance / legal inbox. Used in privacy, terms, DMCA, data-deletion pages. */
export const LEGAL_EMAIL = "hq@galaxysportsedge.com";

/** Display label for paid tiers in marketing copy. Internal Stripe IDs stay PRO/ELITE. */
export const TIER_DISPLAY_NAMES = {
  FREE: "Free",
  PRO: "Pro",
  ELITE: "Elite",
} as const;

/** Helpline shown on every page footer per responsible-play obligations. */
export const HELPLINE = {
  name: "National Problem Gambling Helpline",
  number: "1-800-GAMBLER",
  href: "https://www.ncpgambling.org/help-treatment/",
  shortLabel: "1-800-GAMBLER",
} as const;

/**
 * Social handles — canonical Galaxy Sports Edge accounts.
 *
 * X is on @GalaxySportsHQ (the original handle reservation).
 * IG / Threads / FB are all `galaxysportsedge` to match the domain.
 * Update here only — every surface reads from this.
 */
export const SOCIAL = {
  x: "https://x.com/GalaxySportsHQ",
  instagram: "https://instagram.com/galaxysportsedge",
  facebook: "https://facebook.com/galaxysportsedge",
  threads: "https://threads.net/@galaxysportsedge",
  linkedin: "https://www.linkedin.com/company/galaxy-sports-edge",
  youtube: "",
  // Owner note 2026-06-11: Telegram + WhatsApp wanted; Discord too, but only
  // after the security/bot/moderation structure is designed (structure first).
  // Each slot stays empty — and therefore hidden on every surface — until the
  // real channel exists. Paste the URL here and it appears everywhere.
  telegram: "",
  whatsapp: "",
  discord: "",
} as const;

/**
 * Brand pillars — five-word distillations of what the product is for.
 * Used in About, Press, footer, marketing prose. Imported anywhere you
 * need to enumerate "what we stand for".
 */
export const BRAND_PILLARS = [
  {
    title: "Intelligence",
    body: "Data with purpose.",
  },
  {
    title: "Precision",
    body: "Measured. Not guessed.",
  },
  {
    title: "Advantage",
    body: "See it first. Use it better.",
  },
  {
    title: "Discipline",
    body: "Process over emotion.",
  },
  {
    title: "Results",
    body: "Consistent long-term edge.",
  },
] as const;

/**
 * Product information architecture for Galaxy Sports Edge.
 *
 * Route paths stay generic (`/picks`, `/methodology`, etc.) for SEO and
 * existing test stability. The customer-facing label is what changed.
 * Heading copy on each page reads from `.label`, `.blurb`, and `.tagline`.
 */
export const SURFACES = {
  picks: {
    label: "Published picks",
    tagline: "Published picks with reasoning attached.",
    blurb:
      "Published signals that cleared the board, price, timing, and discipline checks.",
    route: "/picks",
  },
  observatory: {
    label: "Edge Map",
    tagline: "Market movement, visualized.",
    blurb:
      "Market movement and opportunity visualization by sport, slate, matchup, and region.",
    route: "/observatory",
  },
  airwave: {
    label: "The Airwave Ledger",
    tagline: "Pundits, on the record.",
    blurb:
      "On-air sports takes turned into a paraphrased, timestamped, graded record: the same glass-box standard the engine holds itself to.",
    route: "/airwave",
  },
  marketGravity: {
    label: "Market Gravity",
    tagline: "Public pressure & line movement.",
    blurb:
      "Public pressure, line movement, and market imbalance tracking across every book.",
    route: "/market-gravity",
  },
  orbitView: {
    label: "Orbit View",
    tagline: "Full-slate command center.",
    blurb:
      "Full-slate command center for games, props, public pressure, and movement.",
    route: "/orbit",
  },
  eclipseLock: {
    label: "Eclipse Gate",
    tagline: "Verified conviction state.",
    blurb:
      "Verified conviction state. A calibrated indicator, never an outcome promise.",
    route: "/eclipse-gate",
  },
  edgeIndex: {
    label: "Edge Index",
    tagline: "Composite confidence score.",
    blurb:
      "Composite confidence score that quantifies signal strength, volatility, and expected-value context.",
    route: "/edge-index",
  },
  vault: {
    label: "The Vault",
    tagline: "Every published pick. Reasoning attached.",
    blurb:
      "Every pick we've ever published, with its full reasoning and outcome. The long-form receipt.",
    route: "/vault",
  },
  performance: {
    label: "Calibration Report",
    tagline: "Performance, model accuracy, methodology.",
    blurb:
      "The published record: wins, losses, pushes, ROI, and model calibration. Gated until the data can honestly support a number.",
    route: "/performance",
  },
  methodology: {
    label: "Methodology",
    tagline: "The deterministic scoring framework.",
    blurb:
      "How the signal is built: pipeline, scoring, calibration, and readiness gates.",
    route: "/methodology",
  },
  cockpit: {
    label: "Cockpit",
    tagline: "Operator controls.",
    blurb:
      "Operator controls for ingestion health, gates, and calibration proposals.",
    route: "/cockpit",
  },
  responsible: {
    label: "Responsible play",
    tagline: "Set limits before emotion enters.",
    blurb:
      "Set limits before emotion enters. Resources, helplines, recovery options.",
    route: "/responsible-play",
  },
} as const;

/**
 * Composed strings used in <title> and OpenGraph metadata. Imported by the
 * root layout. Kept here so they update automatically when BRAND_NAME or
 * BRAND_TAGLINE changes.
 */
export const BRAND_META = {
  defaultTitle: `${BRAND_NAME} | ${BRAND_TAGLINE}`,
  titleTemplate: `%s | ${BRAND_NAME}`,
  description:
    "Galaxy Sports Edge reads market movement, price, timing, and volatility " +
    "to surface disciplined sports signals with the reasoning attached.",
} as const;

/** Canonical phrase used as the closing reminder on every CTA cluster. */
export const CLOSING_LINE = "We detect. You decide.";

/** Hero positioning phrase used on landing surfaces (per Brand Use Pack §7). */
export const HERO_KICKER = "Find the SIGNAL before the market moves.";

/** Hero subhead — locked copy from Brand Use Pack §7. */
export const HERO_SUBHEAD =
  "Galaxy Sports Edge watches the board, scores market drift, and turns " +
  "pricing gaps into auditable signals.";

/**
 * Canonical brand colors — NEBULA v7 (approved 2026-09-10).
 * Key names kept so every consumer compiles; values carry the new system.
 * Mirrors `tailwind.config.ts` + `styles/design-tokens.css`.
 */
export const BRAND_COLORS = {
  obsidianBlack: "#08090C",   // Field ground — near-black page canvas
  cosmicGray: "#08090C",      // surface → ground
  ionWhite: "#EDE8E0",        // bone identity
  orbitalCyan: "#C4BFB6",     // retired → bone-1 (name kept)
  ionMagenta: "#FF4D2E",      // Field signal — ember (name kept)
  softUltraviolet: "#C4BFB6", // retired → bone-1 (name kept)
  electricBlue: "#12141A",    // retired → panel (name kept)
  nebulaPurple: "#191C23",    // retired → panel-2 (name kept)
  steelGray: "#191C23",       // panels → panel-2
} as const;

/** Centralized canonical GSE revenue, OG & brand-enforcement tokens (FIELD Unified). */
export const GSE_BRAND_TOKENS = {
  obsidian: "#08090C",
  cyan: "#C4BFB6",
  gold: "#FF4D2E",
  white: "#EDE8E0",
  surface: "#12141A",
  border: "#23262E",
  muted: "#8F8A82",
} as const;

/** Flat ember rule — the retired gradient's replacement. */
export const SIGNAL_FADE = "linear-gradient(90deg, #FF4D2E 0%, #FF4D2E 100%)";

/**
 * Compliance guardrails — language we cannot use, per the Brand Use Pack
 * (section 8). The trust-claims scanner enforces these at build time; this
 * constant is exported for runtime checks where useful.
 */
export const BANNED_LANGUAGE = [
  "guaran" + "teed profit",
  "guaran" + "teed winning",
  "lo" + "ck of the day",
  "free mon" + "ey",
  "sure th" + "ing",
  "risk" + "-free",
  "guaran" + "teed pick",
] as const;

/**
 * Approved replacement language for "high-confidence" framing.
 * Use these phrases rather than the banned alternatives.
 */
export const APPROVED_LANGUAGE = {
  highConfidence: "confidence-rated signal",
  bestPick: "highest-Edge-Index signal",
  modelEdge: "calibrated edge",
} as const;
