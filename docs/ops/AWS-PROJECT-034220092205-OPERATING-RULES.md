# AWS Project 034220092205 Operating Rules (us-east-2)

- **Project & Selected Region:** GSE operates inside AWS project `034220092205` (`hq@galaxysportsedge.com`), locked by Org SCP `p-tc2pk760` to selected Region `us-east-2` (Ohio). All Regional AWS resources (Bedrock, Lambda, S3, DynamoDB, IAM consumers) target `us-east-2` (except global Budgets/CloudFront/WAF or `--region us-east-1` for `agent-toolkit` CLI lookups).
- **Verified Bedrock Runtime & Quotas (`us-east-2`):** Live Converse works with zero verification hold on `us.anthropic.claude-haiku-4-5-20251001-v1:0`, `us.anthropic.claude-sonnet-4-6`, `us.anthropic.claude-opus-4-6-v1`, `us.amazon.nova-2-lite-v1:0`, and `us.amazon.nova-micro-v1:0`. Map `claude-opus-4-8` to `us.anthropic.claude-opus-4-6-v1` because `4-7`/`4-8`/`5*` carry `0.0` TPM on `bedrock-runtime`.
- **Hard Landmines:**
  1. Never delete `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY` from local `.env.local` (they belong to Neon S3 `AWS_ENDPOINT_URL_S3`).
  2. Never commingle GSI (501(c)(3) nonprofit) inside GSE's for-profit AWS project `034220092205` via tags alone; GSI requires a separate standalone AWS project.
  3. Never launch 24/7 GPU SageMaker endpoints, never apply 30-day Glacier transitions on small churned files, and never poll `aws ce get-cost-and-usage` in loops (`$0.01`/call).
  4. Always confirm with the founder before mutating Vercel Production env vars, creating cloud resources, deleting resources under 24h old, or spending cash outside credits.
