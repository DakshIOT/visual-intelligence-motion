#!/usr/bin/env python3
"""Target Language & Rendering Stack Selector for Visual Intelligence Motion.

Decides the BEST programming language, shader/compute layer, and motion library for a given
app or website — instead of defaulting blindly to one stack for every project.

Grounded in real shipped architectures (e.g. Calendar Popover = vanilla JS/SVG/Spring,
VELUM 2026 = Canvas2D/FBM/exact spring, Dksie09/unfold = Next.js + R3F + Three.js + GLSL).

Usage:
  python tools/stack_selector.py --target web-react --motion "3d paper pop-up book shader"
  python tools/stack_selector.py --target web-vanilla --motion "simple popover notch"
  python tools/stack_selector.py --target ios --motion "liquid gooey card flip"
  python tools/stack_selector.py --target web-react --particles 30000 --motion "fluid sand"
  python tools/stack_selector.py --json
"""

from __future__ import annotations

import argparse
import json
import re


def _has(text: str, words: list[str]) -> bool:
    t = text.lower()
    return any(re.search(rf"\b{re.escape(w)}\b", t) if " " not in w else (w in t) for w in words)


def select_stack(
    target: str = "web-react",
    motion_desc: str = "",
    flow_hint: str = "",
    particles: int = 0,
    needs_ssr: bool = False,
) -> dict:
    """Return an opinionated, practical language + stack + fallback recommendation."""
    t = (target or "web-react").lower().strip()
    m = (motion_desc or "").lower().strip()
    fh = (flow_hint or "").lower().strip()

    is_3d = _has(m, ["3d", "fold", "origami", "book", "pop-up", "popup", "camera", "ortho", "mesh", "glare", "fresnel", "ggx", "bend", "curl", "flip"]) or fh == "rotational_swirl_or_tilt"
    is_shader = _has(m, ["shader", "glsl", "sdf", "liquid", "goo", "gooey", "metaball", "dither", "distortion", "glow", "hatch", "watercolor", "wash", "wave"]) or is_3d
    is_particles = particles > 0 or _has(m, ["particle", "particles", "dust", "sand", "snow", "grass", "confetti", "ascii", "glyph", "weather", "swarm"])
    heavy_sim = particles >= 15000 or _has(m, ["rigid body", "collision", "fluid sim", "cloth", "verlet", "boids", "15k", "30k", "50k"])
    is_timeline = _has(m, ["timeline", "scroll", "scrollytelling", "stagger", "sequence", "tour", "keyframe", "carousel", "story"])
    is_simple = (not is_3d and not is_shader and not is_particles and not heavy_sim) and _has(m, ["fade", "hover", "modal", "drawer", "tab", "tooltip", "popover", "toggle", "button", "odometer", "counter", "badge"])

    why = []
    avoid = []
    fallback = ""
    shader_lang = "None"
    compute_lang = "None"

    if t in ("ios", "swift", "swiftui"):
        primary = "Swift (SwiftUI)"
        library = "SwiftUI Spring / PhaseAnimator / KeyframeAnimator"
        if is_shader or is_3d:
            shader_lang = "Metal (MSL via `.colorEffect` / `.layerEffect` / RealityKit)"
            why.append("Native Metal shaders deliver 120Hz ProMotion glass/fold/glow with zero WebView overhead.")
        if is_particles:
            library += " + SpriteKit / Metal compute"
        why.append("Direct Core Animation spring physics preserves velocity on mid-flight gestures.")
        avoid.append("Avoid WebViews for primary touch gestures — you lose native 120Hz interrupt feel.")
        fallback = "Reduce Motion -> opacity/crossfade spring with same duration."

    elif t in ("android", "kotlin", "compose"):
        primary = "Kotlin (Jetpack Compose)"
        library = "Compose `spring()` / `Animatable` / `SharedTransitionLayout`"
        if is_shader or is_3d:
            shader_lang = "AGSL (RuntimeShader, Android 13+) / Filament"
            why.append("AGSL gives fragment-level SDF, ripple, dither & glare right inside Compose.")
        why.append("Direct frame-clock spring interrupts match Material/Apple fluid gesture feel.")
        avoid.append("Avoid legacy XML ObjectAnimator for interruptible drag/flick interactions.")
        fallback = "API < 33 -> Canvas DrawScope fallback without RuntimeShader."

    elif t in ("cross-mobile", "flutter", "react-native"):
        if t == "flutter":
            primary = "Dart (Flutter)"
            library = "SpringSimulation / AnimationController / CustomPainter"
            if is_shader or is_3d:
                shader_lang = "GLSL (Impeller FragmentProgram)"
                why.append("Impeller compiles fragment shaders ahead of time for zero jank.")
            fallback = "Canvas/CustomPainter path fallback."
        else:
            primary = "TypeScript (React Native)"
            library = "Reanimated 3/4 (UI-thread worklets) + Gesture Handler"
            if is_shader or is_3d:
                shader_lang = "SkSL via React Native Skia"
                why.append("Runs GPU shaders + spring math off the JS thread at 60/120Hz.")
            fallback = "Animated API native driver for simple transforms."
        avoid.append("Never run per-frame spring math across the old JS bridge.")

    elif t in ("game", "unity", "unreal", "godot"):
        if t == "unreal":
            primary = "C++ (Unreal Engine)"
            library = "Motion Matching / Inertialization / Control Rig + Niagara"
            shader_lang = "HLSL"
            compute_lang = "C++ / HLSL Compute"
        elif t == "godot":
            primary = "GDScript + C# (or GDExtension Rust/C++)"
            library = "Godot AnimationTree / Tweens"
            shader_lang = "Godot Shading Language (GLSL-like)"
            compute_lang = "GDExtension Rust/C++ if >15k bodies"
        else:
            primary = "C# (Unity)"
            library = "Jobs + Burst / Unity Animation / VFX Graph"
            shader_lang = "HLSL / Shader Graph"
            compute_lang = "C# Burst / Compute Shaders"
        why.append("Real-time game pipelines need native z-buffers, ECS/SIMD caches & GPU compute.")
        fallback = "LOD quality tier scaling on mobile/low-end GPUs."

    elif t in ("video-pipeline", "perception", "research", "brain"):
        primary = "Python 3.11+"
        library = "OpenCV + NumPy + SciPy + PyTorch (CoTracker3 / SEA-RAFT / SAM 2)"
        shader_lang = "CUDA / Triton (GPU kernels when scaling)"
        compute_lang = "Rust (PyO3) only if CPU preprocessing bottlenecks"
        why.append("Unmatched vision, kymograph, optical flow, and curve-fitting ecosystem.")
        avoid.append("Never ship Python for interactive 60/120Hz client UI animation.")
        fallback = "CPU Farneback + temporal-median tracker (`tools/run_pipeline.py`)."

    elif t in ("wasm-sim", "desktop-rust"):
        primary = "Rust (compiled to WASM or native wgpu)"
        library = "rust/vim-physics (exact halflife spring, RK4, Inertializer) + wgpu/Bevy"
        shader_lang = "WGSL (WebGPU)"
        compute_lang = "Rust (zero-GC, SIMD)"
        why.append("Sub-2MB zero-GC binaries keep 15k-100k+ particle/physics loops locked at 120Hz.")
        fallback = "TypeScript `components/spring.js` + Canvas2D if WebGPU/WASM unavailable."

    else:
        # Web targets: web-react (Next.js/React/Vite) or web-vanilla (zero-build HTML/TS)
        is_react = "react" in t or "next" in t or needs_ssr
        primary = "TypeScript + React (Next.js / Vite)" if is_react else "TypeScript / ES Modules (zero-build)"

        if is_3d:
            if is_react:
                library = "React Three Fiber (R3F) + drei + Three.js + Orthographic/Perspective camera"
                why.append("Same proven architecture as `Dksie09/unfold`: declarative React scene state + real z-buffer + `Line2` wobbly edges + GLSL shaders.")
            else:
                library = "Three.js (vanilla ES module) + `components/PopUpBookFold.js` / `CurvedFoldCard.js`"
                why.append("Zero bundler delay, full WebGL z-buffer, instant browser QA loop.")
            shader_lang = "GLSL (WebGL2) — upgrade to WGSL (WebGPU) for heavy compute"
            why.append("Note: for flat pop-up cutouts inside 3D rooms, use `OrthographicCamera` + `projectIsoCardPoint` so cutouts NEVER float or skew!")
            why.append("Asset lane: use Bob v2.0 (`tools/bob_bridge.py`) for path-traced glass/metal RGBA sprites or animated `.glb` physics props (`drop`/`hinge`/`cloth`/`soft`), and Sculta (`tools/sculta_bridge.py`) for precision CAD/`STEP`/SVG blueprints.")
            fallback = "Canvas2D procedural fallback or static crisp keyframe image if WebGL context fails."
        elif is_shader:
            library = ("React + Three.js / OGL full-screen quad" if is_react else "Vanilla WebGL2 / Three.js shader quad") + " + `components/LiquidNotchSDF.js`"
            shader_lang = "GLSL (WebGL2 fragment shader)"
            why.append("Infinite-resolution SDF smooth-unions, dither waves, edge glows & paper hatching run effortlessly on GPU.")
            fallback = "SVG path / CSS gradient fallback when WebGL is disabled."
        elif is_particles:
            if heavy_sim:
                library = "Three.js GPU `Points`/InstancedMesh + WebGPU or Rust/WASM physics core"
                shader_lang = "WGSL / GLSL"
                compute_lang = "Rust -> WASM (`rust/vim-physics`)"
                why.append("15k+ interactive bodies benefit from zero-GC WASM or GPU compute shaders.")
            else:
                library = "Canvas2D (e.g. `TopoGlyphField.js` / `MaterialParticles.js`) or Three.js `Points`"
                shader_lang = "Optional GLSL if >5k glowing/blurred particles"
                why.append("Crisp HiDPI typography/glyph fields (`VELUM 2026` 9/10) run faster & sharper in Canvas2D than DOM.")
            fallback = "Lower particle count + Canvas2D `.drawCanvas2D(ctx)`."
        elif is_timeline:
            library = "GSAP (master timeline + `window.__motion.seek(t)`) + `components/spring.js`"
            why.append("Single deterministic timeline makes frame-exact diffing, slow-mo `0.25×` QA, and scroll scrubbing trivial.")
            fallback = "Manual `requestAnimationFrame` clock if GSAP CDN fails."
        elif is_simple:
            library = "Motion (Framer Motion) or CSS + `components/spring.js` / `PopoverNotchCard.js`"
            why.append("Lightweight, accessible, crisp DOM layout with single-progress `p` interrupts.")
            fallback = "CSS transitions with `prefers-reduced-motion` guard."
        else:
            library = "Motion / GSAP + `components/spring.js`"
            why.append("Single live spring progress `p` guarantees exact reversible feel on interrupts.")
            fallback = "CSS keyframes for reduced-motion."

        if not heavy_sim:
            avoid.append("Skip Rust/C++ for this motion — JS/TS + GLSL ships 10× faster and hits 60/120Hz easily.")
        if is_3d or is_shader:
            avoid.append("Avoid CSS `preserve-3d` strip hacks for curved folds/origami — use real 3D meshes + analytic normals/GLSL.")
        if is_simple:
            avoid.append("Avoid loading Three.js for simple 2D popovers/toggles — unnecessary bundle weight.")

    return {
        "target": t,
        "primary_language": primary,
        "shader_language": shader_lang,
        "compute_language": compute_lang,
        "recommended_stack": library,
        "detected_signals": {
            "is_3d": is_3d,
            "is_shader": is_shader,
            "is_particles": is_particles,
            "heavy_sim": heavy_sim,
            "is_timeline": is_timeline,
            "is_simple_ui": is_simple,
        },
        "why": why,
        "avoid": avoid,
        "fallback": fallback,
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Auto-select best language & rendering stack for a target app/site + motion.")
    p.add_argument("--target", type=str, default="web-react", help="web-react | web-vanilla | ios | android | flutter | react-native | unity | unreal | godot | wasm-sim | video-pipeline")
    p.add_argument("--motion", type=str, default="", help="Plain-English motion description")
    p.add_argument("--flow", type=str, default="", help="Optional flow_type_hint from analyze_motion.py")
    p.add_argument("--particles", type=int, default=0, help="Estimated interactive particle/body count")
    p.add_argument("--ssr", action="store_true", help="App requires SSR / Next.js style routing")
    args = p.parse_args()

    res = select_stack(args.target, args.motion, args.flow, args.particles, args.ssr)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
