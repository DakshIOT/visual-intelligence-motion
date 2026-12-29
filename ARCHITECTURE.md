# Visual Intelligence Architecture
**Goal:** Systematically perceive, measure, model, render, and verify any reference animation/motion/interaction in apps and websites.

## 6-Layer Hierarchy
1. **Perception** (`tools/analyze_motion.py` + optional GPU stack)
   - Native-fps frame extraction, motion energy $E(t)$, prediction residual $|E'(t)|$, automatic phase detection
   - **X-T / Y-T kymographs** (literal Adelson–Bergen spacetime slices)
   - Long-range point tracking (**`CoTracker3` / `AllTracker`**) as primary signal; dense flow (**`SEA-RAFT`**) as secondary particle/fluid signal
   - Semantic isolation (**`SAM 2/3`**) + **background homography** to separate camera zoom/pan from true UI motion
   - Avoid blind VFI (`RIFE`/`GIMM-VFI`) over crisp UI text
2. **Representation** (`templates/motion_spec.template.md`)
   - Primal-sketch edges (Canny/Sobel), invariant anchors, zoom crops (notch, lip, badges, corners)
   - Intrinsic decomposition (**`RGB↔X` / `Marigold IID`**): albedo vs. normals vs. glare/shading/shadows
   - Phase table tied to a single reversible progress scalar $p \in [0, 1]$
3. **Physics, Fields & Interaction Laws** ([research/PHYSICS_AND_MATH.md](research/PHYSICS_AND_MATH.md), [research/INTERACTION_AND_FLUID.md](research/INTERACTION_AND_FLUID.md), `tools/fit_motion.py`, `tools/kinematics_check.py`, `rust/vim-physics/`)
   - Damped harmonic oscillator ($\omega_n, \zeta$, overshoot %, 2% settle time), RK4 & symplectic Euler, cubic-bezier Newton-Raphson fit
   - Velocity, acceleration, jerk, dimensionless jerk smoothness & Flash–Hogan minimum-jerk baseline
   - Flow-field physics: divergence ($\nabla\cdot\mathbf{u}$), curl/vorticity ($\nabla\times\mathbf{u}$), direction coherence & motion-type hints
   - Fluid interaction laws: mid-flight velocity inheritance, momentum projection (flick-to-rest), nonlinear rubber-banding, coupled follow-through
   - Cylindrical/conical fold geometry + analytic surface normals
   - Angle-driven GGX specular glare, Schlick Fresnel, raking diffuse, lift/overlap dynamic shadows
   - Isometric ground-plane projection, weak-spring particle repulsion, sorted-axis morph pairing
4. **Generation** ([research/RENDERING_STACK.md](research/RENDERING_STACK.md))
   - Fresh photographic assets when reference is photographic; **animated parts removed** from backgrounds
   - Choose renderer by motion physics, **not habit**:
     - **Three.js / WebGL / GLSL (+ WebGPU compute)**: 3D curved fold, analytic normals, GGX glare, 1k–100k particles
     - **Rust / WASM (`rust/vim-physics`)**: heavy physics loops, zero-GC 120Hz particles, shared native/web math
     - **GSAP**: single master timeline, `timeScale` slow-mo, deterministic `.seek(t)` for diffing, `Flip`/`ScrollTrigger`
     - **Motion / Framer**: spring-driven UI state, single progress `p`, shared-element morphs
     - **Canvas2D**: light crisp vector overlays (blades, sparks, fireflies)
     - **`ply2d` (MIT, zero-WebGL)**: 2.5D sprite stacking / isometric / pixel / IK rigs
     - **CSS / WAAPI**: simple compositor transforms & transitions
5. **Verification** (`tools/diff_viewer.py` + [BENCHMARK.md](BENCHMARK.md))
   - Responsive widths: `320 / 360 / 430 / 570 / 600` across open / mid / peak / settled
   - Metrics: SSIM, Sobel edge error, MAE/RMSE, trajectory RMSE, timing error ms, overshoot %, optional **FLIP** & **DISTS**
   - Self-contained split-wipe / onion-skin / heatmap HTML inspector
6. **Learning** (`LESSONS.md`, `DATA.md`, `PRESETS.md`, `SKILL.md`)
   - Log mistakes, pixel re-audits, Daksh feel score (1–10), update presets and agent skill rules after every iteration

## Referenced Research & Ecosystem
- Tracking/Flow: `CoTracker3`, `AllTracker`, `TAPIR`, `SEA-RAFT`, `RAFT`, `Flow4Agent`
- Segmentation/Intrinsic: `SAM 2/3`, `SAMURAI`, `RGB↔X` / `V-RGBX`, `Marigold IID`
- Metrics: `FLIP`, `DISTS`, `LPIPS`, `FVD`
- Motion-to-Code skills: `animation-video-to-code`, `motiscope`, `animation-reverse-engineering`, `reanimate`, `rea-video`, `claude-video`
- Foundations: Hoffman, Gibson, Helmholtz, Marr, Adelson & Bergen, Rao & Ballard, Friston
