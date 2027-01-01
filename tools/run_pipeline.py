#!/usr/bin/env python3
"""One-command Visual Intelligence Motion Pipeline -> Model-Agnostic `MOTION_BRIEF.md`.

Bridges the gap across coding models: instead of making an LLM squint at raw frames and guess
timing, springs, shaders, and micro-details, this script runs:
  1. analyze_motion.py   -> kymographs, heat, flow/div/curl/coherence, edges, contact sheet, CSV
  2. fit_motion.py       -> exact damped spring & cubic-bezier curve fit (if trajectory moves)
  3. kinematics_check.py -> velocity, accel, jerk, dimensionless jerk & Minimum-Jerk smoothness

And emits a single, self-contained `MOTION_BRIEF.md` that ANY coding model reads BEFORE coding.

Usage:
  python tools/run_pipeline.py reference.mp4 -o out/my_motion
  python tools/run_pipeline.py reference.mp4 -o out/my_motion --col cx --roi 100,80,200,200
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from engine_registry import match_engines
from stack_selector import select_stack
from asset_planner import plan_assets
from scene_blueprint import build_blueprint
from capture_and_diff import build_capture_manifest
from neural_tracker import track_cpu_lk_farneback, tracker_status


def run_step(cmd: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def format_brief(
    video: Path,
    out_dir: Path,
    telemetry: dict,
    fit: dict | None,
    kin: dict | None,
    fit_err: str | None,
    tokens: dict | None = None,
    engine_match: dict | None = None,
    stack_rec: dict | None = None,
    asset_plan: dict | None = None,
    tracks: dict | None = None,
) -> str:
    flow = telemetry.get("flow_field", {})
    cam = telemetry.get("camera_motion", {})
    shots = telemetry.get("shot_analysis", {})
    integrity = telemetry.get("frame_integrity", {})
    integrity_line = (
        f"⚠️ **Frame integrity warning:** {integrity['warning']}"
        if integrity.get("warning")
        else f"OK (active dupes: `{integrity.get('active_duplicate_frames', 0)}`, suspected VFI ratio: `{integrity.get('suspected_vfi_ratio', 0.0)}`)"
    )
    phases = telemetry.get("phases", [])
    phase_rows = "\n".join(
        f"| {i+1} | `{p['kind']}` | {p['start_s']:.3f}s | {p['end_s']:.3f}s | {p['duration_s']*1000:.0f} ms | {p['max_energy']:.3f} |"
        for i, p in enumerate(phases)
    ) or "| — | none detected | — | — | — | — |"

    if fit:
        sp = fit["spring"]
        bz = fit["cubic_bezier"]
        physics_block = f"""- **Recommended curve:** `{fit['recommended']}`
- **Spring fit (`m = 1`):** `k = {sp['stiffness_k']}`, `c = {sp['damping_c']}`, `ζ = {sp['zeta']}`, `ω_n = {sp['omega_n']}`, regime = `{sp['regime']}`, overshoot = `{sp['overshoot_pct']}%`, settle ≈ `{sp['settle_2pct_ms']} ms`, `RMSE = {sp['rmse']}`, `R² = {sp['r2']}`
- **Cubic-bezier fit:** `{bz['css']}`, duration ≈ `{bz['duration_ms']} ms`, `RMSE = {bz['rmse']}`, `R² = {bz['r2']}`"""
    else:
        physics_block = f"- Curve fit skipped / unavailable: `{fit_err or 'zero net displacement — inspect kymograph manually'}`"

    if kin:
        flags = ", ".join(f"`{f}`" for f in kin.get("flags", [])) or "none"
        kin_block = f"""- **Active window:** `{kin['active_window_s'][0]:.3f}s → {kin['active_window_s'][1]:.3f}s` (`{kin['active_duration_ms']} ms`)
- **Dimensionless jerk:** `{kin['dimensionless_jerk']}` *(closer to 0 = smoother)*
- **Minimum-Jerk RMSE:** `{kin['min_jerk_rmse']}`
- **Peak speed / accel / jerk (norm):** `{kin['peak_velocity_norm_s']}` / `{kin['peak_accel_norm_s2']}` / `{kin['peak_jerk_norm_s3']}`
- **Flags:** {flags}"""
    else:
        kin_block = "- Kinematics check unavailable (track an explicit ROI with `--roi x,y,w,h` or inspect `kymograph_yt.png` / `kymograph_xt.png`)."

    if tokens:
        sf = tokens["start_frame"]
        mf = tokens["mid_frame"]
        sc = tokens["scrim_estimate"]
        start_pal = ", ".join(f"`{c['hex']}` ({int(c['share']*100)}%)" for c in sf["palette"][:4])
        mid_pal = ", ".join(f"`{c['hex']}` ({int(c['share']*100)}%)" for c in mf["palette"][:4])
        scrim_txt = (
            f"dim detected (~`{sc['estimated_alpha']*100:.1f}%`, temp `{sc['temp_hint']}`, R−B `{sc['mid_warmth_r_minus_b']}`)"
            if sc.get("dim_detected")
            else f"no strong dim detected (luma shift `{sc.get('luma_shift', 0)}`)"
        )
        tokens_block = f"""- **Start palette:** {start_pal}
- **Mid/Open palette:** {mid_pal}
- **Border / center hex:** start `{sf['border_hex']}` / `{sf['center_hex']}` · mid `{mf['border_hex']}` / `{mf['center_hex']}`
- **Contrast span (p95−p5):** start `{sf['contrast_span']}` · mid `{mf['contrast_span']}`
- **Scrim estimate:** {scrim_txt}
- **Polish reminder:** Match web font family/weight (avoid OS fallback like `Segoe UI`), icon scale, balanced row padding, and gradient brand marks."""
    else:
        tokens_block = "- Design token extraction unavailable."

    if engine_match:
        match_lines = [f"- **Always include:** `{engine_match['always_include']}` (universal physics kernel)"]
        for m in engine_match.get("matches", []):
            feel_s = f"{m['best_feel']}/10" if m.get("best_feel") is not None else "untested"
            match_lines.append(
                f"- **`{m['file']}`** (`{m['status']}`, best feel `{feel_s}`, score `{m['score']}`) — {m['solves']}"
            )
        match_lines.append(f"- **Guidance:** {engine_match['guidance']}")
        engines_block = "\n".join(match_lines)
    else:
        engines_block = "- Engine registry lookup unavailable (run `python tools/engine_registry.py --list`)."

    if stack_rec:
        why_lines = "\n".join(f"  - {w}" for w in stack_rec.get("why", [])) or "  - Best balance of feel & speed."
        avoid_lines = "\n".join(f"  - {a}" for a in stack_rec.get("avoid", [])) or "  - none"
        stack_block = f"""- **Target app/site:** `{stack_rec['target']}`
- **Primary language:** **`{stack_rec['primary_language']}`**
- **Shader / compute layer:** `{stack_rec['shader_language']}` / `{stack_rec['compute_language']}`
- **Recommended stack:** `{stack_rec['recommended_stack']}`
- **Why:**
{why_lines}
- **Avoid:**
{avoid_lines}
- **Fallback:** {stack_rec['fallback']}"""
    else:
        stack_block = "- Stack selector unavailable (run `python tools/stack_selector.py --target web-react --motion \"...\"`)."

    if asset_plan:
        gen_items = asset_plan.get("generate_with_image_model", [])
        gen_lines = "\n".join(
            f"  - **`{g['slot']}`** ({g['aspect_ratio']}, bg: `{g['background']}`): `{g['prompt_template']}`"
            for g in gen_items
        ) or "  - None required (code-only / vector-first)."
        vec_lines = "\n".join(f"  - {v}" for v in asset_plan.get("use_vector_icons", [])) or "  - Standard UI icons as needed."
        code_lines = "\n".join(f"  - {c}" for c in asset_plan.get("keep_strictly_in_code", []))
        asset_block = f"""- **Strategy:** **`{asset_plan['strategy']}`**
- **Generate with image model:**
{gen_lines}
- **Use crisp SVG/vector icons:**
{vec_lines}
- **Keep strictly in code (No-Doubling Law):**
{code_lines}
- **Fallback (if no image tool):** {asset_plan['fallback_if_no_image_model']}
- **3D / CAD Open-Source Backends (`v18`):**
  - Transparent RGBA 3D glass/metal sprites & animated physics `.glb` (`drop`/`hinge`/`cloth`/`soft`): `python tools/bob_bridge.py --status` (`bob 2.0`, MIT)
  - Precision B-rep CAD / watertight `lint` / SVG blueprint: `python tools/sculta_bridge.py --status` (MIT, WASM ready)
  - Constrained local-model blueprint grammar: `grammar/motion_blueprint.gbnf` · on-demand specs: `python tools/engine_registry.py --topic <name>`
  - Dense point tracking (CoTracker3/SEA-RAFT GPU bridge + CPU LK fallback): `python tools/neural_tracker.py --status`
  - HTML -> MP4 export (HyperFrames Apache-2.0 CLI + local ffmpeg): `python tools/hyperframes_bridge.py --status`
  - Compiled zero-dependency Rust/WASM physics core (`9.8 KB`): `rust/vim-physics/pkg/vim_physics.wasm`
  - UI Taste, Anti-Slop & 5-round tolerance loop: `research/UI_TASTE_AND_CRAFT.md`"""
    else:
        asset_block = "- Asset planner unavailable (run `python tools/asset_planner.py --motion \"...\"`)."

    return f"""# MOTION BRIEF — `{video.name}`

> Read this brief **before writing a single line of animation code.** It replaces guesswork with measured telemetry, physics, and mandatory feel checklists.

## 1. Honest Measurement Summary
- **Source:** `{video}` ({telemetry['width']}×{telemetry['height']}, `{telemetry['native_fps']} fps` native, `{telemetry['frames_analyzed']}` frames analyzed over `{telemetry['duration_s']}s`)
- **Sampling note:** {telemetry['sampling_note']}
- **Frame integrity check:** {integrity_line}
- **Peak motion:** frame `{telemetry['peak_motion_frame']}` (`{telemetry['peak_motion_s']}s`), peak energy `{telemetry['peak_energy']}`

## 2. Inspect These Visuals First
1. `kymograph_yt.png` & `kymograph_xt.png` — read easing, overshoot, stagger & lip growth directly from pixel curves.
2. `contact_sheet.png` — verify anchors, icons, badges, z-order & zoom/scroll separation.
3. `motion_heat.png` & `motion_heat_3frame.png` — confirm exactly *where* motion lives (`3frame` suppresses vacated-hole trails).
4. `flow_peak.png`, `flow_divergence.png`, `flow_curl.png` — confirm expansion vs. spin/tilt vs. translation.
5. `edges_start.png`, `edges_peak.png`, `edges_end.png` — lock silhouettes, radii & notches before shading.

## 3. Flow-Field Physics
- **Motion type hint:** `{flow.get('motion_type_hint', 'n/a')}`
- **Direction coherence [0..1]:** `{flow.get('direction_coherence', 'n/a')}` *(~1.0 = rigid translation; low = expand/swirl/scatter)*
- **Mean |divergence| / |curl|:** `{flow.get('mean_abs_divergence', 'n/a')}` / `{flow.get('mean_abs_curl', 'n/a')}`
- **Mean / max speed (px/frame):** `{flow.get('mean_speed_px_frame', 'n/a')}` / `{flow.get('max_speed_px_frame', 'n/a')}`
- **Camera vs. UI separation:** `{cam.get('camera_vs_ui_hint', 'n/a')}` (zoom `{cam.get('zoom_ratio', 1.0)}×`, pan `{cam.get('pan_px', [0, 0])} px`, rot `{cam.get('rotation_deg', 0)}°`, skew `{cam.get('perspective_skew', 0)}`)
- **Shot cuts detected:** `{len(shots.get('cuts', []))}` cut(s) across `{len(shots.get('shots', [])) or 1}` shot(s)
- **Dense point tracks:** {f"`{tracks['backend']}` · `{tracks['grid_points']}` pts · survived `{tracks['survived_ratio']*100:.0f}%` · peak `{tracks['peak_mean_speed_px_frame']} px/frame` (`tracks.json`)" if tracks else "unavailable"}

## 4. Detected Phase Timeline
| # | Kind | Start | End | Duration | Max Energy |
|---|---|---|---|---|---|
{phase_rows}

## 5. Fitted Physics & Smoothness
{physics_block}
{kin_block}

## 6. Design & Polish Tokens (auto-extracted)
{tokens_block}

## 7. Recommended Feel Engines (self-evolving `components/registry.json`)
{engines_block}

## 8. Recommended Language & Stack (`tools/stack_selector.py`)
{stack_block}

## 9. Hybrid Asset Plan (`tools/asset_planner.py`)
{asset_block}

## 10. Mandatory Build Checklist (Do Not Skip)
- [ ] **Assets:** If reference is photographic, generate fresh photographic assets (flat front-on, exact text, stated aspect ratio) — never substitute illustrated SVG/CSS shapes.
- [ ] **Clean backgrounds:** Strip animated parts (blades, trucks, numbers, overlays) from generated backgrounds so code owns everything that moves. Visually verify every generated image before wiring in.
- [ ] **Micro-material triad:** Physical flips/cards MUST include **(a) curved fold/bend**, **(b) angle-driven glare & raking light (never time-driven)**, and **(c) lift/overlap-driven dynamic shadows**.
- [ ] **Single progress `p`:** Drive coupled elements (headline, crossfade, glare, shadow, labels) from **one live spring progress `p`** so reverse order is exact and labels never contradict mid-motion state.
- [ ] **Material particles:** Values embedded in grass/sand/snow must be rendered as particles of that material (weak spring-home + pointer repel + velocity fling), never flat text overlays.
- [ ] **Renderer by physics:** Pick Three.js/GLSL (3D fold/particles), GSAP (master timeline + `window.__motion.seek(t)`), Motion (spring UI), Canvas2D (light overlays), `ply2d` (2.5D sprites), or CSS (simple transforms). Always include graceful fallbacks.
- [ ] **Interactive laws:** Preserve live velocity on mid-flight interrupt; use momentum projection for flicks and rubber-banding at limits.
- [ ] **UI taste & anti-slop pass:** Follow `research/UI_TASTE_AND_CRAFT.md` (deliberate typography, `tabular-nums` counters, full state machine, balanced row spacing, `±80 ms` 5-round verification cap, `RoomEnvironment` dark-contrast tuning).
- [ ] **Autonomous pre-handoff gate (BEFORE showing user!):**
  ```bash
  python tools/pre_handoff_audit.py <build/index.html> --ref-dir {out_dir}
  ```
- [ ] **Verify responsive & perceptual diffs:** Capture `390×844` (mobile), `1280×800`, `16:9` (`1280×720`), `2:1` (`1280×640`), and `1920×1080` across open/mid/peak/settled (including initial load BEFORE resize!) and run:
  ```bash
  python tools/diff_viewer.py <ref_crop.png> <build_shot.png> -o {out_dir}/diff
  ```
- [ ] **Live 5-gesture test + human feel score (1–10):** Grab mid-flight, rapid-toggle spam, slow drag vs. fast flick, boundary overshoot, pointer swipe/settle.
- [ ] **Log learnings:** Update `LESSONS.md`, `DATA.md`, and `PRESETS.md` after QA.
"""


def main() -> None:
    p = argparse.ArgumentParser(description="Run full CPU perception + fit + kinematics pipeline -> MOTION_BRIEF.md")
    p.add_argument("video", type=Path, help="Reference video path")
    p.add_argument("-o", "--out", type=Path, default=Path("motion_job"), help="Output directory")
    p.add_argument("--stride", type=int, default=1, help="Frame stride (1 = native fps)")
    p.add_argument("--slice-x", type=float, default=0.5, help="Normalized X column for Y-T kymograph")
    p.add_argument("--slice-y", type=float, default=0.5, help="Normalized Y row for X-T kymograph")
    p.add_argument("--roi", type=str, default=None, help="Optional tracking box x,y,w,h in pixels")
    p.add_argument("--col", type=str, default="cy", help="Trajectory column to fit (cy or cx)")
    p.add_argument("--hint", type=str, default="", help="Optional plain-English motion hint for engine matching")
    p.add_argument("--target", type=str, default="web-react", help="Target app/site stack (web-react, web-vanilla, ios, android, flutter, react-native, unity, unreal, godot, wasm-sim)")
    p.add_argument("--particles", type=int, default=0, help="Estimated interactive particle/body count")
    args = p.parse_args()

    here = Path(__file__).resolve().parent
    out_dir = args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: analyze_motion.py
    cmd_an = [
        sys.executable,
        str(here / "analyze_motion.py"),
        str(args.video),
        "-o",
        str(out_dir),
        "--stride",
        str(args.stride),
        "--slice-x",
        str(args.slice_x),
        "--slice-y",
        str(args.slice_y),
    ]
    if args.roi:
        cmd_an += ["--roi", args.roi]
    rc, out, err = run_step(cmd_an)
    if rc != 0:
        raise RuntimeError(f"analyze_motion.py failed:\n{err or out}")
    telemetry = json.loads((out_dir / "telemetry.json").read_text(encoding="utf-8"))

    # Step 2: fit_motion.py (non-fatal if zero net displacement)
    traj_csv = out_dir / "trajectory.csv"
    fit_data = None
    fit_err = None
    fit_json = out_dir / "fit_report.json"
    rc, out, err = run_step([sys.executable, str(here / "fit_motion.py"), str(traj_csv), "--col", args.col, "--auto-phase", "--json", str(fit_json)])
    if rc == 0 and fit_json.exists():
        fit_data = json.loads(fit_json.read_text(encoding="utf-8"))
    else:
        fit_err = (err or out).splitlines()[-1] if (err or out) else "fit failed"

    # Step 3: kinematics_check.py (non-fatal if zero displacement or too short)
    kin_data = None
    kin_json = out_dir / "kinematics_report.json"
    rc, out, err = run_step([sys.executable, str(here / "kinematics_check.py"), str(traj_csv), "--col", args.col, "--json", str(kin_json)])
    if rc == 0 and kin_json.exists():
        kin_data = json.loads(kin_json.read_text(encoding="utf-8"))

    # Step 4: extract_tokens.py (design & surface polish tokens)
    tok_data = None
    tok_json = out_dir / "design_tokens.json"
    rc, out, err = run_step([sys.executable, str(here / "extract_tokens.py"), str(args.video), "-o", str(tok_json)])
    if rc == 0 and tok_json.exists():
        tok_data = json.loads(tok_json.read_text(encoding="utf-8"))

    # Step 5: Match against self-evolving feel engine registry
    flow_hint = telemetry.get("flow_field", {}).get("motion_type_hint", "")
    query_hint = f"{args.hint} {args.video.stem.replace('_', ' ').replace('-', ' ')}".strip()
    engine_match = match_engines(query=query_hint, flow_hint=flow_hint)

    # Step 6: Auto-select best language & rendering stack for target app/site
    stack_rec = select_stack(target=args.target, motion_desc=query_hint, flow_hint=flow_hint, particles=args.particles)

    # Step 7: Hybrid asset plan (image model vs. vector icons vs. strictly code)
    asset_plan = plan_assets(motion_desc=query_hint, tokens=tok_data)

    # Step 8: Dense point tracking (uses CPU LK/Farneback fallback cleanly when PyTorch CUDA isn't installed)
    tracks_data = None
    try:
        tracks_data = track_cpu_lk_farneback(args.video, grid=5, max_frames=120)
        (out_dir / "tracks.json").write_text(json.dumps(tracks_data, indent=2), encoding="utf-8")
    except Exception:
        tracks_data = None

    # Step 9: Emit deterministic machine-readable motion_blueprint.json + capture_plan.json
    blueprint = build_blueprint(args.video.name, telemetry, fit_data, kin_data, tok_data, engine_match, stack_rec, asset_plan)
    bp_path = out_dir / "motion_blueprint.json"
    bp_path.write_text(json.dumps(blueprint, indent=2), encoding="utf-8")

    cap_manifest = build_capture_manifest(url="http://localhost:8080/")
    cap_path = out_dir / "capture_plan.json"
    cap_path.write_text(json.dumps(cap_manifest, indent=2), encoding="utf-8")

    brief = format_brief(args.video, out_dir, telemetry, fit_data, kin_data, fit_err, tok_data, engine_match, stack_rec, asset_plan, tracks_data)
    brief_path = out_dir / "MOTION_BRIEF.md"
    brief_path.write_text(brief, encoding="utf-8")

    print(f"Pipeline complete: {brief_path}")
    print(f"Blueprint: {bp_path} | Capture plan: {cap_path}")
    print(f"Give MOTION_BRIEF.md + kymograph_yt.png + contact_sheet.png + motion_heat.png to ANY coding model.")


if __name__ == "__main__":
    main()
