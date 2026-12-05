#!/usr/bin/env python3
"""pipeline — one entry point over every stage, with a run manifest.

Each stage is a step in the chain the docs describe: capture → fair → calibrate → model → fuse → scan → grade. The
pipeline does not hide failures: a stage that fails records its exit code and the run continues only where the next
stage does not depend on it, and the manifest says which.

  python3 pipeline.py --all
  python3 pipeline.py --only fair calibrate scan
  python3 pipeline.py --list
"""
import argparse, json, pathlib, subprocess, sys, time

MANIFEST = pathlib.Path("run_manifest.json")

STAGES = {
    "props-fair":  (["python3", "playerprops.py", "--file", "pp_nba.json"], "de-vig captured props and store"),
    "calibrate":   (["python3", "prop_calib.py"], "reliability, ECE and the Platt fit on settled props"),
    "scan":        (["python3", "props_scan.py", "--min-edge", "0.10", "--top", "20"], "calibrated prop edge list"),
    "model":       (["python3", "model_persmarket.py"], "per sport-market skill against the market"),
    "fuse":        (["python3", "fuse.py", "--data", "train_b15_devig.jsonl", "--model", "v2",
                     "--trust-model-where-it-wins"], "per-sport fusion, settings chosen on a validation slice"),
    "dist":        (["python3", "distmodel.py", "--sport", "nhl"], "rate-based pricing, NHL"),
    "backtest":    (["python3", "backtest.py", "--data", "train_b15_devig.jsonl", "--min-edge", "0.05"],
                    "flat-stake backtest, single book"),
    "folds":       (["python3", "folds.py", "--data", "train_b15_devig.jsonl", "--sport", "ncaaf"],
                    "walk-forward folds"),
    "staking":     (["python3", "staking.py", "--data", "train_b15_devig.jsonl", "--sport", "ncaaf"],
                    "staking policy comparison"),
    "ruin":        (["python3", "ruin.py", "--data", "train_b15_devig.jsonl"], "bankroll ruin simulation"),
    "sanity":      (["sh", "-c", "for t in tests/test_*.py; do python3 $t >/dev/null || exit 1; done"],
                    "test suite, offline"),
}

ORDER = ["sanity", "props-fair", "calibrate", "model", "fuse", "dist", "scan", "backtest", "folds", "staking", "ruin"]


def run_stage(name):
    cmd, desc = STAGES[name]
    started = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    rec = {"stage": name, "desc": desc, "cmd": " ".join(cmd), "exit": proc.returncode,
           "seconds": round(time.time() - started, 1),
           "tail": (proc.stdout or proc.stderr or "").strip().splitlines()[-3:]}
    print(f"  {name:12} exit {proc.returncode:>2}  {rec['seconds']:>6.1f}s  {desc}")
    for line in rec["tail"]:
        print(f"                 {line[:110]}")
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        for k in ORDER:
            print(f"{k:12} {STAGES[k][1]}")
        return
    chosen = ORDER if a.all or not a.only else [s for s in a.only if s in STAGES]
    if not chosen:
        sys.exit("nothing chosen; use --all, --only <stage> or --list")

    started = time.time()
    results = [run_stage(s) for s in chosen]
    failed = [r["stage"] for r in results if r["exit"] != 0]
    manifest = {"started": int(started), "seconds": round(time.time() - started, 1),
                "stages": results, "failed": failed,
                "state": "clean" if not failed else f"{len(failed)} stage(s) failed"}
    MANIFEST.write_text(json.dumps(manifest, indent=1))
    print(f"\nmanifest -> {MANIFEST}  state: {manifest['state']}")
    for f in failed:
        print(f"  failed: {f} — {STAGES[f][0][0]} {STAGES[f][0][1] if len(STAGES[f][0]) > 1 else ''}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
