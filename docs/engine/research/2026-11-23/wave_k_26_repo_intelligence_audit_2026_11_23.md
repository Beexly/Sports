# Wave K 26-Repo Intelligence, OCR/Visual-RAG, Spatial Physics & Entity Linkage Audit (2026-11-23)

- **Unique Repos:** 26 (plus 1 duplicate prompt URL noted: `https://github.com/zai-org/GLM-OCR`)
- **AGPL-3.0 Isolation:** `opendatalab/MinerU` and `opendatalab/PDF-Extract-Kit` quarantined as `RESEARCH_LEARN_ONLY_ISOLATED_CLI` (`production_allowed=False`).
- **rclone Binary Available:** `True` (dry-run credential exclusion verified).
- **Equation Matrix (`thousand_equation_matrix_2026.json`):** `{'registered': 6, 'added_ids': ['EQ-WK-SPLINK-FS-001', 'EQ-WK-COLPALI-MAXSIM-002', 'EQ-WK-LANCEDB-RRF-003', 'EQ-WK-UNRAVEL-PITCH-004', 'EQ-WK-NFLREADPY-XOPP-005', 'EQ-WK-OMNIDOC-NED-006'], 'total_equations': 9969, 'matrix_sha256': '144d41698cb73e530e67384283babad9d30d7eaa96bd2b93435559f0a4f3b445'}`

| Repo | Domain | Stars | License | Policy | GSE Wiring |
|---|---|---:|---|---|---|
| `deepseek-ai/DeepSeek-OCR-2` | ocr_vlm_visual_rag | 3560 | Apache-2.0 | `PRODUCTION_VLM_ENDPOINT` | Visual Causal Flow VLM payload builder and priority GPU OCR endpoint in multimodal_ocr_visual_router.py. |
| `allenai/olmocr` | ocr_vlm_visual_rag | 19842 | Apache-2.0 | `PRODUCTION_VLM_ENDPOINT` | PDF linearization payload router for dense academic/sports analytics papers in multimodal_ocr_visual_router.py. |
| `studio-dots-ai/dots.ocr` | ocr_vlm_visual_rag | 9240 | MIT | `PRODUCTION_VLM_ENDPOINT` | Single-VLM multilingual table/layout parser routed for charting tables in multimodal_ocr_visual_router.py. |
| `zai-org/GLM-OCR` | ocr_vlm_visual_rag | 7607 | Apache-2.0 | `PRODUCTION_VLM_ENDPOINT` | Fast GLM-OCR multimodal equation/table payload builder in multimodal_ocr_visual_router.py (noted 2x in prompt). |
| `illuin-tech/vidore-benchmark` | ocr_vlm_visual_rag | 278 | MIT | `EVAL_BENCHMARK` | Implemented vidore_ndcg_at_k visual document retrieval evaluation metric in multimodal_ocr_visual_router.py. |
| `AnswerDotAI/byaldi` | ocr_vlm_visual_rag | 852 | Apache-2.0 | `PRODUCTION_VISUAL_RAG` | Lightweight multi-vector late-interaction RAG routing contract for chart retrieval in multimodal_ocr_visual_router.py. |
| `illuin-tech/colpali` | ocr_vlm_visual_rag | 2860 | MIT | `PRODUCTION_VISUAL_RAG` | Implemented exact colpali_maxsim_score late-interaction operator in multimodal_ocr_visual_router.py and lancedb_hybrid_mind_rag.py. |
| `opendatalab/OmniDocBench` | ocr_vlm_visual_rag | 2184 | Apache-2.0 | `EVAL_BENCHMARK` | Implemented omnidocbench_normalized_edit_fidelity Levenshtein QA scorer in multimodal_ocr_visual_router.py. |
| `opendatalab/PDF-Extract-Kit` | ocr_vlm_visual_rag | 10081 | AGPL-3.0 | `RESEARCH_LEARN_ONLY_ISOLATED_CLI` | Cataloged under strict AGPL-3.0 quarantine (production_allowed=False) in multimodal_ocr_visual_router.py. |
| `opendatalab/UniMERNet` | ocr_vlm_visual_rag | 512 | Apache-2.0 | `PRODUCTION_VLM_ENDPOINT` | Real-world mathematical formula recognition payload contract in multimodal_ocr_visual_router.py. |
| `datalab-to/surya` | ocr_vlm_visual_rag | 21616 | Apache-2.0 | `PRODUCTION_NATIVE` | CPU-capable OCR/layout/reading-order backend option in multimodal_ocr_visual_router.py. |
| `PaddlePaddle/PaddleOCR` | ocr_vlm_visual_rag | 93087 | Apache-2.0 | `PRODUCTION_NATIVE` | CPU-native structured OCR/table backend option in multimodal_ocr_visual_router.py. |
| `opendatalab/MinerU` | ocr_vlm_visual_rag | 84220 | AGPL-3.0 | `RESEARCH_LEARN_ONLY_ISOLATED_CLI` | Cataloged under strict AGPL-3.0 quarantine (production_allowed=False) in multimodal_ocr_visual_router.py. |
| `chatdoc-com/OCRFlux` | ocr_vlm_visual_rag | 2533 | Apache-2.0 | `PRODUCTION_VLM_ENDPOINT` | 3B cross-page table/Markdown PDF parser payload contract in multimodal_ocr_visual_router.py. |
| `datalab-to/chandra` | ocr_vlm_visual_rag | 12744 | Apache-2.0 | `PRODUCTION_VLM_ENDPOINT` | Complex table/form OCR model endpoint contract in multimodal_ocr_visual_router.py. |
| `Yuliang-Liu/MonkeyOCR` | ocr_vlm_visual_rag | 6655 | Apache-2.0 | `PRODUCTION_VLM_ENDPOINT` | Lightweight LMM structured document parsing contract in multimodal_ocr_visual_router.py. |
| `allenai/papermage` | ocr_vlm_visual_rag | 819 | Apache-2.0 | `PRODUCTION_NATIVE` | Implemented CPU-native parse_scientific_pdf_structure layered span extractor in multimodal_ocr_visual_router.py. |
| `nflverse/nflreadpy` | sports_data_and_physics | 252 | MIT | `PRODUCTION_NATIVE` | Live 2026 W1-W11 PBP/NGS/FTN/PFR/ff_opportunity/ff_playerids ingester wired into nflreadpy_adapter.py and Wave K feature store. |
| `UnravelSports/unravelsports` | sports_data_and_physics | 250 | MPL-2.0 | `PRODUCTION_NATIVE` | Adapted velocity-projected pitch control and receiver separation graph physics in spatial_tracking_graph_physics.py. |
| `sportsdataverse/sportsdataverse-py` | sports_data_and_physics | 132 | MIT | `PRODUCTION_NATIVE` | Multi-sport normalized scoreboard adapter with fail-open ESPN public JSON support in sportsdataverse_adapter.py. |
| `lancedb/lancedb` | rag_linkage_research_infra | 11973 | Apache-2.0 | `PRODUCTION_NATIVE` | Embedded local disk vector+BM25+RRF Mind RAG index in intelligence/corpus/lancedb_hybrid_mind_rag.py. |
| `ggozad/haiku.rag` | rag_linkage_research_infra | 667 | MIT | `PRODUCTION_NATIVE` | Agentic hybrid RRF + late-interaction reranking architecture integrated in lancedb_hybrid_mind_rag.py. |
| `moj-analytical-services/splink` | rag_linkage_research_infra | 2597 | MIT | `PRODUCTION_NATIVE` | Fellegi-Sunter Jaro-Winkler Bayes-factor player linkage & ff_playerids crosswalk in fellegi_sunter_linkage.py. |
| `J535D165/pyalex` | rag_linkage_research_infra | 433 | MIT | `PRODUCTION_NATIVE` | OpenAlex literature fetcher paired with Crossref DOI checks in openalex_citation_verifier.py. |
| `federicodeponte/opendraft` | rag_linkage_research_infra | 540 | MIT | `PRODUCTION_NATIVE` | Verified-citation audit workflow preventing unverified DOIs in openalex_citation_verifier.py. |
| `rclone/rclone` | rag_linkage_research_infra | 61211 | MIT | `PRODUCTION_NATIVE` | Google Drive/R2 archive binary verified locally with secret-quarantine exclusion rules. |
