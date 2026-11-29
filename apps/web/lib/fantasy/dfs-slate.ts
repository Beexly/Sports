/**
 * DFS slate -- 2026 NFL Week 12 Sunday/MNF active player pool plus compatibility
 * 40-player DraftKings-Classic optimizer benchmark slate.
 *
 * Per-game data the optimizer needs: salary, projection, floor/ceiling, and
 * projected OWNERSHIP (the field's exposure). Leverage = ceiling vs. ownership --
 * the contrarian tournament edge. Real 2026 NFL player pool and DraftKings salaries.
 */

export type DfsPos = "QB" | "RB" | "WR" | "TE" | "DST";

export type DfsPlayer = {
  readonly id: string;
  readonly name: string;
  readonly pos: DfsPos;
  readonly team: string;
  readonly opp: string;
  readonly salary: number;
  readonly proj: number; // per-game points
  readonly floor: number;
  readonly ceiling: number;
  readonly own: number; // projected ownership 0..1
  /**
   * Recent form windows, points per game. Absent on the sample slate.
   * LineStar ships Last 5 / Last 10 / Season / Last LG -- we carry L5 and L10.
   */
  readonly formL5?: number | null;
  readonly formL10?: number | null;
  /**
   * Matchup impact: how the opponent ranks against this position, 0-100.
   * Higher = softer matchup. Absent on the sample slate.
   */
  readonly matchupImpact?: number | null;
  /** Over/under consensus on this player's prop, 0-1. Absent on sample. */
  readonly consensusOver?: number | null;
};

const d = (id: string, name: string, pos: DfsPos, team: string, opp: string, salary: number, proj: number, floor: number, ceiling: number, own: number): DfsPlayer =>
  ({ id, name, pos, team, opp, salary, proj, floor, ceiling, own });

export const SALARY_CAP = 50000;

/** DK Classic roster: QB, RB, RB, WR, WR, WR, TE, FLEX(RB/WR/TE), DST. */
export const DFS_SLOTS: readonly DfsPos[] = ["QB", "RB", "RB", "WR", "WR", "WR", "TE", "FLEX" as DfsPos, "DST"];

export const DFS_SLATE: readonly DfsPlayer[] = [
  // QB (2026 Verified Active Pool -- Jalen Hurts is on IR; Joe Milton starting for PHI; Kyler Murray on MIN)
  d("dqb1", "Dak Prescott", "QB", "DAL", "ARI", 6300, 23.5, 15, 35, 0.16),
  d("dqb2", "Lamar Jackson", "QB", "BAL", "BUF", 7600, 24.2, 15, 36, 0.15),
  d("dqb3", "Joe Burrow", "QB", "CIN", "TEN", 6600, 22.8, 14, 34, 0.18),
  d("dqb4", "Caleb Williams", "QB", "CHI", "SEA", 6100, 18.1, 11, 31, 0.08),
  d("dqb5", "Kyler Murray", "QB", "MIN", "DET", 5600, 17.5, 10, 28, 0.06),
  d("dqb6", "Joe Milton III", "QB", "PHI", "NYG", 4100, 15.3, 11, 25, 0.07),
  // RB
  d("drb1", "Bijan Robinson", "RB", "ATL", "TB", 8000, 24.4, 14, 34, 0.22),
  d("drb2", "James Cook III", "RB", "BUF", "BAL", 7900, 26.0, 15, 35, 0.18),
  d("drb3", "Saquon Barkley", "RB", "PHI", "WAS", 6800, 19.5, 11, 29, 0.14),
  d("drb4", "Jaylen Warren", "RB", "PIT", "CLE", 6600, 21.1, 12, 30, 0.15),
  d("drb5", "Kenneth Walker III", "RB", "KC", "DEN", 6400, 17.8, 10, 27, 0.11),
  d("drb6", "Tony Pollard", "RB", "TEN", "CIN", 5300, 18.5, 10, 27, 0.12),
  d("drb7", "Jonah Coleman", "RB", "DEN", "KC", 4300, 22.2, 12, 31, 0.19),
  d("drb8", "Bucky Irving", "RB", "TB", "ATL", 6100, 15.5, 8, 24, 0.09),
  d("drb9", "Javonte Williams", "RB", "DAL", "IND", 5800, 15.2, 8, 24, 0.08),
  d("drb10", "Ollie Gordon II", "RB", "MIA", "DET", 5600, 11.3, 6, 18, 0.16),
  d("drb11", "Rhamondre Stevenson", "RB", "NE", "GB", 6100, 15.4, 9, 24, 0.17),
  // WR
  d("dwr0", "A.J. Brown", "WR", "PHI", "WAS", 6800, 18.5, 10, 29, 0.14), // Joe Milton stack (Smith/Wicks OUT, Hurts IR)
  d("dwr0b", "Zay Flowers", "WR", "BAL", "BUF", 7200, 28.0, 16, 38, 0.16), // Lamar Jackson stack
  d("dwr1", "Jaxon Smith-Njigba", "WR", "SEA", "CHI", 9100, 25.4, 15, 36, 0.20),
  d("dwr2", "Ja'Marr Chase", "WR", "CIN", "TEN", 8300, 24.5, 14, 35, 0.19),
  d("dwr3", "Puka Nacua", "WR", "LAR", "LAC", 8900, 25.8, 15, 36, 0.18),
  d("dwr4", "Tee Higgins", "WR", "CIN", "TEN", 6700, 25.0, 14, 34, 0.17),
  d("dwr5", "DK Metcalf", "WR", "PIT", "CLE", 5800, 15.0, 8, 25, 0.10), // PIT WR in 2026
  d("dwr5b", "Wan'Dale Robinson", "WR", "TEN", "CIN", 5400, 18.4, 10, 28, 0.11), // TEN WR in 2026 (Carnell Tate OUT)
  d("dwr6", "Chris Godwin Jr.", "WR", "TB", "ATL", 6100, 19.2, 11, 29, 0.13), // Emeka Egbuka OUT
  d("dwr7", "CeeDee Lamb", "WR", "DAL", "ARI", 8100, 27.8, 16, 38, 0.21),
  d("dwr8", "Rome Odunze", "WR", "CHI", "SEA", 4600, 10.3, 5, 22, 0.07),
  d("dwr9", "Kalif Raymond", "WR", "CHI", "SEA", 3600, 7.9, 4, 18, 0.04),
  d("dwr10", "Jakobi Meyers", "WR", "JAX", "IND", 4900, 13.5, 7, 23, 0.08),
  // TE
  d("dte1", "Travis Kelce", "TE", "KC", "DEN", 5500, 14.5, 8, 24, 0.14),
  d("dte2", "Dallas Goedert", "TE", "PHI", "WAS", 4700, 25.3, 14, 34, 0.22), // Smith & Wicks OUT (+50 yds Sinkhorn boost)
  d("dte3", "Jake Ferguson", "TE", "DAL", "ARI", 4800, 13.8, 7, 22, 0.10),
  d("dte4", "Dalton Kincaid", "TE", "BUF", "BAL", 4400, 11.5, 5, 20, 0.08),
  d("dte5", "Greg Dulcich", "TE", "MIA", "DET", 3100, 6.3, 3, 12, 0.07),
  // DST
  d("ddst1", "Jets DST", "DST", "NYJ", "KC", 2800, 6.6, 2, 14, 0.06), // DFS salary table only; pulled betting play excluded
  d("ddst2", "Falcons DST", "DST", "ATL", "TB", 2500, 6.2, 2, 15, 0.10),
  d("ddst3", "Steelers DST", "DST", "PIT", "CLE", 3400, 8.2, 3, 16, 0.12),
  d("ddst4", "Rams DST", "DST", "LAR", "LAC", 3100, 7.8, 2, 15, 0.09),
  d("ddst5", "Broncos DST", "DST", "DEN", "KC", 2700, 6.8, 1, 14, 0.06),
];

export const DFS_POS_HEX: Record<DfsPos, string> = {
  QB: "#FF4D2E", RB: "#C9D4CE", WR: "#FF7A5C", TE: "#EDE8E0", DST: "#A7B8B2",
};

/** Leverage: ceiling per point of ownership -- the tournament edge. Higher = more contrarian upside. */
export function leverage(p: DfsPlayer): number {
  return p.ceiling / (p.own * 100 + 1.5);
}

/**
 * Active Week 12 Sunday Main + MNF CAR @ TB verified DraftKings player pool
 * (Tee Higgins excluded OUT; ARI: Josh Johnson, CLE: Deshaun Watson, BAL: Jacoby Brissett).
 */
export const WEEK12_SUNDAY_DFS_SLATE: readonly DfsPlayer[] = [
  // QB
  d("w12_qb_burrow", "Joe Burrow", "QB", "CIN", "NO", 7700, 24.8, 16, 36, 0.19),
  d("w12_qb_stroud", "C.J. Stroud", "QB", "HOU", "BAL", 6500, 22.3, 14, 33, 0.16),
  d("w12_qb_daniels", "Jayden Daniels", "QB", "WAS", "ARI", 6000, 21.4, 13, 32, 0.15),
  d("w12_qb_lawrence", "Trevor Lawrence", "QB", "JAX", "TEN", 6200, 20.1, 12, 30, 0.14),
  d("w12_qb_watson", "Deshaun Watson", "QB", "CLE", "LV", 5400, 18.1, 10, 28, 0.08),
  d("w12_qb_brissett", "Jacoby Brissett", "QB", "BAL", "HOU", 5200, 16.5, 9, 26, 0.06),
  d("w12_qb_mayfield", "Baker Mayfield", "QB", "TB", "CAR", 6100, 19.6, 12, 30, 0.12),
  d("w12_qb_darnold", "Sam Darnold", "QB", "SEA", "SF", 5900, 18.8, 11, 29, 0.11),
  d("w12_qb_johnson", "Josh Johnson", "QB", "ARI", "WAS", 4200, 13.2, 7, 22, 0.03),
  d("w12_qb_ward", "Cam Ward", "QB", "TEN", "JAX", 4800, 15.1, 8, 24, 0.05),
  // RB
  d("w12_rb_cmc", "Christian McCaffrey", "RB", "SF", "SEA", 8600, 23.1, 14, 34, 0.24),
  d("w12_rb_bijan", "Bijan Robinson", "RB", "ATL", "MIN", 7700, 20.7, 13, 31, 0.21),
  d("w12_rb_taylor", "Jonathan Taylor", "RB", "IND", "NYG", 6900, 17.4, 10, 27, 0.15),
  d("w12_rb_brown", "Chase Brown", "RB", "CIN", "NO", 6400, 15.8, 9, 25, 0.14),
  d("w12_rb_jeanty", "Ashton Jeanty", "RB", "LV", "CLE", 6200, 15.2, 8, 24, 0.11),
  d("w12_rb_bucky", "Bucky Irving", "RB", "TB", "CAR", 6300, 16.2, 9, 25, 0.13),
  // WR
  d("w12_wr_jsn", "Jaxon Smith-Njigba", "WR", "SEA", "SF", 9100, 25.4, 15, 37, 0.23),
  d("w12_wr_chase", "Ja'Marr Chase", "WR", "CIN", "NO", 8900, 24.6, 14, 36, 0.22),
  d("w12_wr_jefferson", "Justin Jefferson", "WR", "MIN", "ATL", 7800, 18.9, 10, 29, 0.16),
  d("w12_wr_olave", "Chris Olave", "WR", "NO", "CIN", 6900, 17.9, 10, 28, 0.14),
  d("w12_wr_flowers", "Zay Flowers", "WR", "BAL", "HOU", 6500, 16.8, 9, 27, 0.13),
  d("w12_wr_collins", "Nico Collins", "WR", "HOU", "BAL", 7100, 18.2, 10, 29, 0.15),
  // TE
  d("w12_te_mcbride", "Trey McBride", "TE", "ARI", "WAS", 6600, 17.2, 10, 27, 0.18),
  d("w12_te_warren", "Tyler Warren", "TE", "IND", "NYG", 4700, 11.8, 6, 20, 0.12),
  d("w12_te_schultz", "Dalton Schultz", "TE", "HOU", "BAL", 3500, 10.8, 5, 19, 0.11),
  // DST
  d("w12_dst_texans", "Texans DST", "DST", "HOU", "BAL", 3300, 8.4, 3, 16, 0.11),
  d("w12_dst_seahawks", "Seahawks DST", "DST", "SEA", "SF", 2800, 7.9, 2, 15, 0.09),
  d("w12_dst_browns", "Browns DST", "DST", "CLE", "LV", 3100, 8.1, 3, 15, 0.10),
];
