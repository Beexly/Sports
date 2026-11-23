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
import CodexEpisodeFourPage from "@/app/codex/04/page";
import CodexEpisodeFivePage from "@/app/codex/05/page";
import CodexEpisodeSixPage from "@/app/codex/06/page";
import { evaluateCopulaBounds } from "@/components/codex/copula-codex-lab";
import { sha256Hex } from "@/components/codex/sha256-codex-lab";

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

  it("renders /codex hub with all 6 live episodes and zero COMING SOON badges", async () => {
    const hub = render(<CodexHubPage />);
    const text = hub.container.textContent ?? "";
    expect(text).toContain("Interactive Football Math Labs");
    for (const id of ["Codex #01", "Codex #02", "Codex #03", "Codex #04", "Codex #05", "Codex #06"]) {
      expect(text).toContain(id);
    }
    expect(text).not.toContain("COMING SOON");

    const c2 = render(<CodexEpisodeTwoPage />);
    expect(c2.container.textContent ?? "").toContain("Owen-Scrambled Sobol RQMC");

    const c3 = render(<CodexEpisodeThreePage />);
    expect(c3.container.textContent ?? "").toContain("Smooth Gaussian vs NFL 3 & 7 Lattice Tilting");
  });

  it("renders /codex/04 Rule 4 Kneeldown lab and transitions between absorption and diffusion", () => {
    const c4 = render(<CodexEpisodeFourPage />);
    expect(c4.container.textContent ?? "").toContain("TERMINAL KNEELDOWN ABSORPTION");
    expect(c4.container.textContent ?? "").toContain("1.0000");

    const secSlider = c4.getByLabelText(/Clock Remaining/i);
    fireEvent.change(secSlider, { target: { value: "120" } });
    expect(c4.container.textContent ?? "").toContain("OPEN DIFFUSION WINDOW");
  });

  it("renders /codex/05 Copula lab where positive correlation lifts joint probability above p1*p2", () => {
    const c5 = render(<CodexEpisodeFivePage />);
    expect(c5.container.textContent ?? "").toContain("Parlay Correlation & Joint Probability Bounds");
    const res = evaluateCopulaBounds(0.55, 0.54, 0.48);
    expect(res.pInd).toBeCloseTo(0.297, 4);
    expect(res.pCopula).toBeGreaterThan(res.pInd);
    expect(res.pCopula).toBeLessThanOrEqual(res.fhHigh);
    expect(res.pCopula).toBeGreaterThanOrEqual(res.fhLow);
  });

  it("verifies FIPS 180-4 SHA-256 vector and /codex/06 tamper avalanche detection", () => {
    expect(sha256Hex("abc")).toBe("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");

    const c6 = render(<CodexEpisodeSixPage />);
    expect(c6.container.textContent ?? "").toContain("SEAL INTACT");

    const tamperBtn = c6.getByRole("button", { name: /Tamper \+0\.01 Probability/i });
    fireEvent.click(tamperBtn);
    const afterText = c6.container.textContent ?? "";
    expect(afterText).toContain("TAMPER DETECTED");
    const hexMatch = afterText.match(/(\d+)\/64/);
    expect(hexMatch).not.toBeNull();
    expect(Number(hexMatch?.[1] ?? 0)).toBeGreaterThan(40);
  });
});
