/**
 * Formula-safe DraftKings CSV Lineup Exporter (`dk-csv-export.ts`).
 *
 * Produces DraftKings upload-ready CSVs (`Name (draftableId)` or `Name (playerDkId)`)
 * for Classic (`QB,RB,RB,WR,WR,WR,TE,FLEX,DST`) and Showdown (`CPT,FLEX,FLEX,FLEX,FLEX,FLEX`),
 * sanitizing leading spreadsheet formula triggers (`=`, `+`, `-`, `@`, tab, CR).
 */

export interface DkExportSlot {
  readonly slot: string;
  readonly name: string;
  readonly draftableId?: number | string | null;
  readonly playerDkId?: number | string | null;
  readonly playerId?: number | string | null;
}

export interface DkExportLineup {
  readonly slots: readonly DkExportSlot[];
}

const FORMULA_TRIGGER_RE = /^[=+\-@\t\r]/;

export function sanitizeCsvValue(raw: string): string {
  const cleaned = raw.replace(/[\r\n]+/g, " ").trim();
  const safe = FORMULA_TRIGGER_RE.test(cleaned) ? `'${cleaned}` : cleaned;
  if (safe.includes(",") || safe.includes('"')) {
    return `"${safe.replace(/"/g, '""')}"`;
  }
  return safe;
}

export function formatDkUploadCell(slot: DkExportSlot): string {
  const cleanName = slot.name.replace(/[\r\n]+/g, " ").trim();
  const dkRef = slot.draftableId ?? slot.playerDkId ?? slot.playerId;
  const formatted = dkRef !== undefined && dkRef !== null && String(dkRef).trim() !== ""
    ? `${cleanName} (${dkRef})`
    : cleanName;
  return sanitizeCsvValue(formatted);
}

export const CLASSIC_CSV_HEADERS = [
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

export const SHOWDOWN_CSV_HEADERS = [
  "CPT",
  "FLEX",
  "FLEX",
  "FLEX",
  "FLEX",
  "FLEX",
] as const;

function orderClassicSlots(slots: readonly DkExportSlot[]): DkExportSlot[] {
  const qbs: DkExportSlot[] = [];
  const rbs: DkExportSlot[] = [];
  const wrs: DkExportSlot[] = [];
  const tes: DkExportSlot[] = [];
  const flexs: DkExportSlot[] = [];
  const dsts: DkExportSlot[] = [];
  for (const s of slots) {
    const k = s.slot.toUpperCase();
    if (k === "QB") qbs.push(s);
    else if (k === "RB") rbs.push(s);
    else if (k === "WR") wrs.push(s);
    else if (k === "TE") tes.push(s);
    else if (k === "FLEX") flexs.push(s);
    else if (k === "DST") dsts.push(s);
  }
  const ordered: DkExportSlot[] = [];
  if (qbs[0]) ordered.push(qbs[0]);
  for (let i = 0; i < 2; i++) if (rbs[i]) ordered.push(rbs[i]!);
  for (let i = 0; i < 3; i++) if (wrs[i]) ordered.push(wrs[i]!);
  if (tes[0]) ordered.push(tes[0]);
  if (flexs[0]) ordered.push(flexs[0]);
  if (dsts[0]) ordered.push(dsts[0]);

  if (ordered.length === 9) return ordered;
  return [...slots].slice(0, 9);
}

function orderShowdownSlots(slots: readonly DkExportSlot[]): DkExportSlot[] {
  const cpt = slots.find((s) => s.slot.toUpperCase() === "CPT");
  const rest = slots.filter((s) => s !== cpt);
  return cpt ? [cpt, ...rest].slice(0, 6) : [...slots].slice(0, 6);
}

export function buildDkUploadCsv(
  lineups: readonly DkExportLineup[],
  mode: "classic" | "showdown" = "classic",
): string {
  const headers = mode === "showdown" ? SHOWDOWN_CSV_HEADERS : CLASSIC_CSV_HEADERS;
  const rows: string[] = [headers.join(",")];

  for (const lu of lineups) {
    const ordered =
      mode === "showdown"
        ? orderShowdownSlots(lu.slots)
        : orderClassicSlots(lu.slots);
    const cells = ordered.map(formatDkUploadCell);
    while (cells.length < headers.length) cells.push("");
    rows.push(cells.slice(0, headers.length).join(","));
  }

  return rows.join("\n") + "\n";
}
