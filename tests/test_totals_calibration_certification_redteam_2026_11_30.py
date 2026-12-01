"""Red-team probes for the totals-calibration certifier: malformed artifacts must fail closed."""

import ast, json, pathlib, types, tempfile, os
root=pathlib.Path(__file__).resolve().parents[1]
src=(root/'scripts/ops/gse_connected_game_workflow.py').read_text(encoding='utf-8')
tree=ast.parse(src)
names={"TOTALS_CALIBRATION_GATE","TOTALS_QUARANTINE_REASON","TOTALS_CALIBRATION_CERTIFICATION","_TOTALS_CALIBRATION_STATE"}
defs={"_resolve_totals_calibration"}
chunks=[]
for n in tree.body:
    if isinstance(n,ast.FunctionDef) and n.name in defs: chunks.append(ast.get_source_segment(src,n))
    elif isinstance(n,(ast.Assign,ast.AnnAssign)):
        tg=n.targets if isinstance(n,ast.Assign) else [n.target]
        if any(isinstance(t,ast.Name) and t.id in names for t in tg): chunks.append(ast.get_source_segment(src,n))
m=types.ModuleType('g'); m.__dict__.update({"Any":object,"json":json,"REPO_ROOT":root})
exec("\n\n".join(chunks), m.__dict__)

tmp=pathlib.Path(tempfile.mkdtemp())/'data/calibration'; tmp.mkdir(parents=True)
p=tmp/'totals_bias_calibration_2026.json'
m.REPO_ROOT=tmp.parent.parent   # so REPO_ROOT/data/calibration resolves

import pytest

def _load():
    return m

def run(doc):
    p.write_text(json.dumps(doc))
    return m._resolve_totals_calibration(44.5)

GOOD = {"out_of_sample": True, "roof_conditioned": True, "n_weeks": 8,
        "mae_after": 9.0, "mean_bias_after": 0.5, "recommended_correction": 3.0}


def test_certified_artifact_applies():
    r = run(GOOD)
    assert r["applied"] is True and r["correction"] == 3.0


def test_numeric_strings_are_coerced():
    r = run({**GOOD, "mae_after": "9.0", "n_weeks": "7"})
    assert r["applied"] is True


def test_threshold_is_inclusive():
    assert run({**GOOD, "mae_after": 10.5})["applied"] is True


def test_just_over_threshold_fails_closed():
    r = run({**GOOD, "mae_after": 10.5001})
    assert r["applied"] is False and "oos_mae_above_threshold" in r["failed_checks"]


def test_non_numeric_correction_fails_closed():
    r = run({**GOOD, "recommended_correction": "abc"})
    assert r["applied"] is False and "correction_not_numeric" in r["failed_checks"]


def test_non_numeric_bias_fails_closed():
    r = run({**GOOD, "mean_bias_after": "x"})
    assert r["applied"] is False and "oos_mean_bias_above_threshold" in r["failed_checks"]


def test_null_correction_fails_closed():
    r = run({**GOOD, "recommended_correction": None})
    assert r["applied"] is False and "no_recommended_correction" in r["failed_checks"]


def test_zero_weeks_fails_closed():
    r = run({**GOOD, "n_weeks": 0})
    assert r["applied"] is False and "insufficient_distinct_weeks" in r["failed_checks"]


def test_empty_artifact_fails_every_check():
    r = run({})
    assert r["applied"] is False
    assert len(r["failed_checks"]) >= 5
