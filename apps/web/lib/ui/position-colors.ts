/**
 * Semantic position badge and text color utilities using Galaxy Sportsware `pos.*` tokens.
 */

const POSITION_BADGE_MAP: Record<string, string> = {
  QB: "border-pos-qb/40 bg-pos-qb/15 text-pos-qb",
  RB: "border-pos-rb/40 bg-pos-rb/15 text-pos-rb",
  WR: "border-pos-wr/40 bg-pos-wr/15 text-pos-wr",
  TE: "border-pos-te/40 bg-pos-te/15 text-pos-te",
  FLEX: "border-pos-flex/40 bg-pos-flex/15 text-pos-flex",
  UTIL: "border-pos-flex/40 bg-pos-flex/15 text-pos-flex",
  DST: "border-pos-dst/40 bg-pos-dst/15 text-pos-dst",
  "D/ST": "border-pos-dst/40 bg-pos-dst/15 text-pos-dst",
  CPT: "border-pos-cpt/40 bg-pos-cpt/15 text-pos-cpt",
};

const POSITION_TEXT_MAP: Record<string, string> = {
  QB: "text-pos-qb",
  RB: "text-pos-rb",
  WR: "text-pos-wr",
  TE: "text-pos-te",
  FLEX: "text-pos-flex",
  UTIL: "text-pos-flex",
  DST: "text-pos-dst",
  "D/ST": "text-pos-dst",
  CPT: "text-pos-cpt",
};

function normalizePositionKey(posOrSlot: string): string {
  const cleaned = (posOrSlot || "").trim().toUpperCase();
  if (cleaned === "RB1" || cleaned === "RB2") return "RB";
  if (cleaned === "WR1" || cleaned === "WR2" || cleaned === "WR3") return "WR";
  if (cleaned === "TE1" || cleaned === "TE2") return "TE";
  if (cleaned === "QB1") return "QB";
  return cleaned;
}

export function getPositionBadgeClass(posOrSlot: string): string {
  const key = normalizePositionKey(posOrSlot);
  return (
    POSITION_BADGE_MAP[key] ??
    "border-carbon-border bg-carbon-100 text-bone-1"
  );
}

export function getPositionTextClass(posOrSlot: string): string {
  const key = normalizePositionKey(posOrSlot);
  return POSITION_TEXT_MAP[key] ?? "text-bone-1";
}
