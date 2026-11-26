"""NVIDIA TAO Toolkit pose estimation & GSI biomechanics pipeline helpers.

Implements the operational contract for `tao-setup`:
1. Credentials hygiene: inspect `NGC_API_KEY` presence from env only without
   printing, persisting, or returning secret values.
2. Data & kit validation: validate COCO-17 / BPNet-18 keypoints, KITTI rows,
   ST-GCN (N, C, T, V, M) tensors, and 3D pinhole camera intrinsics/extrinsics
   via `intelligence.vision.pinhole_jacobian.insitu_measure_gate`.
3. External container provisioning: generate `/workspace/tao-experiments/*`
   mounted commands for TAO BodyPoseNet (train/prune/QAT/export),
   PoseClassificationNet, `trtexec` FP16/INT8 engines, and Spot GCP L4 GPUs.
4. Honest benchmark attribution: gate promotion strictly on held-out eval
   logs plus verified `data/nflverse/rosters_2026.csv` and
   `apps/web/lib/ledger/verified-ledger.json` truth.
"""

from __future__ import annotations

import csv
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.vision.pinhole_jacobian import insitu_measure_gate, project_pinhole

DEFAULT_TAO_PYT_IMAGE = "nvcr.io/nvidia/tao/tao-toolkit:5.5.0-pyt"
DEFAULT_TAO_DEPLOY_IMAGE = "nvcr.io/nvidia/tao/tao-toolkit:5.5.0-deploy"
CONTAINER_EXPERIMENTS_ROOT = "/workspace/tao-experiments"

COCO_17_KEYPOINTS: tuple[str, ...] = (
    "nose",
    "left_eye",
    "right_eye",
    "left_ear",
    "right_ear",
    "left_shoulder",
    "right_shoulder",
    "left_elbow",
    "right_elbow",
    "left_wrist",
    "right_wrist",
    "left_hip",
    "right_hip",
    "left_knee",
    "right_knee",
    "left_ankle",
    "right_ankle",
)

BPNET_18_KEYPOINTS: tuple[str, ...] = (
    "nose",
    "neck",
    "right_shoulder",
    "right_elbow",
    "right_wrist",
    "left_shoulder",
    "left_elbow",
    "left_wrist",
    "right_hip",
    "right_knee",
    "right_ankle",
    "left_hip",
    "left_knee",
    "left_ankle",
    "right_eye",
    "left_eye",
    "right_ear",
    "left_ear",
)

_COCO_INDEX_BY_NAME: dict[str, int] = {name: i for i, name in enumerate(COCO_17_KEYPOINTS)}
_BPNET_INDEX_BY_NAME: dict[str, int] = {name: i for i, name in enumerate(BPNET_18_KEYPOINTS)}
_KITTI_ALLOWED_CLASSES = frozenset(
    {"Person", "Player", "Pedestrian", "Person_sitting", "FootballPlayer", "Ball", "DontCare"}
)


def _run_probe(cmd: Sequence[str], timeout_sec: float = 4.0) -> tuple[bool, str]:
    try:
        proc = subprocess.run(
            list(cmd),
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
        out = (proc.stdout or proc.stderr or "").strip()
        return (proc.returncode == 0, out)
    except Exception as exc:
        return (False, f"{type(exc).__name__}: {exc}")


def check_tao_environment(
    env: Mapping[str, str] | None = None,
    experiments_dir: str | Path | None = None,
    probe_host: bool = True,
) -> dict[str, Any]:
    """Audit env/GPU/Docker readiness without ever returning raw NGC_API_KEY."""
    env_map = env if env is not None else os.environ
    raw_key = str(env_map.get("NGC_API_KEY", "")).strip()
    ngc_key_present = bool(raw_key)
    ngc_cli_key_present = bool(str(env_map.get("NGC_CLI_API_KEY", "")).strip())

    nvidia_smi_path = shutil.which("nvidia-smi")
    docker_path = shutil.which("docker")
    gpu_detected = False
    gpu_summary: list[str] = []
    docker_daemon_ready = False
    docker_server_version: str | None = None

    if probe_host:
        if nvidia_smi_path:
            ok_gpu, gpu_out = _run_probe(
                [nvidia_smi_path, "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"]
            )
            if ok_gpu and gpu_out:
                gpu_detected = True
                gpu_summary = [line.strip() for line in gpu_out.splitlines() if line.strip()]
        if docker_path:
            ok_doc, doc_out = _run_probe([docker_path, "info", "--format", "{{.ServerVersion}}"])
            if ok_doc and doc_out:
                docker_daemon_ready = True
                docker_server_version = doc_out.splitlines()[0].strip()

    missing: list[str] = []
    if not gpu_detected:
        missing.append("missing_nvidia_gpu")
    if not docker_daemon_ready:
        missing.append("docker_daemon_stopped" if docker_path else "missing_docker_cli")
    if not ngc_key_present:
        missing.append("missing_ngc_api_key")

    host_experiments_dir = str(
        Path(experiments_dir).resolve()
        if experiments_dir is not None
        else (REPO_ROOT / "data" / "tao-experiments").resolve()
    )

    return {
        "ngc_key_present": ngc_key_present,
        "ngc_cli_key_present": ngc_cli_key_present,
        "ngc_key_format_note": (
            "nvapi-prefixed personal key detected; confirm NGC Catalog pull permission at org.ngc.nvidia.com/setup/api-keys"
            if raw_key.startswith("nvapi-")
            else ("present" if ngc_key_present else "unset")
        ),
        "nvidia_smi_installed": bool(nvidia_smi_path),
        "gpu_detected": gpu_detected,
        "gpus": gpu_summary,
        "docker_installed": bool(docker_path),
        "docker_daemon_ready": docker_daemon_ready,
        "docker_server_version": docker_server_version,
        "container_mount": {
            "host_path": host_experiments_dir,
            "container_path": CONTAINER_EXPERIMENTS_ROOT,
        },
        "execution_mode": "local_gpu_ready" if not missing else "remote_gpu_required",
        "missing_prerequisites": missing,
    }


def coco17_to_bpnet18(keypoints_17: Sequence[float]) -> list[float]:
    """Convert flat 51-element COCO-17 [x, y, v, ...] into 54-element BPNet-18."""
    if len(keypoints_17) != 17 * 3:
        raise ValueError(f"Expected 51 COCO-17 values (17*3), got {len(keypoints_17)}")

    triplets: list[tuple[float, float, float]] = []
    for idx in range(0, 51, 3):
        x, y, v = float(keypoints_17[idx]), float(keypoints_17[idx + 1]), float(keypoints_17[idx + 2])
        triplets.append((x, y, v))

    ls_x, ls_y, ls_v = triplets[_COCO_INDEX_BY_NAME["left_shoulder"]]
    rs_x, rs_y, rs_v = triplets[_COCO_INDEX_BY_NAME["right_shoulder"]]
    if ls_v > 0 and rs_v > 0:
        neck = ((ls_x + rs_x) / 2.0, (ls_y + rs_y) / 2.0, min(ls_v, rs_v))
    else:
        neck = (0.0, 0.0, 0.0)

    out: list[float] = []
    for name in BPNET_18_KEYPOINTS:
        if name == "neck":
            out.extend(neck)
        else:
            out.extend(triplets[_COCO_INDEX_BY_NAME[name]])
    return out


def bpnet18_to_coco17(keypoints_18: Sequence[float]) -> list[float]:
    """Convert flat 54-element BPNet-18 [x, y, v, ...] back into 51-element COCO-17."""
    if len(keypoints_18) != 18 * 3:
        raise ValueError(f"Expected 54 BPNet-18 values (18*3), got {len(keypoints_18)}")

    out: list[float] = []
    for name in COCO_17_KEYPOINTS:
        b_idx = _BPNET_INDEX_BY_NAME[name] * 3
        out.extend(
            [
                float(keypoints_18[b_idx]),
                float(keypoints_18[b_idx + 1]),
                float(keypoints_18[b_idx + 2]),
            ]
        )
    return out


def validate_coco_keypoint_dataset(
    payload: Mapping[str, Any],
    expected_keypoints: int = 17,
) -> dict[str, Any]:
    """Fail-closed COCO keypoint schema and coordinate validator."""
    errors: list[str] = []
    images = payload.get("images")
    annotations = payload.get("annotations")

    if not isinstance(images, list) or not images:
        errors.append("images must be a non-empty list")
        images = []
    if not isinstance(annotations, list) or not annotations:
        errors.append("annotations must be a non-empty list")
        annotations = []

    image_dims: dict[Any, tuple[float, float]] = {}
    for idx, img in enumerate(images):
        if not isinstance(img, Mapping) or "id" not in img:
            errors.append(f"images[{idx}] missing id")
            continue
        w, h = img.get("width"), img.get("height")
        if not isinstance(w, (int, float)) or not isinstance(h, (int, float)) or w <= 0 or h <= 0:
            errors.append(f"images[{idx}] invalid dimensions ({w}, {h})")
            continue
        image_dims[img["id"]] = (float(w), float(h))

    expected_len = expected_keypoints * 3
    visible_joints = 0
    for idx, ann in enumerate(annotations):
        if not isinstance(ann, Mapping):
            errors.append(f"annotations[{idx}] must be an object")
            continue
        img_id = ann.get("image_id")
        if img_id not in image_dims:
            errors.append(f"annotations[{idx}] references unknown image_id={img_id}")
            continue
        w, h = image_dims[img_id]
        kps = ann.get("keypoints")
        if not isinstance(kps, list) or len(kps) != expected_len:
            errors.append(f"annotations[{idx}] keypoints len={len(kps) if isinstance(kps, list) else type(kps).__name__}, expected {expected_len}")
            continue
        for j in range(0, expected_len, 3):
            x, y, v = kps[j], kps[j + 1], kps[j + 2]
            if not all(isinstance(val, (int, float)) and math.isfinite(float(val)) for val in (x, y, v)):
                errors.append(f"annotations[{idx}] keypoint[{j // 3}] contains non-finite value")
                break
            if int(v) not in (0, 1, 2) or float(v) != float(int(v)):
                errors.append(f"annotations[{idx}] keypoint[{j // 3}] visibility={v} not in {{0,1,2}}")
                break
            if int(v) > 0:
                visible_joints += 1
                if not (0.0 <= float(x) <= w and 0.0 <= float(y) <= h):
                    errors.append(f"annotations[{idx}] keypoint[{j // 3}] ({x}, {y}) out of image bounds ({w}, {h})")
                    break

    return {
        "ok": len(errors) == 0 and visible_joints > 0,
        "expected_keypoints": expected_keypoints,
        "image_count": len(image_dims),
        "annotation_count": len(annotations),
        "visible_joints": visible_joints,
        "errors": errors,
    }


def validate_kitti_label_lines(lines: Sequence[str]) -> dict[str, Any]:
    """Fail-closed validator for 15-field KITTI detection/pose metadata lines."""
    errors: list[str] = []
    valid_rows = 0
    for idx, raw in enumerate(lines):
        stripped = raw.strip()
        if not stripped:
            continue
        parts = stripped.split()
        if len(parts) != 15:
            errors.append(f"line[{idx}] expected 15 fields, got {len(parts)}")
            continue
        cls_name = parts[0]
        if cls_name not in _KITTI_ALLOWED_CLASSES:
            errors.append(f"line[{idx}] unsupported class '{cls_name}'")
            continue
        try:
            vals = [float(x) for x in parts[1:]]
        except ValueError as exc:
            errors.append(f"line[{idx}] non-numeric field: {exc}")
            continue
        truncated, occluded, _alpha, x1, y1, x2, y2, h, w, l = vals[:10]
        if not (0.0 <= truncated <= 1.0):
            errors.append(f"line[{idx}] truncated={truncated} outside [0, 1]")
            continue
        if int(occluded) not in (0, 1, 2, 3) or occluded != float(int(occluded)):
            errors.append(f"line[{idx}] occluded={occluded} not in {{0,1,2,3}}")
            continue
        if x2 <= x1 or y2 <= y1:
            errors.append(f"line[{idx}] invalid bbox ({x1}, {y1}, {x2}, {y2})")
            continue
        if h <= 0.0 or w <= 0.0 or l <= 0.0:
            errors.append(f"line[{idx}] non-positive 3D dims ({h}, {w}, {l})")
            continue
        valid_rows += 1

    return {
        "ok": len(errors) == 0 and valid_rows > 0,
        "valid_rows": valid_rows,
        "errors": errors,
    }


def validate_stgcn_sequence_shape(shape: Sequence[int], expected_joints: int = 18) -> dict[str, Any]:
    """Validate PoseClassificationNet ST-GCN tensor layout (N, C, T, V, M)."""
    errors: list[str] = []
    if len(shape) != 5:
        errors.append(f"expected 5D shape (N, C, T, V, M), got {len(shape)}D {tuple(shape)}")
    else:
        n, c, t, v, m = (int(x) for x in shape)
        if n < 1:
            errors.append(f"batch size N={n} must be >= 1")
        if c not in (2, 3):
            errors.append(f"channel count C={c} must be 2 or 3 (xy or xy+conf/xyz)")
        if t < 1:
            errors.append(f"temporal frames T={t} must be >= 1")
        if v != expected_joints:
            errors.append(f"joint count V={v} != expected_joints={expected_joints}")
        if m < 1:
            errors.append(f"person count M={m} must be >= 1")

    return {
        "ok": len(errors) == 0,
        "shape": tuple(int(x) for x in shape),
        "expected_joints": expected_joints,
        "errors": errors,
    }


def validate_camera_intrinsics_for_tao(
    k_matrix: Sequence[Sequence[float]],
    rotation: Sequence[Sequence[float]],
    translation: Sequence[float],
    sample_world_points: Sequence[Sequence[float]],
    image_width: int,
    image_height: int,
    occlusion_ratio: float = 0.0,
) -> dict[str, Any]:
    """Validate pinhole camera intrinsics K, extrinsics [R|t], and Jacobian gate."""
    errors: list[str] = []
    if image_width <= 0 or image_height <= 0:
        errors.append(f"invalid image dimensions ({image_width}, {image_height})")
    if len(k_matrix) != 3 or any(len(row) != 3 for row in k_matrix):
        errors.append("k_matrix must be 3x3")
    if len(rotation) != 3 or any(len(row) != 3 for row in rotation):
        errors.append("rotation must be 3x3")
    if len(translation) != 3:
        errors.append("translation must have length 3")
    if not sample_world_points:
        errors.append("sample_world_points must be non-empty")

    if errors:
        return {"ok": False, "accepted_points": 0, "max_condition": None, "errors": errors}

    fx, skew, cx = (float(x) for x in k_matrix[0])
    zero20, fy, cy = (float(x) for x in k_matrix[1])
    k2 = [float(x) for x in k_matrix[2]]

    if fx <= 0.0 or fy <= 0.0:
        errors.append(f"focal lengths must be positive (fx={fx}, fy={fy})")
    if abs(zero20) > 1e-6 or abs(k2[0]) > 1e-6 or abs(k2[1]) > 1e-6 or abs(k2[2] - 1.0) > 1e-6:
        errors.append("k_matrix lower triangle/bottom row invalid")
    if not (0.0 < cx < float(image_width) and 0.0 < cy < float(image_height)):
        errors.append(f"principal point ({cx}, {cy}) outside (0, {image_width}) x (0, {image_height})")
    if abs(skew) > 1e-2 * max(fx, fy):
        errors.append(f"excessive pixel skew={skew}")

    # Verify R^T R == I and det(R) == +1
    r = [[float(v) for v in row] for row in rotation]
    max_ortho_err = 0.0
    for i in range(3):
        for j in range(3):
            dot = sum(r[k][i] * r[k][j] for k in range(3))
            target = 1.0 if i == j else 0.0
            max_ortho_err = max(max_ortho_err, abs(dot - target))
    det_r = (
        r[0][0] * (r[1][1] * r[2][2] - r[1][2] * r[2][1])
        - r[0][1] * (r[1][0] * r[2][2] - r[1][2] * r[2][0])
        + r[0][2] * (r[1][0] * r[2][1] - r[1][1] * r[2][0])
    )
    if max_ortho_err > 1e-4 or abs(det_r - 1.0) > 1e-4:
        errors.append(f"rotation not SO(3) (ortho_err={max_ortho_err:.6g}, det={det_r:.6g})")

    accepted = 0
    max_cond = 0.0
    for idx, pt in enumerate(sample_world_points):
        if len(pt) != 3:
            errors.append(f"sample_world_points[{idx}] must have 3 coordinates")
            continue
        gate = insitu_measure_gate(pt, k_matrix, rotation, translation, occlusion_ratio)
        if not gate.get("accept"):
            errors.append(f"sample_world_points[{idx}] rejected by insitu_measure_gate: {gate.get('reason')}")
            continue
        u, v, z = project_pinhole(pt, k_matrix, rotation, translation)
        if not (math.isfinite(u) and math.isfinite(v) and z > 0.0):
            errors.append(f"sample_world_points[{idx}] invalid projection ({u}, {v}, {z})")
            continue
        if not (0.0 <= u <= float(image_width) and 0.0 <= v <= float(image_height)):
            errors.append(f"sample_world_points[{idx}] projected outside frame ({u:.1f}, {v:.1f})")
            continue
        accepted += 1
        max_cond = max(max_cond, float(gate["condition"]))

    return {
        "ok": len(errors) == 0 and accepted == len(sample_world_points),
        "accepted_points": accepted,
        "total_points": len(sample_world_points),
        "max_condition": round(max_cond, 4) if accepted else None,
        "max_ortho_error": round(max_ortho_err, 8),
        "errors": errors,
    }


def build_tao_container_plan(
    experiments_dir: str | Path | None = None,
    precision: str = "fp16",
    pyt_image: str = DEFAULT_TAO_PYT_IMAGE,
    deploy_image: str = DEFAULT_TAO_DEPLOY_IMAGE,
) -> dict[str, Any]:
    """Build credential-safe TAO Toolkit Docker + trtexec + Spot GCP L4 commands."""
    precision_norm = precision.strip().lower()
    if precision_norm not in {"fp16", "int8"}:
        raise ValueError(f"Unsupported TensorRT precision '{precision}'; expected 'fp16' or 'int8'")

    host_dir = str(
        Path(experiments_dir).resolve()
        if experiments_dir is not None
        else (REPO_ROOT / "data" / "tao-experiments").resolve()
    )
    mount_arg = f'"{host_dir}:{CONTAINER_EXPERIMENTS_ROOT}"'

    bpnet_spec = f"{CONTAINER_EXPERIMENTS_ROOT}/specs/tao_bodyposenet_qat_spec.yaml"
    pose_cls_spec = f"{CONTAINER_EXPERIMENTS_ROOT}/specs/tao_pose_classification_stgcn_spec.yaml"
    trtexec_flag = "--fp16" if precision_norm == "fp16" else "--int8 --calib=/workspace/tao-experiments/bodyposenet/export/cal.bin"

    return {
        "container_experiments_root": CONTAINER_EXPERIMENTS_ROOT,
        "host_experiments_dir": host_dir,
        "images": {"train_pyt": pyt_image, "deploy_trt": deploy_image},
        "precision": precision_norm,
        "commands": {
            "ngc_docker_login_bash": 'printf "%s" "$NGC_API_KEY" | docker login nvcr.io -u "$oauthtoken" --password-stdin',
            "ngc_docker_login_powershell": '$env:NGC_API_KEY | docker login nvcr.io -u \'$oauthtoken\' --password-stdin',
            "spot_gcp_l4_create": (
                "gcloud compute instances create gse-tao-l4 "
                "--project=galaxysportsedge --zone=us-central1-a "
                "--machine-type=g2-standard-4 --accelerator=type=nvidia-l4,count=1 "
                "--provisioning-model=SPOT --instance-termination-action=STOP "
                "--maintenance-policy=TERMINATE --boot-disk-size=150GB "
                "--image-family=ubuntu-accelerator-2204-amd64-with-nvidia-550 --image-project=ubuntu-os-accelerator-images"
            ),
            "bpnet_train": (
                f"docker run --rm --gpus all -e NGC_API_KEY -v {mount_arg} {pyt_image} "
                f"bpnet train -e {bpnet_spec} -r {CONTAINER_EXPERIMENTS_ROOT}/bodyposenet/train -k \"$NGC_API_KEY\""
            ),
            "bpnet_prune_and_qat": (
                f"docker run --rm --gpus all -e NGC_API_KEY -v {mount_arg} {pyt_image} "
                f"bpnet prune -m {CONTAINER_EXPERIMENTS_ROOT}/bodyposenet/train/weights/model.tlt "
                f"-o {CONTAINER_EXPERIMENTS_ROOT}/bodyposenet/pruned/model_pruned.tlt -eq 0.1 -k \"$NGC_API_KEY\""
            ),
            "bpnet_export_onnx": (
                f"docker run --rm --gpus all -e NGC_API_KEY -v {mount_arg} {pyt_image} "
                f"bpnet export -m {CONTAINER_EXPERIMENTS_ROOT}/bodyposenet/qat/weights/model_qat.tlt "
                f"-o {CONTAINER_EXPERIMENTS_ROOT}/bodyposenet/export/bpnet_qat.onnx --data_type {precision_norm} -k \"$NGC_API_KEY\""
            ),
            "pose_cls_train": (
                f"docker run --rm --gpus all -e NGC_API_KEY -v {mount_arg} {pyt_image} "
                f"pose_classification train -e {pose_cls_spec} -r {CONTAINER_EXPERIMENTS_ROOT}/pose_classification/train"
            ),
            "tensorrt_build_engine": (
                f"docker run --rm --gpus all -v {mount_arg} {deploy_image} "
                f"trtexec --onnx={CONTAINER_EXPERIMENTS_ROOT}/bodyposenet/export/bpnet_qat.onnx "
                "--minShapes=input_1:0:1x288x384x3 --optShapes=input_1:0:4x288x384x3 --maxShapes=input_1:0:16x288x384x3 "
                f"{trtexec_flag} --saveEngine={CONTAINER_EXPERIMENTS_ROOT}/bodyposenet/export/bpnet_{precision_norm}.engine"
            ),
        },
    }


def verify_roster_and_ledger_truth(
    roster_csv_path: str | Path | None = None,
    verified_ledger_json_path: str | Path | None = None,
    required_players: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Read local nflverse rosters_2026.csv and verified-ledger.json before GSI overlay."""
    r_path = Path(roster_csv_path) if roster_csv_path is not None else (REPO_ROOT / "data" / "nflverse" / "rosters_2026.csv")
    l_path = (
        Path(verified_ledger_json_path)
        if verified_ledger_json_path is not None
        else (REPO_ROOT / "apps" / "web" / "lib" / "ledger" / "verified-ledger.json")
    )

    roster_errors: list[str] = []
    ledger_errors: list[str] = []

    roster_names: set[str] = set()
    roster_rows = 0
    roster_weeks: set[int] = set()
    if not r_path.exists():
        roster_errors.append(f"missing roster file: {r_path}")
    else:
        with r_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            required_cols = {"season", "week", "full_name", "team", "position", "status"}
            missing_cols = required_cols - set(reader.fieldnames or [])
            if missing_cols:
                roster_errors.append(f"missing roster columns: {sorted(missing_cols)}")
            for row in reader:
                roster_rows += 1
                name = (row.get("full_name") or "").strip()
                if name:
                    roster_names.add(name.lower())
                wk = (row.get("week") or "").strip()
                if wk.isdigit():
                    roster_weeks.add(int(wk))
        if roster_rows == 0:
            roster_errors.append("rosters_2026.csv contains zero rows")

    missing_players: list[str] = []
    for player in required_players or ():
        if player.strip().lower() not in roster_names:
            missing_players.append(player)
    if missing_players:
        roster_errors.append(f"required players absent from rosters_2026.csv: {missing_players}")

    ledger_summary: dict[str, Any] = {}
    if not l_path.exists():
        ledger_errors.append(f"missing verified ledger json: {l_path}")
    else:
        data = json.loads(l_path.read_text(encoding="utf-8"))
        official = data.get("official") or {}
        wlp = official.get("wlp") or {}
        units = official.get("units") or {}
        gate = official.get("gate") or {}
        if not all(k in wlp for k in ("wins", "losses", "pushes", "settled")):
            ledger_errors.append("verified-ledger.json official.wlp incomplete")
        if "total" not in units:
            ledger_errors.append("verified-ledger.json official.units.total missing")
        if "clvBackedSettled" not in gate or "target" not in gate:
            ledger_errors.append("verified-ledger.json official.gate incomplete")
        unlocked = bool(gate.get("unlocked"))
        ledger_summary = {
            "generated_at": data.get("generatedAt"),
            "wlp": f"{wlp.get('wins', 0)}-{wlp.get('losses', 0)}-{wlp.get('pushes', 0)}",
            "settled": wlp.get("settled"),
            "units_total": units.get("total"),
            "clv_backed_settled": gate.get("clvBackedSettled"),
            "gate_target": gate.get("target"),
            "win_rate_publish_allowed": unlocked,
        }

    roster_ok = len(roster_errors) == 0
    ledger_ok = len(ledger_errors) == 0
    return {
        "ok": roster_ok and ledger_ok,
        "roster_truth": {
            "ok": roster_ok,
            "path": str(r_path),
            "row_count": roster_rows,
            "unique_players": len(roster_names),
            "weeks": sorted(roster_weeks),
            "errors": roster_errors,
        },
        "ledger_truth": {
            "ok": ledger_ok,
            "path": str(l_path),
            **ledger_summary,
            "errors": ledger_errors,
        },
    }


def evaluate_gsi_pose_benchmark_gate(
    eval_log: Mapping[str, Any],
    roster_truth: Mapping[str, Any],
    ledger_truth: Mapping[str, Any],
    min_held_out_samples: int = 50,
    max_p95_latency_ms: float = 33.3,
    min_oks_map: float = 0.65,
) -> dict[str, Any]:
    """Fail-closed honest benchmark attribution gate (no hardcoded targets)."""
    reasons: list[str] = []
    if bool(eval_log.get("is_mock", True)):
        reasons.append("mock_eval_log_forbidden")

    held_out_samples = int(eval_log.get("held_out_samples") or 0)
    if held_out_samples < min_held_out_samples:
        reasons.append(f"insufficient_held_out_samples:{held_out_samples}<{min_held_out_samples}")

    oks_map = eval_log.get("oks_map")
    pck_05 = eval_log.get("pck_05")
    trt_p95_ms = eval_log.get("trt_p95_ms")
    log_sha256 = str(eval_log.get("log_sha256") or "").strip()

    if not isinstance(oks_map, (int, float)) or not math.isfinite(float(oks_map)):
        reasons.append("missing_measured_oks_map")
    elif float(oks_map) < min_oks_map:
        reasons.append(f"oks_map_below_floor:{float(oks_map):.4f}<{min_oks_map}")

    if not isinstance(pck_05, (int, float)) or not math.isfinite(float(pck_05)):
        reasons.append("missing_measured_pck_05")

    if not isinstance(trt_p95_ms, (int, float)) or not math.isfinite(float(trt_p95_ms)):
        reasons.append("missing_measured_trt_p95_ms")
    elif float(trt_p95_ms) > max_p95_latency_ms:
        reasons.append(f"trt_p95_ms_exceeds_budget:{float(trt_p95_ms):.2f}>{max_p95_latency_ms}")

    if len(log_sha256) < 16:
        reasons.append("missing_eval_log_sha256")
    if not bool(roster_truth.get("ok")):
        reasons.append("roster_truth_failed")
    if not bool(ledger_truth.get("ok")):
        reasons.append("ledger_truth_failed")

    publish_allowed = len(reasons) == 0
    return {
        "publish_allowed": publish_allowed,
        "forced_weight": 0.0 if not publish_allowed else None,
        "measured": {
            "held_out_samples": held_out_samples,
            "oks_map": oks_map,
            "pck_05": pck_05,
            "trt_p95_ms": trt_p95_ms,
            "precision": eval_log.get("precision"),
            "log_sha256": log_sha256,
        },
        "blocking_reasons": reasons,
    }
