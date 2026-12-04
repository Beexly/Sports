import {
  AFFILIATE_PARTNERS,
  getAffiliatePartner,
  type AffiliatePartnerEntry,
} from "@/config/affiliates";

/**
 * Operator Registry - Promo Desk 2.0 runtime gate.
 *
 * Operators must be explicitly approved here OR enabled in
 * `apps/web/config/affiliates.ts` before a promo can publish.
 * Demo rows may appear in cockpit QA surfaces, but never on public promo
 * surfaces.
 */

export type OperatorClass =
  | "APPROVED_PARTNER"
  | "KNOWN_NOT_PARTNERED"
  | "DEMO"
  | "BLOCKED";

export type OperatorJurisdiction = "US" | "INTL";

export interface OperatorRegistryEntry {
  readonly key: string;
  readonly displayName: string;
  readonly homepage?: string;
  readonly operatorClass: OperatorClass;
  readonly licensedStates: readonly string[];
  readonly responsibleGamingHotline?: string;
  readonly jurisdiction: OperatorJurisdiction;
  readonly isReal: boolean;
  readonly blockedReason?: string;
  readonly registeredAt: string;
  readonly reviewedAt: string;
  readonly reviewer: string;
}

export const OPERATOR_REGISTRY: readonly OperatorRegistryEntry[] = [
  // ── Real operators (affiliate candidates) ─────────────────────────────────
  // These are REAL sportsbooks, recognized by the registry but NOT yet
  // publishing partners. Affiliate revenue is subscription-additive: when an
  // affiliate agreement is signed, flip that operator's `operatorClass` to
  // "APPROVED_PARTNER" and populate `licensedStates` from the SIGNED agreement
  // + the operator's current state licensing — then a compliant Promotion row
  // for that `key` will pass the publish gate. Homepages + the 1-800-GAMBLER
  // hotline are public facts; `licensedStates` is intentionally left empty so
  // nothing is fabricated before the owner verifies it.
  {
    key: "draftkings",
    displayName: "DraftKings Sportsbook",
    homepage: "https://sportsbook.draftkings.com",
    operatorClass: "KNOWN_NOT_PARTNERED",
    licensedStates: [],
    responsibleGamingHotline: "1-800-GAMBLER",
    jurisdiction: "US",
    isReal: true,
    registeredAt: "2026-06-21",
    reviewedAt: "2026-06-21",
    reviewer: "garrett",
  },
  {
    key: "fanduel",
    displayName: "FanDuel Sportsbook",
    homepage: "https://sportsbook.fanduel.com",
    operatorClass: "KNOWN_NOT_PARTNERED",
    licensedStates: [],
    responsibleGamingHotline: "1-800-GAMBLER",
    jurisdiction: "US",
    isReal: true,
    registeredAt: "2026-06-21",
    reviewedAt: "2026-06-21",
    reviewer: "garrett",
  },
  {
    key: "betmgm",
    displayName: "BetMGM",
    homepage: "https://sports.betmgm.com",
    operatorClass: "KNOWN_NOT_PARTNERED",
    licensedStates: [],
    responsibleGamingHotline: "1-800-GAMBLER",
    jurisdiction: "US",
    isReal: true,
    registeredAt: "2026-06-21",
    reviewedAt: "2026-06-21",
    reviewer: "garrett",
  },
  {
    key: "caesars",
    displayName: "Caesars Sportsbook",
    homepage: "https://www.caesars.com/sportsbook-and-casino",
    operatorClass: "KNOWN_NOT_PARTNERED",
    licensedStates: [],
    responsibleGamingHotline: "1-800-GAMBLER",
    jurisdiction: "US",
    isReal: true,
    registeredAt: "2026-06-21",
    reviewedAt: "2026-06-21",
    reviewer: "garrett",
  },
  {
    key: "betrivers",
    displayName: "BetRivers Sportsbook",
    homepage: "https://www.betrivers.com",
    operatorClass: "KNOWN_NOT_PARTNERED",
    licensedStates: [],
    responsibleGamingHotline: "1-800-GAMBLER",
    jurisdiction: "US",
    isReal: true,
    registeredAt: "2026-06-21",
    reviewedAt: "2026-06-21",
    reviewer: "garrett",
  },
  {
    key: "fanatics",
    displayName: "Fanatics Sportsbook",
    homepage: "https://sportsbook.fanatics.com",
    operatorClass: "KNOWN_NOT_PARTNERED",
    licensedStates: [],
    responsibleGamingHotline: "1-800-GAMBLER",
    jurisdiction: "US",
    isReal: true,
    registeredAt: "2026-06-21",
    reviewedAt: "2026-06-21",
    reviewer: "garrett",
  },
  {
    key: "espnbet",
    displayName: "ESPN BET",
    homepage: "https://espnbet.com",
    operatorClass: "KNOWN_NOT_PARTNERED",
    licensedStates: [],
    responsibleGamingHotline: "1-800-GAMBLER",
    jurisdiction: "US",
    isReal: true,
    registeredAt: "2026-06-21",
    reviewedAt: "2026-06-21",
    reviewer: "garrett",
  },

  // ── Demo operators (cockpit QA only — never publishable) ──────────────────
  {
    key: "stellar",
    displayName: "Stellar Sportsbook (demo)",
    operatorClass: "DEMO",
    licensedStates: [],
    jurisdiction: "US",
    isReal: false,
    registeredAt: "2026-05-22",
    reviewedAt: "2026-05-22",
    reviewer: "garrett",
  },
  {
    key: "comet",
    displayName: "Comet Books (demo)",
    operatorClass: "DEMO",
    licensedStates: [],
    jurisdiction: "US",
    isReal: false,
    registeredAt: "2026-05-22",
    reviewedAt: "2026-05-22",
    reviewer: "garrett",
  },
  {
    key: "nebula",
    displayName: "Nebula Wagering (demo)",
    operatorClass: "DEMO",
    licensedStates: [],
    jurisdiction: "US",
    isReal: false,
    registeredAt: "2026-05-22",
    reviewedAt: "2026-05-22",
    reviewer: "garrett",
  },
  {
    key: "orbit",
    displayName: "Orbit Sportsbook (demo)",
    operatorClass: "DEMO",
    licensedStates: [],
    jurisdiction: "US",
    isReal: false,
    registeredAt: "2026-05-22",
    reviewedAt: "2026-05-22",
    reviewer: "garrett",
  },
];

const BY_KEY: ReadonlyMap<string, OperatorRegistryEntry> = new Map(
  OPERATOR_REGISTRY.map((entry) => [entry.key, entry])
);

export class OperatorRegistryError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "OperatorRegistryError";
  }
}

/** Looks up a sportsbook operator by normalized registry key. */
export function getOperator(key: string): OperatorRegistryEntry | undefined {
  if (!key) return undefined;
  return BY_KEY.get(key.toLowerCase());
}

export interface OperatorPublishOptions {
  readonly affiliatePartners?: readonly AffiliatePartnerEntry[];
}

/**
 * Throws unless the operator is explicitly approved in the registry or enabled
 * in `apps/web/config/affiliates.ts` (never allowing DEMO or BLOCKED rows).
 */
export function assertPromoPublishAllowed(
  operatorKey: string,
  options: OperatorPublishOptions = {}
): void {
  const entry = getOperator(operatorKey);
  if (entry?.operatorClass === "BLOCKED") {
    throw new OperatorRegistryError(
      `Operator '${operatorKey}' is blocked: ${
        entry.blockedReason ?? "no reason recorded"
      }.`
    );
  }
  if (entry?.operatorClass === "DEMO") {
    throw new OperatorRegistryError(
      `Operator '${operatorKey}' has class 'DEMO'; only APPROVED_PARTNER can publish promos.`
    );
  }
  if (entry?.operatorClass === "APPROVED_PARTNER") {
    return;
  }

  const partners = options.affiliatePartners ?? AFFILIATE_PARTNERS;
  const affiliate = getAffiliatePartner(operatorKey, partners);
  if (affiliate?.enabled === true) {
    return;
  }

  if (entry) {
    throw new OperatorRegistryError(
      `Operator '${operatorKey}' has class '${entry.operatorClass}'; only APPROVED_PARTNER can publish promos.`
    );
  }
  if (affiliate) {
    throw new OperatorRegistryError(
      `Operator '${operatorKey}' is dark-launched (enabled=false) in affiliate config; cannot publish.`
    );
  }

  throw new OperatorRegistryError(
    `Operator '${operatorKey}' is not in the registry; cannot publish.`
  );
}

/** Returns true when an operator is approved in the registry or enabled in affiliates config. */
export function isPublishingPartner(
  operatorKey: string,
  options: OperatorPublishOptions = {}
): boolean {
  const entry = getOperator(operatorKey);
  if (entry?.operatorClass === "BLOCKED" || entry?.operatorClass === "DEMO") {
    return false;
  }
  if (entry?.operatorClass === "APPROVED_PARTNER") {
    return true;
  }
  const partners = options.affiliatePartners ?? AFFILIATE_PARTNERS;
  return getAffiliatePartner(operatorKey, partners)?.enabled === true;
}

/** Lists all operators visible inside the internal cockpit registry. */
export function listCockpitOperators(): readonly OperatorRegistryEntry[] {
  return OPERATOR_REGISTRY;
}

/** Lists operators eligible for public promotion surfaces. */
export function listPublicOperators(
  options: OperatorPublishOptions = {}
): readonly OperatorRegistryEntry[] {
  const partners = options.affiliatePartners ?? AFFILIATE_PARTNERS;
  return OPERATOR_REGISTRY.filter(
    (entry) =>
      entry.operatorClass === "APPROVED_PARTNER" ||
      (entry.operatorClass !== "BLOCKED" &&
        entry.operatorClass !== "DEMO" &&
        getAffiliatePartner(entry.key, partners)?.enabled === true)
  );
}

/** Checks whether an operator has an explicit US state license entry. */
export function isOperatorLicensedInState(
  operatorKey: string,
  stateCode: string
): boolean {
  const entry = getOperator(operatorKey);
  if (!entry || entry.jurisdiction !== "US") return false;
  if (entry.licensedStates.length === 0) return false;
  return entry.licensedStates.includes(stateCode.toUpperCase());
}

export interface OperatorRegistrySummary {
  readonly total: number;
  readonly byClass: Record<OperatorClass, number>;
  readonly publishablePartners: number;
}

/** Produces a count snapshot for cockpit health and compliance review. */
export function summarizeRegistry(
  options: OperatorPublishOptions = {}
): OperatorRegistrySummary {
  const byClass: Record<OperatorClass, number> = {
    APPROVED_PARTNER: 0,
    KNOWN_NOT_PARTNERED: 0,
    DEMO: 0,
    BLOCKED: 0,
  };
  const approvedKeys = new Set<string>();
  for (const entry of OPERATOR_REGISTRY) {
    byClass[entry.operatorClass] += 1;
    if (entry.operatorClass === "APPROVED_PARTNER") {
      approvedKeys.add(entry.key);
    }
  }
  const partners = options.affiliatePartners ?? AFFILIATE_PARTNERS;
  let enabledConfigOnly = 0;
  for (const partner of partners) {
    if (!partner.enabled) continue;
    const entry = getOperator(partner.slug);
    if (entry?.operatorClass === "BLOCKED" || entry?.operatorClass === "DEMO") {
      continue;
    }
    if (!approvedKeys.has(partner.slug)) {
      enabledConfigOnly += 1;
    }
  }
  return {
    total: OPERATOR_REGISTRY.length,
    byClass,
    publishablePartners: byClass.APPROVED_PARTNER + enabledConfigOnly,
  };
}
