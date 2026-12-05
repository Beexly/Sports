import { createHash } from "node:crypto";

export interface TargetedSliceInput {
  readonly source: string;
  readonly entityId: string;
  readonly rawText?: string;
  readonly htmlOrMarkdown?: string;
  readonly entityTerms?: readonly string[];
  readonly jsonSelectors?: readonly string[];
  readonly modelContextWindowTokens?: number;
}

export interface TargetedSliceResult {
  readonly source: string;
  readonly entityId: string;
  readonly sliceText: string;
  readonly sliceJson: unknown;
  readonly sliceSha256: string;
  readonly rawBytes: number;
  readonly sliceBytes: number;
  readonly rawTokensEst: number;
  readonly sliceTokensEst: number;
  readonly byteReductionRatio: number;
  readonly tokenReductionRatio: number;
  readonly utilizationRatio: number;
  readonly withinBudget: boolean;
}

const BOILERPLATE_BLOCKS_RE =
  /<(script|style|svg|nav|footer|header|aside|noscript)\b[^>]*>[\s\S]*?<\/\1>/gi;
const COMMENT_RE = /<!--[\s\S]*?-->/g;
const HEADING_RE = /<h([1-6])\b[^>]*>([\s\S]*?)<\/h\1>/gi;
const TR_RE = /<tr\b[^>]*>([\s\S]*?)<\/tr>/gi;
const CELL_RE = /<t[hd]\b[^>]*>([\s\S]*?)<\/t[hd]>/gi;
const TAG_RE = /<[^>]+>/g;
const WS_RE = /[ \t]+/g;

function stableJson(value: unknown): string {
  if (value === undefined) return "null";
  return JSON.stringify(value, (_key, nested) => {
    if (!nested || typeof nested !== "object" || Array.isArray(nested)) {
      return nested;
    }
    return Object.keys(nested as Record<string, unknown>)
      .sort()
      .reduce<Record<string, unknown>>((acc, key) => {
        const v = (nested as Record<string, unknown>)[key];
        if (v !== undefined) acc[key] = v;
        return acc;
      }, {});
  });
}

function sha256(text: string): string {
  return createHash("sha256").update(text, "utf8").digest("hex");
}

function estimateTokens(text: string): number {
  if (!text) return 0;
  return Math.max(1, Math.ceil(text.length / 4));
}

function decodeHtmlEntities(text: string): string {
  return text.replace(/&(?:amp|lt|gt|quot|nbsp|#39|apos);/gi, (match) => {
    switch (match.toLowerCase()) {
      case "&amp;":
        return "&";
      case "&lt;":
        return "<";
      case "&gt;":
        return ">";
      case "&quot;":
        return '"';
      case "&#39;":
      case "&apos;":
        return "'";
      case "&nbsp;":
        return " ";
      default:
        return match;
    }
  });
}

function stripTags(fragment: string): string {
  return decodeHtmlEntities(fragment.replace(TAG_RE, " "))
    .replace(WS_RE, " ")
    .trim();
}

function isSafeJsonKey(key: string): boolean {
  return key !== "__proto__" && key !== "constructor" && key !== "prototype";
}

function setSafeProp(target: Record<string, unknown>, key: string, value: unknown): void {
  if (!isSafeJsonKey(key)) return;
  Object.defineProperty(target, key, {
    value,
    enumerable: true,
    writable: true,
    configurable: true,
  });
}

function selectJsonByPaths(obj: unknown, selectors: readonly string[]): unknown {
  if (!obj || typeof obj !== "object" || Array.isArray(obj) || selectors.length === 0) {
    return obj;
  }
  const out: Record<string, unknown> = {};
  for (const sel of selectors) {
    if (!isSafeJsonKey(sel)) continue;
    const parts = sel.split(".").filter(Boolean);
    let cur: unknown = obj;
    let found = true;
    for (const part of parts) {
      if (
        isSafeJsonKey(part) &&
        cur &&
        typeof cur === "object" &&
        !Array.isArray(cur) &&
        Object.prototype.hasOwnProperty.call(cur, part)
      ) {
        const desc = Object.getOwnPropertyDescriptor(cur, part);
        cur = desc ? desc.value : undefined;
      } else {
        found = false;
        break;
      }
    }
    if (found) setSafeProp(out, sel, cur);
  }
  return Object.keys(out).length > 0 ? out : obj;
}

function filterJsonByTerms(obj: unknown, termsLower: readonly string[]): unknown {
  if (termsLower.length === 0) return obj;
  if (Array.isArray(obj)) {
    const kept = obj.filter((item) => {
      const s = stableJson(item).toLowerCase();
      return termsLower.some((t) => s.includes(t));
    });
    return kept.length > 0 ? kept : obj.slice(0, 10);
  }
  if (obj && typeof obj === "object") {
    const rec = obj as Record<string, unknown>;
    const out: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(rec)) {
      if (!isSafeJsonKey(k)) continue;
      if (Array.isArray(v)) {
        const kept = v.filter((item) => {
          const s = stableJson(item).toLowerCase();
          return termsLower.some((t) => s.includes(t));
        });
        if (kept.length > 0) setSafeProp(out, k, kept);
      } else {
        const combined = `${k} ${stableJson(v)}`.toLowerCase();
        if (termsLower.some((t) => combined.includes(t))) {
          setSafeProp(out, k, v);
        }
      }
    }
    return Object.keys(out).length > 0 ? out : obj;
  }
  return obj;
}

function truncateToBudget(text: string, maxContextTokens: number): string {
  if (maxContextTokens <= 0) return "";
  const maxAllowedTokens = Math.max(1, Math.floor(maxContextTokens * 0.5) - 1);
  const maxChars = maxAllowedTokens * 4;
  if (text.length <= maxChars) return text;
  let clipped = text.slice(0, maxChars);
  const lastNl = clipped.lastIndexOf("\n");
  if (lastNl > Math.floor(maxChars / 2)) {
    clipped = clipped.slice(0, lastNl);
  }
  return clipped.trimEnd();
}

export function extractTargetedSlice(input: TargetedSliceInput): TargetedSliceResult {
  const maxContextTokens = input.modelContextWindowTokens ?? 16000;
  const raw = input.htmlOrMarkdown ?? input.rawText ?? "";
  const rawBytes = Buffer.byteLength(raw, "utf8");
  const rawTokensEst = estimateTokens(raw);

  const termsLower = (input.entityTerms ?? [])
    .map((t) => t.trim().toLowerCase())
    .filter((t) => t.length > 0);
  const selectors = (input.jsonSelectors ?? [])
    .map((s) => s.trim())
    .filter((s) => s.length > 0);

  let parsedJson: unknown = null;
  const trimmed = raw.trim();
  if (trimmed.startsWith("{") || trimmed.startsWith("[")) {
    try {
      parsedJson = JSON.parse(trimmed) as unknown;
    } catch {
      parsedJson = null;
    }
  }

  let sliceJson: unknown = null;
  let sliceText = "";

  if (parsedJson !== null) {
    let targeted = selectors.length > 0 ? selectJsonByPaths(parsedJson, selectors) : parsedJson;
    targeted = filterJsonByTerms(targeted, termsLower);
    sliceJson = targeted;
    sliceText = stableJson(targeted);
  } else {
    const cleaned = raw
      .replace(COMMENT_RE, " ")
      .replace(BOILERPLATE_BLOCKS_RE, "\n");

    const headings: string[] = [];
    for (const match of cleaned.matchAll(HEADING_RE)) {
      const level = Number(match[1] ?? 1);
      const htext = stripTags(match[2] ?? "");
      if (htext) headings.push(`${"#".repeat(level)} ${htext}`);
    }

    const tableRows: string[] = [];
    for (const trMatch of cleaned.matchAll(TR_RE)) {
      const cells: string[] = [];
      for (const cellMatch of (trMatch[1] ?? "").matchAll(CELL_RE)) {
        const cellText = stripTags(cellMatch[1] ?? "");
        if (cellText) cells.push(cellText);
      }
      if (cells.length > 0) {
        tableRows.push(cells.join(" | "));
      }
    }

    const plainLines = decodeHtmlEntities(cleaned.replace(TAG_RE, "\n"))
      .split(/\r?\n/)
      .map((ln) => ln.replace(WS_RE, " ").trim())
      .filter((ln) => ln.length > 0);

    const combined: string[] = [];
    const seen = new Set<string>();
    for (const ln of [...headings, ...tableRows, ...plainLines]) {
      if (!seen.has(ln)) {
        seen.add(ln);
        combined.push(ln);
      }
    }

    if (termsLower.length > 0) {
      const matched: string[] = [];
      let lastHeading: string | null = null;
      for (const ln of combined) {
        if (ln.startsWith("#")) {
          lastHeading = ln;
          continue;
        }
        const low = ln.toLowerCase();
        if (termsLower.some((t) => low.includes(t))) {
          if (lastHeading && !matched.includes(lastHeading)) {
            matched.push(lastHeading);
          }
          matched.push(ln);
        }
      }
      sliceText = (matched.length > 0 ? matched : combined.slice(0, 25)).join("\n");
    } else {
      sliceText = combined.join("\n");
    }

    sliceText = sliceText.replace(/\n{3,}/g, "\n\n").trim();
    sliceJson = { lines: sliceText ? sliceText.split("\n") : [] };
  }

  const preTruncateLen = sliceText.length;
  sliceText = truncateToBudget(sliceText, maxContextTokens);
  if (parsedJson !== null && sliceText.length < preTruncateLen) {
    sliceJson = { truncatedSliceText: sliceText };
  } else if (parsedJson === null) {
    sliceJson = { lines: sliceText ? sliceText.split("\n") : [] };
  }

  const sliceBytes = Buffer.byteLength(sliceText, "utf8");
  const sliceTokensEst = estimateTokens(sliceText);
  const utilizationRatio =
    maxContextTokens > 0 ? Number((sliceTokensEst / maxContextTokens).toFixed(6)) : 0;
  const byteReductionRatio =
    rawBytes > 0 ? Number((1 - sliceBytes / rawBytes).toFixed(6)) : 0;
  const tokenReductionRatio =
    rawTokensEst > 0 ? Number((1 - sliceTokensEst / rawTokensEst).toFixed(6)) : 0;
  const sliceSha256 = sha256(sliceJson !== null ? stableJson(sliceJson) : sliceText);

  return {
    source: input.source,
    entityId: input.entityId,
    sliceText,
    sliceJson,
    sliceSha256,
    rawBytes,
    sliceBytes,
    rawTokensEst,
    sliceTokensEst,
    byteReductionRatio,
    tokenReductionRatio,
    utilizationRatio,
    withinBudget: utilizationRatio < 0.5,
  };
}
