# AWS Project `034220092205` Read-Only Cost, IAM, S3, CloudWatch & Bedrock Audit (2026-11-26)

- **Project ID:** `034220092205` (`hq@galaxysportsedge.com`, CLI profile `gse`)
- **Plan & Credits:** `PAID / ACTIVE` | **`$199.93 USD` remaining credits** | `$0.0691` MTD pre-credit usage (`$0.00` net cash spend)
- **Selected Region:** `us-east-2` (Ohio), enforced by Org SCP `p-tc2pk760`
- **Audit Scope:** Strictly read-only CLI inspection across IAM, Cost/FreeTier/Budgets, Lambda, CloudWatch Logs (`us-east-2` + `us-east-1`), S3 + S3 Vectors, DynamoDB, EC2/VPC/RDS, and Bedrock (`us-east-2`)

## Ranked Savings & Hardening Table

| Rank | Priority | Area | Resource / Finding | Recommended Action | Est. Monthly Savings / Impact |
|---|---|---|---|---|---|
| 1 | **P0** | IAM Least-Privilege | `lambda/gse-web-app` runs with untagged `PowerUserRole` (`PowerUserAccess`) | Replace with scoped `gse-web-app-exec-role` (basic CloudWatch logs + `us-east-2` `bedrock:InvokeModel*` + `gse-table` RW, tagged `Project=GSE`), then detach `PowerUserAccess` | Critical blast-radius fix (`$0` cost) |
| 2 | **P0** | IAM Unused Role | `PowerUser-lambda-1` has `PowerUserAccess`, untagged, `RoleLastUsed: {}` | Delete dormant `PowerUser-lambda-1` role after owner approval; review `AWSEC2RoleforDefaultAWSServiceAccess` | Removes unused privileged role (`$0` cost) |
| 3 | **P0** | Auth & OIDC | `AccountMFAEnabled: 0` (root MFA off) and `Providers: 0` (no OIDC) | Enable MFA in AWS Settings; configure `token.actions.githubusercontent.com` OIDC for `Beexly/Sports` `main` using `infra/aws/us-east-2/` policies | Zero static keys, MFA root protection |
| 4 | **P1** | Neon Cold-Tiering | `public.odds` pre-Oct (`~2.30 GB`) + `lit.corpus_chunk` (`~4.51 GB`) = `6.81 GB` hot heap | Stream Zstd Parquet (`~1.36 GB` compressed) to S3 `us-east-2` (`~$0.031/mo` credit-covered) or R2 `gse-proof-exports` via `archive_neon_cold_tables_to_parquet.py` | Avoids `~$15.00/mo` Neon storage/compute tier pressure |
| 5 | **P1** | Bedrock Optimization | `88` active models in `us-east-2`; `opus-4-7`/`4-8`/`5*` at `0.0 TPM`; logging off | Enable Converse prompt caching (`<=90%` read discount), map `claude-opus-4-8` -> `us.anthropic.claude-opus-4-6-v1`, use 50%-off Batch Inference (`>=100` rows), keep logging off | `~$25.00/mo` token savings under `$199.93` credits |
| 6 | **P2** | S3 & S3 Vectors | `0` S3 buckets; S3 Block Public Access `4/4` ON; `0` S3 vector buckets | Preserve 4/4 BPA; enforce SSE-S3 + 7d abort-multipart + `Project=GSE` tags on new `us-east-2` buckets (never 30d Glacier on small churned files); evaluate S3 Vectors (`~$0.06/GB-mo`) post-Pinecone | Prevents Pinecone paid tier jump (`$0` idle today) |
| 7 | **P2** | Logs & VPC Hygiene | `/aws/lambda/gse-web-app` (`14d`, `1,201 B`), `us-east-1` (`0`), `gse-table` (`0` items), `launch-wizard-1` SG (`0` rules), `0` EC2/EIP/NAT/RDS | Retain `14d` log retention & `PAY_PER_REQUEST`; prune unused `launch-wizard-1` security group | Confirms `$0.00/mo` idle compute/NAT/EIP burn |
| 8 | **P3** | 501(c)(3) Boundary | GSI clinical/nonprofit workloads vs GSE `034220092205` | Maintain strict separate AWS project for GSI to protect TechSoup nonprofit credits and IRS private-inurement boundary | Compliance & nonprofit credit preservation |

## Budgets & Cost Controls Verified
- `GSE-monthly-budget` (`$20.00` limit, `$0.069` actual)
- `gse-zero-spend-excl-credits` (`$1.00` limit, `$0.069` actual)
- Cost Anomaly Monitor `gse-all-services-monitor` active (`0` anomalies)
- Machine-readable receipt: `data/ops/aws_034220092205_audit_2026_11_26.json`
