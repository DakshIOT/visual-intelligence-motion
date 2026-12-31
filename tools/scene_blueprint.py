#!/usr/bin/env python3
"""Procedural Motion Blueprint Exporter (`motion_blueprint.json`).

Compiles all measured perception, camera decomposition, shot boundaries, closed-form spring/bezier
parameters, sampled normalized keyframes, tokens, engine bindings, language/stack selection, and
asset strategy into one clean, deterministic JSON blueprint ready for ANY runtime (React/TS,
Three.js, GSAP, Canvas2D, SwiftUI, Compose, Flutter, Rust/WASM).

Usage:
  python tools/scene_blueprint.py --demo
  python tools/scene_blueprint.py --telemetry out/telemetry.json --fit out/fit_report.json -o out/motion_blueprint.json
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


def sample_closed_form_spring(k: float, c: float, steps: int = 11, duration_s: float | None = None) -> list[dict]:
    """Evaluate exact closed-form damped harmonic step response x(t) for m=1 at normalized intervals."""
    wn = math.sqrt(max(k, 1e-6))
    zeta = c / (2.0 * wn)
    ts = duration_s if duration_s and duration_s > 0 else max(0.3, min(1.5, 4.2 / max(zeta * wn, 1e-3)))

    samples = []
    for i in range(steps):
        u = i / max(1, steps - 1)
        t = u * ts
        if zeta < 0.999:
            wd = wn * math.sqrt(1.0 - zeta * zeta)
            val = 1.0 - math.exp(-zeta * wn * t) * (
                math.cos(wd * t) + (zeta / math.sqrt(1.0 - zeta * zeta)) * math.sin(wd * t)
            )
        elif abs(zeta - 1.0) <= 0.001:
            val = 1.0 - math.exp(-wn * t) * (1.0 + wn * t)
        else:
            s = math.sqrt(zeta * zeta - 1.0)
            r1 = -wn * (zeta - s)
            r2 = -wn * (zeta + s)
            val = 1.0 - (r2 * math.exp(r1 * t) - r1 * math.exp(r2 * t)) / (r2 - r1)
        samples.append({"u": round(u, 3), "t_s": round(t, 4), "value": round(val, 5)})
    return samples


def build_blueprint(
    source_name: str,
    telemetry: dict,
    fit: dict | None = None,
    kin: dict | None = None,
    tokens: dict | None = None,
    engine_match: dict | None = None,
    stack_rec: dict | None = None,
    asset_plan: dict | None = None,
) -> dict:
    """Assemble deterministic `motion_blueprint.json` dictionary."""
    cam = telemetry.get("camera_motion", {})
    shots = telemetry.get("shot_analysis", {}).get("shots", [])
    cuts = telemetry.get("shot_analysis", {}).get("cuts", [])
    flow = telemetry.get("flow_field", {})

    if fit and "spring" in fit:
        sp = fit["spring"]
        k = float(sp.get("stiffness_k", 235.0))
        c = float(sp.get("damping_c", 25.0))
        settle_s = float(sp.get("settle_2pct_ms", 320.0)) / 1000.0
        keyframes = sample_closed_form_spring(k, c, steps=11, duration_s=max(settle_s * 1.15, 0.25))
        curve_block = {
            "recommended": fit.get("recommended", "spring"),
            "spring": {"mass": 1.0, "k": k, "c": c, "zeta": sp.get("zeta"), "overshoot_pct": sp.get("overshoot_pct"), "settle_ms": sp.get("settle_2pct_ms")},
            "cubic_bezier": fit.get("cubic_bezier"),
            "closed_form_keyframes": keyframes,
        }
    else:
        keyframes = sample_closed_form_spring(235.0, 25.0, steps=11, duration_s=0.4)
        curve_block = {
            "recommended": "fallback_spring",
            "spring": {"mass": 1.0, "k": 235.0, "c": 25.0, "zeta": 0.815, "note": "default fallback — verify ROI/phase manually"},
            "cubic_bezier": None,
            "closed_form_keyframes": keyframes,
        }

    is_3d_hint = bool(stack_rec and stack_rec.get("detected_signals", {}).get("is_3d"))
    camera_model = {
        "detected": cam.get("camera_vs_ui_hint", "static_camera"),
        "zoom_ratio": cam.get("zoom_ratio", 1.0),
        "pan_px": cam.get("pan_px", [0.0, 0.0]),
        "rotation_deg": cam.get("rotation_deg", 0.0),
        "perspective_skew": cam.get("perspective_skew", 0.0),
        "recommended_projection": "orthographic" if (is_3d_hint and cam.get("perspective_skew", 0.0) < 0.001) else ("perspective" if is_3d_hint else "2d"),
        "separate_from_ui": cam.get("camera_vs_ui_hint") not in ("static_camera", "local_ui_or_low_background_match", "insufficient_texture"),
    }

    return {
        "schema_version": 1,
        "source": source_name,
        "resolution": [telemetry.get("width"), telemetry.get("height")],
        "native_fps": telemetry.get("native_fps"),
        "duration_s": telemetry.get("duration_s"),
        "shot_count": len(shots) or 1,
        "shot_cuts": cuts,
        "shots": shots,
        "flow_type_hint": flow.get("motion_type_hint"),
        "camera_model": camera_model,
        "motion_curve": curve_block,
        "kinematics_smoothness": {
            "dimensionless_jerk": kin.get("dimensionless_jerk") if kin else None,
            "min_jerk_rmse": kin.get("min_jerk_rmse") if kin else None,
            "flags": kin.get("flags", []) if kin else [],
        },
        "design_tokens": {
            "start_border_hex": tokens.get("start_frame", {}).get("border_hex") if tokens else None,
            "start_center_hex": tokens.get("start_frame", {}).get("center_hex") if tokens else None,
            "mid_center_hex": tokens.get("mid_frame", {}).get("center_hex") if tokens else None,
            "scrim_estimate": tokens.get("scrim_estimate") if tokens else None,
        },
        "engine_routing": {
            "always_include": engine_match.get("always_include", "components/spring.js") if engine_match else "components/spring.js",
            "matched": [m["id"] for m in engine_match.get("matches", [])] if engine_match else [],
            "new_engine_gap": engine_match.get("new_engine_gap", False) if engine_match else False,
        },
        "stack_recommendation": {
            "target": stack_rec.get("target") if stack_rec else "web-react",
            "primary_language": stack_rec.get("primary_language") if stack_rec else None,
            "shader_language": stack_rec.get("shader_language") if stack_rec else None,
            "recommended_stack": stack_rec.get("recommended_stack") if stack_rec else None,
        },
        "asset_strategy": asset_plan.get("strategy") if asset_plan else "code-first-optional-assets",
        "qa_gates": {
            "responsive_widths_px": [320, 360, 430, 570, 600, 900],
            "seek_checkpoints_p": [0.0, 0.25, 0.5, 0.75, 1.0],
            "require_startup_canvas_resize_check": True,
            "require_zero_console_errors": True,
            "require_5_gesture_test": True,
        },
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Compile deterministic motion_blueprint.json from pipeline artifacts.")
    p.add_argument("--demo", action="store_true", help="Emit a synthetic self-check blueprint")
    p.add_argument("--telemetry", type=Path, default=None)
    p.add_argument("--fit", type=Path, default=None)
    p.add_argument("--kinematics", type=Path, default=None)
    p.add_argument("--tokens", type=Path, default=None)
    p.add_argument("-o", "--out", type=Path, default=None)
    args = p.parse_args()

    if args.demo:
        tel = {"width": 1080, "height": 1080, "native_fps": 60.0, "duration_s": 1.2, "flow_field": {"motion_type_hint": "radial_expand_zoom_or_pop"}, "camera_motion": {"camera_vs_ui_hint": "static_camera", "zoom_ratio": 1.0, "pan_px": [0.0, 0.0], "rotation_deg": 0.0, "perspective_skew": 0.0}, "shot_analysis": {"cuts": [], "shots": [{"shot": 1, "start_frame": 0, "end_frame": 71, "start_s": 0.0, "end_s": 1.1833}]}}
        fit = {"recommended": "spring", "spring": {"stiffness_k": 235.0, "damping_c": 25.0, "zeta": 0.815, "overshoot_pct": 1.2, "settle_2pct_ms": 320.0}}
        bp = build_blueprint("demo.mp4", tel, fit=fit)
        out = json.dumps(bp, indent=2)
        if args.out:
            args.out.write_text(out, encoding="utf-8")
        print(out)
        return

    if not args.telemetry or not args.telemetry.exists():
        p.error("Provide --demo or an existing --telemetry JSON path")

    def _load(path: Path | None) -> dict | None:
        return json.loads(path.read_text(encoding="utf-8")) if (path and path.exists()) else None

    bp = build_blueprint(
        str(args.telemetry.parent.name),
        _load(args.telemetry) or {},
        fit=_load(args.fit),
        kin=_load(args.kinematics),
        tokens=_load(args.tokens),
    )
    txt = json.dumps(bp, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(txt, encoding="utf-8")
        print(f"Blueprint written: {args.out}")
    else:
        print(txt)


if __name__ == "__main__":
    main()
