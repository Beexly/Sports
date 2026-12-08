/**
 * @file bib87-corpus-expansion.ts
 * 87 new verified arXiv entries integrated with BIB35_ENTRIES to form the
 * unified 122-entry verified literature catalog in @gse/mcp-equations-server.
 * All author strings use pure 7-bit ASCII NFKD Latin transliteration.
 * Clinical/EEG papers are strictly tagged GSI_CLINICAL_SEPARATED (weight 0.0).
 */

import { BIB35_ENTRIES } from "./bib35-verified-bibliography.js";

export type Bib87Status =
  | "WIRED_LIVE"
  | "WIRED_TS_REPAIRED"
  | "EXISTING_PYTHON_OR_TS_WIRED"
  | "GSI_CLINICAL_SEPARATED"
  | "UNTESTED - QUEUED FOR EVALUATION";

export interface Bib87ExpansionEntry {
  readonly index: number;
  readonly bibtexKey: string;
  readonly arxivId: string;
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
  readonly arxivId: string | null;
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
    "bibtexKey": "yeung2025openstarlabopena_2502_02785",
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
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Sports analytics has become both more professional and sophisticated, driven by the growing availability of detailed performance data. This progress enables applications such as match outcome prediction, player scouting,...",
    "wiredModules": [
      "packages/data-ingestion/src/2502-02785v2-tracklet-association.ts"
    ]
  },
  {
    "index": 37,
    "bibtexKey": "chen2026sportsagentselfe_2611_33700",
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
    "equationSummary": "Conversational sports analytics requires accurate, evidence-based responses with low latency. Changes in query distributions, data resources, and model behavior can degrade static agent configurations, motivating control...",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 38,
    "bibtexKey": "jing2026baskettacticsben_2611_40744",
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
    "equationSummary": "Understanding basketball tactics requires reasoning about how coordinated actions and defensive responses shape a possession. Such reasoning also requires assessing tactical execution separately from scoring outcomes, si...",
    "wiredModules": [
      "intelligence/nba/nba_role_copula_and_tactics.py"
    ]
  },
  {
    "index": 39,
    "bibtexKey": "radke2025simulatingtracki_2503_19809",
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
    "equationSummary": "Advanced analytics have transformed how sports teams operate, particularly in episodic sports like baseball. Their impact on continuous invasion sports, such as soccer and ice hockey, has been limited due to increased ga...",
    "wiredModules": [
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
      "packages/data-ingestion/src/stint-extractor-2503.ts",
      "scripts/ops/run_wave_af_v50_84papers_lockstep_benchmark.py"
    ]
  },
  {
    "index": 40,
    "bibtexKey": "jablonski2026optimizationoppo_2604_01954",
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
    "equationSummary": "Cloud infrastructure supports the efficient operation of data pipelines regarding requirements like cost, speed, and resource utilization. We present an integrated view of optimization opportunities for cloud-based data ...",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py"
    ]
  },
  {
    "index": 41,
    "bibtexKey": "kramer2025towardsnextgener_2507_13892",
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
    "equationSummary": "Data engineering pipelines are a widespread way to provide high-quality data for all kinds of data science applications. However, numerous challenges still remain in the composition and operation of such pipelines. Data ...",
    "wiredModules": []
  },
  {
    "index": 42,
    "bibtexKey": "rao2026gentacgenerative_2604_11786",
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
    "equationSummary": "Modeling open-play soccer tactics is a formidable challenge due to the stochastic, multi-agent nature of the game. Existing computational approaches typically produce single, deterministic trajectory forecasts or focus o...",
    "wiredModules": []
  },
  {
    "index": 43,
    "bibtexKey": "anderson2026tracesfinegraine_2610_39981",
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
    "bibtexKey": "tran2026mlopsbenchbenchm_2610_23506",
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
    "equationSummary": "AI agents are increasingly expected to modify and maintain machine-learning systems in production, yet existing benchmarks primarily evaluate either competition-style ML experimentation or generic repository issue resolu...",
    "wiredModules": [
      "intelligence/ops/forecast_artifact_contracts.py",
      "packages/types/src/forecast-artifact-contracts.ts"
    ]
  },
  {
    "index": 45,
    "bibtexKey": "ramezani2025datadrivenframew_2505_02170",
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
    "equationSummary": "Fantasy Premier League (FPL) requires managers to allocate a 100m budget across a 15-player squad and choose a legal starting eleven, captain, and bench under uncertainty about future player points. We integrate player-l...",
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
    "bibtexKey": "kim2026elastictrajector_2608_30227",
    "arxivId": "2608.30227v2",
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
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Combining event and tracking data is fundamental to modern soccer analytics, yet the two sources are rarely well aligned: event timestamps recorded by human annotators often miss the true moment of the action, distorting...",
    "wiredModules": []
  },
  {
    "index": 47,
    "bibtexKey": "hao2026continualtesttim_2611_37206",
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
    "equationSummary": "Machine learning models in supply chain operations are often deployed under changing business conditions, where relationships learned from historical data may become unreliable and outcome labels are not immediately avai...",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 48,
    "bibtexKey": "jo2026versaverifiedeve_2601_21981",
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
    "equationSummary": "Event stream data is a critical resource for fine-grained analysis across various domains, including financial transactions, system operations, and sports. In sports, it is actively used for fine-grained analyses such as...",
    "wiredModules": [
      "intelligence/ops/forecast_artifact_contracts.py",
      "packages/types/src/forecast-artifact-contracts.ts",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 49,
    "bibtexKey": "handina2026strategicdecisio_2609_14907",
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
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Machine learning (ML) predictions are increasingly being used to guide decision-making, giving rise to the problem of decision-focused learning (DFL) where predictors are optimized for downstream decision quality rather ...",
    "wiredModules": []
  },
  {
    "index": 50,
    "bibtexKey": "acharya2026trustworthygeosp_2611_25884",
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
    "equationSummary": "Publicly available geospatial data provide increasing opportuni- ties for data-driven maritime analytics and predictive modelling. However, their availability does not necessarily imply that the underlying observations a...",
    "wiredModules": []
  },
  {
    "index": 51,
    "bibtexKey": "alnasir2026aidrivenscientif_2609_21162",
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
    "equationSummary": "Artificial intelligence (AI) is increasingly embedded within scientific computing workflows that combine simulation, data processing, optimisation, visualisation and experimental or observational components. Learned mode...",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py"
    ]
  },
  {
    "index": 52,
    "bibtexKey": "pan2026reliabilityengin_2609_35316",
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
    "equationSummary": "AI reliability concerns whether an AI system performs its intended function dependably over a stated period and under stated operating conditions, with clear evidence. As these systems become more autonomous, this functi...",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py"
    ]
  },
  {
    "index": 53,
    "bibtexKey": "correia2026unespdatalensrmr_2609_08184",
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
    "equationSummary": "The growing reliance on data in analytical processes and evidence-based decision-making has reinforced the importance of Data Engineering in building pipelines capable of integrating, transforming, validating, and delive...",
    "wiredModules": [
      "intelligence/ops/forecast_artifact_contracts.py",
      "packages/ingestion-pipeline/src/source-snapshot.ts",
      "packages/types/src/forecast-artifact-contracts.ts"
    ]
  },
  {
    "index": 54,
    "bibtexKey": "choi2026spacecreatingver_2608_09887",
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
    "equationSummary": "Ball possession is the most-cited and most-misleading number in football: 60% recycled in one's own half is not 60% spent pinning the opponent back. Existing event-based possession-value frameworks (expected threat, VAEP...",
    "wiredModules": [
      "packages/prediction-engine/src/2608-09887v1-spacecreating-versus-dead-possession-an.ts"
    ]
  },
  {
    "index": 55,
    "bibtexKey": "alenezi2026reshapingsdlcdat_2608_17824",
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
    "equationSummary": "The traditional Software Development Lifecycle (SDLC) assumes that system behavior is determined primarily by source code, allowing correctness to be specified, implemented, and verified through code-centric practices. D...",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py"
    ]
  },
  {
    "index": 56,
    "bibtexKey": "cina2026trustworthydatam_2610_01282",
    "arxivId": "2610.01282v1",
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
    "equationSummary": "The rapid evolution of Intelligent Transportation Systems and Logistics (ITS\\&L) has become a cornerstone of the modern social economy, relying heavily on the integration of Data, Artificial Intelligence (AI), and, more ...",
    "wiredModules": []
  },
  {
    "index": 57,
    "bibtexKey": "valli2026multiobjectivedr_2611_10313",
    "arxivId": "2611.10313v1",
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
    "equationSummary": "DARE multi-objective drift agent over {defer, fine_tune} with reward Delta_p - w_cost*c - lambda_act*1[fine_tune] + lambda_def*1[defer & d<tau_d] and locked LinUCB",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py",
      "intelligence/ops/mlops_drift_lineage_memory_hub.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 58,
    "bibtexKey": "ide2026strategicmultiag_2610_05961",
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
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Valuing player actions in football, a complex multi-agent system, requires accounting for strategic interactions among 22 players, including off-ball movements and defensive positioning. Existing reinforcement-learning-b...",
    "wiredModules": []
  },
  {
    "index": 59,
    "bibtexKey": "wang2026hierarchicalposs_2609_04803",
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
    "equationSummary": "Pass receiver selection is a fundamental task in football analytics, aiming to predict the intended receiver under a given game state. This task is challenging with event-centered freeze-frame observations, a broadcast-l...",
    "wiredModules": []
  },
  {
    "index": 60,
    "bibtexKey": "xu2026tacticgengroundi_2604_18210",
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
    "equationSummary": "Success in association football relies on both individual skill and coordinated tactics. While recent advancements in spatio-temporal data and deep learning have enabled predictive analyses like trajectory forecasting, t...",
    "wiredModules": []
  },
  {
    "index": 61,
    "bibtexKey": "gopinath2026rethinkingdataqu_2609_31191",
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
    "equationSummary": "Data quality research has usually treated data as an input that is stored, processed, and validated. In AI-driven software-intensive systems, data also shapes model behavior, evaluation, and lawful use. Empirical evidenc...",
    "wiredModules": [
      "packages/prediction-engine/src/enterprise/universal-world-model-sdk.ts",
      "packages/prediction-engine/src/forecasting/llm-probability-and-hybrid-forecasters.ts",
      "scripts/ops/academic_mcp_bridge.py"
    ]
  },
  {
    "index": 62,
    "bibtexKey": "sakhinana2026forwarddeployedf_2608_29615",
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
    "equationSummary": "Across industries, machine-learning systems support applications ranging from prediction and anomaly detection to forecasting, optimization, and scheduling, yet operationalizing these systems requires coordinating applic...",
    "wiredModules": [
      "intelligence/ops/autonomous_mlops_reliability_guards.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 63,
    "bibtexKey": "ruizmenarguez2026impactformations_2602_16830",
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
    "bibtexKey": "yeung2026aisocceranalysts_2609_11224",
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
    "equationSummary": "Sports data analysts translate domain questions into insights by combining computation with sport-specific domain expertise. Large language models ease programming, but prompt-to-report workflows may obscure decisions an...",
    "wiredModules": []
  },
  {
    "index": 65,
    "bibtexKey": "groom2026maximisingsetpie_2606_06353",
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
    "equationSummary": "Machine learning is increasingly employed for the evaluation of football tactics. However, existing approaches focus on characterising historical actions or analyst-specified counterfactual scenarios. In this work, we se...",
    "wiredModules": []
  },
  {
    "index": 66,
    "bibtexKey": "singh2026verifiablereward_2607_00164",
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
    "equationSummary": "Reinforcement learning with verifiable rewards can in principle train calibrated probabilistic forecasters, since a proper scoring rule such as the Brier score is computed from outcomes alone and is minimized in expectat...",
    "wiredModules": [
      "intelligence/jev/jev_curate.py",
      "packages/prediction-engine/src/calibration/teacher-calibration.ts",
      "packages/prediction-engine/src/empirical-rate-teacher.ts",
      "scripts/build_gse_nfl_rlvr_3suites.py"
    ]
  },
  {
    "index": 67,
    "bibtexKey": "penn2025dynamicgraphbase_2508_15956",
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
    "bibtexKey": "watts2026dummyrapmreprese_2608_19454",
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
    "equationSummary": "Regularized Adjusted Plus-Minus (RAPM) uses stint-level lineup indicators to estimate player contributions to scoring margin. When low-minute player columns are removed, their stints remain in the data, but the design ma...",
    "wiredModules": [
      "intelligence/nba/corpus_slices/master_archives_equations.json",
      "intelligence/nba/nba_equation_and_prior_registry.json",
      "packages/prediction-engine/src/2608-19454-dummy-rapm-representing-lowminute-players.ts"
    ]
  },
  {
    "index": 69,
    "bibtexKey": "choi2026trainingfreeoffs_2607_11548",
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
    "equationSummary": "Spatial football metrics such as pitch control assume access to the positions of all 22 players, yet the most widely available source of positional data -- the broadcast main camera -- shows only 10-16 of them at any mom...",
    "wiredModules": [
      "intelligence/coaching/google_drive_and_onedrive_omni_situational_engine.py",
      "packages/prediction-engine/src/2607-11548v1-trainingfree-offscreen-player-imputation-for.ts",
      "scripts/ops/ingest_wave12_entire_google_drive_and_onedrive.py"
    ]
  },
  {
    "index": 70,
    "bibtexKey": "moshrefi2026pricesprobabilit_2607_14430",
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
    "bibtexKey": "kim2026pathcrfballfrees_2602_12080",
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
    "equationSummary": "Despite recent advances in AI, event data collection in soccer still relies heavily on labor-intensive manual annotation. Although prior work has explored automatic event detection using player and ball trajectories, bal...",
    "wiredModules": []
  },
  {
    "index": 72,
    "bibtexKey": "gutierrezperez2026learninghumanspo_2610_36183",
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
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "We study time-to-arrival (TTA) in sports: the shortest plausible time a player needs to reach an arbitrary location on the pitch given their current kinematic state, estimated as the lower envelope of observed locomotion...",
    "wiredModules": []
  },
  {
    "index": 73,
    "bibtexKey": "yu2026posteriorcomputa_2612_03168",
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
    "equationSummary": "Basketball analysts increasingly group players into roles inferred from statistics rather than listed positions. Existing clusterings let size and career stage shape these roles: a seven-footer's rebounding or a rookie's...",
    "wiredModules": [
      "intelligence/nba/nba_role_copula_and_tactics.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 74,
    "bibtexKey": "yu2026shootingfitriska_2611_33820",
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
    "equationSummary": "Roster construction is a critical decision problem in professional basketball, requiring teams to balance player quality, player complementarity, and financial constraints under uncertainty. Existing roster optimization ...",
    "wiredModules": [
      "intelligence/nba/nba_role_copula_and_tactics.py"
    ]
  },
  {
    "index": 75,
    "bibtexKey": "williams2024expectedpointsab_2405_10453",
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
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "In this paper, we propose two novel basketball metrics: ``expected points'' for team-based comparisons and ``expected points above average (EPAA)'' as a player-evaluation tool. Established within the Bayesian hierarchica...",
    "wiredModules": []
  },
  {
    "index": 76,
    "bibtexKey": "teoh2025coherentmultiage_2511_18248",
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
    "equationSummary": "Jointly forecasting trajectories of multiple interacting agents is a core challenge in sports analytics and other domains involving complex group dynamics. Accurate prediction enables realistic simulation and strategic u...",
    "wiredModules": []
  },
  {
    "index": 77,
    "bibtexKey": "guan2026whofillsgaproles_2611_34688",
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
    "bibtexKey": "horton2025largescaleingame_2511_18730",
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
    "equationSummary": "Football (soccer) is a sport that is characterised by complex game play, where players perform a variety of actions, such as passes, shots, tackles, fouls, in order to score goals, and ultimately win matches. Accurately ...",
    "wiredModules": [
      "intelligence/kernels/alphaxiv_85paper_universe_copula_hvz_blownlead_v51.py",
      "intelligence/models/bk355_370_v50_lockstep_universe_reconciliation.py",
      "scripts/ops/run_wave_af_v50_84papers_lockstep_benchmark.py"
    ]
  },
  {
    "index": 79,
    "bibtexKey": "lacombe2025dontthinktwiceov_2508_15050",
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
    "bibtexKey": "peng2026hierarchicalbaye_2610_35473",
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
    "equationSummary": "Determining when athletes reach peak performance is a central question in sports science, with implications for talent identification, training design, and cross-discipline comparisons. Statistical inference is challengi...",
    "wiredModules": [
      "intelligence/nba/corpus_slices/arxiv_2026_equations.json",
      "intelligence/nba/nba_equation_and_prior_registry.json"
    ]
  },
  {
    "index": 81,
    "bibtexKey": "chen2026leaplikelihoodel_2609_01337",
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
    "bibtexKey": "li2026fastmodelsslowev_2610_02267",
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
    "equationSummary": "Agent harnesses make many small, typed decisions per task: which model to call, which tool to use, whether retrieved text is relevant, whether an input carries an injection. System-1 decision models answer such questions...",
    "wiredModules": [
      "intelligence/calibration/jev_policy_and_consistency_kernels.py"
    ]
  },
  {
    "index": 83,
    "bibtexKey": "brahme2026concaveprocesses_2609_33752",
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
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "NBA athlete performance tends to increase through early career as athletes develop and acclimate to the league, followed by decline due to age-related deterioration in athleticism. While this general pattern persists, th...",
    "wiredModules": []
  },
  {
    "index": 84,
    "bibtexKey": "renner2026automateddetecti_2610_11571",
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
    "equationSummary": "Spatio-temporal tracking data has opened new possibilities for detecting complex tactical patterns in football, yet modeling the interactive movements of multiple players remains challenging. This paper proposes a framew...",
    "wiredModules": []
  },
  {
    "index": 85,
    "bibtexKey": "nguyen2026adaptiveglicko2r_2607_01722",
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
    "equationSummary": "Football match outcome prediction is a challenging problem because team strength changes over time, match outcomes contain a high level of randomness, and draws play a central role in the result structure. Classical rati...",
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
    "bibtexKey": "schroder2026llmsoccerarenabe_2607_24573",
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
    "equationSummary": "Large language models (LLMs) increasingly support decisions about uncertain future events, yet evaluating their ability to forecast real-world outcomes remains difficult. In particular, existing benchmarks are typically ...",
    "wiredModules": [
      "packages/prediction-engine/src/reasoning/arxiv-reasoning-bridge.ts"
    ]
  },
  {
    "index": 87,
    "bibtexKey": "qu2026multimodalinjury_2608_21530",
    "arxivId": "2608.21530v1",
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
    "equationSummary": "Machine learning has had a positive impact on the sports industry, with one of its most promising applications being the prediction of athlete performance and injury risk. Recent advances have employed state-of-the-art m...",
    "wiredModules": [
      "intelligence/coaching/google_drive_and_onedrive_omni_situational_engine.py"
    ]
  },
  {
    "index": 88,
    "bibtexKey": "ricou2026whoiswhocomparin_2608_11228",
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
    "bibtexKey": "kono2024mathematicalmode_2406_08749",
    "arxivId": "2406.08749v2",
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
    "equationSummary": "In professional basketball, the accurate prediction of scoring opportunities based on strategic decision-making is crucial for spatial and player evaluations. However, traditional models often face challenges in accounti...",
    "wiredModules": [
      "intelligence/nba/nba_role_copula_and_tactics.py"
    ]
  },
  {
    "index": 90,
    "bibtexKey": "jacobs2026possessionlevelp_2605_24056",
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
    "equationSummary": "Regularized Adjusted Plus-Minus (RAPM) is the standard framework for estimating individual player impact in basketball. Its application requires possession-level stint data -- records of which five players shared the cou...",
    "wiredModules": [
      "intelligence/nba/corpus_slices/arxiv_2026_equations.json",
      "intelligence/nba/nba_equation_and_prior_registry.json"
    ]
  },
  {
    "index": 91,
    "bibtexKey": "peng2026twoheadsbetterth_2609_33257",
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
    "equationSummary": "Large language models (LLMs) are increasingly used to forecast real-world events, but access to the strongest individual forecaster may be costly or otherwise constrained. We study weak-to-strong forecast aggregation: ca...",
    "wiredModules": [
      "intelligence/engine/motif_21papers_13datasets_cqr_and_pik_engine.py",
      "packages/stealth-skeleton-provider/src/index.ts"
    ]
  },
  {
    "index": 92,
    "bibtexKey": "shimizu2026realtimewinproba_2602_19513",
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
    "status": "EXISTING_PYTHON_OR_TS_WIRED",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "This study proposes a statistically grounded framework for real-time win probability evaluation and player assessment in score-based team sports, based on minute-by-minute cumulative box-score data. We introduce a contin...",
    "wiredModules": [
      "packages/data-ingestion/src/2602-19513v1-score-model.ts"
    ]
  },
  {
    "index": 93,
    "bibtexKey": "deusser2026evaluatingbenchm_2609_37647",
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
    "equationSummary": "Jev is a commercial \"System One\" model from TypeSafe AI that does not generate text: given a state and typed questions, it returns a choice from fixed options, a position on a rubric, or the probability that a statement ...",
    "wiredModules": [
      "intelligence/calibration/jev_policy_and_consistency_kernels.py"
    ]
  },
  {
    "index": 94,
    "bibtexKey": "paleka2024consistencycheck_2412_18544",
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
    "bibtexKey": "rao2026decisionmodelsvs_2609_29769",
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
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "LLM judges now score outputs against rubrics, in benchmarks and as training rewards. Decision models return probabilities over permitted answers with a confidence score but no free text. Two such models are Jev and an op...",
    "wiredModules": []
  },
  {
    "index": 96,
    "bibtexKey": "zhuang2026beyondrankingdec_2611_11480",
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
    "equationSummary": "Decision models such as Jev are a new kind of relevance scorer. Their typed score primitive takes a question, an ordered set of textual relevance levels and a state, and returns a probability for each level directly, rat...",
    "wiredModules": [
      "intelligence/calibration/jev_policy_and_consistency_kernels.py"
    ]
  },
  {
    "index": 97,
    "bibtexKey": "paleka2025pitfallsevaluati_2506_00723",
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
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Large language models (LLMs) have recently been applied to forecasting tasks, with some works claiming these systems match or exceed human performance. In this paper, we argue that, as a community, we should be careful a...",
    "wiredModules": []
  },
  {
    "index": 98,
    "bibtexKey": "ling2026jevwilddatadrive_2609_30216",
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
    "equationSummary": "Jev is a fast, low-cost decision model that answers natural-language questions with choices, binary judgments, and scores. As its public ecosystem grows rapidly, it remains unclear how Jev is used across applications and...",
    "wiredModules": []
  },
  {
    "index": 99,
    "bibtexKey": "liu2026actorjudgeorteac_2611_17167",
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
    "equationSummary": "Decision models answer a question with a typed output, such as a choice among options with a probability for each, so one model can choose an agent's actions, evaluate actions already taken, or score every action to teac...",
    "wiredModules": []
  },
  {
    "index": 100,
    "bibtexKey": "clegg2026marketinitialise_2605_16066",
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
    "bibtexKey": "watts2026modelingjointdis_2611_10152",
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
    "bibtexKey": "you2026nativeprobabilit_2610_24692",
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
    "bibtexKey": "gangadharan2026systemonedecisio_2612_09244",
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
    "bibtexKey": "li2026intentinterpreta_2609_23136",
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
    "equationSummary": "Intent-based Open RAN needs an interpreter that turns intents into A1 policies within the loop of the RAN intelligent controller (RIC). Decision models such as Jev-1.13.0 return typed policy fields, whereas generative la...",
    "wiredModules": []
  },
  {
    "index": 105,
    "bibtexKey": "li2026specializeddecis_2610_11978",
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
    "equationSummary": "Jev is a \"System One\" model that returns a choice among given options instead of generating text. We study how such a specialized decision model compares with general-purpose large language models (LLMs). We evaluate Jev...",
    "wiredModules": []
  },
  {
    "index": 106,
    "bibtexKey": "zhu2026eegjevunifiedsin_2611_31875",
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
    "bibtexKey": "sifa2026youtrustjevproba_2612_07552",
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
    "bibtexKey": "goto2026forecastsportsou_2604_17194",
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
    "equationSummary": "Converting betting odds into accurate outcome probabilities is a fundamental challenge in order to use betting odds as a benchmark for sports forecasting and market efficiency analysis. In this study, we propose two meth...",
    "wiredModules": [
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
      "scripts/ops/run_wave_af_v50_84papers_lockstep_benchmark.py"
    ]
  },
  {
    "index": 109,
    "bibtexKey": "ding2026fifaworldcup2026_2607_17765",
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
    "equationSummary": "We introduce WC2026-Agents, a benchmark and dataset for evaluating large language models (LLMs) as autonomous forecasting agents on real, future events. For every one of the 104 matches of the 2026 FIFA World Cup, four f...",
    "wiredModules": []
  },
  {
    "index": 110,
    "bibtexKey": "jiang2026jevmemsystemonec_2609_23986",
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
    "status": "UNTESTED - QUEUED FOR EVALUATION",
    "productionWeight": 0.0,
    "ringFenced": null,
    "equationSummary": "Agentic memory is becoming essential for long-horizon AI agents, yet many existing systems rely on autoregressive LLMs to control how memories are organized, retrieved, and used, placing expensive generation on the criti...",
    "wiredModules": []
  },
  {
    "index": 111,
    "bibtexKey": "abouelhadid2026eojevdecisionmod_2611_03371",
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
    "equationSummary": "Earth observation (EO) workflows require selecting among known outcomes, estimating confidence, and processing large volumes of imagery. Generative vision-language models can address these tasks, but autoregressive decod...",
    "wiredModules": []
  },
  {
    "index": 112,
    "bibtexKey": "zhang2026scopeactscopingd_2609_30186",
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
    "equationSummary": "Vision-language models (VLMs) enable mobile GUI agents to execute complex tasks, but frequent VLM invocations incur substantial latency and API costs. Prior work mitigates this overhead by delegating low-level action sel...",
    "wiredModules": [
      "intelligence/calibration/jev_policy_and_consistency_kernels.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py"
    ]
  },
  {
    "index": 113,
    "bibtexKey": "tu2026jamsoptimizingtr_2611_37474",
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
    "equationSummary": "Decision models map an input and a predefined set of options to a probability distribution over those options; they power classification, routing, scoring, and verification in software systems, and the recent release of ...",
    "wiredModules": [
      "intelligence/calibration/jev_policy_and_consistency_kernels.py"
    ]
  },
  {
    "index": 114,
    "bibtexKey": "walsh2023machinelearnings_2303_06021",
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
    "equationSummary": "Sports betting's recent federal legalisation in the USA coincides with the golden age of machine learning. If bettors can leverage data to reliably predict the probability of an outcome, they can recognise when the bookm...",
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
    "bibtexKey": "galekwa2024systematicreview_2410_21484",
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
    "equationSummary": "The sports betting industry has experienced rapid growth, driven largely by technological advancements and the proliferation of online platforms. Machine learning (ML) has played a pivotal role in the transformation of t...",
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
    "bibtexKey": "dmochowski2026profitbiasidenti_2609_06739",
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
    "bibtexKey": "varghese2026informationspeci_2609_12495",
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
    "equationSummary": "Large language models are being organized into multi-agent systems with specialized roles, but whether such specialization produces distinct forecasts and whether subsequent synthesis improves utility remains unclear. In...",
    "wiredModules": []
  },
  {
    "index": 118,
    "bibtexKey": "gu2026doprophetsprofit_2607_06166",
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
    "equationSummary": "Prediction markets aggregate dispersed beliefs into prices that act as probabilistic forecasts of uncertain events. Classical theory establishes how a better-than-market forecast can yield positive trading profit. Howeve...",
    "wiredModules": [
      "packages/prediction-engine/src/2607-06166-when-do-prophets-profit-in.ts"
    ]
  },
  {
    "index": 119,
    "bibtexKey": "zhuang2026startluxdecision_2610_17309",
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
    "equationSummary": "We introduce StartLux-Decision, decision models from 0.8B to 27B parameters that combine efficient single-pass prediction with adaptive, confidence-guided reasoning. The Instant models use bidirectional attention in full...",
    "wiredModules": [
      "intelligence/calibration/jev_policy_and_consistency_kernels.py"
    ]
  },
  {
    "index": 120,
    "bibtexKey": "he2026jevsupportclinic_2610_35721",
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
    "bibtexKey": "pippinggamon2026blownleadparadox_2601_18774",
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
    "equationSummary": "Live win probabilities have given sports collapses a common numerical language: the highest win probability attained by the team that eventually lost. Yet this familiar number is a selected pathwise extreme. The losing p...",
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
    "bibtexKey": "li2026jevasajudgeaccep_2609_26550",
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
  readonly status?: string;
  readonly excludeRingFenced?: boolean;
  readonly search?: string;
  readonly limit?: number;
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
  if (query.search && query.search.trim()) {
    const q = query.search.trim().toLowerCase();
    out = out.filter(
      (e) =>
        e.title.toLowerCase().includes(q) ||
        e.bibtexKey.toLowerCase().includes(q) ||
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
      arxivId: e.arxivId,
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
      arxivId: e.arxivId,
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
  if (query.search && query.search.trim()) {
    const q = query.search.trim().toLowerCase();
    out = out.filter(
      (e) =>
        e.title.toLowerCase().includes(q) ||
        e.bibtexKey.toLowerCase().includes(q) ||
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
