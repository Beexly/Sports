# GitHub Lane Supplement, 60-Day Master Sweep

Built 2026-11-24. Sources the GitHub lane missed, per the completeness audit (audit-completeness.md items M3, M7, M15, M17, M18). Every count below comes from parsing the files named, not estimates. Status tags: NEW means the repo is not among lane-github.md's 469; ALREADY means it is.

## Working notes

- lane-github.md enumerated list extracted to a dedupe set of owner/repo strings (lowercased for comparison; display case preserved from the source that named the repo first in this supplement).

## M7. repo-batch-2026-11-07 (S150 repo batch review, 2026-11-07)

Source: ~/workspace/repo-batch-2026-11-07/ REVIEW.md plus cluster-a.md through cluster-f.md. Verified count: 34 dossiers (cluster headers enumerate 5 + 5 + 6 + 6 + 6 + 6 = 34, matching the REVIEW.md headline of 34). Each entry: repo | status vs the 469 | the dossier's one-line verdict or subject (from REVIEW.md).

Count for this source: 34 repos; 32 NEW, 2 ALREADY (Zackriya-Solutions/meetily, dragonked2/alphacode).

- Orkas-AI/Orkas | NEW | TEST. Desktop agent commander: auto-advance picks up the next to-do itself; automations on hourly/daily/weekly/monthly cycles with missed-run catch-up; drives Claude Code, Codex, OpenCode, Hermes-Agent.
- rome-os/rome | NEW | TEST. Persistent agents, scheduled tasks/routines, follow-through loops; Docker self-host; Rome Cloud origin/signer dependency must be audited before trust.
- vstorm-co/agenticos | NEW | TEST. Autonomy with policy gates (budgets, approval policies, audit log); the batch's native scheduler: routines plus GitHub/Gmail/webhook triggers and a job queue.
- BotHarness/DeepSeekBot | NEW | TEST. Delegated tasks executed alone, report returned, asks only at decision points; bots create scheduled tasks from one sentence.
- milind-soni/OpenMausBot | NEW | TEST. Computer-use hands (cloud/local desktops operated end to end) exposed through an MCP server; scheduling once / selected weekdays / every 5 to 1,440 minutes; largest security surface in the batch. Also appears in M18 (cloned there); counted once in the union.
- HarnessMD/munder-difflin | NEW | TEST. Per-agent autonomy leash where only spend, destructive ops, and scope escalations surface; scheduled missions plus heartbeat, per-period token budgets.
- a5c-ai/babysitter | NEW | ADOPT-CANDIDATE. The foreman: multi-step runs inside code-defined workflows with quality gates and human breakpoints over the existing harnesses; no scheduler of its own.
- paperclipai/paperclip | NEW | Settled verdict stands (bounded pilot; n8n stays the automation backbone); new fact: Scheduled Routines are now a headline feature (cron/webhook/API triggers with concurrency and catch-up policies).
- ltjed/freephdlabor | NEW | TEST for the GSI autonomous deep-research slot: one launch runs hypothesis to experiments to paper via a ManagerAgent and five specialist agents; no scheduler.
- idosal/git-mcp | NEW | TEST. Read-only docs/code search over any public repo, hosted free or self-hostable; grounds the coding agents already in use.
- leepokai/Codync | NEW | TEST (bounded pilot). Delegation layer: message existing agents as bots from a phone, with done/needs-you push; approval cards are human gates by design.
- modelflare-ai/AnyModelBot | NEW | WATCH. Most exact feature match in the batch (timed rules, background tasks, budgets, needs-you queue) but the repo is 11 days old and its default model route is the author's own paid gateway.
- agent0ai/agent-zero | NEW | WATCH. Full autonomy (own Linux computer, multi-agent delegation) and scheduled operations named, but the largest security surface in its cluster and an unsettled license (API says NOASSERTION, README claims MIT).
- dragonked2/alphacode | ALREADY | WATCH. Non-interactive runs plus built-in cron/schedule tools; duplicates the coding-agent seat; shell, browser, and desktop control surface.
- elie222/rakazo | NEW | WATCH. Persistent bots with browser/terminal/desktop access and peer delegation on README evidence; routines named but cadence mechanics undocumented.
- khoj-ai/khoj | NEW | WATCH. Second-brain platform with native automations (the only scheduler in its cluster), but it duplicates the orchestration seat, memory, and crons; AGPL-3.0.
- Zackriya-Solutions/meetily | ALREADY | WATCH. Local-only meeting transcription (MIT, actively maintained); duplicates the connected Granola slot but is the privacy-superior fallback; MCP/CLI/webhook integrations are paid Pro only.
- egoist/lorca | NEW | WATCH. E2E-encrypted agent chat with paired-machine runners handing work to each other; a replacement console for the seat already held, not an added hand.
- Th0rgal/orb | NEW | WATCH. No license (learn-only); durable-mission wake-ups plus crash-resume are the best design reference in the batch for work that keeps going unattended.
- PleasePrompto/notebooklm-mcp | NEW | WATCH. Fills the empty slot of agents querying NotebookLM with citations, but the repo is archived/unmaintained since Sept 2026 and holds a full Google session in an unencrypted Chrome profile.
- agentlas-ai/Agentlas-OS | NEW | WATCH. Boldest autonomy claim in the batch (goal trees running for weeks) and the least proven; the repo itself calls long-run performance unverified; full computer-use plus AI account sign-ins.
- Significant-Gravitas/AutoGPT | NEW | CATALOG-ONLY. The maintained product is now a Polyform Shield platform (only legacy classic/ is MIT) with human review in the loop by design; duplicates the orchestration seat.
- Fosowl/agenticSeek | NEW | CATALOG-ONLY. Real session-scoped autonomy, no scheduling; GPL-3.0; maintainer calls it a zero-roadmap side project; can import browser logins.
- agentuniverse-ai/agentUniverse | NEW | CATALOG-ONLY. A developer framework (nothing runs out of the box); Apache-2.0; steal the PEER/DOE patterns.
- AstrBotDevs/AstrBot | NEW | CATALOG-ONLY. An IM chatbot platform (QQ/WeChat/Telegram) that acts when invoked; AGPL-3.0; not unattended hands.
- agent-room-alkl/agent-room | NEW | CATALOG-ONLY. Reactive agent chat (listen loops, webhook wake); duplicates the MCP bus and the SwarmChat lane already in the corpus.
- pdparchitect/noodle | NEW | CATALOG-ONLY. Credible persistent-agent suite, approval-first, but every app requires macOS 26 and the fleet has no Mac.
- PX4/PX4-Autopilot | NEW | CATALOG-ONLY. Drone flight firmware; one-line adjacency only, as the canonical open flight-simulation base (SITL) if GSI ever goes robotics.
- onestardao/WFGY | NEW | CATALOG-ONLY. Prompt/protocol documents; its engine is admittedly unreleased (claim-vs-repo mismatch); NOASSERTION license, learn-only.
- daveshap/OpenAI_Agent_Swarm | NEW | CATALOG-ONLY. Archived Feb 2024; aspirational design prose.
- e2b-dev/awesome-ai-agents | NEW | CATALOG-ONLY. A list; its value is as the sourcing catalog for future hands.
- davideuler/awesome-assistant-api | NEW | CATALOG-ONLY. 2023 Colab demos teaching OpenAI's deprecated Assistants API; dormant since Jan 2024.
- Blur009/Blur-AutoClicker | NEW | CATALOG-ONLY. A click metronome: blind coordinate clicks at up to 500 CPS break on any UI change; a finger, not a hand.
- itbrowser-net/undetectable-fingerprint-browser | NEW | HARD CAUTION. Anti-detect Chromium marketed for ban evasion/multi-accounting; no license; dormant since Apr 2025; the source is not in the repo (prebuilt anonymous binary); no fleet use without Garrett's explicit word.

## M18. launches-2026-11-10 repo batches 2 and 3 (2026-11-10)

Source: ~/workspace/launches-2026-11-10/. repos-batch-2/DOSSIER.md dossiers exactly 3 repos and repos-batch-3/DOSSIER.md exactly 2; all 5 are also cloned on disk (origins read from each clone's .git). Three sibling directories (fluidx3d/, openmausbot/, jev-browser/) hold a DOSSIER.md plus a clone each. Three further sibling directories (freeaskinternet/, openscreen/, lima/) hold a DOSSIER.md only, no clone; they are enumerated here as their own subgroup because they are part of the same launches tree the audit flagged.

Count for this source: 11 repos; 11 NEW, 0 ALREADY. One of them (milind-soni/OpenMausBot) is the same repo dossiered in M7, so this source adds 10 distinct repos beyond M7.

Batch 2 (dossiered and cloned):
- OpenRaiser/PaperFit | NEW | TEST. LaTeX document workflow tool (layout detection, rule engine, semantic polish agents); most mature repo in batch 2, downstream QA role, no extraction value. Clone origin verified: repos-batch-2/PaperFit.
- River-Du/PeckTeX | NEW | CATALOG. GUI crop-and-recognize formula-to-LaTeX app; no local model or formula engine, it is a generic OpenAI-SDK client pointed at user-supplied VLM APIs. Clone origin verified: repos-batch-2/PeckTeX.
- csukingzq/dsh-pdf-translator | NEW | CATALOG, design harvest (conditional TEST). PDF translator emitting block-level structured JSON with stable IDs and page/region provenance plus .tex; output shape closest to the fold's record discipline. Clone origin verified: repos-batch-2/dsh-pdf-translator.

Batch 3 (dossiered and cloned):
- Huoyuuu/zotero-ai-latex | NEW | CATALOG. Zotero-integrated AI LaTeX helper; human-scale front end over other people's models. Clone origin verified: repos-batch-3/zotero-ai-latex.
- SSD-new/LaTexVision | NEW | CATALOG. Single-image to LaTeX front end over a local Qwen2.5-VL endpoint or Gemini; one week of work, dormant about 10 months, 0 stars. Clone origin verified: repos-batch-3/LaTexVision.

Sibling clones (dossiered and cloned):
- ProjectPhysX/FluidX3D | NEW | LEARN-ONLY. Lattice Boltzmann computational fluid dynamics solver running on any OpenCL device; its license bars every commercial path, research/learning use only. Clone origin verified: fluidx3d/repo.
- milind-soni/OpenMausBot | NEW | TEST. Same repo as the M7 dossier (fleet evaluation dossier here, cloned 2026-11-10); counted once in the union. Clone origin verified: openmausbot/repo.
- tontoko/jev-browser | NEW | Dossiered (read-only dissection). Browser-automation library on Playwright where the model only chooses among observed candidates; ships a TypeScript SDK, a persistent CLI, and an MCP server; native ops need no AI key. Clone origin verified: jev-browser/src.

Sibling dossiers, no clone:
- nashsu/FreeAskInternet | NEW | Dossier only. Locally run Perplexity-style answer engine: a local SearXNG searches multiple engines, pages are fetched and extracted, an LLM writes a cited answer; Apache-2.0.
- getopenscreen/openscreen | NEW | Dossier only. Free open-source desktop screen recorder and editor (auto-zooms, on-device Whisper captions, GPU-rendered export) with a headless CLI, an MCP server, and an agent skill; MIT.
- lima-vm/lima | NEW | Dossier only. ADOPT for the Windows box as the fleet's local-VM layer (many clean, disposable, resource-capped Linux machines on one computer); cannot run on the Motif host, which has no virtualization. Apache-2.0, CNCF incubating.

## M17. Cloned repos with zero lane-github mentions

Every clone below was verified on disk this pass: the directory exists, it has a .git, and the origin read from that .git matches the owner/repo named. One-liners are from each clone's README head.

Count for this source: 12 repos; 12 NEW, 0 ALREADY. (The M15 clones greerreNFL/nfeloml and kv1514/Arbitrage-Engine are listed here as the task grouped them, and sportsdataverse/sportsdataverse-py is handled under M15 because it was already counted.)

- browser-use/jev-ultrafast | NEW | Clone at ~/workspace/jev-ultrafast, origin verified. A browser agent with a dynamic, indexed action space: TypeSafe's Jev picks an operation and an element, a small LLM writes text only for TYPE_TEXT (Browser Use x TypeSafe).
- agentscope-ai/DojoZero | NEW | Clone at ~/workspace/dojozero-teardown, origin verified; the tree carries a teardown REPORT.md. A platform for hosting AI agents that run continuously on realtime data to reason about future outcomes and act on them, with live and replay trials across NBA, NFL, NCAA, and FIFA World Cup-style events.
- Shubhamsaboo/awesome-llm-apps | NEW | Clone at ~/workspace/awesome-apps-gse/awesome-llm-apps, origin verified. 100+ open-source AI agents, agent skills, and RAG apps, hand-built and tested end to end, Apache-2.0.
- XiaomiMiMo/verl | NEW | Clone at ~/workspace/mimo-verl, origin verified. Agentic RL training code for MiMo; a fork of verl-project/verl adding reproduction code for five RL environments.
- CopilotKit/OpenDots | NEW | Clone at ~/workspace/opendots, origin verified. An open-source template for always-on AI coworkers: persistent agents, each with its own computer, moving between text, calls, and Slack.
- strelov1/freehire-mcp | NEW | Clone at ~/workspace/tests/freehire/freehire-mcp, origin verified. An MCP server over the freehire.me job API, usable by any MCP host.
- strelov1/freehire-cli | NEW | Clone at ~/workspace/tests/freehire/freehire-cli, origin verified. A small Go CLI over the freehire.me job API so an agent (or a human) can search, open, and apply to jobs from the terminal without a browser.
- jrakestr/nfl-edge | NEW | Clone at ~/workspace/dk-dfs-sims-deepseek/repos/nfl-edge, origin verified. One NFL game simulator with four views (game lines, player props, DFS classic, showdown) all derived from the same correlated draws.
- bpattypick/dfs_opto | NEW | Clone at ~/workspace/dk-dfs-sims-deepseek/repos/dfs_opto, origin verified. An NFL DraftKings pipeline: ingest, canonical ID matching, DK scoring, and (eventually) a leakage-free backtest harness.
- JoasASantos/REA-Prompts | NEW | Clone at ~/workspace/recon-stack/REA-Prompts, origin verified. A curated collection of prompts for REA (Reverse Engineer Anything) work: inspecting binaries, firmware, kernels, games, APKs, and websites with a coding agent.
- greerreNFL/nfeloml | NEW | Clone at ~/workspace/dfs-training-data-hunt/repos/nfeloml, origin verified (part of M15's repos/ subtree). Portable machine learning models for NFL analytics: distributed Python ports of nflfastR models for use in web services.
- kv1514/Arbitrage-Engine | NEW | Clone at ~/workspace/dfs-training-data-hunt/repos/Arbitrage-Engine, origin verified (part of M15's repos/ subtree). A fee-aware arbitrage and fair-value engine for sports prediction markets (NFL lines and tennis), plus a Chrome overlay for Robinhood event contracts.

## M15. dfs-training-data-hunt repos/ subtree (2026-11-08)

Source: ~/workspace/dfs-training-data-hunt/repos/, 4 clone directories. Upstreams read from each directory's .git origin this pass.

Count for this source: 3 repos in 4 directories; 0 NEW beyond M17, 1 ALREADY, 1 directory holding no repo.

- kv1514/Arbitrage-Engine | NEW | Clone, origin verified. Enumerated under M17 above.
- greerreNFL/nfeloml | NEW | Clone, origin verified. Enumerated under M17 above.
- sportsdataverse/sportsdataverse-py | ALREADY | Clone at ~/workspace/dfs-training-data-hunt/repos/sportsdataverse-py, origin verified (https://github.com/sportsdataverse/sportsdataverse-py.git). Already in lane-github's 469 (mentioned once there, per the audit).
- NFL-DFS-Tools | NO REPO | The directory ~/workspace/dfs-training-data-hunt/repos/NFL-DFS-Tools holds only CLONE-ATTEMPT-FAILED.md and has no .git; no upstream repo exists to count.

## M3 component. research-library REPO-CATALOG.md

Source: ~/workspace/research-library/REPO-CATALOG.md (14,310 bytes). Verified: exactly 21 github.com mentions in the file, resolving to 21 distinct owner/repo strings. These are book, paper, and dataset collection repos cataloged by the Nov 4 to 7 book and PDF hunt.

Count for this source: 21 repos; 20 NEW, 1 ALREADY (FreeMathBooks/free-math-books-collection).

- Alro10/deep-learning-time-series | NEW | Cataloged collection repo (deep learning for time series).
- EbookFoundation/free-programming-books | NEW | Cataloged collection repo (free programming books list).
- FreeMathBooks/free-math-books-collection | ALREADY | Cataloged collection repo (free math books).
- JiashuWu/Books | NEW | Cataloged collection repo (books).
- MatthewK84/Time-Series-Textbooks | NEW | Cataloged collection repo (time series textbooks).
- Michaelangel007/game_dev_pdfs | NEW | Cataloged collection repo (game development PDFs).
- Saturn35/Papers-PDFs | NEW | Cataloged collection repo (papers as PDFs).
- datixai/AI-DataScience-ML-Books | NEW | Cataloged collection repo (AI, data science, and ML books).
- ddz16/TSFpaper | NEW | Cataloged collection repo (time series forecasting papers).
- ec2ainun/books-ML-and-DL | NEW | Cataloged collection repo (ML and deep learning books).
- emintham/Papers | NEW | Cataloged collection repo (papers).
- emisseldine/MisselBooks | NEW | Cataloged collection repo (books).
- gspindles/Papers | NEW | Cataloged collection repo (papers).
- msd495/machine-learning-pdf-books | NEW | Cataloged collection repo (machine learning PDF books).
- owainlewis/awesome-artificial-intelligence | NEW | Cataloged collection repo (awesome AI list).
- papers-we-love/papers-we-love | NEW | Cataloged collection repo (papers we love).
- qingsongedu/awesome-AI-for-time-series-papers | NEW | Cataloged collection repo (AI for time series papers list).
- saiemgilani/Sports-Research-Papers | NEW | Cataloged collection repo (sports research papers).
- terryum/awesome-deep-learning-papers | NEW | Cataloged collection repo (deep learning papers list).
- tpn/pdfs | NEW | Cataloged collection repo (PDFs).
- wywyWang/Awesome-Sports-Analytics | NEW | Cataloged collection repo (sports analytics list).

## Union and corrected total

Method: the four source lists above (M7 34, M18 11, M17/M15 clone list 13, M3 catalog 21) were compared as lowercased owner/repo strings against the 469 owner/repo strings extracted from section 1 of lane-github.md (extraction verified: exactly 469 lines, 469 unique).

- Repo mentions across the four sources: 79.
- Distinct repos across the four sources: 78. The one internal duplicate is milind-soni/OpenMausBot, dossiered in M7 (2026-11-07) and dossiered plus cloned again in M18 (2026-11-10).
- Already in lane-github's 469: 4 (dragonked2/alphacode and Zackriya-Solutions/meetily via M7, sportsdataverse/sportsdataverse-py via M15, FreeMathBooks/free-math-books-collection via M3).
- NEW repos the lane missed: 74.
- Per-source NEW counts (each source scored against the lane on its own): M7 32 of 34; M18 11 of 11; M17/M15 clones 12 of 13; M3 catalog 20 of 21. These sum to 75, one more than the distinct NEW total, because OpenMausBot is NEW in both M7 and M18.
- Corrected distinct-repo total: 469 + 74 = 543.

Not counted, by the records themselves: the NFL-DFS-Tools directory in M15 (clone attempt failed, no repo), and the two extra directories in ~/workspace/dk-dfs-sims-deepseek/repos/ checked this pass (DFS-FUN-SHOWDOWN and NFL-DFS-Tools), which have no .git and no origin and so name no upstream repo.
