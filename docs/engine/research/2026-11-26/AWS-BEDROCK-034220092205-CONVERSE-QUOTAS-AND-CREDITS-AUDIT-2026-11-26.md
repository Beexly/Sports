# AWS Bedrock Account 034220092205 Converse, Quota & Credits Audit (2026-11-26)

Date: 2026-11-26 (Audited 18:41 CST - 18:47 CST / 00:41Z - 00:47Z)
AWS Account: `034220092205` (`hq@galaxysportsedge.com`, Org `o-1x2tqxhman`, Role `AccountFullAccessRole`)

---

## Executive Findings (Live AWS CLI & Codebase Audit)

1. **AWS Account Verification Hold Blocking Live Inference (`AccessDeniedException`):**
   - Running `aws bedrock-runtime converse --region us-east-1 --inference-config '{"maxTokens":16,"temperature":0}'` against both `us.anthropic.claude-haiku-4-5-20251001-v1:0` and `us.anthropic.claude-sonnet-4-6` succeeded past SCP evaluation (`p-tc2pk760` did NOT deny `Converse`), but failed with:
     `Your account is currently being verified. Verification normally takes less than 2 hours. Until your account is verified, you may not have access to this operation. If you are still receiving this message after more than 2 hours, please let us know by writing to aws-verification@amazon.com.`
   - Founder follow-up: confirm verification email or write to `aws-verification@amazon.com` citing Account ID `034220092205`.

2. **Bedrock Quotas & Critical `0.0 TPM` Trap Avoided (`us-east-1`):**
   - `us.anthropic.claude-sonnet-4-6` & `global.anthropic.claude-sonnet-4-6`: **6,000,000 TPM / 50 RPM** (`L-15B8E632`, `L-7BEE40FB`).
   - `us.anthropic.claude-haiku-4-5-20251001-v1:0` & `global.anthropic.claude-haiku-4-5-20251001-v1:0`: **5,000,000 TPM / 50 RPM** (`L-58BE175A`, `L-9A11C666`).
   - `us.anthropic.claude-opus-4-6-v1` & `global.anthropic.claude-opus-4-6-v1`: **3,000,000 TPM / 25 RPM** (`L-0AD9BBE8`, `L-3DCCFAA4`).
   - **CRITICAL:** `claude-opus-4-7`, `claude-opus-4-8`, `claude-sonnet-5`, `claude-sonnet-5-5`, and `claude-haiku-5-5` currently show **`0.0` TPM** on `bedrock-runtime` in `us-east-1`. Because `apps/web/lib/claude-api/model-router.ts` defaults `MODELS.opus` to `claude-opus-4-8`, mapping `claude-opus-4-8` to `us.anthropic.claude-opus-4-6-v1` (or switching `MODEL_OPUS`) prevents immediate `ThrottlingException` until `bedrock-runtime` Opus 4.7/4.8 quotas are raised (or `bedrock-mantle` is wired).

3. **Org SCP `p-tc2pk760` Boundaries & IAM Posture:**
   - Explicit SCP denies on `bedrock:GetModelInvocationLoggingConfiguration`, `bedrock:ListGuardrails`, and `bedrock:ListKnowledgeBases`. Managed Knowledge Bases and Guardrails management are therefore blocked under the current org SCP, whereas `bedrock-runtime` Converse/InvokeModel is scoped for app inference once account verification clears.
   - `aws iam list-users` returned `[]` (`0` IAM users), `aws iam list-open-id-connect-providers` returned `[]` (`0` OIDC providers), and Vercel Production has `CLAUDE_PROVIDER=true` + `BEDROCK_MODEL_MAP=true` but `AWS_ACCESS_KEY_ID=false`, `AWS_SECRET_ACCESS_KEY=false`, `AWS_REGION=false`, `AWS_BEDROCK_REGION=false`.
   - Result: all production Claude traffic falls back to direct Anthropic cash (`Amazon Bedrock` Nov 2026 MTD spend = `$0.00`; Budgets `GSE-monthly-budget` $20 and `gse-zero-spend-excl-credits` $1 both `HEALTHY` at `$0.069` actual).

4. **Production Hardening Landed in `apps/web/lib/claude-api/`:**
   - Upgraded [bedrock.ts](apps/web/lib/claude-api/providers/bedrock.ts) and [messages.ts](apps/web/lib/claude-api/messages.ts) to support **Bedrock Converse API** (`callBedrockConverse` / `BEDROCK_API_MODE=converse` alongside backward-compatible `invoke`), explicit positive-integer `maxTokens` enforcement (`assertValidMaxTokens`), optional `1h` prompt-cache TTL + returned `cacheReadInputTokens`/`cacheWriteInputTokens` telemetry, and bounded transient retries (`429`/`5xx`, never `400`/`403`).
   - Fixed [credit-pool.ts](apps/web/lib/claude-api/credit-pool.ts) `creditPoolForModel()` so `global.anthropic.*`, `us-gov.anthropic.*`, and Bedrock `arn:aws:bedrock:...` IDs are properly attributed to `"aws_activate"` instead of misclassifying credit burn as `"anthropic_direct"` cash.

---

## Verified Quota-Safe `BEDROCK_MODEL_MAP` & Next Activation Steps

```json
{
  "claude-haiku-4-5-20251001": "us.anthropic.claude-haiku-4-5-20251001-v1:0",
  "claude-sonnet-4-6": "us.anthropic.claude-sonnet-4-6",
  "claude-opus-4-6": "us.anthropic.claude-opus-4-6-v1",
  "claude-opus-4-8": "us.anthropic.claude-opus-4-6-v1"
}
```

1. Resolve AWS account verification hold (`aws-verification@amazon.com` for `034220092205`) and re-run `aws bedrock-runtime converse --region us-east-1 --model-id us.anthropic.claude-haiku-4-5-20251001-v1:0 --messages '[{"role":"user","content":[{"text":"Reply with exactly OK"}]}]' --inference-config '{"maxTokens":16,"temperature":0}'`.
2. Provision least-privilege Bedrock caller credentials in account `034220092205` (scoped strictly to `bedrock:InvokeModel` and `bedrock:InvokeModelWithResponseStream` on `us.anthropic.*` / `global.anthropic.*`, or Vercel OIDC role) and populate Vercel Production: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_BEDROCK_REGION=us-east-1`, `BEDROCK_API_MODE=converse`, `BEDROCK_MAX_RETRIES=2`, and `BEDROCK_MODEL_MAP` above.
