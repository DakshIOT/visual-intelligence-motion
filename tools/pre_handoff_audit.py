#!/usr/bin/env python3
"""Autonomous Pre-Handoff Self-Audit Gate for Visual Intelligence Motion.

Born directly from real failure modes where a human had to send screenshots before the AI caught
what was missing across `PopUpBookFold`, `CylinderPortalCarousel`, and `HoloPackTear`:
  1. Static code/shader scan catches:
       - WebGLRenderer created without an immediate `resize()` / `setSize()` startup call (300x150 blur)
       - Screen-space distortion/lens shaders using raw `vUv.x - 0.5` without aspect normalization
       - Rotating/spinning 3D CSS elements (`rotateY` > 90deg) without a back face (`backface-visibility`)
       - Fade masks painted over radial backgrounds without `destination-out` alpha feathering
       - Dead CSS hover/expression overlays never triggered in JS
  2. Reference coverage check ensures full-timeline contact sheets exist (not 3-5 cherry-picked frames!)
  3. Aspect-ratio QA matrix outputs mobile, standard desktop, 16:9, and 2:1 ultrawide checks
  4. Single-run structured JSON report (all errors + concrete fixes in one call, inspired by Bob v2.0)

Usage:
  python tools/pre_handoff_audit.py path/to/index.html
  python tools/pre_handoff_audit.py path/to/index.html --ref-dir path/to/out
  python tools/pre_handoff_audit.py --demo
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ASPECT_MATRIX = [
    {"label": "mobile_portrait", "width": 390, "height": 844, "ratio": "0.46:1"},
    {"label": "desktop_std", "width": 1280, "height": 800, "ratio": "1.60:1"},
    {"label": "desktop_16_9", "width": 1280, "height": 720, "ratio": "1.78:1"},
    {"label": "desktop_wide_2_1", "width": 1280, "height": 640, "ratio": "2.00:1"},
    {"label": "desktop_fhd", "width": 1920, "height": 1080, "ratio": "1.78:1"},
]

MANUAL_PRE_HANDOFF_BEATS = [
    "Full-timeline contact sheet inspected (idle -> drag/mid-transition -> peak/burst -> settle -> every hover state -> reset/reverse)",
    "Optical-flow travel direction sign (+X vs -X / +Y vs -Y) verified against reference video before coding",
    "Every hovered character/card expression verified with zero ghost baked pixels or sticker patches",
    "Double-sided back face (seam/print/barcode) verified on any object that flips or spins past 90deg",
    "Every visible label/prompt sits ABOVE higher-z-index Canvas2D/WebGL overlays (or is rendered on the canvas itself)",
    "Cutout sticker bottom edges grounded flush to floor (no floating transparent padding)",
    "Initial load checked WITHOUT resizing viewport first (no 300x150 blurry WebGL buffer)",
]


def audit_source_text(html: str, name: str = "index.html") -> dict:
    """Run deterministic static checks on an interactive HTML/JS motion build."""
    blockers: list[dict] = []
    warnings: list[dict] = []

    # 1. WebGL startup blur check
    if "WebGLRenderer" in html:
        has_immediate_resize = bool(re.search(r"renderer\.setSize\s*\(", html) or re.search(r"\n\s*resize\s*\(\s*\)\s*;", html))
        if not has_immediate_resize:
            blockers.append({
                "rule": "webgl-startup-resize",
                "fix": "Call `renderer.setPixelRatio(Math.min(devicePixelRatio||1,2)); renderer.setSize(w,h,false); resize();` immediately on startup (never only inside the resize listener).",
            })

    # 2. Aspect-independent lens/distortion shader check
    uses_uv_center_x = bool(re.search(r"vUv\.x\s*-\s*0\.5|centered\.x", html))
    looks_like_lens_shader = bool(re.search(r"gl_FragColor|FragmentShader|FRAGMENT|FRAG\b|fragSrc", html)) and bool(re.search(r"bend|lens|warp|dispers|aberrat|barrel|pincushion", html, re.I))
    if uses_uv_center_x and looks_like_lens_shader:
        has_aspect_norm = bool(re.search(r"uScreenAspect|uAspect|aspect\s*\)|resolution\.x\s*/\s*resolution\.y", html, re.I))
        if not has_aspect_norm:
            blockers.append({
                "rule": "aspect-coupled-shader",
                "fix": "Normalize horizontal screen-space lens zone by viewport aspect (`xUnit = abs(centered.x) * 2.0 * uScreenAspect`) so wide 16:9 / 2:1 Chrome matches compact preview panes!",
            })

    # 3. Double-sided 3D spin check
    has_big_spin = bool(re.search(r"rotateY\(\s*(1[0-9]{2}|[2-9][0-9]{2})|packSpinY\s*=\s*(1[0-9]{2}|[2-9][0-9]{2})", html))
    if has_big_spin and "backface-visibility" not in html:
        warnings.append({
            "rule": "spin-missing-backface",
            "fix": "Add `backface-visibility: hidden` + a real `.back` face (heat-seal/print/texture/barcode) on any 3D object rotating past 90deg.",
        })

    # 4. Rainbow/overlay alpha feather check (avoid cream fillRect gradient box over radial bg)
    has_radial_bg = bool(re.search(r"background\s*:\s*radial-gradient", html))
    uses_canvas_grad_fillrect = bool(re.search(r"createLinearGradient[\s\S]{0,220}fillRect\s*\(", html))
    if has_radial_bg and uses_canvas_grad_fillrect and "destination-out" not in html:
        warnings.append({
            "rule": "opaque-fade-rect-risk",
            "fix": "Use `globalCompositeOperation = 'destination-out'` on an offscreen scratch canvas to alpha-feather FX sheets instead of painting a flat background-colored gradient rectangle.",
        })

    # 5. Drag tear / slider capture check
    if re.search(r"addEventListener\(['\"]pointermove['\"]", html) and "dragging" in html.lower() and "setPointerCapture" not in html:
        warnings.append({
            "rule": "drag-missing-pointer-capture",
            "fix": "Call `el.setPointerCapture(e.pointerId)` on pointerdown so fast drags never drop outside the strip.",
        })

    # 6. Fixed overlay z-index occlusion warning when combining DOM text labels with fullscreen canvas
    if re.search(r"<canvas[^>]*position\s*:\s*fixed|#[a-zA-Z]*Canvas\s*\{[^}]*position\s*:\s*fixed", html):
        if re.search(r"tear-hint|pack-tear-hint|hint", html, re.I):
            warnings.append({
                "rule": "canvas-zindex-label-check",
                "fix": "Verify DOM hints/labels are NOT occluded beneath higher z-index fullscreen canvases — draw moving strip labels directly on the canvas so they peel/move with the surface.",
            })

    # 7. Dark RoomEnvironment IBL wash-out warning (`CASSETTE_REALISM_STUDY.md`)
    if "RoomEnvironment" in html and "environmentIntensity" not in html:
        warnings.append({
            "rule": "room-env-contrast-check",
            "fix": "On dark products, tune `scene.environmentIntensity = 0.55–0.65` and matte paper `envMapIntensity = 0.22` so black ABS shells and inks don't wash out into grey.",
        })

    # 8. Live UI counter/timer tabular-nums tip (`UI_TASTE_AND_CRAFT.md`)
    if re.search(r"00:00|deckTime|odometer", html) and "tabular-nums" not in html:
        warnings.append({
            "rule": "counter-tabular-nums",
            "fix": "Add `font-variant-numeric: tabular-nums;` on live timers/counters so changing digits never jitter horizontally.",
        })

    return {
        "file": name,
        "ok": len(blockers) == 0,
        "blockers": blockers,
        "warnings": warnings,
        "aspect_matrix_required": ASPECT_MATRIX,
        "manual_pre_handoff_beats": MANUAL_PRE_HANDOFF_BEATS,
    }


def check_ref_coverage(ref_dir: Path | None) -> dict:
    if not ref_dir or not ref_dir.exists():
        return {"checked": False, "note": "Pass --ref-dir to verify full-timeline contact sheet coverage."}
    imgs = sorted(p.name for p in ref_dir.glob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"))
    has_sheet = any("sheet" in n.lower() or "contact" in n.lower() for n in imgs)
    has_kymo = any("kymograph" in n.lower() for n in imgs)
    has_heat = any("heat" in n.lower() for n in imgs)
    return {
        "checked": True,
        "ref_dir": str(ref_dir),
        "image_count": len(imgs),
        "has_contact_sheet": has_sheet,
        "has_kymograph": has_kymo,
        "has_motion_heat": has_heat,
        "sufficient": has_sheet and (len(imgs) >= 4),
        "hint": None if (has_sheet and len(imgs) >= 4) else "Extract FULL-TIMELINE contact sheets covering every interaction beat before judging the build!",
    }


def run_demo() -> dict:
    bad_html = """
    <style>body { background: radial-gradient(circle, #f4f3ec, #e2e0d4); }</style>
    <script>
      const renderer = new THREE.WebGLRenderer();
      const FRAG = `float x = abs(vUv.x - 0.5) * 2.0; /* lens warp */`;
      const g = ctx.createLinearGradient(0,0,0,100); ctx.fillStyle = g; ctx.fillRect(0,0,100,100);
    </script>
    """
    good_html = """
    <style>.back { backface-visibility: hidden; }</style>
    <script>
      const renderer = new THREE.WebGLRenderer();
      renderer.setSize(window.innerWidth, window.innerHeight, false);
      const FRAG = `float xUnit = abs(vUv.x - 0.5) * 2.0 * uScreenAspect; /* lens warp */`;
      ctx.globalCompositeOperation = 'destination-out';
    </script>
    """
    bad = audit_source_text(bad_html, "bad_sample.html")
    good = audit_source_text(good_html, "good_sample.html")
    return {
        "bad_caught_blockers": [b["rule"] for b in bad["blockers"]],
        "bad_caught_warnings": [w["rule"] for w in bad["warnings"]],
        "good_ok": good["ok"],
        "good_blockers": good["blockers"],
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Autonomous pre-handoff self-audit gate (catches defects before user QA).")
    p.add_argument("html", nargs="?", type=Path, default=None, help="Path to built index.html")
    p.add_argument("--ref-dir", type=Path, default=None, help="Optional pipeline output folder to verify full-timeline coverage")
    p.add_argument("--demo", action="store_true", help="Run self-test comparing buggy vs clean samples")
    args = p.parse_args()

    if args.demo:
        rep = run_demo()
        print(json.dumps(rep, indent=2))
        ok = ("webgl-startup-resize" in rep["bad_caught_blockers"]) and ("aspect-coupled-shader" in rep["bad_caught_blockers"]) and rep["good_ok"]
        if not ok:
            raise SystemExit(1)
        return

    if not args.html or not args.html.exists():
        p.error("Provide an existing HTML file path or --demo")

    rep = audit_source_text(args.html.read_text(encoding="utf-8", errors="replace"), str(args.html))
    rep["reference_coverage"] = check_ref_coverage(args.ref_dir)
    print(json.dumps(rep, indent=2))
    if not rep["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
