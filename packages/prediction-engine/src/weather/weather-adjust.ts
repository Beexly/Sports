/**
 * WS1 -- Canonical 30-Venue Stadium Azimuth Registry (24 VERIFIED / 6 UNVERIFIED),
 * Crosswind Decomposition, and Exp A Weather / Field-Goal Physics.
 *
 * Pure TypeScript, zero market inputs, zero I/O.
 */

export type AzimuthStatus = "VERIFIED" | "UNVERIFIED" | "DOME_INACTIVE";

export type WeatherRoofType = "open-air" | "retractable" | "fixed-dome" | "fixed-translucent";

export interface StadiumAzimuthSpec {
  readonly venueId: string;
  readonly teamAbbr: string;
  readonly teams: readonly string[];
  readonly stadiumName: string;
  readonly aliases: readonly string[];
  readonly seasonsActive: string;
  readonly roofType: WeatherRoofType;
  readonly lat: number;
  readonly lon: number;
  /** Canonical bidirectional field orientation in [0, 180) degrees, or null if UNVERIFIED. */
  readonly axisDeg: number | null;
  readonly azimuthStatus: AzimuthStatus;
  readonly crosswindEnabled: boolean;
  readonly notes: string;
}

/** Pinned measured Exp A coefficients (nflverse 2018-2025 outdoor OOF refit). */
export const EXPA_DROPBACK_EPA_WIND_PER_MPH = -0.00464;
export const EXPA_DROPBACK_EPA_PRECIP = -0.0734;
export const EXPA_DROPBACK_EPA_SNOW = -0.0443;
export const EXPA_DROPBACK_EPA_TEMP_PER_F = 0.00041;

export const EXPA_DEEP_BALL_SNOW_LOGIT = -0.336;
export const EXPA_DEEP_BALL_WIND_LINEAR = 0.0013;
export const EXPA_DEEP_BALL_WIND_QUAD = -0.0007;
export const EXPA_DEEP_BALL_PRECIP_LOGIT = -0.019;

export const EXPA_FG_DISTANCE_PER_YD = -0.1155;
export const EXPA_FG_WIND_PER_MPH = -0.018;
export const EXPA_FG_PRECIP_LOGIT = -0.11;
/** Pinned Exp A FG intercept giving exact 50-yd calm dry = 0.70400 (70.4%) and 30 mph = 0.58089 (58.1%). */
export const EXPA_FG_INTERCEPT = 6.641419;

const BLISS_SUPERDOME_TYPO_LON = -90.811111;
export const VERIFIED_SUPERDOME_LON = -90.0812;

function sigmoid(x: number): number {
  if (x >= 40) return 1.0;
  if (x <= -40) return 0.0;
  return 1.0 / (1.0 + Math.exp(-x));
}

function logit(p: number): number {
  const clamped = Math.min(1 - 1e-9, Math.max(1e-9, p));
  return Math.log(clamped / (1 - clamped));
}

/**
 * Normalize an orientation axis angle to canonical bidirectional `[0, 180)`.
 */
export function normalizeAxisDeg(deg: number): number {
  if (!Number.isFinite(deg)) {
    throw new Error(`normalizeAxisDeg: expected finite angle, got ${deg}`);
  }
  const mod = ((deg % 180) + 180) % 180;
  return Object.is(mod, -0) || Math.abs(mod - 180) < 1e-12 ? 0 : mod;
}

/**
 * Check whether `season` falls inside a `seasonsActive` range string (`"YYYY+"` or `"YYYY-YYYY"`).
 */
export function isSeasonActiveForVenue(seasonsActive: string, season: number): boolean {
  const s = seasonsActive.trim();
  if (s.endsWith("+")) {
    const start = Number.parseInt(s.slice(0, -1), 10);
    return Number.isFinite(start) ? season >= start : true;
  }
  const dashIdx = s.indexOf("-");
  if (dashIdx > 0) {
    const start = Number.parseInt(s.slice(0, dashIdx), 10);
    const end = Number.parseInt(s.slice(dashIdx + 1), 10);
    if (Number.isFinite(start) && Number.isFinite(end)) {
      return season >= start && season <= end;
    }
  }
  return true;
}

/**
 * Validate a venue row against known Superdome coordinate typos, `0 deg` placeholders,
 * and strict UNVERIFIED crosswind blocking.
 */
export function validateStadiumRecord(rec: StadiumAzimuthSpec): void {
  if (!Number.isFinite(rec.lat) || !Number.isFinite(rec.lon)) {
    throw new Error(`Invalid coordinates for ${rec.venueId}`);
  }
  if (Math.abs(rec.lon - BLISS_SUPERDOME_TYPO_LON) < 1e-4) {
    throw new Error(`Rejected Superdome Bliss typo longitude (${rec.lon}) on ${rec.venueId}`);
  }
  if (rec.teams.includes("NO") && Math.abs(rec.lon - VERIFIED_SUPERDOME_LON) > 1e-3) {
    throw new Error(
      `Superdome longitude must equal ${VERIFIED_SUPERDOME_LON}, got ${rec.lon}`,
    );
  }
  if (rec.axisDeg !== null) {
    if (!Number.isFinite(rec.axisDeg) || rec.axisDeg < 0 || rec.axisDeg >= 180) {
      throw new Error(`Axis degree for ${rec.venueId} must be in [0, 180), got ${rec.axisDeg}`);
    }
    if (rec.azimuthStatus === "VERIFIED" && Math.abs(rec.axisDeg) < 1e-9) {
      throw new Error(`Rejected 0 deg placeholder axis on VERIFIED venue ${rec.venueId}`);
    }
  } else if (rec.azimuthStatus === "VERIFIED") {
    throw new Error(`VERIFIED venue ${rec.venueId} requires a non-null axisDeg`);
  }
  if (rec.azimuthStatus !== "VERIFIED" && rec.crosswindEnabled) {
    throw new Error(`crosswindEnabled must be false when azimuthStatus=${rec.azimuthStatus} (${rec.venueId})`);
  }
  if ((rec.roofType === "fixed-dome" || rec.roofType === "fixed-translucent") && rec.crosswindEnabled) {
    throw new Error(`Indoor venue ${rec.venueId} (${rec.roofType}) must keep crosswindEnabled=false`);
  }
}

export const STADIUM_AZIMUTH_TABLE: readonly StadiumAzimuthSpec[] = [
  {
    venueId: "ARI",
    teamAbbr: "ARI",
    teams: ["ARI"],
    stadiumName: "State Farm Stadium",
    aliases: [],
    seasonsActive: "2006+",
    roofType: "retractable",
    lat: 33.5270393,
    lon: -112.2617088,
    axisDeg: 143.7,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Bliss 150.0 vs OUW 143.7 (diff 6.3 deg); active ONLY when roofOpen=true",
  },
  {
    venueId: "ATL",
    teamAbbr: "ATL",
    teams: ["ATL"],
    stadiumName: "Mercedes-Benz Stadium",
    aliases: [],
    seasonsActive: "2017+",
    roofType: "retractable",
    lat: 33.7554123,
    lon: -84.4008493,
    axisDeg: null,
    azimuthStatus: "UNVERIFIED",
    crosswindEnabled: false,
    notes: "Source conflict (Bliss 70.9 vs OUW 20.0); barred from crosswind decomposition",
  },
  {
    venueId: "BAL",
    teamAbbr: "BAL",
    teams: ["BAL"],
    stadiumName: "M&T Bank Stadium",
    aliases: [],
    seasonsActive: "1998+",
    roofType: "open-air",
    lat: 39.2779734,
    lon: -76.6226651,
    axisDeg: 104.4,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Bliss 109.5 vs OUW 104.4 (diff 5.1 deg); verified open-air azimuth",
  },
  {
    venueId: "BUF",
    teamAbbr: "BUF",
    teams: ["BUF"],
    stadiumName: "Highmark Stadium",
    aliases: [
      "Highmark Stadium (1973)",
      "New Highmark Stadium",
      "New Era Field",
      "Ralph Wilson Stadium",
      "BUF_1973",
      "BUF_2026",
    ],
    seasonsActive: "1973+",
    roofType: "open-air",
    lat: 42.7730293,
    lon: -78.7921925,
    axisDeg: null,
    azimuthStatus: "UNVERIFIED",
    crosswindEnabled: false,
    notes: "Source conflict (Bliss 122.1 vs OUW 0.6 vs Lease 168.0); barred from crosswind decomposition",
  },
  {
    venueId: "CAR",
    teamAbbr: "CAR",
    teams: ["CAR"],
    stadiumName: "Bank of America Stadium",
    aliases: [],
    seasonsActive: "1996+",
    roofType: "open-air",
    lat: 35.225774,
    lon: -80.8528276,
    axisDeg: 150.1,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Bliss 142.4 vs OUW 150.1 (diff 7.7 deg); verified open-air azimuth",
  },
  {
    venueId: "CHI",
    teamAbbr: "CHI",
    teams: ["CHI"],
    stadiumName: "Soldier Field",
    aliases: [],
    seasonsActive: "1971+",
    roofType: "open-air",
    lat: 41.8624515,
    lon: -87.6167151,
    axisDeg: 170.5,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Bliss 173.9 vs OUW 170.5 (diff 3.4 deg); verified HRRR game-window azimuth",
  },
  {
    venueId: "CIN",
    teamAbbr: "CIN",
    teams: ["CIN"],
    stadiumName: "Paycor Stadium",
    aliases: ["Paul Brown Stadium"],
    seasonsActive: "2000+",
    roofType: "open-air",
    lat: 39.0954645,
    lon: -84.5160488,
    axisDeg: 146.3,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Bliss 140.6 vs OUW 146.3 (diff 5.7 deg); verified open-air azimuth",
  },
  {
    venueId: "CLE",
    teamAbbr: "CLE",
    teams: ["CLE"],
    stadiumName: "Huntington Bank Field",
    aliases: ["Cleveland Browns Stadium", "FirstEnergy Stadium"],
    seasonsActive: "1999+",
    roofType: "open-air",
    lat: 41.5060559,
    lon: -81.6997118,
    axisDeg: 50.7,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Bliss 56.1 vs OUW 50.7 (diff 5.4 deg); verified HRRR game-window azimuth",
  },
  {
    venueId: "DAL",
    teamAbbr: "DAL",
    teams: ["DAL"],
    stadiumName: "AT&T Stadium",
    aliases: [],
    seasonsActive: "2009+",
    roofType: "retractable",
    lat: 32.7478503,
    lon: -97.0928337,
    axisDeg: 57.7,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Bliss 68.0 vs OUW 57.7 (diff 10.3 deg); active ONLY when roofOpen=true",
  },
  {
    venueId: "DEN",
    teamAbbr: "DEN",
    teams: ["DEN"],
    stadiumName: "Empower Field at Mile High",
    aliases: [],
    seasonsActive: "2001+",
    roofType: "open-air",
    lat: 39.743952,
    lon: -105.0192228,
    axisDeg: 5.0,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "OUW 5.0 deg (Bliss 0 placeholder discarded); verified HRRR game-window azimuth",
  },
  {
    venueId: "DET",
    teamAbbr: "DET",
    teams: ["DET"],
    stadiumName: "Ford Field",
    aliases: [],
    seasonsActive: "2002+",
    roofType: "fixed-dome",
    lat: 42.3399568,
    lon: -83.0456166,
    axisDeg: null,
    azimuthStatus: "UNVERIFIED",
    crosswindEnabled: false,
    notes: "Fixed opaque dome with source conflict (Bliss 63.7 vs OUW 130.0 un-remeasured); barred from crosswind",
  },
  {
    venueId: "GB",
    teamAbbr: "GB",
    teams: ["GB"],
    stadiumName: "Lambeau Field",
    aliases: [],
    seasonsActive: "1957+",
    roofType: "open-air",
    lat: 44.5009705,
    lon: -88.0619681,
    axisDeg: 5.8,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "OUW 5.8 deg (Bliss 0 placeholder discarded); verified HRRR game-window azimuth",
  },
  {
    venueId: "HOU",
    teamAbbr: "HOU",
    teams: ["HOU"],
    stadiumName: "Reliant Stadium",
    aliases: ["NRG Stadium"],
    seasonsActive: "2002+",
    roofType: "retractable",
    lat: 29.68486,
    lon: -95.4108,
    axisDeg: null,
    azimuthStatus: "UNVERIFIED",
    crosswindEnabled: false,
    notes: "Reverted Aug 2026 alias Reliant Stadium / NRG Stadium; conflict (Bliss 178.2 vs OUW 155.0); barred from crosswind",
  },
  {
    venueId: "IND",
    teamAbbr: "IND",
    teams: ["IND"],
    stadiumName: "Lucas Oil Stadium",
    aliases: [],
    seasonsActive: "2008+",
    roofType: "retractable",
    lat: 39.7590621,
    lon: -86.1638376,
    axisDeg: null,
    azimuthStatus: "UNVERIFIED",
    crosswindEnabled: false,
    notes: "Source conflict (Bliss 26.6 vs OUW 10.0 un-remeasured); barred from crosswind decomposition",
  },
  {
    venueId: "JAX",
    teamAbbr: "JAX",
    teams: ["JAX"],
    stadiumName: "EverBank Stadium",
    aliases: ["TIAA Bank Field"],
    seasonsActive: "1995+",
    roofType: "open-air",
    lat: 30.3239811,
    lon: -81.6373046,
    axisDeg: 15.3,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Bliss 16.7 vs OUW 15.3 (diff 1.4 deg); verified open-air azimuth",
  },
  {
    venueId: "KC",
    teamAbbr: "KC",
    teams: ["KC"],
    stadiumName: "Arrowhead Stadium",
    aliases: ["GEHA Field at Arrowhead Stadium"],
    seasonsActive: "1972+",
    roofType: "open-air",
    lat: 39.0489358,
    lon: -94.4839993,
    axisDeg: 142.5,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Bliss 136.3 vs OUW 142.5 (diff 6.2 deg); verified HRRR game-window azimuth",
  },
  {
    venueId: "LV",
    teamAbbr: "LV",
    teams: ["LV"],
    stadiumName: "Allegiant Stadium",
    aliases: [],
    seasonsActive: "2020+",
    roofType: "fixed-translucent",
    lat: 36.0907359,
    lon: -115.1833303,
    axisDeg: 26.1,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: false,
    notes: "OUW 26.1 deg NNE-SSW (Bliss 0 placeholder discarded); fixed translucent roof wind=0",
  },
  {
    venueId: "METLIFE",
    teamAbbr: "NYG/NYJ",
    teams: ["NYG", "NYJ"],
    stadiumName: "MetLife Stadium",
    aliases: [],
    seasonsActive: "2010+",
    roofType: "open-air",
    lat: 40.8135071,
    lon: -74.0743442,
    axisDeg: 171.6,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Shared NYG/NYJ venue; Bliss 165.5 vs OUW 171.6 (diff 6.1 deg); verified open-air azimuth",
  },
  {
    venueId: "MIA",
    teamAbbr: "MIA",
    teams: ["MIA"],
    stadiumName: "Hard Rock Stadium",
    aliases: [],
    seasonsActive: "1987+",
    roofType: "open-air",
    lat: 25.9579032,
    lon: -80.2388497,
    axisDeg: 126.9,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Bliss 122.1 vs OUW 126.9 (diff 4.8 deg); verified open-air azimuth",
  },
  {
    venueId: "MIN",
    teamAbbr: "MIN",
    teams: ["MIN"],
    stadiumName: "U.S. Bank Stadium",
    aliases: [],
    seasonsActive: "2016+",
    roofType: "fixed-translucent",
    lat: 44.9749861,
    lon: -93.2598737,
    axisDeg: 140.0,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: false,
    notes: "Bliss 129.9 vs OUW 140.0 (diff 10.1 deg); fixed translucent roof wind=0",
  },
  {
    venueId: "NE",
    teamAbbr: "NE",
    teams: ["NE"],
    stadiumName: "Gillette Stadium",
    aliases: [],
    seasonsActive: "2002+",
    roofType: "open-air",
    lat: 42.0908879,
    lon: -71.2641731,
    axisDeg: 152.2,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Bliss 163.0 vs OUW 152.2 (diff 10.8 deg); verified open-air azimuth",
  },
  {
    venueId: "NO",
    teamAbbr: "NO",
    teams: ["NO"],
    stadiumName: "Caesars Superdome",
    aliases: ["Mercedes-Benz Superdome", "Louisiana Superdome"],
    seasonsActive: "1975+",
    roofType: "fixed-dome",
    lat: 29.9510489,
    lon: -90.0812,
    axisDeg: 40.0,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: false,
    notes: "Bliss 30.0 vs OUW 40.0; fixed opaque dome wind=0; verified Superdome lon -90.0812 (not -90.811111)",
  },
  {
    venueId: "PHI",
    teamAbbr: "PHI",
    teams: ["PHI"],
    stadiumName: "Lincoln Financial Field",
    aliases: [],
    seasonsActive: "2003+",
    roofType: "open-air",
    lat: 39.9009099,
    lon: -75.1674892,
    axisDeg: 167.0,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Bliss 171.0 vs OUW 167.0 (diff 4.0 deg); verified open-air azimuth",
  },
  {
    venueId: "PIT",
    teamAbbr: "PIT",
    teams: ["PIT"],
    stadiumName: "Acrisure Stadium",
    aliases: ["Heinz Field"],
    seasonsActive: "2001+",
    roofType: "open-air",
    lat: 40.4467166,
    lon: -80.0157199,
    axisDeg: 165.3,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Bliss 153.9 vs OUW 165.3 (diff 11.4 deg); verified open-air azimuth",
  },
  {
    venueId: "SEA",
    teamAbbr: "SEA",
    teams: ["SEA"],
    stadiumName: "Lumen Field",
    aliases: ["CenturyLink Field"],
    seasonsActive: "2002+",
    roofType: "open-air",
    lat: 47.5953459,
    lon: -122.3316443,
    axisDeg: 9.8,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "OUW 9.8 deg (Bliss 0 placeholder discarded); verified open-air azimuth",
  },
  {
    venueId: "SF",
    teamAbbr: "SF",
    teams: ["SF"],
    stadiumName: "Levi's Stadium",
    aliases: [],
    seasonsActive: "2014+",
    roofType: "open-air",
    lat: 37.4029867,
    lon: -121.9696489,
    axisDeg: 141.7,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Bliss 150.0 vs OUW 141.7 (diff 8.3 deg); verified open-air azimuth",
  },
  {
    venueId: "SOFI",
    teamAbbr: "LAR/LAC",
    teams: ["LAR", "LAC"],
    stadiumName: "SoFi Stadium",
    aliases: [],
    seasonsActive: "2020+",
    roofType: "fixed-translucent",
    lat: 33.9534074,
    lon: -118.3390098,
    axisDeg: null,
    azimuthStatus: "UNVERIFIED",
    crosswindEnabled: false,
    notes: "Shared LAR/LAC translucent canopy venue; conflict (Bliss 158.2 vs OUW 122.0); barred from crosswind",
  },
  {
    venueId: "TB",
    teamAbbr: "TB",
    teams: ["TB"],
    stadiumName: "Raymond James Stadium",
    aliases: [],
    seasonsActive: "1998+",
    roofType: "open-air",
    lat: 27.9759793,
    lon: -82.5033545,
    axisDeg: 8.0,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "OUW 8.0 deg (Bliss 0 placeholder discarded); verified open-air azimuth",
  },
  {
    venueId: "TEN",
    teamAbbr: "TEN",
    teams: ["TEN"],
    stadiumName: "Nissan Stadium",
    aliases: [],
    seasonsActive: "1999+",
    roofType: "open-air",
    lat: 36.1665236,
    lon: -86.7713148,
    axisDeg: 160.8,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Bliss 154.6 vs OUW 160.8 (diff 6.2 deg); verified open-air azimuth",
  },
  {
    venueId: "WAS",
    teamAbbr: "WAS",
    teams: ["WAS"],
    stadiumName: "Northwest Stadium",
    aliases: ["FedExField", "Commanders Field"],
    seasonsActive: "1997+",
    roofType: "open-air",
    lat: 38.9076694,
    lon: -76.864533,
    axisDeg: 124.2,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Bliss 115.0 vs OUW 124.2 (diff 9.2 deg); verified open-air azimuth",
  },
] as const;

for (const venue of STADIUM_AZIMUTH_TABLE) {
  validateStadiumRecord(venue);
}

/**
 * Resolve canonical venue azimuth spec for a team/venue name & season.
 * Honors `seasonsActive` windows (e.g., returns null for LAR at SoFi prior to 2020).
 */
export function resolveStadiumAzimuthSpec(
  teamOrVenue: string,
  season = 2026,
): StadiumAzimuthSpec | null {
  const key = teamOrVenue.trim().toUpperCase();
  const normalizedTeam =
    key === "WSH" ? "WAS" : key === "JAC" ? "JAX" : key === "LA" ? "LAR" : key;

  for (const v of STADIUM_AZIMUTH_TABLE) {
    const matchesIdOrTeam =
      v.venueId === key ||
      v.teams.includes(normalizedTeam) ||
      v.stadiumName.toUpperCase() === key ||
      v.aliases.some((a) => a.toUpperCase() === key);
    if (matchesIdOrTeam && isSeasonActiveForVenue(v.seasonsActive, season)) {
      return v;
    }
  }
  return null;
}

export interface CrosswindInput {
  readonly windMph: number;
  readonly windFromDeg: number | null;
  readonly axisDeg: number | null;
  readonly azimuthStatus: AzimuthStatus;
  readonly roofType?: WeatherRoofType;
  readonly roofOpen?: boolean;
}

export interface CrosswindResult {
  readonly effectiveWindMph: number;
  readonly crosswindMph: number | null;
  readonly alongwindMph: number | null;
  readonly gatedReason: string | null;
}

/**
 * Decompose wind vector onto field cross-axis and along-axis.
 * Strictly invariant under `axisDeg <-> axisDeg + 180`.
 * Strictly BARS any non-VERIFIED venue (`crosswindMph = null`, `alongwindMph = null`).
 */
export function decomposeCrosswind(input: CrosswindInput): CrosswindResult {
  const { windMph, windFromDeg, axisDeg, azimuthStatus, roofType = "open-air", roofOpen = false } = input;
  if (!Number.isFinite(windMph) || windMph < 0) {
    throw new Error(`decomposeCrosswind: windMph must be finite and >= 0, got ${windMph}`);
  }
  const isIndoorClosed =
    azimuthStatus === "DOME_INACTIVE" ||
    roofType === "fixed-dome" ||
    roofType === "fixed-translucent" ||
    (roofType === "retractable" && !roofOpen);
  const effectiveWindMph = isIndoorClosed ? 0 : windMph;

  if (azimuthStatus !== "VERIFIED" || axisDeg === null || !Number.isFinite(axisDeg)) {
    return {
      effectiveWindMph,
      crosswindMph: null,
      alongwindMph: null,
      gatedReason: `azimuth_${azimuthStatus.toLowerCase()}`,
    };
  }
  if (isIndoorClosed) {
    return {
      effectiveWindMph: 0,
      crosswindMph: 0,
      alongwindMph: 0,
      gatedReason:
        roofType === "fixed-dome" || roofType === "fixed-translucent" ? "dome_inactive" : "roof_closed",
    };
  }
  if (windFromDeg === null || !Number.isFinite(windFromDeg)) {
    return {
      effectiveWindMph,
      crosswindMph: null,
      alongwindMph: null,
      gatedReason: "missing_wind_direction",
    };
  }
  const rad = ((windFromDeg - normalizeAxisDeg(axisDeg)) * Math.PI) / 180;
  return {
    effectiveWindMph,
    crosswindMph: windMph * Math.abs(Math.sin(rad)),
    alongwindMph: windMph * Math.abs(Math.cos(rad)),
    gatedReason: null,
  };
}

export interface ExpAWeatherInputs {
  readonly windMph: number;
  readonly isPrecip: boolean;
  readonly isSnow?: boolean;
  readonly tempF: number;
  readonly isIndoor?: boolean;
}

/**
 * Exp A OOF team/play EPA weather adjustment:
 * `dEPA_wx = -0.00464 * W_mph - 0.0734 * I_precip - 0.0443 * I_snow + 0.00041 * (T_F - 70)`.
 */
export function computeExpAWeatherDeltaEpa(input: ExpAWeatherInputs): number {
  const { windMph, isPrecip, isSnow = false, tempF, isIndoor = false } = input;
  if (!Number.isFinite(windMph) || !Number.isFinite(tempF)) {
    throw new Error("computeExpAWeatherDeltaEpa: windMph and tempF must be finite");
  }
  if (isIndoor) return 0;
  return (
    EXPA_DROPBACK_EPA_WIND_PER_MPH * Math.max(0, windMph) +
    EXPA_DROPBACK_EPA_PRECIP * (isPrecip ? 1 : 0) +
    EXPA_DROPBACK_EPA_SNOW * (isSnow ? 1 : 0) +
    EXPA_DROPBACK_EPA_TEMP_PER_F * (tempF - 70)
  );
}

/**
 * Adjust baseline passing EPA/play projection using pure physical Exp A weather physics.
 */
export function adjustPassingProjection(baseEpaPerPlay: number, gameWeather: ExpAWeatherInputs): number {
  if (!Number.isFinite(baseEpaPerPlay)) {
    throw new Error("adjustPassingProjection: baseEpaPerPlay must be finite");
  }
  return baseEpaPerPlay + computeExpAWeatherDeltaEpa(gameWeather);
}

/**
 * Exp A OOF deep-pass rate logit delta:
 * `dLogit_deep = -0.336 * I_snow + 0.0013 * W - 0.0007 * W^2 - 0.019 * I_precip`.
 */
export function computeExpADeepPassDeltaLogit(input: {
  readonly windMph: number;
  readonly isPrecip: boolean;
  readonly isSnow?: boolean;
  readonly isIndoor?: boolean;
}): number {
  const { windMph, isPrecip, isSnow = false, isIndoor = false } = input;
  if (!Number.isFinite(windMph)) {
    throw new Error("computeExpADeepPassDeltaLogit: windMph must be finite");
  }
  if (isIndoor) return 0;
  const w = Math.max(0, windMph);
  return (
    EXPA_DEEP_BALL_SNOW_LOGIT * (isSnow ? 1 : 0) +
    EXPA_DEEP_BALL_WIND_LINEAR * w +
    EXPA_DEEP_BALL_WIND_QUAD * w * w +
    EXPA_DEEP_BALL_PRECIP_LOGIT * (isPrecip ? 1 : 0)
  );
}

/**
 * Adjust baseline deep-ball completion/target probability in log-odds space via Exp A physics.
 */
export function adjustDeepTargetShare(
  baseProb: number,
  gameWeather: {
    readonly windMph: number;
    readonly isPrecip: boolean;
    readonly isSnow?: boolean;
    readonly isIndoor?: boolean;
  },
): number {
  if (!Number.isFinite(baseProb) || baseProb <= 0 || baseProb >= 1) {
    throw new Error("adjustDeepTargetShare: baseProb must be finite in (0, 1)");
  }
  const dLogit = computeExpADeepPassDeltaLogit(gameWeather);
  return sigmoid(logit(baseProb) + dLogit);
}

/**
 * Exp A OOF field-goal make probability:
 * `fgMakeProb = sigmoid(intercept - 0.1155 * d_yd - 0.0180 * W - 0.110 * I_precip)`.
 */
export function fgMakeProb(
  distanceYd: number,
  windMph: number,
  isPrecip: boolean,
  intercept: number = EXPA_FG_INTERCEPT,
  isIndoor = false,
): number {
  if (!Number.isFinite(distanceYd) || !Number.isFinite(windMph) || !Number.isFinite(intercept)) {
    throw new Error("fgMakeProb: distanceYd, windMph, and intercept must be finite");
  }
  const effWind = isIndoor ? 0 : Math.max(0, windMph);
  const effPrecip = isIndoor ? 0 : isPrecip ? 1 : 0;
  return sigmoid(
    intercept +
      EXPA_FG_DISTANCE_PER_YD * distanceYd +
      EXPA_FG_WIND_PER_MPH * effWind +
      EXPA_FG_PRECIP_LOGIT * effPrecip,
  );
}
