/**
 * @vitest-environment jsdom
 */
import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { TdBoard } from "@/components/fantasy/td-board";

describe("TdBoard", () => {
  it("renders the live 2026 W1-W13 TD Report with dual share donuts", () => {
    render(<TdBoard />);
    expect(screen.getByTestId("td-board")).toBeTruthy();
    expect(screen.getByTestId("td-donut-charts")).toBeTruthy();
    expect(screen.getByTestId("td-vegas-donut")).toBeTruthy();
    expect(screen.getByTestId("td-model-donut")).toBeTruthy();
    expect(screen.getByTestId("td-board-source").textContent).toContain("2026 W1-W13 Live Feed");
  });

  it("renders ranked active Week 13 candidates without inventing missing book odds", () => {
    render(<TdBoard />);
    const rows = screen.getAllByTestId("td-board-row");
    expect(rows.length).toBeGreaterThan(10);
    const edges = screen.getAllByTestId("td-board-edge");
    expect(edges.length).toBe(rows.length);
  });

  it("never renders a probability at 0.0% or 100.0%", () => {
    render(<TdBoard />);
    for (const row of screen.getAllByTestId("td-board-row")) {
      const text = row.textContent ?? "";
      expect(text).not.toMatch(/(?:^|[^0-9])0\.0%/);
      expect(text).not.toMatch(/(?:^|[^0-9])100\.0%/);
    }
  });

  it("renders dark AffiliateOddsButton td-odds-pill slots without active /go links", () => {
    const { container } = render(<TdBoard />);
    const slots = container.querySelectorAll('[data-affiliate-slot="td-odds-pill"]');
    expect(slots.length).toBeGreaterThan(10);
    expect(container.querySelectorAll('a[href^="/go/"]').length).toBe(0);
  });
});