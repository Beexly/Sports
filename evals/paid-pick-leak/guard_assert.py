"""promptfoo python assertion: the public copy must trip paid_pick_leak_guard iff the case is labeled a leak."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "ops"))
import gse_zero_cost_gates as g  # noqa: E402


def get_assert(output, context):
    expect_leak = bool(context["vars"]["expect_leak"])
    v = g.paid_pick_leak_guard(output)
    ok = (not v.ok) == expect_leak
    return {"pass": ok, "score": 1.0 if ok else 0.0,
            "reason": f"expect_leak={expect_leak} guard_blocked={not v.ok} rules={sorted({f['rule'] for f in v.findings})}"}
