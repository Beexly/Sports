"""
Dynamic Bridge for Stranded Hyphenated & Orthogonal Signal Modules (`trust-signals`,
`qb-behavior`, `ratings`, `newregime`, `coaching/causal_*`).

Zero deletion: cleanly loads hyphenated package trees (`intelligence/trust-signals`,
`intelligence/qb-behavior/src`) via package-registered `importlib.util` specs and imports
standard packages (`ratings`, `newregime`, `coaching/causal_*`) with fail-isolated telemetry
so every rescued intelligence module is reachable, audited, and executable from the canonical
unified spine.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import importlib
import importlib.util
import pathlib
import sys
import types
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _ensure_synthetic_package(pkg_name: str, pkg_dir: pathlib.Path) -> types.ModuleType:
    """Register a directory as a Python package in sys.modules so relative imports work."""
    existing = sys.modules.get(pkg_name)
    if existing is not None:
        return existing
    init_p = pkg_dir / "__init__.py"
    if init_p.is_file():
        spec = importlib.util.spec_from_file_location(
            pkg_name, str(init_p), submodule_search_locations=[str(pkg_dir)]
        )
        mod = importlib.util.module_from_spec(spec)
        mod.__path__ = [str(pkg_dir)]
        sys.modules[pkg_name] = mod
        if spec and spec.loader:
            spec.loader.exec_module(mod)
        return mod
    mod = types.ModuleType(pkg_name)
    mod.__path__ = [str(pkg_dir)]
    sys.modules[pkg_name] = mod
    return mod


def _load_submodule_from_dir(pkg_name: str, pkg_dir: pathlib.Path, mod_stem: str) -> Tuple[Optional[Any], Optional[str]]:
    full_name = f"{pkg_name}.{mod_stem}"
    if full_name in sys.modules:
        return sys.modules[full_name], None
    file_p = pkg_dir / f"{mod_stem}.py"
    if not file_p.is_file():
        return None, f"MISSING:{file_p}"
    try:
        _ensure_synthetic_package(pkg_name, pkg_dir)
        spec = importlib.util.spec_from_file_location(full_name, str(file_p))
        if spec is None or spec.loader is None:
            return None, f"NO_SPEC:{file_p}"
        mod = importlib.util.module_from_spec(spec)
        sys.modules[full_name] = mod
        spec.loader.exec_module(mod)
        return mod, None
    except Exception as exc:
        return None, f"{type(exc).__name__}:{exc}"


def discover_and_verify_rescued_modules(repo_root: pathlib.Path = REPO_ROOT) -> Dict[str, Any]:
    """Discover and import-verify all stranded subdirectories and causal coaching modules."""
    loaded: List[str] = []
    errors: List[Dict[str, str]] = []

    # 1. Hyphenated `intelligence/trust-signals/`
    ts_dir = repo_root / "intelligence" / "trust-signals"
    if ts_dir.is_dir():
        for stem in ("models", "decay", "entities", "checklist", "classify", "scoring", "honest_provider"):
            if (ts_dir / f"{stem}.py").is_file():
                mod, err = _load_submodule_from_dir("_gse_trust_signals", ts_dir, stem)
                rel = f"intelligence/trust-signals/{stem}.py"
                if mod is not None:
                    loaded.append(rel)
                elif err:
                    errors.append({"module": rel, "error": err})

    # 2. Hyphenated `intelligence/qb-behavior/` (src tree + root)
    qb_root = repo_root / "intelligence" / "qb-behavior"
    qb_src = qb_root / "src"
    if qb_src.is_dir():
        for p in sorted(qb_src.glob("*.py")):
            if p.name == "__init__.py":
                continue
            mod, err = _load_submodule_from_dir("_gse_qb_behavior", qb_src, p.stem)
            rel = p.relative_to(repo_root).as_posix()
            if mod is not None:
                loaded.append(rel)
            elif err:
                errors.append({"module": rel, "error": err})

    # 3. `intelligence/ratings/` & `intelligence/newregime/`
    for sub_pkg, stems in (
        ("intelligence.ratings", ("_dgp", "engine_math", "gelo", "plusdc", "qb_decomp", "relativize")),
        ("intelligence.newregime", ("dgp", "drift", "feature_store", "maml", "nggp", "research_lanes", "rusty_backup")),
    ):
        sub_dir = repo_root.joinpath(*sub_pkg.split("."))
        if sub_dir.is_dir():
            for stem in stems:
                if not (sub_dir / f"{stem}.py").is_file():
                    continue
                mod_name = f"{sub_pkg}.{stem}"
                rel = (sub_dir / f"{stem}.py").relative_to(repo_root).as_posix()
                try:
                    importlib.import_module(mod_name)
                    loaded.append(rel)
                except Exception as exc:
                    errors.append({"module": rel, "error": f"{type(exc).__name__}:{exc}"})

    # 4. `intelligence/coaching/causal_*.py` & X-situational production engines
    coach_dir = repo_root / "intelligence" / "coaching"
    if coach_dir.is_dir():
        coach_files = list(sorted(coach_dir.glob("causal_*.py")))
        for extra_name in (
            "x_situational_layer2_compiler.py",
            "x_sweep_production_signals.py",
            "qb_visual_cognitive_load.py",
        ):
            extra_p = coach_dir / extra_name
            if extra_p.is_file():
                coach_files.append(extra_p)
        for p in coach_files:
            mod_name = f"intelligence.coaching.{p.stem}"
            rel = p.relative_to(repo_root).as_posix()
            try:
                importlib.import_module(mod_name)
                loaded.append(rel)
            except Exception as exc:
                errors.append({"module": rel, "error": f"{type(exc).__name__}:{exc}"})

    return {
        "schema": "gse.stranded_modules_dynamic_bridge.v1",
        "rescued_modules_discovered": len(loaded) + len(errors),
        "rescued_modules_importable": len(loaded),
        "rescued_modules_errors": len(errors),
        "loaded_modules": loaded,
        "errors": errors[:15],
    }


def evaluate_rescued_signal_modules(
    matchup_ctx: Dict[str, Any],
    repo_root: pathlib.Path = REPO_ROOT,
) -> Dict[str, Any]:
    """Execute key pure signals across trust-signals, newregime (SYS-31), and ratings (G-Elo)."""
    bridge_status = discover_and_verify_rescued_modules(repo_root)
    now = datetime.now(timezone.utc)

    # 1. Trust-Signals freshness decay (Injury 72h half-life vs Motivation 12h half-life)
    trust_summary: Dict[str, Any] = {"available": False}
    ts_dir = repo_root / "intelligence" / "trust-signals"
    decay_mod, _ = _load_submodule_from_dir("_gse_trust_signals", ts_dir, "decay")
    models_mod, _ = _load_submodule_from_dir("_gse_trust_signals", ts_dir, "models")
    if decay_mod is not None and models_mod is not None:
        obs_age_h = float(matchup_ctx.get("injury_report_age_hours", 6.0) or 6.0)
        obs_ts = now - timedelta(hours=obs_age_h)
        trust_summary = {
            "available": True,
            "injury_signal_decay_weight": float(
                decay_mod.decayed_weight(1.0, models_mod.SignalType.INJURY, obs_ts, now)
            ),
            "motivation_signal_decay_weight": float(
                decay_mod.decayed_weight(1.0, models_mod.SignalType.MOTIVATION, obs_ts, now)
            ),
        }

    # 2. NewRegime SYS-31 rusty backup layoff archetype (R&D signal, gate_weight_active=False)
    rusty_summary: Dict[str, Any] = {"available": False}
    try:
        from intelligence.newregime import rusty_backup

        layoff_weeks = int(matchup_ctx.get("qb_layoff_weeks", 0) or 0)
        ret_att = int(matchup_ctx.get("qb_projected_attempts", 28) or 28)
        rusty_res = rusty_backup.archetype_flag(
            qb_id=str(matchup_ctx.get("qb_name", "QB1")),
            layoff_weeks=layoff_weeks,
            targeted_attempts=ret_att,
            player_targets={"WR1": 8, "SLOT": 6, "RB1": 4},
            player_roles={"WR1": "wr1", "SLOT": "slot", "RB1": "receiving_rb"},
        )
        rusty_summary = {
            "available": True,
            "is_layoff_return": bool(rusty_res["is_layoff_return"]),
            "gate_cleared": bool(rusty_res["gate_cleared"]),
            "gate_status": str(rusty_res["gate_status"]),
        }
    except Exception:
        pass

    # 3. G-Elo Szczecinski ordinal calibration reference summary
    gelo_summary: Dict[str, Any] = {"available": False}
    try:
        from intelligence.ratings import gelo

        sample_cats = [0, 1, 2, 3, 3, 4, 5, 6, 2, 4, 1, 5]
        coef = gelo.estimate_coefficients(sample_cats, gelo.J6)
        gelo_summary = {
            "available": True,
            "j_categories": gelo.J6 + 1,
            "eta": round(float(coef["eta"]), 4),
        }
    except Exception:
        pass

    return {
        "schema": "gse.rescued_modules_signal_eval.v1",
        "bridge_counts": {
            "discovered": bridge_status["rescued_modules_discovered"],
            "importable": bridge_status["rescued_modules_importable"],
            "errors": bridge_status["rescued_modules_errors"],
        },
        "trust_signals": trust_summary,
        "newregime_rusty_backup": rusty_summary,
        "ratings_gelo": gelo_summary,
    }
