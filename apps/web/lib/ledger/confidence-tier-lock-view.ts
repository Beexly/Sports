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

const POSITIONING_RE = buildPositioningRegex(FORBIDDEN_PHRASES);

function isWordChar(ch: string | undefined): boolean {
  return ch !== undefined && /[A-Za-z0-9_]/.test(ch);
}

function replacePhraseLiteral(
  text: string,
  phrase: string,
  replacement: string,
  requireWordBoundary: boolean,
): string {
  if (!phrase) return text;
  const lowerPhrase = phrase.toLowerCase();
  const lowerText = text.toLowerCase();
  const len = lowerPhrase.length;
  let result = "";
  let cursor = 0;

  while (cursor < text.length) {
    const idx = lowerText.indexOf(lowerPhrase, cursor);
    if (idx === -1) {
      result += text.slice(cursor);
      break;
    }
    const before = idx > 0 ? text[idx - 1] : undefined;
    const after = idx + len < text.length ? text[idx + len] : undefined;
    const boundaryOk = !requireWordBoundary || (!isWordChar(before) && !isWordChar(after));
    if (boundaryOk) {
      result += text.slice(cursor, idx) + replacement;
      cursor = idx + len;
    } else {
      result += text.slice(cursor, idx + 1);
      cursor = idx + 1;
    }
  }
  return result;
}

/** Scrub internal modeling jargon and prohibited positioning/hype phrases. */
export function sanitizeTierAuditCopy(text: string): string {
  let clean = sanitizeMathJargonCopy(text);
  for (let i = 0; i < 64 && POSITIONING_RE.test(clean); i += 1) {
    clean = clean.replace(POSITIONING_RE, "statistical checks");
  }
  for (const phrase of getBannedPhraseList()) {
    const requireWordBoundary = !phrase.includes(" ") && phrase.length <= 6;
    clean = replacePhraseLiteral(clean, phrase, "statistical checks", requireWordBoundary);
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
