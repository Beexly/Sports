import { describe, it, expect, vi, beforeEach } from "vitest";
import { render } from "@testing-library/react";

/**
 * P16-03 — split auth-dependent nav-right into a Suspense-bounded NavAuth
 * component so the static Nav() does NOT call auth() and 86+ marketing pages
 * (including /pricing) can be statically prerendered.
 *
 * This file tests ONLY the static Nav() shell. The real NavAuth module is
 * stubbed out (via vi.mock of @/components/ui/nav-auth) so jsdom's renderer
 * never hits the async server component through Suspense. The core assertion
 * is that auth() is NEVER called by Nav() itself.
 *
 * Field IA (2026-09): top-bar doors are Board, Players, Fantasy, GSN/The Beat.
 * Calibration (/calibration) lives under the Board mega-menu; Intelligence is
 * not a top-bar door (homepage still links /intelligence/engines).
 */
const mocks = vi.hoisted(() => ({
  auth: vi.fn<() => Promise<{ user?: { id?: string; name?: string | null; email?: string | null; image?: string | null } } | null>>(),
}));

vi.mock("@/lib/auth", () => ({
  auth: mocks.auth,
}));

vi.mock("@sports/prediction-engine", () => ({
  getReadinessGates: () => ({ canExposePublicPicks: false }),
}));

vi.mock("@/components/ui/mobile-nav", () => ({
  MobileNav: () => null,
}));

vi.mock("@/components/brand/brand-lockup", () => ({
  BrandLockup: () => <span data-testid="brand" />,
}));

vi.mock("@/components/ui/nav-menu", () => ({
  NavMenu: ({ label, href }: { label: string; href: string }) => (
    <a href={href} data-testid={`navmenu-${label.toLowerCase()}`}>
      {label}
    </a>
  ),
}));

// Stub the async NavAuth + NavAuthFallback so Nav() tests don't hit
// the async server component through Suspense in jsdom.
// NavAuth / NavAuthFallback are tested separately in nav-auth.test.tsx.
vi.mock("@/components/ui/nav-auth", () => ({
  NavAuth: () => <div data-testid="nav-auth-stub" />,
  NavAuthFallback: () => <div data-testid="nav-auth-fallback" />,
}));

vi.mock("@/components/ui/nav-auth-client", () => ({
  NavAuthClient: () => <div data-testid="nav-auth-client" />,
}));

import { Nav } from "@/components/ui/nav";

beforeEach(() => {
  mocks.auth.mockReset();
});

describe("P16-03 — Nav does not block on auth() in the static shell", () => {
  it("Nav() never calls auth() — the static shell must be statically prerenderable", () => {
    mocks.auth.mockResolvedValue(null);

    const { container } = render(<Nav />);

    // The core regression guard: Nav() itself must NOT call auth().
    // This is what lets /pricing and 86+ marketing pages stay static.
    expect(mocks.auth).not.toHaveBeenCalled();

    // The static nav links render from the static nav-left, not from auth.
    expect(container.querySelector('a[href="/ev"]')).not.toBeNull();
    expect(container.querySelector('a[href="/picks"]')).not.toBeNull();
    expect(container.querySelector('a[href="/weather"]')).not.toBeNull();
    expect(container.querySelector('a[href="/pricing"]')).not.toBeNull();
    expect(container.querySelector('a[href="/record"]')).not.toBeNull();
    expect(container.querySelector('a[href="/fantasy/dfs"]')).not.toBeNull();
    expect(container.querySelector('a[href="/board"]')).toBeNull();
    expect(container.querySelector('a[href="/players"]')).toBeNull();
    expect(container.querySelector('a[href="/the-beat"]')).toBeNull();
  });

  it("Nav() renders static commercial and pillar doors regardless of auth state", () => {
    mocks.auth.mockResolvedValue({
      user: { id: "u1", name: "Test", email: "t@e.com", image: null },
    });

    const { container } = render(<Nav />);

    // The static shell should render identically regardless of auth state.
    // Auth state lives in the stubbed NavAuthClient, which Nav() does NOT resolve.
    const hrefs = Array.from(container.querySelectorAll("a"))
      .map((a) => a.getAttribute("href"))
      .filter(Boolean);

    expect(hrefs).toContain("/ev");
    expect(hrefs).toContain("/picks");
    expect(hrefs).toContain("/weather");
    expect(hrefs).toContain("/pricing");
    expect(hrefs).toContain("/record");
    expect(hrefs).toContain("/fantasy/dfs");
    expect(hrefs).not.toContain("/board");
    expect(hrefs).not.toContain("/players");
    expect(hrefs).not.toContain("/the-beat");
    expect(hrefs).not.toContain("/intelligence/engines");

    // auth() was NOT called during static shell render.
    expect(mocks.auth).not.toHaveBeenCalled();
  });
});
