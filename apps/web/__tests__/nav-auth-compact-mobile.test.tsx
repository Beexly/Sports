/**
 * @vitest-environment jsdom
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { NavAuthClient } from "@/components/ui/nav-auth-client";

describe("NavAuthClient compact homepage header", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders MobileNav toggle even when signed out in compact mode", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({ authenticated: false, isFounder: false, role: "ANON", tier: "FREE", user: null }),
      }),
    );

    const { container } = render(<NavAuthClient compact />);

    const trigger = screen.getByRole("button", { name: "Open menu" });
    expect(trigger).toBeTruthy();

    fireEvent.click(trigger);
    await waitFor(() => {
      const panel = container.querySelector("#mobile-nav-panel");
      expect(panel).not.toBeNull();
      expect(panel?.querySelector('a[href="/weather"]')).not.toBeNull();
      expect(panel?.querySelector('a[href="/picks"]')).not.toBeNull();
      expect(panel?.querySelector('a[href="/fantasy/dfs"]')).not.toBeNull();
    });
  });

  it("renders both Founder Cockpit link and MobileNav toggle for signed-in founder in compact mode", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          authenticated: true,
          isFounder: true,
          role: "ADMIN",
          tier: "ELITE",
          user: { name: "Garrett", email: "baxley.garrett@gmail.com" },
        }),
      }),
    );

    const { container } = render(<NavAuthClient compact />);

    await waitFor(() => {
      expect(container.querySelector('a[href="/cockpit"]')).not.toBeNull();
    });

    const trigger = screen.getByRole("button", { name: "Open menu" });
    fireEvent.click(trigger);
    await waitFor(() => {
      const panel = container.querySelector("#mobile-nav-panel");
      expect(panel?.querySelector('a[href="/cockpit"]')).not.toBeNull();
      expect(panel?.querySelector('a[href="/weather"]')).not.toBeNull();
    });
  });
});
