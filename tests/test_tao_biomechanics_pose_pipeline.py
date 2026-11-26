"""Unit and repo-truth tests for intelligence/biomechanics/tao_pose_pipeline.py."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.biomechanics.tao_pose_pipeline import (
    bpnet18_to_coco17,
    build_tao_container_plan,
    check_tao_environment,
    coco17_to_bpnet18,
    evaluate_gsi_pose_benchmark_gate,
    validate_camera_intrinsics_for_tao,
    validate_coco_keypoint_dataset,
    validate_kitti_label_lines,
    validate_stgcn_sequence_shape,
    verify_roster_and_ledger_truth,
)


def _sample_coco17_kps() -> list[float]:
    # 17 joints: left_shoulder (idx 5) = (100, 200, 2), right_shoulder (idx 6) = (140, 220, 2)
    pts: list[float] = []
    for i in range(17):
        if i == 5:
            pts.extend([100.0, 200.0, 2])
        elif i == 6:
            pts.extend([140.0, 220.0, 2])
        else:
            pts.extend([80.0 + i * 5.0, 150.0 + i * 3.0, 2])
    return pts


def test_credentials_hygiene_never_leaks_key_value() -> None:
    sentinel = "SYNTH_NON_SECRET_SENTINEL_12345"
    env_report = check_tao_environment(env={"NGC_API_KEY": sentinel}, probe_host=False)
    plan = build_tao_container_plan(precision="fp16")
    serialized = json.dumps({"env": env_report, "plan": plan})

    assert env_report["ngc_key_present"] is True
    assert sentinel not in serialized
    assert "$NGC_API_KEY" in plan["commands"]["ngc_docker_login_bash"]
    assert plan["container_experiments_root"] == "/workspace/tao-experiments"


def test_coco17_bpnet18_bidirectional_conversion_and_neck_midpoint() -> None:
    coco17 = _sample_coco17_kps()
    bp18 = coco17_to_bpnet18(coco17)
    assert len(bp18) == 54
    # neck is index 1 in BPNet-18 -> midpoint of (100,200) and (140,220) = (120, 210)
    assert bp18[3:6] == [120.0, 210.0, 2.0]
    roundtrip = bpnet18_to_coco17(bp18)
    assert roundtrip == [float(x) for x in coco17]


def test_coco_and_kitti_and_stgcn_validators_fail_closed() -> None:
    valid_coco = {
        "images": [{"id": 1, "width": 1920, "height": 1080}],
        "annotations": [{"image_id": 1, "keypoints": _sample_coco17_kps()}],
    }
    assert validate_coco_keypoint_dataset(valid_coco, expected_keypoints=17)["ok"] is True

    oob_coco = {
        "images": [{"id": 1, "width": 1920, "height": 1080}],
        "annotations": [{"image_id": 1, "keypoints": [2500.0, 100.0, 2] + _sample_coco17_kps()[3:]}],
    }
    res_oob = validate_coco_keypoint_dataset(oob_coco, expected_keypoints=17)
    assert res_oob["ok"] is False
    assert any("out of image bounds" in e for e in res_oob["errors"])

    valid_kitti = [
        "FootballPlayer 0.0 0 0.0 500.0 200.0 580.0 390.0 1.82 0.70 0.65 1.2 0.5 18.0 0.1"
    ]
    assert validate_kitti_label_lines(valid_kitti)["ok"] is True
    assert validate_kitti_label_lines(["BadClass 0.0 0 0.0 10 10 5 5 1 1 1 0 0 10 0"])["ok"] is False

    assert validate_stgcn_sequence_shape((4, 3, 300, 18, 22), expected_joints=18)["ok"] is True
    assert validate_stgcn_sequence_shape((4, 3, 300, 17, 22), expected_joints=18)["ok"] is False


def test_camera_intrinsics_pinhole_jacobian_gate() -> None:
    k = [[1200.0, 0.0, 960.0], [0.0, 1200.0, 540.0], [0.0, 0.0, 1.0]]
    rot = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    trans = [0.0, 0.0, 25.0]
    ok = validate_camera_intrinsics_for_tao(
        k_matrix=k,
        rotation=rot,
        translation=trans,
        sample_world_points=[[0.0, 0.0, 0.0], [3.0, -2.0, 5.0]],
        image_width=1920,
        image_height=1080,
        occlusion_ratio=0.10,
    )
    assert ok["ok"] is True
    assert ok["accepted_points"] == 2

    occluded = validate_camera_intrinsics_for_tao(
        k_matrix=k,
        rotation=rot,
        translation=trans,
        sample_world_points=[[0.0, 0.0, 0.0]],
        image_width=1920,
        image_height=1080,
        occlusion_ratio=0.60,
    )
    assert occluded["ok"] is False
    assert any("occluded" in e for e in occluded["errors"])

    behind = validate_camera_intrinsics_for_tao(
        k_matrix=k,
        rotation=rot,
        translation=[0.0, 0.0, -10.0],
        sample_world_points=[[0.0, 0.0, 0.0]],
        image_width=1920,
        image_height=1080,
        occlusion_ratio=0.0,
    )
    assert behind["ok"] is False
    assert any("behind-camera" in e for e in behind["errors"])


def test_honest_benchmark_gate_and_live_repo_roster_ledger_truth() -> None:
    truth = verify_roster_and_ledger_truth()
    assert truth["ok"] is True
    assert truth["roster_truth"]["row_count"] >= 4000
    assert truth["ledger_truth"]["clv_backed_settled"] == 53
    assert truth["ledger_truth"]["gate_target"] == 200
    assert truth["ledger_truth"]["win_rate_publish_allowed"] is False

    mock_gate = evaluate_gsi_pose_benchmark_gate(
        {"is_mock": True, "held_out_samples": 500, "oks_map": 0.85, "pck_05": 0.90, "trt_p95_ms": 12.0, "log_sha256": "abc1234567890def"},
        truth["roster_truth"],
        truth["ledger_truth"],
    )
    assert mock_gate["publish_allowed"] is False
    assert mock_gate["forced_weight"] == 0.0
    assert "mock_eval_log_forbidden" in mock_gate["blocking_reasons"]

    real_gate = evaluate_gsi_pose_benchmark_gate(
        {
            "is_mock": False,
            "held_out_samples": 240,
            "oks_map": 0.742,
            "pck_05": 0.831,
            "trt_p95_ms": 18.4,
            "precision": "fp16",
            "log_sha256": "deadbeef1234567890",
        },
        truth["roster_truth"],
        truth["ledger_truth"],
    )
    assert real_gate["publish_allowed"] is True
    assert real_gate["measured"]["oks_map"] == pytest.approx(0.742)
