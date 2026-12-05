/**
 * Safe read-only loader and plain-English summary view over the market-stratified
 * confidence-tier empirical artifact (`data/calibration/confidence_tier_lock_2026.json`).
 * Gracefully falls back when the JSON file is absent in stripped test environments
 * and scrubs all internal quantitative jargon before reaching public surfaces.
 */

import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { buildPositioningRegex, FORBIDDEN_PHRASES } from "../positioning-vocab";
import { getBannedPhraseList } from "../trust-claims";
import {
  sanitizeTierAuditCopy as sanitizeMathJargonCopy,
  summarizeConfidenceTierCalibrationArtifact,
  type ConfidenceTierAuditMarketRow,
  type ConfidenceTierAuditSummary,
} from "./verify-math";

export type { ConfidenceTierAuditMarketRow, ConfidenceTierAuditSummary };
export { summarizeConfidenceTierCalibrationArtifact };

const POSITIONING_RE = new RegExp(buildPositioningRegex(FORBIDDEN_PHRASES).source, "gi");

/** Scrub internal modeling jargon and prohibited positioning/hype phrases. */
export function sanitizeTierAuditCopy(text: string): string {
  let clean = sanitizeMathJargonCopy(text).replace(POSITIONING_RE, "statistical checks");
  for (const phrase of getBannedPhraseList()) {
    const escaped = phrase.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const pat = !phrase.includes(" ") && phrase.length <= 6
      ? new RegExp(`\\b${escaped}\\b`, "gi")
      : new RegExp(escaped, "gi");
    clean = clean.replace(pat, "statistical checks");
  }
  return clean.replace(/\s+/g, " ").trim();
}

const ARTIFACT_RELATIVE_PATH = "data/calibration/confidence_tier_lock_2026.json";

function findArtifactPath(explicitBaseDir?: string): string | null {
  const candidates = explicitBaseDir
    ? [
        resolve(explicitBaseDir, ARTIFACT_RELATIVE_PATH),
        resolve(explicitBaseDir, "confidence_tier_lock_2026.json"),
      ]
    : [
        resolve(process.cwd(), ARTIFACT_RELATIVE_PATH),
        resolve(process.cwd(), "../../", ARTIFACT_RELATIVE_PATH),
      ];

  for (const candidate of candidates) {
    try {
      if (existsSync(candidate)) return candidate;
    } catch {
      // Ignore unreadable candidates in sandboxed/client shims
    }
  }
  return null;
}

/**
 * Load and sanitize the market-stratified confidence-tier summary.
 * Never throws if the artifact file is missing or malformed.
 */
export function loadConfidenceTierLockSummary(
  baseDir?: string,
): ConfidenceTierAuditSummary {
  try {
    const filePath = findArtifactPath(baseDir);
    if (!filePath) {
      return summarizeConfidenceTierCalibrationArtifact(null);
    }
    const rawText = readFileSync(filePath, "utf8");
    if (!rawText || rawText.trim().length === 0) {
      return summarizeConfidenceTierCalibrationArtifact(null);
    }
    const parsed: unknown = JSON.parse(rawText);
    return summarizeConfidenceTierCalibrationArtifact(parsed);
  } catch {
    return summarizeConfidenceTierCalibrationArtifact(null);
  }
}
