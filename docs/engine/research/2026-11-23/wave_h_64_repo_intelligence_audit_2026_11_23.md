# Wave H 64-Repo GitHub Intelligence Audit & Zero-Cost Integration (2026-11-23)

- **Unique GitHub Targets Audited:** `64` (`2` duplicate prompt links deduplicated: `aws/aws-sdk-java`, `aws/agent-toolkit-for-aws`)
- **AWS Cloud Spend Policy:** `$0` runtime AWS budget -- local emulation via `aws/aws-emulator` & startup-account isolation check (`034220092205`)
- **Mind Staging Shard:** `75` pure-ASCII JSONL records (`data/mind_staging/mind_2026_11_23_wave_h_64_repos_ocr_uq_sports_stream.jsonl`)
- **Matrix Registration:** `{"total_equations": 9963, "wave_h_registered": 11, "citable_verified": 2432, "computed": 5359, "load_bearing": 7791}`

## Wired Executable Improvements (Wave H)

1. **5-Backend OCR, PDF & Chart-VLM Router (`scripts/ops/unlimited_ocr_corpus_pipeline.py`):**
   - Supports `RustedBytes/unlimited-ocr-server` (`/ready`, `POST /v1/infer`, `GET /v1/jobs/{id}`), `baidu/Unlimited-OCR` SGLang `<PAGE><image>`, `opendatalab/MinerU` out-of-process CLI/HTTP, `hiroi-sora/Umi-OCR` (`/api/ocr`), and local `OpenBMB/MiniCPM-V` sports chart extraction.
2. **Google-Research Shift-UQ, Kelly BMAF, VC Compression, LLP, RLS, TimesX & Spatial RL Kernels (`intelligence/models/google_research_uq_and_decision_kernels.py`):**
   - Pure-NumPy implementations of `uq_shift_calibration_audit`, `business_metric_aware_kelly_loss`, `time_varying_drift_tracker`, `offline_online_abstention_bandit_gate`, `vc_sample_compression_bound`, `llp_bag_proportion_estimator`, `adaptive_online_dynamics_predictor`, and `timesx_peak_event_context_coverage`, wired additively into `verify_sniper_walkforward_2026.py` alongside `EQ-GR-FOOTBALL-RL-011`.
3. **Zero-Cost Sports Odds CDC Event Stream (`apps/web/lib/ev/odds-cdc-stream.ts` & `/api/ev/stream`):**
   - DynamoDB/Kinesis-style `INSERT`/`MODIFY` delta envelope + SSE endpoint (`?format=sse`) + local `aws/aws-emulator` `BatchWriteItem` serializer with fail-closed Pro redaction.

## Complete 64-Repo Inventory

| # | Repository | Domain | Stars | License | Status | GSE Role |
|---:|---|---|---:|---|---|---|
| 1 | `gemini-cli-extensions/stitch` | `stitch_ui_mcp` | 487 | `Apache-2.0` | `INGESTED_RUNBOOK` | Official Gemini CLI extension bridging Stitch projects, screens, and UI asset downloads into frontend sprints. |
| 2 | `davideast/stitch-mcp` | `stitch_ui_mcp` | 984 | `Apache-2.0` | `INGESTED_RUNBOOK` | Primary local TypeScript Stitch MCP CLI for previewing HTML/CSS screens and exporting design tokens into apps/web. |
| 3 | `Kargatharaakash/stitch-mcp` | `stitch_ui_mcp` | 122 | `MIT` | `INGESTED_REFERENCE` | Secondary community MIT Stitch MCP bridge evaluated alongside davideast/stitch-mcp. |
| 4 | `google-research/google-research` | `google_research_math` | 39268 | `Apache-2.0` | `WIRED_EXECUTABLE` | Adapts uq_benchmark_2019 (center-of-mass ECE, confidence curves), business_metric_aware_forecasting (Kelly surrogate), time_varying_optimization, and offline_online_bandits into intelligence/models/google_research_uq_and_decision_kernels.py. |
| 5 | `googleapis/googleapis` | `google_research_math` | 8844 | `Apache-2.0` | `INGESTED_CONTRACT` | Canonical gRPC/protobuf service contracts governing GCP Cloud Run Job scheduling and Vertex/Gemini integration. |
| 6 | `baidu/Unlimited-OCR` | `ocr_vlm_corpus` | 32540 | `MIT` | `WIRED_EXECUTABLE` | SGLang Unlimited-OCR-2 <PAGE><image> multi-page equation extraction protocol (ngram_size=35, page_token_id=128827) in unlimited_ocr_corpus_pipeline.py. |
| 7 | `RustedBytes/unlimited-ocr-server` | `ocr_vlm_corpus` | 53 | `Apache-2.0` | `WIRED_EXECUTABLE` | Rust Axum ONNX async OCR inference server client (/ready, POST /v1/infer, GET /v1/jobs/{id}) wired into unlimited_ocr_corpus_pipeline.py. |
| 8 | `opendatalab/MinerU` | `ocr_vlm_corpus` | 84210 | `AGPL-3.0_LEARN_ONLY` | `WIRED_OPTIONAL_SUBPROCESS` | Out-of-process HTTP/CLI math-PDF parser routing complex 2-column arXiv PDFs into clean Markdown (zero AGPL code vendored). |
| 9 | `tesseract-ocr/tesseract` | `ocr_vlm_corpus` | 77630 | `Apache-2.0` | `WIRED_FALLBACK` | Apache-2.0 CPU OCR engine fallback paired with scripts/ops/ocr_scanned_tesseract.py. |
| 10 | `hiroi-sora/Umi-OCR` | `ocr_vlm_corpus` | 48900 | `MIT` | `WIRED_EXECUTABLE` | Offline Windows HTTP OCR server (POST http://127.0.0.1:1224/api/ocr) wired cleanly for screenshot and table extraction. |
| 11 | `OpenBMB/MiniCPM-V` | `ocr_vlm_corpus` | 27185 | `Apache-2.0` | `WIRED_EXECUTABLE` | Local OpenAI-compatible vision client extracting NFL CPOE, YPRR, man/zone, and pressure chart data from screenshots. |
| 12 | `OpenBMB/MiniCPM` | `ocr_vlm_corpus` | 11914 | `Apache-2.0` | `INGESTED_REFERENCE` | On-device edge SLM backbone behind MiniCPM-V local structured document extraction. |
| 13 | `PaddlePaddle/ERNIE` | `ocr_vlm_corpus` | 7741 | `Apache-2.0` | `INGESTED_REFERENCE` | ERNIE 4.5 / ERNIEKit multimodal document understanding family complementing Unlimited-OCR-2. |
| 14 | `nghuyong/ERNIE-Pytorch` | `ocr_vlm_corpus` | 930 | `MIT` | `INGESTED_REFERENCE` | Lightweight PyTorch ERNIE text encoder reference for local entity normalization. |
| 15 | `aws-samples/amazon-dynamodb-store-stream-sports-data` | `aws_sports_streaming_ops` | 9 | `MIT-0` | `WIRED_EXECUTABLE` | Inspiration for zero-AWS-cost CDC odds delta stream (apps/web/lib/ev/odds-cdc-stream.ts + /api/ev/stream) using PK/SK keys and 1-year TTL. |
| 16 | `aws/aws-emulator` | `aws_sports_streaming_ops` | 9994 | `CC0-1.0` | `WIRED_EMULATOR_CONTRACT` | Zero-cost local AWS API emulator; odds-cdc-stream exports BatchWriteItem PutRequest envelopes compatible with local emulator validation. |
| 17 | `aws/agent-toolkit-for-aws` | `aws_sports_streaming_ops` | 3551 | `Apache-2.0` | `INGESTED_GUARDRAIL` | AWS MCP skills & guardrails strictly account-scoped via verify-aws-gse-isolation.mjs (startup account 034220092205 only). |
| 18 | `aws/tools-for-devops-agent` | `aws_sports_streaming_ops` | 147 | `Apache-2.0` | `INGESTED_RUNBOOK` | Incident response and root-cause skills cross-referenced against GSE Cloudflare /watchdog and Cloud Run health probes. |
| 19 | `aws/aws-sdk-pandas` | `aws_sports_streaming_ops` | 4124 | `Apache-2.0` | `INGESTED_REFERENCE` | Parquet/Arrow columnar ETL idioms aligned with GSE vectorized PBP workflows (no live AWS billing). |
| 20 | `aws/amazon-sagemaker-examples` | `aws_sports_streaming_ops` | 11021 | `Apache-2.0` | `INGESTED_REFERENCE` | Reference notebooks for model evaluation, calibration drift monitoring, and batch inference pipelines. |
| 21 | `aws/sagemaker-python-sdk` | `aws_sports_streaming_ops` | 2272 | `Apache-2.0` | `INGESTED_REFERENCE` | Python SDK patterns for container packaging and offline batch scoring; kept disabled unless funded by AWS startup credits. |
| 22 | `open-guides/og-aws` | `aws_sports_streaming_ops` | 36467 | `CC-BY-4.0` | `INGESTED_REFERENCE` | Practical AWS service selection & cost-trap checklist supporting zero-waste budget enforcement. |
| 23 | `aws/aws-cli` | `aws_sports_streaming_ops` | 17388 | `NOASSERTION` | `LOCAL_TOOL_VERIFIED` | Installed local AWS CLI v2 used read-only by verify-aws-gse-isolation.mjs. |
| 24 | `aws/aws-cdk` | `aws_sports_streaming_ops` | 12993 | `Apache-2.0` | `INGESTED_REFERENCE` | Typed TypeScript IaC construct pattern used upstream by the DynamoDB sports stream sample stack. |
| 25 | `aws/serverless-application-model` | `aws_sports_streaming_ops` | 9588 | `Apache-2.0` | `INGESTED_REFERENCE` | SAM serverless resource specification; kept zero-spend via Vercel/Cloudflare/GCP consolidation. |
| 26 | `aws/aws-sam-cli` | `aws_sports_streaming_ops` | 6745 | `Apache-2.0` | `INGESTED_REFERENCE` | Local Lambda invocation reference; paired mentally with aws-emulator without live AWS provisioning. |
| 27 | `aws/chalice` | `aws_sports_streaming_ops` | 11063 | `Apache-2.0` | `INGESTED_REFERENCE` | Python serverless handler routing reference; GSE runs live Python ML endpoints on GCP Cloud Run. |
| 28 | `aws/karpenter-provider-aws` | `aws_sports_streaming_ops` | 7735 | `Apache-2.0` | `INGESTED_REFERENCE` | Spot/node autoscaling reference; explicitly dormant during zero-waste Cloud Run consolidation. |
| 29 | `terraform-aws-modules/terraform-aws-eks` | `aws_sports_streaming_ops` | 5015 | `Apache-2.0` | `INGESTED_REFERENCE` | EKS Terraform reference module; not deployed while Cloud Run + Workers handle compute at near-zero cost. |
| 30 | `aws/s2n-tls` | `aws_sports_streaming_ops` | 4795 | `Apache-2.0` | `INGESTED_REFERENCE` | TLS/mTLS security baseline underpinning internal service transport expectations. |
| 31 | `aws/jsii` | `aws_sports_streaming_ops` | 2869 | `Apache-2.0` | `INGESTED_REFERENCE` | Polyglot TypeScript-to-Python API binding compiler reference. |
| 32 | `aws/aws-sdk-java-v2` | `aws_sports_streaming_ops` | 2632 | `Apache-2.0` | `INGESTED_REFERENCE` | Active non-blocking AWS SDK v2 for Java replacing EOL v1. |
| 33 | `aws/aws-sdk-ruby` | `aws_sports_streaming_ops` | 3653 | `Apache-2.0` | `INGESTED_REFERENCE` | Modular Ruby SDK reference. |
| 34 | `aws/aws-sdk-java` | `aws_sports_streaming_ops` | 4201 | `Apache-2.0` | `EOL_SUPERSEDED` | AWS SDK for Java 1.x (End-of-Life 2025-12-31) -- superseded by aws/aws-sdk-java-v2. |
| 35 | `aws/aws-sdk-js` | `aws_sports_streaming_ops` | 7598 | `Apache-2.0` | `EOL_SUPERSEDED` | Archived AWS SDK JS v2 (EOL 2025-09-08) -- sports stream consumer logic ported cleanly to pure TypeScript without aws-sdk. |
| 36 | `orgs/aws/projects/286` | `aws_sports_streaming_ops` | N/A | `UNKNOWN` | `UNTESTED_AUTH_SCOPE_REQUIRED` | AWS GitHub ProjectV2 #286; queued (needs read:project token scope via gh auth refresh -s read:project). |
| 37 | `aws-samples/sample-amazon-bedrock-for-beginners` | `aws_bedrock_agentcore_mcp` | 62 | `MIT-0` | `INGESTED_REFERENCE` | Amazon Bedrock Converse API & tool-use starter examples evaluated under $0 AWS runtime cash spend policy. |
| 38 | `awslabs/amazon-bedrock-agent-samples` | `aws_bedrock_agentcore_mcp` | 815 | `Apache-2.0` | `INGESTED_REFERENCE` | Multi-step Bedrock Agent orchestration notebooks and action-group schemas. |
| 39 | `awslabs/agentcore-samples` | `aws_bedrock_agentcore_mcp` | 3545 | `Apache-2.0` | `INGESTED_REFERENCE` | Amazon Bedrock AgentCore production session, sandbox, and memory isolation runtime patterns. |
| 40 | `aws-samples/sample-strands-agentcore-starter` | `aws_bedrock_agentcore_mcp` | 42 | `MIT-0` | `INGESTED_REFERENCE` | Full-stack Strands Agents + Bedrock AgentCore conversational template aligned with Nova dialogue guards. |
| 41 | `aws-samples/amazon-bedrock-rag` | `aws_bedrock_agentcore_mcp` | 213 | `MIT-0` | `INGESTED_REFERENCE` | Managed RAG chunking & retrieval pipeline architecture benchmarked against GSE pgvector + corpus staging. |
| 42 | `aws-samples/aws-genai-llm-chatbot` | `aws_bedrock_agentcore_mcp` | 1398 | `MIT-0` | `INGESTED_REFERENCE` | TypeScript multi-provider LLM & multi-RAG routing chassis studied for zero-retention provider failover. |
| 43 | `awslabs/mcp` | `aws_bedrock_agentcore_mcp` | 9944 | `Apache-2.0` | `INGESTED_GUARDRAIL` | Official AWS MCP servers catalog gated strictly to startup account 034220092205 via verify-aws-gse-isolation.mjs. |
| 44 | `awslabs/generative-ai-cdk-constructs` | `aws_bedrock_agentcore_mcp` | 543 | `Apache-2.0` | `INGESTED_REFERENCE` | Typed AWS CDK constructs for RAG and inference stacks kept dormant under zero-AWS-spend discipline. |
| 45 | `copybara-github` | `aws_bedrock_agentcore_mcp` | N/A | `Apache-2.0` | `INGESTED_PATTERN` | Google Copybara private-to-public automated scrubbing discipline mirrored by GSE Beexly/Sports -> Beexly/gse-public-nfl-feed boundary. |
| 46 | `google-research/google-research/tree/master/adaptive_prediction` | `google_research_deep_kernels` | 39268 | `Apache-2.0` | `WIRED_EXECUTABLE` | Online causal Recursive Least Squares dynamics estimator (adaptive_online_dynamics_predictor) for fast in-season team state adaptation. |
| 47 | `google-research/google-research/tree/master/TimesX/dataset_agent` | `google_research_deep_kernels` | 39268 | `Apache-2.0` | `WIRED_EXECUTABLE` | ICML 2026 event-centric peak coverage evaluator (timesx_peak_event_context_coverage) auditing residual spikes vs dome/weather/injury context. |
| 48 | `google-research/google-research/tree/master/Algorithms_and_Hardness_for_Learning_Linear_Thresholds_from_Label_Proportions` | `google_research_deep_kernels` | 39268 | `Apache-2.0` | `WIRED_EXECUTABLE` | NeurIPS 2022 LLP bag-proportion solver (llp_bag_proportion_estimator) recovering team/position weights from aggregate slate cover rates. |
| 49 | `google-research/google-research/commit/f4598eb0d4f8947b880cad470e157d37bd2f858b` | `google_research_deep_kernels` | 39268 | `Apache-2.0` | `WIRED_EXECUTABLE` | Cogentic Near-Quadratic Sample Compression for All VC Classes -> vc_sample_compression_bound generalization check on 111 OOS games. |
| 50 | `google-research/google-research/tree/master/activation_clustering` | `google_research_deep_kernels` | 39268 | `Apache-2.0` | `INGESTED_REFERENCE` | Unsupervised latent clustering (arXiv:2007.07477) studied for outlier game-regime & dome/outdoor cluster drift auditing. |
| 51 | `google-research/google-research/tree/master/Uboreshaji_Modeli` | `google_research_deep_kernels` | 39268 | `Apache-2.0` | `INGESTED_REFERENCE` | Modular PyTorch multimodal fine-tuning harness evaluated for chart-understanding vision backbones. |
| 52 | `google-research/google-research/commit/87e25a5ba04d2c4cf0108f0cec96d648fe2b945a` | `google_research_deep_kernels` | 39268 | `Apache-2.0` | `INGESTED_REFERENCE` | Multi-GPU FSDP2 SFT support for Gemma vision models inside Uboreshaji_Modeli. |
| 53 | `google-gemini/cookbook` | `google_genai_adk_football` | 17969 | `Apache-2.0` | `INGESTED_REFERENCE` | Canonical Gemini API structured-output, tool-calling, and context-caching cookbooks. |
| 54 | `googleapis/python-genai` | `google_genai_adk_football` | 4089 | `Apache-2.0` | `INGESTED_CONTRACT` | Official Python SDK for Google Gemini and Vertex AI inference pipelines. |
| 55 | `googleapis/js-genai` | `google_genai_adk_football` | 1717 | `Apache-2.0` | `INGESTED_CONTRACT` | Official TypeScript SDK for server-side Gemini/Vertex integration. |
| 56 | `google/adk-python` | `google_genai_adk_football` | 22328 | `Apache-2.0` | `INGESTED_ARCHITECTURE` | Google Agent Development Kit Python multi-agent workflow & evaluation architecture. |
| 57 | `google/adk-js` | `google_genai_adk_football` | 1489 | `Apache-2.0` | `INGESTED_ARCHITECTURE` | Google ADK TypeScript agent runtime aligned with Next.js workers. |
| 58 | `google/adk-go` | `google_genai_adk_football` | 8998 | `Apache-2.0` | `INGESTED_REFERENCE` | High-concurrency Go ADK multi-agent orchestration reference. |
| 59 | `google/adk-java` | `google_genai_adk_football` | 1779 | `Apache-2.0` | `INGESTED_REFERENCE` | Enterprise Java ADK agent runtime reference. |
| 60 | `GoogleCloudPlatform/generative-ai` | `google_genai_adk_football` | 17987 | `Apache-2.0` | `INGESTED_REFERENCE` | GCP Vertex AI & Cloud Run multimodal grounding and evaluation notebooks. |
| 61 | `GoogleCloudPlatform/terraform-genai-rag` | `google_genai_adk_football` | 125 | `Apache-2.0` | `INGESTED_REFERENCE` | Terraform GCP RAG architecture studied without provisioning extra paid GCP clusters. |
| 62 | `GoogleCloudPlatform/bigquery-ml-utils` | `google_genai_adk_football` | 47 | `Apache-2.0` | `INGESTED_REFERENCE` | BigQuery tabular feature transform and model evaluation SQL utilities. |
| 63 | `genkit-ai/genkit` | `google_genai_adk_football` | 6618 | `Apache-2.0` | `INGESTED_ARCHITECTURE` | Typed AI flow, schema validation, and eval trace framework across JS/Go/Python. |
| 64 | `google-research/football` | `google_genai_adk_football` | 3672 | `Apache-2.0` | `WIRED_EQUATION_KERNEL` | Multi-agent sports simulation & checkpoint potential shaping reward formulation mapped to EQ-GR-FOOTBALL-RL-011. |

## Zero-Cost Local Runbook (Stitch MCP, Local OCR/VLM, AWS Emulator)

- **Stitch UI MCP:** `npx @_davideast/stitch-mcp init` and `npx @_davideast/stitch-mcp serve -p <project-id>`
- **Local Umi-OCR Screenshot Server:** `http://127.0.0.1:1224/api/ocr` (`$env:UMI_OCR_URL = 'http://127.0.0.1:1224'`)
- **Rust Unlimited-OCR Server:** `$env:UNLIMITED_OCR_SERVER_URL = 'http://127.0.0.1:3000'`
- **Local MiniCPM-V Chart VLM:** `$env:MINICPM_V_URL = 'http://127.0.0.1:11434'`
- **AWS Account Isolation Check:** `node scripts/ops/verify-aws-gse-isolation.mjs`
