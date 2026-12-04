import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import {
  AFFILIATE_PARTNERS,
  buildAffiliateRedirectUrl,
  getActiveAffiliatePartners,
  getAffiliatePartner,
  resolveEligiblePartnersForRegion,
} from "@/config/affiliates";
import { isSuspiciousUrl } from "@/lib/promotions/guards";

const EXPECTED_SLUGS = [
  "prizepicks",
  "underdog",
  "drafters",
  "betr",
  "boom",
  "fliff",
  "thrillzz",
  "novig",
  "bovada",
  "betonline",
  "betus",
  "mybookie",
  "thunderpick",
  "draftkings",
  "fanduel",
  "betmgm",
  "caesars",
] as const;

describe("canonical dark-launched affiliates config", () => {
  it("contains all 17 expected operators and ships 0 enabled by default", () => {
    const slugs = AFFILIATE_PARTNERS.map((p) => p.slug);
    for (const expected of EXPECTED_SLUGS) {
      expect(slugs).toContain(expected);
    }
    expect(AFFILIATE_PARTNERS).toHaveLength(EXPECTED_SLUGS.length);
    expect(getActiveAffiliatePartners()).toHaveLength(0);
    for (const partner of AFFILIATE_PARTNERS) {
      expect(partner.enabled).toBe(false);
      expect(partner.partnerCode).toBe("GALAXY");
      expect(buildAffiliateRedirectUrl(partner)).toBeNull();
    }
    expect(resolveEligiblePartnersForRegion("US", "TX")).toHaveLength(0);
    expect(resolveEligiblePartnersForRegion("US", "NJ")).toHaveLength(0);
  });

  it("supports single-flag activation and safe redirect URL construction", () => {
    const customPartners = AFFILIATE_PARTNERS.map((p) =>
      p.slug === "prizepicks"
        ? { ...p, enabled: true, partnerCode: "GSE100" }
        : p
    );

    const active = getActiveAffiliatePartners(customPartners);
    expect(active).toHaveLength(1);
    expect(active[0]?.slug).toBe("prizepicks");

    const pp = getAffiliatePartner("PRIZEPICKS", customPartners)!;
    const redirectUrl = buildAffiliateRedirectUrl(pp, {
      subid: "ev_board",
      utm_source: "gse",
    });
    expect(redirectUrl).not.toBeNull();
    const parsed = new URL(redirectUrl!);
    expect(parsed.searchParams.get("promo")).toBe("GSE100");
    expect(parsed.searchParams.get("subid")).toBe("ev_board");
    expect(parsed.searchParams.get("utm_source")).toBe("gse");
  });

  it("filters accurately by US state (TX vs NJ) and fails closed on unknown geo", () => {
    const customPartners = AFFILIATE_PARTNERS.map((p) =>
      p.slug === "prizepicks" ||
      p.slug === "draftkings" ||
      p.slug === "drafters"
        ? { ...p, enabled: true }
        : p
    );

    const txEligible = resolveEligiblePartnersForRegion(
      "US",
      "tx",
      customPartners
    ).map((p) => p.slug);
    expect(txEligible).toContain("prizepicks");
    expect(txEligible).toContain("drafters");
    expect(txEligible).not.toContain("draftkings");

    const njEligible = resolveEligiblePartnersForRegion(
      "US",
      "NJ",
      customPartners
    ).map((p) => p.slug);
    expect(njEligible).toContain("draftkings");
    expect(njEligible).toContain("drafters");
    expect(njEligible).not.toContain("prizepicks");

    const waEligible = resolveEligiblePartnersForRegion(
      "US",
      "WA",
      customPartners
    );
    expect(waEligible).toHaveLength(0);

    expect(
      resolveEligiblePartnersForRegion("CA", "ON", customPartners)
    ).toHaveLength(0);
    expect(
      resolveEligiblePartnersForRegion("US", null, customPartners)
    ).toHaveLength(0);
  });

  it("carries compliant age, terms URL, disclosure, and responsible gaming metadata on every entry", () => {
    for (const partner of AFFILIATE_PARTNERS) {
      expect(partner.minimumAge).toBeGreaterThanOrEqual(21);
      expect(partner.termsUrl.startsWith("https://")).toBe(true);
      expect(isSuspiciousUrl(partner.termsUrl)).toBe(false);
      expect(partner.disclosureText.toLowerCase()).toContain("paid partner");
      expect(partner.disclosureText).toContain("FTC 16 CFR Part 255");
      expect(partner.responsibleGamingText).toContain("21+");
      expect(partner.responsibleGamingText).toContain("1-800-GAMBLER");
      expect(partner.bonusHeadline).not.toMatch(/\b(lock|guaranteed|risk[- ]free)\b/i);
    }
  });

  it("maintains strict non-coupling guarantees (zero imports from packages/* or workers/*)", () => {
    const src = readFileSync(
      resolve(__dirname, "..", "config", "affiliates.ts"),
      "utf8"
    );
    const specifierRe = /\b(?:from\s+|require\(\s*|import\(\s*)['"]([^'"]+)['"]/g;
    const specifiers: string[] = [];
    let match: RegExpExecArray | null;
    while ((match = specifierRe.exec(src)) !== null) {
      specifiers.push(match[1]);
    }
    expect(specifiers).toEqual([]);
  });
});
