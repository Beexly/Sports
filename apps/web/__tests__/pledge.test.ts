import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import {
  AFFILIATE_FREE_PLEDGE,
  PLEDGE_STATEMENT,
  PLEDGE_VIOLATION,
  PLEDGE_WHY,
} from "@/lib/pledge/affiliate-free";
import { BANNED_ANALYST_PHRASES } from "@/lib/voice/analyst-standard";

const TRUST_GATE_BANNED_PHRASES = [
  "guaranteed",
  "sure thing",
  "risk-free",
  "risk free",
  "easy money",
  "free money",
  "can't lose",
  "beat the book",
  "lock of the day",
];

function readWeb(rel: string): string {
  return readFileSync(resolve(__dirname, "..", rel), "utf8");
}

describe("retired affiliate-free pledge -> disclosed partner policy contract", () => {
  it("pins the machine-readable retired posture payload", () => {
    expect(AFFILIATE_FREE_PLEDGE).toEqual({
      pledged: false,
      status: "RETIRED_2026_12_04",
      category: "sportsbook_dfs_affiliate",
      since: "2026-08-20",
      retiredAt: "2026-12-04",
      policyTitle: "Editorial Independence & Disclosed Partner Policy",
      enforcement: "guardrail affiliate-structural-separation runs on every commit",
    });
  });

  it("pins the updated policy statements without legacy blanket promises", () => {
    expect(PLEDGE_STATEMENT).toContain("retired the blank sportsbook and DFS affiliate-free pledge on 2026-12-04");
    expect(PLEDGE_STATEMENT.toLowerCase()).not.toContain("never will");
    expect(PLEDGE_WHY).toMatch(/subscription-first/i);
    expect(PLEDGE_WHY).toContain("FTC 16 CFR Part 255");
    expect(PLEDGE_VIOLATION).toBe(
      "any structural-separation or disclosure violation will be published on this page within 24 hours"
    );
  });
});

describe("/pledge page", () => {
  const page = readWeb("app/pledge/page.tsx");

  it("renders the policy statement, independence rationale, and violation clause", () => {
    expect(page).toContain("PLEDGE_STATEMENT");
    expect(page).toContain("PLEDGE_WHY");
    expect(page).toContain("PLEDGE_VIOLATION");
    expect(page).toContain('canonical: "/pledge"');
    expect(page).toContain("FTC 16 CFR Part 255");
    expect(page.toLowerCase()).not.toContain("never will");
    expect(page).not.toMatch(/[\u2013\u2014]/);
  });

  it("contains no banned words", () => {
    const lower = page.toLowerCase();
    for (const banned of [...BANNED_ANALYST_PHRASES, ...TRUST_GATE_BANNED_PHRASES]) {
      expect(lower, `banned phrase "${banned}"`).not.toContain(banned.toLowerCase());
    }
  });
});

describe("/api/pledge/affiliate-free", () => {
  it("returns the machine-readable policy posture object", async () => {
    const { GET } = await import("@/app/api/pledge/affiliate-free/route");
    const res = await GET();
    expect(res.status).toBe(200);
    expect(await res.json()).toEqual(AFFILIATE_FREE_PLEDGE);
  });

  it("does not modify the structural-separation guard", () => {
    const guard = readWeb("../../scripts/guardrails/affiliate-structural-separation.mjs");
    const route = readWeb("app/api/pledge/affiliate-free/route.ts");
    expect(route).toContain("AFFILIATE_FREE_PLEDGE");
    expect(route).not.toContain("affiliate-structural-separation.mjs");
    expect(guard).toContain("Affiliate structural-separation guardrail");
  });
});

describe("policy page is linked", () => {
  it("is in the sitemap and footer", () => {
    expect(readWeb("app/sitemap.ts")).toContain('path: "/pledge"');
    expect(readWeb("components/ui/footer.tsx")).toContain('href: "/pledge"');
  });
});
