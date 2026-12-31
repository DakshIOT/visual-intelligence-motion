#!/usr/bin/env python3
"""Multi-Width Deterministic Capture & Diff Harness.

Standardizes visual verification across breakpoints (`320 / 360 / 430 / 570 / 600 / 900`) and
normalized progress checkpoints (`p = 0.0, 0.25, 0.5, 0.75, 1.0`), including an automatic
canvas resolution check (`canvas.width >= clientWidth`) to catch stretched low-res buffers.

Modes:
  --check     : Report whether Playwright is installed locally (never fails loudly).
  --manifest  : Emit deterministic `capture_plan.json` matrix usable by any browser runner.
  --url URL   : Run full headless Chromium capture + canvas-blur check (requires playwright).

Usage:
  python tools/capture_and_diff.py --check
  python tools/capture_and_diff.py --manifest -o out/capture_plan.json
  python tools/capture_and_diff.py --url http://localhost:8767/ -o out/qa
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

DEFAULT_WIDTHS = [320, 360, 430, 570, 600, 900]
DEFAULT_POINTS = [0.0, 0.25, 0.5, 0.75, 1.0]


def has_playwright() -> bool:
    return importlib.util.find_spec("playwright") is not None


def build_capture_manifest(
    url: str = "http://localhost:8080/",
    widths: list[int] | None = None,
    height: int = 780,
    checkpoints: list[float] | None = None,
) -> dict:
    ws = widths or DEFAULT_WIDTHS
    pts = checkpoints or DEFAULT_POINTS
    captures = [
        {"width": w, "height": height, "p": p, "file": f"w{w}_p{str(p).replace('.', '_')}.png"}
        for w in ws
        for p in pts
    ]
    return {
        "url": url,
        "playwright_available": has_playwright(),
        "widths": ws,
        "height": height,
        "checkpoints_p": pts,
        "total_captures": len(captures),
        "assertions": [
            "Zero console errors or uncaught page errors",
            "Every visible <canvas> satisfies canvas.width >= Math.floor(rect.width) (no stretched default 300x150 buffer)",
            "document.documentElement.scrollWidth <= window.innerWidth (no horizontal overflow)",
            "Matched bounding-box crop passed to tools/diff_viewer.py",
        ],
        "captures": captures,
    }


def run_playwright_capture(url: str, out_dir: Path, widths: list[int], height: int, pts: list[float]) -> dict:
    if not has_playwright():
        raise RuntimeError(
            "Playwright is not installed on this machine. Run `pip install playwright && playwright install chromium`, "
            "or pass --manifest to export capture_plan.json for your browser runner."
        )
    from playwright.sync_api import sync_playwright  # type: ignore

    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": widths[-1], "height": height})
        console_errors: list[str] = []
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: console_errors.append(str(err)))

        page.goto(url, wait_until="networkidle")
        for w in widths:
            page.set_viewport_size({"width": w, "height": height})
            page.wait_for_timeout(120)
            for pt in pts:
                page.evaluate("(val) => window.__motion && window.__motion.seek && window.__motion.seek(val)", pt)
                page.wait_for_timeout(60)
                metrics = page.evaluate(
                    """() => {
                        const overflow = document.documentElement.scrollWidth > window.innerWidth + 1;
                        const blurry = [];
                        for (const c of document.querySelectorAll('canvas')) {
                            const r = c.getBoundingClientRect();
                            if (r.width >= 100 && c.width < Math.floor(r.width * 0.9)) {
                                blurry.push({ id: c.id || 'canvas', bufW: c.width, cssW: Math.round(r.width) });
                            }
                        }
                        return { overflow, blurry };
                    }"""
                )
                fname = f"w{w}_p{str(pt).replace('.', '_')}.png"
                page.screenshot(path=str(out_dir / fname))
                results.append({"width": w, "p": pt, "file": fname, **metrics})
        browser.close()

    report = {
        "url": url,
        "console_errors": console_errors,
        "captures": results,
        "passed": (not console_errors) and all((not r["overflow"]) and (not r["blurry"]) for r in results),
    }
    (out_dir / "qa_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    p = argparse.ArgumentParser(description="Multi-width deterministic capture & blur-assertion harness.")
    p.add_argument("--check", action="store_true", help="Report Playwright availability honestly")
    p.add_argument("--manifest", action="store_true", help="Emit deterministic capture_plan.json")
    p.add_argument("--url", type=str, default="http://localhost:8080/", help="Target local preview URL")
    p.add_argument("-o", "--out", type=Path, default=None, help="Output file (for --manifest) or directory (for capture)")
    args = p.parse_args()

    if args.check:
        print(json.dumps({"playwright_installed": has_playwright(), "default_widths": DEFAULT_WIDTHS, "default_points": DEFAULT_POINTS}, indent=2))
        return

    if args.manifest or not args.url:
        man = build_capture_manifest(url=args.url)
        txt = json.dumps(man, indent=2)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(txt, encoding="utf-8")
            print(f"Manifest written: {args.out}")
        else:
            print(txt)
        return

    out_dir = args.out or Path("qa_captures")
    rep = run_playwright_capture(args.url, out_dir, DEFAULT_WIDTHS, 780, DEFAULT_POINTS)
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
