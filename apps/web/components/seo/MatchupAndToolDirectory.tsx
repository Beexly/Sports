import Link from "next/link";
import { isPagePublic } from "@/lib/launch/internal-surface-fence";

type DirectoryLink = {
  readonly href: string;
  readonly label: string;
};

type DirectoryGroup = {
  readonly id: string;
  readonly heading: string;
  readonly links: ReadonlyArray<DirectoryLink>;
};

const DIRECTORY_GROUPS: ReadonlyArray<DirectoryGroup> = [
  {
    id: "nfl-previews",
    heading: "NFL Matchup Previews",
    links: [
      { href: "/preview/nfl/cincinnati-bengals-vs-cleveland-browns", label: "Cincinnati at Cleveland" },
      { href: "/preview/nfl/detroit-lions-vs-atlanta-falcons", label: "Detroit at Atlanta" },
      { href: "/preview/nfl/green-bay-packers-vs-new-orleans-saints", label: "Green Bay at New Orleans" },
      { href: "/preview/nfl/jacksonville-jaguars-vs-chicago-bears", label: "Jacksonville at Chicago" },
      { href: "/preview/nfl/los-angeles-chargers-vs-tampa-bay-buccaneers", label: "Los Angeles Chargers at Tampa Bay" },
      { href: "/preview/nfl/san-francisco-49ers-vs-new-york-giants", label: "San Francisco at New York Giants" },
      { href: "/preview/nfl/washington-commanders-vs-tennessee-titans", label: "Washington at Tennessee" },
      { href: "/preview/nfl/miami-dolphins-vs-denver-broncos", label: "Miami at Denver" },
      { href: "/preview/nfl/philadelphia-eagles-vs-arizona-cardinals", label: "Philadelphia at Arizona" },
      { href: "/preview/nfl/buffalo-bills-vs-new-england-patriots", label: "Buffalo at New England" },
      { href: "/preview/nfl/carolina-panthers-vs-minnesota-vikings", label: "Carolina at Minnesota" },
      { href: "/preview/nfl/houston-texans-vs-pittsburgh-steelers", label: "Houston at Pittsburgh" },
      { href: "/preview/nfl/dallas-cowboys-vs-seattle-seahawks", label: "Dallas at Seattle" },
      { href: "/preview/nfl/kansas-city-chiefs-vs-los-angeles-rams", label: "Kansas City at Los Angeles Rams (Final)" },
    ],
  },
  {
    id: "market-tools",
    heading: "Calculators & Market Tools",
    links: [
      { href: "/tools", label: "All Betting Calculators" },
      { href: "/tools/ev-calculator", label: "+EV Calculator" },
      { href: "/tools/no-vig-calculator", label: "No-Vig Fair Odds" },
      { href: "/tools/odds-converter", label: "Odds Converter" },
      { href: "/tools/parlay-calculator", label: "Parlay Calculator" },
      { href: "/tools/line-movement", label: "Line Movement Tracker" },
      { href: "/tools/clv-calculator", label: "Closing Line Value Tool" },
      { href: "/tools/sgp-hidden-vig-calculator", label: "SGP Hold Calculator" },
    ],
  },
  {
    id: "slates-and-proof",
    heading: "Slates, Prices & Public Proof",
    links: [
      { href: "/ev", label: "Live Price Gaps" },
      { href: "/board", label: "Plays & Passes Board" },
      { href: "/picks", label: "Galaxy Picks" },
      { href: "/props", label: "Player Props" },
      { href: "/matchups", label: "All Matchups" },
      { href: "/standings", label: "Standings" },
      { href: "/slate", label: "Daily Slates" },
      { href: "/slate/nfl", label: "NFL Slate" },
      { href: "/slate/nba", label: "NBA Slate" },
      { href: "/slate/nhl", label: "NHL Slate" },
      { href: "/slate/mlb", label: "MLB Slate" },
      { href: "/today", label: "Today's Card" },
      { href: "/weather", label: "Stadium Weather" },
      { href: "/packages", label: "Slate Packs" },
      { href: "/pricing", label: "Membership Pricing" },
      { href: "/record", label: "Public Record" },
      { href: "/proof", label: "Verify Seals" },
      { href: "/accountability", label: "Accountability Ledger" },
      { href: "/how-to-verify-a-record", label: "How to Verify a Record" },
      { href: "/bookgrade", label: "Sportsbook Grades" },
      { href: "/promotions", label: "Book House Rules" },
      { href: "/house", label: "House Edge Guide" },
      { href: "/vs/tout-services", label: "GSE vs Tout Services" },
      { href: "/engine", label: "Live Engine Status" },
      { href: "/integrity", label: "Integrity Rules" },
      { href: "/kill-ledger", label: "Retired Signals Log" },
      { href: "/fable", label: "Research Archive" },
      { href: "/changelog", label: "Release Changelog" },
    ],
  },
  {
    id: "fantasy-and-codex",
    heading: "Fantasy, DFS & How It Works",
    links: [
      { href: "/fantasy", label: "Fantasy Hub" },
      { href: "/fantasy/dfs", label: "DFS Lineups & Slates" },
      { href: "/fantasy/props", label: "Fantasy Prop Projections" },
      { href: "/fantasy/lineup", label: "Lineup Builder" },
      { href: "/fantasy/waivers", label: "Waiver Wire Targets" },
      { href: "/fantasy/trade", label: "Trade Analyzer" },
      { href: "/fantasy/showdown", label: "Showdown Slate" },
      { href: "/fantasy/touchdowns", label: "Touchdown Rates" },
      { href: "/fantasy/bestball", label: "Best Ball Rankings" },
      { href: "/fantasy/academy", label: "Fantasy Academy" },
      { href: "/fantasy/autopilot", label: "Roster Autopilot" },
      { href: "/fantasy/baseline", label: "Usage Baseline" },
      { href: "/fantasy/connect", label: "Connect League" },
      { href: "/fantasy/draft", label: "Draft Board" },
      { href: "/fantasy/gm-ledger", label: "GM Decision Ledger" },
      { href: "/fantasy/league-twin", label: "League Twin" },
      { href: "/fantasy/nba", label: "NBA Fantasy" },
      { href: "/fantasy/scheme", label: "Offensive Scheme Fit" },
      { href: "/fantasy/studio", label: "Projection Studio" },
      { href: "/optimizer", label: "Lineup Optimizer" },
      { href: "/codex", label: "How It Works (6 Short Guides)" },
      { href: "/codex/01", label: "Guide #01: Honest Confidence" },
      { href: "/codex/02", label: "Guide #02: Even Testing" },
      { href: "/codex/03", label: "Guide #03: Key Numbers 3 & 7" },
      { href: "/codex/04", label: "Guide #04: Late-Game Clock Math" },
      { href: "/codex/05", label: "Guide #05: Connected Parlay Legs" },
      { href: "/codex/06", label: "Guide #06: Tamper-Proof Receipts" },
      { href: "/academy", label: "Betting Academy" },
      { href: "/journal", label: "Research Journal" },
      { href: "/blog", label: "Matchup Notes & Blog" },
      { href: "/podcast", label: "Audio Briefing" },
      { href: "/newsletter", label: "Weekly Newsletter" },
      { href: "/track", label: "Pick Tracker" },
      { href: "/trends", label: "Market Trends" },
      { href: "/watchlist", label: "Line Watchlist" },
    ],
  },
];

export function MatchupAndToolDirectory(): JSX.Element {
  return (
    <section
      data-testid="seo-matchup-tool-directory"
      aria-label="Public directory of matchups, slates, calculators, and fantasy tools"
      className="mt-10 border-t border-mineral pt-8"
    >
      <details className="mt-2">
        <summary className="cursor-pointer font-mono text-[11px] uppercase tracking-[0.18em] text-plasma hover:text-ion-white">
          Browse All Galaxy Sports Edge Pages &amp; Matchups
        </summary>
        <div className="mt-6 grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
          {DIRECTORY_GROUPS.map((group) => {
            const visibleLinks = group.links.filter((item) => isPagePublic(item.href));
            if (visibleLinks.length === 0) return null;
            return (
              <div key={group.id}>
                <h3 className="font-mono text-xs uppercase tracking-[0.14em] text-ion-white">
                  {group.heading}
                </h3>
                <ul className="mt-3 space-y-1.5">
                  {visibleLinks.map((item) => (
                    <li key={item.href}>
                      <Link
                        href={item.href}
                        className="text-xs text-ion-2 transition-colors hover:text-plasma"
                      >
                        {item.label}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            );
          })}
        </div>
      </details>
    </section>
  );
}
