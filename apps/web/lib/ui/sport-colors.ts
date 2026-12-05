/**
 * Distinct, WCAG AA high-contrast FIELD color mappings by league/sport.
 * Keeps active filter tabs paired with dark ink (>= 4.5:1 contrast) and gives
 * NFL, NBA, NHL, CFB, and MLB unambiguous visual identity across tables and tabs.
 */

interface SportColorTokens {
  readonly activeTab: string;
  readonly inactiveTab: string;
  readonly activeDot: string;
  readonly inactiveDot: string;
  readonly badge: string;
  readonly text: string;
}

const SPORT_COLOR_MAP: Readonly<Record<string, SportColorTokens>> = {
  ALL: {
    activeTab: "border-[#EDE8E0] bg-[#EDE8E0] text-[#08090C]",
    inactiveTab: "border-[#252833] bg-[#0E1015] text-[#C4BFB6] hover:border-[#EDE8E0]/60 hover:text-white",
    activeDot: "bg-[#08090C]",
    inactiveDot: "bg-[#EDE8E0]",
    badge: "border-[#252833] bg-[#12141C] text-[#EDE8E0]",
    text: "text-[#EDE8E0]",
  },
  NFL: {
    activeTab: "border-[#FF4D2E] bg-[#FF4D2E] text-[#1A0703]",
    inactiveTab: "border-[#FF4D2E]/45 bg-[#FF4D2E]/10 text-[#FF8A70] hover:border-[#FF4D2E] hover:bg-[#FF4D2E]/20 hover:text-white",
    activeDot: "bg-[#1A0703]",
    inactiveDot: "bg-[#FF4D2E]",
    badge: "border-[#FF4D2E]/45 bg-[#FF4D2E]/15 text-[#FF8A70]",
    text: "text-[#FF8A70]",
  },
  NBA: {
    activeTab: "border-amber-400 bg-amber-400 text-[#1A1002]",
    inactiveTab: "border-amber-400/45 bg-amber-400/10 text-amber-300 hover:border-amber-400 hover:bg-amber-400/20 hover:text-white",
    activeDot: "bg-[#1A1002]",
    inactiveDot: "bg-amber-400",
    badge: "border-amber-400/45 bg-amber-400/15 text-amber-300",
    text: "text-amber-300",
  },
  NHL: {
    activeTab: "border-sky-400 bg-sky-400 text-[#041524]",
    inactiveTab: "border-sky-400/45 bg-sky-400/10 text-sky-300 hover:border-sky-400 hover:bg-sky-400/20 hover:text-white",
    activeDot: "bg-[#041524]",
    inactiveDot: "bg-sky-400",
    badge: "border-sky-400/45 bg-sky-400/15 text-sky-300",
    text: "text-sky-300",
  },
  CFB: {
    activeTab: "border-emerald-400 bg-emerald-400 text-[#021C13]",
    inactiveTab: "border-emerald-400/45 bg-emerald-400/10 text-emerald-300 hover:border-emerald-400 hover:bg-emerald-400/20 hover:text-white",
    activeDot: "bg-[#021C13]",
    inactiveDot: "bg-emerald-400",
    badge: "border-emerald-400/45 bg-emerald-400/15 text-emerald-300",
    text: "text-emerald-300",
  },
  MLB: {
    activeTab: "border-violet-400 bg-violet-400 text-[#140A29]",
    inactiveTab: "border-violet-400/45 bg-violet-400/10 text-violet-300 hover:border-violet-400 hover:bg-violet-400/20 hover:text-white",
    activeDot: "bg-[#140A29]",
    inactiveDot: "bg-violet-400",
    badge: "border-violet-400/45 bg-violet-400/15 text-violet-300",
    text: "text-violet-300",
  },
};

function resolveTokens(sport: string): SportColorTokens {
  const key = (sport || "ALL").trim().toUpperCase();
  return SPORT_COLOR_MAP[key] ?? SPORT_COLOR_MAP.ALL!;
}

export function getSportTabClass(sport: string, isActive: boolean): string {
  const t = resolveTokens(sport);
  return isActive ? t.activeTab : t.inactiveTab;
}

export function getSportDotClass(sport: string, isActive: boolean): string {
  const t = resolveTokens(sport);
  return isActive ? t.activeDot : t.inactiveDot;
}

export function getSportBadgeClass(sport: string): string {
  return resolveTokens(sport).badge;
}

export function getSportTextClass(sport: string): string {
  return resolveTokens(sport).text;
}
