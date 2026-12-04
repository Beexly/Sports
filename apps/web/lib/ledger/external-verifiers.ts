/**
 * Registry of third-party verified leaderboard and pick-monitoring profiles.
 *
 * Enforces two separate public lanes:
 * - Sealed pre-kickoff model boards and independent monitors hide pending picks
 *   until kickoff, protecting paid member angles.
 * - Open social trackers (Betstamp, Action Network) stay strictly restricted to
 *   explicitly flagged free showcase plays only.
 *
 * Fail-closed Honest-0 guarantee: unconfigured or non-allowlisted URLs stay
 * inactive so the public UI never displays fake verification badges.
 */

export type VerifierLane =
  | "sealed_model_board"
  | "sealed_monitor"
  | "free_showcase_only";

export interface ExternalVerifierCatalogEntry {
  readonly id: string;
  readonly name: string;
  readonly lane: VerifierLane;
  readonly scopeLabel: string;
  readonly hidesPicksUntilKickoff: boolean;
  readonly utmSource: string;
  readonly envVar: string;
  readonly allowedHosts: readonly string[];
}

export interface ExternalVerifierConfig extends ExternalVerifierCatalogEntry {
  readonly profileUrl: string | null;
  readonly status: "active" | "pending_registration";
}

export const EXTERNAL_VERIFIER_CATALOG: readonly ExternalVerifierCatalogEntry[] = [
  {
    id: "prediction-tracker",
    name: "The Prediction Tracker",
    lane: "sealed_model_board",
    scopeLabel: "Weekly computer model ratings & ATS leans",
    hidesPicksUntilKickoff: true,
    utmSource: "prediction_tracker",
    envVar: "NEXT_PUBLIC_VERIFIER_PREDICTION_TRACKER_URL",
    allowedHosts: ["thepredictiontracker.com", "www.thepredictiontracker.com"],
  },
  {
    id: "nfl-pickwatch",
    name: "NFL Pickwatch",
    lane: "sealed_model_board",
    scopeLabel: "Expert & model Straight-Up / ATS leaderboard",
    hidesPicksUntilKickoff: true,
    utmSource: "nfl_pickwatch",
    envVar: "NEXT_PUBLIC_VERIFIER_PICKWATCH_URL",
    allowedHosts: ["nflpickwatch.com", "www.nflpickwatch.com"],
  },
  {
    id: "cappers-monitor",
    name: "Cappers Monitor",
    lane: "sealed_monitor",
    scopeLabel: "Independent pre-kickoff pick audit",
    hidesPicksUntilKickoff: true,
    utmSource: "cappers_monitor",
    envVar: "NEXT_PUBLIC_VERIFIER_CAPPERS_MONITOR_URL",
    allowedHosts: ["cappersmonitor.com", "www.cappersmonitor.com"],
  },
  {
    id: "covers-king",
    name: "Covers King of Covers",
    lane: "sealed_monitor",
    scopeLabel: "Pre-kickoff contest consensus leaderboard",
    hidesPicksUntilKickoff: true,
    utmSource: "covers_king",
    envVar: "NEXT_PUBLIC_VERIFIER_COVERS_URL",
    allowedHosts: ["covers.com", "www.covers.com"],
  },
  {
    id: "betstamp",
    name: "Betstamp",
    lane: "free_showcase_only",
    scopeLabel: "Public free showcase plays & CLV proof only",
    hidesPicksUntilKickoff: false,
    utmSource: "betstamp",
    envVar: "NEXT_PUBLIC_VERIFIER_BETSTAMP_URL",
    allowedHosts: ["betstamp.com", "www.betstamp.com", "app.betstamp.com"],
  },
  {
    id: "action-network",
    name: "Action Network",
    lane: "free_showcase_only",
    scopeLabel: "Public free showcase plays only",
    hidesPicksUntilKickoff: false,
    utmSource: "action_network",
    envVar: "NEXT_PUBLIC_VERIFIER_ACTION_NETWORK_URL",
    allowedHosts: ["actionnetwork.com", "www.actionnetwork.com", "myaction.app"],
  },
] as const;

export function sanitizeExternalVerifierUrl(
  rawUrl: string | undefined | null,
  allowedHosts: readonly string[],
): string | null {
  if (!rawUrl || typeof rawUrl !== "string") {
    return null;
  }
  const trimmed = rawUrl.trim();
  if (!trimmed) {
    return null;
  }
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol !== "https:") {
      return null;
    }
    if (parsed.username || parsed.password) {
      return null;
    }
    const host = parsed.hostname.toLowerCase();
    const normalizedAllowed = allowedHosts.map((h) => h.toLowerCase());
    if (!normalizedAllowed.includes(host)) {
      return null;
    }
    return parsed.toString();
  } catch {
    return null;
  }
}

export function buildLeaderboardFunnelUrl(
  utmSource: string,
  basePath = "/record",
): string {
  const cleanSource = encodeURIComponent(utmSource.trim().toLowerCase());
  const normalizedPath = "/" + basePath.replace(/^\/+/, "");
  return `https://www.galaxysportsedge.com${normalizedPath}?utm_source=${cleanSource}&utm_medium=leaderboard&utm_campaign=verified_record`;
}

export function getExternalVerifiers(
  env: Record<string, string | undefined> = process.env,
): ExternalVerifierConfig[] {
  return EXTERNAL_VERIFIER_CATALOG.map((entry) => {
    const cleanUrl = sanitizeExternalVerifierUrl(
      env[entry.envVar],
      entry.allowedHosts,
    );
    return {
      ...entry,
      profileUrl: cleanUrl,
      status: cleanUrl ? "active" : "pending_registration",
    };
  });
}

export function getActiveExternalVerifiers(
  env: Record<string, string | undefined> = process.env,
): ExternalVerifierConfig[] {
  return getExternalVerifiers(env).filter(
    (entry) => entry.status === "active" && entry.profileUrl !== null,
  );
}
