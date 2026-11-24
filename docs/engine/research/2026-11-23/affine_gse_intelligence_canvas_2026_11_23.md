# GSE x AFFiNE Knowledge Canvas (Wave L 10-Season Root-Cause Graph)

- **Generated UTC:** `2026-11-24T03:20:36Z`
- **Canvas Nodes:** `9` | **Causal Connector Edges:** `8`

```json
{
  "schema": "gse.affine_blocksuite_canvas.v1",
  "generated_at_utc": "2026-11-24T03:20:36Z",
  "surface": {
    "nodes": [
      {
        "id": "gse_root_node",
        "type": "affine:shape",
        "xywh": [
          500,
          40,
          320,
          110
        ],
        "title": "GSE 10-Season Root-Cause Engine",
        "summary": {
          "spread_ats": {
            "n": 2231,
            "wins": 1125,
            "losses": 1106,
            "accuracy": 0.5043,
            "brier": 0.25105,
            "log_loss": 0.69529
          },
          "props_11_markets": {
            "n_eval": 2008,
            "n_hits": 1328,
            "oos_dir_hit_rate": 0.6614
          }
        }
      },
      {
        "id": "fam_F1_efficiency_air_yac",
        "type": "affine:note",
        "xywh": [
          60,
          220,
          280,
          150
        ],
        "title": "F1_efficiency_air_yac",
        "feature_count": 6,
        "solo_brier": 0.25016,
        "lofo_marginal_brier": -0.00024
      },
      {
        "id": "fam_F2_turnover_td_luck",
        "type": "affine:note",
        "xywh": [
          380,
          220,
          280,
          150
        ],
        "title": "F2_turnover_td_luck",
        "feature_count": 3,
        "solo_brier": 0.25035,
        "lofo_marginal_brier": 6e-05
      },
      {
        "id": "fam_F3_qb_qbr_cpoe_cliff",
        "type": "affine:note",
        "xywh": [
          700,
          220,
          280,
          150
        ],
        "title": "F3_qb_qbr_cpoe_cliff",
        "feature_count": 5,
        "solo_brier": 0.2507,
        "lofo_marginal_brier": -0.00058
      },
      {
        "id": "fam_F4_trench_ol_continuity",
        "type": "affine:note",
        "xywh": [
          1020,
          220,
          280,
          150
        ],
        "title": "F4_trench_ol_continuity",
        "feature_count": 4,
        "solo_brier": 0.25037,
        "lofo_marginal_brier": -0.00038
      },
      {
        "id": "fam_F5_contract_injury_war",
        "type": "affine:note",
        "xywh": [
          60,
          420,
          280,
          150
        ],
        "title": "F5_contract_injury_war",
        "feature_count": 5,
        "solo_brier": 0.25033,
        "lofo_marginal_brier": -0.0002
      },
      {
        "id": "fam_F6_weather_aero_physics",
        "type": "affine:note",
        "xywh": [
          380,
          420,
          280,
          150
        ],
        "title": "F6_weather_aero_physics",
        "feature_count": 5,
        "solo_brier": 0.2503,
        "lofo_marginal_brier": -0.00026
      },
      {
        "id": "fam_F7_situational_rest_ref",
        "type": "affine:note",
        "xywh": [
          700,
          420,
          280,
          150
        ],
        "title": "F7_situational_rest_ref",
        "feature_count": 9,
        "solo_brier": 0.24974,
        "lofo_marginal_brier": 0.0003
      },
      {
        "id": "fam_F8_ftn_spatial_scheme",
        "type": "affine:note",
        "xywh": [
          1020,
          420,
          280,
          150
        ],
        "title": "F8_ftn_spatial_scheme",
        "feature_count": 6,
        "solo_brier": 0.25053,
        "lofo_marginal_brier": -0.00055
      }
    ],
    "edges": [
      {
        "id": "edge_fam_F1_efficiency_air_yac_to_root",
        "type": "affine:connector",
        "source": "fam_F1_efficiency_air_yac",
        "target": "gse_root_node",
        "label": "LOFO=-0.00024"
      },
      {
        "id": "edge_fam_F2_turnover_td_luck_to_root",
        "type": "affine:connector",
        "source": "fam_F2_turnover_td_luck",
        "target": "gse_root_node",
        "label": "LOFO=6e-05"
      },
      {
        "id": "edge_fam_F3_qb_qbr_cpoe_cliff_to_root",
        "type": "affine:connector",
        "source": "fam_F3_qb_qbr_cpoe_cliff",
        "target": "gse_root_node",
        "label": "LOFO=-0.00058"
      },
      {
        "id": "edge_fam_F4_trench_ol_continuity_to_root",
        "type": "affine:connector",
        "source": "fam_F4_trench_ol_continuity",
        "target": "gse_root_node",
        "label": "LOFO=-0.00038"
      },
      {
        "id": "edge_fam_F5_contract_injury_war_to_root",
        "type": "affine:connector",
        "source": "fam_F5_contract_injury_war",
        "target": "gse_root_node",
        "label": "LOFO=-0.0002"
      },
      {
        "id": "edge_fam_F6_weather_aero_physics_to_root",
        "type": "affine:connector",
        "source": "fam_F6_weather_aero_physics",
        "target": "gse_root_node",
        "label": "LOFO=-0.00026"
      },
      {
        "id": "edge_fam_F7_situational_rest_ref_to_root",
        "type": "affine:connector",
        "source": "fam_F7_situational_rest_ref",
        "target": "gse_root_node",
        "label": "LOFO=0.0003"
      },
      {
        "id": "edge_fam_F8_ftn_spatial_scheme_to_root",
        "type": "affine:connector",
        "source": "fam_F8_ftn_spatial_scheme",
        "target": "gse_root_node",
        "label": "LOFO=-0.00055"
      }
    ]
  }
}
```
