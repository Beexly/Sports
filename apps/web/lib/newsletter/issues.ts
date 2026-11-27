import { PUBLIC_RECORD_COUNTS, PUBLIC_RECORD_LINE } from "@/lib/ledger/public-record";

export type NewsletterIssue = {
  slug: string;
  number: number;
  title: string;
  publishedAt: string;
  lede: string;
  sections: Array<{ heading: string; body: string }>;
};

export const ISSUES: readonly NewsletterIssue[] = [
  {
    slug: "001-board-meeting-zero",
    number: 1,
    title: "Board Meeting Zero: honesty over hype",
    publishedAt: "2026-08-01T12:00:00.000Z",
    lede:
      "Why GSE ships dark instead of half-built, how No-Bet protects bankroll and brand, and the free paper Contest Bay now open for process practice.",
    sections: [
      {
        heading: "The rule",
        body: "Public surfaces are complete, waitlisted with a real form, readiness-sealed, or dark. We do not advertise unfinished product. Contest Bay is free skill paper only - no fees, no prizes, no wagering.",
      },
      {
        heading: "No-Bet of the week",
        body: "Pass when evidence chains fail freshness, rights, calibration agreement, or responsible-gaming boundaries. Passing is a first-class decision with the same audit trail as a fire.",
      },
      {
        heading: "Build note",
        body: "Glass Ledger posture: pre-kickoff commit, CLV vs efficient close, recompute path. Hit-rate marketing without coverage denominators stays banned by code.",
      },
      {
        heading: "Read next",
        body: "Podcast Ep 001 (honesty gates), methodology, and today's board when the readiness gate clears a published slate.",
      },
    ],
  },
  {
    slug: "002-selective-edge",
    number: 2,
    title: "Selective edge: coverage is the product",
    publishedAt: "2026-08-05T12:00:00.000Z",
    lede:
      "Full-slate hero rates are a trap. Selective conformal gates, props volume, and why silence beats a forced fire.",
    sections: [
      {
        heading: "Math in one line",
        body: "Fire on calibrated edge e = p − q with a conformal lower bound above vig — never on confidence alone.",
      },
      {
        heading: "Market blend test",
        body: "If the model coefficient on market logits is indistinguishable from zero, the correct product action is zero fires — not a confident narrative.",
      },
      {
        heading: "What you can practice now",
        body: "Contest Bay paper board, Academy floors, and the Board Meeting archive. Subscribe below for the next operator-reviewed issue.",
      },
    ],
  },
  {
    slug: "003-launch-autonomy",
    number: 3,
    title: "Launch autonomy: free lanes, dark gates, receipts",
    publishedAt: "2026-08-06T16:00:00.000Z",
    lede:
      "How GSE runs with minimal human input: free-first data, Jynx credit routing, settlement health, and why public boards stay gated until proof clears.",
    sections: [
      {
        heading: "What runs without a human",
        body: "Hourly free-path settle, free-spine health, Jarvis snapshots, health alerts. Operators flip env and gates - not every cron.",
      },
      {
        heading: "What stays dark on purpose",
        body: "LIVE_BOARD, public picks, and StatKing remain off until rights, settlement, and proof bars clear. Empty honesty beats a half-built board.",
      },
      {
        heading: "Cost intelligence",
        body: "Content free-lane (Cerebras / open free hosts) first, then AWS/Azure/Google Claude credits, cash Anthropic last.",
      },
      {
        heading: "Read next",
        body: "Methodology, Contests paper bay, /llms.txt proof map, and the founding waitlist if you want the next operator-reviewed issue.",
      },
    ],
  },
  {
    slug: "004-week-8-sweep-and-week-9-stage-0-gate",
    number: 4,
    title: `Board Meeting 004: Historical Ledger Correction & Verified ${PUBLIC_RECORD_COUNTS} Standing Record`,
    publishedAt: "2026-11-04T18:00:00.000Z",
    lede:
      `Correction notice on historical early-November batches, how our single verified NFL ledger stands at ${PUBLIC_RECORD_LINE}, and how current single-slate and Pro access works.`,
    sections: [
      {
        heading: "Superseded Historical Batch Notice",
        body: `Our sole official verified NFL ledger stands at ${PUBLIC_RECORD_LINE} (recomputed from the settlement database at /record). Earlier Nov 4-5 Week 8 batch figures and contaminated Oct 30 freeze items were voided and superseded after the Nov 5 engine audit and Nov 13 settlement drain, and never stand as an active record.`,
      },
      {
        heading: "Roster & Injury Verification Before Kickoff",
        body: "Every game call, player prop, parlay, and DFS lineup starts with our verified 32-team depth chart and pre-kickoff inactive audit. Injured or inactive players are zeroed out before market evaluation so vacated usage is never misattributed.",
      },
      {
        heading: "Trench Matchups & Pass Discipline",
        body: "Any market where offensive/defensive line protection, coverage shells, and de-vigged sportsbook numbers fail to clear the Stage-5 hurdle is marked PASS - NO BET with free public reasoning.",
      },
      {
        heading: "Current Storefront Access",
        body: "Retired $9 TNF / $9 SGP single-slate pricing has been replaced by our current storefront at /packages and /pricing: $14 Holiday & Black Friday single-slate packs, $29 Sunday Full-Slate packs, and $39/mo GSE Pro Founding membership.",
      },
    ],
  },
];

export function listIssues() {
  return [...ISSUES].sort((a, b) => b.number - a.number);
}

export function getIssue(slug: string) {
  return ISSUES.find((i) => i.slug === slug);
}
