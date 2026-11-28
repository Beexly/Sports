#!/usr/bin/env python3
"""Executable unittest suite verifying all 8 falsifiable checks in AGENT_BRIEF.md Part 1
against live on-disk corpus files, pre-code git ancestry (7ddd7bebd -> 5ed8f34ad), tracked
ESPN scoreboard fixtures (fixtures/espn_nba_20261020_20261021.json), and live
galaxysportsedge.com S7/S1/S4/S2 probes (skipped cleanly when HTTP_PROXY=http://127.0.0.1:1),
plus spec-to-code-compliance six-verdict summary output.
"""
from __future__ import annotations

import csv
import json
import os
import pathlib
import re
import statistics
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request

ENGINES_DIR = pathlib.Path(__file__).resolve().parent.parent
REPO_ROOT = ENGINES_DIR.parents[2]
if str(ENGINES_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINES_DIR))

import dataset as D  # noqa: E402
import dfs  # noqa: E402

AUDIT_DOC = REPO_ROOT / "docs/data-sources/research/2026-11-27/intel-plus/AUDIT_AGENT.md"
ESPN_FIXTURE = ENGINES_DIR / "fixtures/espn_nba_20261020_20261021.json"


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        return None


class TestAgentBriefPart1Audit(unittest.TestCase):
    """Falsifiable checks #1-#8 from AGENT_BRIEF.md Part 1."""

    def test_check1_offline_sibling_suites_and_precode_commit_ancestry(self) -> None:
        self.assertTrue(AUDIT_DOC.is_file(), "AUDIT_AGENT.md must exist")
        changed = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "diff-tree", "--no-commit-id", "--name-only", "-r", "7ddd7bebd"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            changed.returncode,
            0,
            f"git diff-tree on 7ddd7bebd failed: {changed.stderr}",
        )
        files = [ln.strip() for ln in changed.stdout.splitlines() if ln.strip()]
        self.assertEqual(
            files,
            ["docs/data-sources/research/2026-11-27/intel-plus/AUDIT_AGENT.md"],
        )
        anc = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "merge-base", "--is-ancestor", "7ddd7bebd", "5ed8f34ad"],
            capture_output=True,
            check=False,
        )
        self.assertEqual(anc.returncode, 0, "7ddd7bebd must be a strict ancestor of code commit 5ed8f34ad")

        if os.environ.get("BRIEF_AUDIT_SKIP_SUBSUITE") != "1":
            env = dict(os.environ)
            env["HTTP_PROXY"] = "http://127.0.0.1:1"
            env["HTTPS_PROXY"] = "http://127.0.0.1:1"
            env["BRIEF_AUDIT_SKIP_SUBSUITE"] = "1"
            tests_dir = ENGINES_DIR / "tests"
            ran = 0
            for tpath in sorted(tests_dir.glob("test_*.py")):
                if tpath.name == "test_brief_audit.py":
                    continue
                res = subprocess.run([sys.executable, str(tpath)], env=env, capture_output=True, text=True, check=False)
                self.assertEqual(res.returncode, 0, f"{tpath.name} failed:\n{res.stdout}\n{res.stderr}")
                ran += 1
            self.assertGreaterEqual(ran, 10)

    def test_check2_raw_train_corpora_five_espn_finals_and_law5_push(self) -> None:
        live_raw = ENGINES_DIR / "train.jsonl"
        live_devig = ENGINES_DIR / "train_devig.jsonl"
        init_devig = ENGINES_DIR / "train_devig_initial_3508.jsonl"
        self.assertTrue(live_raw.is_file(), "live train.jsonl must exist on disk")
        self.assertTrue(live_devig.is_file(), "live train_devig.jsonl must exist on disk")
        self.assertTrue(init_devig.is_file(), "train_devig_initial_3508.jsonl must exist on disk")
        self.assertTrue(ESPN_FIXTURE.is_file(), "tracked ESPN scoreboard fixture must exist on disk")

        rows_raw = [json.loads(ln) for ln in live_raw.read_text(encoding="utf-8").splitlines() if ln.strip()]
        rows_3508 = [json.loads(ln) for ln in init_devig.read_text(encoding="utf-8").splitlines() if ln.strip()]
        rows_6504 = [json.loads(ln) for ln in live_devig.read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertEqual(len(rows_raw), 6517)
        self.assertEqual(sum(1 for r in rows_raw if r.get("side") is None), 0)
        self.assertEqual(len(rows_3508), 3508)
        self.assertEqual(len(rows_6504), 6504)

        fixture = json.loads(ESPN_FIXTURE.read_text(encoding="utf-8"))
        by_date_event: dict[tuple[str, str], tuple[int, int, str]] = {}
        for dt, games in fixture["dates"].items():
            for g in games:
                self.assertTrue(g["completed"])
                ev_name = f"{g['away_team']} at {g['home_team']}"
                by_date_event[(dt, ev_name)] = (int(g["home_score"]), int(g["away_score"]), str(g["home_team"]))

        spot_checks = [
            ("20261020", "76ers at Knicks", "away", 1),
            ("20261020", "Celtics at Pistons", "away", 0),
            ("20261020", "Thunder at Spurs", "away", 1),
            ("20261021", "Bucks at Wizards", "away", 0),
            ("20261021", "Bulls at Raptors", "away", 0),
        ]
        by_key_raw = {(r["date"], r["event"], r["market"], r["side"]): r["y"] for r in rows_raw}
        by_key_3508 = {(r["date"], r["event"], r["market"], r["side"]): r["y"] for r in rows_3508}
        by_key_6504 = {(r["date"], r["event"], r["market"], r["side"]): r["y"] for r in rows_6504}
        for dt, ev, side, expected in spot_checks:
            match = by_date_event[(dt, ev)]
            self.assertEqual(D.label({"market": "moneyline", "side": side, "line": 0.0}, match), expected)
            self.assertEqual(by_key_raw[(dt, ev, "moneyline", side)], expected)
            self.assertEqual(by_key_3508[(dt, ev, "moneyline", side)], expected)
            self.assertEqual(by_key_6504[(dt, ev, "moneyline", side)], expected)

        # Law 5: exact spread/total landing must emit "push", never 0 (loss)
        self.assertEqual(D.label({"market": "spread", "side": "home", "line": -3.0}, (24, 21, "Chiefs")), "push")
        self.assertEqual(D.label({"market": "total", "side": "over", "line": 45.0}, (24, 21, "Chiefs")), "push")

    def test_check3_half_line_derivation_ratio_0500_band_from_disk_csv(self) -> None:
        pin_csv = ENGINES_DIR / "pin_periods.csv"
        self.assertTrue(pin_csv.is_file(), "live pin_periods.csv must exist on disk")
        by_event_period: dict[tuple[str, str, str], float] = {}
        with pin_csv.open(encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                if row.get("market") == "total" and row.get("side") == "over" and row.get("line"):
                    val = float(row["line"])
                    if val > 0:
                        by_event_period[(row["sport"], row["event"], row["period"])] = val

        nba_ratios: list[float] = []
        for (sp, ev, per), h1_line in by_event_period.items():
            if per == "1h" and sp == "nba":
                full_line = by_event_period.get((sp, ev, "event"))
                if full_line and full_line > 0:
                    nba_ratios.append(h1_line / full_line)
        nba_ratios.sort()
        self.assertEqual(len(nba_ratios), 181)
        self.assertAlmostEqual(statistics.median(nba_ratios), 0.5000, places=3)
        self.assertAlmostEqual(nba_ratios[int(0.1 * len(nba_ratios))], 0.481, places=3)
        self.assertAlmostEqual(nba_ratios[int(0.9 * len(nba_ratios))], 0.508, places=3)

    @staticmethod
    def _parse_bin_mean_and_obs(cal_stdout: str, bin_label: str) -> tuple[float, float]:
        for ln in cal_stdout.splitlines():
            if bin_label in ln:
                nums = [float(x) for x in re.findall(r"(?<![A-Za-z0-9_.-])\d+\.\d+", ln[ln.index(bin_label) + len(bin_label):])]
                if len(nums) >= 2:
                    return nums[0], nums[1]
        raise AssertionError(f"Bin {bin_label!r} not found in calibration.py output:\n{cal_stdout}")

    def test_check4_check5_check7_fair_brier_ece_and_devig_hold_on_live_disk_files(self) -> None:
        p_raw = ENGINES_DIR / "train.jsonl"
        p_3508 = ENGINES_DIR / "train_devig_initial_3508.jsonl"
        p_6504 = ENGINES_DIR / "train_devig.jsonl"

        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)

            # Check 4: 0.0019 Brier delta vs fair on initial 3,508 corpus (0.2448 -> 0.2429), 0.0028 on expanded 6,504 (0.2429 -> 0.2401)
            out_3508 = subprocess.check_output(
                [sys.executable, str(ENGINES_DIR / "model_baseline.py"), "--data", str(p_3508), "--holdout-after", "20261110", "--baseline", "fair"],
                text=True,
            )
            self.assertIn("market Brier 0.2448", out_3508)
            self.assertIn("model Brier 0.2429", out_3508)
            w_match = re.search(r"weights\s+\[([^\]]+)\]", out_3508)
            self.assertIsNotNone(w_match, f"missing weights line in model_baseline output:\n{out_3508}")
            weights_3508 = [float(x.strip()) for x in w_match.group(1).split(",")]  # type: ignore[union-attr]
            self.assertEqual(len(weights_3508), 4)
            self.assertLess(weights_3508[2], 0.0)
            self.assertLess(weights_3508[3], 0.0)

            out_6504 = subprocess.check_output(
                [sys.executable, str(ENGINES_DIR / "model_baseline.py"), "--data", str(p_6504), "--holdout-after", "20261110", "--baseline", "fair"],
                text=True,
            )
            self.assertIn("market Brier 0.2429", out_6504)
            self.assertIn("model Brier 0.2401", out_6504)

            # Check 5: AGENT_BRIEF.md Check 5 specifies ECE ~ 0.02 and 0.6-0.7 over-confident bin (mean_p > obs_rate).
            cal_3508 = subprocess.check_output(
                [sys.executable, str(ENGINES_DIR / "calibration.py"), "--data", str(p_3508), "--holdout-after", "20261110"],
                text=True,
            )
            self.assertIn("ECE 0.0185", cal_3508)
            mean_3508, obs_3508 = self._parse_bin_mean_and_obs(cal_3508, "0.6-0.7")
            self.assertGreater(mean_3508, obs_3508)

            cal_6504 = subprocess.check_output(
                [sys.executable, str(ENGINES_DIR / "calibration.py"), "--data", str(p_6504), "--holdout-after", "20261110"],
                text=True,
            )
            self.assertIn("ECE 0.0230", cal_6504)
            mean_6504, obs_6504 = self._parse_bin_mean_and_obs(cal_6504, "0.6-0.7")
            self.assertGreater(mean_6504, obs_6504)

            cal_raw = subprocess.check_output(
                [sys.executable, str(ENGINES_DIR / "calibration.py"), "--data", str(p_raw), "--holdout-after", "20261110"],
                text=True,
            )
            self.assertIn("ECE 0.0290", cal_raw)
            mean_raw, obs_raw = self._parse_bin_mean_and_obs(cal_raw, "0.6-0.7")
            self.assertGreater(mean_raw, obs_raw)

            # Check 7: devig.py on default raw train.jsonl (6,504 kept, 13 dropped, 4.78% median hold) + initial 3,508 (4.92% median hold)
            devig_raw = subprocess.check_output(
                [sys.executable, str(ENGINES_DIR / "devig.py"), "--data", str(p_raw), "--out", str(td_path / "d_raw.jsonl")],
                text=True,
            )
            self.assertIn("6504 rows with a two-way fair price, 13 dropped", devig_raw)
            self.assertIn("median hold 4.78 %", devig_raw)

            devig_3508 = subprocess.check_output(
                [sys.executable, str(ENGINES_DIR / "devig.py"), "--data", str(p_3508), "--out", str(td_path / "d1.jsonl")],
                text=True,
            )
            self.assertIn("median hold 4.92 %", devig_3508)

    def test_check6_and_check8_dfs_cap_live_probes_and_compliance_matrix(self) -> None:
        pool = dfs.load(str(ENGINES_DIR / "fixtures/draftables_20261128.json"))
        self.assertEqual(len(pool), 399)
        dfs.estimate_ownership(pool)
        slots = ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "DST"]
        lineup, spend = dfs.build(pool, slots, 50000, "gpp", max_per_team=3)
        self.assertEqual(len(lineup), 8)
        self.assertLessEqual(spend, 50000)
        team_counts: dict[str, int] = {}
        for _, p in lineup:
            team_counts[p["team"]] = team_counts.get(p["team"], 0) + 1
        self.assertTrue(all(c <= 3 for c in team_counts.values()))

        proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY") or ""
        offline_mode = "127.0.0.1:1" in proxy
        if not offline_mode:
            req_s7 = urllib.request.Request(
                "https://www.galaxysportsedge.com/_next/image?url=%2Flogo.svg&w=64&q=75",
                headers={"User-Agent": "gse-brief-audit/1.0"},
            )
            with urllib.request.urlopen(req_s7, timeout=15) as resp_s7:
                s7_status = resp_s7.status
                s7_ctype = resp_s7.headers.get("Content-Type", "")
            self.assertEqual(s7_status, 200)
            self.assertIn("svg", s7_ctype.lower())

            req_s1 = urllib.request.Request(
                "https://www.galaxysportsedge.com/api/ingest?pack=core",
                data=b"{}",
                method="POST",
                headers={"User-Agent": "gse-brief-audit/1.0", "Content-Type": "application/json"},
            )
            try:
                with urllib.request.urlopen(req_s1, timeout=15) as resp_s1:
                    s1_status = resp_s1.status
            except urllib.error.HTTPError as err:
                s1_status = err.code
            self.assertIn(s1_status, (404, 401, 503))

            req_s4 = urllib.request.Request(
                "https://www.galaxysportsedge.com/api/health",
                headers={"User-Agent": "gse-brief-audit/1.0"},
            )
            with urllib.request.urlopen(req_s4, timeout=15) as resp_s4:
                s4_status = resp_s4.status
                s4_body = json.loads(resp_s4.read().decode("utf-8"))
            self.assertEqual(s4_status, 200)
            self.assertIsInstance(s4_body.get("ok"), bool)
            self.assertIsInstance(s4_body.get("checks"), dict)
            s4_trimmed = not any(
                isinstance(v, dict) and ("lastSuccessAt" in v or "ageMinutes" in v)
                for v in s4_body["checks"].values()
            )

            opener_no_redir = urllib.request.build_opener(NoRedirectHandler)
            req_s2 = urllib.request.Request(
                "https://www.galaxysportsedge.com/admin",
                headers={"User-Agent": "gse-brief-audit/1.0", "Accept": "application/json"},
            )
            try:
                with opener_no_redir.open(req_s2, timeout=15) as resp_s2:
                    s2_status = resp_s2.status
            except urllib.error.HTTPError as err:
                s2_status = err.code
            self.assertIn(s2_status, (307, 401))
            print(
                f"\n[LIVE PROBE] S7={s7_status} ({s7_ctype}) | S1={s1_status} | "
                f"S4={s4_status} (public_trimmed={s4_trimmed}) | S2={s2_status}",
                file=sys.stderr,
            )

        # Emit six-verdict spec-to-code-compliance summary AFTER Check 8 executes (SKILL.md exact enum)
        check8_verdict = "undecidable" if offline_mode else "implemented"
        items = {f"check_{i}": "implemented" for i in range(1, 8)}
        items["check_8"] = check8_verdict
        compliance_summary = {
            "spec": "docs/data-sources/research/2026-11-27/intel-plus/AGENT_BRIEF.md#Part-1",
            "verdict_counts": {
                "implemented": 7 if offline_mode else 8,
                "partial": 0,
                "contradicted": 0,
                "stronger-than-spec": 0,
                "absent": 0,
                "undecidable": 1 if offline_mode else 0,
            },
            "items": items,
        }
        print(f"\n[SPEC_TO_CODE_COMPLIANCE] {json.dumps(compliance_summary, sort_keys=True)}", file=sys.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
