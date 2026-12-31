---
name: visual-intelligence-motion
description: Reverse-engineer and build faithful UI, 3D, particle, and micro-interaction animations from reference videos using vision science, spacetime kymographs, long-range point tracking, spring/bezier physics fitting, material shading (fold/glare/shadow), Three.js/GSAP/Motion/Rust-WASM engineering, and perceptual screenshot diffs. Use when replicating or engineering complex reference motion in apps or websites.
---

# Visual Intelligence Motion

**Repo:** https://github.com/DakshIOT/visual-intelligence-motion

An agentic perception-to-code system built on one rule: **AI samples frames; humans construct motion.** Minor discrepancies in material, shading, sequencing, or curve shape break feel instantly.

**Goal (model-agnostic gap bridge):** Don't rely on a frontier model squinting at raw frames to guess feel. Run the unified pipeline first so **any coding model** receives a measured `MOTION_BRIEF.md`, kymographs, fitted physics, jerk smoothness, asset rules, and diff tools before writing a single line of code.

## Mandatory Pre-Read Map
- [ARCHITECTURE.md](ARCHITECTURE.md) — 6-layer perception → physics → rendering → verification hierarchy
- [LESSONS.md](LESSONS.md) — dated post-mortems & hard rules (NEVER repeat a logged mistake)
- [research/RESEARCH_PAPERS.md](research/RESEARCH_PAPERS.md) — vision science, point tracking, segmentation, IID, perceptual metrics
- [research/HOW_VIDEO_MODELS_WORK.md](research/HOW_VIDEO_MODELS_WORK.md) — 0s & 1s, GPU matrix multiply, 3D VAE, DiT attention, flow matching
- [research/WORLD_MODELS_AND_JEPA.md](research/WORLD_MODELS_AND_JEPA.md) — V-JEPA 2 latent prediction & intuitive physics (action conditioning)
- [research/DIFFERENTIABLE_PHYSICS_AND_SYNTHESIS.md](research/DIFFERENTIABLE_PHYSICS_AND_SYNTHESIS.md) — Kolmogorov/MDL, inverse graphics (Mitsuba/nvdiffrast/Taichi), SDFs
- [research/PHYSICS_AND_MATH.md](research/PHYSICS_AND_MATH.md) — damped oscillators, RK4, cubic-bezier, cylindrical fold normals, GGX glare, shadows, kymographs, homography
- [research/INTERACTION_AND_FLUID.md](research/INTERACTION_AND_FLUID.md) — velocity/accel/jerk, minimum-jerk, flow divergence/curl/coherence, momentum projection, rubber-banding & live gesture tests
- [research/AAA_GAME_ANIMATION.md](research/AAA_GAME_ANIMATION.md) — Daniel Holden exact `halflife` critically-damped springs, Inertialization, Motion Matching & C++ vs. Rust verdict
- [research/RENDERING_STACK.md](research/RENDERING_STACK.md) — Three.js/GLSL, GSAP, Motion/Framer, WebGPU, Canvas2D, ply2d, Rust/WASM
- [components/README.md](components/README.md) & [components/registry.json](components/registry.json) — self-evolving infinite feel-engine library (query via `tools/engine_registry.py --match`; currently includes `spring.js`, `PopoverNotchCard.js` [9/10], `TopoGlyphField.js` [9/10], `CurvedFoldCard.js`, `LiquidNotchSDF.js`, `MaterialParticles.js`, `OdometerDigit.js`)
- [PRESETS.md](PRESETS.md) & [BENCHMARK.md](BENCHMARK.md) — spring library & scoring rubric

## End-to-End Execution Protocol

### 1. Perceive & Measure (Never Guess)
- State frame-sampling limits honestly; **never claim fluid video watching**.
- Distinguish methods we *apply conceptually* from tools actually *installed & executed*.
- Run the **one-command unified pipeline** first (runs `analyze_motion.py` + `fit_motion.py` + `kinematics_check.py` → emits **`MOTION_BRIEF.md`**):
  ```bash
  python tools/run_pipeline.py <reference.mp4> -o <out_dir> --slice-x 0.5 --slice-y 0.5
  ```
- Read `<out_dir>/MOTION_BRIEF.md` before coding, and inspect:
  1. `kymograph_yt.png` / `kymograph_xt.png` — read easing, overshoot, stagger, and lip growth directly from pixel curves.
  2. `motion_energy.csv` & `telemetry.json` — separate holds, camera zoom, primary motion, secondary motion, and settle.
  3. `contact_sheet.png`, `motion_heat.png`, `motion_heat_3frame.png`, `flow_peak.png`, `flow_divergence.png`, `flow_curl.png`, and `edges_*.png` — check **`frame_integrity`** warnings (duplicate/VFI-blended frames) in `MOTION_BRIEF.md`, verify anchors, flow type (`rigid_translation` / `radial_expand_zoom_or_pop` / `rotational_swirl_or_tilt` / `mixed_or_fluid_field`), notch/badge geometry, and z-order.
- When GPU/HF tools are available: use **`CoTracker3` / `AllTracker`** for long-range trajectories (center vs. corner lag on flips!), **`SAM 2/3` + background homography** to separate camera motion from UI motion, **`SEA-RAFT`** for dense particle/fluid flow, and **`RGB↔X` / `Marigold IID`** for albedo vs. glare/shadow residuals.
- Avoid blind VFI (`RIFE`/`GIMM-VFI`) over crisp UI text — it ghosts typography.

### 2. Fit Physics, Check Jerk & Write the Dense Motion Spec
- Fit actual trajectories and check smoothness/jerk instead of guessing (use `--auto-phase` for looping/multi-phase clips so `open + close` doesn't corrupt $R^2$):
  ```bash
  python tools/fit_motion.py <out_dir>/trajectory.csv --col cy --auto-phase
  python tools/kinematics_check.py <out_dir>/trajectory.csv --col cy
  ```
- Fill [templates/motion_spec.template.md](templates/motion_spec.template.md) before coding.
- Separate phases strictly (e.g., `roll → odometer → rows`, or delayed content fade `p: 0.54 → 0.92` on expanding cards). Never overlap chrome swaps with primary motion unless frames prove it.

### 3. Build Assets & Micro-Material Layer
- **Photographic rule:** If the reference is photographic, generate own photographic assets fresh (flat front-on, exact text, stated aspect ratio) — never substitute illustrated SVG/CSS shapes.
- **Remove animated parts from backgrounds:** bladeless turbines, truckless depots, empty lawns, no baked numbers. Code owns *everything* that moves.
- **Verify every generated image visually** (exact text/numerals/orientation) before wiring in.
- **Micro-layer triad:** Any physical flip/lift/card MUST model **(a) fold/bend geometry**, **(b) angle-driven glare & raking light (never time-driven)**, and **(c) lift/overlap-driven dynamic shadows**. If any one is static, feel breaks.
- **Material particles rule:** Values embedded in grass/sand/snow must be rendered as particles of that material with weak spring-home + pointer dispersal + velocity fling, never flat text overlays.

### 4. Engineer with Reusable Feel Engines & Right Renderer
- **Check the self-evolving engine registry first** (auto-embedded in `MOTION_BRIEF.md` §7, or run `python tools/engine_registry.py --match "<motion>" --flow <flow_hint>`). Reuse verified engines before rewriting math; when `NEW_ENGINE_GAP` fires, author a clean parameterized ES module in `components/<NewEngine>.js` and register it (`tools/engine_registry.py --add`) so the library grows infinitely!
- **Stacking-context escape rule:** Never trap an active anchor circle, notch pin, or binding ring inside a child `z-index` / `overflow` stacking context — elevate overlays directly under the shared root container.
- **9.5/10 Visual Polish Rule (never stop at layout/motion):** After timing matches, side-by-side audit **(1) web font family/weight/tracking** (never let Windows fall back to narrow `Segoe UI` when ref is grotesk/`Inter`/`SF Pro`), **(2) icon scale & internal row balance** (`justify-content: space-evenly`, kill dead whitespace), **(3) color temperature/encoding** (warm vs. cool scrims, brand gradients not flat hex), **(4) corner radii & outer shadows**.
- **Manual scrubber sync rule:** When a debug scrubber moves `p`, sync `spring.position = p; spring.velocity = 0;` and toggle open/close from live `p > 0.5`.
- Pick renderer by motion physics (see [research/RENDERING_STACK.md](research/RENDERING_STACK.md)):
  - **Three.js + GLSL**: curved paper fold with analytic normals & GGX glare; GPU `Points` particles.
  - **GSAP**: single deterministic master timeline with `window.__motion.seek(t)` for diffing & `timeScale(0.25)` for feel checks.
  - **Motion / Framer**: single spring progress `p` mapped across phase segments (exact reverse order for free; UI labels follow actual `p`, not target).
  - **Rust / WASM (`rust/vim-physics`)**: 15k+ interactive particles, RK4/springs, zero-GC 120Hz loops.
  - **Canvas2D / `ply2d` / CSS**: crisp light overlays, 2.5D sprite stacks, simple transforms.
- Always include graceful fallbacks (manual RAF clock if GSAP CDN fails; Canvas2D if WebGL fails).

### 5. Verify Quantitatively & Visually
- Capture screenshots at widths **`320 / 360 / 430 / 570 / 600`** across **open / mid / peak / settled** states.
- Run diff & inspect split/onion-skin/heatmap viewer **using exact matched bounding-box crops** (never let auto-crop grab controls bars or outer shadows):
  ```bash
  python tools/diff_viewer.py <ref_crop.png> <build_shot.png> -o <diff_out>
  ```
- Score against [BENCHMARK.md](BENCHMARK.md) (`SSIM`, `Edge Error`, optional `FLIP`/`DISTS`, timing error ms, overshoot %).
- Run the **5 live interactive gesture tests** from [research/INTERACTION_AND_FLUID.md](research/INTERACTION_AND_FLUID.md): mid-flight grab (velocity preserved), rapid toggle reversal, slow drag vs. fast flick (momentum projection), boundary rubber-band overshoot, and particle swipe/settle.
- Get **Daksh feel score (1–10)** before calling any motion complete.

### 6. Learn & Evolve the Repo (Hermes-Style Persistent Loop)
- After QA & **Daksh's feel score (1–10)**, record the event, update memory, verify via `self_check.py`, and sync your global skill in **one command**:
  ```bash
  python tools/evolve.py --motion "<name>" --feel <1-10> --source "<res/fps>" --physics "<k/c/timing>" --tags "<tag1,tag2>" --engine "<EngineId>" --note "<mistake & fix>" --sync
  ```
- Periodically inspect bloat and recurring failure tags (`python tools/evolve.py --curate`) — compress repeated lessons into crisp invariants or reusable `components/` engines.
- Commit and push when Daksh asks.
