import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import { render } from "@testing-library/react";
import type { ReactNode } from "react";
import { getEntitlements, type Entitlements } from "@sports/types";
import { authModuleMock } from "@/lib/testing/auth-mock";

/**
 * Server-side entitlement gate verification for `/fantasy/dfs` — executed
 * against the REAL page component and the REAL `getViewerEntitlements()`
 * resolver (`auth()` -> `getUserEntitlements()` fail-closed).
 */

const mocks = vi.hoisted(() => ({
  auth: vi.fn<() => Promise<{ user?: { id?: string } } | null>>(),
  getUserEntitlements: vi.fn<(userId: string) => Promise<Entitlements>>(),
  commandCenterPortfolioFlags: [] as boolean[],
}));

vi.mock("@/lib/auth", () => authModuleMock({ auth: mocks.auth }));
vi.mock("@/lib/entitlements", () => ({ getUserEntitlements: mocks.getUserEntitlements }));

vi.mock("@/components/fantasy/dfs-command-center", () => ({
  DfsCommandCenter: ({ canUseFullPortfolio }: { canUseFullPortfolio: boolean }): JSX.Element => {
    mocks.commandCenterPortfolioFlags.push(canUseFullPortfolio);
    return (
      <div
        data-testid="dfs-command-center-stub"
        data-full-portfolio={String(canUseFullPortfolio)}
      />
    );
  },
}));
vi.mock("@/components/ui/nav", () => ({ Nav: (): null => null }));
vi.mock("@/components/ui/footer", () => ({ Footer: (): null => null }));
vi.mock("@/components/motion/reveal", () => ({
  Reveal: ({ children }: { children: ReactNode }) => children,
  Stagger: ({ children }: { children: ReactNode[] }) => children,
}));
vi.mock("@/components/ui/atmosphere", () => ({ Atmosphere: (): null => null }));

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

import DfsSuitePage from "@/app/fantasy/dfs/page";

async function renderPage() {
  return render(await DfsSuitePage());
}

describe("/fantasy/dfs — server-side entitlement gate for portfolio optimizer", () => {
  beforeEach(() => {
    mocks.auth.mockReset().mockResolvedValue(null);
    mocks.getUserEntitlements.mockReset();
    mocks.commandCenterPortfolioFlags.length = 0;
  });

  it("ANONYMOUS: fails closed to canUseFullPortfolio=false and keeps public board & upsell intact", async () => {
    const { container, getByTestId } = await renderPage();
    expect(mocks.commandCenterPortfolioFlags).toEqual([false]);
    expect(getByTestId("dfs-writeup-dossier")).toBeInTheDocument();
    expect(container.querySelector('a[href*="/packages"], a[href*="/pricing"]')).not.toBeNull();
  });

  it("FREE (authenticated): fails closed to canUseFullPortfolio=false", async () => {
    mocks.auth.mockResolvedValue({ user: { id: "u-free" } });
    mocks.getUserEntitlements.mockResolvedValue(getEntitlements("FREE"));
    await renderPage();
    expect(mocks.commandCenterPortfolioFlags).toEqual([false]);
  });

  it("FAILS CLOSED: an entitlement-lookup error passes canUseFullPortfolio=false", async () => {
    mocks.auth.mockResolvedValue({ user: { id: "u-boom" } });
    mocks.getUserEntitlements.mockRejectedValue(new Error("db down"));
    await renderPage();
    expect(mocks.commandCenterPortfolioFlags).toEqual([false]);
  });

  it("FANTASY: unlocks canUseFullPortfolio=true", async () => {
    mocks.auth.mockResolvedValue({ user: { id: "u-fantasy" } });
    mocks.getUserEntitlements.mockResolvedValue(getEntitlements("FANTASY"));
    await renderPage();
    expect(mocks.commandCenterPortfolioFlags).toEqual([true]);
  });

  it("PRO: unlocks canUseFullPortfolio=true", async () => {
    mocks.auth.mockResolvedValue({ user: { id: "u-pro" } });
    mocks.getUserEntitlements.mockResolvedValue(getEntitlements("PRO"));
    await renderPage();
    expect(mocks.commandCenterPortfolioFlags).toEqual([true]);
  });

  it("ELITE: unlocks canUseFullPortfolio=true", async () => {
    mocks.auth.mockResolvedValue({ user: { id: "u-elite" } });
    mocks.getUserEntitlements.mockResolvedValue(getEntitlements("ELITE"));
    await renderPage();
    expect(mocks.commandCenterPortfolioFlags).toEqual([true]);
  });
});
