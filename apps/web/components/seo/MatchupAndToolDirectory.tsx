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
    id: "core-surfaces",
    heading: "Core Surfaces",
    links: [
      { href: "/ev", label: "Live Price Gaps (+EV)" },
      { href: "/picks", label: "Galaxy Picks" },
      { href: "/props", label: "Player Props" },
      { href: "/weather", label: "Stadium Weather" },
      { href: "/fantasy/dfs", label: "DraftKings DFS" },
      { href: "/pricing", label: "Membership Pricing" },
      { href: "/packages", label: "Slate Packs & Checkout" },
      { href: "/record", label: "Public Verified Record" },
      { href: "/tools", label: "Betting Calculators" },
      { href: "/matchups", label: "Week 13 Matchups" },
      { href: "/methodology", label: "Methodology" },
      { href: "/faq", label: "FAQ" },
    ],
  },
  {
    id: "nfl-previews",
    heading: "Week 13 NFL Matchup Previews",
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
];

export function MatchupAndToolDirectory(): JSX.Element {
  return (
    <section
      data-testid="seo-matchup-tool-directory"
      aria-label="Compact directory of core Galaxy Sports Edge pages and Week 13 matchups"
      className="mt-10 border-t border-mineral pt-8"
    >
      <details className="mt-2">
        <summary className="cursor-pointer font-mono text-[11px] uppercase tracking-[0.18em] text-plasma hover:text-ion-white">
          Browse Core Surfaces &amp; Week 13 Matchups
        </summary>
        <div className="mt-6 grid gap-8 sm:grid-cols-2">
          {DIRECTORY_GROUPS.map((group) => {
            const visibleLinks = group.links.filter((item) => isPagePublic(item.href));
            if (visibleLinks.length === 0) return null;
            return (
              <div key={group.id}>
                <h3 className="font-mono text-xs uppercase tracking-[0.14em] text-ion-white">
                  {group.heading}
                </h3>
                <ul className="mt-3 grid gap-1.5 sm:grid-cols-2">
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
