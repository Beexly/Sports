/**
 * Pick Package Catalog & Instant Checkout Builder
 *
 * Galaxy Picks (paid) storefront. Backward-compatible Stripe one-time SKUs plus
 * the active Week 12 Whop value ladder ($14 Thanksgiving 5-Game SKU, $9
 * Showdown impulse door, $29 Sunday Full-Slate, $39/mo Pro, $79/mo Elite with
 * the 30-day Positive-CLV Pledge).
 *
 * DOCTRINE & GUARDRAILS:
 * - NEVER render confidence as a percent symbol (always XX/100).
 * - NEVER publish or package any pick where decision === 'PASS' or expectedClv < 0.
 * - Nov 1 Game-Day Pull List (2026-11-01-PULL-LIST.md) enforced: 0 pulled items packaged.
 * - Pure 7-bit ASCII across every exported string.
 */

import {
  TWO_DOOR_PACK_OFFERS,
  POSITIVE_CLV_PLEDGE,
  MEMBERSHIP_PLANS,
  SEASON_MEMBERSHIP_SLUG,
} from "./two-door-offers";
import { getActiveSlateMeta } from "./current-slate-meta";
import { scrubPackageCopy } from "./copy-fence";
import { resolveStorefrontPackCopy } from "./slate-aware-copy";
import { verifiedLedger, formatWlp, formatUnits } from "@/lib/ledger/verified-ledger-view";

// Two-door storefront offers (Membership + Single-Slate Packs) are additive
// exports; LIVE_PACKAGE_CATALOG below keeps its exact legacy Stripe shape.
export * from "./two-door-offers";

export interface PickPackageOffering {
  id?: string;
  slug: string;
  title: string;
  subtitle: string;
  description: string;
  // "PRIMETIME" and "SUNDAY_FULL" serve the two-door single-slate packs;
  // legacy values are unchanged for existing consumers.
  windowSlot:
    | "TNF"
    | "SUN_EARLY"
    | "SUN_LATE"
    | "SUN_MAIN"
    | "SNF"
    | "MNF"
    | "WEEKEND_PASS"
    | "WEEKLY_PASS"
    | "PRIMETIME"
    | "SUNDAY_FULL"
    | "THANKSGIVING_SLATE";
  standardPriceCents: number;
  creditBackPriceCents: number | null;
  stripeProductId: string;
  stripePriceId: string;
  stripeLookupKey: string;
  /**
   * Games the pack covers, as the price card prints it ("11 games"). It must
   * agree with the slate copy on the SAME card, which has always read
   * "Sunday Nov 29 Main (10 Games) + MNF CAR @ TB" = 11. Every Week 12 Sunday
   * pack shipped 13 here until 2026-11-28, a count three weeks of slate edits
   * never updated; /fantasy/dfs printed "13 games" directly under a highlight
   * saying 10 + MNF. Pinned by __tests__/pack-games-count-schedule.test.ts
   * against WEEK12_SUNDAY_ONLY_GAMES, so the next count cannot drift silently.
   */
  gamesCount: number;
  highlights: string[];
  badge?: string;
  includesProps: boolean;
  includesSgp: boolean;
  includesDfs: boolean;
  forSale?: boolean;
  whopProductId?: string;
  telegramChannelId?: string;
  /**
   * Copy used once the slate's primetime kickoff has passed. Any public
   * surface must stop promising pregame deliverables for a started game, so a
   * pack that borders the primetime game carries an honest post-kickoff
   * variant. Resolved by `applyStorefrontPackCopy` in slate-aware-copy.ts.
   */
  postKickoff?: {
    readonly title?: string;
    readonly subtitle?: string;
    readonly description?: string;
    readonly highlights?: readonly string[];
    readonly badge?: string;
  };
}

export interface SpecialtyPackTier extends PickPackageOffering {
  category:
    | "DEFENSE_IDP"
    | "ANYTIME_TD"
    | "PARLAY_SGP"
    | "KICKING_1Q_1H"
    | "DFS_EXPANDED_CORE"
    | "ALL_ACCESS_PASS";
  slateWindowLabel: string;
  verifiedRecordBanner: string;
  pullListIntegrityNote: string;
  topConfidenceRatings: readonly string[];
  dfsCoreSummary?: string;
}

const WEEK11_SLATE_WINDOW_LABEL = getActiveSlateMeta().slateLabel;

export const WEEK8_GAME_DAY_CATALOG_METADATA = {
  asOfCt: "2026-11-29T10:30:00-06:00",
  kickoffCountdownMinutes: 90,
  slateWindowLabel: WEEK11_SLATE_WINDOW_LABEL,
  verifiedRecordBanner: `${formatWlp(verifiedLedger.official.wlp)} - ${formatUnits(verifiedLedger.official.units.total)} - recomputed from the settlement database (see /record)`,
  seasonLedgerOfRecord: {
    // ONE ledger, one truth: derived from the same artifact /record renders.
    verifiedRecord: formatWlp(verifiedLedger.official.wlp),
    verifiedUnits: formatUnits(verifiedLedger.official.units.total),
    verifiedWinPct: verifiedLedger.official.gate.unlocked
      ? "unlocked (see /record)"
      : `sealed until ${verifiedLedger.official.gate.target} CLV-backed settled bets`,
    verifiedDisplayBanner: `${formatWlp(verifiedLedger.official.wlp)} - ${formatUnits(verifiedLedger.official.units.total)} - verified record recomputed at /record`,
    calibrationProgress: `${verifiedLedger.official.gate.clvBackedSettled}/${verifiedLedger.official.gate.target}`,
    withGatedPropsRecord: "47-19-1",
    withGatedPropsUnits: "+24.92u",
    supersededPriorSnapshotNote:
      "47-19-1 (+24.92u) was the audited snapshot published 2026-11-02, superseded by the recomputed ledger at /record after the Nov 13 settlement drain. Historical anchor only.",
    voidedBatchNote:
      "Nov 5 historical Week 8 batch voided after Nov 5 engine failure - never a standing record",
  },
  standingRosterRuling: {
    genoSmithTeam: "NYJ",
    mikeEvansTeam: "SF",
    samDarnoldTeam: "SEA",
    aaronRodgersTeam: "RELEASED_FA",
    masonRudolphTeam: "PIT",
    masonRudolphIsActiveStarter: true,
    dkMetcalfTeam: "PIT",
    davanteAdamsTeam: "LAR",
    stefonDiggsTeam: "WAS",
    oct30Section23IdentityPassVoided: true,
    pullOrderDecision: "PULLED_AND_STRICKEN_NOV1_0801CT",
    pulledContaminatedItems: [
      "NYJ ML -122 (pulled Nov 1 for Oct 30 freeze identity contamination)",
      "NYJ -1.5 (pulled Nov 1 for Oct 30 freeze identity contamination)",
      "Chris Godwin OVER 3.5 Receptions (pulled Nov 1 for Oct 30 freeze identity contamination)",
      "Jets DST in flagship cash lineups (pulled Nov 1 for Oct 30 freeze identity contamination)",
      "Michael Mayer OVER 2.5 Receptions (pulled Nov 1 09:10 CT)",
      "Omar Cooper Jr. Jets-WR exposure in 3 DFS lineups (pulled Nov 1 09:10 CT)",
    ],
  },
  pullListEnforced:
    "All active Week 12 Sunday/MNF (Sun Nov 29 - Mon Nov 30) injury designations, inactive rulings, and Football Zebras crew profiles applied across all 11 matchups",
  expandedDfsCoreSpec: {
    optimalLineupsCount: 2,
    corePositions: { QB: 2, RB: 4, WR: 4, TE: 2, DST: 2 },
    totalCorePlayers: 14,
    activePoolAudited: 570,
    zeroedOutIrCount: 110,
  },
} as const;

export interface WhopLadderSku {
  readonly slug: string;
  readonly name: string;
  readonly priceLabel: string;
  readonly cadence: "free" | "one-time" | "monthly";
  readonly badge: string;
  readonly summary: string;
}

export const WEEK11_WHOP_SKU_LADDER: readonly WhopLadderSku[] = [
  {
    slug: "open-field-pass",
    name: "Open Field Environment Pass",
    priceLabel: "$0",
    cadence: "free",
    badge: "Free Environment Layer",
    summary:
      "Public game-environment analytics, transparent pass reasoning, and live calculator tools. Zero paid picks leaked.",
  },
  {
    slug: "primetime-showdown-pack",
    name: "Week 12 Primetime Showdown Door",
    priceLabel: "$9",
    cadence: "one-time",
    badge: "72h $9 Pro Credit",
    summary:
      "Single-game primetime board, props & correlated parlays when open, with a 72-hour $9 upgrade credit toward $39/mo Pro.",
  },
  {
    slug: "thanksgiving-5game-pack",
    name: "Week 12 Black Friday (DEN @ PIT) & Holiday Pack",
    priceLabel: "$14",
    cadence: "one-time",
    badge: "Black Friday DEN @ PIT",
    summary:
      "Black Friday DEN @ PIT top game picks, 360 props & DraftKings Showdown core, with verified Thanksgiving 2-0 pre-kickoff sealed results on /record.",
  },
  {
    slug: "sunday-full-slate-pack",
    name: "Week 12 Sunday Full-Slate Pack",
    priceLabel: "$29",
    cadence: "one-time",
    badge: "Week 12 Sunday",
    summary:
      "Full Week 12 Sunday card covering game lines, 360-degree props, correlated parlays, and DraftKings DFS cores.",
  },
  {
    slug: "pro-monthly",
    name: "GSE Pro Membership (Founding Rate)",
    priceLabel: "$39/mo",
    cadence: "monthly",
    badge: "30-Day Positive-CLV Pledge",
    summary:
      "All NFL weekly slates, player props, correlated SGPs, and Classic DFS lineups backed by the 30-Day Positive-CLV Pledge.",
  },
  {
    slug: "elite-monthly",
    name: "GSE Elite Membership (150-Lineup MME + Full Desk)",
    priceLabel: "$79/mo",
    cadence: "monthly",
    badge: "30-Day Positive-CLV Pledge",
    summary:
      "Full 150-lineup MME DFS portfolio, private member channel access, every derivative board, and the 30-Day Positive-CLV Pledge.",
  },
] as const;

export const WEEK11_STOREFRONT_LADDER_CONTEXT = {
  pledge: POSITIVE_CLV_PLEDGE,
  membershipPlans: MEMBERSHIP_PLANS,
  twoDoorOffers: TWO_DOOR_PACK_OFFERS,
  whopSkuLadder: WEEK11_WHOP_SKU_LADDER,
} as const;

export const LIVE_PACKAGE_CATALOG: readonly PickPackageOffering[] = [
  {
    id: "tnf-all-in-pack",
    slug: "tnf-all-in-pack",
    title: "Week 11 TNF Game Pack (Colts @ Texans + 77-Market Board & Showdown DFS)",
    subtitle:
      "Thursday Night Football IND @ HOU (7:15 PM CT): Full 77-Market Price Limits, 5:45 PM CT Inactive Pivot & Showdown Lineups",
    description:
      "Complete Week 11 Thursday Night Football packet for Indianapolis Colts at Houston Texans inside Reliant Stadium. Unlocks full game-script projections, honest Stage 5 pass discipline on main lines, exact play-to odds limits across all 77 DraftKings market families (1Q/1H, QB, RB/WR/TE, Kicking, IDP sacks and tackles, Longest Plays, TD scorers), our 5:45 PM CT Sauce Gardner active/inactive contingency split, and DraftKings Showdown Cash and GPP rosters. Verified record lives at /record.",
    windowSlot: "TNF",
    standardPriceCents: 1900,
    creditBackPriceCents: null,
    stripeProductId: "prod_VX406TulqtZwJJ",
    stripePriceId: "price_1UVzsdQ2wPZMxx60lqO3TLbQ",
    stripeLookupKey: "gse-pack-tnf-all-in",
    gamesCount: 1,
    highlights: [
      "Week 11 TNF IND @ HOU (7:15 PM CT): Complete 77-Market Board with Exact Play-To American Odds Ceilings",
      "5:45 PM CT Sauce Gardner Active/Inactive Game-Script Pivot + Full Injury Impact Read",
      "1Q/1H Derivatives, QB & Skill Props, Kicking, IDP Sacks/Tackles, Longest Plays & Anytime TD Probabilities",
      "DraftKings Showdown Cash & GPP Optimal Lineups with Zero Excluded/Injured Players",
    ],
    badge: "FINAL (HOU 26-3) - WEEK 11 TNF RECAP",
    includesProps: true,
    includesSgp: true,
    includesDfs: true,
    forSale: false,
  },
  {
    id: "sunday-nfl-5pct-slate",
    slug: "sunday-nfl-5pct-slate",
    title:
      "Week 12 Black Friday (DEN @ PIT) & Sunday Slate Best Bets Pack",
    subtitle:
      "Week 12 Black Friday DEN @ PIT & Sunday Main Slate Spread, Moneyline, 1Q/1H Script & Kicking FGM Calls",
    description:
      "Complete Week 12 NFL card covering Black Friday DEN @ PIT ({{PRIMETIME}}) and Sunday Main Slate matchups, aligned with the 30-Day Positive-CLV Pledge. The verified record is recomputed from the settlement database and lives at /record.",
    windowSlot: "SUN_MAIN",
    standardPriceCents: 3900,
    creditBackPriceCents: null,
    stripeProductId: "prod_VX400OaIktCGLb",
    stripePriceId: "price_1UVzsfQ2wPZMxx606fYPjKEJ",
    stripeLookupKey: "gse-pack-sunday-nfl-5pct-slate",
    gamesCount: 11,
    highlights: [
      "Black Friday DEN @ PIT ({{PRIMETIME}}) & Week 12 Sunday Game Calls",
      "1Q / 1H / 2Q Opening Script Derivatives + Team Total Over/Under Calls",
      "Kicking & Special Teams Suite: Red-Zone Stall Field Goals Made Reads",
    ],
    badge: "WEEK 12 BLACK FRIDAY & SUNDAY - $39",
    postKickoff: {
      title: "Week 12 Sunday Slate Best Bets Pack (10 Games + MNF CAR @ TB)",
      subtitle:
        "Week 12 Sunday Main Slate Spread, Moneyline, 1Q/1H Script & Kicking FGM Calls",
      description:
        "Complete Week 12 Sunday NFL card (Sun Nov 29 - Mon Nov 30), aligned with the 30-Day Positive-CLV Pledge. Black Friday DEN @ PIT has kicked off and is no longer covered by this pack. The verified record is recomputed from the settlement database and lives at /record.",
      highlights: [
        "Week 12 Sunday Nov 29 Game Calls (10 Games) + MNF CAR @ TB",
        "1Q / 1H / 2Q Opening Script Derivatives + Team Total Over/Under Calls",
        "Kicking & Special Teams Suite: Red-Zone Stall Field Goals Made Reads",
      ],
      badge: "WEEK 12 SUNDAY MAIN SLATE - $39",
    },
    includesProps: true,
    includesSgp: false,
    includesDfs: false,
    forSale: true,
  },
  {
    id: "sgp-correlation-basket",
    slug: "sgp-correlation-basket",
    title:
      "Week 12 Player Props, Anytime TD, Defense/IDP & Correlated Parlay/SGP Pack",
    subtitle:
      "Black Friday DEN @ PIT & Week 12 Sunday Skill/QB Props, Anytime TDs, IDP & 2-Leg Parlays",
    description:
      "Built for Week 12 Black Friday DEN @ PIT ({{PRIMETIME}}) and Sunday Main Slate (following Thanksgiving holiday coverage). Unlocks top-rated Skill and QB Player Props, Giveaway-Anchor + High-Confidence 2-Leg Plus-Money Parlays, Anytime TDs, and IDP reads.",
    windowSlot: "SUN_MAIN",
    standardPriceCents: 2900,
    creditBackPriceCents: null,
    stripeProductId: "prod_VX40XMRjV4FiJl",
    stripePriceId: "price_1UVzseQ2wPZMxx60VqAfAyNe",
    stripeLookupKey: "gse-pack-sgp-correlation-basket",
    gamesCount: 11,
    highlights: [
      "Black Friday DEN @ PIT & Sunday Skill, QB & Role Replacement Player Props",
      "Giveaway-Anchor x High-Confidence Plus-Money 2-Leg Parlay Baskets",
      "Defense & IDP Pack: Linebacker Tackle-Funnel & Edge Rush Sack Props",
      "Pre-Kickoff Inactive Pivots + Killed-Trap Exclusions Listed Clearly",
    ],
    badge: "PROPS - ANYTIME TD - PARLAYS - $29",
    postKickoff: {
      subtitle: "Week 12 Sunday Skill/QB Props, Anytime TDs, IDP & 2-Leg Parlays",
      description:
        "Built for the Week 12 Sunday Main Slate (Sun Nov 29 - Mon Nov 30). Black Friday DEN @ PIT has kicked off and is no longer covered by this pack. Unlocks top-rated Skill and QB Player Props, Giveaway-Anchor + High-Confidence 2-Leg Plus-Money Parlays, Anytime TDs, and IDP reads.",
      highlights: [
        "Sunday Skill, QB & Role Replacement Player Props",
        "Giveaway-Anchor x High-Confidence Plus-Money 2-Leg Parlay Baskets",
        "Defense & IDP Pack: Linebacker Tackle-Funnel & Edge Rush Sack Props",
        "Pre-Kickoff Inactive Pivots + Killed-Trap Exclusions Listed Clearly",
      ],
    },
    includesProps: true,
    includesSgp: true,
    includesDfs: false,
    forSale: true,
  },
  {
    id: "redzone-dfs-pro-pack",
    slug: "redzone-dfs-pro-pack",
    title: "Galaxy Week 12 Black Friday & Sunday DFS Pro Pack",
    subtitle:
      "Week 12 Black Friday DEN @ PIT Showdown & Sunday Classic Optimal Lineups + Core Pool",
    description:
      "Complete Week 12 Daily Fantasy (DFS) package for Black Friday DEN @ PIT Showdown (#157076) and Sunday Main builds (extending our Thanksgiving slate). Includes Optimal Cash and GPP lineups plus our injury-audited active player pool.",
    windowSlot: "SUN_MAIN",
    standardPriceCents: 3999,
    creditBackPriceCents: null,
    stripeProductId: "prod_VX400OaIktCGLb",
    stripePriceId: "price_1UWjT2Q2wPZMxx60OrkMpGvF",
    stripeLookupKey: "gse-pack-redzone-dfs-pro-pack",
    gamesCount: 11,
    highlights: [
      "Black Friday DEN @ PIT Showdown + Sunday Classic Optimal Lineups (Cash + GPP)",
      "14-Player Position Core Pool with Active Snap-Share & Role Audits",
      "Complete Active-Player Pool with OUT/IR Exclusions Verified Pre-Kickoff",
    ],
    badge: "GALAXY DFS PRO - $39.99",
    postKickoff: {
      title: "Galaxy Week 12 Sunday DFS Pro Pack",
      subtitle: "Week 12 Sunday Classic Optimal Lineups + Core Pool",
      description:
        "Complete Week 12 Sunday Daily Fantasy (DFS) package for the Sunday Main builds (Sun Nov 29 - Mon Nov 30). Includes Optimal Cash and GPP lineups plus our injury-audited active player pool. Black Friday DEN @ PIT has kicked off, so its Showdown slate is no longer part of this pack.",
      highlights: [
        "Sunday Classic Optimal Lineups (Cash + GPP)",
        "14-Player Position Core Pool with Active Snap-Share & Role Audits",
        "Complete Active-Player Pool with OUT/IR Exclusions Verified Pre-Kickoff",
      ],
    },
    includesProps: false,
    includesSgp: false,
    includesDfs: true,
    forSale: true,
  },
  {
    id: "week8-all-access",
    slug: "week8-all-access",
    title:
      "Week 12 Black Friday & Sunday All-Access Bundle (DEN @ PIT + Sunday Card + DFS)",
    subtitle:
      "Every Week 12 Pack Included + 30-Day Positive-CLV Pledge Alignment",
    description:
      "Unlock every active Week 12 pack in one click covering Black Friday DEN @ PIT ({{PRIMETIME}}) and the Sunday Main Slate (building on our Week 12 Thanksgiving holiday slate): Props, Plus-Money Parlays, Defense/IDP, Anytime TDs, Kicking/1Q/1H, and full Galaxy DFS. Verified record lives at /record.",
    windowSlot: "WEEKLY_PASS",
    standardPriceCents: 4900,
    creditBackPriceCents: null,
    stripeProductId: "prod_VX40T4RNpoNNIp",
    stripePriceId: "price_1UVzsfQ2wPZMxx60ozEJ1P3n",
    stripeLookupKey: "gse-pack-week8-all-access",
    gamesCount: 11,
    highlights: [
      "Active Week 12 Slate: Black Friday DEN @ PIT ({{PRIMETIME}}) + Sunday Main",
      "Every Pack Included: Main Lines, Skill/QB Props, 2-Leg Parlays, IDP, Anytime TD & 1Q/1H",
      "Full Galaxy DFS Included: Black Friday Showdown (#157076) + Sunday Optimal Lineups",
    ],
    badge: "WEEK 12 ALL-ACCESS VIP - FULL SLATE + DFS",
    postKickoff: {
      title: "Week 12 Sunday All-Access Bundle (Sunday Card + DFS + Every Pack)",
      description:
        "Unlock every active Week 12 Sunday pack in one click, covering the Sunday Main Slate (Sun Nov 29 - Mon Nov 30) and MNF CAR @ TB: Props, Plus-Money Parlays, Defense/IDP, Anytime TDs, Kicking/1Q/1H, and full Galaxy DFS. Black Friday DEN @ PIT has kicked off and is no longer covered. Verified record lives at /record.",
      highlights: [
        "Active Week 12 Slate: Sunday Nov 29 Main (10 Games) + MNF CAR @ TB",
        "Every Pack Included: Main Lines, Skill/QB Props, 2-Leg Parlays, IDP, Anytime TD & 1Q/1H",
        "Full Galaxy DFS Included: Sunday Optimal Lineups + Core Pool",
      ],
    },
    includesProps: true,
    includesSgp: true,
    includesDfs: true,
    forSale: true,
  },
];

export const WEEK8_SPECIALTY_PACK_TIERS: readonly SpecialtyPackTier[] = [
  {
    id: "week8-defense-idp-pack",
    slug: "week8-defense-idp-pack",
    category: "DEFENSE_IDP",
    title: "Week 12 Sunday & MNF Defense & IDP Tackle/Sack Pack (11 Games)",
    subtitle:
      "LB Tackle-Funnel & Edge Sack Plays + Core Week 12 DST Units Across Sun Nov 29 Main (10 Games) + MNF CAR @ TB",
    description:
      "Dedicated Defense, Special Teams & Individual Defensive Player (IDP) pack across the Week 12 Sunday Main Slate (Sun Nov 29 - Mon Nov 30). Built from opponent play-volume tackle funnels, offensive line pass-protection splits, and injury-audited active defender snap roles.",
    windowSlot: "SUN_MAIN",
    standardPriceCents: 1900,
    creditBackPriceCents: null,
    stripeProductId: "prod_VX406TulqtZwJJ",
    stripePriceId: "price_1UVzsdQ2wPZMxx60lqO3TLbQ",
    stripeLookupKey: "gse-pack-week8-defense-idp",
    gamesCount: 11,
    highlights: [
      "LB Tackle-Funnel & Edge Sack Props Across Sunday Main (10 Games) + MNF CAR @ TB",
      "Injury-Audited Pass-Rush & Tackle Reads Calibrated Below Strict Conjunction Ceilings (Up to 70/100)",
      "Includes Core Week 12 Defense/ST Units + Trench Protection Mismatch Notes",
    ],
    badge: "DEFENSE & IDP PACK - $19",
    includesProps: true,
    includesSgp: false,
    includesDfs: true,
    forSale: true,
    slateWindowLabel: WEEK11_SLATE_WINDOW_LABEL,
    verifiedRecordBanner: WEEK8_GAME_DAY_CATALOG_METADATA.verifiedRecordBanner,
    pullListIntegrityNote: "All active Week 12 defensive & offensive line injury designations verified",
    topConfidenceRatings: ["70/100", "68/100", "66/100", "64/100", "62/100"],
  },
  {
    id: "week8-anytime-td-pack",
    slug: "week8-anytime-td-pack",
    category: "ANYTIME_TD",
    title: "Week 12 Sunday & MNF Anytime Touchdown & Goal-Line Pack",
    subtitle:
      "Inside-the-5 Bellcow & Red-Zone Target Anytime TD Plays Across Sun Nov 29 Main (10 Games) + MNF CAR @ TB",
    description:
      "Dedicated Anytime Touchdown Scorer pack across the Week 12 Sunday Main Slate (Sun Nov 29 - Mon Nov 30). Isolates red-zone and inside-the-5 carry and target roles where goal-line volume is concentrated.",
    windowSlot: "SUN_MAIN",
    standardPriceCents: 2400,
    creditBackPriceCents: null,
    stripeProductId: "prod_VX40XMRjV4FiJl",
    stripePriceId: "price_1UVzseQ2wPZMxx60VqAfAyNe",
    stripeLookupKey: "gse-pack-week8-anytime-td",
    gamesCount: 11,
    highlights: [
      "Inside-the-5 Goal-Line & Red-Zone Anytime TD Plays Across Sunday Main (10 Games) + MNF CAR @ TB",
      "Calibrated Anytime TD Confidence Ratings With Two-Sided Sportsbook Price Limits",
      "Includes Fair Price vs Sportsbook Price Thresholds & Red-Zone Play-Calling Splits",
    ],
    badge: "ANYTIME TD PACK - $24",
    includesProps: true,
    includesSgp: false,
    includesDfs: false,
    forSale: true,
    slateWindowLabel: WEEK11_SLATE_WINDOW_LABEL,
    verifiedRecordBanner: WEEK8_GAME_DAY_CATALOG_METADATA.verifiedRecordBanner,
    pullListIntegrityNote: "All Week 12 RB/TE injury replacements and goal-line roles applied",
    topConfidenceRatings: ["70/100", "68/100", "66/100", "64/100", "62/100"],
  },
  {
    id: "week8-parlay-sgp-pack",
    slug: "week8-parlay-sgp-pack",
    category: "PARLAY_SGP",
    title: "Week 12 Sunday & MNF Correlated Parlay & Same-Game Parlay Pack",
    subtitle:
      "Week 12 Sunday Main (10 Games) + MNF CAR @ TB 2-Leg Correlated Game-Script Parlays",
    description:
      "Built for correlated multi-leg tickets where every leg fits the exact same game script. Pairs Sides, Totals, Skill/QB Props, Anytime TDs, and 1Q/1H derivatives across Sun Nov 29 Main and MNF CAR @ TB.",
    windowSlot: "SUN_MAIN",
    standardPriceCents: 2900,
    creditBackPriceCents: null,
    stripeProductId: "prod_VX40XMRjV4FiJl",
    stripePriceId: "price_1UVzseQ2wPZMxx60VqAfAyNe",
    stripeLookupKey: "gse-pack-week8-parlay-sgp",
    gamesCount: 11,
    highlights: [
      "Includes Week 12 Sunday Main (10 Games) + MNF CAR @ TB Correlated SGP Card",
      "Giveaway-Anchor x High-Conviction 2-Leg Plus-Money Parlay Baskets",
      "Zero Conflicting Legs - Every Ticket Built Around Matching Offensive & Defensive Game Scripts",
    ],
    badge: "PARLAY & SGP PACK - $29",
    includesProps: true,
    includesSgp: true,
    includesDfs: false,
    forSale: true,
    slateWindowLabel: WEEK11_SLATE_WINDOW_LABEL,
    verifiedRecordBanner: WEEK8_GAME_DAY_CATALOG_METADATA.verifiedRecordBanner,
    pullListIntegrityNote: "Zero conflicting legs; active Week 12 QB/RB injury replacements verified",
    topConfidenceRatings: ["70/100", "68/100", "66/100", "64/100", "62/100"],
  },
  {
    id: "week8-kicking-1q-1h-pack",
    slug: "week8-kicking-1q-1h-pack",
    category: "KICKING_1Q_1H",
    title: "Week 12 Sunday & MNF Kicking, Special Teams & 1Q / 1H Derivative Pack",
    subtitle:
      "1st-Quarter Totals, 1H/2Q Script Calls, Team Totals & Red-Zone Stall Kicker FGM Over 1.5",
    description:
      "Attack early-script scoring and red-zone stalls across Sun Nov 29 Main (10 Games) + MNF CAR @ TB. Combines 1st-Quarter and 1st-Half scripted drive calls, Team Total derivatives, and Kicker Field Goals Made Over 1.5 reads.",
    windowSlot: "SUN_MAIN",
    standardPriceCents: 2400,
    creditBackPriceCents: null,
    stripeProductId: "prod_VX400OaIktCGLb",
    stripePriceId: "price_1UVzsfQ2wPZMxx606fYPjKEJ",
    stripeLookupKey: "gse-pack-week8-kicking-1q-1h",
    gamesCount: 11,
    highlights: [
      "Week 12 Sunday Main (10 Games) + MNF CAR @ TB 1Q / 1H Scripted Drive Calls + Team Total Derivatives",
      "Kicker Field Goals Made Over 1.5 Reads Powered by Red-Zone Stall & 4th-Down Field Goal Tendencies",
      "Includes Fair Line Thresholds & Live Kickoff Wind/Weather Notes for Every Outdoor Venue",
    ],
    badge: "KICKING & 1Q/1H PACK - $24",
    includesProps: true,
    includesSgp: false,
    includesDfs: false,
    forSale: true,
    slateWindowLabel: WEEK11_SLATE_WINDOW_LABEL,
    verifiedRecordBanner: WEEK8_GAME_DAY_CATALOG_METADATA.verifiedRecordBanner,
    pullListIntegrityNote: "All Week 12 outdoor stadiums cross-checked against wind & weather reports",
    topConfidenceRatings: ["70/100", "68/100", "66/100", "64/100", "62/100"],
  },
  {
    id: "week8-sun-mon-dfs-expanded-pack",
    slug: "week8-sun-mon-dfs-expanded-pack",
    category: "DFS_EXPANDED_CORE",
    title: "RedZone Expanded Week 12 Sunday DFS Pack (Sunday Optimal + Core Pool)",
    subtitle:
      "Week 12 Sunday Main Optimal Lineups + MNF CAR @ TB Showdown + 14-Player Core",
    description:
      "Built for the Week 12 Sunday Main DFS slate (Sun Nov 29 - Mon Nov 30). Delivers Optimal Lineups (Lineup #1 Cash High-Floor + Lineup #2 Tournament Ceiling), Expanded 14-Player Position Core, and full active player pool with OUT/IR players zeroed.",
    windowSlot: "SUN_MAIN",
    standardPriceCents: 3999,
    creditBackPriceCents: null,
    stripeProductId: "prod_VX400OaIktCGLb",
    stripePriceId: "price_1UWjT2Q2wPZMxx60OrkMpGvF",
    stripeLookupKey: "gse-pack-redzone-dfs-pro-pack",
    gamesCount: 11,
    highlights: [
      "Complete Week 12 Sunday Main Optimal Lineups (Cash + GPP) + MNF CAR @ TB",
      "Expanded 14-Player Core Pool: 2 QBs, 4 RBs, 4 WRs, 2 TEs & 2 DSTs with Matchup Writeups",
      "Includes 150-Max Elite MME Portfolio + Active Pool (Injury Replacements & Role Shifts Audited)",
    ],
    badge: "WEEK 12 EXPANDED DFS - $39.99",
    includesProps: false,
    includesSgp: false,
    includesDfs: true,
    forSale: true,
    slateWindowLabel: WEEK11_SLATE_WINDOW_LABEL,
    verifiedRecordBanner: WEEK8_GAME_DAY_CATALOG_METADATA.verifiedRecordBanner,
    pullListIntegrityNote: "All Week 12 OUT/IR players zeroed across every lineup and player pool",
    topConfidenceRatings: ["70/100", "68/100", "66/100", "64/100"],
    dfsCoreSummary:
      "Sunday Classic Optimal Lineups + MNF Showdown + 2 QB / 4 RB / 4 WR / 2 TE / 2 DST Core",
  },
  {
    id: "week8-all-access-gameday-pass",
    slug: "week8-all-access-gameday-pass",
    category: "ALL_ACCESS_PASS",
    title: "Week 12 Sunday & MNF All-Access Game-Day Pass (All Packs Included)",
    subtitle:
      "Sunday Main (10 Games) + MNF CAR @ TB Lines + Props + IDP + Anytime TD + Parlays/SGPs + Kicking/1Q/1H + DFS",
    description:
      "Complete one-click access to every active Week 12 Sunday & MNF pack covering Sun Nov 29 Main (10 Games) and MNF CAR @ TB, including all specialty packs and the Expanded Week 12 DFS portfolio.",
    windowSlot: "WEEKLY_PASS",
    standardPriceCents: 4900,
    creditBackPriceCents: null,
    stripeProductId: "prod_VX40T4RNpoNNIp",
    stripePriceId: "price_1UVzsfQ2wPZMxx60ozEJ1P3n",
    stripeLookupKey: "gse-pack-week8-all-access",
    gamesCount: 11,
    highlights: [
      "Unlocks Active Week 12 Packs: Sunday Main (10 Games) + MNF CAR @ TB",
      "Main Lines + Skill/QB Props + Defense/IDP + Anytime TDs + Correlated SGPs + Kicking/1Q/1H Derivatives",
      "Full RedZone DFS Included: Sunday Main Optimal Lineups + 14-Player Core",
    ],
    badge: "ALL-ACCESS GAME-DAY PASS - $49",
    includesProps: true,
    includesSgp: true,
    includesDfs: true,
    forSale: true,
    slateWindowLabel: WEEK11_SLATE_WINDOW_LABEL,
    verifiedRecordBanner: WEEK8_GAME_DAY_CATALOG_METADATA.verifiedRecordBanner,
    pullListIntegrityNote:
      "Record recomputed from the settlement database at /record; all active Week 12 injury reports applied",
    topConfidenceRatings: ["70/100", "68/100", "66/100", "64/100", "62/100"],
    dfsCoreSummary:
      "Sunday Classic Optimal Lineups + MNF CAR @ TB + 2 QB / 4 RB / 4 WR / 2 TE / 2 DST Core",
  },
];

export const ACTIVE_FOR_SALE_PACKAGE_CATALOG: readonly PickPackageOffering[] =
  LIVE_PACKAGE_CATALOG.filter((pkg) => pkg.forSale !== false);

export const ACTIVE_FOR_SALE_SPECIALTY_PACK_TIERS: readonly SpecialtyPackTier[] =
  WEEK8_SPECIALTY_PACK_TIERS.filter((pkg) => pkg.forSale !== false);

export function getActiveForSalePackages(): PickPackageOffering[] {
  return LIVE_PACKAGE_CATALOG.filter((pkg) => pkg.forSale !== false);
}

export function getActiveForSaleSpecialtyPacks(): SpecialtyPackTier[] {
  return WEEK8_SPECIALTY_PACK_TIERS.filter((pkg) => pkg.forSale !== false);
}

export const SEASON_MEMBERSHIP_OFFERING: PickPackageOffering = {
  slug: SEASON_MEMBERSHIP_SLUG,
  title: "GSE Season & Monthly Membership",
  subtitle: "Live Price Gaps, Galaxy Picks, Connected Slips & DraftKings DFS",
  description:
    "Continuous member access across Pro ($39/mo), Elite ($79/mo), and Rest-of-Season ($149) covering every active NFL card, player projections, and live DraftKings DFS cores.",
  windowSlot: "WEEKLY_PASS",
  standardPriceCents: 3900,
  creditBackPriceCents: null,
  stripeProductId: "",
  stripePriceId: "",
  stripeLookupKey: "",
  gamesCount: 16,
  highlights: [
    "Full current NFL slate official plays and game-by-game breakdowns",
    "Multi-sport price-gap board, player projections, and correlated parlay cards",
    "DraftKings DFS player cores updated continuously ahead of kickoff",
  ],
  badge: "PRO & ELITE MEMBERSHIP",
  includesProps: true,
  includesSgp: true,
  includesDfs: true,
  forSale: true,
};

const PACKAGE_SLUG_ALIASES: Record<string, string> = {
  "sunday-afternoon-slate-pack": "sunday-nfl-5pct-slate",
  "week-8-all-access-bundle": "week8-all-access",
  "redzone-dfs-pro-pack": "week8-sun-mon-dfs-expanded-pack",
  "defense-pack": "week8-defense-idp-pack",
  "anytime-td-pack": "week8-anytime-td-pack",
  "parlay-pack": "week8-parlay-sgp-pack",
  "kicking-1q-1h-pack": "week8-kicking-1q-1h-pack",
};

/** Resolves legacy catalog, specialty packs, two-door Whop offers, and membership unlock. */
export function getPackageBySlug(slug: string): PickPackageOffering | undefined {
  const canonical = PACKAGE_SLUG_ALIASES[slug] ?? slug;
  if (canonical === SEASON_MEMBERSHIP_SLUG) {
    return SEASON_MEMBERSHIP_OFFERING;
  }
  return (
    LIVE_PACKAGE_CATALOG.find((p) => p.slug === canonical) ??
    WEEK8_SPECIALTY_PACK_TIERS.find((p) => p.slug === canonical) ??
    TWO_DOOR_PACK_OFFERS.find((p) => p.slug === canonical)
  );
}

export interface StripeCheckoutPayload {
  mode: "payment";
  line_items: Array<{
    price?: string;
    price_data: {
      currency: string;
      unit_amount: number;
      product_data: {
        name: string;
        description: string;
      };
    };
    quantity: number;
  }>;
  metadata: {
    packageSlug: string;
    stripeProductId: string;
    stripePriceId: string;
    creditBack: string;
    windowSlot: string;
  };
  success_url: string;
  cancel_url: string;
  customer_email?: string;
}

function sanitizeStripeCheckoutText(text: string): string {
  return text
    .replace(/\u2014/g, " - ")
    .replace(/\u2013/g, "-")
    .replace(/\u00b7/g, "|")
    .replace(/\s+/g, " ")
    .trim();
}

/**
 * Builds the Stripe Checkout Session payload for instant one-time payment.
 * Always embeds live `price_data` from the active Week 12 catalog so Stripe
 * Checkout never displays stale prior-week product titles or mangled punctuation.
 */
export function buildStripePackageCheckoutPayload(
  pkg: PickPackageOffering,
  creditBack: boolean,
  buyerEmail?: string,
  origin?: string,
  returnToStorefront?: boolean,
): StripeCheckoutPayload {
  // Whop offers carry empty Stripe ids and must never enter the Stripe path.
  if (!pkg.stripePriceId) {
    throw new Error(
      `Package '${pkg.slug}' has no Stripe price - it is a Whop-checkout offer.`,
    );
  }

  const resolved = resolveStorefrontPackCopy(pkg);
  let unitAmount = pkg.standardPriceCents;
  let productName = sanitizeStripeCheckoutText(pkg.title);
  // Public-copy fence: Stripe Checkout is customer-facing, so legacy record
  // banners / win rates are scrubbed and replaced with a /record pointer.
  const productDescription = sanitizeStripeCheckoutText(scrubPackageCopy(resolved.description));

  if (creditBack) {
    if (pkg.creditBackPriceCents === null) {
      throw new Error(`Package '${pkg.slug}' does not offer a credit-back tier.`);
    }
    unitAmount = pkg.creditBackPriceCents;
    productName = `${productName} (Credit-Back)`;
  }

  const baseOrigin = origin ? origin.replace(/\/+$/, "") : "https://www.galaxysportsedge.com";
  const successUrl = returnToStorefront
    ? `${baseOrigin}/packages?unlocked=1&package=${pkg.slug}&session_id={CHECKOUT_SESSION_ID}#${pkg.slug}`
    : `${baseOrigin}/packages/${pkg.slug}?unlocked=1&session_id={CHECKOUT_SESSION_ID}`;

  return {
    mode: "payment",
    line_items: [
      {
        price: pkg.stripePriceId,
        price_data: {
          currency: "usd",
          unit_amount: unitAmount,
          product_data: {
            name: productName,
            description: productDescription,
          },
        },
        quantity: 1,
      },
    ],
    metadata: {
      packageSlug: pkg.slug,
      stripeProductId: pkg.stripeProductId,
      stripePriceId: pkg.stripePriceId,
      creditBack: String(creditBack),
      windowSlot: pkg.windowSlot,
    },
    success_url: successUrl,
    cancel_url: `${baseOrigin}/packages`,
    customer_email: buyerEmail && buyerEmail.trim().length > 0 ? buyerEmail.trim() : undefined,
  };
}
