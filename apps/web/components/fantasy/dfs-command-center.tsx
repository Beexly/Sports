"use client";

import React, { useCallback, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { TrackedCheckoutLink } from "@/components/analytics/tracked-checkout-link";
import type { DfsPreviewCandidate, DfsPreviewEntry } from "@/lib/fantasy/dfs-preview";
import { parseDkCsv } from "@/lib/fantasy/dk-import";
import { buildDkUploadCsv } from "@/lib/fantasy/dk-csv-export";
import { EntityResolver } from "@/lib/fantasy/entity-resolver";
import { SALARY_CAP } from "@/lib/fantasy/dfs-slate";
import { getPositionBadgeClass } from "@/lib/ui/position-colors";
import {
  DfsPoolGrid,
  type DfsCommandPlayer,
  type PlayerAdjustment,
} from "@/components/fantasy/dfs-pool-grid";
import {
  DfsSimOptimizerDrawer,
  type SimDrawerSlot,
} from "@/components/fantasy/dfs-sim-optimizer-drawer";
import { LineupDoctorPanel } from "@/components/fantasy/lineup-doctor-panel";

export interface SlateCompetition {
  readonly competitionId: number;
  readonly name: string;
  readonly startTime: string;
}

export interface SlateMeta {
  readonly draftGroupId: number;
  readonly slateLabel: string;
  readonly gameType: string;
  readonly gameCount: number;
  readonly startDateEst: string;
  readonly contestCount: number;
  readonly uniquePlayersCount: number;
  readonly competitions: readonly SlateCompetition[];
}

export interface GameOddsMeta {
  readonly matchup: string;
  readonly homeTeam: string;
  readonly awayTeam: string;
  readonly kickoffUtc: string;
  readonly status: string;
  readonly spread: number;
  readonly overUnder: number;
  readonly homeImpliedPts: number;
  readonly awayImpliedPts: number;
  readonly isIndoor: boolean;
  readonly venue: string;
}

const EMPTY_SLATE_META: SlateMeta = {
  draftGroupId: 157298,
  slateLabel: "(Main Classic)",
  gameType: "Classic",
  gameCount: 0,
  startDateEst: "",
  contestCount: 0,
  uniquePlayersCount: 0,
  competitions: [],
};

type SlateFilterTab = "all" | "classic" | "showdown" | "afternoon" | "primetime";

const CLASSIC_BUILDER_SLOTS = [
  "QB",
  "RB",
  "RB",
  "WR",
  "WR",
  "WR",
  "TE",
  "FLEX",
  "DST",
] as const;

const SHOWDOWN_BUILDER_SLOTS = [
  "CPT",
  "FLEX",
  "FLEX",
  "FLEX",
  "FLEX",
  "FLEX",
] as const;

function formatFreshness(generatedUtc: string): string {
  const ts = Date.parse(generatedUtc);
  if (!Number.isFinite(ts)) return "Week 13 Live Snapshot";
  const mins = Math.max(1, Math.round((Date.now() - ts) / 60000));
  if (mins < 60) return `Updated ${mins} mins ago`;
  const hrs = Math.round(mins / 60);
  if (hrs < 48) return `Updated ${hrs}h ago`;
  return `Synced ${generatedUtc.slice(0, 10)}`;
}

function formatKickoffShort(iso: string): string {
  const ts = Date.parse(iso);
  if (!Number.isFinite(ts)) return "TBD";
  const d = new Date(ts);
  const day = d.toLocaleDateString("en-US", { weekday: "short", timeZone: "America/New_York" });
  const tm = d.toLocaleTimeString("en-US", {
    hour: "numeric",
    minute: "2-digit",
    timeZone: "America/New_York",
  });
  return `${day} ${tm} ET`;
}

function isSlotEligible(slotName: string, player: DfsCommandPlayer): boolean {
  if (slotName === "CPT") return ["QB", "RB", "WR", "TE", "DST"].includes(player.pos);
  if (slotName === "FLEX") return player.pos === "RB" || player.pos === "WR" || player.pos === "TE";
  return player.pos === slotName;
}

export function DfsCommandCenter({
  canUseFullPortfolio,
  season = 2026,
  week = 13,
  generatedUtc = "",
  slates = [],
  games = [],
  midTierPreview = [],
  fullPoolPlayers = [],
}: {
  readonly canUseFullPortfolio: boolean;
  readonly season?: number;
  readonly week?: number;
  readonly generatedUtc?: string;
  readonly slates?: readonly SlateMeta[];
  readonly games?: readonly GameOddsMeta[];
  readonly midTierPreview?: readonly DfsPreviewEntry<DfsPreviewCandidate>[];
  readonly fullPoolPlayers?: readonly DfsCommandPlayer[];
}) {
  const basePlayers = useMemo(
    () => (canUseFullPortfolio ? fullPoolPlayers : []),
    [canUseFullPortfolio, fullPoolPlayers],
  );

  const [siteSource, setSiteSource] = useState<"dk" | "csv">("dk");
  const [slateTab, setSlateTab] = useState<SlateFilterTab>("all");
  const [activeDgId, setActiveDgId] = useState<number>(
    () => slates.find((s) => s.draftGroupId === 157298)?.draftGroupId ?? slates[0]?.draftGroupId ?? 157298,
  );
  const [selectedGameTeam, setSelectedGameTeam] = useState<string | null>(null);
  const [activeSlotFilter, setActiveSlotFilter] = useState<string | null>(null);
  const [selectedSlotIdx, setSelectedSlotIdx] = useState<number | null>(null);

  const [customPlayers, setCustomPlayers] = useState<DfsCommandPlayer[] | null>(null);
  const [csvText, setCsvText] = useState("");
  const [csvStatus, setCsvStatus] = useState<string | null>(null);
  const csvFileRef = useRef<HTMLInputElement | null>(null);

  const [builderSlots, setBuilderSlots] = useState<(DfsCommandPlayer | null)[]>(() =>
    new Array(9).fill(null),
  );
  const [pinnedIds, setPinnedIds] = useState<Set<string>>(new Set());
  const [excludedIds, setExcludedIds] = useState<Set<string>>(new Set());
  const [likedIds, setLikedIds] = useState<Set<string>>(new Set());
  const [adjustments, setAdjustments] = useState<Record<string, PlayerAdjustment>>({});

  const activeSlateMeta = useMemo(
    () => slates.find((s) => s.draftGroupId === activeDgId) ?? slates[0] ?? EMPTY_SLATE_META,
    [slates, activeDgId],
  );

  const mode: "classic" | "showdown" =
    siteSource === "dk" && activeSlateMeta.gameType.toLowerCase().includes("showdown")
      ? "showdown"
      : "classic";

  const slotLabels = mode === "showdown" ? SHOWDOWN_BUILDER_SLOTS : CLASSIC_BUILDER_SLOTS;

  const filteredSlates = useMemo(() => {
    return slates.filter((s) => {
      if (s.uniquePlayersCount === 0) return false;
      const lbl = s.slateLabel.toLowerCase();
      const isSd = s.gameType.toLowerCase().includes("showdown");
      if (slateTab === "classic") return !isSd;
      if (slateTab === "showdown") return isSd;
      if (slateTab === "afternoon") return !isSd && lbl.includes("afternoon");
      if (slateTab === "primetime") return !isSd && (lbl.includes("primetime") || lbl.includes("sun-mon"));
      return true;
    });
  }, [slates, slateTab]);

  const activePool = useMemo(() => {
    if (siteSource === "csv" && customPlayers) {
      return customPlayers;
    }
    return basePlayers.filter(
      (p) => p.slateIds.includes(activeDgId) || (p.pos === "DST" && p.slateIds.length === 0),
    );
  }, [siteSource, customPlayers, basePlayers, activeDgId]);

  const gameOddsByMatchup = useMemo(() => {
    const map = new Map<string, GameOddsMeta>();
    for (const g of games) {
      map.set(`${g.awayTeam}@${g.homeTeam}`, g);
      map.set(g.matchup.replace(/\s+/g, ""), g);
    }
    return map;
  }, [games]);

  const slateGames = useMemo(() => {
    if (siteSource === "csv") return [];
    const comps = activeSlateMeta.competitions ?? [];
    return comps.map((c) => {
      const key = c.name.replace(/\s+/g, "");
      const odds = gameOddsByMatchup.get(key);
      const parts = c.name.split("@").map((x) => x.trim());
      return {
        name: c.name,
        awayTeam: odds?.awayTeam ?? parts[0] ?? "",
        homeTeam: odds?.homeTeam ?? parts[1] ?? "",
        startTime: odds?.kickoffUtc ?? c.startTime,
        overUnder: odds?.overUnder ?? 44.5,
        awayImplied: odds?.awayImpliedPts ?? 22.0,
        homeImplied: odds?.homeImpliedPts ?? 22.5,
      };
    });
  }, [siteSource, activeSlateMeta, gameOddsByMatchup]);

  const getPlayerSalaryForSlot = useCallback(
    (player: DfsCommandPlayer, slotName: string): number => {
      const dgEntry = player.draftableByDg[String(activeDgId)];
      if (mode === "showdown") {
        if (slotName === "CPT") return dgEntry?.cptSalary ?? player.cptSalary;
        return dgEntry?.salary ?? player.showdownSalary ?? player.salary;
      }
      return dgEntry?.salary ?? player.salary;
    },
    [activeDgId, mode],
  );

  const getPlayerProjForSlot = useCallback(
    (player: DfsCommandPlayer, slotName: string): number => {
      const base = adjustments[player.id]?.proj ?? player.proj;
      return mode === "showdown" && slotName === "CPT" ? Number((base * 1.5).toFixed(1)) : base;
    },
    [adjustments, mode],
  );

  const selectedIds = useMemo(
    () => new Set(builderSlots.filter((p): p is DfsCommandPlayer => Boolean(p)).map((p) => p.id)),
    [builderSlots],
  );

  const builderMetrics = useMemo(() => {
    let usedSalary = 0;
    let filledCount = 0;
    let totalProj = 0;
    let ownSum = 0;
    const inactiveSlots: Array<{ index: number; player: DfsCommandPlayer; slot: string }> = [];

    builderSlots.forEach((p, idx) => {
      if (!p) return;
      const slotName = slotLabels[idx] ?? "FLEX";
      usedSalary += getPlayerSalaryForSlot(p, slotName);
      totalProj += getPlayerProjForSlot(p, slotName);
      ownSum += p.projOwn * 100;
      filledCount += 1;
      if (["O", "IR", "D", "BYE", "TNF"].includes(p.status)) {
        inactiveSlots.push({ index: idx, player: p, slot: slotName });
      }
    });

    const remainingSalary = SALARY_CAP - usedSalary;
    const remainingSlots = Math.max(0, slotLabels.length - filledCount);
    const avgPerRemaining = remainingSlots > 0 ? Math.round(remainingSalary / remainingSlots) : 0;
    return {
      usedSalary,
      remainingSalary,
      remainingSlots,
      avgPerRemaining,
      totalProj: Number(totalProj.toFixed(1)),
      ownSum: Number(ownSum.toFixed(1)),
      filledCount,
      inactiveSlots,
    };
  }, [builderSlots, slotLabels, getPlayerSalaryForSlot, getPlayerProjForSlot]);

  function switchSlate(dgId: number) {
    const nextSlate = slates.find((s) => s.draftGroupId === dgId);
    const nextIsSd = nextSlate?.gameType.toLowerCase().includes("showdown") ?? false;
    setActiveDgId(dgId);
    setSelectedGameTeam(null);
    setActiveSlotFilter(null);
    setSelectedSlotIdx(null);
    setBuilderSlots(new Array(nextIsSd ? 6 : 9).fill(null));
  }

  function handleToggleBuilderPlayer(player: DfsCommandPlayer) {
    const existingIdx = builderSlots.findIndex((s) => s?.id === player.id);
    if (existingIdx >= 0) {
      const next = [...builderSlots];
      next[existingIdx] = null;
      setBuilderSlots(next);
      return;
    }

    // Try selected slot first, then any open eligible slot
    const next = [...builderSlots];
    if (
      selectedSlotIdx !== null &&
      selectedSlotIdx < slotLabels.length &&
      next[selectedSlotIdx] === null &&
      isSlotEligible(slotLabels[selectedSlotIdx]!, player)
    ) {
      next[selectedSlotIdx] = player;
      setBuilderSlots(next);
      return;
    }

    const openIdx = slotLabels.findIndex(
      (label, idx) => next[idx] === null && isSlotEligible(label, player),
    );
    if (openIdx >= 0) {
      next[openIdx] = player;
      setBuilderSlots(next);
    }
  }

  function handleOneClickLateSwapBuilder() {
    if (builderMetrics.inactiveSlots.length === 0) return;
    const next = [...builderSlots];
    const used = new Set(next.filter((p): p is DfsCommandPlayer => Boolean(p)).map((p) => p.id));
    let runningSal = builderMetrics.usedSalary;

    for (const bad of builderMetrics.inactiveSlots) {
      const oldSal = getPlayerSalaryForSlot(bad.player, bad.slot);
      const budget = SALARY_CAP - (runningSal - oldSal);
      const cand = activePool
        .filter((p) => {
          if (used.has(p.id)) return false;
          if (["O", "IR", "D", "BYE", "TNF"].includes(p.status)) return false;
          if (!isSlotEligible(bad.slot, p)) return false;
          const sal = getPlayerSalaryForSlot(p, bad.slot);
          return sal > 0 && sal <= budget && p.proj > 0;
        })
        .sort((a, b) => b.proj - a.proj)[0];

      if (cand) {
        used.delete(bad.player.id);
        used.add(cand.id);
        runningSal = runningSal - oldSal + getPlayerSalaryForSlot(cand, bad.slot);
        next[bad.index] = cand;
      }
    }
    setBuilderSlots(next);
  }

  function handleLoadLineupToBuilder(slots: readonly SimDrawerSlot[]) {
    const byId = new Map(activePool.map((p) => [p.id, p]));
    const next: (DfsCommandPlayer | null)[] = new Array(slotLabels.length).fill(null);
    slots.forEach((s, idx) => {
      if (idx < next.length) {
        next[idx] = byId.get(s.id) ?? null;
      }
    });
    setBuilderSlots(next);
  }

  function handleApplyDoctorNames(names: readonly string[]) {
    const resolver = new EntityResolver(activePool);
    const next: (DfsCommandPlayer | null)[] = new Array(slotLabels.length).fill(null);
    names.forEach((name, idx) => {
      if (idx >= slotLabels.length) return;
      const res = resolver.resolve(name, slotLabels[idx]);
      if (res.entity) {
        next[idx] = res.entity;
      }
    });
    setBuilderSlots(next);
  }

  function handleCustomCsvParse(raw: string) {
    const parsed = parseDkCsv(raw);
    if (parsed.players.length === 0) {
      setCsvStatus(parsed.warnings[0] ?? "Could not parse CSV rows.");
      return;
    }
    const mapped: DfsCommandPlayer[] = parsed.players.map((p, idx) => ({
      id: p.id || `csv_${idx}`,
      playerId: idx + 1,
      playerDkId: idx + 1,
      draftableId: idx + 1,
      draftableByDg: {},
      name: p.name,
      pos: p.pos,
      team: p.team,
      opp: p.opp,
      salary: p.salary,
      showdownSalary: p.salary,
      cptSalary: Math.round(p.salary * 1.5),
      slateIds: [activeDgId],
      status: "S",
      isStarter: true,
      depthRole: p.pos,
      kickoffUtc: "2026-12-06T18:00:00Z",
      impliedPts: 22.0,
      oppImpliedPts: 22.0,
      gameTotal: 44.0,
      vsPosRank: 16,
      matchupTags: ["CSV"],
      fppg: p.proj,
      formL4: p.formL5 ?? null,
      formSzn: p.formL10 ?? null,
      snapPct: null,
      proj: p.proj,
      floor: p.floor,
      median: p.proj,
      p85: Number(((p.proj + p.ceiling) / 2).toFixed(1)),
      p95: p.ceiling,
      ceiling: p.ceiling,
      projOwn: p.own,
      leverage: Number((p.ceiling / (p.own * 100 + 1.5)).toFixed(2)),
    }));
    setCustomPlayers(mapped);
    setSiteSource("csv");
    setBuilderSlots(new Array(9).fill(null));
    setCsvStatus(`Loaded ${mapped.length} players from Custom CSV Import.`);
  }

  function exportBuilderCsv() {
    const filled = builderSlots.filter((p): p is DfsCommandPlayer => Boolean(p));
    if (filled.length === 0) return;
    const csv = buildDkUploadCsv(
      [
        {
          slots: slotLabels.map((slotName, idx) => {
            const p = builderSlots[idx];
            if (!p) return { slot: slotName, name: "" };
            const dgEntry = p.draftableByDg[String(activeDgId)];
            const dkId =
              mode === "showdown" && slotName === "CPT"
                ? dgEntry?.cptDraftableId ?? p.draftableId
                : dgEntry?.draftableId ?? p.draftableId;
            return {
              slot: slotName,
              name: p.name,
              draftableId: dkId || p.playerDkId,
              playerDkId: p.playerDkId,
            };
          }),
        },
      ],
      mode,
    );
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `gse-dk-builder-${activeDgId}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="mb-10 space-y-6">
      {/* 1. Site / Week / Slate Switcher Bar */}
      <div className="border border-mineral bg-eclipse p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-mineral pb-4">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setSiteSource("dk")}
              className={`rounded border px-3 py-1.5 font-mono text-xs font-semibold ${
                siteSource === "dk"
                  ? "border-plasma bg-plasma text-obsidian"
                  : "border-mineral bg-obsidian text-ion-1 hover:text-ion-white"
              }`}
            >
              DraftKings (Live)
            </button>
            {canUseFullPortfolio && (
              <button
                type="button"
                onClick={() => setSiteSource("csv")}
                className={`rounded border px-3 py-1.5 font-mono text-xs font-semibold ${
                  siteSource === "csv"
                    ? "border-signal bg-signal text-signal-ink"
                    : "border-mineral bg-obsidian text-ion-1 hover:text-ion-white"
                }`}
              >
                Custom CSV Import
              </button>
            )}
            <span className="ml-1 rounded border border-mineral bg-carbon px-2.5 py-1 font-mono text-[11px] text-ion-white">
              Season {season} · Week {week}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded border border-signal/40 bg-signal/10 px-2.5 py-1 font-mono text-[11px] text-signal-soft">
              <span className="h-2 w-2 rounded-full bg-signal" />
              {formatFreshness(generatedUtc)}
            </span>
            <span className="rounded border border-mineral bg-carbon px-2.5 py-1 font-mono text-[11px] text-ion-2">
              {canUseFullPortfolio ? `${activePool.length} Slate Players` : `${midTierPreview.length} Preview Starters`}
            </span>
          </div>
        </div>

        {/* Slate Filter Tabs + Dropdown */}
        {siteSource === "dk" ? (
          <div className="mt-4 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap gap-1.5">
                {(
                  [
                    { id: "all", label: "All Slates (19)" },
                    { id: "classic", label: "Classic / Main" },
                    { id: "showdown", label: "Showdown" },
                    { id: "afternoon", label: "Afternoon" },
                    { id: "primetime", label: "Primetime" },
                  ] as const
                ).map((t) => (
                  <button
                    key={t.id}
                    type="button"
                    onClick={() => {
                      setSlateTab(t.id);
                      const first = slates.find((s) => {
                        if (s.uniquePlayersCount === 0) return false;
                        const lbl = s.slateLabel.toLowerCase();
                        const isSd = s.gameType.toLowerCase().includes("showdown");
                        if (t.id === "classic") return !isSd;
                        if (t.id === "showdown") return isSd;
                        if (t.id === "afternoon") return !isSd && lbl.includes("afternoon");
                        if (t.id === "primetime") return !isSd && (lbl.includes("primetime") || lbl.includes("sun-mon"));
                        return true;
                      });
                      if (first) switchSlate(first.draftGroupId);
                    }}
                    className={`min-h-[44px] rounded-md border px-3.5 py-1.5 font-mono text-[13px] font-semibold transition-colors ${
                      slateTab === t.id
                        ? "border-signal bg-signal text-signal-ink"
                        : "border-mineral bg-obsidian text-ion-1 hover:text-ion-white"
                    }`}
                  >
                    {t.label}
                  </button>
                ))}
              </div>

              {filteredSlates.length > 0 ? (
                <select
                  value={activeDgId}
                  onChange={(e) => switchSlate(Number(e.target.value))}
                  aria-label="Select Week 13 DraftKings slate"
                  className="min-h-[44px] min-w-[260px] rounded-md border border-mineral bg-obsidian px-3 py-1.5 font-mono text-[13px] text-ion-white focus:border-plasma focus:outline-none"
                >
                  {filteredSlates.map((s) => (
                    <option key={s.draftGroupId} value={s.draftGroupId}>
                      DG {s.draftGroupId} · {s.slateLabel} ({s.gameCount}g · {s.uniquePlayersCount}p)
                    </option>
                  ))}
                </select>
              ) : (
                <span className="inline-flex min-h-[44px] items-center rounded-md border border-mineral bg-obsidian px-3.5 font-mono text-[13px] text-ion-1">
                  Week {week} Preview · Go Pro to switch all 19 slates
                </span>
              )}
            </div>

            {/* Clickable Game Environment Cards */}
            {slateGames.length > 0 && (
              <div className="flex gap-2.5 overflow-x-auto pb-1">
                {slateGames.map((g) => {
                  const selected =
                    selectedGameTeam === g.awayTeam || selectedGameTeam === g.homeTeam;
                  return (
                    <button
                      key={g.name}
                      type="button"
                      onClick={() =>
                        setSelectedGameTeam((prev) =>
                          prev === g.awayTeam ? null : g.awayTeam,
                        )
                      }
                      className={`min-w-[168px] shrink-0 rounded border p-2.5 text-left transition-colors ${
                        selected
                          ? "border-plasma bg-plasma/15"
                          : "border-mineral bg-carbon hover:border-ion-2"
                      }`}
                    >
                      <div className="flex items-center justify-between font-mono text-xs font-semibold text-ion-white">
                        <span>{g.name}</span>
                        <span className="text-[10px] text-signal-soft">O/U {g.overUnder}</span>
                      </div>
                      <div className="mt-1 flex items-center justify-between font-mono text-[10px] text-ion-2">
                        <span>
                          {g.awayTeam} {g.awayImplied.toFixed(1)} | {g.homeTeam} {g.homeImplied.toFixed(1)}
                        </span>
                      </div>
                      <div className="mt-1 font-mono text-[9px] text-ion-2">
                        {formatKickoffShort(g.startTime)}
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        ) : (
          <div className="mt-4 space-y-3 rounded border border-mineral bg-carbon p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="font-mono text-xs text-ion-white">
                Upload or paste a DraftKings / Custom Slate CSV to blend custom salaries &amp; players
              </p>
              <input
                ref={csvFileRef}
                type="file"
                accept=".csv,text/csv"
                aria-label="Upload Custom Slate CSV"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (!f) return;
                  const reader = new FileReader();
                  reader.onload = () => handleCustomCsvParse(String(reader.result ?? ""));
                  reader.readAsText(f);
                }}
                className="text-xs text-ion-1 file:mr-2 file:rounded file:border-0 file:bg-obsidian file:px-3 file:py-1 file:text-xs file:text-ion-white"
              />
            </div>
            <textarea
              rows={3}
              value={csvText}
              onChange={(e) => setCsvText(e.target.value)}
              placeholder="Position,Name + ID,Name,ID,Roster Position,Salary,Game Info,TeamAbbrev,AvgPointsPerGame"
              className="w-full rounded border border-mineral bg-obsidian p-2.5 font-mono text-[11px] text-ion-white focus:border-orbital-cyan focus:outline-none"
            />
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                disabled={!csvText.trim()}
                onClick={() => handleCustomCsvParse(csvText)}
                className="rounded border border-orbital-cyan bg-orbital-cyan px-3 py-1 font-mono text-xs font-semibold text-obsidian disabled:opacity-40"
              >
                Load Custom CSV
              </button>
              {csvStatus && <span className="font-mono text-xs text-verify">{csvStatus}</span>}
            </div>
          </div>
        )}
      </div>

      {!canUseFullPortfolio ? (
        <div className="space-y-6">
          <section
            data-testid="dfs-midtier-preview"
            className="border border-mineral bg-eclipse p-4 sm:p-5"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-mineral pb-3">
              <div>
                <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-signal-soft">
                  Free Slate Sample
                </p>
                <h3 className="mt-1 font-display text-lg font-semibold text-ion-white">
                  Mid-Tier Starters (Rank #4 by Position)
                </h3>
                <p className="mt-1 text-xs text-ion-2">
                  Showing relevant mid-tier starters (QB4, RB4, WR4, TE4). Top overall plays and full pool rankings are reserved for signed-in members.
                </p>
              </div>
              <span className="rounded border border-signal/35 bg-signal/10 px-2.5 py-1 font-mono text-[10px] font-semibold text-signal-soft">
                4 Sample Starters
              </span>
            </div>

            <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {midTierPreview.map((entry) => (
                <div
                  key={`${entry.pos}-${entry.player.id}`}
                  data-testid={`dfs-preview-card-${entry.rankLabel}`}
                  className="rounded border border-mineral bg-carbon p-3.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className={`rounded border px-2 py-0.5 font-mono text-[10px] font-bold ${getPositionBadgeClass(entry.pos)}`}
                    >
                      {entry.rankLabel}
                    </span>
                    <span className="font-mono text-[11px] text-ion-2">
                      ${entry.player.salary.toLocaleString("en-US")}
                    </span>
                  </div>
                  <div className="mt-2 font-semibold text-ion-white">{entry.player.name}</div>
                  <div className="mt-0.5 font-mono text-[11px] text-ion-2">
                    {entry.player.team} vs {entry.player.opp || "TBD"}
                  </div>
                  <div className="mt-3 grid grid-cols-3 gap-2 border-t border-mineral/60 pt-2.5 font-mono text-[11px]">
                    <div>
                      <span className="block text-[9px] text-ion-2">PROJ</span>
                      <span className="font-semibold text-signal-soft">
                        {entry.player.proj.toFixed(1)}
                      </span>
                    </div>
                    <div>
                      <span className="block text-[9px] text-ion-2">RANGE</span>
                      <span className="text-ion-white">
                        {(entry.player.floor ?? 0).toFixed(0)}-{(entry.player.ceiling ?? 0).toFixed(0)}
                      </span>
                    </div>
                    <div>
                      <span className="block text-[9px] text-ion-2">PROJ OWN</span>
                      <span className="text-ion-white">
                        {((entry.player.projOwn ?? 0) * 100).toFixed(1)}%
                      </span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </section>

          <section
            data-testid="dfs-members-only-gate"
            className="border border-signal/35 bg-eclipse p-5 sm:p-6"
          >
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-signal-soft">
                  Members-Only Optimizer
                </p>
                <h3 className="mt-1 font-display text-xl font-semibold text-ion-white">
                  Unlock the Full {week ? `Week ${week}` : "Active"} DFS Lineup Builder &amp; Simulator
                </h3>
                <p className="mt-1 max-w-2xl text-xs text-ion-2">
                  Build DraftKings portfolios, swap late injuries in one click, and inspect full ownership leverage in 3 simple steps:
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <TrackedCheckoutLink
                  href="/packages"
                  surface="dfs_optimizer_gate"
                  ctaLabel="dfs_unlock_optimizer"
                  week={week}
                  className="inline-flex items-center rounded border border-plasma bg-plasma px-4 py-2 font-mono text-xs font-bold uppercase tracking-wider text-obsidian hover:bg-plasma-glow"
                >
                  Unlock DFS Optimizer
                </TrackedCheckoutLink>
                <Link
                  href="/auth/signin?callbackUrl=/fantasy/dfs"
                  className="inline-flex items-center rounded border border-signal/50 bg-signal/10 px-4 py-2 font-mono text-xs font-semibold uppercase tracking-wider text-signal-soft hover:border-signal"
                >
                  Member Sign In
                </Link>
              </div>
            </div>

            <div className="mt-5 grid gap-3 sm:grid-cols-3">
              <div className="rounded border border-mineral bg-carbon p-3.5">
                <div className="font-mono text-[10px] font-bold uppercase text-signal-soft">
                  Step 1: Pick Your Slate
                </div>
                <p className="mt-1 text-xs text-ion-1">
                  Switch across Classic Main, Afternoon, Primetime, and Showdown DraftKings contests.
                </p>
              </div>
              <div className="rounded border border-mineral bg-carbon p-3.5">
                <div className="font-mono text-[10px] font-bold uppercase text-signal-soft">
                  Step 2: Pin Core Starters
                </div>
                <p className="mt-1 text-xs text-ion-1">
                  Pin high-upside stacks, set max exposure caps, and auto-swap inactive players before kickoff.
                </p>
              </div>
              <div className="rounded border border-mineral bg-carbon p-3.5">
                <div className="font-mono text-[10px] font-bold uppercase text-signal-soft">
                  Step 3: Export Winning Lineups
                </div>
                <p className="mt-1 text-xs text-ion-1">
                  Simulate up to 150 lineups with clear Upside, Total Own, Top-Finish Equity, and Est ROI metrics.
                </p>
              </div>
            </div>
          </section>
        </div>
      ) : (
        <>
      {/* 2. Interactive Positional Slot Builder */}
      <div className="border border-mineral bg-eclipse p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-mineral pb-3">
          <div className="flex flex-wrap items-center gap-4 font-mono text-xs">
            <div>
              <span className="text-[10px] text-ion-2">REM SALARY </span>
              <strong
                className={
                  builderMetrics.remainingSalary < 0 ? "text-alert" : "text-verify"
                }
              >
                ${builderMetrics.remainingSalary.toLocaleString("en-US")}
              </strong>
            </div>
            <div>
              <span className="text-[10px] text-ion-2">AVG/SLOT </span>
              <strong className="text-ion-white">
                ${builderMetrics.avgPerRemaining.toLocaleString("en-US")}
              </strong>
            </div>
            <div>
              <span className="text-[10px] text-ion-2">PROJ PTS </span>
              <strong className="text-signal-soft">{builderMetrics.totalProj.toFixed(1)}</strong>
            </div>
            <div>
              <span className="text-[10px] text-ion-2">TOTAL OWN </span>
              <strong className="text-ion-1">{builderMetrics.ownSum.toFixed(1)}%</strong>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {builderMetrics.inactiveSlots.length > 0 && (
              <button
                type="button"
                onClick={handleOneClickLateSwapBuilder}
                className="rounded border border-caution bg-caution px-2.5 py-1 font-mono text-[11px] font-semibold text-obsidian"
              >
                1-Click Late Swap ({builderMetrics.inactiveSlots.length} Inactive)
              </button>
            )}
            <button
              type="button"
              disabled={builderMetrics.filledCount === 0}
              onClick={exportBuilderCsv}
              className="rounded border border-signal bg-signal/15 px-2.5 py-1 font-mono text-[11px] text-signal-soft disabled:opacity-40"
            >
              Export Builder DK CSV
            </button>
            <button
              type="button"
              onClick={() => setBuilderSlots(new Array(slotLabels.length).fill(null))}
              className="rounded border border-mineral bg-carbon px-2.5 py-1 font-mono text-[11px] text-ion-2 hover:text-ion-white"
            >
              Clear Slots
            </button>
          </div>
        </div>

        <div className="mt-3 grid gap-2 sm:grid-cols-3 lg:grid-cols-9">
          {slotLabels.map((slotName, idx) => {
            const p = builderSlots[idx];
            const isSelected = selectedSlotIdx === idx;
            const sal = p ? getPlayerSalaryForSlot(p, slotName) : 0;
            const proj = p ? getPlayerProjForSlot(p, slotName) : 0;
            const isBad = p ? ["O", "IR", "D", "BYE", "TNF"].includes(p.status) : false;

            return (
              <div
                key={`${slotName}-${idx}`}
                onClick={() => {
                  setSelectedSlotIdx(idx);
                  setActiveSlotFilter(slotName);
                }}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    setSelectedSlotIdx(idx);
                    setActiveSlotFilter(slotName);
                  }
                }}
                className={`cursor-pointer rounded border p-2.5 transition-colors ${
                  isBad
                    ? "border-caution bg-caution/10"
                    : isSelected
                      ? "border-plasma bg-plasma/10"
                      : "border-mineral bg-carbon hover:border-ion-2"
                }`}
              >
                <div className="flex items-center justify-between font-mono text-[10px]">
                  <span
                    className={`rounded border px-1.5 py-0.5 font-bold ${getPositionBadgeClass(slotName)}`}
                  >
                    {slotName}
                    {slotName === "CPT" ? " 1.5x" : ""}
                  </span>
                  {p && (
                    <button
                      type="button"
                      aria-label={`Remove ${p.name} from ${slotName}`}
                      onClick={(e) => {
                        e.stopPropagation();
                        const next = [...builderSlots];
                        next[idx] = null;
                        setBuilderSlots(next);
                      }}
                      className="text-ion-2 hover:text-alert"
                    >
                      x
                    </button>
                  )}
                </div>
                {p ? (
                  <div className="mt-1">
                    <div className="truncate text-xs font-semibold text-ion-white">{p.name}</div>
                    <div className="mt-0.5 flex items-center justify-between font-mono text-[10px] text-ion-2">
                      <span>${sal.toLocaleString("en-US")}</span>
                      <span className="text-signal-soft">{proj.toFixed(1)}</span>
                    </div>
                  </div>
                ) : (
                  <div className="mt-1.5 font-mono text-[10px] text-ion-2">
                    Click to filter {slotName}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* 3. High-Signal Player Pool Grid */}
      <DfsPoolGrid
        players={activePool}
        activeDgId={activeDgId}
        mode={mode}
        activeSlotFilter={activeSlotFilter}
        onClearSlotFilter={() => {
          setActiveSlotFilter(null);
          setSelectedSlotIdx(null);
        }}
        selectedGameTeam={selectedGameTeam}
        selectedIds={selectedIds}
        pinnedIds={pinnedIds}
        excludedIds={excludedIds}
        likedIds={likedIds}
        adjustments={adjustments}
        onToggleLineupPlayer={handleToggleBuilderPlayer}
        onTogglePin={(id) =>
          setPinnedIds((prev) => {
            const n = new Set(prev);
            if (n.has(id)) n.delete(id);
            else {
              n.add(id);
              setExcludedIds((ex) => {
                const e = new Set(ex);
                e.delete(id);
                return e;
              });
            }
            return n;
          })
        }
        onToggleExclude={(id) =>
          setExcludedIds((prev) => {
            const n = new Set(prev);
            if (n.has(id)) n.delete(id);
            else {
              n.add(id);
              setPinnedIds((pn) => {
                const p = new Set(pn);
                p.delete(id);
                return p;
              });
            }
            return n;
          })
        }
        onToggleLike={(id) =>
          setLikedIds((prev) => {
            const n = new Set(prev);
            if (n.has(id)) n.delete(id);
            else n.add(id);
            return n;
          })
        }
        onUpdateAdjustment={(id, patch) =>
          setAdjustments((prev) => ({
            ...prev,
            [id]: patch,
          }))
        }
      />

      {/* 4. Sim-Driven Multi-Lineup Optimizer Drawer */}
      <DfsSimOptimizerDrawer
        activeDgId={activeDgId}
        mode={mode}
        activePlayers={activePool}
        pinnedIds={pinnedIds}
        excludedIds={excludedIds}
        likedIds={likedIds}
        adjustments={adjustments}
        isCustomCsv={siteSource === "csv"}
        canUseFullPortfolio={canUseFullPortfolio}
        onLoadLineupToBuilder={handleLoadLineupToBuilder}
      />

      {/* 5. Secondary Lineup Doctor Quick Paste / CSV Modal */}
      <LineupDoctorPanel
        canSeeRepairs={canUseFullPortfolio}
        onApplyLineupNames={handleApplyDoctorNames}
      />
        </>
      )}
    </div>
  );
}
