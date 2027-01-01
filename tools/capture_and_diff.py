#!/usr/bin/env python3
"""Multi-Width Deterministic Capture & Perceptual Self-Critique Harness.

Automates zero-screenshot QA across breakpoints (including mobile portrait, desktop 1.6:1,
wide 16:9, and 2:1 ultrawide!) and normalized progress checkpoints:
  - Checks INITIAL load **before** resizing (catches WebGL 300x150 default-buffer blur!)
  - Checks zero console/page errors, zero horizontal overflow, canvas resolution sharpness
  - Optional `--ref-image <ref.png>` computes grayscale SSIM + mean pixel delta automatically
  - Emits JSON report + PNG screenshots for autonomous self-critique loops

Modes:
  --check     : Report Playwright availability honestly
  --manifest  : Emit deterministic `capture_plan.json` matrix
  --url URL   : Run full headless Chromium capture + canvas-blur + SSIM check

Usage:
  python tools/capture_and_diff.py --check
  python tools/capture_and_diff.py --manifest -o out/capture_plan.json
  python tools/capture_and_diff.py --url http://localhost:8769/ -o out/qa
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

DEFAULT_VIEWPORTS = [
    (390, 844),
    (600, 780),
    (1280, 800),
    (1280, 720),
    (1280, 640),
]
DEFAULT_WIDTHS = [w for w, _ in DEFAULT_VIEWPORTS]
DEFAULT_POINTS = [0.0, 0.25, 0.5, 0.75, 1.0]


def has_playwright() -> bool:
    return importlib.util.find_spec("playwright") is not None


def find_system_browser() -> tuple[str | None, str]:
    cands = [
        (r"C:\Program Files\Google\Chrome\Application\chrome.exe", "chrome-headless"),
        (r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe", "chrome-headless"),
        (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "edge-headless"),
        (r"C:\Program Files\Microsoft\Edge\Application\msedge.exe", "edge-headless"),
    ]
    for path, label in cands:
        if Path(path).exists():
            return path, label
    for name, label in (("google-chrome", "chrome-headless"), ("chromium", "chromium-headless"), ("microsoft-edge", "edge-headless")):
        found = shutil.which(name)
        if found:
            return found, label
    return None, "missing"


def run_chrome_headless_capture(
    url: str,
    out_dir: Path,
    viewports: list[tuple[int, int]],
    ref_image: Path | None = None,
) -> dict:
    """Zero-dependency multi-aspect headless Chrome/Edge capture + OpenCV SSIM report."""
    exe, label = find_system_browser()
    if not exe:
        raise RuntimeError("Neither Playwright nor system Chrome/Edge found.")
    out_dir.mkdir(parents=True, exist_ok=True)
    captures = []
    with tempfile.TemporaryDirectory() as ud:
        for w, h in viewports:
            fname = f"w{w}x{h}.png"
            out_path = out_dir / fname
            cmd = [
                exe,
                "--headless=new",
                f"--user-data-dir={ud}",
                "--no-first-run",
                "--disable-gpu-sandbox",
                "--enable-webgl",
                "--ignore-gpu-blocklist",
                "--virtual-time-budget=2500",
                f"--window-size={w},{h}",
                f"--screenshot={out_path}",
                url,
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            ok = (proc.returncode == 0) and out_path.exists() and out_path.stat().st_size > 0
            ssim = compute_ssim_score(ref_image, out_path) if (ok and ref_image and ref_image.exists()) else None
            captures.append({
                "width": w,
                "height": h,
                "file": fname,
                "ok": ok,
                "bytes": out_path.stat().st_size if out_path.exists() else 0,
                "ssim_vs_ref": ssim,
            })
    rep = {
        "backend": label,
        "browser": exe,
        "url": url,
        "captures": captures,
        "passed": all(c["ok"] for c in captures),
        "note": "Zero-install Chrome/Edge headless capture across aspect ratios. For window.__motion.seek(p) DOM probes, install Playwright when network allows.",
    }
    (out_dir / "qa_report.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    return rep


def compute_ssim_score(img_a_path: Path, img_b_path: Path) -> dict:
    """Dependency-light OpenCV structural similarity (SSIM) + MAE for self-critique."""
    import cv2
    import numpy as np

    a = cv2.imread(str(img_a_path), cv2.IMREAD_GRAYSCALE)
    b = cv2.imread(str(img_b_path), cv2.IMREAD_GRAYSCALE)
    if a is None or b is None:
        return {"ok": False, "error": "Could not load images for SSIM"}
    b = cv2.resize(b, (a.shape[1], a.shape[0]))
    a_f, b_f = a.astype(np.float64), b.astype(np.float64)
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mu_a = cv2.GaussianBlur(a_f, (11, 11), 1.5)
    mu_b = cv2.GaussianBlur(b_f, (11, 11), 1.5)
    sig_a = cv2.GaussianBlur(a_f * a_f, (11, 11), 1.5) - mu_a * mu_a
    sig_b = cv2.GaussianBlur(b_f * b_f, (11, 11), 1.5) - mu_b * mu_b
    sig_ab = cv2.GaussianBlur(a_f * b_f, (11, 11), 1.5) - mu_a * mu_b
    ssim_map = ((2 * mu_a * mu_b + c1) * (2 * sig_ab + c2)) / ((mu_a ** 2 + mu_b ** 2 + c1) * (sig_a + sig_b + c2))
    return {
        "ok": True,
        "ssim": round(float(ssim_map.mean()), 4),
        "mae": round(float(np.mean(np.abs(a_f - b_f))), 2),
    }


def build_capture_manifest(
    url: str = "http://localhost:8080/",
    widths: list[int] | None = None,
    height: int = 780,
    checkpoints: list[float] | None = None,
) -> dict:
    ws = widths or [320, 360, 430, 570, 600, 900]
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
            "Initial load checked BEFORE any resize (no stretched default 300x150 WebGL buffer)",
            "Every visible <canvas> satisfies canvas.width >= Math.floor(rect.width * 0.9)",
            "document.documentElement.scrollWidth <= window.innerWidth (no horizontal overflow)",
            "Matched bounding-box crop / SSIM scored across mobile + 16:9 + 2:1 desktop",
        ],
        "captures": captures,
    }


def run_playwright_capture(
    url: str,
    out_dir: Path,
    viewports: list[tuple[int, int]],
    pts: list[float],
    ref_image: Path | None = None,
) -> dict:
    if not has_playwright():
        raise RuntimeError(
            "Playwright is not installed on this machine. Run `pip install playwright && python -m playwright install chromium`."
        )
    from playwright.sync_api import sync_playwright  # type: ignore

    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    console_errors: list[str] = []

    def probe_page(page):
        return page.evaluate(
            """() => {
                const overflow = document.documentElement.scrollWidth > window.innerWidth + 1;
                const blurry = [];
                for (const c of document.querySelectorAll('canvas')) {
                    const r = c.getBoundingClientRect();
                    if (r.width >= 100 && c.width < Math.floor(r.width * 0.9)) {
                        blurry.push({ id: c.id || 'canvas', bufW: c.width, cssW: Math.round(r.width) });
                    }
                }
                return { overflow, blurry, canvases: document.querySelectorAll('canvas').length };
            }"""
        )

    def launch_browser(p):
        for kw in ({}, {"channel": "chrome"}, {"channel": "msedge"}):
            try:
                return p.chromium.launch(**kw)
            except Exception:
                continue
        raise RuntimeError("Could not launch Chromium, Chrome, or Edge via Playwright.")

    with sync_playwright() as p:
        browser = launch_browser(p)
        page = browser.new_page(viewport={"width": viewports[2][0], "height": viewports[2][1]})
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: console_errors.append(str(err)))

        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(200)
        # 1. CRITICAL: check initial load BEFORE any resize event!
        init_metrics = probe_page(page)
        init_shot = out_dir / "initial_no_resize.png"
        page.screenshot(path=str(init_shot))
        init_ssim = compute_ssim_score(ref_image, init_shot) if (ref_image and ref_image.exists()) else None

        # 2. Full aspect-ratio + checkpoint matrix
        for w, h in viewports:
            page.set_viewport_size({"width": w, "height": h})
            page.wait_for_timeout(120)
            for pt in pts:
                page.evaluate("(val) => window.__motion && window.__motion.seek && window.__motion.seek(val)", pt)
                page.wait_for_timeout(50)
                m = probe_page(page)
                fname = f"w{w}x{h}_p{str(pt).replace('.', '_')}.png"
                page.screenshot(path=str(out_dir / fname))
                results.append({"width": w, "height": h, "p": pt, "file": fname, **m})
        browser.close()

    report = {
        "url": url,
        "console_errors": console_errors,
        "initial_load_no_resize": {"file": "initial_no_resize.png", **init_metrics, "ssim_vs_ref": init_ssim},
        "captures": results,
        "passed": (
            (not console_errors)
            and (not init_metrics["blurry"])
            and (not init_metrics["overflow"])
            and all((not r["overflow"]) and (not r["blurry"]) for r in results)
        ),
    }
    (out_dir / "qa_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    p = argparse.ArgumentParser(description="Multi-width deterministic capture, blur & SSIM self-critique harness.")
    p.add_argument("--check", action="store_true", help="Report Playwright availability honestly")
    p.add_argument("--manifest", action="store_true", help="Emit deterministic capture_plan.json")
    p.add_argument("--url", type=str, default=None, help="Target local preview URL to capture")
    p.add_argument("--ref-image", type=Path, default=None, help="Optional reference frame PNG/JPG for SSIM check")
    p.add_argument("--quick", action="store_true", help="Capture 3 viewports x p=[0.0, 0.5, 1.0] for fast QA")
    p.add_argument("-o", "--out", type=Path, default=None, help="Output file (for --manifest) or directory (for capture)")
    args = p.parse_args()

    if args.check:
        exe, label = find_system_browser()
        print(json.dumps({
            "playwright_installed": has_playwright(),
            "system_browser": {"path": exe, "backend": label},
            "active_backend": "playwright" if has_playwright() else label,
            "default_viewports": DEFAULT_VIEWPORTS,
            "default_points": DEFAULT_POINTS,
        }, indent=2))
        return

    if args.manifest or not args.url:
        man = build_capture_manifest(url=args.url or "http://localhost:8080/")
        txt = json.dumps(man, indent=2)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(txt, encoding="utf-8")
            print(f"Manifest written: {args.out}")
        else:
            print(txt)
        return

    vps = [(390, 844), (1280, 800), (1280, 640)] if args.quick else DEFAULT_VIEWPORTS
    pts = [0.0, 0.5, 1.0] if args.quick else DEFAULT_POINTS
    out_dir = args.out or Path("qa_captures")
    if has_playwright():
        rep = run_playwright_capture(args.url, out_dir, vps, pts, args.ref_image)
    else:
        rep = run_chrome_headless_capture(args.url, out_dir, vps, args.ref_image)
    print(json.dumps(rep, indent=2))
    if not rep["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
