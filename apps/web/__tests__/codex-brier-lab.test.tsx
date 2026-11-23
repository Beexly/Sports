import { beforeAll, describe, expect, it, vi } from "vitest";
import { fireEvent, render, waitFor } from "@testing-library/react";

vi.mock("@/components/ui/nav", () => ({
  Nav: (): null => null,
}));
vi.mock("@/components/ui/footer", () => ({
  Footer: (): null => null,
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
import CodexEpisodeOnePage from "@/app/codex/01/page";
import CodexEpisodeTwoPage from "@/app/codex/02/page";
import CodexEpisodeThreePage from "@/app/codex/03/page";

describe("/codex/* Interactive Nova Math Codex Labs", () => {
  it("renders Brier score equation, coin-flip 0.2500 benchmark, and simulates 95 max-heat tout 0.3025", async () => {
    const { container, getByRole, getByText } = render(<CodexEpisodeOnePage />);
    await waitFor(() => {
      expect(getByText(/Interactive 3-Play Bluff Tax Lab/i)).toBeInTheDocument();
    });
    expect(container.textContent ?? "").toContain("0.2500");

    const simBtn = getByRole("button", { name: /Simulate 95 Max-Heat Tout/i });
    fireEvent.click(simBtn);

    await waitFor(() => {
      expect(container.textContent ?? "").toContain("0.3025");
      expect(container.textContent ?? "").toContain("Worse Than 0.2500 Coin Flip");
    });
  });

  it("renders /codex hub and interactive /codex/02 Sobol and /codex/03 Key-Number labs", async () => {
    const hub = render(<CodexHubPage />);
    expect(hub.container.textContent ?? "").toContain("Interactive Football Math Labs");
    expect(hub.container.textContent ?? "").toContain("Codex #01");
    expect(hub.container.textContent ?? "").toContain("Codex #02");
    expect(hub.container.textContent ?? "").toContain("Codex #03");

    const c2 = render(<CodexEpisodeTwoPage />);
    expect(c2.container.textContent ?? "").toContain("Owen-Scrambled Sobol RQMC");

    const c3 = render(<CodexEpisodeThreePage />);
    expect(c3.container.textContent ?? "").toContain("Smooth Gaussian vs NFL 3 & 7 Lattice Tilting");
  });
});
