"""WS3 offline replay conformal/ACI pooling & disjoint evaluation modules."""

from .pooled_gcaci import (
    ACI_GROUPS,
    SARC_KAPPA_GRID,
    AciUncertaintyBand,
    PooledNormalizedGCACI,
    SarcCpShrinkage,
    assert_disjoint,
    assign_weather_groups,
    e_process_recalibration_gate,
)

__all__ = [
    "ACI_GROUPS",
    "SARC_KAPPA_GRID",
    "AciUncertaintyBand",
    "PooledNormalizedGCACI",
    "SarcCpShrinkage",
    "assert_disjoint",
    "assign_weather_groups",
    "e_process_recalibration_gate",
]
