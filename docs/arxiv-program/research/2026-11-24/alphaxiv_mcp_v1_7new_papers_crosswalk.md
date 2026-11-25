# alphaXiv Streamable HTTP MCP v1 (`https://api.alphaxiv.org/mcp/v1`) & 7 Newly Discovered NFL/World-Model Papers

- **Protocol:** Stateless Streamable HTTP (`POST` JSON-RPC -> SSE `text/event-stream`, MCP `2025-11-25`, zero `Mcp-Session-Id`)
- **Auth & Secret Hygiene:** Headless `Authorization: Bearer $ALPHAXIV_API_KEY` read strictly from environment (zero keys stored in git)
- **Verified Tools:** `25/25` (`6` Research, `7` Researcher, `12` Library & Publishing; `150/hr` GitHub ceiling & `publish_paper` Sovereign IP firewall active)
- **Terms Notice:** See `https://info.arxiv.org/help/api/index.html` and individual paper licenses.

| # | ID | Published | Target Kernel | Title | GSE Clean-Room Synthesis |
| --- | --- | --- | --- | --- | --- |
| 1 | [2406.17220](https://arxiv.org/abs/2406.17220) | 2024-06-25 | `BK-214` | NFL Ghosts: A framework for evaluating defender positioning with conditional density estimation | Factored 5D Ghost Defender RFCDE integral (1D YAC grid [-10, d_EZ+2] + 2D Ghost Location + inverse-distance 3D trajectory weights) |
| 2 | [2603.25901](https://arxiv.org/abs/2603.25901) | 2026-03-27 | `BK-215` | Decoding Defensive Coverage Responsibilities in American Football Using Factorized Attention Based Transformer Models | Factorized Temporal x Agent Coverage Attention (89%+ accuracy) -> Pre-Snap-to-Arrival Disguise Rate & Double-Coverage Rate |
| 3 | [2602.10784](https://arxiv.org/abs/2602.10784) | 2026-02-11 | `BK-215` | Integrating Unsupervised and Supervised Learning for the Prediction of Defensive Schemes in American football | Non-Homogeneous Pre-Snap Motion HMM latent mirroring/zone decoding + Elastic-Net/GBDT Man-vs-Zone scheme classifier |
| 4 | [2602.23233](https://arxiv.org/abs/2602.23233) | 2026-02-26 | `BK-216` | The Counterfactual Combine: A Causal Framework for Player Evaluation | Stochastic-Intervention Doubly-Robust TMLE Performance Above Random Replacement (PARR) on 4,922 NFL Field Goal Kicker-Weeks |
| 5 | [2303.05774](https://arxiv.org/abs/2303.05774) | 2023-03-10 | `BK-216` | NFL Career Success as Predicted by NFL Scouting Combine | Two-Stage Combine Hurdle Law: 83% Stage-1 NFL snap matriculation hurdle vs R^2=0.17 Stage-2 career snap decay w(s)=0.17*exp(-s/250) |
| 6 | [2502.16313](https://arxiv.org/abs/2502.16313) | 2025-02-23 | `BK-217` | A multilevel model with heterogeneous variances for snap timing in the National Football League | Multilevel Gamma Location-Scale Snap Timing (QB random log-shape u_q -> CV_q = 1/sqrt(alpha_q) suppressing defensive motion havoc) |
| 7 | [SuperMimic-2026](https://supermimic.github.io) | 2026-11-20 | `BK-217` | SuperMimic: Scaling Humanoid Whole-Body Control With One Differentiable World Model | Shared Differentiable Transition World Model w/ Short-Horizon Analytic BPTT Jacobian Gradients (>1000x RL efficiency) |
