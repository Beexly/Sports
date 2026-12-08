/**
 * @file bib87-corpus-expansion.ts
 * 87 verified arXiv entries integrated with BIB35_ENTRIES to form the
 * unified 122-entry (123 BibTeX block) verified literature catalog in @gse/mcp-equations-server.
 * All citekeys and author strings use pure 7-bit ASCII NFKD Latin transliteration,
 * with aliasBibtexKeys + NFKD folding supporting legacy synthetic keys and Unicode lookup.
 * Clinical/EEG papers are strictly tagged GSI_CLINICAL_SEPARATED (weight 0.0, zero consumer usage).
 */

import { BIB35_ENTRIES, normalizeBibKey } from "./bib35-verified-bibliography.js";

export type Bib87Status =
  | "WIRED_LIVE"
  | "WIRED_TS_REPAIRED"
  | "EXISTING_PYTHON_OR_TS_WIRED"
  | "GSI_CLINICAL_SEPARATED"
  | "UNTESTED - QUEUED FOR EVALUATION";

export interface Bib87ExpansionEntry {
  readonly index: number;
  readonly bibtexKey: string;
  readonly aliasBibtexKeys?: readonly string[];
  readonly arxivId: string;
  readonly doi?: string;
  readonly url: string;
  readonly year: number;
  readonly title: string;
  readonly authors: readonly string[];
  readonly pillar: string;
  readonly lane: string;
  readonly status: Bib87Status;
  readonly productionWeight: number;
  readonly ringFenced: "GSI_CLINICAL_SEPARATED" | null;
  readonly equationSummary: string;
  readonly wiredModules: readonly string[];
}

export interface UnifiedBib122Entry {
  readonly index: number;
  readonly sourceBatch: "BIB35" | "BIB87";
  readonly bibtexKey: string;
  readonly aliasBibtexKeys?: readonly string[];
  readonly arxivId: string | null;
  readonly doi?: string;
  readonly year: number;
  readonly title: string;
  readonly authors?: readonly string[];
  readonly pillar?: string;
  readonly lane: string;
  readonly status: string;
  readonly productionWeight: number;
  readonly ringFenced: "GSI_CLINICAL_SEPARATED" | null;
  readonly equationSummary: string;
  readonly wiredModules: readonly string[];
}

export const BIB87_EXPANSION_ENTRIES: readonly Bib87ExpansionEntry[] = [
  {
    "index": 36,
    "bibtexKey": "yeung2025openstarlabopenapproachspatiotemporal",
    "aliasBibtexKeys": [
      "yeung2025openstarlabopena_2502_02785"
    ],
    "arxivId": "2502.02785v2",
    "url": "https://arxiv.org/abs/2502.02785v2",
    "year": 2025,
    "title": "OpenSTARLab: Open Approach for Spatio-Temporal Agent Data Analysis in Soccer",
    "authors": [
      "Calvin Yeung",
      "Kenjiro Ide",
      "Taiga Someya",
      "Keisuke Fujii"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "WIRED_TS_REPAIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "OpenSTARLab UIED/SAR standardized play-frame event schema join (<1% row loss gate), dense potential-based per-frame delta-EPA reward shaping, and field-coordinate tracklet association",
    "wiredModules": [
      "packages/data-ingestion/src/2502-02785v2-tracklet-association.ts"
    ]
  },
  {
    "index": 37,
    "bibtexKey": "chen2026sportsagentselfevolvingconversational",
    "aliasBibtexKeys": [
      "chen2026sportsagentselfe_2611_33700"
    ],
    "arxivId": "2611.33700v2",
    "url": "https://arxiv.org/abs/2611.33700v2",
    "year": 2026,
    "title": "Sports Agent: A Self-Evolving System for Conversational Data Analytics",
    "authors": [
      "Chao Chen",
      "Fuqi Lin",
      "Ze Chen",
      "Ziyan Liu",
      "Chen Li",
      "Haishu Jiang",
      "Bo Xu",
      "Zihan Jiang",
      "Yue Wu",
      "Zheng Wang",
      "Kun Wang",
      "Zhihang Fu",
      "Jieping Ye"
    ],
    "pillar": "Pillar-D-MLOps-AI",
    "lane": "autonomous_mlops_and_provenance",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Sports Agent SQL-to-Question + Graph-Guided scaling paired with Feedback Engine evidence verification, harness execution replay non-inferiority gate, and bounded iterative prompt updates",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 38,
    "bibtexKey": "jing2026baskettacticsbenchmarkingpossessionleveltactical",
    "aliasBibtexKeys": [
      "jing2026baskettacticsben_2611_40744"
    ],
    "arxivId": "2611.40744v2",
    "url": "https://arxiv.org/abs/2611.40744v2",
    "year": 2026,
    "title": "BasketTactics: Benchmarking Possession-Level Tactical Reasoning in Basketball",
    "authors": [
      "Ya Jing",
      "Yangdong Gao",
      "Yuyang Wu",
      "Yuancheng Sun",
      "Shuochen Zhang",
      "Shikun Feng",
      "Lei Zheng",
      "Guole Zhu",
      "Jiacheng Yan",
      "Delong Zhao",
      "Yunhao Zhao",
      "Yiheng Zhu",
      "Lifang Wu",
      "Ming He"
    ],
    "pillar": "Pillar-B-NBA",
    "lane": "nba_vacancy_copula_and_impact",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "BasketTactics 1,968-possession / 39,954-QA benchmark enforcing strict pre-cutoff timeline filtering Q1->Q2->Q3 and 6-class execution-vs-outcome tactical evaluation",
    "wiredModules": [
      "intelligence/nba/nba_role_copula_and_tactics.py"
    ]
  },
  {
    "index": 39,
    "bibtexKey": "radke2025simulatingtrackingdataadvance",
    "aliasBibtexKeys": [
      "radke2025simulatingtracki_2503_19809"
    ],
    "arxivId": "2503.19809v1",
    "url": "https://arxiv.org/abs/2503.19809v1",
    "year": 2025,
    "title": "Simulating Tracking Data to Advance Sports Analytics Research",
    "authors": [
      "David Radke",
      "Kyle Tilbury"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Simulated multi-agent soccer tracking data generation via Google Research Football with standardized stint-extraction schemas and trajectory feature extractors",
    "wiredModules": [
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
      "packages/data-ingestion/src/stint-extractor-2503.ts",
      "scripts/ops/run_wave_af_v50_84papers_lockstep_benchmark.py"
    ]
  },
  {
    "index": 40,
    "bibtexKey": "jablonski2026optimizationopportunitiescloudbaseddata",
    "aliasBibtexKeys": [
      "jablonski2026optimizationoppo_2604_01954"
    ],
    "arxivId": "2604.01954v1",
    "url": "https://arxiv.org/abs/2604.01954v1",
    "year": 2026,
    "title": "Optimization Opportunities for Cloud-Based Data Pipeline Infrastructures",
    "authors": [
      "Johannes Jablonski",
      "Georg-Daniel Schwarz",
      "Philip Heltweg",
      "Dirk Riehle"
    ],
    "pillar": "Pillar-D-MLOps-AI",
    "lane": "autonomous_mlops_and_provenance",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Systematic taxonomy of cloud data-pipeline optimization trade-offs across execution latency, compute cost, makespan, and streaming vs batch resource allocation",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py"
    ]
  },
  {
    "index": 41,
    "bibtexKey": "kramer2025generationdataengineeringpipelines",
    "aliasBibtexKeys": [
      "kramer2025towardsnextgener_2507_13892"
    ],
    "arxivId": "2507.13892v2",
    "url": "https://arxiv.org/abs/2507.13892v2",
    "year": 2025,
    "title": "Towards Next Generation Data Engineering Pipelines",
    "authors": [
      "Kevin M. Kramer",
      "Valerie Restat",
      "Sebastian Strasser",
      "Uta Storl",
      "Meike Klettke"
    ],
    "pillar": "Pillar-D-MLOps-AI",
    "lane": "autonomous_mlops_and_provenance",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Three-level architecture for next-generation data engineering pipelines progressing from operator-level static optimization to self-aware drift monitoring and self-adapting schema recovery",
    "wiredModules": []
  },
  {
    "index": 42,
    "bibtexKey": "rao2026gentacgenerativemodelingforecasting",
    "aliasBibtexKeys": [
      "rao2026gentacgenerative_2604_11786"
    ],
    "arxivId": "2604.11786v1",
    "url": "https://arxiv.org/abs/2604.11786v1",
    "year": 2026,
    "title": "GenTac: Generative Modeling and Forecasting of Soccer Tactics",
    "authors": [
      "Jiayuan Rao",
      "Tianlin Gui",
      "Haoning Wu",
      "Yanfeng Wang",
      "Weidi Xie"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "GenTac conditional diffusion model jointly generating continuous multi-player trajectories and 15-class semantic events calibrated across team and league styles",
    "wiredModules": []
  },
  {
    "index": 43,
    "bibtexKey": "anderson2026tracesfinegrainedembeddedprovenance",
    "aliasBibtexKeys": [
      "anderson2026tracesfinegraine_2610_39981"
    ],
    "arxivId": "2610.39981v1",
    "url": "https://arxiv.org/abs/2610.39981v1",
    "year": 2026,
    "title": "TRACEs: Fine-Grained Embedded Provenance for Distributed Scientific Workflows",
    "authors": [
      "Ty Anderson",
      "Kin Ng",
      "Rajiv Mayani",
      "Jay Lofstead",
      "Ewa Deelman",
      "Michela Taufer"
    ],
    "pillar": "Pillar-D-MLOps-AI",
    "lane": "autonomous_mlops_and_provenance",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "TRACES fine-grained SHA-256 embedded DAG provenance chaining payload hash to sorted parent hashes",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py",
      "intelligence/ops/forecast_artifact_contracts.py",
      "intelligence/ops/mlops_drift_lineage_memory_hub.py",
      "packages/types/src/forecast-artifact-contracts.ts",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 44,
    "bibtexKey": "tran2026mlopsbenchbenchmarkingaiagents",
    "aliasBibtexKeys": [
      "tran2026mlopsbenchbenchm_2610_23506"
    ],
    "arxivId": "2610.23506v1",
    "url": "https://arxiv.org/abs/2610.23506v1",
    "year": 2026,
    "title": "MLOps-Bench: Benchmarking AI Agents on Production ML Engineering in Real Repositories",
    "authors": [
      "Quoc Co Tran",
      "Hitesh Laxmichand Patel",
      "Diwakar Mahajan",
      "Kshitij Bakliwal",
      "Avi Sil",
      "Katrin Kirchhoff"
    ],
    "pillar": "Pillar-D-MLOps-AI",
    "lane": "autonomous_mlops_and_provenance",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "MLOps-Bench repository-grounded evaluation (212 tasks, fail-to-pass & pass-to-pass suites) verifying CI/CD governance, frozen snapshot provenance, and end-to-end ML lifecycle contracts",
    "wiredModules": [
      "intelligence/ops/forecast_artifact_contracts.py",
      "packages/types/src/forecast-artifact-contracts.ts"
    ]
  },
  {
    "index": 45,
    "bibtexKey": "ramezani2026datadrivenframeworkteamselection",
    "aliasBibtexKeys": [
      "ramezani2025datadrivenframew_2505_02170"
    ],
    "arxivId": "2505.02170v4",
    "url": "https://arxiv.org/abs/2505.02170v4",
    "year": 2025,
    "title": "A data-driven framework for team selection in Fantasy Premier League",
    "authors": [
      "Danial Ramezani",
      "Tai Dinh"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Joint 15-player MILP fantasy squad selection trading starter vs reserve spend along an epsilon-constraint frontier under ARIMA point uncertainty (+15% score vs sequential 2-stage split)",
    "wiredModules": [
      "intelligence/funnel/gse_causal_looped_funnel_engine.py",
      "intelligence/kernels/alphaxiv_85paper_universe_copula_hvz_blownlead_v51.py",
      "packages/prediction-engine/src/2505-02170v3-datadriven-team-selection-in-fantasy.ts",
      "scripts/ops/run_wave_af_v50_84papers_lockstep_benchmark.py",
      "scripts/wiring/build_bk_dl_and_quarantine_manifests.py"
    ]
  },
  {
    "index": 46,
    "bibtexKey": "kim2026elastictrajectorybasedsynchronizationevent",
    "aliasBibtexKeys": [
      "kim2026elastictrajector_2608_30227"
    ],
    "arxivId": "2608.30227v2",
    "doi": "https://doi.org/10.1145/3799682.3841035",
    "url": "https://arxiv.org/abs/2608.30227v2",
    "year": 2026,
    "title": "ELASTIC: Trajectory-Based Synchronization of Event and Tracking Data in Soccer",
    "authors": [
      "Hyunsung Kim",
      "Hoyoung Choi",
      "Kunhee Lee",
      "Sangwoo Seo",
      "Tom Boomstra",
      "Jinsung Yoon",
      "Chanyoung Park"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "ELASTIC trajectory-event synchronization: clipped linear kinematic compatibility scores (s_BA, s_PBD, s_KD, s_PBDS, s_OD) aligned via repeat-augmented Needleman-Wunsch DP (g=0, r=-0.1, cut 0.5)",
    "wiredModules": [
      "intelligence/coaching/spatial_ghosts_and_step_turn_evaluator.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 47,
    "bibtexKey": "hao2026continualtesttimelearningsupply",
    "aliasBibtexKeys": [
      "hao2026continualtesttim_2611_37206"
    ],
    "arxivId": "2611.37206v1",
    "url": "https://arxiv.org/abs/2611.37206v1",
    "year": 2026,
    "title": "Continual Test-Time learning in Supply Chain",
    "authors": [
      "Guangya Hao",
      "Ge Zheng",
      "Mike Shemko",
      "Ed Prosser-Snelling",
      "Alexandra Brintrup"
    ],
    "pillar": "Pillar-D-MLOps-AI",
    "lane": "autonomous_mlops_and_provenance",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Continual test-time adaptation without immediate outcome labels under non-stationary delivery/operational regimes, guarded by consensus stability checks against drift collapse",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 48,
    "bibtexKey": "jo2026versaverifiedeventdata",
    "aliasBibtexKeys": [
      "jo2026versaverifiedeve_2601_21981"
    ],
    "arxivId": "2601.21981v1",
    "url": "https://arxiv.org/abs/2601.21981v1",
    "year": 2026,
    "title": "VERSA: Verified Event Data Format for Reliable Soccer Analytics",
    "authors": [
      "Geonhee Jo",
      "Mingu Kang",
      "Kangmin Lee",
      "Minho Lee",
      "Pascal Bauer",
      "Sang-Ki Ko"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "VERSA finite-state transition validation format detecting and repairing logical event-stream anomalies (18.81% flagged in K League 1) with immutable provenance ingestion contracts",
    "wiredModules": [
      "intelligence/ops/forecast_artifact_contracts.py",
      "packages/types/src/forecast-artifact-contracts.ts",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 49,
    "bibtexKey": "handina2026strategicdecisionfocusedlearning",
    "aliasBibtexKeys": [
      "handina2026strategicdecisio_2609_14907"
    ],
    "arxivId": "2609.14907v1",
    "url": "https://arxiv.org/abs/2609.14907v1",
    "year": 2026,
    "title": "Strategic Decision Focused Learning",
    "authors": [
      "Tinashe Handina",
      "Yuehan Diao",
      "Adam Wierman",
      "Eric Mazumdar"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Strategic Decision-Focused Learning (SDFL) Stackelberg bi-level formulation proving prediction accuracy vs equilibrium payoff is non-monotone and deriving Theorem 3.7 delta_N boundary prevalence",
    "wiredModules": [
      "intelligence/coaching/spatial_ghosts_and_step_turn_evaluator.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 50,
    "bibtexKey": "acharya2026trustworthygeospatialaiworkflows",
    "aliasBibtexKeys": [
      "acharya2026trustworthygeosp_2611_25884"
    ],
    "arxivId": "2611.25884v1",
    "url": "https://arxiv.org/abs/2611.25884v1",
    "year": 2026,
    "title": "Trustworthy Geospatial AI Workflows: Reproducible Maritime Analytics and Forecasting on Open-Source AIS Data",
    "authors": [
      "Divya Acharya",
      "Thomas M. Roehr",
      "Arnaud Gotlieb"
    ],
    "pillar": "Pillar-D-MLOps-AI",
    "lane": "autonomous_mlops_and_provenance",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Reproducible geospatial AIS maritime trajectory forecasting pipeline integrating source-level completeness/missingness metadata tracking with transformer sequence models",
    "wiredModules": []
  },
  {
    "index": 51,
    "bibtexKey": "alnasir2026aidrivenscientificcomputingworkflows",
    "aliasBibtexKeys": [
      "alnasir2026aidrivenscientif_2609_21162"
    ],
    "arxivId": "2609.21162v1",
    "url": "https://arxiv.org/abs/2609.21162v1",
    "year": 2026,
    "title": "AI-Driven Scientific Computing Workflows: A Systems Review of Orchestration, Execution, Reproducibility and Provenance",
    "authors": [
      "Jamie J. Alnasir"
    ],
    "pillar": "Pillar-D-MLOps-AI",
    "lane": "autonomous_mlops_and_provenance",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Systems review organizing AI-driven scientific computing workflows along five pillars: orchestration/control, execution, model/data state, reproducibility/provenance, and assurance",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py"
    ]
  },
  {
    "index": 52,
    "bibtexKey": "pan2026reliabilityengineeringaisystems",
    "aliasBibtexKeys": [
      "pan2026reliabilityengin_2609_35316"
    ],
    "arxivId": "2609.35316v3",
    "url": "https://arxiv.org/abs/2609.35316v3",
    "year": 2026,
    "title": "Reliability Engineering for AI Systems: Challenges, Methods, and Directions",
    "authors": [
      "Rong Pan",
      "Yili Hong",
      "Min Xie"
    ],
    "pillar": "Pillar-D-MLOps-AI",
    "lane": "autonomous_mlops_and_provenance",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Four-level AI reliability engineering diagnostic taxonomy (component, operational loop, agentic conduct, governance) adapting FMEA, TEVV, FRACAS, SMART, and NIST risk envelopes",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py"
    ]
  },
  {
    "index": 53,
    "bibtexKey": "correia2026unespdatalensrmreferencemodelanalytical",
    "aliasBibtexKeys": [
      "correia2026unespdatalensrmr_2609_08184"
    ],
    "arxivId": "2609.08184v1",
    "url": "https://arxiv.org/abs/2609.08184v1",
    "year": 2026,
    "title": "UnespDataLens-RM: A Reference Model for Analytical Data Engineering with Governance, Quality, Provenance, and Reproducibility",
    "authors": [
      "Ronaldo Celso Messias Correia",
      "Douglas Francisquini Toledo",
      "Camila Tolin Santos da Silva"
    ],
    "pillar": "Pillar-D-MLOps-AI",
    "lane": "autonomous_mlops_and_provenance",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "UnespDataLens-RM technology-independent analytical data engineering reference model coupling 8 technical-operational modules with governance, bitemporal quality, lineage, and audit gates",
    "wiredModules": [
      "intelligence/ops/forecast_artifact_contracts.py",
      "packages/ingestion-pipeline/src/source-snapshot.ts",
      "packages/types/src/forecast-artifact-contracts.ts"
    ]
  },
  {
    "index": 54,
    "bibtexKey": "choi2026spacecreatingversusdeadpossession",
    "aliasBibtexKeys": [
      "choi2026spacecreatingver_2608_09887"
    ],
    "arxivId": "2608.09887v1",
    "url": "https://arxiv.org/abs/2608.09887v1",
    "year": 2026,
    "title": "Space-Creating versus Dead Possession: An Off-Ball Possession-Quality Index for Broadcast Football",
    "authors": [
      "Seongjin Choi"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Two-layer off-ball possession quality index isolating tied/losing low-xT dead circulation from broadcast-video Space-Creation Index (net pitch-control expansion) controlling for VAEP",
    "wiredModules": [
      "packages/prediction-engine/src/2608-09887v1-spacecreating-versus-dead-possession-an.ts"
    ]
  },
  {
    "index": 55,
    "bibtexKey": "alenezi2026reshapingsdlcdataaicentric",
    "aliasBibtexKeys": [
      "alenezi2026reshapingsdlcdat_2608_17824"
    ],
    "arxivId": "2608.17824v1",
    "url": "https://arxiv.org/abs/2608.17824v1",
    "year": 2026,
    "title": "Reshaping the SDLC for Data- and AI-Centric Systems",
    "authors": [
      "Mamdouh Alenezi"
    ],
    "pillar": "Pillar-D-MLOps-AI",
    "lane": "autonomous_mlops_and_provenance",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Adaptive five-layer AI-centric SDLC (artifact, contract, gate, control, governance) treating drift maintenance as closed-loop control under probabilistic evaluation gates",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py"
    ]
  },
  {
    "index": 56,
    "bibtexKey": "cina2026trustworthydatamlopsintelligent",
    "aliasBibtexKeys": [
      "cina2026trustworthydatam_2610_01282"
    ],
    "arxivId": "2610.01282v1",
    "doi": "https://doi.org/10.1109/TITS.2026.3711756.",
    "url": "https://arxiv.org/abs/2610.01282v1",
    "year": 2026,
    "title": "Trustworthy Data- and ML-Ops for Intelligent Transportation Systems and Logistics",
    "authors": [
      "Antonio Emanuele Cina",
      "Giovanni Scodeller",
      "Cecilia Caterina Pasquale",
      "Silvia Siri",
      "Davide Anguita",
      "Fabio Roli",
      "Simona Sacone",
      "Luca Oneto"
    ],
    "pillar": "Pillar-D-MLOps-AI",
    "lane": "autonomous_mlops_and_provenance",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Comprehensive DataOps and MLOps trustworthiness review for intelligent transportation and logistics covering drift monitoring, fault tolerance, and safety-critical operational constraints",
    "wiredModules": []
  },
  {
    "index": 57,
    "bibtexKey": "valli2026multiobjectivedriftawaremlopsagent",
    "aliasBibtexKeys": [
      "valli2026multiobjectivedr_2611_10313"
    ],
    "arxivId": "2611.10313v1",
    "doi": "https://doi.org/10.1109/ICMLA69890.2026.00145",
    "url": "https://arxiv.org/abs/2611.10313v1",
    "year": 2026,
    "title": "Multi-objective drift-aware MLOps agent for model retraining",
    "authors": [
      "Kumuda Valli",
      "Anli Ji"
    ],
    "pillar": "Pillar-D-MLOps-AI",
    "lane": "autonomous_mlops_and_provenance",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "DARE multi-objective drift agent over {defer, fine_tune} with reward Delta_p - w_cost*c - lambda_act*1[fine_tune] + lambda_def*1[defer & d<tau_d] and frozen LinUCB",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py",
      "intelligence/ops/mlops_drift_lineage_memory_hub.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 58,
    "bibtexKey": "ide2026strategicmultiagentlearninginterpretable",
    "aliasBibtexKeys": [
      "ide2026strategicmultiag_2610_05961"
    ],
    "arxivId": "2610.05961v2",
    "url": "https://arxiv.org/abs/2610.05961v2",
    "year": 2026,
    "title": "Strategic Multi-Agent Learning for Interpretable Action Valuation of All Players in Football",
    "authors": [
      "Kenjiro Ide",
      "Taiga Someya",
      "Kohei Kawaguchi",
      "Keisuke Fujii"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "MPE-inspired 22-agent action valuation decomposing finite-horizon dynamic game Q = h(s,a)^T theta into 3D tactical successor features {shot_value, termination_epv, attacking_third} via TD + AVI",
    "wiredModules": [
      "intelligence/coaching/spatial_ghosts_and_step_turn_evaluator.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 59,
    "bibtexKey": "wang2026hierarchicalpossessionawaregraphpointer",
    "aliasBibtexKeys": [
      "wang2026hierarchicalposs_2609_04803"
    ],
    "arxivId": "2609.04803v2",
    "url": "https://arxiv.org/abs/2609.04803v2",
    "year": 2026,
    "title": "Hierarchical Possession-Aware Graph Pointer Network for Pass Receiver Selection",
    "authors": [
      "Jingyi Wang",
      "Da Li",
      "Kaixin Wang",
      "Zhangqin Huang"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Hierarchical Possession-Aware Graph Pointer Network (HPGPN) scoring variable visible pass-receiver candidates by fusing local freeze-frame interaction graphs with dual-branch possession history",
    "wiredModules": []
  },
  {
    "index": 60,
    "bibtexKey": "xu2026tacticgengroundingadaptablescalable",
    "aliasBibtexKeys": [
      "xu2026tacticgengroundi_2604_18210"
    ],
    "arxivId": "2604.18210v1",
    "url": "https://arxiv.org/abs/2604.18210v1",
    "year": 2026,
    "title": "TacticGen: Grounding Adaptable and Scalable Generation of Football Tactics",
    "authors": [
      "Sheng Xu",
      "Guiliang Liu",
      "Tarak Kharrat",
      "Yudong Luo",
      "Mohamed Aloulou",
      "Javier Lopez Pena",
      "Konstantin Sofeikov",
      "Adam Reid",
      "Paul Roberts",
      "Steven Spencer",
      "Joe Carnall",
      "Ian McHale",
      "Oliver Schulte",
      "Hongyuan Zha",
      "Wei-Shi Zheng"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "TacticGen multi-agent diffusion transformer across 100M+ tracking frames generating controllable tactical rollouts via rule, language, and neural classifier guidance",
    "wiredModules": []
  },
  {
    "index": 61,
    "bibtexKey": "gopinath2026rethinkingdataqualityaidriven",
    "aliasBibtexKeys": [
      "gopinath2026rethinkingdataqu_2609_31191"
    ],
    "arxivId": "2609.31191v1",
    "url": "https://arxiv.org/abs/2609.31191v1",
    "year": 2026,
    "title": "Rethinking Data Quality for AI-Driven Systems: Evidence from Practitioner Interviews",
    "authors": [
      "Hariharan Gopinath",
      "Jan Bosch",
      "Helena Holmstrom Olsson"
    ],
    "pillar": "Pillar-D-MLOps-AI",
    "lane": "autonomous_mlops_and_provenance",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Lifecycle assurance framing of data quality across 16 AI practitioners: circular LLM-judge risks, synthetic data authenticity, context-as-data governance, and lawful representativeness",
    "wiredModules": [
      "packages/prediction-engine/src/enterprise/universal-world-model-sdk.ts",
      "packages/prediction-engine/src/forecasting/llm-probability-and-hybrid-forecasters.ts",
      "scripts/ops/academic_mcp_bridge.py"
    ]
  },
  {
    "index": 62,
    "bibtexKey": "sakhinana2026forwarddeployedfullstackengineeringautonomous",
    "aliasBibtexKeys": [
      "sakhinana2026forwarddeployedf_2608_29615"
    ],
    "arxivId": "2608.29615v2",
    "url": "https://arxiv.org/abs/2608.29615v2",
    "year": 2026,
    "title": "Forward-Deployed Full-Stack Engineering for Autonomous Cloud MLOps",
    "authors": [
      "Sagar Srinivas Sakhinana",
      "Venkataramana Runkana"
    ],
    "pillar": "Pillar-D-MLOps-AI",
    "lane": "autonomous_mlops_and_provenance",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Evidence-gated autonomous cloud MLOps orchestrator advancing SDLC transitions strictly upon verified test/runtime predicates with bounded retry, repair, recovery, and rollback loops",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 63,
    "bibtexKey": "ruizmenarguez2026impactformationsfootballmatches",
    "aliasBibtexKeys": [
      "ruizmenarguez2026impactformations_2602_16830"
    ],
    "arxivId": "2602.16830v1",
    "url": "https://arxiv.org/abs/2602.16830v1",
    "year": 2026,
    "title": "The Impact of Formations on Football Matches Using Double Machine Learning. Is it worth parking the bus?",
    "authors": [
      "Genis Ruiz-Menarguez",
      "Llorenc Badiella"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "WIRED_TS_REPAIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Robinson cross-fitted Double Machine Learning partialling-out formation estimator + mandatory |beta_placebo| < 0.2*|beta_real| refutation check",
    "wiredModules": [
      "packages/data-ingestion/src/2602-16830v1-injury-risk.ts"
    ]
  },
  {
    "index": 64,
    "bibtexKey": "yeung2026aisocceranalyststageaware",
    "aliasBibtexKeys": [
      "yeung2026aisocceranalysts_2609_11224"
    ],
    "arxivId": "2609.11224v1",
    "url": "https://arxiv.org/abs/2609.11224v1",
    "year": 2026,
    "title": "AI Soccer Analyst: Stage-Aware and Verifiable Human-AI Collaboration for Soccer Data Analysis",
    "authors": [
      "Calvin Yeung",
      "Keisuke Fujii"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "AI Soccer Analyst six-stage mixed-initiative human-AI workflow separating structured planning, inspectable code execution, and Holm-verified evidence-grounded reporting",
    "wiredModules": []
  },
  {
    "index": 65,
    "bibtexKey": "groom2026maximisingsetpiecereturnoptimising",
    "aliasBibtexKeys": [
      "groom2026maximisingsetpie_2606_06353"
    ],
    "arxivId": "2606.06353v1",
    "url": "https://arxiv.org/abs/2606.06353v1",
    "year": 2026,
    "title": "Maximising the Set-Piece Return: Optimising Football Corner Tactics with Graph Reinforcement Learning",
    "authors": [
      "Sean Groom",
      "Michael Groom",
      "Francisco Belo",
      "Axl Rice",
      "Liam Anderson",
      "Victor-Alexandru Darvariu",
      "Shuo Wang"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Graph reinforcement learning policy optimizing corner-kick attacker starting coordinates and velocities across 3,000+ Premier League routines to maximize first-contact shot probability",
    "wiredModules": []
  },
  {
    "index": 66,
    "bibtexKey": "singh2026verifiablerewardscalibratedprobabilistic",
    "aliasBibtexKeys": [
      "singh2026verifiablereward_2607_00164"
    ],
    "arxivId": "2607.00164v1",
    "url": "https://arxiv.org/abs/2607.00164v1",
    "year": 2026,
    "title": "Verifiable Rewards for Calibrated Probabilistic Forecasting",
    "authors": [
      "Sadanand Singh",
      "Allam Reddy",
      "Manan Chopra"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "calibration_and_forecast_aggregation",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Verifiable label-free RL via state-conditioned empirical win-rate targets and gradient masking over reasoning tokens so a 7B model matches NFL betting-market Brier calibration",
    "wiredModules": [
      "intelligence/jev/jev_curate.py",
      "packages/prediction-engine/src/calibration/teacher-calibration.ts",
      "packages/prediction-engine/src/empirical-rate-teacher.ts",
      "scripts/build_gse_nfl_rlvr_3suites.py"
    ]
  },
  {
    "index": 67,
    "bibtexKey": "penn2025dynamicgraphbasedforecastsbookmakers",
    "aliasBibtexKeys": [
      "penn2025dynamicgraphbase_2508_15956"
    ],
    "arxivId": "2508.15956v1",
    "url": "https://arxiv.org/abs/2508.15956v1",
    "year": 2025,
    "title": "Dynamic Graph-Based Forecasts of Bookmakers' Odds in Professional Tennis",
    "authors": [
      "Matthew J Penn",
      "Jed Michael",
      "Samir Bhatt"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "prediction_markets_and_betting_microstructure",
    "status": "WIRED_TS_REPAIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Dynamic graph WLS ridge rating model on geometrically time-decayed spreads with z-score anomaly flagging",
    "wiredModules": [
      "packages/data-ingestion/src/2508-15956v1-market-feed.ts"
    ]
  },
  {
    "index": 68,
    "bibtexKey": "watts2026dummyrapmrepresentinglowminuteplayers",
    "aliasBibtexKeys": [
      "watts2026dummyrapmreprese_2608_19454"
    ],
    "arxivId": "2608.19454v2",
    "url": "https://arxiv.org/abs/2608.19454v2",
    "year": 2026,
    "title": "Dummy RAPM: Representing Low-Minute Players in Regularized Adjusted Plus-Minus",
    "authors": [
      "Kenny Watts",
      "Jonathan Pipping-Gamon",
      "Abraham J. Wyner"
    ],
    "pillar": "Pillar-B-NBA",
    "lane": "nba_vacancy_copula_and_impact",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Dummy RAPM encoding five excluded low-minute player count indicators per lineup side (10-min cutoff, 2.2 dummy/player ridge ratio), cutting out-of-sample NBA margin RMSE in 13 of 16 seasons",
    "wiredModules": [
      "intelligence/nba/corpus_slices/master_archives_equations.json",
      "intelligence/nba/nba_equation_and_prior_registry.json",
      "packages/prediction-engine/src/2608-19454-dummy-rapm-representing-lowminute-players.ts"
    ]
  },
  {
    "index": 69,
    "bibtexKey": "choi2026trainingfreeoffscreenplayerimputation",
    "aliasBibtexKeys": [
      "choi2026trainingfreeoffs_2607_11548"
    ],
    "arxivId": "2607.11548v1",
    "url": "https://arxiv.org/abs/2607.11548v1",
    "year": 2026,
    "title": "Training-Free Off-Screen Player Imputation for Broadcast-Based Spatial Football Analytics",
    "authors": [
      "Seongjin Choi"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Role-anchored centroid-voting imputation for broadcast viewports (each visible player subtracts running role offset), cutting hidden-zone control-share error to 28-48% vs ignore policy",
    "wiredModules": [
      "intelligence/coaching/google_drive_and_onedrive_omni_situational_engine.py",
      "packages/prediction-engine/src/2607-11548v1-trainingfree-offscreen-player-imputation-for.ts",
      "scripts/ops/ingest_wave12_entire_google_drive_and_onedrive.py"
    ]
  },
  {
    "index": 70,
    "bibtexKey": "moshrefi2026pricesprobabilitiesparlayssystematic",
    "aliasBibtexKeys": [
      "moshrefi2026pricesprobabilit_2607_14430"
    ],
    "arxivId": "2607.14430v1",
    "url": "https://arxiv.org/abs/2607.14430v1",
    "year": 2026,
    "title": "Prices, Probabilities, and Parlays: Systematic Bias in Sports Prediction Markets",
    "authors": [
      "Niusha Moshrefi"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "prediction_markets_and_betting_microstructure",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Kalshi time-to-expiry calibration drift (Prelec step distortion <=10 min) and geometric leg-count parlay drag C_hat(p) = p - delta*p*(1-p)",
    "wiredModules": [
      "intelligence/calibration/prediction_market_profit_bias_and_parlay_gate.py",
      "intelligence/jev/jev_curate.py",
      "intelligence/jev/jev_fetch.py",
      "intelligence/jev/jev_write_outputs.py",
      "intelligence/kernels/alphaxiv_85paper_universe_copula_hvz_blownlead_v51.py",
      "intelligence/models/phase115_v51_section9_11_18pillar_universe_retraining.py",
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
      "intelligence/ops/mlops_drift_lineage_memory_hub.py",
      "packages/data-ingestion/src/2607-14430v1-market-feed.ts",
      "scripts/ops/run_wave_af_v50_84papers_lockstep_benchmark.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 71,
    "bibtexKey": "kim2026pathcrfballfreesoccerevent",
    "aliasBibtexKeys": [
      "kim2026pathcrfballfrees_2602_12080"
    ],
    "arxivId": "2602.12080v2",
    "url": "https://arxiv.org/abs/2602.12080v2",
    "year": 2026,
    "title": "PathCRF: Ball-Free Soccer Event Detection via Possession Path Inference from Player Trajectories",
    "authors": [
      "Hyunsung Kim",
      "Kunhee Lee",
      "Sangwoo Seo",
      "Sang-Ki Ko",
      "Jinsung Yoon",
      "Chanyoung Park"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "PathCRF ball-free soccer event inference building a dynamic fully connected player graph decoded via Viterbi Conditional Random Field with impossible-transition constraints",
    "wiredModules": []
  },
  {
    "index": 72,
    "bibtexKey": "gutierrezperez2026learninghumansportsmotion",
    "aliasBibtexKeys": [
      "gutierrezperez2026learninghumanspo_2610_36183"
    ],
    "arxivId": "2610.36183v1",
    "url": "https://arxiv.org/abs/2610.36183v1",
    "year": 2026,
    "title": "Learning Human Sports Motion Feasibility via Quantile Regression on Tracking Data",
    "authors": [
      "Marc Gutierrez-Perez",
      "Antonio Agudo"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Time-to-Arrival (TTA) framed as lower-quantile regression tau(g) = Q_{0.01}(dt | g) in 6D heading frame (d/120, cos, sin, v/12, ax/10, ay/10) with SUVAT teleport-glitch noise floor (8 m/s^2, 9 m/s)",
    "wiredModules": [
      "intelligence/coaching/spatial_ghosts_and_step_turn_evaluator.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 73,
    "bibtexKey": "yu2026posteriorcomputationmixturestructures",
    "aliasBibtexKeys": [
      "yu2026posteriorcomputa_2612_03168"
    ],
    "arxivId": "2612.03168v1",
    "url": "https://arxiv.org/abs/2612.03168v1",
    "year": 2026,
    "title": "Posterior Computation over Mixture Structures for Two-Tier Bayesian Copula Models of Player Roles",
    "authors": [
      "Yue Yu",
      "Hou-Cheng Yang",
      "Yujian Liu",
      "Guanyu Hu"
    ],
    "pillar": "Pillar-B-NBA",
    "lane": "nba_vacancy_copula_and_impact",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Two-tier covariate Bayesian Gaussian copula mixture across NBA player size/career branches with bridge-sampling model selection and exact Prop. 4.1 Hermite Pearson series (<1e-12 error)",
    "wiredModules": [
      "intelligence/nba/nba_role_copula_and_tactics.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 74,
    "bibtexKey": "yu2026shootingfitriskaversestochastic",
    "aliasBibtexKeys": [
      "yu2026shootingfitriska_2611_33820"
    ],
    "arxivId": "2611.33820v1",
    "url": "https://arxiv.org/abs/2611.33820v1",
    "year": 2026,
    "title": "Shooting for Fit: Risk-Averse Stochastic Roster Construction from Bayesian Shot-Pattern Models",
    "authors": [
      "Yue Yu",
      "Cong Zhang",
      "David Crandall",
      "Guanyu Hu"
    ],
    "pillar": "Pillar-B-NBA",
    "lane": "nba_vacancy_copula_and_impact",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Two-stage risk-averse stochastic NBA roster MILP with 25-cell spatial shot crowding (gamma in [-0.0188, -0.0080]), capped attempt valuation Eq (3.2), and CVaR / Bertsimas-Sim Gamma dual",
    "wiredModules": [
      "intelligence/nba/nba_role_copula_and_tactics.py"
    ]
  },
  {
    "index": 75,
    "bibtexKey": "williams2025expectedpointsaveragenovel",
    "aliasBibtexKeys": [
      "williams2024expectedpointsab_2405_10453"
    ],
    "arxivId": "2405.10453v2",
    "url": "https://arxiv.org/abs/2405.10453v2",
    "year": 2024,
    "title": "Expected Points Above Average: A Novel NBA Player Metric Based on Bayesian Hierarchical Modeling",
    "authors": [
      "Benjamin Williams",
      "Erin M. Schliep",
      "Bailey Fosdick",
      "Ryan Elmore"
    ],
    "pillar": "Pillar-B-NBA",
    "lane": "nba_vacancy_copula_and_impact",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Bayesian hierarchical K=7 court-region Multinomial-Dirichlet(alpha=5) shot selection + Binomial-Beta(1,1) accuracy model defining Expected Points Above Average (EPAA) vs an average team",
    "wiredModules": [
      "intelligence/nba/nba_role_copula_and_tactics.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 76,
    "bibtexKey": "teoh2025coherentmultiagenttrajectoryforecasting",
    "aliasBibtexKeys": [
      "teoh2025coherentmultiage_2511_18248"
    ],
    "arxivId": "2511.18248v2",
    "url": "https://arxiv.org/abs/2511.18248v2",
    "year": 2025,
    "title": "Coherent Multi-Agent Trajectory Forecasting in Team Sports with CausalTraj",
    "authors": [
      "Wei Zhen Teoh"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "CausalTraj temporally causal multi-agent trajectory model evaluated on joint scenario metrics (minJADE, minJFDE) rather than marginal per-agent errors across NBA SportVU and soccer",
    "wiredModules": []
  },
  {
    "index": 77,
    "bibtexKey": "guan2026fillsgaprolesimilarity",
    "aliasBibtexKeys": [
      "guan2026whofillsgaproles_2611_34688"
    ],
    "arxivId": "2611.34688v1",
    "url": "https://arxiv.org/abs/2611.34688v1",
    "year": 2026,
    "title": "Who Fills the Gap? Role Similarity and Teammates' Minutes When NBA Players Are Ruled Out",
    "authors": [
      "Tianyu Guan",
      "Yang Zhou"
    ],
    "pillar": "Pillar-B-NBA",
    "lane": "nba_vacancy_copula_and_impact",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Cosine similarity on (3PA/min, AST/min, REB/min) gives +0.63 min/SD (SD=0.58) under min(p90, 40) cap; team margin null-held (p=0.070)",
    "wiredModules": [
      "intelligence/nba/nba_role_copula_and_tactics.py",
      "intelligence/nba/nba_role_vacancy_and_boxscore_copula.py",
      "intelligence/nba/nba_sgp_and_portfolio_kelly.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 78,
    "bibtexKey": "horton2025largescaleingameoutcomeforecasting",
    "aliasBibtexKeys": [
      "horton2025largescaleingame_2511_18730"
    ],
    "arxivId": "2511.18730v1",
    "url": "https://arxiv.org/abs/2511.18730v1",
    "year": 2025,
    "title": "Large-Scale In-Game Outcome Forecasting for Match, Team and Players in Football using an Axial Transformer Neural Network",
    "authors": [
      "Michael Horton",
      "Patrick Lucey"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Axial neural transformer jointly predicting expectations for 13 player, team, and match events across live soccer timesteps at ~75k low-latency inferences per match",
    "wiredModules": [
      "intelligence/kernels/alphaxiv_85paper_universe_copula_hvz_blownlead_v51.py",
      "intelligence/models/bk355_370_v50_lockstep_universe_reconciliation.py",
      "scripts/ops/run_wave_af_v50_84papers_lockstep_benchmark.py"
    ]
  },
  {
    "index": 79,
    "bibtexKey": "lacombe2025dontthinktwiceoverreasoning",
    "aliasBibtexKeys": [
      "lacombe2025dontthinktwiceov_2508_15050"
    ],
    "arxivId": "2508.15050v1",
    "url": "https://arxiv.org/abs/2508.15050v1",
    "year": 2025,
    "title": "Don't Think Twice! Over-Reasoning Impairs Confidence Calibration",
    "authors": [
      "Romain Lacombe",
      "Kerrie Wu",
      "Eddie Dilworth"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Extended ungrounded chain-of-thought increases calibration error & overconfidence; adaptive logit temperature inflation beyond baseline token budget",
    "wiredModules": [
      "intelligence/calibration/jev_policy_and_consistency_kernels.py",
      "intelligence/jev/jev_typed_decision_and_escalation_gate.py",
      "scripts/ops/gse_sniper_card.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 80,
    "bibtexKey": "peng2026hierarchicalbayesianjointmodeling",
    "aliasBibtexKeys": [
      "peng2026hierarchicalbaye_2610_35473"
    ],
    "arxivId": "2610.35473v1",
    "url": "https://arxiv.org/abs/2610.35473v1",
    "year": 2026,
    "title": "Hierarchical Bayesian Joint Modeling of Athlete Performance Trajectories and Latent Peak Ages",
    "authors": [
      "K. Ken Peng",
      "Tianyu Guan",
      "Xiong Zhao"
    ],
    "pillar": "Pillar-B-NBA",
    "lane": "nba_vacancy_copula_and_impact",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Hierarchical Bayesian joint model coupling longitudinal performance trajectories with an accelerated failure time submodel over latent peak ages under censored career windows",
    "wiredModules": [
      "intelligence/nba/corpus_slices/arxiv_2026_equations.json",
      "intelligence/nba/nba_equation_and_prior_registry.json"
    ]
  },
  {
    "index": 81,
    "bibtexKey": "chen2026leaplikelihoodelicitationaggregation",
    "aliasBibtexKeys": [
      "chen2026leaplikelihoodel_2609_01337"
    ],
    "arxivId": "2609.01337v1",
    "url": "https://arxiv.org/abs/2609.01337v1",
    "year": 2026,
    "title": "LEAP: Likelihood Elicitation and Aggregation for LLM-based Probabilistic Forecasting",
    "authors": [
      "Yufei Chen",
      "Yiran Zhao",
      "Xiaogang Xu",
      "Qipeng Xie",
      "Jiafei Wu",
      "Zhe Liu"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "calibration_and_forecast_aggregation",
    "status": "WIRED_TS_REPAIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "LEAP closed-form tempered Bayesian likelihood aggregation logit(p_post) = logit(p0) + sum(llr_i/T) with per-item LOO attribution deltas",
    "wiredModules": [
      "intelligence/calibration/prediction_market_profit_bias_and_parlay_gate.py",
      "intelligence/kernels/sweep60day_ep_net_kickoff_robustdfs_leap_covshift_v52.py",
      "packages/data-ingestion/src/2609-01337v1-calibration.ts",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 82,
    "bibtexKey": "li2026fastmodelsslowevidence",
    "aliasBibtexKeys": [
      "li2026fastmodelsslowev_2610_02267"
    ],
    "arxivId": "2610.02267v1",
    "url": "https://arxiv.org/abs/2610.02267v1",
    "year": 2026,
    "title": "Fast Models, Slow Evidence: A Paired and Self-Audited Evaluation of System-1 Decision Models for LLM Agent Harnesses",
    "authors": [
      "Jiawei Li"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Paired byte-identical evaluation across 11 agent decision points (+10.8 to +46.0 pp Jev advantage) uncovering option-order reversal fragility, omitted pre-screen cost, and in-sample threshold leakage",
    "wiredModules": [
      "intelligence/calibration/jev_policy_and_consistency_kernels.py"
    ]
  },
  {
    "index": 83,
    "bibtexKey": "brahme2026concaveprocessesmultitaskcareer",
    "aliasBibtexKeys": [
      "brahme2026concaveprocesses_2609_33752"
    ],
    "arxivId": "2609.33752v2",
    "url": "https://arxiv.org/abs/2609.33752v2",
    "year": 2026,
    "title": "Concave Processes for Multi-Task Career Trajectories: Evaluating Aging Across Multiple Measures of NBA Performance",
    "authors": [
      "Abhijit Brahme",
      "Alexander Franks"
    ],
    "pillar": "Pillar-B-NBA",
    "lane": "nba_vacancy_copula_and_impact",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Multi-task Concave Process Latent Variable Model using HSGP double-integrated basis f(t) = beta0 + beta1*(t+L) - alpha^T Psi(t) alpha (d^2f/dt^2 <= 0) paired with Gompertz exit-risk hazard",
    "wiredModules": [
      "intelligence/nba/nba_role_copula_and_tactics.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 84,
    "bibtexKey": "renner2026automateddetectionmatchphases",
    "aliasBibtexKeys": [
      "renner2026automateddetecti_2610_11571"
    ],
    "arxivId": "2610.11571v1",
    "url": "https://arxiv.org/abs/2610.11571v1",
    "year": 2026,
    "title": "Automated Detection of Match Phases in Football from Spatio-Temporal Tracking Data Using Graph Neural Networks",
    "authors": [
      "Vincent Renner",
      "Nils Koster",
      "Pascal Bauer",
      "Melanie Schienle"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "GNN-LSTM match-phase classifier combining Delaunay passing-lane adjacency graphs and Spatial Edge-Augmented Convolution (SEAConv) (+4.6% macro F1 over aggregated-feature baselines)",
    "wiredModules": []
  },
  {
    "index": 85,
    "bibtexKey": "vannguyen2026adaptiveglicko2ratingframework",
    "aliasBibtexKeys": [
      "nguyen2026adaptiveglicko2r_2607_01722"
    ],
    "arxivId": "2607.01722v2",
    "url": "https://arxiv.org/abs/2607.01722v2",
    "year": 2026,
    "title": "An Adaptive Glicko-2 Rating Framework for Probabilistic Football Forecasting and Season Simulation",
    "authors": [
      "Bich Van Nguyen",
      "Nam Anh Tran"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Adaptive Glicko-2 soccer rating framework with margin-of-victory updates, dominance weighting, structural shock volatility resets, home advantage, and ordered-logit draw probability",
    "wiredModules": [
      "intelligence/features/wave_ab_hmm_trench_movement_and_sdr_kernels.py",
      "intelligence/models/phase72_glicko2_commensurate_sdr_laplacian_v33.py",
      "intelligence/ops/mlops_drift_lineage_memory_hub.py",
      "intelligence/warehouse/phase69_alphaxiv26_and_cloudflare_workers_guard_v31.py",
      "scripts/ops/run_wave_ab_26_alphaxiv_papers_benchmark.py"
    ]
  },
  {
    "index": 86,
    "bibtexKey": "schroder2026llmsoccerarenabenchmarkingllmsrealworld",
    "aliasBibtexKeys": [
      "schroder2026llmsoccerarenabe_2607_24573"
    ],
    "arxivId": "2607.24573v1",
    "url": "https://arxiv.org/abs/2607.24573v1",
    "year": 2026,
    "title": "LLM-SoccerArena: Benchmarking LLMs on Real-World Predictions in Sports",
    "authors": [
      "Jonas Schroder",
      "Jonas Schweisthal",
      "Oliver Muller",
      "Markus Weinmann",
      "Stefan Feuerriegel"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "LLM-SoccerArena prospective timestamped pre-kickoff benchmark across 104 World Cup matches recording prompts, tool traces, and Brier scores (+0.023 web-search Brier delta)",
    "wiredModules": [
      "packages/prediction-engine/src/reasoning/arxiv-reasoning-bridge.ts"
    ]
  },
  {
    "index": 87,
    "bibtexKey": "qu2026multimodalinjuryriskperformance",
    "aliasBibtexKeys": [
      "qu2026multimodalinjury_2608_21530"
    ],
    "arxivId": "2608.21530v1",
    "doi": "https://doi.org/10.1109/MSMC.2026.3685426",
    "url": "https://arxiv.org/abs/2608.21530v1",
    "year": 2026,
    "title": "Multimodal Injury Risk and Performance Prediction in Tennis Using Weighted Ensemble Learning",
    "authors": [
      "Weihao Qu",
      "Dongyang Wang",
      "Ling Zheng",
      "Francisco E. Alvarez",
      "Shobharani Polasa",
      "Jiacun Wang"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "PART multimodal tennis readiness weighted ensemble fusing wearable physiology, sleep, questionnaire wellness, jump tests, and match-video biomechanics to estimate injury susceptibility",
    "wiredModules": [
      "intelligence/coaching/google_drive_and_onedrive_omni_situational_engine.py"
    ]
  },
  {
    "index": 88,
    "bibtexKey": "ricou2026whoinjuryratesplayers",
    "aliasBibtexKeys": [
      "ricou2026whoiswhocomparin_2608_11228"
    ],
    "arxivId": "2608.11228v6",
    "url": "https://arxiv.org/abs/2608.11228v6",
    "year": 2026,
    "title": "Who is who: comparing injury rates between players and within each player in professional team sports in Europe, North America, Australia and Japan",
    "authors": [
      "Gustavo Pedro Ricou",
      "Nicholas Mahony"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Decomposes between-player baseline durability/frailty vs within-player acute workload deviations for injury risk estimation",
    "wiredModules": [
      "intelligence/nba/nba_role_vacancy_and_boxscore_copula.py"
    ]
  },
  {
    "index": 89,
    "bibtexKey": "kono2024mathematicalmodelsoffballscoring",
    "aliasBibtexKeys": [
      "kono2024mathematicalmode_2406_08749"
    ],
    "arxivId": "2406.08749v2",
    "doi": "https://doi.org/10.1007/978-3-031-86692-0_4",
    "url": "https://arxiv.org/abs/2406.08749v2",
    "year": 2024,
    "title": "Mathematical models for off-ball scoring prediction in basketball",
    "authors": [
      "Rikako Kono",
      "Keisuke Fujii"
    ],
    "pillar": "Pillar-B-NBA",
    "lane": "nba_vacancy_copula_and_impact",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "BIMOS mathematical off-ball scoring model incorporating ball-en-route interception probability with skewed-Cauchy arrival kinematics (|a|=7.76, lambda=36.6, kappa=1.02) validated on 630 NBA games",
    "wiredModules": [
      "intelligence/nba/nba_role_copula_and_tactics.py"
    ]
  },
  {
    "index": 90,
    "bibtexKey": "jacobs2026possessionlevelplayerimpactpreplaybyplay",
    "aliasBibtexKeys": [
      "jacobs2026possessionlevelp_2605_24056"
    ],
    "arxivId": "2605.24056v1",
    "url": "https://arxiv.org/abs/2605.24056v1",
    "year": 2026,
    "title": "Possession-Level Player Impact in the Pre-Play-by-Play NBA Era: A Video-Reconstructed RAPM Database, 1984--1996",
    "authors": [
      "Justin Jacobs"
    ],
    "pillar": "Pillar-B-NBA",
    "lane": "nba_vacancy_copula_and_impact",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Video-reconstructed 1984-1996 NBA possession stint database (2,179 games, 435,760 possessions) estimating weighted-ridge RAPM and posterior credible intervals for the pre-PBP era",
    "wiredModules": [
      "intelligence/nba/corpus_slices/arxiv_2026_equations.json",
      "intelligence/nba/nba_equation_and_prior_registry.json"
    ]
  },
  {
    "index": 91,
    "bibtexKey": "peng2026headsbetteroneaggregating",
    "aliasBibtexKeys": [
      "peng2026twoheadsbetterth_2609_33257"
    ],
    "arxivId": "2609.33257v1",
    "url": "https://arxiv.org/abs/2609.33257v1",
    "year": 2026,
    "title": "Two Heads Are Better Than One: Aggregating Weaker LLMs for Better Forecasts",
    "authors": [
      "Cheng Peng",
      "Ruixi Luo",
      "Zhi Chen",
      "Wei Tang"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "calibration_and_forecast_aggregation",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Weak-to-strong linear forecast pooling across 70 LLMs and 16 ForecastBench groups where optimal pairs of weaker models beat or match the strongest single forecaster in 11/16 groups",
    "wiredModules": [
      "intelligence/engine/motif_21papers_13datasets_cqr_and_pik_engine.py",
      "packages/stealth-skeleton-provider/src/index.ts"
    ]
  },
  {
    "index": 92,
    "bibtexKey": "shimizu2026realtimewinprobabilitylatent",
    "aliasBibtexKeys": [
      "shimizu2026realtimewinproba_2602_19513"
    ],
    "arxivId": "2602.19513v2",
    "url": "https://arxiv.org/abs/2602.19513v2",
    "year": 2026,
    "title": "Real-time Win Probability and Latent Player Ability via STATS X in Team Sports",
    "authors": [
      "Yasutaka Shimizu",
      "Atsushi Yamanobe"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "WIRED_TS_REPAIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Continuous antisymmetric T-score T(a,b), diffusion-standardized STATS S_i(t) = (eS_i(t)-m_i*t)/v_i, Brownian live WP Eq (5.2) PW_t = 1 - Phi((c-T*)/sqrt((1-t)(tau^2+sigma^2))), and STATS X IoF_delta",
    "wiredModules": [
      "packages/data-ingestion/src/2602-19513v1-score-model.ts"
    ]
  },
  {
    "index": 93,
    "bibtexKey": "deusser2026evaluatingbenchmarkingmodeljev",
    "aliasBibtexKeys": [
      "deusser2026evaluatingbenchm_2609_37647"
    ],
    "arxivId": "2609.37647v2",
    "url": "https://arxiv.org/abs/2609.37647v2",
    "year": 2026,
    "title": "Evaluating and Benchmarking the System One Model Jev",
    "authors": [
      "Tobias Deusser",
      "Rajkumar Ramamurthy",
      "Lorenz Sparrenberg",
      "Rafet Sifa"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Zero-shot evaluation of Jev-1.13.0 across 37 datasets (346k calls under $10): well-calibrated choice probabilities (95-99% sentiment/NLI), binary threshold tuning gains, and sequential repeat-loop risks",
    "wiredModules": [
      "intelligence/calibration/jev_policy_and_consistency_kernels.py"
    ]
  },
  {
    "index": 94,
    "bibtexKey": "paleka2025consistencycheckslanguagemodel",
    "aliasBibtexKeys": [
      "paleka2024consistencycheck_2412_18544"
    ],
    "arxivId": "2412.18544v2",
    "url": "https://arxiv.org/abs/2412.18544v2",
    "year": 2024,
    "title": "Consistency Checks for Language Model Forecasters",
    "authors": [
      "Daniel Paleka",
      "Abhimanyu Pallavi Sudhir",
      "Alejandro Alvarez",
      "Vineeth Bhat",
      "Adam Shen",
      "Evan Wang",
      "Florian Tramer"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Arbitrage consistency audit over LLM probability forecasts: complementarity, Frechet-Hoeffding conjunction, Bayes product, Total Probability",
    "wiredModules": [
      "intelligence/calibration/jev_policy_and_consistency_kernels.py",
      "intelligence/jev/jev_typed_decision_and_escalation_gate.py",
      "scripts/ops/gse_sniper_card.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 95,
    "bibtexKey": "rao2026jevvsllmsrubric",
    "aliasBibtexKeys": [
      "rao2026decisionmodelsvs_2609_29769"
    ],
    "arxivId": "2609.29769v3",
    "url": "https://arxiv.org/abs/2609.29769v3",
    "year": 2026,
    "title": "Decision Models vs. LLMs as Rubric Judges: Cheaper, Faster, and Wrong in the Same Places",
    "authors": [
      "Delip Rao",
      "Chris Callison-Burch"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Paired comparison across 5,003 rubric pairs showing Jev & Decider match flash LLM judges at 16-357x lower cost while exhibiting >85% correlated error overlap (>50% independence) limiting cascade gains",
    "wiredModules": [
      "intelligence/jev/jev_typed_decision_and_escalation_gate.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 96,
    "bibtexKey": "zhuang2026rankingdecisionmodelscalibrated",
    "aliasBibtexKeys": [
      "zhuang2026beyondrankingdec_2611_11480"
    ],
    "arxivId": "2611.11480v1",
    "url": "https://arxiv.org/abs/2611.11480v1",
    "year": 2026,
    "title": "Beyond Ranking: Are Decision Models Calibrated Relevance Scorers?",
    "authors": [
      "Shengyao Zhuang",
      "Xueguang Ma",
      "Matthias Petri",
      "Jimmy Lin"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "BEIR pointwise relevance calibration showing native Jev >0.9 scores yield 66% relevance on DL21 before two-parameter Platt logit scaling improves Brier score and F1 cutoffs",
    "wiredModules": [
      "intelligence/calibration/jev_policy_and_consistency_kernels.py"
    ]
  },
  {
    "index": 97,
    "bibtexKey": "paleka2025pitfallsevaluatinglanguagemodel",
    "aliasBibtexKeys": [
      "paleka2025pitfallsevaluati_2506_00723"
    ],
    "arxivId": "2506.00723v1",
    "url": "https://arxiv.org/abs/2506.00723v1",
    "year": 2025,
    "title": "Pitfalls in Evaluating Language Model Forecasters",
    "authors": [
      "Daniel Paleka",
      "Shashwat Goel",
      "Jonas Geiping",
      "Florian Tramer"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Taxonomy of LLM forecaster evaluation pitfalls: logical backtest resolution leakage, post-cutoff leakage, date-restricted retrieval hindsight contamination, human-forecast piggybacking, and metric gaming",
    "wiredModules": [
      "intelligence/jev/jev_typed_decision_and_escalation_gate.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 98,
    "bibtexKey": "ling2026jevwilddatadrivenanalysis",
    "aliasBibtexKeys": [
      "ling2026jevwilddatadrive_2609_30216"
    ],
    "arxivId": "2609.30216v1",
    "url": "https://arxiv.org/abs/2609.30216v1",
    "year": 2026,
    "title": "Jev in the Wild: A Data-Driven Analysis of the Jev Model's Functionality, Applications and Ecosystem",
    "authors": [
      "Guoming Ling",
      "Muen Xue",
      "Zijian Ye"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Ecosystem audit of 2,170 GitHub Jev integrations cataloging typed attribute judgment, scoring, action selection, content filtering, and tool routing adoption patterns",
    "wiredModules": []
  },
  {
    "index": 99,
    "bibtexKey": "liu2026actorjudgeteacherunderstanding",
    "aliasBibtexKeys": [
      "liu2026actorjudgeorteac_2611_17167"
    ],
    "arxivId": "2611.17167v1",
    "url": "https://arxiv.org/abs/2611.17167v1",
    "year": 2026,
    "title": "Actor, Judge, or Teacher? Understanding Decision Models in Long-Horizon Agents",
    "authors": [
      "Haochen Liu",
      "Qianhao Zhu",
      "Zixuan Wang",
      "Dingming Li",
      "Tongbo Chen",
      "Peng Qiu",
      "Yingqi Qu",
      "Weiming Lu",
      "Jun Xiao",
      "Yongliang Shen"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Controlled comparison showing decision models acting suboptimally on sequential subgoals still serve as calibrated hindsight trajectory judges for GRPO RL training (+10.1% ALFWorld, +14.6% WebShop)",
    "wiredModules": []
  },
  {
    "index": 100,
    "bibtexKey": "clegg2026marketinitialisedacceleratedfailuretime",
    "aliasBibtexKeys": [
      "clegg2026marketinitialise_2605_16066"
    ],
    "arxivId": "2605.16066v2",
    "url": "https://arxiv.org/abs/2605.16066v2",
    "year": 2026,
    "title": "A market-initialised accelerated failure time model for in-play football forecasting",
    "authors": [
      "Lawrence Clegg",
      "Zixing Song",
      "John Cartlidge"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "calibration_and_forecast_aggregation",
    "status": "WIRED_TS_REPAIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Market-calibrated Weibull Accelerated Failure Time survival S(t) = exp(-(t*exp(-eta))^k) anchored to kickoff 3-way odds for early-season identifiability",
    "wiredModules": [
      "intelligence/kernels/alphaxiv_85paper_universe_copula_hvz_blownlead_v51.py",
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
      "packages/data-ingestion/src/2605-16066v1-calibration.ts",
      "scripts/ops/run_wave_af_v50_84papers_lockstep_benchmark.py"
    ]
  },
  {
    "index": 101,
    "bibtexKey": "watts2026modelingjointdistributionbox",
    "aliasBibtexKeys": [
      "watts2026modelingjointdis_2611_10152"
    ],
    "arxivId": "2611.10152v2",
    "url": "https://arxiv.org/abs/2611.10152v2",
    "year": 2026,
    "title": "Modeling the Joint Distribution of Box Score Statistics: A Gaussian Copula Approach",
    "authors": [
      "Kenny Watts"
    ],
    "pillar": "Pillar-B-NBA",
    "lane": "nba_vacancy_copula_and_impact",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Causal t>=21 Gaussian copula over mid-rank normal scores z = Phi^{-1}(r/(n+1)) with nearest-PD unit-diag R_hat for joint (PTS, REB, AST) exceedance",
    "wiredModules": [
      "intelligence/kernels/alphaxiv_85paper_universe_copula_hvz_blownlead_v51.py",
      "intelligence/models/phase115_v51_section9_11_18pillar_universe_retraining.py",
      "intelligence/nba/nba_role_vacancy_and_boxscore_copula.py",
      "intelligence/nba/nba_sgp_and_portfolio_kelly.py",
      "intelligence/ops/mlops_drift_lineage_memory_hub.py",
      "scripts/ops/autonomous_research_harvester.py",
      "scripts/ops/run_wave_af_v50_84papers_lockstep_benchmark.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 102,
    "bibtexKey": "you2026nativeprobabilityoutputsclinical",
    "aliasBibtexKeys": [
      "you2026nativeprobabilit_2610_24692"
    ],
    "arxivId": "2610.24692v1",
    "url": "https://arxiv.org/abs/2610.24692v1",
    "year": 2026,
    "title": "Native Probability Outputs for Clinical Triage: An Evaluation of Calibration and Decision Accuracy",
    "authors": [
      "Liang You",
      "Zhiyin Zhou",
      "Dawei Tang",
      "Chuchu Wu",
      "Jingzhuo Hu"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "gsi_clinical_ringfenced",
    "status": "GSI_CLINICAL_SEPARATED",
    "productionWeight": 0.0,
    "ringFenced": "GSI_CLINICAL_SEPARATED",
    "equationSummary": "RING-FENCED GSI CLINICAL R&D: Clinical triage native probability calibration - zero consumer GSE usage",
    "wiredModules": []
  },
  {
    "index": 103,
    "bibtexKey": "gangadharan2026decisionmodelsmatchoutperform",
    "aliasBibtexKeys": [
      "gangadharan2026systemonedecisio_2612_09244"
    ],
    "arxivId": "2612.09244v1",
    "url": "https://arxiv.org/abs/2612.09244v1",
    "year": 2026,
    "title": "System One Decision Models Match or Outperform Large Language Model Judges in Physician-Validated Rubric Grading at a Fraction of the Cost",
    "authors": [
      "Anirudh Gangadharan",
      "Rakesh Pallala",
      "Anjali Gangadharan",
      "Telcia Niom",
      "Disha Agrawal",
      "Anurag Agrawal",
      "Suvrankar Datta"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "gsi_clinical_ringfenced",
    "status": "GSI_CLINICAL_SEPARATED",
    "productionWeight": 0.0,
    "ringFenced": "GSI_CLINICAL_SEPARATED",
    "equationSummary": "RING-FENCED GSI CLINICAL R&D: Physician-validated clinical rubric grading - zero consumer GSE usage",
    "wiredModules": []
  },
  {
    "index": 104,
    "bibtexKey": "li2026fastintentdrivenserviceorchestration",
    "aliasBibtexKeys": [
      "li2026intentinterpreta_2609_23136"
    ],
    "arxivId": "2609.23136v2",
    "url": "https://arxiv.org/abs/2609.23136v2",
    "year": 2026,
    "title": "Intent Interpretation at RIC Timescales: Jev Decision Models versus Large Language Models in 6G Open RAN",
    "authors": [
      "Delong Li",
      "Xu Wang",
      "Haochen Gong",
      "Rui Lang",
      "Guangsheng Yu"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "6G Open RAN Intent-to-A1 policy benchmarking under closed-loop deadlines: Jev meets 1s near-RT SLA on 99.8% of calls (0.286-2.35s) vs 0-17.9% for token-generating LLMs",
    "wiredModules": []
  },
  {
    "index": 105,
    "bibtexKey": "li2026specializeddecisionmodelsvs",
    "aliasBibtexKeys": [
      "li2026specializeddecis_2610_11978"
    ],
    "arxivId": "2610.11978v1",
    "url": "https://arxiv.org/abs/2610.11978v1",
    "year": 2026,
    "title": "Specialized Decision Models vs. General-Purpose LLMs: Benchmarking Jev Across Knowledge, Reasoning, and Multilingual Tasks",
    "authors": [
      "Xing Li",
      "Qingcheng Chang",
      "Jinzhong Ning",
      "Changfeng Xu",
      "Shenlong Zhang",
      "Yijia Zhang",
      "Ling Luo",
      "Hongfei Lin"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Cross-domain benchmark across 13 knowledge, reasoning, and multilingual suites: Jev matches/leads frontier LLMs on knowledge recall while trailing by 17.7 pts on multi-step MathQA calculation",
    "wiredModules": []
  },
  {
    "index": 106,
    "bibtexKey": "zhu2026eegjevunifiedsinglepassdecision",
    "aliasBibtexKeys": [
      "zhu2026eegjevunifiedsin_2611_31875"
    ],
    "arxivId": "2611.31875v1",
    "url": "https://arxiv.org/abs/2611.31875v1",
    "year": 2026,
    "title": "EEG-Jev: A Unified Single-Pass Decision Model for EEG",
    "authors": [
      "Zhifei Zhu",
      "Hongtao Zhang",
      "Yu Ren",
      "Wei Zhou",
      "Zeping Xie",
      "Yi He"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "gsi_clinical_ringfenced",
    "status": "GSI_CLINICAL_SEPARATED",
    "productionWeight": 0.0,
    "ringFenced": "GSI_CLINICAL_SEPARATED",
    "equationSummary": "RING-FENCED GSI CLINICAL R&D (21 CFR / TBI separation): Single-pass EEG decision model - zero consumer GSE usage",
    "wiredModules": []
  },
  {
    "index": 107,
    "bibtexKey": "sifa2026trustjevprobabilitytyped",
    "aliasBibtexKeys": [
      "sifa2026youtrustjevproba_2612_07552"
    ],
    "arxivId": "2612.07552v1",
    "url": "https://arxiv.org/abs/2612.07552v1",
    "year": 2026,
    "title": "When Can You Trust a Jev Probability? Typed Decision Models as Measurements",
    "authors": [
      "Rafet Sifa",
      "Rajkumar Ramamurthy",
      "Tobias Deusser",
      "David Berghaus"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Restricted readout q_j = p_{t_j}/Z = softmax(z_S/T); proper Brier RL reward vs correctness-reward discrimination collapse (ECE vs AUROC)",
    "wiredModules": [
      "intelligence/calibration/jev_policy_and_consistency_kernels.py",
      "intelligence/jev/jev_typed_decision_and_escalation_gate.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 108,
    "bibtexKey": "goto2026forecastsportsoutcomesefficient",
    "aliasBibtexKeys": [
      "goto2026forecastsportsou_2604_17194"
    ],
    "arxivId": "2604.17194v1",
    "url": "https://arxiv.org/abs/2604.17194v1",
    "year": 2026,
    "title": "Forecast Sports Outcomes under Efficient Market Hypothesis: Theoretical and Experimental Analysis of Odds-Only and Generalised Linear Models",
    "authors": [
      "Kaito Goto",
      "Naoya Takeishi",
      "Takehisa Yairi"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "prediction_markets_and_betting_microstructure",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "OO-EPC odds-only conversion equalizing bookmaker profitability confidence across outcomes and single-parameter FL-GLM favourite-longshot bias model beating Multiplicative, Shin, and Power devig on 90k matches",
    "wiredModules": [
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
      "scripts/ops/run_wave_af_v50_84papers_lockstep_benchmark.py"
    ]
  },
  {
    "index": 109,
    "bibtexKey": "ding2026fifaworldcup2026",
    "aliasBibtexKeys": [
      "ding2026fifaworldcup2026_2607_17765"
    ],
    "arxivId": "2607.17765v1",
    "url": "https://arxiv.org/abs/2607.17765v1",
    "year": 2026,
    "title": "FIFA World Cup 2026 as a Contamination-Free Benchmark for LLM Forecasting Agents: Four Models, a Bookmaker, and 104 Matches",
    "authors": [
      "Jiacheng Ding",
      "Cong Guo",
      "Jason Xu"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "WC2026-Agents contamination-free prospective benchmark across 104 World Cup matches pitting 4 frontier search-act-reflect LLMs against closing 1X2 betting odds (-18% to +10% ROI)",
    "wiredModules": []
  },
  {
    "index": 110,
    "bibtexKey": "jiang2026jevmemsystemonecontrolledagenticmemory",
    "aliasBibtexKeys": [
      "jiang2026jevmemsystemonec_2609_23986"
    ],
    "arxivId": "2609.23986v1",
    "url": "https://arxiv.org/abs/2609.23986v1",
    "year": 2026,
    "title": "Jev-Mem: System-One-Controlled Agentic Memory for Efficient AI Agents",
    "authors": [
      "Dongming Jiang",
      "Yi Li",
      "Bingzhe Li"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Jev-Mem System-One memory control plane: exponential graph-budget allocation w_g = p_g^gamma / sum p_j^gamma, RRF Eq (16), recency-weighted scoring, and sufficiency/utility stopping rules (0.777 LoCoMo)",
    "wiredModules": [
      "intelligence/jev/jev_typed_decision_and_escalation_gate.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 111,
    "bibtexKey": "abouelhadid2026eojevdecisionmodelearth",
    "aliasBibtexKeys": [
      "abouelhadid2026eojevdecisionmod_2611_03371"
    ],
    "arxivId": "2611.03371v1",
    "url": "https://arxiv.org/abs/2611.03371v1",
    "year": 2026,
    "title": "EO-Jev: Decision Model for Earth Observation",
    "authors": [
      "Mohamed Atef Abouelhadid",
      "Diaa Addeen Abuhani",
      "Muhammad Akhtar Munir",
      "Fahad Shahbaz Khan",
      "Salman Khan"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "EO-Jev single-pass Earth Observation probability model low-rank adapted from d3-flash (8.4B), improving accuracy on 26/30 benchmarks and lowering ECE on 21/28 specialist comparisons",
    "wiredModules": []
  },
  {
    "index": 112,
    "bibtexKey": "zhang2026scopeactscopingdecisionmodels",
    "aliasBibtexKeys": [
      "zhang2026scopeactscopingd_2609_30186"
    ],
    "arxivId": "2609.30186v2",
    "url": "https://arxiv.org/abs/2609.30186v2",
    "year": 2026,
    "title": "ScopeAct: Scoping Decision Models for Reliable Multi-Step Execution in Mobile GUI Agents",
    "authors": [
      "Linghua Zhang"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "ScopeAct training-free mobile GUI execution delegating per-step candidate choice to decision models under VLM subgoal contracts, stall/repeat BREAK escalation, and AXTree action binding",
    "wiredModules": [
      "intelligence/calibration/jev_policy_and_consistency_kernels.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 113,
    "bibtexKey": "tu2026jamsoptimizingtrainingfreedecision",
    "aliasBibtexKeys": [
      "tu2026jamsoptimizingtr_2611_37474"
    ],
    "arxivId": "2611.37474v1",
    "url": "https://arxiv.org/abs/2611.37474v1",
    "year": 2026,
    "title": "JAMS: Optimizing Training-Free Decision Models with Judge-Gated Agentic Middleware Search",
    "authors": [
      "Hu Tu",
      "Zhen Zhao",
      "Linjian Meng",
      "Yuqi Fang"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "JAMS judge-gated evolutionary middleware search optimizing training-free decision procedures across prompts and option framing (+8.1% avg score and 5.3x speedup across six unseen tasks)",
    "wiredModules": [
      "intelligence/calibration/jev_policy_and_consistency_kernels.py"
    ]
  },
  {
    "index": 114,
    "bibtexKey": "walsh2024machinelearningsportsbetting",
    "aliasBibtexKeys": [
      "walsh2023machinelearnings_2303_06021"
    ],
    "arxivId": "2303.06021v4",
    "url": "https://arxiv.org/abs/2303.06021v4",
    "year": 2023,
    "title": "Machine learning for sports betting: should model selection be based on accuracy or calibration?",
    "authors": [
      "Conor Walsh",
      "Alok Joshi"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "prediction_markets_and_betting_microstructure",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Empirical proof across multi-season NBA betting markets that calibration-selected ML models achieve +34.69% mean ROI vs -35.17% for accuracy-selected models",
    "wiredModules": [
      "intelligence/calibration/wiring_order_v2_learned_weights_and_gates.py",
      "intelligence/kernels/night_vault_sports_betting_and_dfs_methods.py",
      "intelligence/nba/corpus_slices/master_archives_equations.json",
      "intelligence/nba/nba_equation_and_prior_registry.json",
      "packages/prediction-engine/src/evaluation/selection-metric.ts",
      "scripts/ops/build_downloads_125_mind_feeds_2026_12_02.py",
      "scripts/ops/build_wiring_order_v2_artifact_ledger.py",
      "scripts/ops/extract_downloads_125_nvidia_wave1_2026_12_02.py"
    ]
  },
  {
    "index": 115,
    "bibtexKey": "galekwa2024systematicreviewmachinelearning",
    "aliasBibtexKeys": [
      "galekwa2024systematicreview_2410_21484"
    ],
    "arxivId": "2410.21484v1",
    "url": "https://arxiv.org/abs/2410.21484v1",
    "year": 2024,
    "title": "A Systematic Review of Machine Learning in Sports Betting: Techniques, Challenges, and Future Directions",
    "authors": [
      "Rene Manasse Galekwa",
      "Jean Marie Tshimula",
      "Etienne Gael Tajeuna",
      "Kyamakya Kyandoghere"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "prediction_markets_and_betting_microstructure",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Systematic review of SVM, random forest, and neural betting pipelines covering dynamic odds modeling, value-bet detection, anomaly/fraud surveillance, and Kelly portfolio risk controls",
    "wiredModules": [
      "packages/data-ingestion/src/2410-21484v1-markets.ts",
      "scripts/ops/build_downloads_125_mind_feeds_2026_12_02.py",
      "scripts/ops/extract_downloads_125_nvidia_wave1_2026_12_02.py",
      "scripts/ops/extract_local_and_drive_corpus_2026_12_02.py",
      "scripts/ops/run_wave_af_v50_84papers_lockstep_benchmark.py"
    ]
  },
  {
    "index": 116,
    "bibtexKey": "dmochowski2026profitbiasidentitysportsbetting",
    "aliasBibtexKeys": [
      "dmochowski2026profitbiasidenti_2609_06739"
    ],
    "arxivId": "2609.06739v1",
    "url": "https://arxiv.org/abs/2609.06739v1",
    "year": 2026,
    "title": "The profit-bias identity in sports betting: bookmaker profit as the public's prediction error",
    "authors": [
      "Jacek P. Dmochowski"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "prediction_markets_and_betting_microstructure",
    "status": "WIRED_TS_REPAIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Dmochowski Proposition 1 profit-bias identity: E[pi(s)] = (1-phi)/2 + 2*(1+phi)*(theta*lambda + F_m*(1-F_m)*delta)",
    "wiredModules": [
      "intelligence/calibration/prediction_market_profit_bias_and_parlay_gate.py",
      "packages/data-ingestion/src/2609-06739v1-market-feed.ts",
      "packages/prediction-engine/src/reasoning/arxiv-reasoning-bridge.ts",
      "scripts/ingest-45-sunday-corpus-works-2026-10-25.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 117,
    "bibtexKey": "varghese2026informationspecializationconstrainedsynthesis",
    "aliasBibtexKeys": [
      "varghese2026informationspeci_2609_12495"
    ],
    "arxivId": "2609.12495v1",
    "url": "https://arxiv.org/abs/2609.12495v1",
    "year": 2026,
    "title": "Information Specialization and Constrained Synthesis in Multi-Agent LLM Forecasting: A Prospective Live-Study of the 2026 FIFA World Cup",
    "authors": [
      "Julian Varghese",
      "Lucas Bickmann",
      "Sarah Sandmann"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "sports_tracking_tactics_and_causal",
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Prospective 56-match World Cup multi-agent LLM study (quant + news specialists + critic + meta-agent) showing injury/press news specialist ties market Top-3 utility while synthesis adds minimal diversity",
    "wiredModules": []
  },
  {
    "index": 118,
    "bibtexKey": "gu2026prophetsprofitpredictionmarkets",
    "aliasBibtexKeys": [
      "gu2026doprophetsprofit_2607_06166"
    ],
    "arxivId": "2607.06166v3",
    "url": "https://arxiv.org/abs/2607.06166v3",
    "year": 2026,
    "title": "When do prophets profit in prediction markets?",
    "authors": [
      "Anri Gu",
      "Nicole Kagan",
      "Alec Sun",
      "Jibang Wu",
      "Haifeng Xu"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "prediction_markets_and_betting_microstructure",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "General proper-betting rule w proportional to (p_model - q_market) / liquidity for order-book markets with three-term profit decomposition (score gap, disagreement divergence, liquidity cost)",
    "wiredModules": [
      "packages/prediction-engine/src/2607-06166-when-do-prophets-profit-in.ts"
    ]
  },
  {
    "index": 119,
    "bibtexKey": "zhuang2026startluxdecisionautothinkdecisionmodels",
    "aliasBibtexKeys": [
      "zhuang2026startluxdecision_2610_17309"
    ],
    "arxivId": "2610.17309v2",
    "url": "https://arxiv.org/abs/2610.17309v2",
    "year": 2026,
    "title": "StartLux-Decision: AutoThink Decision Models with Reinforcement Learning for Calibrated Deliberative Decisions",
    "authors": [
      "Xialie Zhuang",
      "Zunhai Su",
      "Jia Pan",
      "Ngai Wong",
      "Guanhua Chen",
      "Chuan-Wei Kuo"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "StartLux-Decision AutoThink RL with Calibrated Deliberative Decisions (RLCD^2) using proper-scoring rewards from a frozen reference and reasoning-length penalties (-65% trace length, 73.4 Decision Index)",
    "wiredModules": [
      "intelligence/calibration/jev_policy_and_consistency_kernels.py"
    ]
  },
  {
    "index": 120,
    "bibtexKey": "he2026jevsupportclinicaltrial",
    "aliasBibtexKeys": [
      "he2026jevsupportclinic_2610_35721"
    ],
    "arxivId": "2610.35721v1",
    "url": "https://arxiv.org/abs/2610.35721v1",
    "year": 2026,
    "title": "Can JEV Support Clinical Trial Criteria Assessment?",
    "authors": [
      "Mengxian He",
      "Ziyue Gao",
      "Chun Li",
      "Shunyi Zhang",
      "Hao Wei",
      "Minqing Zhang",
      "Wu Yuan"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "gsi_clinical_ringfenced",
    "status": "GSI_CLINICAL_SEPARATED",
    "productionWeight": 0.0,
    "ringFenced": "GSI_CLINICAL_SEPARATED",
    "equationSummary": "RING-FENCED GSI CLINICAL R&D: Clinical trial criteria assessment via JEV - zero consumer GSE usage",
    "wiredModules": []
  },
  {
    "index": 121,
    "bibtexKey": "pippinggamon2026extremepathbenchmarkssequentialprobability",
    "aliasBibtexKeys": [
      "pippinggamon2026blownleadparadox_2601_18774"
    ],
    "arxivId": "2601.18774v4",
    "url": "https://arxiv.org/abs/2601.18774v4",
    "year": 2026,
    "title": "The Blown Lead Paradox: A Pathwise Calibration Benchmark for Win Probability Forecasts",
    "authors": [
      "Jonathan Pipping-Gamon",
      "Abraham J. Wyner"
    ],
    "pillar": "Pillar-C-Markets-Sports",
    "lane": "calibration_and_forecast_aggregation",
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Blown Lead Paradox pathwise peak win-probability calibration benchmark and discrete PIT martingale diagnostic identifying systematic +1.3% (tail) excess inflated live WP peaks in NBA vs NFL feeds",
    "wiredModules": [
      "intelligence/kernels/alphaxiv_85paper_universe_copula_hvz_blownlead_v51.py",
      "intelligence/models/phase115_v51_section9_11_18pillar_universe_retraining.py",
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
      "intelligence/ops/mlops_drift_lineage_memory_hub.py",
      "packages/feature-store/src/blown-lead-monitor-2601.ts",
      "scripts/build-grounded-mind-corpus.mjs",
      "scripts/ops/run_wave_af_v50_84papers_lockstep_benchmark.py"
    ]
  },
  {
    "index": 122,
    "bibtexKey": "li2026jevasajudgeacceptconfidentescalate",
    "aliasBibtexKeys": [
      "li2026jevasajudgeaccep_2609_26550"
    ],
    "arxivId": "2609.26550v6",
    "url": "https://arxiv.org/abs/2609.26550v6",
    "year": 2026,
    "title": "JEV-as-a-Judge: Accept When Confident, Escalate When Unsure",
    "authors": [
      "Yubo Li",
      "Yidi Miao",
      "Ramayya Krishnan",
      "Rema Padman"
    ],
    "pillar": "Pillar-A-JEV",
    "lane": "jev_decision_and_forecaster_calibration",
    "status": "WIRED_LIVE",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "JEV-as-a-Judge selective cascade: accept when symmetric q_max >= tau else escalate; ~0.36% JEV fee vs 41% cascade fee at GPT-6 accuracy",
    "wiredModules": [
      "intelligence/jev/jev_typed_decision_and_escalation_gate.py",
      "scripts/ops/gse_sniper_card.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  }
];

export interface QueryBib87Input {
  readonly pillar?: string;
  readonly lane?: string;
  readonly arxivId?: string;
  readonly bibtexKey?: string;
  readonly status?: string;
  readonly excludeRingFenced?: boolean;
  readonly search?: string;
  readonly limit?: number;
}

function matchesBibKey(
  primaryKey: string,
  aliases: readonly string[] | undefined,
  normalizedQueryKey: string,
): boolean {
  if (normalizeBibKey(primaryKey) === normalizedQueryKey) return true;
  return Boolean(aliases?.some((ak) => normalizeBibKey(ak) === normalizedQueryKey));
}

/** Query the 87 newly verified arXiv corpus expansion entries. */
export function queryBib87Expansion(query: QueryBib87Input = {}): Bib87ExpansionEntry[] {
  let out = [...BIB87_EXPANSION_ENTRIES];
  if (query.excludeRingFenced) {
    out = out.filter((e) => e.ringFenced === null);
  }
  if (query.pillar && query.pillar.trim()) {
    const pNorm = query.pillar.trim().toLowerCase();
    out = out.filter((e) => e.pillar.toLowerCase() === pNorm);
  }
  if (query.lane && query.lane.trim()) {
    const lNorm = query.lane.trim().toLowerCase();
    out = out.filter((e) => e.lane.toLowerCase() === lNorm);
  }
  if (query.status && query.status.trim()) {
    const sNorm = query.status.trim().toLowerCase();
    out = out.filter((e) => e.status.toLowerCase() === sNorm);
  }
  if (query.arxivId && query.arxivId.trim()) {
    const idNorm = query.arxivId.trim().toLowerCase().replace(/^arxiv:/, "");
    out = out.filter((e) => e.arxivId.toLowerCase().startsWith(idNorm));
  }
  if (query.bibtexKey && query.bibtexKey.trim()) {
    const kNorm = normalizeBibKey(query.bibtexKey);
    out = out.filter((e) => matchesBibKey(e.bibtexKey, e.aliasBibtexKeys, kNorm));
  }
  if (query.search && query.search.trim()) {
    const q = normalizeBibKey(query.search);
    out = out.filter(
      (e) =>
        e.title.toLowerCase().includes(q) ||
        normalizeBibKey(e.bibtexKey).includes(q) ||
        Boolean(e.aliasBibtexKeys?.some((ak) => normalizeBibKey(ak).includes(q))) ||
        e.equationSummary.toLowerCase().includes(q) ||
        e.arxivId.toLowerCase().includes(q) ||
        e.authors.some((a) => a.toLowerCase().includes(q)),
    );
  }
  if (query.limit !== undefined && query.limit >= 0) {
    out = out.slice(0, query.limit);
  }
  return out;
}

/** Query the unified 122-entry corpus (BIB35 + BIB87 expansion). */
export function queryBib122Bibliography(query: QueryBib87Input = {}): UnifiedBib122Entry[] {
  const unified: UnifiedBib122Entry[] = [
    ...BIB35_ENTRIES.map((e) => ({
      index: e.index,
      sourceBatch: "BIB35" as const,
      bibtexKey: e.bibtexKey,
      ...(e.aliasBibtexKeys ? { aliasBibtexKeys: e.aliasBibtexKeys } : {}),
      arxivId: e.arxivId,
      ...(e.doi ? { doi: e.doi } : {}),
      year: e.year,
      title: e.title,
      pillar: "BIB35-CORE",
      lane: e.lane,
      status: "WIRED_LIVE",
      productionWeight: 1.0,
      ringFenced: null,
      equationSummary: e.equationSummary,
      wiredModules: e.wiredModules,
    })),
    ...BIB87_EXPANSION_ENTRIES.map((e) => ({
      index: e.index,
      sourceBatch: "BIB87" as const,
      bibtexKey: e.bibtexKey,
      ...(e.aliasBibtexKeys ? { aliasBibtexKeys: e.aliasBibtexKeys } : {}),
      arxivId: e.arxivId,
      ...(e.doi ? { doi: e.doi } : {}),
      year: e.year,
      title: e.title,
      authors: e.authors,
      pillar: e.pillar,
      lane: e.lane,
      status: e.status,
      productionWeight: e.productionWeight,
      ringFenced: e.ringFenced,
      equationSummary: e.equationSummary,
      wiredModules: e.wiredModules,
    })),
  ];

  let out = unified;
  if (query.excludeRingFenced) {
    out = out.filter((e) => e.ringFenced === null);
  }
  if (query.pillar && query.pillar.trim()) {
    const pNorm = query.pillar.trim().toLowerCase();
    out = out.filter((e) => (e.pillar ?? "").toLowerCase() === pNorm);
  }
  if (query.lane && query.lane.trim()) {
    const lNorm = query.lane.trim().toLowerCase();
    out = out.filter((e) => e.lane.toLowerCase() === lNorm);
  }
  if (query.status && query.status.trim()) {
    const sNorm = query.status.trim().toLowerCase();
    out = out.filter((e) => e.status.toLowerCase() === sNorm);
  }
  if (query.arxivId && query.arxivId.trim()) {
    const idNorm = query.arxivId.trim().toLowerCase().replace(/^arxiv:/, "");
    out = out.filter((e) => e.arxivId !== null && e.arxivId.toLowerCase().startsWith(idNorm));
  }
  if (query.bibtexKey && query.bibtexKey.trim()) {
    const kNorm = normalizeBibKey(query.bibtexKey);
    out = out.filter((e) => matchesBibKey(e.bibtexKey, e.aliasBibtexKeys, kNorm));
  }
  if (query.search && query.search.trim()) {
    const q = normalizeBibKey(query.search);
    out = out.filter(
      (e) =>
        e.title.toLowerCase().includes(q) ||
        normalizeBibKey(e.bibtexKey).includes(q) ||
        Boolean(e.aliasBibtexKeys?.some((ak) => normalizeBibKey(ak).includes(q))) ||
        e.equationSummary.toLowerCase().includes(q) ||
        (e.arxivId ? e.arxivId.toLowerCase().includes(q) : false) ||
        (e.authors ? e.authors.some((a) => a.toLowerCase().includes(q)) : false),
    );
  }
  if (query.limit !== undefined && query.limit >= 0) {
    out = out.slice(0, query.limit);
  }
  return out;
}
