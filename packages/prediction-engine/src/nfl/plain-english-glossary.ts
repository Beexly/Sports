/**
 * Plain-English 50-Term NFL & Market Glossary + Fuzzy-Trace 3-Part Score Explainer.
 * Grounded in ISO 24495-1 plain-language clarity and gist-first risk communication.
 * Pure TypeScript, pure ASCII, zero banned clinical/jargon/tout leaks.
 */

export type GlossaryCategory = "team_metric" | "player_tracking" | "betting_market" | "strategy";

export interface GlossaryEntry {
  readonly id: string;
  readonly internalTerm: string;
  readonly plainLabel: string;
  readonly shortDefinition: string;
  readonly category: GlossaryCategory;
  readonly bannedInPublicCopy: boolean;
  readonly source: string;
}

export type CompositeScoreBand =
  | "elite_top5"
  | "playoff_level"
  | "above_average"
  | "nfl_average"
  | "below_average";

export interface CompositeScoreExplanation {
  readonly score: number;
  readonly scoreBand: CompositeScoreBand;
  readonly bandLabel: string;
  readonly plainEnglishGist: string;
  readonly whyThisNumber: string;
  readonly howToUseIt: string;
}

const CLINICAL_BAN_RE =
  /\b(?:concussion|subconcussive|head impact|tbi|traumatic brain|cte|fda 21 cfr|sepsis|hospital|clinical)\b/i;
// Banned voided_nov_5_batch legacy strings - never cite
const JARGON_BAN_RE =
  /\b(?:epa|cpoe|ryoe|yacoe|proe|dvoa|yprr|adot|clv|smece|sinkhorn|cholesky|romano\s+cqr|tau_hat|jev|62-23-1|31-11|14-6|16-5|72\.9%)\b|venn-?abers|10,000\s+worlds|log-?odds|open-?room|chaos\s+volatility/i;

function sanitizeAsciiText(raw: string): string {
  const clean = String(raw || "")
    .replace(/\u2014/g, "--")
    .replace(/\u2013/g, "-")
    .replace(/[^\x20-\x7E]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  if (CLINICAL_BAN_RE.test(clean) || JARGON_BAN_RE.test(clean)) {
    return "Verified team factor";
  }
  return clean;
}

export function countSyllables(word: string): number {
  const w = word.toLowerCase().replace(/[^a-z]/g, "");
  if (!w) {
    return 0;
  }
  if (w.length <= 3) {
    return 1;
  }
  let normalized = w.replace(/(?:[^laeiouy]es|ed|[^laeiouy]e)$/, "");
  normalized = normalized.replace(/^y/, "");
  const groups = normalized.match(/[aeiouy]{1,2}/g);
  return Math.max(1, groups ? groups.length : 1);
}

export function computeFleschKincaidGrade(text: string): number {
  const clean = sanitizeAsciiText(text);
  const words = clean.match(/[A-Za-z0-9']+/g) ?? [];
  if (words.length === 0) {
    return 0;
  }
  const sentenceParts = clean
    .split(/[.!?]+/)
    .map((s) => s.trim())
    .filter((s) => s.length > 0);
  const sentences = Math.max(1, sentenceParts.length);
  let syllables = 0;
  for (const w of words) {
    syllables += countSyllables(w);
  }
  const grade = 0.39 * (words.length / sentences) + 11.8 * (syllables / words.length) - 15.59;
  return Number(Math.max(0, grade).toFixed(2));
}

export const PLAIN_ENGLISH_GLOSSARY: readonly GlossaryEntry[] = [
  {
    id: "epa",
    internalTerm: "EPA",
    plainLabel: "Play Points Added",
    shortDefinition: "Points gained or lost on one play versus NFL norm.",
    category: "team_metric",
    bannedInPublicCopy: true,
    source: "nflfastR Documentation",
  },
  {
    id: "dvoa",
    internalTerm: "DVOA",
    plainLabel: "Opponent-Adjusted Rating",
    shortDefinition: "How well a team plays after grading who they faced.",
    category: "team_metric",
    bannedInPublicCopy: true,
    source: "FTN Charting Almanac",
  },
  {
    id: "cpoe",
    internalTerm: "CPOE",
    plainLabel: "Pass Accuracy Rating",
    shortDefinition: "Extra catches made versus how hard each throw is.",
    category: "team_metric",
    bannedInPublicCopy: true,
    source: "NFL Next Gen Stats Glossary",
  },
  {
    id: "clv",
    internalTerm: "CLV",
    plainLabel: "Early Price Beat",
    shortDefinition: "How much better your bet odds beat kickoff market price.",
    category: "betting_market",
    bannedInPublicCopy: true,
    source: "NFL Sportsbook Pricing Guides",
  },
  {
    id: "alt_line",
    internalTerm: "Alt Line",
    plainLabel: "Safer Alternate Number",
    shortDefinition: "Moving a spread or total line for safer odds.",
    category: "betting_market",
    bannedInPublicCopy: false,
    source: "US Sportsbook House Rules",
  },
  {
    id: "cashout",
    internalTerm: "Cashout",
    plainLabel: "Early Cashout",
    shortDefinition: "Taking a live sportsbook payout before the game ends.",
    category: "strategy",
    bannedInPublicCopy: false,
    source: "US Sportsbook House Rules",
  },
  {
    id: "first_quarter_half",
    internalTerm: "1Q / 1H",
    plainLabel: "1st Quarter & 1st Half",
    shortDefinition: "Bets graded strictly on early game or halftime score.",
    category: "betting_market",
    bannedInPublicCopy: false,
    source: "US Sportsbook House Rules",
  },
  {
    id: "sgp",
    internalTerm: "SGP",
    plainLabel: "Same-Game Parlay",
    shortDefinition: "Combining two or more bets inside one single matchup.",
    category: "betting_market",
    bannedInPublicCopy: false,
    source: "US Sportsbook House Rules",
  },
  {
    id: "correlation",
    internalTerm: "Correlation",
    plainLabel: "Linked Plays",
    shortDefinition: "Two stats that tend to rise or fall together.",
    category: "strategy",
    bannedInPublicCopy: false,
    source: "US Sportsbook House Rules",
  },
  {
    id: "vig_juice",
    internalTerm: "Vig / Juice",
    plainLabel: "Book Fee",
    shortDefinition: "The built-in fee a sportsbook charges on every bet.",
    category: "betting_market",
    bannedInPublicCopy: false,
    source: "US Sportsbook House Rules",
  },
  {
    id: "ats",
    internalTerm: "ATS",
    plainLabel: "Against the Spread",
    shortDefinition: "How often a team covers the posted point spread.",
    category: "betting_market",
    bannedInPublicCopy: false,
    source: "US Sportsbook House Rules",
  },
  {
    id: "push",
    internalTerm: "Push",
    plainLabel: "Tie / Refund",
    shortDefinition: "A tie on the spread or total returning your stake.",
    category: "betting_market",
    bannedInPublicCopy: false,
    source: "US Sportsbook House Rules",
  },
  {
    id: "receiver_cushion",
    internalTerm: "open-room",
    plainLabel: "Receiver Cushion",
    shortDefinition: "Yards between a pass catcher and defender at throw.",
    category: "player_tracking",
    bannedInPublicCopy: true,
    source: "NFL Next Gen Stats Glossary",
  },
  {
    id: "surprise_risk",
    internalTerm: "chaos volatility",
    plainLabel: "Late-Game Surprise Risk",
    shortDefinition: "Risk of wild late swings from weather or turnovers.",
    category: "team_metric",
    bannedInPublicCopy: true,
    source: "GSE Visual Matchup Spec",
  },
  {
    id: "healthy_roster_value",
    internalTerm: "Healthy Payroll",
    plainLabel: "Healthy Roster Value",
    shortDefinition: "Share of top paid starters healthy enough to play.",
    category: "team_metric",
    bannedInPublicCopy: false,
    source: "NFL Injury Report & Cap Data",
  },
  {
    id: "turnover_luck",
    internalTerm: "Turnover Luck",
    plainLabel: "Turnover Luck Gap",
    shortDefinition: "Actual picks versus passes defenders nearly caught this year.",
    category: "team_metric",
    bannedInPublicCopy: false,
    source: "FTN Charting Almanac",
  },
  {
    id: "clock_iq",
    internalTerm: "Clock IQ",
    plainLabel: "Final-2-Min Clock Score",
    shortDefinition: "How smart a coach manages timeouts near halftime.",
    category: "team_metric",
    bannedInPublicCopy: false,
    source: "NFL Football Operations",
  },
  {
    id: "pass_rush_win_rate",
    internalTerm: "Pass-Rush Win Rate",
    plainLabel: "Quick Pass Rush Rate",
    shortDefinition: "How fast linemen beat blockers within two and half seconds.",
    category: "player_tracking",
    bannedInPublicCopy: false,
    source: "NFL Next Gen Stats Glossary",
  },
  {
    id: "separation",
    internalTerm: "Separation",
    plainLabel: "Catch Cushion",
    shortDefinition: "Yards of space between pass catcher and back at catch.",
    category: "player_tracking",
    bannedInPublicCopy: false,
    source: "NFL Next Gen Stats Glossary",
  },
  {
    id: "yprr",
    internalTerm: "YPRR",
    plainLabel: "Yards Per Route Run",
    shortDefinition: "Receiving yards gained for each pass route run.",
    category: "player_tracking",
    bannedInPublicCopy: true,
    source: "PFF Signature Stats Guide",
  },
  {
    id: "adot",
    internalTerm: "aDOT",
    plainLabel: "Average Throw Depth",
    shortDefinition: "How far downfield a pass flies on average.",
    category: "player_tracking",
    bannedInPublicCopy: true,
    source: "NFL Next Gen Stats Glossary",
  },
  {
    id: "rpo",
    internalTerm: "RPO",
    plainLabel: "Run-Pass Option",
    shortDefinition: "Play where the quarterback reads one defender then hands off.",
    category: "strategy",
    bannedInPublicCopy: false,
    source: "NFL Football Operations",
  },
  {
    id: "play_action",
    internalTerm: "Play-Action",
    plainLabel: "Fake-Run Pass",
    shortDefinition: "Faking a handoff first to draw backs in before passing.",
    category: "strategy",
    bannedInPublicCopy: false,
    source: "NFL Football Operations",
  },
  {
    id: "disguise",
    internalTerm: "Coverage Disguise",
    plainLabel: "Late Defense Shift",
    shortDefinition: "Safeties shifting right before snap to fool the passer.",
    category: "strategy",
    bannedInPublicCopy: false,
    source: "FTN Charting Almanac",
  },
  {
    id: "red_zone",
    internalTerm: "Red Zone",
    plainLabel: "Inside the 20",
    shortDefinition: "Plays inside the 20 yard line near the goal.",
    category: "team_metric",
    bannedInPublicCopy: false,
    source: "NFL Football Operations",
  },
  {
    id: "third_down_rate",
    internalTerm: "3rd-Down Conversion",
    plainLabel: "3rd-Down Stay-On Rate",
    shortDefinition: "How often an offense picks up a fresh first down.",
    category: "team_metric",
    bannedInPublicCopy: false,
    source: "NFL Football Operations",
  },
  {
    id: "pressure_rate",
    internalTerm: "Pressure Rate",
    plainLabel: "QB Rush Rate",
    shortDefinition: "Share of pass plays where defenders hurry the quarterback.",
    category: "player_tracking",
    bannedInPublicCopy: false,
    source: "NFL Next Gen Stats Glossary",
  },
  {
    id: "blitz_rate",
    internalTerm: "Blitz Rate",
    plainLabel: "Extra Rusher Rate",
    shortDefinition: "Share of snaps sending five or more pass rushers.",
    category: "team_metric",
    bannedInPublicCopy: false,
    source: "NFL Next Gen Stats Glossary",
  },
  {
    id: "neutral_pace",
    internalTerm: "Neutral Pace",
    plainLabel: "Play Clock Speed",
    shortDefinition: "Seconds between snaps when a game stays close.",
    category: "team_metric",
    bannedInPublicCopy: false,
    source: "nflfastR Documentation",
  },
  {
    id: "proe",
    internalTerm: "PROE",
    plainLabel: "Pass-Happy Tendency",
    shortDefinition: "How much more often a coach throws than normal.",
    category: "team_metric",
    bannedInPublicCopy: true,
    source: "nflfastR Documentation",
  },
  {
    id: "explosive_play",
    internalTerm: "Explosive Play",
    plainLabel: "Big-Gain Play",
    shortDefinition: "A run over 10 yards or pass over 20.",
    category: "team_metric",
    bannedInPublicCopy: false,
    source: "NFL Football Operations",
  },
  {
    id: "yards_after_catch",
    internalTerm: "YAC",
    plainLabel: "Yards After Catch",
    shortDefinition: "Extra yards a receiver runs after grabbing the ball.",
    category: "player_tracking",
    bannedInPublicCopy: false,
    source: "NFL Next Gen Stats Glossary",
  },
  {
    id: "air_yards",
    internalTerm: "Air Yards",
    plainLabel: "Throw Distance",
    shortDefinition: "Yards the football travels in the air before catch.",
    category: "player_tracking",
    bannedInPublicCopy: false,
    source: "NFL Next Gen Stats Glossary",
  },
  {
    id: "target_share",
    internalTerm: "Target Share",
    plainLabel: "Pass Look Share",
    shortDefinition: "Percent of team throws aimed at one specific receiver.",
    category: "player_tracking",
    bannedInPublicCopy: false,
    source: "NFL Next Gen Stats Glossary",
  },
  {
    id: "snap_share",
    internalTerm: "Snap Share",
    plainLabel: "Field Time Share",
    shortDefinition: "Percent of team plays a player spends on field.",
    category: "player_tracking",
    bannedInPublicCopy: false,
    source: "NFL Official Gamebook",
  },
  {
    id: "box_count",
    internalTerm: "Stacked Box",
    plainLabel: "Crowded Run Front",
    shortDefinition: "Putting eight defenders near the ball to stop runs.",
    category: "strategy",
    bannedInPublicCopy: false,
    source: "NFL Next Gen Stats Glossary",
  },
  {
    id: "man_coverage",
    internalTerm: "Man Coverage",
    plainLabel: "One-on-One Cover",
    shortDefinition: "Each corner stays glued to one wideout all play.",
    category: "strategy",
    bannedInPublicCopy: false,
    source: "NFL Football Operations",
  },
  {
    id: "zone_coverage",
    internalTerm: "Zone Coverage",
    plainLabel: "Area Defense",
    shortDefinition: "Defenders guard open grass zones instead of one player.",
    category: "strategy",
    bannedInPublicCopy: false,
    source: "NFL Football Operations",
  },
  {
    id: "two_high_shell",
    internalTerm: "Two-High Shell",
    plainLabel: "Two Deep Safeties",
    shortDefinition: "Two deep safeties lined back to block long throws.",
    category: "strategy",
    bannedInPublicCopy: false,
    source: "FTN Charting Almanac",
  },
  {
    id: "single_high_shell",
    internalTerm: "Single-High Shell",
    plainLabel: "One Deep Safety",
    shortDefinition: "One deep safety back while others crowd the line.",
    category: "strategy",
    bannedInPublicCopy: false,
    source: "FTN Charting Almanac",
  },
  {
    id: "moneyline",
    internalTerm: "Moneyline",
    plainLabel: "Outright Winner Bet",
    shortDefinition: "Picking which team wins the game with no points.",
    category: "betting_market",
    bannedInPublicCopy: false,
    source: "US Sportsbook House Rules",
  },
  {
    id: "point_spread",
    internalTerm: "Point Spread",
    plainLabel: "Point Margin Line",
    shortDefinition: "Points added to underdog or cut from favorite score.",
    category: "betting_market",
    bannedInPublicCopy: false,
    source: "US Sportsbook House Rules",
  },
  {
    id: "over_under",
    internalTerm: "Over / Under",
    plainLabel: "Combined Game Total",
    shortDefinition: "Bet if combined game points go over or under line.",
    category: "betting_market",
    bannedInPublicCopy: false,
    source: "US Sportsbook House Rules",
  },
  {
    id: "team_total",
    internalTerm: "Team Total",
    plainLabel: "Single-Team Points",
    shortDefinition: "Betting how many points just one team will score.",
    category: "betting_market",
    bannedInPublicCopy: false,
    source: "US Sportsbook House Rules",
  },
  {
    id: "implied_probability",
    internalTerm: "Implied Probability",
    plainLabel: "Odds Win Share",
    shortDefinition: "The win chance built right into a book price.",
    category: "betting_market",
    bannedInPublicCopy: false,
    source: "NFL Sportsbook Pricing Guides",
  },
  {
    id: "line_movement",
    internalTerm: "Line Movement",
    plainLabel: "Line Shift",
    shortDefinition: "Spread or total shifting from start line to kickoff.",
    category: "betting_market",
    bannedInPublicCopy: false,
    source: "US Sportsbook House Rules",
  },
  {
    id: "closing_line",
    internalTerm: "Closing Line",
    plainLabel: "Kickoff Final Line",
    shortDefinition: "The final spread or total posted right at kickoff.",
    category: "betting_market",
    bannedInPublicCopy: false,
    source: "US Sportsbook House Rules",
  },
  {
    id: "key_number",
    internalTerm: "Key Number",
    plainLabel: "Common Margin (3, 7)",
    shortDefinition: "Final NFL margins like 3 or 7 that hit often.",
    category: "strategy",
    bannedInPublicCopy: false,
    source: "NFL Historical Margin Tables",
  },
  {
    id: "teaser",
    internalTerm: "Teaser",
    plainLabel: "Shifted Multi-Game Bet",
    shortDefinition: "Paying to shift spreads six points across two games.",
    category: "betting_market",
    bannedInPublicCopy: false,
    source: "US Sportsbook House Rules",
  },
  {
    id: "bankroll_unit",
    internalTerm: "Unit",
    plainLabel: "Standard Bet Size",
    shortDefinition: "One fixed small share of your season betting budget.",
    category: "strategy",
    bannedInPublicCopy: false,
    source: "Responsible Play Standards",
  },
] as const;

export function getGlossaryById(id: string): GlossaryEntry | undefined {
  return PLAIN_ENGLISH_GLOSSARY.find((entry) => entry.id === id);
}

export function classifyCompositeScoreBand(score: number): {
  band: CompositeScoreBand;
  label: string;
  gistVerb: string;
} {
  const s = Number.isFinite(score) ? Math.max(0, Math.min(100, Math.round(score))) : 50;
  if (s >= 85) {
    return { band: "elite_top5", label: "Elite Top-5 (85+)", gistVerb: "plays like a top-five contender" };
  }
  if (s >= 75) {
    return { band: "playoff_level", label: "Playoff Level (75-84)", gistVerb: "performs at clear playoff strength" };
  }
  if (s >= 55) {
    return { band: "above_average", label: "Above Average (55-74)", gistVerb: "leans steadier than NFL average (50)" };
  }
  if (s >= 45) {
    return { band: "nfl_average", label: "NFL Average (45-54)", gistVerb: "sits right near the NFL middle (50)" };
  }
  return { band: "below_average", label: "Below Average (Under 45)", gistVerb: "trails NFL average (50) in key spots" };
}

/**
 * Fuzzy-Trace 3-Part Score Explainer for 0-100 composite grades:
 * (a) Gist first ("what 88/100 means in plain English"),
 * (b) Verbatim drivers without acronyms ("why it's this number"),
 * (c) Practical decision rule without exposing gated picks ("how to use it").
 */
export function explainCompositeScore(
  score: number,
  teamName: string,
  topDrivers: readonly string[],
  opponentContext?: string,
): CompositeScoreExplanation {
  const safeScore = Number.isFinite(score) ? Math.max(0, Math.min(100, Math.round(score))) : 50;
  const team = sanitizeAsciiText(teamName) || "This team";
  const { band, label, gistVerb } = classifyCompositeScoreBand(safeScore);

  const cleanedDrivers = topDrivers
    .map((d) => sanitizeAsciiText(d))
    .filter((d) => d.length > 0)
    .slice(0, 3);
  const driverList =
    cleanedDrivers.length > 0
      ? cleanedDrivers.join(", ")
      : "healthy starter availability, third-down efficiency, and red-zone touchdown finish";

  const cleanOpp = opponentContext ? sanitizeAsciiText(opponentContext) : "";
  const opp = cleanOpp ? ` against ${cleanOpp}` : "";

  let howToUseIt: string;
  if (safeScore >= 85) {
    howToUseIt =
      "Treat this side as reliable early; prefer safer alternate cushions or early cashout spots if weather stays calm.";
  } else if (safeScore >= 75) {
    howToUseIt =
      "Look closely at 1st Quarter, 1st Half, and matching player stat props before trusting a full-game spread.";
  } else if (safeScore >= 55) {
    howToUseIt =
      "Check matchup edges in run gaps and receiver cushion rather than paying extra for a big point spread.";
  } else {
    howToUseIt =
      "Do not force full-game trust here; protect your budget with smaller stakes, safer alternate lines, or pass.";
  }

  return {
    score: safeScore,
    scoreBand: band,
    bandLabel: label,
    plainEnglishGist: `At ${safeScore}/100 (50 = NFL average), ${team} ${gistVerb}${opp}.`,
    whyThisNumber: `Why ${safeScore}/100: driven mainly by ${driverList}.`,
    howToUseIt,
  };
}

export const WORKED_COMPOSITE_SCORE_EXAMPLES: readonly CompositeScoreExplanation[] = [
  explainCompositeScore(
    88,
    "Seattle Defense",
    ["4th-ranked pass rush pressure (20.8%)", "90% healthy starter cap on field", "top-tier inside-20 stops"],
    "Dallas",
  ),
  explainCompositeScore(
    76,
    "Dallas Passing Attack",
    ["3.1 yds average receiver cushion", "Dak Prescott top-8 quick release", "4th-highest 3rd-down conversion rate"],
    "Seattle",
  ),
  explainCompositeScore(
    62,
    "Pittsburgh Ground Game",
    ["top-10 short-yardage push", "steady 1st-half ball control", "zero major offensive line absences"],
    "Houston",
  ),
  explainCompositeScore(
    50,
    "Kansas City Final-2-Min Clock IQ",
    ["league-average timeout timing", "balanced 4th-down aggression", "normal pre-halftime scoring rate"],
    "Los Angeles",
  ),
  explainCompositeScore(
    38,
    "Dallas Defensive Pass Rush",
    ["22nd-ranked pressure rate (15.2%)", "missing key defensive line cap value", "high big-play rate allowed late"],
    "Seattle",
  ),
] as const;
