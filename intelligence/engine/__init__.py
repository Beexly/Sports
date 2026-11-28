"""Unified GSE Engine namespace bridging intelligence/engine and root engine packages."""
from pathlib import Path

_ROOT_ENGINE = str(Path(__file__).resolve().parents[2] / "engine")
if _ROOT_ENGINE not in __path__:
    __path__.append(_ROOT_ENGINE)

from intelligence.engine.master_alignment_registry import (  # noqa: E402
    build_master_cross_stack_alignment_manifest,
)
from intelligence.engine.unified_stack_orchestrator import (  # noqa: E402
    build_layer1_book_baseline,
    compute_layer2_situational_overlay,
    evaluate_permanent_lessons_firewall,
    evaluate_unified_stack_play,
    evaluate_v6_calibrated_fusion_and_prop_guard,
    fuse_coach_mind_and_situational,
    spread_implied_by_win_prob,
)

__all__ = [
    "build_layer1_book_baseline",
    "build_master_cross_stack_alignment_manifest",
    "compute_layer2_situational_overlay",
    "evaluate_permanent_lessons_firewall",
    "evaluate_unified_stack_play",
    "evaluate_v6_calibrated_fusion_and_prop_guard",
    "fuse_coach_mind_and_situational",
    "spread_implied_by_win_prob",
]
