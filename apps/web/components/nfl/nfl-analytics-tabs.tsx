"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export interface NflAnalyticsTabItem {
  label: string;
  href: string;
  badge?: string;
}

export const NFL_ANALYTICS_TABS: readonly NflAnalyticsTabItem[] = [
  { label: "TD Report", href: "/fantasy/touchdowns", badge: "W13" },
  { label: "Props +EV", href: "/ev" },
  { label: "Proj Ownership", href: "/fantasy/ownership" },
  { label: "Net DvP", href: "/fantasy/dvp" },
  { label: "Snap Counts", href: "/fantasy/snaps" },
  { label: "Starting Lineups", href: "/fantasy/lineups" },
  { label: "DFS Workbench", href: "/fantasy/dfs" },
] as const;

export function NflAnalyticsTabs({ activeHref }: { activeHref?: string }) {
  const pathname = usePathname();
  const current = activeHref ?? pathname;

  return (
    <nav
      aria-label="NFL Analytics Hub"
      data-testid="nfl-analytics-tabs"
      className="flex flex-wrap items-center gap-2 rounded-2xl border border-[#23262E] bg-[#12141A] p-2"
    >
      {NFL_ANALYTICS_TABS.map((tab) => {
        const isActive = current === tab.href || (tab.href !== "/" && current?.startsWith(`${tab.href}/`));
        return (
          <Link
            key={tab.href}
            href={tab.href}
            aria-current={isActive ? "page" : undefined}
              className={`inline-flex min-h-[44px] items-center gap-2 rounded-xl border px-4 py-2 font-mono text-[13px] font-semibold uppercase tracking-wider transition-[background-color,border-color,color] duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-signal ${
                isActive
                  ? "border-signal bg-signal text-signal-ink"
                  : "border-[#23262E] bg-[#08090C] text-[#C4BFB6] hover:border-signal/60 hover:text-[#EDE8E0]"
              }`}
            >
              <span>{tab.label}</span>
              {tab.badge && (
                <span
                  className={`rounded px-1.5 py-0.5 text-xs ${
                    isActive ? "bg-signal-ink/15 text-signal-ink" : "bg-[#191C23] text-signal"
                  }`}
                >
                  {tab.badge}
                </span>
              )}
          </Link>
        );
      })}
    </nav>
  );
}

export default NflAnalyticsTabs;
