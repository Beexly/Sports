export interface MatchupTeamSplits {
  readonly overall: string;
  readonly home: string;
  readonly away: string;
}

export interface MatchupRecentResult {
  readonly week: number;
  readonly gameday: string;
  readonly opponent: string;
  readonly venue: string;
  readonly teamScore: number;
  readonly oppScore: number;
  readonly result: string;
}

export interface MatchupTeamOverview {
  readonly team: string;
  readonly teamName: string;
  readonly qb1: string;
  readonly summary: string;
  readonly splits: MatchupTeamSplits;
  readonly recentResults: readonly MatchupRecentResult[];
}

export interface MatchupFeaturedEdge {
  readonly label: string;
  readonly marketType: string;
  readonly selectionCallout: string;
  readonly oddsPrice: string;
  readonly bookmaker: string;
  readonly projectedScore: string;
  readonly paragraphs: readonly string[];
  readonly isPaywallSafe: boolean;
}

export interface MatchupEditorialBlocks {
  readonly matchupPreview: string;
  readonly awayOverview: MatchupTeamOverview;
  readonly homeOverview: MatchupTeamOverview;
  readonly featuredEdge: MatchupFeaturedEdge;
}

export interface MatchupH2HMeeting {
  readonly gameId: string;
  readonly season: number;
  readonly week: number;
  readonly gameday: string;
  readonly awayTeam: string;
  readonly homeTeam: string;
  readonly awayScore: number | null;
  readonly homeScore: number | null;
  readonly spreadLine: number | null;
  readonly totalLine: number | null;
}

export interface MatchupH2HLatestMeeting {
  readonly gameId: string;
  readonly season: number;
  readonly week: number;
  readonly gameday: string;
  readonly awayTeam: string;
  readonly homeTeam: string;
  readonly awayScore: number;
  readonly homeScore: number;
  readonly winner: string;
  readonly summary: string;
}

export interface MatchupH2H {
  readonly totalMeetings: number;
  readonly awayTeam: string;
  readonly homeTeam: string;
  readonly awayWins: number;
  readonly homeWins: number;
  readonly ties: number;
  readonly awayWinSharePct: number;
  readonly homeWinSharePct: number;
  readonly tieSharePct?: number;
  readonly homeTeamAtHomeRecord: string;
  readonly awayTeamAtHomeRecord: string;
  readonly latestMeeting: MatchupH2HLatestMeeting | null;
  readonly recentMeetings: readonly MatchupH2HMeeting[];
}

export interface MatchupTrendItem {
  readonly text: string;
  readonly team: string;
  readonly hits: number;
  readonly sample: number;
  readonly ratePct: number;
  readonly isHot: boolean;
}

export interface MatchupTrendCategory {
  readonly category: string;
  readonly items: readonly MatchupTrendItem[];
}

export interface MatchupBestOdds {
  readonly bookmaker: string;
  readonly spread: {
    readonly bookmaker: string;
    readonly awayLine: string;
    readonly awayLineNum: number;
    readonly awayOdds: string;
    readonly homeLine: string;
    readonly homeLineNum: number;
    readonly homeOdds: string;
  };
  readonly total: {
    readonly bookmaker: string;
    readonly line: string;
    readonly lineNum: number;
    readonly openLine: string;
    readonly overOdds: string;
    readonly underOdds: string;
  };
  readonly moneyline: {
    readonly bookmaker: string;
    readonly awayTeam: string;
    readonly homeTeam: string;
    readonly awayOdds: string;
    readonly homeOdds: string;
  };
  readonly teamTotals: {
    readonly bookmaker: string;
    readonly awayTeam: string;
    readonly awayLine: string;
    readonly awayOverOdds: string;
    readonly awayUnderOdds: string;
    readonly homeTeam: string;
    readonly homeLine: string;
    readonly homeOverOdds: string;
    readonly homeUnderOdds: string;
  };
}

export interface MatchupStandingsRow {
  readonly conference: string;
  readonly rank: number;
  readonly team: string;
  readonly teamName: string;
  readonly gp: number;
  readonly w: number;
  readonly l: number;
  readonly t: number;
  readonly pf: number;
  readonly pa: number;
  readonly diff: number;
  readonly winPct: number;
  readonly formDots: readonly string[];
  readonly isMatchupTeam: boolean;
}

export interface MatchupStandingsSlice {
  readonly conference: string;
  readonly rows: readonly MatchupStandingsRow[];
}

export interface MatchupHubGame {
  readonly gameId: string;
  readonly slug: string;
  readonly season: number;
  readonly week: number;
  readonly matchup: string;
  readonly awayTeam: string;
  readonly homeTeam: string;
  readonly awayName: string;
  readonly homeName: string;
  readonly awayColors: readonly string[];
  readonly homeColors: readonly string[];
  readonly awayQb1: string;
  readonly homeQb1: string;
  readonly gameday: string;
  readonly weekday: string;
  readonly gametimeEt: string;
  readonly kickoffUtc: string;
  readonly venue: string;
  readonly status: string;
  readonly finalScore: {
    readonly awayScore: number;
    readonly homeScore: number;
    readonly scoreLine: string;
  } | null;
  readonly starterFingerprintSha256: string;
  readonly editorial: MatchupEditorialBlocks;
  readonly h2h: MatchupH2H;
  readonly bettingTrends: readonly MatchupTrendCategory[];
  readonly bestOdds: MatchupBestOdds;
  readonly contextualStandings: readonly MatchupStandingsSlice[];
}

export interface MatchupHubSnapshot {
  readonly schema: string;
  readonly season: number;
  readonly week: number;
  readonly gamesCount: number;
  readonly games: readonly MatchupHubGame[];
}
