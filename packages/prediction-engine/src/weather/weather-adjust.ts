/**
 * WS1 — Canonical Stadium Azimuth Registry Validation, Crosswind Decomposition,
 * and Exp A Weather / Field-Goal Physics.
 *
 * Pure TypeScript, zero market inputs, zero I/O.
 */

export type AzimuthStatus = "VERIFIED" | "PARTIAL" | "UNVERIFIED" | "DOME_INACTIVE";

export type WeatherRoofType = "open-air" | "retractable" | "fixed-dome";

export interface StadiumAzimuthSpec {
  readonly venueId: string;
  readonly teamAbbr: string;
  readonly stadiumName: string;
  readonly aliases: readonly string[];
  readonly seasonsActive: string;
  readonly roofType: WeatherRoofType;
  readonly lat: number;
  readonly lon: number;
  /** Canonical bidirectional field orientation in [0, 180) degrees, or null if unknown/inactive. */
  readonly axisDeg: number | null;
  readonly azimuthStatus: AzimuthStatus;
  readonly crosswindEnabled: boolean;
  readonly notes: string;
}

/** Exp A walk-forward pinned FG intercept from `data/engine/expA_results.json` (2019-2021 fit). */
export const EXPA_FG_INTERCEPT = 6.645596;

const BLISS_SUPERDOME_TYPO_LON = -90.811111;
export const VERIFIED_SUPERDOME_LON = -90.0812;

function sigmoid(x: number): number {
  if (x >= 40) return 1.0;
  if (x <= -40) return 0.0;
  return 1.0 / (1.0 + Math.exp(-x));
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
 * Validate a venue row against known Superdome coordinate typos and `0 deg` placeholders.
 */
export function validateStadiumRecord(rec: StadiumAzimuthSpec): void {
  if (!Number.isFinite(rec.lat) || !Number.isFinite(rec.lon)) {
    throw new Error(`Invalid coordinates for ${rec.venueId}`);
  }
  if (Math.abs(rec.lon - BLISS_SUPERDOME_TYPO_LON) < 1e-4) {
    throw new Error(`Rejected Superdome Bliss typo longitude (${rec.lon}) on ${rec.venueId}`);
  }
  if (rec.teamAbbr === "NO" && Math.abs(rec.lon - VERIFIED_SUPERDOME_LON) > 1e-3) {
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
}

export const STADIUM_AZIMUTH_TABLE: readonly StadiumAzimuthSpec[] = [
  {
    venueId: "ARI",
    teamAbbr: "ARI",
    stadiumName: "State Farm Stadium",
    aliases: [],
    seasonsActive: "2006+",
    roofType: "retractable",
    lat: 33.5270393,
    lon: -112.2617088,
    axisDeg: 143.7,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Active only when roofOpen=true",
  },
  {
    venueId: "ATL",
    teamAbbr: "ATL",
    stadiumName: "Mercedes-Benz Stadium",
    aliases: [],
    seasonsActive: "2017+",
    roofType: "retractable",
    lat: 33.7554123,
    lon: -84.4008493,
    axisDeg: 90.0,
    azimuthStatus: "UNVERIFIED",
    crosswindEnabled: false,
    notes: "Overwrote invalid 20.0 deg with ~90.0 deg E-W orientation; crosswind gated OFF",
  },
  {
    venueId: "BAL",
    teamAbbr: "BAL",
    stadiumName: "M&T Bank Stadium",
    aliases: [],
    seasonsActive: "1998+",
    roofType: "open-air",
    lat: 39.2779734,
    lon: -76.6226651,
    axisDeg: null,
    azimuthStatus: "PARTIAL",
    crosswindEnabled: false,
    notes: "Conflicting sources (+/-10 deg); crosswind gated OFF",
  },
  {
    venueId: "BUF_1973",
    teamAbbr: "BUF",
    stadiumName: "Highmark Stadium (1973)",
    aliases: ["Highmark Stadium", "New Era Field", "Ralph Wilson Stadium"],
    seasonsActive: "2018-2025",
    roofType: "open-air",
    lat: 42.7730293,
    lon: -78.7921925,
    axisDeg: 77.0,
    azimuthStatus: "PARTIAL",
    crosswindEnabled: false,
    notes: "Legacy venue for 2018-2025 historical backtests; crosswind gated OFF",
  },
  {
    venueId: "BUF_2026",
    teamAbbr: "BUF",
    stadiumName: "New Highmark Stadium",
    aliases: ["Highmark Stadium"],
    seasonsActive: "2026+",
    roofType: "open-air",
    lat: 42.7730293,
    lon: -78.7921925,
    axisDeg: null,
    azimuthStatus: "PARTIAL",
    crosswindEnabled: false,
    notes: "Open air + 65% seat canopy; 0.6 deg OUW vs 168.0 deg Erie County Lease; crosswind gated OFF",
  },
  {
    venueId: "CAR",
    teamAbbr: "CAR",
    stadiumName: "Bank of America Stadium",
    aliases: [],
    seasonsActive: "1996+",
    roofType: "open-air",
    lat: 35.225774,
    lon: -80.8528276,
    axisDeg: null,
    azimuthStatus: "PARTIAL",
    crosswindEnabled: false,
    notes: "Conflicting sources (+/-10 deg); crosswind gated OFF",
  },
  {
    venueId: "CHI",
    teamAbbr: "CHI",
    stadiumName: "Soldier Field",
    aliases: [],
    seasonsActive: "1971+",
    roofType: "open-air",
    lat: 41.8624515,
    lon: -87.6167151,
    axisDeg: null,
    azimuthStatus: "PARTIAL",
    crosswindEnabled: false,
    notes: "Partial; crosswind gated OFF",
  },
  {
    venueId: "CIN",
    teamAbbr: "CIN",
    stadiumName: "Paycor Stadium",
    aliases: ["Paul Brown Stadium"],
    seasonsActive: "2000+",
    roofType: "open-air",
    lat: 39.0954645,
    lon: -84.5160488,
    axisDeg: 146.3,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Multi-source verified [0, 180) axis",
  },
  {
    venueId: "CLE",
    teamAbbr: "CLE",
    stadiumName: "Huntington Bank Field",
    aliases: ["Cleveland Browns Stadium", "FirstEnergy Stadium"],
    seasonsActive: "1999+",
    roofType: "open-air",
    lat: 41.5060559,
    lon: -81.6997118,
    axisDeg: 50.7,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Multi-source verified [0, 180) axis",
  },
  {
    venueId: "DAL",
    teamAbbr: "DAL",
    stadiumName: "AT&T Stadium",
    aliases: [],
    seasonsActive: "2009+",
    roofType: "retractable",
    lat: 32.7478503,
    lon: -97.0928337,
    axisDeg: null,
    azimuthStatus: "UNVERIFIED",
    crosswindEnabled: false,
    notes: "Azimuth unverified; crosswind gated OFF",
  },
  {
    venueId: "DEN",
    teamAbbr: "DEN",
    stadiumName: "Empower Field at Mile High",
    aliases: [],
    seasonsActive: "2001+",
    roofType: "open-air",
    lat: 39.743952,
    lon: -105.0192228,
    axisDeg: null,
    azimuthStatus: "PARTIAL",
    crosswindEnabled: false,
    notes: "Partial; crosswind gated OFF",
  },
  {
    venueId: "DET",
    teamAbbr: "DET",
    stadiumName: "Ford Field",
    aliases: [],
    seasonsActive: "2002+",
    roofType: "fixed-dome",
    lat: 42.3399568,
    lon: -83.0456166,
    axisDeg: null,
    azimuthStatus: "DOME_INACTIVE",
    crosswindEnabled: false,
    notes: "Fixed dome (wind=0)",
  },
  {
    venueId: "GB",
    teamAbbr: "GB",
    stadiumName: "Lambeau Field",
    aliases: [],
    seasonsActive: "1957+",
    roofType: "open-air",
    lat: 44.5009705,
    lon: -88.0619681,
    axisDeg: null,
    azimuthStatus: "PARTIAL",
    crosswindEnabled: false,
    notes: "Partial; crosswind gated OFF",
  },
  {
    venueId: "HOU",
    teamAbbr: "HOU",
    stadiumName: "Reliant Stadium",
    aliases: ["NRG Stadium"],
    seasonsActive: "2002+",
    roofType: "retractable",
    lat: 29.68486,
    lon: -95.4108,
    axisDeg: null,
    azimuthStatus: "UNVERIFIED",
    crosswindEnabled: false,
    notes: "Reverted Aug 2026 alias Reliant Stadium / NRG Stadium; crosswind gated OFF",
  },
  {
    venueId: "IND",
    teamAbbr: "IND",
    stadiumName: "Lucas Oil Stadium",
    aliases: [],
    seasonsActive: "2008+",
    roofType: "retractable",
    lat: 39.7590621,
    lon: -86.1638376,
    axisDeg: null,
    azimuthStatus: "UNVERIFIED",
    crosswindEnabled: false,
    notes: "Azimuth unverified; crosswind gated OFF",
  },
  {
    venueId: "JAX",
    teamAbbr: "JAX",
    stadiumName: "EverBank Stadium",
    aliases: ["TIAA Bank Field"],
    seasonsActive: "1995+",
    roofType: "open-air",
    lat: 30.3239811,
    lon: -81.6373046,
    axisDeg: 15.3,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Multi-source verified [0, 180) axis",
  },
  {
    venueId: "KC",
    teamAbbr: "KC",
    stadiumName: "Arrowhead Stadium",
    aliases: ["GEHA Field at Arrowhead Stadium"],
    seasonsActive: "1972+",
    roofType: "open-air",
    lat: 39.0489358,
    lon: -94.4839993,
    axisDeg: 142.5,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Multi-source verified [0, 180) axis",
  },
  {
    venueId: "LAC",
    teamAbbr: "LAC",
    stadiumName: "SoFi Stadium",
    aliases: [],
    seasonsActive: "2020+",
    roofType: "fixed-dome",
    lat: 33.9534074,
    lon: -118.3390098,
    axisDeg: null,
    azimuthStatus: "UNVERIFIED",
    crosswindEnabled: false,
    notes: "Canopy dome hybrid; azimuth unverified; crosswind gated OFF",
  },
  {
    venueId: "LAR",
    teamAbbr: "LAR",
    stadiumName: "SoFi Stadium",
    aliases: [],
    seasonsActive: "2020+",
    roofType: "fixed-dome",
    lat: 33.9534074,
    lon: -118.3390098,
    axisDeg: null,
    azimuthStatus: "UNVERIFIED",
    crosswindEnabled: false,
    notes: "Canopy dome hybrid; azimuth unverified; crosswind gated OFF",
  },
  {
    venueId: "LV",
    teamAbbr: "LV",
    stadiumName: "Allegiant Stadium",
    aliases: [],
    seasonsActive: "2020+",
    roofType: "fixed-dome",
    lat: 36.0907359,
    lon: -115.1833303,
    axisDeg: null,
    azimuthStatus: "DOME_INACTIVE",
    crosswindEnabled: false,
    notes: "Fixed dome (wind=0)",
  },
  {
    venueId: "MIA",
    teamAbbr: "MIA",
    stadiumName: "Hard Rock Stadium",
    aliases: [],
    seasonsActive: "1987+",
    roofType: "open-air",
    lat: 25.9579032,
    lon: -80.2388497,
    axisDeg: 126.9,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Multi-source verified [0, 180) axis",
  },
  {
    venueId: "MIN",
    teamAbbr: "MIN",
    stadiumName: "U.S. Bank Stadium",
    aliases: [],
    seasonsActive: "2016+",
    roofType: "fixed-dome",
    lat: 44.9749861,
    lon: -93.2598737,
    axisDeg: null,
    azimuthStatus: "DOME_INACTIVE",
    crosswindEnabled: false,
    notes: "Fixed dome (wind=0)",
  },
  {
    venueId: "NE",
    teamAbbr: "NE",
    stadiumName: "Gillette Stadium",
    aliases: [],
    seasonsActive: "2002+",
    roofType: "open-air",
    lat: 42.0908879,
    lon: -71.2641731,
    axisDeg: null,
    azimuthStatus: "PARTIAL",
    crosswindEnabled: false,
    notes: "Conflicting sources (+/-10 deg); crosswind gated OFF",
  },
  {
    venueId: "NO",
    teamAbbr: "NO",
    stadiumName: "Caesars Superdome",
    aliases: ["Mercedes-Benz Superdome", "Louisiana Superdome"],
    seasonsActive: "1975+",
    roofType: "fixed-dome",
    lat: 29.9510489,
    lon: -90.0812,
    axisDeg: null,
    azimuthStatus: "DOME_INACTIVE",
    crosswindEnabled: false,
    notes: "Fixed dome (wind=0); Superdome verified lon -90.0812",
  },
  {
    venueId: "NYG",
    teamAbbr: "NYG",
    stadiumName: "MetLife Stadium",
    aliases: [],
    seasonsActive: "2010+",
    roofType: "open-air",
    lat: 40.8135071,
    lon: -74.0743442,
    axisDeg: null,
    azimuthStatus: "PARTIAL",
    crosswindEnabled: false,
    notes: "Partial; crosswind gated OFF",
  },
  {
    venueId: "NYJ",
    teamAbbr: "NYJ",
    stadiumName: "MetLife Stadium",
    aliases: [],
    seasonsActive: "2010+",
    roofType: "open-air",
    lat: 40.8135071,
    lon: -74.0743442,
    axisDeg: null,
    azimuthStatus: "PARTIAL",
    crosswindEnabled: false,
    notes: "Partial; crosswind gated OFF",
  },
  {
    venueId: "PHI",
    teamAbbr: "PHI",
    stadiumName: "Lincoln Financial Field",
    aliases: [],
    seasonsActive: "2003+",
    roofType: "open-air",
    lat: 39.9009099,
    lon: -75.1674892,
    axisDeg: 167.0,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Multi-source verified [0, 180) axis",
  },
  {
    venueId: "PIT",
    teamAbbr: "PIT",
    stadiumName: "Acrisure Stadium",
    aliases: ["Heinz Field"],
    seasonsActive: "2001+",
    roofType: "open-air",
    lat: 40.4467166,
    lon: -80.0157199,
    axisDeg: null,
    azimuthStatus: "PARTIAL",
    crosswindEnabled: false,
    notes: "Conflicting sources (+/-10 deg); crosswind gated OFF",
  },
  {
    venueId: "SEA",
    teamAbbr: "SEA",
    stadiumName: "Lumen Field",
    aliases: ["CenturyLink Field"],
    seasonsActive: "2002+",
    roofType: "open-air",
    lat: 47.5953459,
    lon: -122.3316443,
    axisDeg: null,
    azimuthStatus: "PARTIAL",
    crosswindEnabled: false,
    notes: "Conflicting sources (+/-10 deg); crosswind gated OFF",
  },
  {
    venueId: "SF",
    teamAbbr: "SF",
    stadiumName: "Levi's Stadium",
    aliases: [],
    seasonsActive: "2014+",
    roofType: "open-air",
    lat: 37.4029867,
    lon: -121.9696489,
    axisDeg: 141.7,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Multi-source verified [0, 180) axis",
  },
  {
    venueId: "TB",
    teamAbbr: "TB",
    stadiumName: "Raymond James Stadium",
    aliases: [],
    seasonsActive: "1998+",
    roofType: "open-air",
    lat: 27.9759793,
    lon: -82.5033545,
    axisDeg: null,
    azimuthStatus: "PARTIAL",
    crosswindEnabled: false,
    notes: "Partial; crosswind gated OFF",
  },
  {
    venueId: "TEN",
    teamAbbr: "TEN",
    stadiumName: "Nissan Stadium",
    aliases: [],
    seasonsActive: "1999+",
    roofType: "open-air",
    lat: 36.1665236,
    lon: -86.7713148,
    axisDeg: 160.8,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Multi-source verified [0, 180) axis",
  },
  {
    venueId: "WAS",
    teamAbbr: "WAS",
    stadiumName: "Northwest Stadium",
    aliases: ["FedExField", "Commanders Field"],
    seasonsActive: "1997+",
    roofType: "open-air",
    lat: 38.9076694,
    lon: -76.864533,
    axisDeg: 124.2,
    azimuthStatus: "VERIFIED",
    crosswindEnabled: true,
    notes: "Multi-source verified [0, 180) axis",
  },
] as const;

for (const venue of STADIUM_AZIMUTH_TABLE) {
  validateStadiumRecord(venue);
}

/**
 * Resolve canonical venue azimuth spec for a team & season (handles `BUF_1973` vs `BUF_2026`
 * and `HOU` `Reliant Stadium` / `NRG Stadium` alias).
 */
export function resolveStadiumAzimuthSpec(
  teamOrVenue: string,
  season = 2026,
): StadiumAzimuthSpec | null {
  const key = teamOrVenue.trim().toUpperCase();
  if (key === "BUF_1973" || key === "BUF_2026") {
    return STADIUM_AZIMUTH_TABLE.find((v) => v.venueId === key) ?? null;
  }
  const normalizedTeam =
    key === "WSH" ? "WAS" : key === "JAC" ? "JAX" : key === "LA" ? "LAR" : key;
  if (normalizedTeam === "BUF") {
    return STADIUM_AZIMUTH_TABLE.find((v) => v.venueId === (season <= 2025 ? "BUF_1973" : "BUF_2026")) ?? null;
  }
  return STADIUM_AZIMUTH_TABLE.find((v) => v.teamAbbr === normalizedTeam) ?? null;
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
 * Returns `crosswindMph = null` whenever `azimuthStatus !== "VERIFIED"` (unless dome/closed -> 0).
 */
export function decomposeCrosswind(input: CrosswindInput): CrosswindResult {
  const { windMph, windFromDeg, axisDeg, azimuthStatus, roofType = "open-air", roofOpen = false } = input;
  if (!Number.isFinite(windMph) || windMph < 0) {
    throw new Error(`decomposeCrosswind: windMph must be finite and >= 0, got ${windMph}`);
  }
  if (azimuthStatus === "DOME_INACTIVE" || roofType === "fixed-dome" || (roofType === "retractable" && !roofOpen)) {
    return {
      effectiveWindMph: 0,
      crosswindMph: 0,
      alongwindMph: 0,
      gatedReason: azimuthStatus === "DOME_INACTIVE" || roofType === "fixed-dome" ? "dome_inactive" : "roof_closed",
    };
  }
  if (azimuthStatus !== "VERIFIED" || axisDeg === null || !Number.isFinite(axisDeg)) {
    return {
      effectiveWindMph: windMph,
      crosswindMph: null,
      alongwindMph: null,
      gatedReason: `azimuth_${azimuthStatus.toLowerCase()}`,
    };
  }
  if (windFromDeg === null || !Number.isFinite(windFromDeg)) {
    return {
      effectiveWindMph: windMph,
      crosswindMph: null,
      alongwindMph: null,
      gatedReason: "missing_wind_direction",
    };
  }
  const rad = ((windFromDeg - normalizeAxisDeg(axisDeg)) * Math.PI) / 180;
  return {
    effectiveWindMph: windMph,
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
    -0.00464 * Math.max(0, windMph) -
    0.0734 * (isPrecip ? 1 : 0) -
    0.0443 * (isSnow ? 1 : 0) +
    0.00041 * (tempF - 70)
  );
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
  return -0.336 * (isSnow ? 1 : 0) + 0.0013 * w - 0.0007 * w * w - 0.019 * (isPrecip ? 1 : 0);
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
  return sigmoid(intercept - 0.1155 * distanceYd - 0.018 * effWind - 0.11 * effPrecip);
}
