import { callInternalLlm, isInternalLlmConfigured } from "@/lib/claude-api/internal-llm";
import type { ChangeHashGateResult } from "@sports/ingestion-pipeline";
import type { TargetedSliceResult } from "./targeted-slice-extractor";

export type AlertTriageDecision = "FIRE_UPDATE" | "LOG_ONLY" | "IGNORE";

export interface AlertTriageItem {
  readonly headline?: string;
  readonly title?: string;
  readonly signal?: string;
  readonly team?: string;
  readonly player?: string;
  readonly role?: string;
  readonly status?: string;
  readonly isStarter?: boolean;
  readonly lineDelta?: number;
  readonly windMph?: number;
  readonly isNearDuplicate?: boolean;
  readonly officialInactiveRelease?: boolean;
}

export type AlertTriageClassifierFn = (prompt: {
  readonly system: string;
  readonly user: string;
}) => Promise<{ readonly decision: AlertTriageDecision; readonly reason: string }>;

export interface EvaluateAlertTriageInput {
  readonly changeGate: Pick<ChangeHashGateResult, "tier" | "escalateToModel" | "diffs" | "reason">;
  readonly slice?: Pick<TargetedSliceResult, "sliceText" | "sliceTokensEst" | "utilizationRatio"> | null;
  readonly item?: AlertTriageItem | null;
  readonly env?: Record<string, string | undefined>;
  readonly classifierFn?: AlertTriageClassifierFn;
  readonly modelContextWindowTokens?: number;
}

export interface AlertTriageResult {
  readonly decision: AlertTriageDecision;
  readonly tierUsed: "deterministic" | "cheap_classifier";
  readonly reason: string;
  readonly sliceTokens: number;
  readonly contextUtilizationRatio: number;
}

const PRACTICE_SQUAD_OR_MINOR_RE =
  /\b(practice squad|ps elevation|signed to practice squad|waived from practice squad|minor tick|timestamp jitter)\b/i;
const STARTER_CONTEXT_RE = /\b(qb1|starting qb|starter|bellcow|wr1|rb1|te1)\b/i;
const MATERIAL_STATUS_RE = /\b(out|doubtful|ir|injured reserve|inactive|suspended)\b/i;
const OFFICIAL_INACTIVE_RE =
  /\b(official inactives|inactive list|ruled out|placed on ir|injured reserve)\b/i;
const LINE_DIFF_KEY_RE = /(spread|total|over_under|overunder|line|handicap|points)/i;
const STATUS_DIFF_KEY_RE = /(status|injury_status|report_status|practice_status|designation)/i;
const WIND_DIFF_KEY_RE = /wind/i;

function boundSliceText(text: string, maxContextTokens: number): string {
  const maxAllowedTokens = Math.max(1, Math.floor(maxContextTokens * 0.5) - 1);
  const maxChars = maxAllowedTokens * 4;
  if (text.length <= maxChars) return text;
  return text.slice(0, maxChars).trimEnd();
}

function estimateTokens(text: string): number {
  if (!text) return 0;
  return Math.max(1, Math.ceil(text.length / 4));
}

function parseClassifierResponse(text: string): {
  decision: AlertTriageDecision;
  reason: string;
} {
  const trimmed = text.trim();
  const jsonStart = trimmed.indexOf("{");
  const jsonEnd = trimmed.lastIndexOf("}");
  if (jsonStart >= 0 && jsonEnd > jsonStart) {
    try {
      const parsed = JSON.parse(trimmed.slice(jsonStart, jsonEnd + 1)) as {
        decision?: unknown;
        reason?: unknown;
      };
      const rawDec = String(parsed.decision ?? "").toUpperCase();
      if (rawDec === "FIRE_UPDATE" || rawDec === "LOG_ONLY" || rawDec === "IGNORE") {
        return {
          decision: rawDec,
          reason: typeof parsed.reason === "string" && parsed.reason.trim()
            ? parsed.reason.trim()
            : "cheap_classifier_json",
        };
      }
    } catch {
      // Fall through to token-level scan
    }
  }
  const upper = trimmed.toUpperCase();
  if (upper.includes("FIRE_UPDATE")) {
    return { decision: "FIRE_UPDATE", reason: "cheap_classifier_keyword" };
  }
  if (upper.includes("IGNORE")) {
    return { decision: "IGNORE", reason: "cheap_classifier_keyword" };
  }
  return { decision: "LOG_ONLY", reason: "cheap_classifier_fallback_log_only" };
}

export async function evaluateAlertTriage(
  input: EvaluateAlertTriageInput,
): Promise<AlertTriageResult> {
  const maxTokens = input.modelContextWindowTokens ?? 16000;
  const item = input.item ?? {};
  const rawSliceText =
    input.slice?.sliceText ??
    [item.team, item.player, item.role, item.status, item.headline ?? item.title]
      .filter(Boolean)
      .join(" | ");
  const boundedSlice = boundSliceText(rawSliceText, maxTokens);
  const sliceTokens = input.slice?.sliceTokensEst ?? estimateTokens(boundedSlice);
  const contextUtilizationRatio =
    input.slice?.utilizationRatio ??
    (maxTokens > 0 ? Number((sliceTokens / maxTokens).toFixed(6)) : 0);

  // 1. Deterministic fast gates first
  if (input.changeGate.tier === "TIER_0_IDENTICAL" || item.isNearDuplicate) {
    return {
      decision: "IGNORE",
      tierUsed: "deterministic",
      reason: item.isNearDuplicate ? "near_duplicate_suppressed" : "tier_0_identical",
      sliceTokens,
      contextUtilizationRatio,
    };
  }

  if (input.changeGate.tier === "TIER_1_STRUCTURED_DIFF" && !input.changeGate.escalateToModel) {
    return {
      decision: "LOG_ONLY",
      tierUsed: "deterministic",
      reason: input.changeGate.reason || "tier_1_non_material",
      sliceTokens,
      contextUtilizationRatio,
    };
  }

  const combinedText = `${item.headline ?? ""} ${item.title ?? ""} ${boundedSlice.slice(0, 500)}`.trim();
  const isStarter =
    Boolean(item.isStarter) ||
    STARTER_CONTEXT_RE.test(combinedText) ||
    ["QB1", "RB1", "WR1", "TE1"].includes(String(item.role ?? "").toUpperCase());

  if (
    PRACTICE_SQUAD_OR_MINOR_RE.test(combinedText) &&
    !isStarter &&
    !item.officialInactiveRelease
  ) {
    return {
      decision: "LOG_ONLY",
      tierUsed: "deterministic",
      reason: "practice_squad_or_minor_tick",
      sliceTokens,
      contextUtilizationRatio,
    };
  }

  const statusText = `${item.status ?? ""} ${combinedText}`;
  const lineDelta = Math.abs(Number(item.lineDelta ?? 0));
  const windMph = Number(item.windMph ?? 0);

  if (
    item.officialInactiveRelease === true ||
    OFFICIAL_INACTIVE_RE.test(combinedText) ||
    (isStarter && MATERIAL_STATUS_RE.test(statusText)) ||
    (Number.isFinite(lineDelta) && lineDelta >= 0.5) ||
    (Number.isFinite(windMph) && windMph >= 15)
  ) {
    return {
      decision: "FIRE_UPDATE",
      tierUsed: "deterministic",
      reason: "deterministic_high_impact_trigger",
      sliceTokens,
      contextUtilizationRatio,
    };
  }

  for (const d of input.changeGate.diffs) {
    const key = d.path.split(".").pop()?.replace(/\[\d+\]$/, "") ?? d.path;
    if (STATUS_DIFF_KEY_RE.test(key) && MATERIAL_STATUS_RE.test(String(d.after ?? ""))) {
      return {
        decision: "FIRE_UPDATE",
        tierUsed: "deterministic",
        reason: "material_status_flip_in_diff",
        sliceTokens,
        contextUtilizationRatio,
      };
    }
    if (typeof d.before === "number" && typeof d.after === "number") {
      const isPriceKey = /(price|odds|vig|moneyline|_ml$|home_ml|away_ml)/i.test(key);
      if (isPriceKey) {
        if (Math.abs(d.after - d.before) >= 15) {
          return {
            decision: "FIRE_UPDATE",
            tierUsed: "deterministic",
            reason: "material_price_move_in_diff",
            sliceTokens,
            contextUtilizationRatio,
          };
        }
        continue;
      }
      if (LINE_DIFF_KEY_RE.test(key) && Math.abs(d.after - d.before) >= 0.5) {
        return {
          decision: "FIRE_UPDATE",
          tierUsed: "deterministic",
          reason: "material_line_move_in_diff",
          sliceTokens,
          contextUtilizationRatio,
        };
      }
      if (WIND_DIFF_KEY_RE.test(key) && d.after >= 15) {
        return {
          decision: "FIRE_UPDATE",
          tierUsed: "deterministic",
          reason: "material_wind_spike_in_diff",
          sliceTokens,
          contextUtilizationRatio,
        };
      }
    }
  }

  // 2. Ambiguous TIER_2_MATERIAL_CHANGE -> route ONLY the <50% context slice to cheap classifier
  const systemPrompt =
    "You triage NFL/sports betting availability and market alerts. Respond with strict JSON " +
    '{"decision":"FIRE_UPDATE"|"LOG_ONLY"|"IGNORE","reason":"short reason"}. ' +
    "Only return FIRE_UPDATE for actionable starter availability changes, official inactives, " +
    "or material market/weather shifts.";
  const userPrompt = [
    `Team: ${item.team ?? "unknown"}`,
    `Player: ${item.player ?? "unknown"}`,
    `Signal: ${item.signal ?? "unknown"}`,
    `Slice (tokens=${sliceTokens}, util=${contextUtilizationRatio}):`,
    boundedSlice,
  ].join("\n");

  if (input.classifierFn) {
    const verdict = await input.classifierFn({ system: systemPrompt, user: userPrompt });
    return {
      decision: verdict.decision,
      tierUsed: "cheap_classifier",
      reason: verdict.reason,
      sliceTokens,
      contextUtilizationRatio,
    };
  }

  const env = input.env ?? process.env;
  if (isInternalLlmConfigured(env)) {
    try {
      const llmRes = await callInternalLlm({
        system: systemPrompt,
        user: userPrompt,
        maxTokens: 120,
        temperature: 0,
        env,
      });
      const parsed = parseClassifierResponse(llmRes.text);
      return {
        decision: parsed.decision,
        tierUsed: "cheap_classifier",
        reason: parsed.reason,
        sliceTokens,
        contextUtilizationRatio,
      };
    } catch {
      return {
        decision: "LOG_ONLY",
        tierUsed: "deterministic",
        reason: "internal_llm_error_safe_log_only",
        sliceTokens,
        contextUtilizationRatio,
      };
    }
  }

  return {
    decision: "LOG_ONLY",
    tierUsed: "deterministic",
    reason: "internal_llm_unconfigured_safe_log_only",
    sliceTokens,
    contextUtilizationRatio,
  };
}
