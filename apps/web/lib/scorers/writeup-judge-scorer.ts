import {
  callInternalLlm,
  isInternalLlmConfigured,
} from "@/lib/claude-api/internal-llm";

export interface WriteupJudgeCandidate {
  readonly id: string;
  readonly matchup?: string;
  readonly title?: string;
  readonly body: string;
  readonly surface: "writeup" | "social" | "content_studio";
}

export interface WriteupGroundingContext {
  readonly expectedNumbers?: Readonly<Record<string, number>>;
  readonly activePlayers?: ReadonlyArray<string>;
  readonly excludedPlayers?: ReadonlyArray<string>;
  readonly allowConvictionNumbers?: boolean;
}

export interface LlmJudgeRubricResponse {
  readonly verdict: "PASS" | "BLOCK";
  readonly factualGrounding: number;
  readonly injuryFreshness: number;
  readonly editorialTone: number;
  readonly hallucinations: ReadonlyArray<string>;
}

export type WriteupJudgeFn = (
  candidate: WriteupJudgeCandidate,
  grounding: WriteupGroundingContext,
) => Promise<LlmJudgeRubricResponse>;

export interface ScoreWriteupOptions {
  readonly judgeFn?: WriteupJudgeFn;
  readonly env?: Record<string, string | undefined>;
}

export interface WriteupJudgeResult {
  readonly ok: boolean;
  readonly verdict: "PASS" | "BLOCK";
  readonly mode: "deterministic" | "deterministic+llm_judge";
  readonly violations: ReadonlyArray<string>;
  readonly hallucinations: ReadonlyArray<string>;
}

const JARGON_PATTERNS: ReadonlyArray<readonly [string, RegExp]> = [
  ["JEV", /\bJEV\b/i],
  ["Sinkhorn", /\bSinkhorn(?:[-\s]*Knopp)?\b/i],
  ["Romano CQR", /\bRomano\s*CQR\b/i],
  ["HMNN", /\bHMNN\b/i],
  ["DropConnect", /\bDropConnect\b/i],
  ["10,000 worlds", /\b10,000\s*worlds\b/i],
];

const AI_FLUFF_PATTERNS: ReadonlyArray<readonly [string, RegExp]> = [
  ["delve", /\bdelve(?:s|d|ing)?\b/i],
  ["testament to", /\btestament\s+to\b/i],
  ["buckle up", /\bbuckle\s+up\b/i],
  ["game-changer", /\bgame[-\s]*changer\b/i],
  ["it's worth noting", /\bit['\u2019]s\s+worth\s+noting\b/i],
  ["in conclusion", /\bin\s+conclusion\b/i],
];

const RAW_HEX_64_RE = /\b[0-9a-f]{64}\b/i;

const POSITIVE_HEALTHY_PRAISE_RE =
  /\b(active|healthy|bellcow|full\s+go|full\s+workload|cleared|start(?:s|ing)?|lead\s+back|wr1|rb1|qb1|te1|featured|play\s+over|target\s+over)\b/i;

const NEGATION_EXCLUDED_RE =
  /\b(out|ruled\s+out|inactive|injured|doubtful|ir|scratched|excluded|absent|sidelined|missing)\b/i;

const NATURAL_FOOTBALL_RATE_SUFFIX_RE =
  /^\s*(?:man\s+coverage|zone\s+coverage|coverage|of\s+(?:passing\s+)?snaps|snaps|blitz(?:\s+rate)?|pressure|sack\s+rate|hit\s+and\s+sack|clean\s+cpoe|cpoe|rain|precip(?:itation)?|humidity|target\s+share|snap\s+share|route|no[-\s]*huddle|pass\s+rate|rush\s+rate|play[-\s]*action|dvoa|epa|ownership|proj(?:ected)?\s*own)/i;

const CONFIDENCE_PCT_DIRECT_RE =
  /(?:confidence|conviction|win\s*prob(?:ability)?|cover\s*prob(?:ability)?|probability|chance|confident|likely)\s*(?:is|of|at|:|=)?\s*-?\d+(?:\.\d+)?\s*%|-?\d+(?:\.\d+)?\s*%\s*(?:confidence|conviction|win\s*prob(?:ability)?|cover|chance|probability|confident|likely|edge)/gi;

function escapeRegex(s: string): string {
  return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function detectForbiddenPercentConfidence(text: string): string[] {
  const hits: string[] = [];
  const directMatches = text.match(CONFIDENCE_PCT_DIRECT_RE);
  if (directMatches) {
    for (const m of directMatches) {
      hits.push(`forbidden_percent_confidence:${m.trim()}`);
    }
  }
  const pctRe = /(-?\d+(?:\.\d+)?)\s*%/g;
  let match: RegExpExecArray | null;
  while ((match = pctRe.exec(text)) !== null) {
    const endIdx = match.index + match[0].length;
    const after = text.slice(endIdx, endIdx + 48);
    if (NATURAL_FOOTBALL_RATE_SUFFIX_RE.test(after)) {
      continue;
    }
    const startIdx = Math.max(0, match.index - 24);
    const windowStr = text.slice(startIdx, Math.min(text.length, endIdx + 24));
    if (/(?:man|zone|snap|blitz|cpoe|rain|precip|humidity|pressure|sack)/i.test(windowStr)) {
      continue;
    }
    const tag = `forbidden_percent_confidence:${match[0].trim()}`;
    if (!hits.includes(tag)) {
      hits.push(tag);
    }
  }
  return hits;
}

function extractNumericTokens(text: string): number[] {
  const out: number[] = [];
  const re = /(?:^|[\s:(+$@])([+-]?\d+(?:\.\d+)?)(?=$|[\s),.:;!?/])/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(text)) !== null) {
    const n = Number(m[1]);
    if (Number.isFinite(n)) out.push(n);
  }
  return out;
}

function checkExpectedNumbers(
  text: string,
  expectedNumbers: Readonly<Record<string, number>>,
  violations: string[],
): void {
  const citedNumbers = extractNumericTokens(text);
  for (const [label, expectedVal] of Object.entries(expectedNumbers)) {
    if (!Number.isFinite(expectedVal)) continue;
    const labelRegex = new RegExp( // nosemgrep
      `\\b${escapeRegex(label)}\\b[^\\d+-]{0,20}([+-]?\\d+(?:\\.\\d+)?)`,
      "gi",
    );
    let m: RegExpExecArray | null;
    let sawLabeledMention = false;
    while ((m = labelRegex.exec(text)) !== null) {
      sawLabeledMention = true;
      const cited = Number(m[1]);
      if (Number.isFinite(cited) && Math.abs(cited - expectedVal) > 0.25) {
        violations.push(
          `ungrounded_number_mismatch:${label}:expected=${expectedVal}:cited=${cited}`,
        );
      }
    }
    if (!sawLabeledMention) {
      const hasCloseMatch = citedNumbers.some((n) => Math.abs(n - expectedVal) <= 0.15);
      if (!hasCloseMatch && citedNumbers.length > 0 && /spread|total|line|odds|proj/i.test(label)) {
        // Check if text mentions the market keyword with a wildly different number
        const keyword = label.replace(/_/g, " ").split(/\s+/).pop() ?? label;
        const kwRe = new RegExp(`\\b${escapeRegex(keyword)}\\b[^\\d+-]{0,16}([+-]?\\d+(?:\\.\\d+)?)`, "gi"); // nosemgrep
        let km: RegExpExecArray | null;
        while ((km = kwRe.exec(text)) !== null) {
          const cited = Number(km[1]);
          if (Number.isFinite(cited) && Math.abs(cited - expectedVal) > 0.5) {
            violations.push(
              `ungrounded_number_mismatch:${label}:expected=${expectedVal}:cited=${cited}`,
            );
          }
        }
      }
    }
  }
}

function checkExcludedPlayers(
  text: string,
  excludedPlayers: ReadonlyArray<string>,
  violations: string[],
): void {
  for (const player of excludedPlayers) {
    const clean = player.trim();
    if (!clean) continue;
    const re = new RegExp(`\\b${escapeRegex(clean)}\\b`, "gi"); // nosemgrep
    let m: RegExpExecArray | null;
    while ((m = re.exec(text)) !== null) {
      const start = Math.max(0, m.index - 80);
      const end = Math.min(text.length, m.index + clean.length + 100);
      const context = text.slice(start, end);
      if (NEGATION_EXCLUDED_RE.test(context)) {
        continue;
      }
      if (POSITIVE_HEALTHY_PRAISE_RE.test(context)) {
        violations.push(`excluded_player_praised_healthy:${clean}`);
      } else {
        violations.push(`excluded_player_unqualified_mention:${clean}`);
      }
    }
  }
}

function parseJudgeJson(raw: string): LlmJudgeRubricResponse {
  const cleaned = raw
    .trim()
    .replace(/^```json\s*/i, "")
    .replace(/^```\s*/i, "")
    .replace(/\s*```$/i, "")
    .trim();
  const parsed = JSON.parse(cleaned) as Partial<LlmJudgeRubricResponse>;
  const verdict = parsed.verdict === "PASS" ? "PASS" : "BLOCK";
  const hallucinations = Array.isArray(parsed.hallucinations)
    ? parsed.hallucinations.map((h) => String(h))
    : [];
  return {
    verdict,
    factualGrounding: Number(parsed.factualGrounding ?? 0),
    injuryFreshness: Number(parsed.injuryFreshness ?? 0),
    editorialTone: Number(parsed.editorialTone ?? 0),
    hallucinations,
  };
}

export async function scoreWriteupAndSocialCandidate(
  candidate: WriteupJudgeCandidate,
  grounding: WriteupGroundingContext = {},
  options: ScoreWriteupOptions = {},
): Promise<WriteupJudgeResult> {
  const violations: string[] = [];
  const hallucinations: string[] = [];
  const fullText = [candidate.title, candidate.body].filter(Boolean).join("\n");

  // 1. Disallowed formatting & raw 64-hex hash exposure
  if (fullText.includes("--")) {
    violations.push("forbidden_double_dash");
  }
  if (/[\u2013\u2014]/.test(fullText)) {
    violations.push("forbidden_em_or_en_dash");
  }
  if (RAW_HEX_64_RE.test(fullText)) {
    violations.push("forbidden_raw_64_hex_hash");
  }
  if (/[^\x00-\x7F]/.test(fullText)) {
    violations.push("forbidden_non_ascii_character");
  }

  // 2. Banned % confidence (require XX/100)
  for (const hit of detectForbiddenPercentConfidence(fullText)) {
    violations.push(hit);
  }

  // Optional XX/100 conviction check if allowConvictionNumbers === false
  if (grounding.allowConvictionNumbers === false && /\b\d{1,3}\/100\b/.test(fullText)) {
    violations.push("conviction_numbers_disallowed_for_surface");
  }

  // 3. Internal jargon firewall
  for (const [label, pattern] of JARGON_PATTERNS) {
    if (pattern.test(fullText)) {
      violations.push(`forbidden_internal_jargon:${label}`);
    }
  }

  // 4. Generic AI fluff firewall
  for (const [label, pattern] of AI_FLUFF_PATTERNS) {
    if (pattern.test(fullText)) {
      violations.push(`forbidden_ai_fluff:${label}`);
    }
  }

  // 5. Numeric grounding check
  if (grounding.expectedNumbers) {
    checkExpectedNumbers(fullText, grounding.expectedNumbers, violations);
  }

  // 6. Excluded player praise/active check
  if (grounding.excludedPlayers && grounding.excludedPlayers.length > 0) {
    checkExcludedPlayers(fullText, grounding.excludedPlayers, violations);
  }

  // Layer 2: LLM-as-a-Judge (when judgeFn provided OR internal LLM configured)
  const env = options.env ?? process.env;
  const shouldRunJudge = Boolean(options.judgeFn) || isInternalLlmConfigured(env);
  if (!shouldRunJudge) {
    const ok = violations.length === 0;
    return {
      ok,
      verdict: ok ? "PASS" : "BLOCK",
      mode: "deterministic",
      violations,
      hallucinations,
    };
  }

  try {
    let rubric: LlmJudgeRubricResponse;
    if (options.judgeFn) {
      rubric = await options.judgeFn(candidate, grounding);
    } else {
      const systemPrompt = [
        "You are an editorial QA judge for Galaxy Sports Edge.",
        "Return strict JSON only with keys: verdict ('PASS' or 'BLOCK'), factualGrounding (0-100), injuryFreshness (0-100), editorialTone (0-100), hallucinations (string array).",
        "Block any ungrounded odds/stats, excluded players praised as active, internal math jargon, AI fluff, or % confidence.",
      ].join(" ");
      const userPrompt = JSON.stringify({
        surface: candidate.surface,
        matchup: candidate.matchup ?? null,
        title: candidate.title ?? null,
        body: candidate.body,
        grounding,
      });
      const res = await callInternalLlm({
        system: systemPrompt,
        user: userPrompt,
        temperature: 0,
        maxTokens: 220,
        env,
      });
      rubric = parseJudgeJson(res.text);
    }

    for (const h of rubric.hallucinations) {
      hallucinations.push(h);
    }
    if (rubric.verdict !== "PASS") {
      violations.push("llm_judge_verdict_block");
    }
    if (rubric.hallucinations.length > 0) {
      violations.push("llm_judge_hallucinations_detected");
    }
  } catch (err) {
    violations.push(
      `llm_judge_error:${err instanceof Error ? err.message : String(err)}`,
    );
  }

  const ok = violations.length === 0 && hallucinations.length === 0;
  return {
    ok,
    verdict: ok ? "PASS" : "BLOCK",
    mode: "deterministic+llm_judge",
    violations,
    hallucinations,
  };
}
