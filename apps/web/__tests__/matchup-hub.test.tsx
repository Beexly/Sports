import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import snapshotJson from "@/lib/matchups/matchup-hubs-snapshot.json";
import type { MatchupHubSnapshot } from "@/lib/matchups/matchup-hubs-types";
import { MatchupBestOddsCalculator } from "@/components/matchups/matchup-best-odds-calculator";
import { AffiliateOddsButton } from "@/components/affiliate/affiliate-odds-button";
import { MatchupH2HCard } from "@/components/matchups/matchup-h2h-card";
import { MatchupTrendsAccordion } from "@/components/matchups/matchup-trends-accordion";
import { MatchupContextualStandings } from "@/components/matchups/matchup-contextual-standings";
import { PopularBonusesCard } from "@/components/matchups/popular-bonuses-card";

vi.mock("@/components/ui/nav", () => ({
  Nav: () => <nav data-testid="mock-nav" />,
}));

vi.mock("@/components/ui/footer", () => ({
  Footer: () => <footer data-testid="mock-footer" />,
}));

vi.mock("@sports/db", () => ({
  db: {
    game: { findMany: vi.fn(async () => []) },
    blogPost: { findMany: vi.fn(async () => []) },
  },
}));

vi.mock("@/lib/journal/load", () => ({
  loadPublicJournalEntries: async () => [],
}));

import NflMatchupHubPage, { generateStaticParams } from "@/app/nfl/matchups/[slug]/page";
import sitemap from "@/app/sitemap";

const SNAPSHOT = snapshotJson as unknown as MatchupHubSnapshot;

afterEach(() => {
  cleanup();
  document
    .querySelectorAll('script[type="application/ld+json"][id^="jsonld-matchup-"]')
    .forEach((node) => node.remove());
});

describe("Wave 4 SEO Per-Game Matchup Hubs", () => {
  it("generates all 14 Week 13 static params and sitemap entries", async () => {
    const params = generateStaticParams();
    expect(params).toHaveLength(14);
    expect(params.map((p) => p.slug)).toContain("carolina-panthers-vs-minnesota-vikings");

    const entries = await sitemap();
    const hubUrls = entries.filter((e) => e.url.includes("/nfl/matchups/"));
    expect(hubUrls).toHaveLength(14);
  });

  it("renders full Matchup Hub page with JSON-LD, sticky anchors, and zero 0% Draws", () => {
    const { container } = render(
      <NflMatchupHubPage params={{ slug: "buffalo-bills-vs-new-england-patriots" }} />,
    );

    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      "Buffalo Bills vs New England Patriots",
    );
    expect(screen.getByText("Matchup Preview")).toBeInTheDocument();
    expect(screen.getByTestId("featured-model-edge")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Prediction" })).toHaveAttribute(
      "href",
      "#prediction",
    );
    expect(screen.getByRole("link", { name: "Trends" })).toHaveAttribute("href", "#trends");
    expect(screen.getByRole("link", { name: "H2H" })).toHaveAttribute("href", "#h2h");
    expect(screen.getByRole("link", { name: "Standings" })).toHaveAttribute("href", "#standings");
    expect(screen.getByRole("link", { name: "Odds" })).toHaveAttribute("href", "#odds");

    const scripts = document.querySelectorAll(
      'script[type="application/ld+json"][id^="jsonld-matchup-buffalo-bills-vs-new-england-patriots-"]',
    );
    expect(scripts.length).toBe(3);
    const jsonLdJoined = Array.from(scripts)
      .map((s) => s.textContent ?? "")
      .join("\n");
    for (const scriptEl of Array.from(scripts)) {
      expect(() => JSON.parse(scriptEl.textContent ?? "{}")).not.toThrow();
    }
    expect(jsonLdJoined).toContain('"@type":"SportsEvent"');
    expect(jsonLdJoined).toContain('"@type":"BreadcrumbList"');
    expect(jsonLdJoined).toContain('"@type":"FAQPage"');

    expect(container.textContent ?? "").not.toMatch(/0%\s*Draws/i);
    expect(container.textContent ?? "").not.toMatch(/AI Writeup|AI-generated|AI Preview/i);
  });

  it("updates Winnings Calculator payout & net profit when odds pill and stake change", () => {
    const game = SNAPSHOT.games.find(
      (g) => g.slug === "buffalo-bills-vs-new-england-patriots",
    )!;
    render(
      <MatchupBestOddsCalculator
        bestOdds={game.bestOdds}
        awayTeam={game.awayTeam}
        homeTeam={game.homeTeam}
        gameSlug={game.slug}
        activePartnerBooks={[]}
      />,
    );

    // Click $250 preset
    fireEvent.click(screen.getByRole("button", { name: "$250" }));
    // Click Home Moneyline (+403)
    const buttons = screen.getAllByTestId("odds-pill-draftkings-moneyline");
    expect(buttons.length).toBe(2);

    fireEvent.click(buttons[1]!); // Home ML (+403 on BUF @ NE)
    const netProfit = screen.getByTestId("calculator-net-profit").textContent ?? "";
    const totalPayout = screen.getByTestId("calculator-total-payout").textContent ?? "";
    expect(netProfit).toBe("$1,007.50");
    expect(totalPayout).toBe("$1,257.50");
  });

  it("keeps AffiliateOddsButton fail-closed by default and renders FTC disclosure + toast when active", () => {
    const { rerender } = render(
      <AffiliateOddsButton
        bookSlug="draftkings"
        bookName="DraftKings"
        label="-110"
        marketType="Spread"
        isPartnerActive={false}
      />,
    );
    expect(screen.queryByRole("link")).not.toBeInTheDocument();

    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });

    rerender(
      <AffiliateOddsButton
        bookSlug="draftkings"
        bookName="DraftKings"
        label="-110"
        marketType="Spread"
        isPartnerActive={true}
        partnerCode="GSE250"
        bonusText="Bet $5, Get $150"
        gameSlug="buffalo-bills-vs-new-england-patriots"
      />,
    );

    const partnerAnchor = screen.getByRole("link", { name: "Open DraftKings" });
    expect(partnerAnchor).toHaveAttribute(
      "href",
      "/go/draftkings?market=Spread&game=buffalo-bills-vs-new-england-patriots",
    );
    expect(partnerAnchor).toHaveAttribute("rel", "sponsored noopener noreferrer");
    expect(screen.getByTestId("partner-link-disclosure")).toHaveTextContent(
      "Paid partner link",
    );

    fireEvent.click(partnerAnchor);
    expect(writeText).toHaveBeenCalledWith("GSE250");
    expect(screen.getByTestId("affiliate-copy-toast")).toHaveTextContent(
      "Partner code GSE250 pre-applied & copied - opening DraftKings Bet $5, Get $150...",
    );
  });

  it("renders H2H SVG bar, interactive trends accordion, contextual standings, and bonuses card", () => {
    const game = SNAPSHOT.games[0]!;
    render(
      <>
        <MatchupH2HCard
          h2h={game.h2h}
          awayName={game.awayName}
          homeName={game.homeName}
        />
        <MatchupTrendsAccordion categories={game.bettingTrends} />
        <MatchupContextualStandings slices={game.contextualStandings} />
        <PopularBonusesCard books={[]} />
      </>,
    );

    expect(screen.getByRole("img")).toBeInTheDocument();
    expect(screen.getByText("Contextual Standings")).toBeInTheDocument();
    expect(screen.getByText(/21\+ Gamble Responsibly/i)).toBeInTheDocument();
  });
});
