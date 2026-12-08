"use client";

import Link from "next/link";
import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type CSSProperties,
  type PointerEvent,
  type ReactNode,
  type WheelEvent,
} from "react";
import { BrandLockup } from "@/components/brand/brand-lockup";
import {
  WEEK8_GAME_DAY_CATALOG_METADATA,
  type PickPackageOffering,
} from "@/lib/packages/catalog";
import { getActiveSlateMeta, type ActiveSlateMeta } from "@/lib/packages/current-slate-meta";
import {
  formatWindowSlotLabel,
  sanitizePlainFootballText,
  type CoachGameWriteup,
} from "@/lib/writeups/coach-writeup-engine";
import { PaywallRevealCard } from "@/components/packages/paywall-reveal-card";
import { STAGE0_VERIFIED_DFS_CORE_POOL } from "@/lib/engine/engine-live-bridge";
import { capturePostHogCtaClick, capturePostHogEvent } from "@/lib/telemetry/posthog-client";
import { TrackedCheckoutLink } from "@/components/analytics/tracked-checkout-link";
import { FREE_WAR_ROOM_WHOP_URL } from "@/lib/conversion/week12-primetime-config";
import { NavAuthClient } from "@/components/ui/nav-auth-client";
import "./redline-world.css";

type Panel = "packs" | "compare" | "board" | "detail" | "purchase" | "dfs" | "slate" | null;
type Stage = 0 | 1 | 2;

interface RedlineWorldProps {
  packs: PickPackageOffering[];
  writeups: CoachGameWriteup[];
  initialStage?: Stage;
  initialPanel?: Panel;
  /**
   * Stage-5 gate state from the homepage server component. When false, the
   * $39 Credit-Back CTAs are replaced by the Start Free door so no CTA loops
   * back into a closed checkout. Defaults to true for standalone renders; the
   * homepage always passes the live gate value.
   */
  checkoutEnabled?: boolean;
}

const WHEEL_STEP = 0.00022; // 4x longer, deep scroll journey (~4,500px full field walk)
const DRAG_RANGE = 1800; // long, smooth drag range across the full tunnel-to-endzone journey

// Standing record lives at /record; never quote win-rate percentages on public plates.
const LEDGER = WEEK8_GAME_DAY_CATALOG_METADATA.seasonLedgerOfRecord;
const LEDGER_LINE = `${LEDGER.verifiedRecord} (${LEDGER.verifiedUnits} - see /record)`;

function buildSlateBoardData(activeSlate: ActiveSlateMeta) {
  const slateWindowLine = `${activeSlate.slateLabel.toUpperCase()} · ${activeSlate.matchupsSummary}`;
  const slateTag = `WEEK ${activeSlate.week} SUN`;
  const cleanMnf = activeSlate.mnfMatchup.replace(/\s*\(MNF[^)]*\)\s*/gi, "").trim();
  const mnfTag = /^MNF\b/i.test(cleanMnf)
    ? cleanMnf.toUpperCase()
    : cleanMnf.includes("@")
      ? `MNF ${cleanMnf.toUpperCase()}`
      : cleanMnf.toUpperCase();

  const sealedMainCalls = [
    { matchup: slateTag, selection: "[SEALED - MEMBER ACCESS] Sunday Main Early Window Spread Read", market: "Spread", conf: "68/100", freeTeaser: false },
    { matchup: slateTag, selection: "[SEALED - MEMBER ACCESS] Sunday Main Early Trench & Pace Read", market: "1Q / 1H", conf: "66/100", freeTeaser: false },
    { matchup: slateTag, selection: "[SEALED - MEMBER ACCESS] Sunday Afternoon Division Matchup Read", market: "Spread", conf: "70/100", freeTeaser: false },
    { matchup: slateTag, selection: "[SEALED - MEMBER ACCESS] Sunday AFC/NFC Weather & Total Read", market: "Total", conf: "67/100", freeTeaser: false },
    { matchup: mnfTag, selection: "[SEALED - MEMBER ACCESS] Monday Night Primetime Matchup Read", market: "Primetime", conf: "65/100", freeTeaser: false },
  ] as const;

  const sealedProps = [
    { matchup: slateTag, player: "Active Slate Prop #1 (Lead RB Rush Volume & Box Count)", prop: "[SEALED - MEMBER ACCESS]", conf: "68/100", freeTeaser: false },
    { matchup: slateTag, player: "Active Slate Prop #2 (Primary WR Target Share vs Zone)", prop: "[SEALED - MEMBER ACCESS]", conf: "67/100", freeTeaser: false },
    { matchup: slateTag, player: "Active Slate Prop #3 (QB Quick-Release Completion Rate)", prop: "[SEALED - MEMBER ACCESS]", conf: "66/100", freeTeaser: false },
    { matchup: slateTag, player: "Active Slate Prop #4 (Edge Pressure & Trench Mismatch)", prop: "[SEALED - MEMBER ACCESS]", conf: "69/100", freeTeaser: false },
    { matchup: mnfTag, player: "Active Slate Prop #5 (Kicker Outdoor Field Goals Made)", prop: "[SEALED - MEMBER ACCESS]", conf: "65/100", freeTeaser: false },
  ] as const;

  const sealedSgps = [
    { matchup: `${activeSlate.slateLabel} Sunday Main`, legs: "[SEALED - MEMBER ACCESS · PICK'EM +EV SLIP BUILDER ON /EV]", odds: "Member Portal" },
    { matchup: mnfTag, legs: "[SEALED - MEMBER ACCESS · CORRELATED GAME-SCRIPT VIEW]", odds: "Member Portal" },
  ] as const;

  const freeAnalytics = [
    {
      metric: "Public Record & Pass Discipline",
      breakdown: "Every graded play, loss, and pass is published on /record - single-slate checkout opens only when plays clear all five pre-game verification checks.",
    },
    {
      metric: "Live Multi-Sport +EV Scanner (/ev)",
      breakdown: "Real-time PrizePicks & Underdog edge comparison against de-vigged sharp consensus across NFL, NBA, NHL, and CFB.",
    },
    {
      metric: `${activeSlate.slateLabel} Trench & Pace Watch`,
      breakdown: `Neutral snap pace, offensive line protection splits, and pre-kickoff injury tracking across ${activeSlate.matchupsSummary}.`,
    },
  ] as const;

  return { slateWindowLine, sealedMainCalls, sealedProps, sealedSgps, freeAnalytics };
}

const DFS_CORE_POOL = STAGE0_VERIFIED_DFS_CORE_POOL;

function clamp01(value: number): number {
  return value < 0 ? 0 : value > 1 ? 1 : value;
}

function stageFromProgress(progress: number): Stage {
  const p = clamp01(progress);
  if (p < 0.36) return 0;
  if (p < 0.74) return 1;
  return 2;
}

/** Deep, long-scroll 2.5D dolly transform for the stadium turf plate. */
function cameraTransformAt(progress: number): string {
  const p = clamp01(progress);
  const scale = 1.0 + p * 0.44;
  const y = (0.5 - p) * 96;
  return `translate3d(0px, ${y.toFixed(2)}px, 0px) scale(${scale.toFixed(4)})`;
}

/** Long forward walk-out dolly transform through the concrete stadium tunnel. */
function tunnelTransformAt(progress: number): string {
  const p = clamp01(progress);
  const scale = 1.0 + p * 1.35;
  const y = -p * 54;
  return `translate3d(0px, ${y.toFixed(2)}px, 0px) scale(${scale.toFixed(4)})`;
}

function price(pack: PickPackageOffering): string {
  const dollars = pack.standardPriceCents / 100;
  return pack.standardPriceCents % 100 === 0
    ? `$${dollars.toFixed(0)}`
    : `$${dollars.toFixed(2)}`;
}

function packScope(pack: PickPackageOffering): string {
  return `${formatWindowSlotLabel(pack.windowSlot)}${pack.includesDfs ? " + DFS" : ""}`;
}

function PanelFrame({
  title,
  eyebrow,
  close,
  children,
  className = "",
}: {
  title: string;
  eyebrow: string;
  close: () => void;
  children: ReactNode;
  className?: string;
}) {
  const region = useRef<HTMLElement>(null);
  useEffect(() => {
    region.current?.focus({ preventScroll: true });
  }, []);
  return (
    <section
      ref={region}
      className={`world-panel ${className}`}
      role="dialog"
      aria-modal="false"
      aria-label={title}
      tabIndex={-1}
      data-no-camera
    >
      <div className="panel-top">
        <span>{eyebrow}</span>
        <button type="button" onClick={close} aria-label={`Close ${title}`}>
          ×
        </button>
      </div>
      <h2>{title}</h2>
      {children}
    </section>
  );
}

export function RedlineWorld({
  packs,
  writeups,
  initialStage = 0,
  initialPanel = null,
  checkoutEnabled = true,
}: RedlineWorldProps): JSX.Element {
  const activeSlate = useMemo(() => getActiveSlateMeta(), []);
  const {
    slateWindowLine,
    sealedMainCalls,
    sealedProps,
    sealedSgps,
    freeAnalytics,
  } = useMemo(() => buildSlateBoardData(activeSlate), [activeSlate]);

  const activePacks = useMemo(
    () => packs.filter((pack) => pack.forSale !== false),
    [packs],
  );
  const activeWriteups = useMemo(
    () => writeups.filter((fixture) => fixture.windowSlot !== "TNF"),
    [writeups],
  );
  const displayWriteups = activeWriteups.length > 0 ? activeWriteups : writeups;

  const initialProgress = clamp01(initialStage / 2);
  const [stage, setStage] = useState<Stage>(initialStage);
  const [panel, setPanel] = useState<Panel>(initialPanel);
  const [selectedSlug, setSelectedSlug] = useState("");
  const [selectedFixture, setSelectedFixture] = useState<CoachGameWriteup | null>(null);
  const [userStatic, setUserStatic] = useState(true);
  const [systemReduced, setSystemReduced] = useState(false);
  const [query, setQuery] = useState("");
  const [slot, setSlot] = useState("all");
  const [sort, setSort] = useState<"kickoff" | "matchup">("kickoff");
  const pointer = useRef<{ x: number; y: number; start: number } | null>(null);
  const rootRef = useRef<HTMLElement>(null);
  const cameraRef = useRef<HTMLDivElement>(null);
  const tunnelRef = useRef<HTMLDivElement>(null);
  const worldCameraRef = useRef<HTMLDivElement>(null);
  const sliderRef = useRef<HTMLInputElement>(null);
  const loopRef = useRef<(() => void) | null>(null);
  const progressRef = useRef(initialProgress);
  const renderedRef = useRef(initialProgress);
  const stageRef = useRef<Stage>(initialStage);
  const staticMode = userStatic || systemReduced;
  const selectedPack = activePacks.find((pack) => pack.slug === selectedSlug) ?? activePacks[0];

  const [emailInput, setEmailInput] = useState("");
  const [emailCaptured, setEmailCaptured] = useState(false);
  const [emailLoading, setEmailLoading] = useState(false);
  const [emailMsg, setEmailMsg] = useState("");

  const handleEmailSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!emailInput || !emailInput.includes("@")) return;
    setEmailLoading(true);
    setEmailMsg("");
    try {
      const res = await fetch("/api/email-capture", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: emailInput }),
      });
      await res.json().catch(() => null);
      if (res.ok) {
        setEmailCaptured(true);
        setEmailMsg("Email registered for weekly NFL matchup & injury notes.");
      } else {
        setEmailCaptured(false);
        setEmailMsg("We could not save your email right now -- please try again shortly.");
      }
    } catch {
      setEmailCaptured(false);
      setEmailMsg("We could not save your email right now -- please try again shortly.");
    } finally {
      setEmailLoading(false);
    }
  };

  useEffect(() => {
    if (typeof window === "undefined" || typeof window.matchMedia !== "function") return;
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => {
      setSystemReduced(media.matches);
      if (media.matches) {
        setUserStatic(true);
      }
    };
    update();
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, []);

  // Long, silky 60fps scrub loop (bypassed in static/reduced-motion mode)
  useEffect(() => {
    if (staticMode) {
      const value = progressRef.current;
      const transform = cameraTransformAt(value);
      const tunnelTransform = tunnelTransformAt(value);
      const tunnelOpacity = Math.max(0, Math.min(1, (0.44 - value) / 0.20));
      if (rootRef.current) rootRef.current.style.setProperty("--scrub", value.toFixed(4));
      if (cameraRef.current) cameraRef.current.style.transform = transform;
      if (tunnelRef.current) {
        tunnelRef.current.style.transform = tunnelTransform;
        tunnelRef.current.style.opacity = tunnelOpacity.toFixed(4);
      }
      if (worldCameraRef.current) worldCameraRef.current.style.transform = transform;
      if (sliderRef.current) sliderRef.current.value = String(value);
      return;
    }
    let frame = 0;
    const step = () => {
      const target = progressRef.current;
      const current = renderedRef.current;
      const next = current + (target - current) * 0.085;
      const settled = Math.abs(target - next) < 0.0002;
      renderedRef.current = settled ? target : next;
      const value = renderedRef.current;
      const transform = cameraTransformAt(value);
      const tunnelTransform = tunnelTransformAt(value);
      // Stay in the tunnel from 0.00 -> 0.24, then smoothly emerge onto the open turf by 0.44
      const tunnelOpacity = Math.max(0, Math.min(1, (0.44 - value) / 0.20));
      if (rootRef.current) rootRef.current.style.setProperty("--scrub", value.toFixed(4));
      if (cameraRef.current) cameraRef.current.style.transform = transform;
      if (tunnelRef.current) {
        tunnelRef.current.style.transform = tunnelTransform;
        tunnelRef.current.style.opacity = tunnelOpacity.toFixed(4);
      }
      if (worldCameraRef.current) worldCameraRef.current.style.transform = transform;
      if (sliderRef.current) sliderRef.current.value = String(value);
      const nextStage = stageFromProgress(value);
      if (nextStage !== stageRef.current) {
        stageRef.current = nextStage;
        setStage(nextStage);
      }
      frame = settled ? 0 : window.requestAnimationFrame(step);
    };
    loopRef.current = () => {
      if (!frame) frame = window.requestAnimationFrame(step);
    };
    loopRef.current();
    return () => {
      if (frame) window.cancelAnimationFrame(frame);
      loopRef.current = null;
    };
    // staticMode must be a dependency: toggling reduced-motion has to tear down
    // the rAF loop (or re-enter the static branch) - with [] the toggle was inert.
  }, [staticMode]);

  const applyStaticProgress = useCallback((value: number) => {
    const next = clamp01(value);
    progressRef.current = next;
    renderedRef.current = next;
    if (rootRef.current) rootRef.current.style.setProperty("--scrub", next.toFixed(4));
    const nextStage = stageFromProgress(next);
    stageRef.current = nextStage;
    setStage(nextStage);
  }, []);

  const goProgress = useCallback((value: number) => {
    if (staticMode) {
      applyStaticProgress(value);
      return;
    }
    progressRef.current = clamp01(value);
    loopRef.current?.();
  }, [staticMode, applyStaticProgress]);

  const setScrub = useCallback((value: number) => {
    if (staticMode) {
      applyStaticProgress(value);
      return;
    }
    const next = clamp01(value);
    progressRef.current = next;
    renderedRef.current = next;
    loopRef.current?.();
  }, [staticMode, applyStaticProgress]);

  const closePanel = useCallback(() => setPanel(null), []);
  useEffect(() => {
    if (!panel) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") closePanel();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [panel, closePanel]);

  const openPurchase = (pack?: PickPackageOffering) => {
    if (pack) {
      setSelectedSlug(pack.slug);
      capturePostHogCtaClick({
        surface: "redline_gate_card",
        cta_id: "open_pack_drawer",
        destination: "/packages",
        variant: pack.slug,
      });
      capturePostHogEvent("checkout_cta_clicked", {
        surface: "redline_gate_card",
        package_slug: pack.slug,
        cta_label: "open_pack_drawer",
      });
    }
    setPanel("purchase");
  };
  const openFixture = (fixture: CoachGameWriteup) => {
    setSelectedFixture(fixture);
    setPanel("detail");
  };
  const isCameraTarget = (target: HTMLElement) =>
    target.closest("[data-no-camera],button,input,select,textarea,a,[role=dialog]");
  const wheel = (event: WheelEvent<HTMLDivElement>) => {
    if (staticMode) return;
    if (isCameraTarget(event.target as HTMLElement)) return;
    // Hand the scroll back to the document at the two ends of the field walk.
    // Inside the journey the wheel only scrubs the camera; past the last stage
    // the page must keep moving so the responsible-close band and the site
    // footer below the world stay reachable by an ordinary scroll.
    const atJourneyEnd = progressRef.current >= 0.999;
    const atJourneyStart = progressRef.current <= 0.001;
    if ((atJourneyEnd && event.deltaY > 0) || (atJourneyStart && event.deltaY < 0)) return;
    event.preventDefault();
    if (Math.abs(event.deltaY) < 1.5 || Math.abs(event.deltaY) <= Math.abs(event.deltaX)) return;
    goProgress(progressRef.current + event.deltaY * WHEEL_STEP);
  };
  const pointerDown = (event: PointerEvent<HTMLDivElement>) => {
    if (staticMode) return;
    if (isCameraTarget(event.target as HTMLElement)) return;
    pointer.current = { x: event.clientX, y: event.clientY, start: progressRef.current };
    event.currentTarget.setPointerCapture(event.pointerId);
  };
  const pointerMove = (event: PointerEvent<HTMLDivElement>) => {
    if (staticMode) return;
    if (!pointer.current) return;
    const dy = pointer.current.y - event.clientY;
    goProgress(pointer.current.start + dy / DRAG_RANGE);
  };

  const filteredFixtures = useMemo(() => {
    const q = query.trim().toLowerCase();
    return displayWriteups
      .filter((fixture) => {
        const slotMatches = slot === "all" || fixture.windowSlot === slot;
        const queryMatches =
          !q ||
          `${fixture.matchup} ${fixture.schemeMatchup.coverageShell}`
            .toLowerCase()
            .includes(q);
        return slotMatches && queryMatches;
      })
      .slice()
      .sort((a, b) =>
        sort === "matchup"
          ? a.matchup.localeCompare(b.matchup)
          : Date.parse(a.kickoff) - Date.parse(b.kickoff),
      );
  }, [displayWriteups, query, slot, sort]);

  const headline = displayWriteups[0];

  return (
    <section
      ref={rootRef}
      id="redline-world"
      data-testid="redline-world"
      aria-label="RedZone field view and slate packs"
      className={`gse-world stage-active-${stage}${staticMode ? " is-static" : ""}`}
      style={{ "--scrub": initialProgress.toFixed(4) } as CSSProperties}
    >
      <span id="revenue-pillars" className="sr-only" />
      <span id="pack-cards" className="sr-only" />
      <span id="slate-dossiers" className="sr-only" />
      <div
        className="world-viewport"
        onWheel={wheel}
        onPointerDown={pointerDown}
        onPointerMove={pointerMove}
        onPointerUp={() => { pointer.current = null; }}
        onPointerCancel={() => { pointer.current = null; }}
        aria-label="Scroll or drag across the field; the field camera follows your movement."
      >
        <div className="world-photograph" aria-hidden="true" />
        <section className="stage-plate" aria-label="The field">
          {/* Layer 1: Dark NFL Stadium Turf & Glowing Orange Goalposts */}
          <div className="plate-camera" ref={cameraRef} aria-hidden="true" />
          {/* Layer 2: Stadium Tunnel Mouth that dolly-zooms open as you scroll onto the turf */}
          <div className="plate-tunnel" ref={tunnelRef} aria-hidden="true" />
          {/* Layer 3: Subtle Broadcast Scrimmage & Yard-Line Laser HUD */}
          <div className="plate-hud" aria-hidden="true">
            <div className="hud-line hud-ltg"><span>LINE TO GAIN · 40</span></div>
            <div className="hud-line hud-los"><span>LINE OF SCRIMMAGE · 50</span></div>
          </div>

          <div className="plate-copy plate-a" data-active={stage === 0} data-no-camera>
            <p className="plate-kicker">REDZONE · {activeSlate.slateLabel.toUpperCase()} NFL DESK · {activeSlate.matchupsSummary}</p>
            <h1>Leave the noise.<br /><em>Enter the field.</em></h1>
            <p>
              Plain-English NFL picks, player props, Same-Game Parlays, and Sunday DraftKings DFS cores - all in one unified board.
            </p>
            <div className="plate-actions">
              <button type="button" className="plate-go" onClick={() => goProgress(0.5)}>Enter the field -&gt;</button>
              {checkoutEnabled ? (
                <a
                  href="/api/packages/checkout?packageSlug=sunday-full-slate-pack&creditBack=true"
                  className="plate-ghost"
                  onClick={() => {
                    capturePostHogCtaClick({
                      surface: "redline_plate_a",
                      cta_id: "credit_back_sunday_39",
                      destination: "/api/packages/checkout?packageSlug=sunday-full-slate-pack&creditBack=true",
                      variant: "credit-back",
                    });
                    capturePostHogEvent("checkout_cta_clicked", {
                      surface: "redline_plate_a",
                      package_slug: "sunday-full-slate-pack",
                      plan: "credit-back",
                      cta_label: "credit_back_sunday_39",
                    });
                  }}
                >
                  Credit-Back Sunday · $39
                </a>
              ) : (
                <>
                  <TrackedCheckoutLink
                    href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
                    surface="redline_plate_a"
                    packageSlug="season-membership"
                    packageName="GSE Pro Founding"
                    plan="founding-monthly"
                    price={39}
                    ctaLabel="pro_founding_39_mo_pass_day"
                    className="plate-ghost"
                  >
                    Pro tools - $39/mo
                  </TrackedCheckoutLink>
                  <a
                    href={FREE_WAR_ROOM_WHOP_URL}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="plate-ghost"
                    onClick={() => {
                      capturePostHogCtaClick({
                        surface: "redline_plate_a",
                        cta_id: "start_free_war_room",
                        destination: FREE_WAR_ROOM_WHOP_URL,
                        variant: "free",
                      });
                      capturePostHogEvent("free_war_room_clicked", {
                        surface: "redline_plate_a",
                        package_slug: "free-war-room",
                        plan: "free",
                        cta_label: "start_free_war_room",
                      });
                    }}
                  >
                    Start Free · $0 War Room
                  </a>
                </>
              )}
              <Link
                href="/packages"
                className="plate-ghost"
                onClick={() => {
                  capturePostHogCtaClick({
                    surface: "redline_plate_a",
                    cta_id: "all_slate_packs",
                    destination: "/packages",
                    variant: "ghost",
                  });
                  capturePostHogEvent("packages_funnel_clicked", {
                    surface: "redline_plate_a",
                    cta_label: "all_slate_packs",
                  });
                  capturePostHogEvent("checkout_cta_clicked", {
                    surface: "redline_plate_a",
                    cta_label: "all_slate_packs",
                    destination: "/packages",
                  });
                }}
              >
                All Slate Packs -&gt;
              </Link>
            </div>
            <div className="world-fast-doors" data-testid="world-fast-doors" aria-label="Direct 1-click platform doors">
              <Link href="/ev" className="preview-chip preview-chip-accent">Live Price Gaps</Link>
              <Link href="/picks" className="preview-chip">Tonight&apos;s Picks</Link>
              <Link href="/fantasy/dfs" className="preview-chip">NFL DFS</Link>
              <Link href="/fantasy/nba" className="preview-chip">NBA Board</Link>
              <Link href="/weather" className="preview-chip">Stadium Weather</Link>
              <Link href="/record" className="preview-chip">Public Record</Link>
            </div>
          </div>

          <div className="plate-copy plate-b" data-active={stage === 1} data-no-camera>
            <p className="plate-kicker">LINE OF SCRIMMAGE · {slateWindowLine}</p>
            <h2>{headline?.matchup ?? activeSlate.slateLabel}</h2>
            <p>{headline ? sanitizePlainFootballText(headline.schemeMatchup.coverageShell) : "Official game calls, player props, Same-Game Parlays, and optimal DFS lineups."}</p>
            <div className="scrimmage-rule"><span>LINE OF SCRIMMAGE</span><b /></div>
            <div
              data-testid="free-matchup-game-environment-analytics"
              style={{
                marginTop: 14,
                marginBottom: 14,
                padding: "12px 14px",
                borderRadius: 10,
                border: "1px solid rgba(255,77,46,0.28)",
                background: "rgba(12,14,18,0.82)",
              }}
            >
              <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: "0.14em", textTransform: "uppercase", color: "#FF4D2E", marginBottom: 8 }}>
                Free Matchup &amp; Game-Environment Analytics · {activeSlate.slateLabel}
              </div>
              <span className="sr-only">Free Matchup &amp; Game-Environment Analytics: {activeSlate.matchupsSummary}</span>
              <div style={{ display: "grid", gap: 6, fontSize: 12, color: "#EDE8E0" }}>
                {freeAnalytics.map((row) => (
                  <div key={row.metric} style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                    <strong style={{ color: "#FFFFFF" }}>{row.metric}:</strong>
                    <span style={{ color: "#C4BFB6" }}>{row.breakdown}</span>
                  </div>
                ))}
              </div>
            </div>
            <div className="plate-actions">
              {headline && <button type="button" className="plate-ghost" onClick={() => openFixture(headline)}>Read matchup</button>}
              <button type="button" className="plate-ghost" onClick={() => setPanel("slate")}>View sealed board</button>
              <button type="button" className="plate-go" onClick={() => goProgress(1)}>Choose a pack →</button>
            </div>
          </div>

          <div className="overhead-board plate-c" data-active={stage === 2} data-no-camera>
            <div className="overhead-header">
              <div>
                <p className="plate-kicker">PUBLIC LEDGER {LEDGER_LINE} - {activeSlate.slateLabel.toUpperCase()}</p>
                <h2>Choose your plan.</h2>
                <p className="plate-deck">{activeSlate.slateLabel} ({activeSlate.matchupsSummary}) - Pro Founding live now ($39/mo) or choose a single-slate pack below.</p>
              </div>
              <div className="overhead-quick-links">
                <TrackedCheckoutLink
                  href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
                  surface="redline_plate_c"
                  packageSlug="season-membership"
                  packageName="GSE Pro Founding"
                  plan="founding-monthly"
                  price={39}
                  ctaLabel="pro_founding_39_mo"
                  className="plate-primary-cta"
                >
                  GSE Pro Founding · $39/mo -&gt;
                </TrackedCheckoutLink>
                <Link
                  href="/packages#sunday-full-slate-pack"
                  className="plate-ghost"
                  onClick={() => {
                    capturePostHogCtaClick({
                      surface: "redline_plate_c",
                      cta_id: "full_pack_catalog",
                      destination: "/packages#sunday-full-slate-pack",
                      variant: "ghost",
                    });
                    capturePostHogEvent("packages_funnel_clicked", {
                      surface: "redline_plate_c",
                      cta_label: "full_pack_catalog",
                    });
                    capturePostHogEvent("checkout_cta_clicked", {
                      surface: "redline_plate_c",
                      cta_label: "full_pack_catalog",
                      destination: "/packages#sunday-full-slate-pack",
                    });
                  }}
                >
                  Full Pack Catalog -&gt;
                </Link>
                {checkoutEnabled ? (
                  <TrackedCheckoutLink
                    href="/api/packages/checkout?packageSlug=sunday-full-slate-pack&creditBack=true"
                    surface="redline_plate_c"
                    packageSlug="sunday-full-slate-pack"
                    packageName="Sunday Credit-Back Slate"
                    plan="credit-back"
                    price={39}
                    ctaLabel="credit_back_sunday_39"
                    className="plate-secondary-cta"
                  >
                    Sunday Credit-Back · $39
                  </TrackedCheckoutLink>
                ) : (
                  <TrackedCheckoutLink
                    href={FREE_WAR_ROOM_WHOP_URL}
                    target="_blank"
                    rel="noopener noreferrer"
                    eventName="free_war_room_clicked"
                    surface="redline_plate_c"
                    packageSlug="free-war-room"
                    packageName="Free Whop War Room"
                    plan="free"
                    ctaLabel="start_free_war_room"
                    className="plate-secondary-cta"
                  >
                    Start Free · $0 War Room
                  </TrackedCheckoutLink>
                )}
              </div>
            </div>
            <div className="gate-row" data-testid="tonight-whop-fast-doors">
              {activePacks.map((pack, index) => (
                <button
                  key={pack.slug}
                  type="button"
                  className={`real-gate${index === 0 ? " featured-gate" : ""}${selectedSlug === pack.slug ? " selected" : ""}`}
                  onClick={() => openPurchase(pack)}
                >
                  <small>{pack.badge ?? "ACTIVE SLATE PACK"}</small>
                  <strong>{pack.title.split("(")[0]?.trim()}</strong>
                  <span className="gate-sub">{pack.subtitle}</span>
                  <span className="gate-footer">
                    <b>{price(pack)}</b>
                    <span className="gate-review">Review -&gt;</span>
                  </span>
                </button>
              ))}
            </div>
            <div className="world-preview-links">
              <button type="button" className="preview-chip" onClick={() => setPanel("dfs")}>Preview DFS Lineups &amp; Pool</button>
              <button type="button" className="preview-chip" onClick={() => setPanel("slate")}>Preview Sealed Calls &amp; Props</button>
              <button type="button" className="preview-chip" onClick={() => setPanel("board")}>Browse {activeSlate.slateLabel} Matchups{displayWriteups.length > 0 ? ` (${displayWriteups.length})` : ""}</button>
              <Link href="/ev" className="preview-chip preview-chip-accent">Open Live Price Gaps -&gt;</Link>
              <Link href="/picks" className="preview-chip">Tonight&apos;s Picks</Link>
              <Link href="/fantasy/nba" className="preview-chip">NBA Board</Link>
              <Link href="/weather" className="preview-chip">Stadium Weather</Link>
              <Link href="/record" className="preview-chip">Public Record</Link>
            </div>
            <div className="sideline">
              {displayWriteups.slice(0, 6).map((fixture) => (
                <button key={fixture.id} type="button" onClick={() => openFixture(fixture)}>{fixture.matchup}</button>
              ))}
            </div>
          </div>
        </section>

        <div className="world-camera" ref={worldCameraRef} aria-hidden="true" style={{ transform: cameraTransformAt(initialProgress) }}>
          <div className={`world-stage stage-${stage}`} aria-hidden="true">
            <div className="tunnel-shell" aria-hidden="true">
              <div className="tunnel-side-mark">
                GALAXY SPORTS EDGE <b>·</b> REDZONE LEDGER
              </div>
            </div>
            <div className="field-plane" aria-hidden="true">
              <div className="endzone endzone-far">REDZONE LEDGER</div>
              <div className="midfield-mark">GSE</div>
              <div className="endzone endzone-near">CHOOSE YOUR PACK</div>
            </div>
          </div>
        </div>

        <header className="world-header">
          <div className="world-header-left">
            <BrandLockup kinetic={false} />
            <nav className="world-header-nav" aria-label="Primary field navigation">
              <Link href="/ev">PRICE GAPS</Link>
              <Link href="/picks">PICKS</Link>
              <Link href="/fantasy/dfs">DFS</Link>
              <Link href="/weather">WEATHER</Link>
              <Link href="/record">RECORD</Link>
              <Link href="/pricing">PRICING</Link>
            </nav>
          </div>
          <div className="world-header-right">
            <div className="header-state">
              <span className="live-dot" /> LEDGER: {LEDGER_LINE}
            </div>
            <NavAuthClient compact />
          </div>
        </header>

        <div className="world-controls" data-no-camera>
          <button
            type="button"
            className={`stage-pill${stage === 0 ? " active" : ""}`}
            onClick={() => goProgress(0)}
          >
            TUNNEL
          </button>
          <button
            type="button"
            className={`stage-pill${stage === 1 ? " active" : ""}`}
            onClick={() => goProgress(0.5)}
          >
            SCRIMMAGE
          </button>
          <button
            type="button"
            className={`stage-pill${stage === 2 ? " active" : ""}`}
            onClick={() => goProgress(1)}
          >
            PACKS
          </button>
          <label className="journey-slider">
            <span className="sr-only">Field camera position</span>
            <input
              ref={sliderRef}
              aria-label="Field camera position"
              type="range"
              min="0"
              max="1"
              step="0.001"
              defaultValue={initialProgress}
              onChange={(event) => setScrub(Number(event.target.value))}
            />
          </label>
          <button type="button" className="reset-camera" onClick={() => goProgress(0)}>
            RESET <span>↺</span>
          </button>
        </div>

        <div className="world-hint" aria-hidden="true">
          {staticMode ? "FIELD HELD STILL · MOTION REDUCED" : "SCROLL OR DRAG SMOOTHLY THROUGH THE FIELD"}
        </div>
        <div className="touch-controls" data-no-camera>
          <button type="button" aria-label="Move the field back" onClick={() => goProgress(progressRef.current - 0.5)}>−</button>
          <span>FIELD</span>
          <button type="button" aria-label="Move the field forward" onClick={() => goProgress(progressRef.current + 0.5)}>+</button>
        </div>
        <button
          type="button"
          className="motion-toggle"
          data-no-camera
          onClick={() => setUserStatic((value) => !value)}
          aria-pressed={staticMode}
          aria-label={staticMode ? "Switch to interactive 3D motion view" : "Switch to static reduced-motion view"}
        >
          {staticMode ? "STATIC VIEW" : "MOTION VIEW"} <span>{staticMode ? "●" : "○"}</span>
        </button>

        {panel === "packs" && (
          <PanelFrame eyebrow="Galaxy Sports Edge - Plans & Packs" title="Choose your pack" close={closePanel} className="pack-panel">
            <p className="panel-intro">Unified {activeSlate.slateLabel} offers: $29 Sunday Full-Slate Standard, $39 Credit-Back Sunday Slate, $39/mo Pro Founding, $79/mo Elite + DFS, and $149 Rest-of-Season.</p>
            <div className="edition-list">
              {activePacks.map((pack, index) => (
                <div className={`edition-row${selectedSlug === pack.slug ? " selected" : ""}`} key={pack.slug}>
                  <span className="edition-id">0{index + 1}</span>
                  <div className="edition-copy">
                    <strong>{pack.title}</strong>
                    <span>{pack.description}</span>
                    <small>{packScope(pack)}</small>
                  </div>
                  <div className="edition-price"><b>{price(pack)}</b><small>ONE TIME</small></div>
                  <button type="button" className="panel-action" onClick={() => openPurchase(pack)}>REVIEW <span>→</span></button>
                </div>
              ))}
            </div>
          </PanelFrame>
        )}

        {panel === "dfs" && (
          <PanelFrame eyebrow="Galaxy Sports Edge - DraftKings DFS" title={`${activeSlate.slateLabel} DFS Lineups`} close={closePanel} className="dfs-panel">
            <p className="panel-intro">
              Included in GSE Pro ($39/mo) and Elite ($79/mo): {activeSlate.slateLabel} ({activeSlate.matchupsSummary}) Cash High-Floor &amp; GPP Stack optimal lineups plus injury replacement notes.
            </p>

            <h3 className="sub-heading">Free {activeSlate.slateLabel} Matchup Environment Setup</h3>
            <div className="fixture-list">
              <div className="fixture-row">
                <span className="fixture-week">WK {activeSlate.week}</span>
                <div className="fixture-match">{activeSlate.matchupsSummary} <small>{activeSlate.slateLabel} Slate &amp; Primetime</small></div>
                <span className="fixture-angle">Indoor pace splits, early-down pass rates, trench pressure differentials, and active inactive pivots shape our {activeSlate.slateLabel} optimal lineups. Official cash and GPP builds unlock below.</span>
              </div>
            </div>

            <div className="email-capture-gate">
              <div className="email-capture-title">Instant DFS Leverage Sheet</div>
              <p id="dfs-email-capture-desc" className="email-capture-desc">
                Enter your email to receive our weekly free DFS cash-game blueprint &amp; injury replacement notes.
              </p>
              {!emailCaptured ? (
                <>
                  <form onSubmit={handleEmailSubmit} className="email-capture-form">
                    <label htmlFor="dfs-email-capture-input" className="email-capture-label">
                      Email address
                    </label>
                    <input
                      id="dfs-email-capture-input"
                      type="email"
                      value={emailInput}
                      onChange={(e) => setEmailInput(e.target.value)}
                      placeholder="your.email@domain.com"
                      aria-describedby={
                        emailMsg
                          ? "dfs-email-capture-desc dfs-email-capture-error"
                          : "dfs-email-capture-desc"
                      }
                      required
                      className="email-capture-input"
                    />
                    <button type="submit" disabled={emailLoading} className="email-capture-btn">
                      {emailLoading ? "Unlocking…" : "Get Free Sheet →"}
                    </button>
                  </form>
                  {emailMsg && (
                    <p
                      id="dfs-email-capture-error"
                      role="alert"
                      style={{ color: "#FF4D2E", fontWeight: 700, marginTop: 10 }}
                    >
                      {emailMsg}
                    </p>
                  )}
                </>
              ) : (
                <p role="status" style={{ color: "#FF4D2E", fontWeight: 700, marginTop: 10 }}>{emailMsg}</p>
              )}
            </div>

            <div className="locked-card-wrapper">
              <div className="locked-blur-item">
                <div className="dfs-lineup-grid">
                  <div className="dfs-box">
                    <span className="dfs-tag">OPTIMAL LINEUP #1 · CASH HIGH-FLOOR ($49,900 · [LOCKED  -  VIP ACCESS])</span>
                    <ul>
                      <li><b>QB</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                      <li><b>RB1</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                      <li><b>RB2</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                      <li><b>WR1</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                      <li><b>WR2</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                      <li><b>WR3</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                      <li><b>TE</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                      <li><b>FLEX</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                      <li><b>DST</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                    </ul>
                  </div>
                  <div className="dfs-box">
                    <span className="dfs-tag">OPTIMAL LINEUP #2 · GPP TOURNAMENT ($50,000 · [LOCKED  -  VIP ACCESS])</span>
                    <ul>
                      <li><b>QB</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                      <li><b>RB1</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                      <li><b>RB2</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                      <li><b>WR1</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                      <li><b>WR2</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                      <li><b>WR3</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                      <li><b>TE</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                      <li><b>FLEX</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                      <li><b>DST</b> [LOCKED  -  PRO ACCESS · UNLOCK DFS PACK]</li>
                    </ul>
                  </div>
                </div>
                <h3 className="sub-heading">14-Player Core Pool Preview (Locked Until Unlock)</h3>
                <div className="fixture-list">
                  {DFS_CORE_POOL.slice(0, 2).map((row) => (
                    <div className="fixture-row" key={row.player}>
                      <span className="fixture-week">{row.pos}</span>
                      <div className="fixture-match">[LOCKED  -  PRO ACCESS · UNLOCK DFS PACK] <small>{row.sal}</small></div>
                      <span className="fixture-angle">Locked position core play &amp; matchup leverage note</span>
                    </div>
                  ))}
                </div>
              </div>
              <div className="locked-paywall-modal">
                <h4>Unlocked with Pro &amp; DFS Access</h4>
                <p>
                  2 {activeSlate.slateLabel} Sunday Optimal Lineups (Cash High-Floor &amp; GPP Tournament Stack) plus SNF/MNF Primetime builds and full 14-player core allocations.
                </p>
                <TrackedCheckoutLink
                  href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
                  surface="redline_dfs_panel"
                  packageSlug="season-membership"
                  packageName="GSE Pro Founding"
                  plan="founding-monthly"
                  price={39}
                  ctaLabel="unlock_pro_dfs_tools_39"
                  className="unlock-action-btn"
                  style={{ display: "inline-block", textDecoration: "none" }}
                >
                  Unlock Pro &amp; DFS Tools - $39/mo -&gt;
                </TrackedCheckoutLink>
              </div>
            </div>
          </PanelFrame>
        )}

        {panel === "slate" && (
          <PanelFrame eyebrow={`Galaxy Picks Board - ${LEDGER_LINE}`} title={`${activeSlate.slateLabel} Sealed Board & Matchup Breakdown`} close={closePanel} className="slate-panel">
            <h3 className="sub-heading">Free Matchup &amp; Game-Environment Analytics · {activeSlate.slateLabel}</h3>
            <div className="table-scroll" data-testid="slate-free-game-environment-analytics" style={{ marginBottom: 20 }}>
              <table className="world-table">
                <caption>{activeSlate.slateLabel} game-environment and trench tendencies.</caption>
                <thead>
                  <tr>
                    <th scope="col">{activeSlate.slateLabel.toUpperCase()} MATCHUP</th>
                    <th scope="col">GAME-ENVIRONMENT &amp; TRENCH BREAKDOWN</th>
                  </tr>
                </thead>
                <tbody>
                  {freeAnalytics.map((row) => (
                    <tr key={row.metric}>
                      <th scope="row">{row.metric}</th>
                      <td>{row.breakdown}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="email-capture-gate">
              <div className="email-capture-title">Get Daily Trench &amp; Injury Matchup Notes</div>
              <p id="slate-email-capture-desc" className="email-capture-desc">
                Enter your email for weekly offensive/defensive line protection notes and active injury updates before kickoff.
              </p>
              {!emailCaptured ? (
                <>
                  <form onSubmit={handleEmailSubmit} className="email-capture-form">
                    <label htmlFor="slate-email-capture-input" className="email-capture-label">
                      Email address
                    </label>
                    <input
                      id="slate-email-capture-input"
                      type="email"
                      value={emailInput}
                      onChange={(e) => setEmailInput(e.target.value)}
                      placeholder="your.email@domain.com"
                      aria-describedby={
                        emailMsg
                          ? "slate-email-capture-desc slate-email-capture-error"
                          : "slate-email-capture-desc"
                      }
                      required
                      className="email-capture-input"
                    />
                    <button type="submit" disabled={emailLoading} className="email-capture-btn">
                      {emailLoading ? "Unlocking…" : "Get Matchup Notes →"}
                    </button>
                  </form>
                  {emailMsg && (
                    <p
                      id="slate-email-capture-error"
                      role="alert"
                      style={{ color: "#FF4D2E", fontWeight: 700, marginTop: 10 }}
                    >
                      {emailMsg}
                    </p>
                  )}
                </>
              ) : (
                <p role="status" style={{ color: "#FF4D2E", fontWeight: 700, marginTop: 10 }}>{emailMsg}</p>
              )}
            </div>

            <div className="locked-card-wrapper">
              <div className="locked-blur-item">
                <h3 className="sub-heading">Sealed {activeSlate.slateLabel} Main-Line Calls</h3>
                <div className="fixture-list">
                  {sealedMainCalls.map((c) => (
                    <div className="fixture-row" key={`${c.matchup}-${c.selection}`}>
                      <span className="fixture-week">{c.conf}</span>
                      <div className="fixture-match">{c.matchup} · {c.selection}</div>
                      <span className="fixture-angle">{c.market}</span>
                    </div>
                  ))}
                </div>

                <h3 className="sub-heading" style={{ marginTop: 24 }}>Sealed {activeSlate.slateLabel} Player Props</h3>
                <div className="fixture-list">
                  {sealedProps.map((p) => (
                    <div className="fixture-row" key={`${p.matchup}-${p.player}`}>
                      <span className="fixture-week">{p.conf}</span>
                      <div className="fixture-match">{p.player} <small>{p.matchup}</small> · {p.prop}</div>
                      <span className="fixture-angle">PROP</span>
                    </div>
                  ))}
                </div>

                <h3 className="sub-heading" style={{ marginTop: 24 }}>Sealed {activeSlate.slateLabel} Correlated Same-Game Parlays</h3>
                <div className="fixture-list">
                  {sealedSgps.slice(0, 3).map((s) => (
                    <div className="fixture-row" key={s.matchup}>
                      <span className="fixture-week">{s.matchup}</span>
                      <div className="fixture-match">{s.legs}</div>
                      <span className="fixture-angle">{s.odds}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="locked-paywall-modal">
                <h4>Official Sealed Board</h4>
                <p>
                  Every graded play and pass is sealed in the public ledger at <Link href="/record">/record</Link> - unlock {activeSlate.slateLabel} ({activeSlate.matchupsSummary}) sides, totals, player props, and correlated 2-leg parlays when pre-game verification checks clear.
                </p>
                <TrackedCheckoutLink
                  href="/packages#sunday-full-slate-pack"
                  surface="redline_sealed_modal"
                  ctaLabel="redline_open_active_slate_packs"
                  className="unlock-action-btn"
                  style={{ display: "inline-block", textDecoration: "none" }}
                >
                  Open Active Slate Packs -&gt;
                </TrackedCheckoutLink>
              </div>
            </div>
          </PanelFrame>
        )}

        {panel === "compare" && (
          <PanelFrame eyebrow="Side by side · current packs" title="Compare packs" close={closePanel} className="compare-panel">
            <div className="table-scroll" data-no-camera>
              <table className="world-table">
                <caption>Choose the amount of slate coverage you want.</caption>
                <thead><tr><th scope="col">PACK</th><th scope="col">SCOPE</th><th scope="col">PRICE</th><th scope="col"><span className="sr-only">Select</span></th></tr></thead>
                <tbody>
                  {activePacks.map((pack, index) => (
                    <tr key={pack.slug}>
                      <th scope="row"><span className="table-id">0{index + 1}</span>{pack.title}</th>
                      <td>{packScope(pack)}</td>
                      <td className="table-price">{price(pack)}</td>
                      <td><button type="button" className="table-button" onClick={() => openPurchase(pack)}>Review</button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </PanelFrame>
        )}

        {panel === "purchase" && selectedPack && (
          <PanelFrame eyebrow="Whop checkout · receipt unlock" title="Review your pack" close={closePanel} className="purchase-panel">
            <PaywallRevealCard pkg={selectedPack} teasers={[]} featured ctaTone="solid" checkoutEnabled={checkoutEnabled} />
          </PanelFrame>
        )}

        {panel === "detail" && selectedFixture && (
          <PanelFrame
            eyebrow={formatWindowSlotLabel(selectedFixture.windowSlot, selectedFixture.matchup, selectedFixture.kickoff)}
            title={selectedFixture.matchup}
            close={() => setPanel("board")}
            className="detail-panel"
          >
            <div className="detail-focus">Matchup Film &amp; Trench Breakdown</div>
            <p className="fixture-copy">{sanitizePlainFootballText(selectedFixture.schemeMatchup.coverageShell)}</p>
            <p className="fixture-copy mt-4">{sanitizePlainFootballText(selectedFixture.paceOfPlay.notes)}</p>
            <p className="panel-footnote">Official spread, total, props, and parlays unlock inside Galaxy Sports Edge packs.</p>
            <div className="detail-nav">
              <button type="button" className="subtle-action" onClick={() => setPanel("board")}>Back to all matchups</button>
              <button type="button" className="plate-go" onClick={() => setPanel("packs")}>Unlock Pack →</button>
            </div>
          </PanelFrame>
        )}

        {panel === "board" && (
          <PanelFrame eyebrow={`${activeSlate.slateLabel} · Matchup Previews & Film Breakdown`} title="The field board" close={closePanel} className="board-panel">
            <div className="board-controls" data-no-camera>
              <label>SEARCH MATCHUPS<input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Team or coverage angle" /></label>
              <label>SLATE<select value={slot} onChange={(event) => setSlot(event.target.value)}><option value="all">All slates</option>{Array.from(new Set(displayWriteups.map((fixture) => fixture.windowSlot))).map((windowSlot) => <option key={windowSlot} value={windowSlot}>{formatWindowSlotLabel(windowSlot)}</option>)}</select></label>
              <label>SORT<select value={sort} onChange={(event) => setSort(event.target.value as "kickoff" | "matchup")}><option value="kickoff">Kickoff</option><option value="matchup">Matchup A-Z</option></select></label>
              <span className="board-count" aria-live="polite">{filteredFixtures.length} / {displayWriteups.length}</span>
            </div>
            <div className="fixture-list" data-no-camera role="region" aria-label="Upcoming matchups">
              {filteredFixtures.map((fixture) => (
                <div className="fixture-row" key={fixture.id}>
                  <span className="fixture-week">{formatWindowSlotLabel(fixture.windowSlot, fixture.matchup, fixture.kickoff)}</span>
                  <div className="fixture-match">{fixture.matchup}</div>
                  <span className="fixture-angle">{sanitizePlainFootballText(fixture.schemeMatchup.coverageShell)}</span>
                  <button type="button" className="view-fixture" onClick={() => openFixture(fixture)}>VIEW <span>→</span></button>
                </div>
              ))}
              {!filteredFixtures.length && (
                <div className="board-empty"><strong>No matchup in this cut.</strong><span>Clear the search or slate filter.</span><button type="button" onClick={() => { setQuery(""); setSlot("all"); }}>CLEAR FILTERS</button></div>
              )}
            </div>
          </PanelFrame>
        )}
      </div>
    </section>
  );
}
