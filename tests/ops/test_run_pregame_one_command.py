"""Behavioral tests for scripts/ops/run_pregame_one_command.py (PROC-00..PROC-06).

Every assertion here exercises real logic with synthetic inputs (tmp repos, fake subprocess seam).
Nothing depends on live network, a model key, or the state of data/engine.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("run_pregame_one_command", REPO / "scripts/ops/run_pregame_one_command.py")
rp = importlib.util.module_from_spec(_spec)
sys.modules["run_pregame_one_command"] = rp
_spec.loader.exec_module(rp)


# ───────── PROC-00 primitives ─────────
def test_resolve_tsx_falls_back_to_node_cli(tmp_path):
    cli = tmp_path / "node_modules/tsx/dist/cli.mjs"
    cli.parent.mkdir(parents=True)
    cli.write_text("//", encoding="utf-8")
    argv = rp.resolve_tsx(tmp_path, which=lambda n: "/usr/bin/node")
    assert argv == ["/usr/bin/node", str(cli)]


def test_resolve_tsx_prefers_bin_shim(tmp_path):
    shim = tmp_path / "node_modules/.bin/tsx"
    shim.parent.mkdir(parents=True)
    shim.write_text("#!/bin/sh", encoding="utf-8")
    assert rp.resolve_tsx(tmp_path, which=lambda n: None) == [str(shim)]


def test_resolve_tsx_fails_closed_when_nothing_exists(tmp_path):
    with pytest.raises(rp.PregameFailure):
        rp.resolve_tsx(tmp_path, which=lambda n: "/usr/bin/node")


def test_openrouter_key_from_jev_file_and_dead_typesafe_key_dropped(tmp_path):
    cred = tmp_path / ".config/jev/credentials-openrouter"
    cred.parent.mkdir(parents=True)
    cred.write_text("OPENROUTER_API_KEY=sk-or-v1-unit-test-key\n", encoding="utf-8")
    src, key = rp.resolve_openrouter_key({"TYPESAFE_API_KEY": "dead"}, tmp_path)
    assert src.startswith("file:") and key == "sk-or-v1-unit-test-key"
    env = rp.build_child_env(tmp_path, 12, {"TYPESAFE_API_KEY": "dead", "GSE_OPERATOR_APPROVED_SIM_WEEKS": "12"}, key, ["tsx"])
    assert "TYPESAFE_API_KEY" not in env
    assert env["OPENROUTER_API_KEY"] == key
    # Wave 43 placebo check reads week-1: approving only "12" used to fail it.
    assert env["GSE_OPERATOR_APPROVED_SIM_WEEKS"] == "11,12"
    parts = env["PYTHONPATH"].split(";" if sys.platform == "win32" else ":")
    assert str(tmp_path) in parts and str(tmp_path / "src") in parts


def test_openrouter_key_missing_fails_closed(tmp_path):
    with pytest.raises(rp.PregameFailure):
        rp.resolve_openrouter_key({}, tmp_path)


# ───────── parquet validation / hydration ─────────
def _tmp_repo_with_registry(tmp_path):
    import pandas as pd

    sched_cols = [f"c{i}" for i in range(46)]
    pd.DataFrame([[i] * 46 for i in range(5)], columns=sched_cols).to_csv(tmp_path / "schedules.csv", index=False)
    (tmp_path / "data/nflverse").mkdir(parents=True)
    (tmp_path / "data/nflverse/schedules_2026.csv").write_text((tmp_path / "schedules.csv").read_text(), encoding="utf-8")
    (tmp_path / "data/ops").mkdir(parents=True)
    files = {"games": {"n_columns": 46, "columns": sched_cols, "min_rows": 3},
             "other": {"n_columns": 2, "columns": ["a", "b"], "min_rows": 2}}
    (tmp_path / rp.REGISTRY_REL).write_text(json.dumps({"files": files}), encoding="utf-8")
    pdir = tmp_path / rp.PARQUET_DIR_REL
    pdir.mkdir(parents=True)
    pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]}).to_parquet(pdir / "other.parquet", index=False)
    return pdir


def test_games_parquet_hydrated_when_missing(tmp_path):
    import pandas as pd

    pdir = _tmp_repo_with_registry(tmp_path)
    out = rp.validate_parquets(tmp_path)
    assert out["hydrated"] == ["games"]
    assert len(pd.read_parquet(pdir / "games.parquet").columns) == 46


def test_games_parquet_rehydrated_when_truncated_to_six_columns(tmp_path):
    import pandas as pd

    pdir = _tmp_repo_with_registry(tmp_path)
    pd.DataFrame({f"c{i}": [1, 2, 3] for i in range(6)}).to_parquet(pdir / "games.parquet", index=False)
    out = rp.validate_parquets(tmp_path)
    assert out["hydrated"] == ["games"] and out["games"]["columns"] == 46


def test_missing_required_parquet_fails_closed(tmp_path):
    pdir = _tmp_repo_with_registry(tmp_path)
    (pdir / "other.parquet").unlink()
    with pytest.raises(rp.PregameFailure, match="missing required parquet"):
        rp.validate_parquets(tmp_path)


def test_schema_drift_fails_closed(tmp_path):
    import pandas as pd

    pdir = _tmp_repo_with_registry(tmp_path)
    pd.DataFrame({"a": [1, 2, 3], "zzz": [1, 2, 3]}).to_parquet(pdir / "other.parquet", index=False)
    with pytest.raises(rp.PregameFailure, match="schema drift"):
        rp.validate_parquets(tmp_path)


def test_real_repo_parquets_validate_when_present():
    if not (REPO / rp.PARQUET_DIR_REL / "games.parquet").is_file():
        pytest.skip("w11_w12_live parquets are gitignored; absent in this checkout")
    out = rp.validate_parquets(REPO)
    assert out["games"]["columns"] == 46


# ───────── PROC-01 board fitness ─────────
NOW = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)


def _board(priced, total, age_h):
    return {"props_count": total, "two_sided_priced_count": priced,
            "fetched_at_utc": (NOW - timedelta(hours=age_h)).isoformat().replace("+00:00", "Z")}


def test_board_unpriced_0_of_168_fails_closed():
    with pytest.raises(rp.PregameFailure, match="two_sided_coverage"):
        rp.assert_board_fit(_board(0, 168, 0.1), "b.json", now=NOW)


def test_board_stale_fails_closed():
    with pytest.raises(rp.PregameFailure, match="board age"):
        rp.assert_board_fit(_board(50, 50, 3.0), "b.json", now=NOW)


def test_board_without_timestamp_fails_closed():
    with pytest.raises(rp.PregameFailure, match="no timestamp"):
        rp.assert_board_fit({"props_count": 10, "two_sided_priced_count": 10}, "b.json", now=NOW)


def test_board_fit_passes_and_reports_numbers():
    r = rp.assert_board_fit(_board(48, 50, 0.5), "b.json", now=NOW)
    assert r["two_sided_coverage"] == 0.96 and r["board_age_hours"] == 0.5


# ───────── checklist / ranking ─────────
def _good_metrics():
    return {"jev_snaps": 168, "jev_l1_prior_shift": 0.2, "stage1b_js_shrinkage": 0.69, "msra_streams_skipped": 0,
            "sinkhorn_conservation_gap": 0.0, "board_two_sided_coverage": 1.0, "board_age_hours": 0.3}


def test_checklist_all_pass():
    cl = rp.evaluate_checklist(_good_metrics(), True, 0)
    assert len(cl) == 9 and all(v["pass"] for v in cl.values())


@pytest.mark.parametrize("key,bad,item", [
    ("jev_l1_prior_shift", 0.0, "jev_l1_prior_shift>0"),
    ("jev_snaps", 119, "jev_snaps>=120"),
    ("stage1b_js_shrinkage", 0, "stage1b_js_shrinkage!=0"),
    ("msra_streams_skipped", 2, "msra_streams_skipped==0"),
    ("sinkhorn_conservation_gap", 1e-3, "sinkhorn_conservation_gap<1e-4"),
    ("board_two_sided_coverage", 0.0, "board_two_sided_coverage>=0.95"),
    ("board_age_hours", 2.5, "board_age_hours<=2.0"),
    ("jev_snaps", None, "jev_snaps>=120"),
])
def test_checklist_each_item_can_fail(key, bad, item):
    m = _good_metrics()
    m[key] = bad
    assert rp.evaluate_checklist(m, True, 0)[item]["pass"] is False


def test_checklist_guard_and_secret_items():
    assert rp.evaluate_checklist(_good_metrics(), False, 0)["dossier_guard==PASS"]["pass"] is False
    assert rp.evaluate_checklist(_good_metrics(), True, 2)["secret_scan==0"]["pass"] is False
    assert rp.evaluate_checklist(_good_metrics(), True, None)["secret_scan==0"]["pass"] is False


def _bundle(l1=0.2, publish=True):
    return {
        "matchup": "CAR@TB",
        "stage1b_5367_equations_pre_sim_review": {
            "cognitive_router_4stage_execution": {"stage_d_james_stein_shrinkage": 0.69},
            "master_situational_reasoning_aggregator": {"streams_skipped_count": 0}},
        "stage2_jev_spine_and_10k_simulation": {
            "sovereign_v63_frontier_receipt": {"upstream_bridge_deltas": {"jev_snaps_ingested": 168}},
            "jev_v61_coupling_receipt": {"l1_prior_shift": l1},
            "x": {"sinkhorn_l1_marginal_error": 0.0, "y": [{"max_world_conservation_residual": 0.0}]},
            "sovereign_v61_coach_first_summary": {"projected_car": 4.9},
            "baker_mchale_analytic_crosscheck": {"projected_car": -1.4}},
        "stage5_360_conjunction_gate": {
            "board_fitness": {"two_sided_coverage": 1.0, "board_age_hours": 0.3},
            "game_line_evaluations": [
                {"market": "Spread", "selection": "TB -3.5", "confidence_score": "71/100", "net_edge": 0.05,
                 "decision": "PLAY", "publishAllowed": publish, "gate_reason": "ok"},
                {"market": "Total", "selection": "Under", "confidence_score": "64/100", "net_edge": 0.04,
                 "decision": "PASS", "publishAllowed": False, "gate_reason": "QUARANTINED_TOTALS"}],
            "core_prop_evaluations": [
                {"market": "Pass Yds", "selection": "Over", "confidence_score": "80/100", "decision": "PASS_TRAP_FIREWALL",
                 "publishAllowed": False, "gate_reason": "TRAP"}]},
    }


def test_extract_dossier_metrics_reads_real_paths():
    m = rp.extract_dossier_metrics(_bundle())
    assert m["jev_snaps"] == 168 and m["jev_l1_prior_shift"] == 0.2 and m["stage1b_js_shrinkage"] == 0.69
    assert m["msra_streams_skipped"] == 0 and m["sinkhorn_conservation_gap"] == 0.0
    assert m["board_two_sided_coverage"] == 1.0 and m["board_age_hours"] == 0.3


def test_rank_plays_splits_official_from_gated_and_keeps_xx_over_100():
    r = rp.rank_plays(_bundle())
    assert [p["selection"] for p in r["official_gate_cleared_plays"]] == ["TB -3.5"]
    assert {g["gate_reason"] for g in r["quarantined_gated_markets"]} == {"QUARANTINED_TOTALS", "TRAP"}
    assert r["quarantined_gated_markets"][0]["confidence"] == "80/100"  # ranked by integer confidence
    assert "%" not in json.dumps(r)


def test_cross_model_alert_fires_on_v61_vs_baker_mchale_gap():
    alerts = rp.cross_model_alerts(_bundle())
    assert alerts and alerts[0]["field"] == "projected_car" and alerts[0]["abs_gap"] == 6.3


# ───────── chain / manifest / exit codes ─────────
def _ctx(tmp_path):
    return rp.Ctx("CAR", "TB", 12, False, tmp_path, {})


def _ok(name):
    def fn(c):
        return {"n": name}
    return fn


def _boom(c):
    raise rp.PregameFailure("board 0/168 priced")


def test_chain_links_receipts_and_is_deterministic(tmp_path):
    procs = [("PROC-00", _ok("a")), ("PROC-01", _ok("b"))]
    r1, r2 = rp.run_chain(_ctx(tmp_path), procs), rp.run_chain(_ctx(tmp_path), procs)
    assert r1["PROC-00"]["prev_sha256"] == "GENESIS"
    assert r1["PROC-01"]["prev_sha256"] == r1["PROC-00"]["receipt_sha256"]
    assert r1["PROC-01"]["receipt_sha256"] == r2["PROC-01"]["receipt_sha256"]
    # tampering with an upstream result changes every downstream hash
    r3 = rp.run_chain(_ctx(tmp_path), [("PROC-00", _ok("TAMPERED")), ("PROC-01", _ok("b"))])
    assert r3["PROC-01"]["receipt_sha256"] != r1["PROC-01"]["receipt_sha256"]


def test_failed_process_blocks_every_later_process(tmp_path):
    ran = []

    def later(c):
        ran.append(1)
        return {}

    r = rp.run_chain(_ctx(tmp_path), [("PROC-00", _ok("a")), ("PROC-01", _boom), ("PROC-02", later), ("PROC-03", later)])
    assert r["PROC-01"]["status"] == "FAIL" and "0/168" in r["PROC-01"]["reason"]
    assert r["PROC-02"]["status"] == r["PROC-03"]["status"] == "NOT_RUN" and not ran


def test_failure_reason_never_leaks_a_key(tmp_path):
    def leak(c):
        raise RuntimeError("401 for key sk-or-v1-abcdefghijklmnop")

    r = rp.run_chain(_ctx(tmp_path), [("PROC-00", leak)])
    assert "sk-or-v1-abcdefghijklmnop" not in json.dumps(r) and "[redacted]" in r["PROC-00"]["reason"]


def test_manifest_empties_official_plays_when_a_process_failed(tmp_path):
    c = _ctx(tmp_path)
    c.data["bundle"] = _bundle()
    c.data["metrics"] = rp.extract_dossier_metrics(c.data["bundle"])
    m = rp.build_manifest(c, rp.run_chain(c, [("PROC-00", _ok("a")), ("PROC-01", _boom)]))
    assert m["verdict"] == "FAILED_PROCESS"
    assert m["ranked_confidence"]["official_gate_cleared_plays"] == []
    assert any(p["selection"] == "TB -3.5" for p in m["ranked_confidence"]["quarantined_gated_markets"])


def test_manifest_blocked_checklist_when_l1_prior_shift_is_zero(tmp_path):
    c = _ctx(tmp_path)
    c.data["bundle"] = _bundle(l1=0.0)
    c.data["metrics"] = rp.extract_dossier_metrics(c.data["bundle"])
    c.data["proc06"] = {"dossier_guard_ok": True, "secret_hits": 0}
    m = rp.build_manifest(c, rp.run_chain(c, [("PROC-04", _ok("a"))]))
    assert m["verdict"] == "BLOCKED_CHECKLIST"
    assert m["checklist"]["jev_l1_prior_shift>0"]["pass"] is False
    assert m["ranked_confidence"]["official_gate_cleared_plays"] == []


def test_manifest_cleared_when_everything_passes(tmp_path):
    c = _ctx(tmp_path)
    c.data["bundle"] = _bundle()
    c.data["metrics"] = rp.extract_dossier_metrics(c.data["bundle"])
    c.data["proc06"] = {"dossier_guard_ok": True, "secret_hits": 0}
    m = rp.build_manifest(c, rp.run_chain(c, [("PROC-04", _ok("a"))]))
    assert m["verdict"] == "CLEARED"
    assert [p["selection"] for p in m["ranked_confidence"]["official_gate_cleared_plays"]] == ["TB -3.5"]
    assert m["chain_head_sha256"]


def test_main_exit_codes_and_manifest_file(tmp_path, monkeypatch):
    monkeypatch.setattr(rp, "PROCS", [("PROC-00", _ok("a")), ("PROC-01", _boom), ("PROC-02", _ok("c"))])
    rc = rp.main(["--away", "car", "--home", "tb", "--week", "12", "--strict-gates"], repo_root=tmp_path, environ={})
    assert rc == 2
    m = json.loads((tmp_path / "data/audits/pregame_manifest_CAR_TB_w12.json").read_text(encoding="utf-8"))
    assert m["failed_processes"] == ["PROC-01", "PROC-02"] and m["verdict"] == "FAILED_PROCESS"

    monkeypatch.setattr(rp, "PROCS", [("PROC-00", _ok("a"))])
    assert rp.main(["--away", "CAR", "--home", "TB", "--week", "12", "--strict-gates"], repo_root=tmp_path, environ={}) == 3
    assert rp.main(["--away", "CAR", "--home", "TB", "--week", "12"], repo_root=tmp_path, environ={}) == 0


def test_proc01_merges_pinnacle_with_drop_unpriced_and_fails_without_snapshot(tmp_path, monkeypatch):
    (tmp_path / "data/engine").mkdir(parents=True)
    calls = []

    def fake_run(argv, *, cwd, env, timeout):
        calls.append(argv)
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(rp, "_run", fake_run)
    c = _ctx(tmp_path)
    with pytest.raises(rp.PregameFailure, match="no Pinnacle 360 snapshot"):
        rp.proc01(c)  # DK rebuild alone must never be accepted as a priced board

    (tmp_path / "data/engine/x_pinnacle_360_pricecheck_1.json").write_text(json.dumps({"games": {"CAR@TB": {}}}), encoding="utf-8")
    (tmp_path / c.board_rel()).write_text(json.dumps(_board(10, 10, 0.1) | {"fetched_at_utc": datetime.now(timezone.utc).isoformat()}), encoding="utf-8")
    out = rp.proc01(c)
    merge = next(a for a in calls if a[1].endswith("merge_pinnacle_prices_into_board.py"))
    assert "--drop-unpriced" in merge and out["two_sided_coverage"] == 1.0


# ───────── fresh-worktree smoke (no network, no model) ─────────
def test_cli_help_runs_clean_from_any_cwd(tmp_path):
    cp = subprocess.run([sys.executable, str(REPO / "scripts/ops/run_pregame_one_command.py"), "--help"],
                        cwd=tmp_path, capture_output=True, text=True, timeout=60)
    assert cp.returncode == 0 and "--strict-gates" in cp.stdout and "--dfs" in cp.stdout


def test_cli_requires_away_home_week(tmp_path):
    cp = subprocess.run([sys.executable, str(REPO / "scripts/ops/run_pregame_one_command.py")],
                        cwd=tmp_path, capture_output=True, text=True, timeout=60)
    assert cp.returncode != 0 and "required" in cp.stderr


def test_runner_has_no_game_specific_hardcoding():
    src = (REPO / "scripts/ops/run_pregame_one_command.py").read_text(encoding="utf-8")
    for needle in ('"CAR"', '"TB"', "CAR@TB", "week12", "tuten", "w999"):
        assert needle not in src, needle
