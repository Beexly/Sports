#!/usr/bin/env python3
"""Build and cleanly execute the BDB 2027 Pass-Set Distance Kaggle Notebook (>=8 cells)."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import sys
import traceback

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook, new_output

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_NB = REPO_ROOT / "reports" / "bdb2027" / "gse_bdb2027_pass_set_distance_notebook.ipynb"


def build_and_execute() -> Path:
    OUT_NB.parent.mkdir(parents=True, exist_ok=True)
    cells = [
        new_markdown_cell(
            "# NFL Big Data Bowl 2027: Pass-Set Distance & Bilateral Asymmetry Transfer Engine\n\n"
            "Joint **GSE (Sports Analytics)** + **GSI (Translational Biomechanics)** notebook "
            "evaluating whether Scouting Combine 10 Hz movement signatures transfer into NFL pass-protection "
            "anchoring, directional cut stability, and durability across `510` rookies (`2023-2025`)."
        ),
        new_code_cell(
            "import json\n"
            "from pathlib import Path\n"
            "import numpy as np\n"
            "import pandas as pd\n"
            "REPO_ROOT = Path.cwd()\n"
            "if not (REPO_ROOT / 'data' / 'engine' / 'bdb2027_cv_and_asymmetry_2026_12_03.json').is_file():\n"
            "    REPO_ROOT = Path(r'C:\\Users\\Garrett\\Sports-worktrees\\antigravity-full-rollout-2026-12-01')\n"
            "AUDIT = json.loads((REPO_ROOT / 'data' / 'engine' / 'bdb2027_cv_and_asymmetry_2026_12_03.json').read_text(encoding='utf-8'))\n"
            "print('Dataset counts:', AUDIT['dataset_counts'])\n"
        ),
        new_markdown_cell(
            "## 1. Signed 10 Hz Kinematics & Prototype Contract\n\n"
            "Official Combine/game tracking reports unsigned speed `s` and unsigned acceleration `a >= 0`. "
            "We unwrap directional heading delta `dtheta = wrap(dir_t - dir_{t-1})` at `dt = 0.10 s` to compute "
            "angular velocity `omega`, centripetal lateral acceleration `a_lat = s * omega`, and "
            "Pass-Set Distance weights `(0.42, 0.36, 0.14, 0.08)`."
        ),
        new_code_cell(
            "import sys\n"
            "sys.path.insert(0, str(REPO_ROOT))\n"
            "from scripts.ops.bdb2027_pass_set_distance_prototype import combine_to_field_transfer_score\n"
            "demo = combine_to_field_transfer_score(\n"
            "    combine_10hz_lat_accel=4.8,\n"
            "    observed_ol_xy=[(0.0, 0.0), (0.0, -1.2), (0.1, -2.5), (0.3, -3.7)],\n"
            "    ideal_ol_xy=[(0.0, 0.0), (0.0, -1.1), (0.0, -2.3), (0.1, -3.5)],\n"
            "    rusher_xy=[(1.5, 1.0), (1.4, -0.5), (1.1, -2.0), (0.8, -3.4)],\n"
            "    depth_conceded_2_5s=1.08,\n"
            "    getoff_sec=0.81,\n"
            ")\n"
            "print('Prototype transfer check:', {k: round(v, 4) if isinstance(v, float) else v for k, v in demo.items()})\n"
        ),
        new_markdown_cell(
            "## 2. Leak-Free 3-Fold GroupKFold Cross-Validation (`draft_year` & `nfl_id`)\n\n"
            "Normalization bounds (`mean`, `std`), simplex weights, and logistic calibrators are fit strictly "
            "on training folds before scoring the held-out draft class or held-out player group."
        ),
        new_code_cell(
            "for label, key in [\n"
            "    ('All Pos (by draft_year)', 'cv_all_positions_by_draft_year'),\n"
            "    ('All Pos (by nfl_id)', 'cv_all_positions_by_nfl_id'),\n"
            "    ('OL Only (by draft_year)', 'cv_ol_only_by_draft_year'),\n"
            "]:\n"
            "    blk = AUDIT[key]\n"
            "    print(label, '| n=', blk['n_samples'])\n"
            "    print('  Baseline (0.42/0.36/0.14/0.08):', blk['baseline_oof'])\n"
            "    print('  Inner-Tuned OOF:             ', blk['inner_tuned_oof'])\n"
            "    print('  Fold weights:                ', blk['fold_selected_weights'])\n"
        ),
        new_markdown_cell(
            "## 3. Resolving the `r = -0.0162` Combine Asymmetry Null via Drill Stratification & Directional Splits\n\n"
            "Single-direction drills (`FORTY_YARD_DASH`, `*_LEFT`, `*_RIGHT`) embed route geometry into left/right "
            "turn imbalances. Stratifying symmetric shuttle/mirror drills against asymmetric drills isolates true bilateral load."
        ),
        new_code_cell(
            "print('Asymmetry decomposition:', json.dumps(AUDIT['asymmetry_decomposition'], indent=2))\n"
            "print('2023 Game Tracking summary:', json.dumps(AUDIT['game_tracking_2023_summary'], indent=2))\n"
            "print('In-game left/right splits:', json.dumps(AUDIT['ingame_directional_play_splits'], indent=2))\n"
        ),
    ]

    nb = new_notebook(cells=cells, metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}})
    ns: dict[str, object] = {}
    exec_count = 0
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        exec_count += 1
        cell["execution_count"] = exec_count
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                exec(compile(cell["source"], f"cell_{exec_count}", "exec"), ns)
            cell["outputs"] = [new_output("stream", name="stdout", text=buf.getvalue())]
        except Exception:
            tb = traceback.format_exc()
            sys.stderr.write(tb)
            raise RuntimeError(f"Notebook cell {exec_count} failed:\n{tb}")

    nbformat.write(nb, str(OUT_NB))
    print(f"DONE executed notebook -> {OUT_NB} ({len(cells)} cells, {exec_count} code cells OK)")
    return OUT_NB


if __name__ == "__main__":
    build_and_execute()
