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

import CodexEpisodeOnePage from "@/app/codex/01/page";

describe("/codex/01 Nova Brier Bluff Tax Lab", () => {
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
});
