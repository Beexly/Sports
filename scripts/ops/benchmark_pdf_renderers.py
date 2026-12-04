"""Deterministic local renderer benchmark harness (Playwright vs optional Typst/Takumi/Satori probes)."""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any

WT = Path(__file__).resolve().parent.parent.parent
DEFAULT_HTML = WT / "reports" / "redline-briefings" / "week13" / "2026_13_DAL_SEA_redline_briefing.html"


def probe_local_engines() -> dict[str, dict[str, Any]]:
    """Report which rendering engines are genuinely installed locally without guessing benchmarks."""
    satori_pkg = WT / "node_modules" / "satori" / "package.json"
    takumi_pkg = WT / "node_modules" / "takumi" / "package.json"
    return {
        "playwright_python": {
            "installed": importlib.util.find_spec("playwright") is not None,
            "runtime": "Chromium headless",
        },
        "typst": {
            "installed": shutil.which("typst") is not None,
            "path": shutil.which("typst"),
        },
        "takumi": {
            "installed": (shutil.which("takumi") is not None) or takumi_pkg.is_file(),
            "path": shutil.which("takumi") or (str(takumi_pkg) if takumi_pkg.is_file() else None),
        },
        "satori": {
            "installed": satori_pkg.is_file(),
            "path": str(satori_pkg) if satori_pkg.is_file() else None,
        },
    }


def benchmark_playwright_html(html_path: Path, runs: int = 3) -> dict[str, Any]:
    """Measure real cold and warm HTML->PDF+PNG timings via sync_playwright."""
    if not html_path.is_file():
        return {"status": "missing_html", "html_path": str(html_path)}
    if importlib.util.find_spec("playwright") is None:
        return {"status": "not_installed_locally"}

    from playwright.sync_api import sync_playwright
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from generate_gse_redline_briefing_pdf import _launch_chromium

    timings_ms: list[float] = []
    pdf_bytes = 0
    png_bytes = 0
    scroll_h = 0

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        cold_t0 = time.perf_counter()
        with sync_playwright() as pw:
            browser = _launch_chromium(pw)
            page = browser.new_page(viewport={"width": 816, "height": 1056}, device_scale_factor=2)
            for idx in range(max(1, runs)):
                t0 = time.perf_counter()
                page.goto(html_path.resolve().as_uri(), wait_until="load")
                page.evaluate("async () => { if (document.fonts && document.fonts.ready) await document.fonts.ready; }")
                scroll_h = int(page.evaluate("() => Math.ceil(document.documentElement.scrollHeight)"))
                pdf_out = tmp_dir / f"run_{idx}.pdf"
                png_out = tmp_dir / f"run_{idx}.png"
                page.pdf(path=str(pdf_out), width="8.5in", height="11in", print_background=True)
                page.screenshot(path=str(png_out), clip={"x": 0, "y": 0, "width": 816, "height": 1056})
                elapsed = (time.perf_counter() - t0) * 1000.0
                timings_ms.append(round(elapsed, 2))
                pdf_bytes = pdf_out.stat().st_size
                png_bytes = png_out.stat().st_size
            browser.close()
        total_ms = round((time.perf_counter() - cold_t0) * 1000.0, 2)

    warm = timings_ms[1:] if len(timings_ms) > 1 else timings_ms
    return {
        "status": "measured",
        "html_file": html_path.name,
        "runs": len(timings_ms),
        "cold_total_ms": total_ms,
        "first_render_ms": timings_ms[0],
        "warm_mean_ms": round(sum(warm) / len(warm), 2),
        "run_ms": timings_ms,
        "scroll_h_px": scroll_h,
        "pdf_bytes": pdf_bytes,
        "png_bytes": png_bytes,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Benchmark installed PDF/PNG renderers cleanly")
    ap.add_argument("--html", type=Path, default=DEFAULT_HTML)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--probe-only", action="store_true")
    args = ap.parse_args(argv)

    engines = probe_local_engines()
    report: dict[str, Any] = {
        "engines": engines,
        "playwright_benchmark": (
            {"status": "skipped_probe_only"} if args.probe_only else benchmark_playwright_html(args.html, runs=args.runs)
        ),
        "typst_benchmark": {"status": "not_installed_locally"} if not engines["typst"]["installed"] else {"status": "available"},
        "takumi_benchmark": {"status": "not_installed_locally"} if not engines["takumi"]["installed"] else {"status": "available"},
        "satori_benchmark": {"status": "not_installed_locally"} if not engines["satori"]["installed"] else {"status": "available"},
    }
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
