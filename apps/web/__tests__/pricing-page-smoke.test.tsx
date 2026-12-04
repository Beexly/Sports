import { beforeAll, describe, expect, it, vi } from "vitest";
import { render, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";

/**
 * Smoke test: /pricing - unified Whop Two-Door revenue page.
 *
 * Verifies Door 1 (continuous GSE Pro & Elite Membership unlocking +EV Scanner,
 * Sniper 5, and DraftKings DFS) and Door 2 (Stage-5 gated Single-Slate NFL Packs
 * synced with TWO_DOOR_PACK_OFFERS), along with key conversion routes (/ev,
 * /packages, /fantasy/dfs, /record).
 */
import { TWO_DOOR_PACK_OFFERS } from "@/lib/packages/two-door-offers";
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

vi.mock("@/components/motion/reveal", () => ({
  Reveal: ({ children }: { children: ReactNode }) => children,
  Stagger: ({ children }: { children: ReactNode[] }) => children,
}));
vi.mock("@/components/motion/shooting-stars", () => ({
  ShootingStars: (): null => null,
}));
vi.mock("@/components/motion/signal-rule", () => ({
  SignalRule: (): null => null,
}));

// Polyfill matchMedia for any motion component not explicitly mocked.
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

import PricingPage from "@/app/pricing/page";

describe("/pricing smoke", () => {
  it("renders without throwing", async () => {
    const { container } = render(await PricingPage());
    await waitFor(() => {
      expect(container).not.toBeEmptyDOMElement();
    });
  });

  it("renders unified Two-Door Pro & Single-Slate Whop checkout with /ev and /packages links", async () => {
    const { container, getByText, getAllByRole } = render(await PricingPage());
    await waitFor(() => {
      expect(getByText("GSE Pro & Elite Membership")).toBeInTheDocument();
    });
    const text = container.textContent ?? "";
    expect(text).toMatch(/Founding monthly rate/i);
    expect(text).toMatch(/\$39\/mo/);
    expect(text).toMatch(/\$39 Credit-Back Sunday Slate/i);
    expect(text).toMatch(/SHARP20/);
    expect(text).toMatch(/\$149 Rest-of-Season/i);
    expect(text).toMatch(/Free Whop War Room/i);
    expect(text).toMatch(/30-Day Closing-Line Audit Pledge/i);
    expect(text).toMatch(/Single-Slate NFL Packs/i);
    // One level-3 heading per for-sale Two-Door Single-Slate pack offer
    // (closed forSale: false offers are filtered from the render, 2026-12-04).
    const forSaleOffers = TWO_DOOR_PACK_OFFERS.filter((o) => o.forSale !== false);
    expect(getAllByRole("heading", { level: 3 })).toHaveLength(forSaleOffers.length);
    for (const offer of forSaleOffers) {
      expect(getByText(offer.title)).toBeInTheDocument();
    }
    const hrefs = Array.from(container.querySelectorAll("a")).map((a) => a.getAttribute("href"));
    expect(hrefs).toContain("/ev");
    expect(hrefs).toContain("/packages");
    expect(hrefs).toContain("/fantasy/dfs");
    expect(hrefs).toContain("/record");
  });
});
