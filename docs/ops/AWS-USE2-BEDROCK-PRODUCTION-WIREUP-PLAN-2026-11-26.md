# AWS us-east-2 Credit-Backed Production Wire-Up Plan (2026-11-26)

## 1. Verified Live AWS Project State (Read-Only CLI Audit)

- **AWS Project:** `034220092205` (`hq@galaxysportsedge.com`, profile `gse`)
- **Selected Region:** `us-east-2` (Ohio; locked by Org SCP `p-tc2pk760`)
- **Plan State (`aws freetier get-account-plan-state --profile gse`):** `accountPlanType = "PAID"`, `accountPlanStatus = "ACTIVE"`, `accountPlanRemainingCredits = $199.93 USD` (`$0.00` net MTD cash spend).
- **Existing OIDC Providers:** `[]` (none configured yet).
- **Existing S3 Buckets:** none yet; Account S3 Block Public Access is ON (4/4 flags `true`).
- **Live Verified Bedrock Models (`us-east-2`, zero verification hold):**
  - `us.anthropic.claude-haiku-4-5-20251001-v1:0` (5M TPM / 50 RPM; Batch 100-100,000 records, 1 GB input / 5 GB job)
  - `us.anthropic.claude-sonnet-4-6` (6M TPM / 50 RPM; Batch 100-100,000 records, 1 GB input / 5 GB job)
  - `us.anthropic.claude-opus-4-6-v1` (3M TPM / 25 RPM; fallback target for `claude-opus-4-8` because `4-7`/`4-8`/`5*` have `0.0` TPM on `bedrock-runtime`)
  - `us.amazon.nova-2-lite-v1:0` (200 RPM / 8M global TPM; Batch 100-100,000 records, 1 GB input)
  - `us.amazon.nova-micro-v1:0` (fast low-cost classification)

---

## 2. Least-Privilege Keyless CI/CD & Bedrock IAM Templates (Ready for Approval)

Declarative policies prepared under `infra/aws/us-east-2/`:
1. `github-oidc-sports-main-trust.json`: Trust policy for `token.actions.githubusercontent.com` restricted strictly to `repo:Beexly/Sports:ref:refs/heads/main`.
2. `bedrock-caller-policy.json`: Allows `bedrock:InvokeModel` and `bedrock:InvokeModelWithResponseStream` ONLY on the 5 verified `us.anthropic.*` / `us.amazon.nova*` inference profiles and foundation models, conditioned on `aws:RequestedRegion = "us-east-2"`.
3. `bedrock-batch-service-role-trust.json` & `bedrock-batch-s3-policy.json`: Service role for `bedrock.amazonaws.com` with `aws:SourceAccount = "034220092205"` and `aws:SourceArn` confused-deputy guards, scoped to `s3://gse-bedrock-batch-034220092205-use2/input/*` and `output/*`.

### Commands Held Pending Founder Approval (NOT Executed)

```powershell
# 1) Create GitHub OIDC provider (idempotent once per project)
aws iam create-open-id-connect-provider --profile gse --url https://token.actions.githubusercontent.com --client-id-list sts.amazonaws.com --tags Key=Project,Value=GSE Key=Owner,Value=Garrett Key=CostCenter,Value=GSE-Core

# 2) Create GitHub Actions CI/CD role for Beexly/Sports main
aws iam create-role --profile gse --role-name GSEGitHubActionsMainRole --assume-role-policy-document file://infra/aws/us-east-2/github-oidc-sports-main-trust.json --tags Key=Project,Value=GSE Key=Owner,Value=Garrett Key=CostCenter,Value=GSE-Core
aws iam put-role-policy --profile gse --role-name GSEGitHubActionsMainRole --policy-name GSEBedrockInvokeUsEast2 --policy-document file://infra/aws/us-east-2/bedrock-caller-policy.json

# 3) Create us-east-2 S3 bucket for Bedrock Batch Inference (50% token discount)
aws s3api create-bucket --profile gse --region us-east-2 --bucket gse-bedrock-batch-034220092205-use2 --create-bucket-configuration LocationConstraint=us-east-2
aws s3api put-public-access-block --profile gse --bucket gse-bedrock-batch-034220092205-use2 --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-encryption --profile gse --bucket gse-bedrock-batch-034220092205-use2 --server-side-encryption-configuration '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'
aws s3api put-bucket-tagging --profile gse --bucket gse-bedrock-batch-034220092205-use2 --tagging 'TagSet=[{Key=Project,Value=GSE},{Key=Owner,Value=Garrett},{Key=CostCenter,Value=GSE-Core}]'
aws s3api put-bucket-lifecycle-configuration --profile gse --bucket gse-bedrock-batch-034220092205-use2 --lifecycle-configuration '{"Rules":[{"ID":"AbortIncompleteMPU7d","Status":"Enabled","Filter":{"Prefix":""},"AbortIncompleteMultipartUpload":{"DaysAfterInitiation":7}}]}'

# 4) Create Bedrock Batch service role
aws iam create-role --profile gse --role-name GSEBedrockBatchRole --assume-role-policy-document file://infra/aws/us-east-2/bedrock-batch-service-role-trust.json --tags Key=Project,Value=GSE Key=Owner,Value=Garrett Key=CostCenter,Value=GSE-Core
aws iam put-role-policy --profile gse --role-name GSEBedrockBatchRole --policy-name GSEBedrockBatchS3Access --policy-document file://infra/aws/us-east-2/bedrock-batch-s3-policy.json
```

---

## 3. Vercel Production Env Plan (Awaiting Approval Before Mutating)

Current Vercel Production (`sports-web`) check showed `CLAUDE_PROVIDER` and `BEDROCK_MODEL_MAP` set `111d` ago, with no `AWS_BEDROCK_REGION`, `BEDROCK_API_MODE`, `BEDROCK_MAX_RETRIES`, or scoped Bedrock credentials.

Proposed Vercel Production env values:
- `AWS_BEDROCK_REGION=us-east-2`
- `BEDROCK_API_MODE=converse`
- `BEDROCK_MAX_RETRIES=2`
- `BEDROCK_MODEL_MAP={"claude-haiku-4-5-20251001":"us.anthropic.claude-haiku-4-5-20251001-v1:0","claude-sonnet-4-6":"us.anthropic.claude-sonnet-4-6","claude-opus-4-6":"us.anthropic.claude-opus-4-6-v1","claude-opus-4-8":"us.anthropic.claude-opus-4-6-v1"}`
- Auth note: `apps/web/lib/claude-api/provider-config.ts` currently reads `AWS_ACCESS_KEY_ID` + `AWS_SECRET_ACCESS_KEY` (+ optional `AWS_SESSION_TOKEN`) for SigV4 signing in `bedrock.ts`. Either supply a dedicated Vercel runtime Bedrock role/STS exchange (by adding Vercel OIDC `sts:AssumeRoleWithWebIdentity` in `bedrock.ts`) OR scoped credentials created solely for `GSEBedrockRuntimeCaller` (`bedrock-caller-policy.json`). NEVER copy `.env.local` Neon S3 `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY` into Bedrock config.

---

## 4. Hard Governance Landmines

1. **Neon S3 Keys in `.env.local`:** `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` in `C:\Users\Garrett\Sports\.env.local` are Neon S3 storage credentials paired with `AWS_ENDPOINT_URL_S3`. NEVER delete them.
2. **GSI 501(c)(3) Legal Separation:** Project `034220092205` is strictly for-profit Galaxy Sports Network LLC / GSE. GSI (501(c)(3) nonprofit) MUST run in a separate standalone AWS project/account to prevent IRS private inurement and protect TechSoup Nonprofit credit eligibility.
3. **Storage & Cost Hygiene:** Keep all Regional resources in `us-east-2`. Never create 24/7 GPU SageMaker endpoints, never apply Glacier 30-day transitions on small churned files (90-day/128KB penalty), and never poll `aws ce get-cost-and-usage` repeatedly (`$0.01`/call).
