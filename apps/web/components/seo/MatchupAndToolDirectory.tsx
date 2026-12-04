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
      { href: "/preview/nfl/new-orleans-saints-vs-cincinnati-bengals", label: "New Orleans at Cincinnati" },
      { href: "/preview/nfl/new-york-giants-vs-indianapolis-colts", label: "New York Giants at Indianapolis" },
      { href: "/preview/nfl/new-york-jets-vs-miami-dolphins", label: "New York Jets at Miami" },
      { href: "/preview/nfl/atlanta-falcons-vs-minnesota-vikings", label: "Atlanta at Minnesota" },
      { href: "/preview/nfl/tennessee-titans-vs-jacksonville-jaguars", label: "Tennessee at Jacksonville" },
      { href: "/preview/nfl/baltimore-ravens-vs-houston-texans", label: "Baltimore at Houston" },
      { href: "/preview/nfl/new-england-patriots-vs-los-angeles-chargers", label: "New England at Los Angeles Chargers" },
      { href: "/preview/nfl/washington-commanders-vs-arizona-cardinals", label: "Washington at Arizona" },
      { href: "/preview/nfl/seattle-seahawks-vs-san-francisco-49ers", label: "Seattle at San Francisco" },
      { href: "/preview/nfl/las-vegas-raiders-vs-cleveland-browns", label: "Las Vegas at Cleveland" },
      { href: "/preview/nfl/carolina-panthers-vs-tampa-bay-buccaneers", label: "Carolina at Tampa Bay" },
      { href: "/preview/nfl/denver-broncos-vs-pittsburgh-steelers", label: "Denver at Pittsburgh (Final)" },
      { href: "/preview/nfl/green-bay-packers-vs-los-angeles-rams", label: "Green Bay at Los Angeles Rams (Final)" },
      { href: "/preview/nfl/chicago-bears-vs-detroit-lions", label: "Chicago at Detroit (Final)" },
      { href: "/preview/nfl/philadelphia-eagles-vs-dallas-cowboys", label: "Philadelphia at Dallas (Final)" },
      { href: "/preview/nfl/kansas-city-chiefs-vs-buffalo-bills", label: "Kansas City at Buffalo (Final)" },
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
