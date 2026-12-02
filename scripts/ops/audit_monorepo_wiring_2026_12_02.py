"""Static dependency graph audit of all non-test TS modules in packages/prediction-engine/src."""

from __future__ import annotations

import json
import os
import re
from collections import defaultdict, deque
from datetime import datetime
from pathlib import Path

WT = Path(r"C:\Users\Garrett\Sports-worktrees\antigravity-full-rollout-2026-12-01")
PE_SRC = WT / "packages" / "prediction-engine" / "src"
OUT_JSON = WT / "docs" / "engine" / "research" / "2026-12-02" / "monorepo_wiring_closure_manifest_2026_12_02.json"
OUT_MD = WT / "docs" / "engine" / "research" / "2026-12-02" / "MONOREPO_WIRING_CLOSURE_REPORT.md"

IMPORT_RE = re.compile(r"""(?:from\s+|import\s+|require\(\s*)['"]([^'"]+)['"]""")

EXCLUDED_DIRS = {"node_modules", ".next", ".turbo", "dist", "build", ".git", "coverage"}


def is_test_file(p: Path) -> bool:
    name = p.name.lower()
    parts = {part.lower() for part in p.parts}
    return (
        ".test." in name
        or ".spec." in name
        or "__tests__" in parts
        or "__mocks__" in parts
        or name.endswith(".d.ts")
    )


def sanitize_ascii(s: str) -> str:
    return "".join(c if ord(c) < 128 else " " for c in s)


def iter_ts_files(root: Path) -> list[Path]:
    out: list[Path] = []
    if not root.exists():
        return out
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDED_DIRS]
        dp = Path(dirpath)
        for fn in filenames:
            p = dp / fn
            if p.suffix in {".ts", ".tsx", ".mts", ".cts", ".js", ".mjs"} and not is_test_file(p):
                out.append(p)
    return sorted(out)


def resolve_rel(src_file: Path, spec: str, pe_set: set[Path]) -> Path | None:
    if spec.startswith("."):
        base = (src_file.parent / spec).resolve()
        candidates = [
            base,
            base.with_suffix(".ts"),
            base.with_suffix(".tsx"),
            base.with_suffix(".mts"),
            base / "index.ts",
            base / "index.tsx",
        ]
        # handle .js import pointing to .ts source
        if spec.endswith(".js") or spec.endswith(".mjs"):
            stem = base.with_suffix("")
            candidates.extend([stem.with_suffix(".ts"), stem.with_suffix(".tsx"), stem.with_suffix(".mts")])
        for c in candidates:
            if c in pe_set:
                return c
    elif "@gse/prediction-engine" in spec or "prediction-engine" in spec:
        # Attempt subpath match inside PE_SRC
        if "/src/" in spec:
            sub = spec.split("/src/", 1)[1]
        elif "prediction-engine/" in spec:
            sub = spec.split("prediction-engine/", 1)[1]
        else:
            sub = "index"
        base = (PE_SRC / sub).resolve()
        for c in (
            base,
            base.with_suffix(".ts"),
            base.with_suffix(".tsx"),
            base / "index.ts",
            PE_SRC / "index.ts",
        ):
            if c in pe_set:
                return c
    return None


def main() -> int:
    pe_files = [p.resolve() for p in iter_ts_files(PE_SRC)]
    pe_set = set(pe_files)

    consumers = {
        "apps_web": iter_ts_files(WT / "apps" / "web"),
        "workers": iter_ts_files(WT / "workers"),
        "packages_other": [p for p in iter_ts_files(WT / "packages") if PE_SRC not in p.parents],
        "scripts": iter_ts_files(WT / "scripts"),
    }

    direct_refs: dict[Path, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    internal_edges: dict[Path, set[Path]] = defaultdict(set)

    # Parse internal edges within PE_SRC
    for f in pe_files:
        txt = f.read_text(encoding="utf-8", errors="ignore")
        for m in IMPORT_RE.finditer(txt):
            spec = m.group(1) or ""
            tgt = resolve_rel(f, spec, pe_set)
            if tgt and tgt != f:
                internal_edges[f].add(tgt)

    # Parse external consumer imports into PE_SRC
    for cname, files in consumers.items():
        for f in files:
            txt = f.read_text(encoding="utf-8", errors="ignore")
            rel_caller = f.relative_to(WT).as_posix()
            for m in IMPORT_RE.finditer(txt):
                spec = m.group(1) or ""
                tgt = resolve_rel(f, spec, pe_set)
                if tgt:
                    direct_refs[tgt][cname].append(rel_caller)
                elif "prediction-engine" in spec and (PE_SRC / "index.ts") in pe_set:
                    direct_refs[(PE_SRC / "index.ts").resolve()][cname].append(rel_caller)

    # Propagate reachability from apps_web/workers/packages_other/scripts through internal_edges
    reachable_from: dict[Path, set[str]] = defaultdict(set)
    for cname in ("apps_web", "workers", "packages_other", "scripts"):
        q = deque([tgt for tgt, cmap in direct_refs.items() if cmap.get(cname)])
        visited = set(q)
        while q:
            cur = q.popleft()
            reachable_from[cur].add(cname)
            for nxt in internal_edges.get(cur, ()):
                if nxt not in visited:
                    visited.add(nxt)
                    q.append(nxt)

    # Reverse internal edges count
    in_degree: dict[Path, int] = defaultdict(int)
    for src, tgts in internal_edges.items():
        for t in tgts:
            in_degree[t] += 1

    records = []
    bucket_counts = defaultdict(int)
    for f in pe_files:
        rel = f.relative_to(WT).as_posix()
        sub = f.relative_to(PE_SRC).as_posix()
        reach = sorted(reachable_from.get(f, set()))
        loc = len(f.read_text(encoding="utf-8", errors="ignore").splitlines())
        stem = f.stem.lower()
        if any(r in reach for r in ("apps_web", "workers", "packages_other")):
            bucket = "A_WIRED_ACTIVE"
        elif "scripts" in reach:
            bucket = "C_SCRIPT_OR_OFFLINE"
        elif any(tok in stem for tok in ("legacy", "deprecated", "old", "v1", "stub", "mock")) or loc < 25:
            bucket = "D_SUPERSEDED_OR_STUB"
        else:
            bucket = "B_HIGH_SIGNAL_ORPHAN"
        bucket_counts[bucket] += 1
        records.append({
            "path": rel,
            "subpath": sub,
            "loc": loc,
            "bucket": bucket,
            "reachable_from": reach,
            "direct_apps_web_callers": len(direct_refs[f].get("apps_web", [])),
            "direct_scripts_callers": len(direct_refs[f].get("scripts", [])),
            "internal_in_degree": in_degree.get(f, 0),
            "internal_out_degree": len(internal_edges.get(f, set())),
        })

    # Rank Bucket B by internal_in_degree + loc
    bucket_b = sorted(
        [r for r in records if r["bucket"] == "B_HIGH_SIGNAL_ORPHAN"],
        key=lambda r: (r["internal_in_degree"], r["loc"]),
        reverse=True,
    )

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(
        json.dumps(
            {
                "generated_at": datetime.now().isoformat(),
                "total_pe_src_modules": len(pe_files),
                "bucket_counts": dict(bucket_counts),
                "top_bucket_b_orphans": bucket_b[:40],
                "modules": records,
            },
            indent=2,
            ensure_ascii=True,
        ),
        encoding="ascii",
    )

    lines = [
        "# Monorepo Wiring Closure Report (2026-12-02)",
        "",
        f"Generated: `{datetime.now().strftime('%Y-%m-%d %H:%M:%S CST')}`",
        f"Audited Root: `packages/prediction-engine/src/` (non-test TS/JS modules: **{len(pe_files)}**)",
        "",
        "## Bucket Summary",
        f"- `A_WIRED_ACTIVE` (reachable from `apps/web`, `workers/`, or sibling `packages/`): **{bucket_counts['A_WIRED_ACTIVE']}**",
        f"- `B_HIGH_SIGNAL_ORPHAN` (substantive module, zero consumer reachability): **{bucket_counts['B_HIGH_SIGNAL_ORPHAN']}**",
        f"- `C_SCRIPT_OR_OFFLINE` (reachable only from `scripts/` offline/CLI runners): **{bucket_counts['C_SCRIPT_OR_OFFLINE']}**",
        f"- `D_SUPERSEDED_OR_STUB` (legacy/deprecated/small stub `<25 LOC`): **{bucket_counts['D_SUPERSEDED_OR_STUB']}**",
        "",
        "## Top 30 Bucket B High-Signal Unwired Modules",
        "| Module (`packages/prediction-engine/src/...`) | LOC | Internal In-Degree | Notes |",
        "|---|---:|---:|---|",
    ]
    for r in bucket_b[:30]:
        lines.append(f"| `{sanitize_ascii(r['subpath'])}` | {r['loc']} | {r['internal_in_degree']} | Unreachable from web/workers/scripts |")
    lines.extend([
        "",
        "## Closure Actions Triggered in Wave 3",
        "1. Wire canonical zero-bookmaker `shadow4_logit_equal` fusion + Venn-ABERS epistemic `prob_se` -> Baker-McHale Kelly + `weathernext-physics-bridge` Open-Meteo adapter into `packages/prediction-engine/src/nfl/omega-v56-shadow4-fusion.ts` and export cleanly.",
        "2. Verify with native `tsx --test` tests so all invariants are enforced without relying on external DBs.",
        "",
    ])
    OUT_MD.write_text(sanitize_ascii("\n".join(lines)), encoding="ascii")
    print("Audited modules:", len(pe_files), dict(bucket_counts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
