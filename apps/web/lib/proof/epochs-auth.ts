import { timingSafeEqual } from "node:crypto";
import { authorizeB2bApiKey, extractB2bApiKey } from "@/lib/b2b/api-key-auth";

export interface ProofApiKeyDecision {
  readonly authorized: boolean;
  readonly authenticated: boolean;
  readonly reason?: string;
}

function matchesDedicatedProofKey(
  presented: string,
  env: Record<string, string | undefined>,
): boolean {
  const dedicated = env["GSE_PROOF_API_KEY"]?.trim() ?? "";
  if (!dedicated) return false;
  const a = Buffer.from(presented);
  const b = Buffer.from(dedicated);
  return a.length === b.length && timingSafeEqual(a, b);
}

/**
 * Guard for GET /api/proof/epochs:
 * - If a caller presents `x-api-key` or `Authorization: Bearer ...`, validate it
 *   in constant time against `GSE_B2B_API_KEYS` or `GSE_PROOF_API_KEY` and fail
 *   closed (401) when invalid.
 * - If `GSE_PROOF_EPOCHS_REQUIRE_API_KEY === "true"`, anonymous requests are
 *   denied with 401.
 * - Otherwise anonymous public proof inspection is allowed under a stricter
 *   per-IP rate limit via `clientIp(req)`.
 */
export function verifyApiKey(
  req: Request,
  env: Record<string, string | undefined> = process.env,
): ProofApiKeyDecision {
  const presented = extractB2bApiKey(req);
  const requireKey = env["GSE_PROOF_EPOCHS_REQUIRE_API_KEY"] === "true";

  if (presented !== null) {
    const ok = authorizeB2bApiKey(req, env) || matchesDedicatedProofKey(presented, env);
    if (!ok) {
      return { authorized: false, authenticated: false, reason: "invalid_api_key" };
    }
    return { authorized: true, authenticated: true };
  }

  if (requireKey) {
    return { authorized: false, authenticated: false, reason: "missing_api_key" };
  }

  return { authorized: true, authenticated: false };
}
