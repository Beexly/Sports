import { beforeAll, describe, expect, it, vi } from "vitest";
import { render } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

vi.mock("@/components/ui/nav", () => ({
  Nav: (): null => null,
}));
vi.mock("@/components/ui/footer", () => ({
  Footer: (): null => null,
}));
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  useSearchParams: () => ({ get: () => null }),
}));

beforeAll(() => {
  Object.defineProperty(window, "matchMedia", {
    writable: true,
    value: vi.fn().mockImplementation((query: string) => ({
      matches: false,
      media: query,
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    })),
  });
});

import CodexHubPage from "@/app/codex/page";
import PackagesPage from "@/app/packages/page";
import PricingPage from "@/app/pricing/page";
import { TonightPrimetimeFastDoors } from "@/components/conversion/TonightPrimetimeFastDoors";
import { CREDIT_BACK_TERMS } from "@/lib/packages/two-door-offers";

const repoRoot = resolve(__dirname, "..", "..", "..");

function readAppFile(relPath: string): string {
  return readFileSync(resolve(repoRoot, "apps/web", relPath), "utf8");
}

describe("Plain-English /codex & 7-day same-tier Credit-Back rule", () => {
  it("renders /codex with the plain-English starter box, all 6 cards, and zero math jargon", () => {
    const { container } = render(<CodexHubPage />);
    const text = container.textContent ?? "";

    expect(text).toContain("What you are looking at");
    expect(text).toContain("How to try one");
    expect(text).toContain("Want to skip straight to picks?");
    for (const id of ["Codex #01", "Codex #02", "Codex #03", "Codex #04", "Codex #05", "Codex #06"]) {
      expect(text).toContain(id);
    }
    expect(text).not.toContain("Quadratic Scoring");
    expect(text).not.toContain("Minimum-KL");
    expect(text).not.toContain("Frechet-Hoeffding Dependent Legs");
    expect(text).not.toContain("Terminal Timeout Absorption Time");
  });

  it("pins 7-day same-tier replacement terms and excludes $149 Rest-of-Season credit", () => {
    expect(CREDIT_BACK_TERMS.replacementWindowDays).toBe(7);
    expect(CREDIT_BACK_TERMS.sameTierReplacementOnly).toBe(true);
    expect(CREDIT_BACK_TERMS.appliesToSeasonPass).toBe(false);
  });

  it("enforces 7-day same-tier use-it-or-lose-it copy on /packages, /pricing, and fast doors", async () => {
    const pkgDom = render(await PackagesPage({}));
    const pkgText = pkgDom.container.textContent ?? "";
    expect(pkgText.toLowerCase()).toContain("7 days");
    expect(pkgText.toLowerCase()).toContain("use it or lose it");
    expect(pkgText.toLowerCase()).toContain("does not apply toward");
    expect(pkgText).not.toContain("Full $39 Upgrade Credit");
    expect(pkgText).not.toContain("upgrade path to $149");
    expect(pkgText).not.toContain("applies toward $149");
    expect(pkgText.toLowerCase()).not.toContain("guaranteed");
    expect(pkgText.toLowerCase()).not.toContain("risk-free");

    const pricingDom = render(await PricingPage());
    const pricingText = pricingDom.container.textContent ?? "";
    expect(pricingText.toLowerCase()).toContain("7 days");
    expect(pricingText.toLowerCase()).toContain("use it or lose it");
    expect(pricingText.toLowerCase()).toContain("does not apply toward");
    expect(pricingText).not.toContain("Black Friday DEN @ PIT");
    expect(pricingText).not.toContain("Full $39 Upgrade Credit");
    expect(pricingText).not.toContain("upgrade path to $149");
    expect(pricingText).not.toContain("applies toward $149");
    expect(pricingText.toLowerCase()).not.toContain("guaranteed");
    expect(pricingText.toLowerCase()).not.toContain("risk-free");

    const fastDom = render(<TonightPrimetimeFastDoors surface="home" />);
    const fastText = fastDom.container.textContent ?? "";
    expect(fastText.toLowerCase()).toContain("7 days");
    expect(fastText.toLowerCase()).toContain("use it or lose it");
    expect(fastText).not.toContain("Full Upgrade Credit");
    expect(fastText).not.toContain("full credit applies toward");
  });

  it("removes stale Black Friday CTA and $149 upgrade claims from source files", () => {
    const targets = [
      "app/packages/page.tsx",
      "app/pricing/page.tsx",
      "app/packages/_components/two-door-checkout.tsx",
      "components/conversion/TonightPrimetimeFastDoors.tsx",
      "components/tools/calculator-upgrade-cta.tsx",
    ];
    for (const rel of targets) {
      const src = readAppFile(rel);
      expect(src, `${rel} stale Black Friday CTA`).not.toContain("Black Friday DEN @ PIT");
      expect(src, `${rel} stale Full $39 Upgrade Credit`).not.toContain("Full $39 Upgrade Credit");
      expect(src, `${rel} stale upgrade path to $149`).not.toContain("upgrade path to $149");
      expect(src, `${rel} banned guaranteed`).not.toMatch(/\bguaranteed\b/i);
      expect(src, `${rel} banned risk-free`).not.toMatch(/\brisk[- ]free\b/i);
    }
  });
});
