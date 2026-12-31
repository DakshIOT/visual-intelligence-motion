<div align="center">

# 👁️ Visual Intelligence Motion

### Seeing, understanding, modeling, and coding motion like a human

![Self-Check](https://img.shields.io/badge/self--check-12%2F12%20passing-10b981?style=for-the-badge)
![Version](https://img.shields.io/badge/evolution-v11%20living-2563eb?style=for-the-badge)
![Feel](https://img.shields.io/badge/Calendar%20Popover-9%2F10%20%E2%AD%90-f59e0b?style=for-the-badge)
![Physics](https://img.shields.io/badge/physics%20%26%20math-AAA%20%2B%20GGX-7c3aed?style=for-the-badge)
![Vision](https://img.shields.io/badge/vision-kymograph%20%2B%203f%20diff-0891b2?style=for-the-badge)

**AI samples frames. Humans construct motion.**

*A self-evolving, model-agnostic **Visual Intelligence** repo — brain, engine, feel library, and thin agent skill — so **any** coding model (frontier or lightweight/open-weight) can see, measure, feel, and build reference animations into real apps and websites.*

[Architecture](#-architecture) · [Physics & Math](#-physics--motion-math) · [Research](#-research-foundations) · [Evolution Loop](#-self-evolving-loop-hermes-style) · [Quick Start](#-quick-start) · [Experiments](#-experiments)

</div>

---

## 🧠 Why This Exists

Most "video-to-animation" workflows fail for the same reason: a model eyeballs a handful of sparse screenshots, guesses a spring, draws flat CSS/SVG shapes, and calls it done. **Minor discrepancies destroy feel:**

- A rigid flip instead of a **curved paper fold** with **angle-driven glare** and **lift-driven shadows**.
- Overlapping chrome swaps when the reference **sequences phases strictly** (`roll → odometer → rows`).
- Confusing **promo camera zoom** with true UI motion.
- Illustrated SVG substitutes where the reference is **photographic material** (or flat text sitting over living grass particles).
- Static shadows, drifted anchors at narrow widths (`320–360px`), or toggle labels tied to target state instead of live progress $p$.

**Core Principle:** *This repo is the single source of truth (body, brain, engine & memory). `SKILL.md` is just the thin ignition key so Antigravity, Claude, Cursor, Codex, Qwen, or any other AI workspace runs the exact same feel-first loop.*

---

## 🏗️ Architecture

![Visual Intelligence Motion — 6-Layer Closed-Loop Architecture](assets/pipeline_architecture.svg)

### Closed-Loop Agent Workflow

```mermaid
flowchart LR
    V["Reference Video (native fps)"] --> P["run_pipeline.py (kymographs, 2f/3f heat, flow, VFI gate, tokens)"]
    P --> F["fit_motion.py --auto-phase + kinematics_check.py (jerk)"]
    F --> B["MOTION_BRIEF.md (model-agnostic handoff)"]
    B --> R["components/ + Fresh Assets (Three.js, GSAP, Motion, Rust)"]
    R --> D["diff_viewer.py (SSIM, Edge Error, FLIP) + 5 Live Gestures"]
    D --> H["Human Feel Score (1-10)"]
    H -->|"evolve.py --sync"| M["memory/history.jsonl + LESSONS + DATA + self_check.py"]
    M -.-> P
```

---

## 📐 Physics & Motion Math

Every curve, fold, glare highlight, shadow, and particle motion in this repo is grounded in exact math—never guesswork. See [research/PHYSICS_AND_MATH.md](research/PHYSICS_AND_MATH.md) for full derivations.

### 1. Damped Harmonic Oscillator (Exact Spring Presets)

![Damped Harmonic Oscillator Presets — Exact Step Response](assets/spring_regimes.svg)

Governing ODE for displacement $x(t)$ toward target $x^*$ with mass $m$, stiffness $k$, and damping $c$:

$$m\ddot{x} + c\dot{x} + k(x - x^*) = 0, \qquad \omega_n = \sqrt{\frac{k}{m}}, \qquad \zeta = \frac{c}{2\sqrt{km}}$$

For the underdamped regime ($\zeta < 1$, $\omega_d = \omega_n\sqrt{1 - \zeta^2}$), step response, percent overshoot, and approximate 2% settle time are:

$$x(t) = x^* - e^{-\zeta\omega_n t}\left(\cos(\omega_d t) + \frac{\zeta}{\sqrt{1 - \zeta^2}}\sin(\omega_d t)\right)$$

$$PO = 100 \cdot \exp\!\left(-\frac{\pi\zeta}{\sqrt{1 - \zeta^2}}\right), \qquad T_s \approx \frac{4}{\zeta\omega_n}$$

| Preset | $k$ | $c$ | $\omega_n$ (rad/s) | $\zeta$ | Overshoot % | ~2% Settle | Use Case |
|---|---:|---:|---:|---:|---:|---:|---|
| `snappy` | 500 | 32 | 22.36 | 0.716 | 4.0% | ~250 ms | Crisp buttons & toggles |
| `smooth` | 300 | 30 | 17.32 | 0.866 | 0.4% | ~267 ms | Drawers & smooth shifts |
| `popover` | 235 | 25 | 15.33 | 0.815 | 1.2% | ~320 ms | Calendar Popover notch reveal |
| `gentle` | 120 | 20 | 10.95 | 0.913 | 0.1% | ~400 ms | Soft panels & ambient lifts |
| `bouncy` | 400 | 18 | 20.00 | 0.450 | 20.5% | ~444 ms | Playful attention pops |
| `card-split` | 55 | 13 | 7.42 | 0.876 | 0.3% | ~615 ms | Referral Bonus master progress `p` |

> **Single-Progress Invariant:** Drive multi-phase reversible transitions from **one spring scalar $p \in [0, 1]$** using $\text{phase}(p; a, b) = \operatorname{clamp}\!\left(\frac{p-a}{b-a}, 0, 1\right)$. Reverse playback happens in exact inverse order for free—and UI labels always track live $p$, never the target state.

---

### 2. Micro-Material Triad: Fold, Glare & Dynamic Shadow

![Micro-Material Triad: Cylindrical Fold, Analytic Normals, GGX Glare, and Dynamic Shadow](assets/fold_glare_geometry.svg)

A flipping card or paper bill breaks feel instantly if **any one** of these three layers is static:

1. **Cylindrical arch bulge** ($s \in [-0.5, 0.5]$ across card width $W$; centre leads, corners lag):
   $$z(s, \theta) = D(\theta)(1 - 4s^2), \qquad D(\theta, \text{fan}) = W\big(d_{\text{rest}} + d_{\text{flip}}|\sin\theta| + d_{\text{land}}\sin(\pi \cdot \text{fan})\big)$$
2. **Analytic surface normal** (zero CSS strip seams, ready for GLSL or Rust):
   $$\mathbf{n}(s) = \frac{\left(-\dfrac{\partial z}{\partial x},\; 0,\; 1\right)}{\sqrt{1 + \left(\dfrac{\partial z}{\partial x}\right)^2}}, \qquad \frac{\partial z}{\partial x} = -\frac{8D(\theta)\,s}{W}$$
3. **Angle-driven GGX specular glare + Schlick Fresnel** *(never wall-clock time-driven!)*:
   $$D_{\text{GGX}}(\mathbf{n}\cdot\mathbf{h}) = \frac{\alpha^2}{\pi\big((\mathbf{n}\cdot\mathbf{h})^2(\alpha^2 - 1) + 1\big)^2}, \qquad F(\mathbf{v}\cdot\mathbf{h}) = F_0 + (1 - F_0)(1 - \mathbf{v}\cdot\mathbf{h})^5$$
4. **Lift-driven contact shadow** (light upper-left; $\ell \in [0, 1]$):
   $$\text{scale}_x = 1 - 0.17\ell, \qquad \text{scale}_y = 1 + 0.55\ell, \qquad \alpha(\ell) = \alpha_0(1 - 0.48\ell)$$

---

### 3. Additional Mathematical Foundations

- **Cubic-Bezier Inversion (Newton-Raphson):** Solves $B_x(u) = t$ iteratively via $u_{k+1} = u_k - (B_x(u_k) - t)/B_x'(u_k)$ with bisection fallback inside [tools/fit_motion.py](tools/fit_motion.py).
- **Spacetime Kymographs (Adelson–Bergen $x$-$y$-$t$):** $K_Y(t, y) = I(x_0, y, t)$ and $K_X(t, x) = I(x, y_0, t)$ turn 60fps video motion directly into readable curves exposing easing, overshoot, stagger, and lip growth in one PNG.
- **Isometric Ground-Plane Projection (Material Particles):** $\mathbf{p}_{\text{screen}} = \mathbf{o} + g_x \mathbf{u} + g_y \mathbf{v}$ (Energy Cards v2: $\mathbf{u}=(0.885, 0.505)$, $\mathbf{v}=(0.460, -0.545)$) with frame-rate-normalized damping $d_{\Delta t} = d_{60}^{60\Delta t}$ and sorted-axis morph pairing.
- **Camera vs. UI Separation (Homography):** Compute $\mathbf{H}_{t \to t+1}$ via RANSAC (`q' ~ Hq`) strictly on keypoints *outside* foreground masks to isolate true UI motion from promo zoom/pan.
- **Color Palette Ramp:** Avoid muddy linear RGB grey between day and night by mixing a 3-stop dusk/dawn bell $w_{\text{dusk}}(n) = \sin(\pi n)$ (or interpolating in OKLab).

---

## ⚡ First-Principles Bridge: 0s & 1s → World Models → Inverse Graphics

![From 0s and 1s to Fluid Motion — Two Paths, One Bridge](assets/zero_to_motion.svg)

We added a dedicated three-part deep-research track answering *how GPUs actually create motion without code* and *how we steal that exact gradient math to synthesize compact interactive code*:

1. **[How GPUs & Video Models Actually Work](research/HOW_VIDEO_MODELS_WORK.md)** — From `0`/`1` bits & `fp16`/`fp8` floats → parallel GPU matrix multiply (`Y = XW + b`) → **3D VAE** latent compression → **DiT spacetime tokens & self-attention** → **Flow Matching** ($\mathbf{v} = z_1 - z_0$) → fluid pixels.
2. **[V-JEPA 2, World Models & Intuitive Physics](research/WORLD_MODELS_AND_JEPA.md)** — Why **latent prediction** (`JEPA`) beats pixel generation for visual intelligence (ignoring irrelevant noise, learning causality & permanence), `V-JEPA 2-AC` action conditioning, and `IntPhys 2` / `CausalVQA`.
3. **[Differentiable Physics, Inverse Graphics & Visual Program Synthesis](research/DIFFERENTIABLE_PHYSICS_AND_SYNTHESIS.md)** — **Kolmogorov complexity / MDL** (*10 MB MP4 → 2 KB interactive program*), **Mitsuba 3**, **nvdiffrast**, **Taichi**, **DreamCoder**, and **Signed Distance Fields (SDFs)**.

### Working Inverse-Graphics Proof (`tools/inverse_shader_demo.py`)

![Inverse Graphics Demo — Target vs Wrong Initial Guess vs Recovered vs 6x Error](assets/inverse_graphics_result.png)

Starting from a **wrong flat/matte/mis-lit guess** (`k=75` vs `140`, `c=22` vs `15`, `d_flip=0.03` vs `0.16`, `roughness=0.62` vs `0.30`, `glare=0.20` vs `0.85`, `light_x=+0.30` vs `-0.55`), `tools/inverse_shader_demo.py` optimizes **purely against rendered RGB pixels** (20 evaluations) and recovers all 6 physics + shader parameters (`pixel_rmse: 0.08065 → 0.00000`). *(Honest note: synthetic same-model recovery proving the gradient math; real videos add `CoTracker3`/`SAM 2`, perceptual `FLIP`/`DISTS` losses, and photographic albedo.)*

---

## 📚 Research Foundations

Full citations, takeaways, and ecosystem comparisons live in [research/RESEARCH_PAPERS.md](research/RESEARCH_PAPERS.md) and [VIDEO_MODELS.md](VIDEO_MODELS.md).

| Domain | Key Papers / Models / Thinkers | Why It Matters Here |
|---|---|---|
| **Human Vision & Neuroscience** | Hoffman (*Visual Intelligence*), Gibson ($\tau$ optic flow), Helmholtz (unconscious inference), Marr (primal sketch), Adelson & Bergen ($x$-$y$-$t$ motion energy), Rao & Ballard (predictive coding), Friston (free energy / surprise), Gestalt (common fate) | Frames perception as active 3D/material construction, residual surprise, and spatiotemporal energy. |
| **Long-Range Point Tracking** | **CoTracker3** (Meta AI), **AllTracker** (ICCV 2025), **TAPIR** (DeepMind) | Replaces drifting frame-to-frame flow as primary signal; tracks corner lag vs. bulge & occlusions. |
| **Optical Flow & Motion Prior** | **SEA-RAFT** (ECCV), **RAFT** (ONNX), **Flow4Agent** (TGO/MTP tokens) | Dense confidence-weighted flow for grass, sweeps, particles, and attention pruning. |
| **Segmentation & Layering** | **SAM 2 / SAM 3 (3.1)**, **SAMURAI**, background homography | Separates camera zoom from UI motion and identifies moving layers to strip from assets. |
| **Intrinsic Decomposition** | **RGB↔X / V-RGBX** (SIGGRAPH), **Marigold IID** | Isolates albedo vs. normals, roughness, glare, and shadow residuals from keyframes. |
| **Perceptual Diff Metrics** | **FLIP** (NVIDIA/Disney), **DISTS**, **LPIPS**, **FVD** | Catches glare/shadow/edge defects while tolerating harmless sub-pixel AA shifts. |
| **VFI Caution** | **RIFE**, **GIMM-VFI** (LPIPS variants) | Useful for organic footage only—avoid over crisp UI text (ghosts/smears letters). |
| **Related Open Ecosystem** | `animation-video-to-code`, `motiscope`, `animation-reverse-engineering`, `reanimate`, `rea-video`, `ply2d` | Agent-skill workflows, exact time picking, shot teardowns, and zero-WebGL 2.5D sprites. |

> **Honesty rule:** We explicitly distinguish concepts/models we *apply mathematically* from tools actually *installed and executed* locally. Never claim fluid video watching.

---

## 🛠️ Rendering Stack

**Rule:** Choose renderer by **motion physics**, not habit. Ready-to-copy shaders and code live in [research/RENDERING_STACK.md](research/RENDERING_STACK.md).

| Physics Requirement | Renderer | Role in Repo |
|---|---|---|
| 3D curved fold, curl, analytic normals, GGX glare | **Three.js + GLSL** | Eliminates CSS strip seams & `preserve-3d` flattening traps |
| 1k–100k interactive spring particles | **Three.js `Points` (+ WebGPU compute)** | GPU drawing + momentum/pointer fling + smooth morphs |
| Heavy physics, 15k+ particles, zero-GC 120Hz loops | **Rust → WASM (`rust/vim-physics/`)** | Shared math crate (`DampedSpring`, RK4, `CylindricalFold`, `ParticleField`) |
| Multi-phase timelines, slow-mo, deterministic seek | **GSAP** | Single clock with `window.__motion.seek(t)` for diffing |
| Spring UI state, gestures, shared-element morphs | **Motion / Framer Motion** | Single spring progress `p` driving all phase segments |
| Crisp light vector overlays (blades, sparks, glow) | **Canvas2D** | Composited cleanly over generated photographic scenes |
| Lightweight isometric / pixel / fake-3D rigs | **`ply2d` (MIT)** | Zero-WebGL 2.5D sprite stacking |
| Simple transforms & opacity | **CSS / WAAPI** | Zero-JS compositor-thread motion |

---

## 🧬 Self-Evolving Loop (Hermes-Style)

Inspired by **Hermes Agent** (*Nous Research*), this repo separates **persistent memory** (`memory/history.jsonl`, `DATA.md`, `LESSONS.md`) from **executable procedures** (`SKILL.md`, `tools/`, `components/`) and runs a verification gate on every update:

- **One-command log + check + sync:** `tools/evolve.py` appends feel scores & failure tags, runs `tools/self_check.py`, and syncs the global skill.
- **Built-in Curator (`--curate`):** monitors file bloat, average feel score, and recurring failure tags (currently flagging **`shading` 3×, `icons` 2×, `material` 2×**).
- **Evolution Ledger:** See [EVOLUTION.md](EVOLUTION.md) (`v0 → v11`, every real bug caught & fixed).
- **AAA Game Animation Math:** [research/AAA_GAME_ANIMATION.md](research/AAA_GAME_ANIMATION.md) — **Daniel Holden (*The Orange Duck*)** exact `halflife` critically-damped springs + zero-lag `Inertializer` + future *UI Motion Matching* (`components/spring.js`, `rust/vim-physics/`).
- **2026 Research Integration:** **ZeroFrame v1.0** (`tools/zeroframe_test.py`), *Machine Intelligence Research* (July 2026), **Motion Prompting** (CVPR), **3-frame differencing** (`motion_heat_3frame.png`), **TJER 2025** duplicate/VFI input gate, and *Sculta / Bob / Rust3D* pure-Rust engine blueprint.

---

## ⚡ Quick Start

### 1. Python Phase-1 Toolkit (One-Command Brief — CPU-only, zero GPU needed)

```bash
pip install -r tools/requirements.txt

# FASTEST: one command -> kymographs + 2f/3f heat + flow/div/curl + VFI gate
#          + auto-phase spring/bezier + jerk + design tokens -> MOTION_BRIEF.md
python tools/run_pipeline.py reference.mp4 -o out/ref

# Hand out/ref/MOTION_BRIEF.md + kymograph_yt.png + contact_sheet.png + motion_heat_3frame.png
# to ANY coding model (frontier OR lightweight) before it writes code!

# Run full regression suite (12 checks: Python + JS + SVGs + links + skill sync)
python tools/self_check.py

# ZeroFrame motion-only sanity test (verifies motion detection on pure noise frames)
python tools/zeroframe_test.py

# Hermes-style Curator audit & evolution logger
python tools/evolve.py --curate
python tools/evolve.py --motion "Name" --feel 9 --source "6s 60fps" --physics "235/25" --tags "polish" --note "What worked & fixed" --sync
```

**Verified Results:**
- **Real video (`1080×1080` `60fps` Calendar Popover):** **`7/10` → `9/10 ⭐`** (`PopoverNotchCard.js` extracted & promoted).
- **Looping clip (`--auto-phase`):** isolated `[0.2167s, 0.8000s]` → **`k=242.42, c=25.91, t0=0.3008s, R²=0.99999`**.
- **ZeroFrame motion-only test:** recovered exact shift **`[2, 1]`** (`mask_iou = 0.8926`, `passed: true`).
- **Inverse graphics proof (`inverse_shader_demo.py`):** **`pixel_rmse 0.08065 → 0.00000`** in 20 evals.

### 2. Rust / WebAssembly Physics Crate (`rust/vim-physics/`)

```bash
cd rust/vim-physics
cargo test                                         # native unit tests
wasm-pack build --target web -- --features wasm    # browser ESM module
```

*(Note: Rust crate was authored cleanly with zero required dependencies and optional `wasm-bindgen`, awaiting local verification on a machine with `cargo` installed.)*

---

## 🎯 Experiments

| Experiment | Source | Fitted / Measured Physics | Key Breakthrough | Feel |
|---|---|---|---|---|
| **Calendar Popover** | 6s @ 60fps (`1080×1080`) | `235/25` ($\zeta=0.815$), ~2px overshoot, jerk `-2.782` | Concave U-lobe notch (`83/53px`), 12 rings on top, delayed fade `p:0.54→0.92`, `Inter` polish | **`9/10` ⭐** |
| **VELUM 2026 Weather Card** | 10.3s @ 57fps (`1542×1266`) | `43×54` grid (`20px` FFT), `~28fps` stepped, `halflife 0.08s` cursor spring | 3f heat traced cursor + exclusion zones, **`V E L U M` shoreline ramp**, fast random inner churn (`13.5 Hz`) | **`9/10` ⭐** |
| **Calendar Roll** | 5s @ 60fps | `~0.7s` roll → `0.4s` odometer | Strict phase separation, cylinder lip growth, camera zoom separated | pending |
| **Referral Bonus Split** | 5s @ 60fps | `55/13` ($\zeta=0.876$), flip `1.0–1.2s`, fan `1.5–1.7s` | Single `p`, fresh photo bills, medallion crossfade, fold + glare + dynamic shadow | pending |
| **Energy Cards v1 → v2** | 16.8s @ 60fps | GSAP `16.8s`, Three.js `2,600` pts/card, `k=0.042 d=0.845`, `R=0.34W` | Bladeless turbines, truckless depot, 3-stop day→dusk→night, value-change burst | pending |
| **Tilt Rotor Grass** | — | pending measurement | Tracked in handoff; awaiting frame extraction & post-mortem | pending |

---

## 🗺️ Repository Map

```text
visual-intelligence-motion/
├── README.md                          # You are here
├── SKILL.md                           # Production Agent Skill (6-step protocol)
├── AGENT_HANDOFF.md                   # Fast bootstrap card for new sessions
├── ARCHITECTURE.md                    # 6-layer system architecture & stack matrix
├── LESSONS.md                         # Living post-mortem log & hard rules
├── EVOLUTION.md                       # Generation changelog (v0 → v11) & bugs fixed
├── DATA.md                            # Experiment dataset table
├── PRESETS.md                         # Verified spring & particle presets
├── BENCHMARK.md                       # Quantitative rubric & failure taxonomy
├── HUGGINGFACE.md                     # Open vision/flow/segmentation/IID models
├── VIDEO_MODELS.md                    # Video DiT notes & WebGPU limits
├── assets/
│   ├── pipeline_architecture.svg      # 6-layer closed-loop diagram
│   ├── spring_regimes.svg             # Analytical step-response curves (all 6 presets)
│   ├── fold_glare_geometry.svg        # Fold bulge, analytic normals, GGX glare, shadow
│   ├── zero_to_motion.svg             # 0s & 1s → Video DiT vs. Inverse Graphics bridge
│   └── inverse_graphics_result.png    # Verified pixel-to-physics/shader recovery grid
├── research/
│   ├── RESEARCH_PAPERS.md             # Vision science, SOTA models, metrics, repos
│   ├── PHYSICS_AND_MATH.md            # ODEs, RK4, Bezier, fold, GGX, shadows, homography
│   ├── INTERACTION_AND_FLUID.md       # Jerk, div/curl fields, flick projection, rubber-band
│   ├── AAA_GAME_ANIMATION.md          # Inertialization, exact halflife springs, Motion Matching
│   ├── HOW_VIDEO_MODELS_WORK.md       # 0s & 1s, GPUs, 3D VAE, DiT attention, flow matching
│   ├── WORLD_MODELS_AND_JEPA.md       # V-JEPA 2, latent prediction, intuitive physics
│   ├── DIFFERENTIABLE_PHYSICS_AND_SYNTHESIS.md # MDL, Mitsuba/nvdiffrast/Taichi, SDFs
│   └── RENDERING_STACK.md             # Three.js GLSL, GSAP, Motion, WebGPU, Rust/WASM
├── memory/
│   └── history.jsonl                  # Structured Hermes-style evolution event log
├── templates/
│   └── motion_spec.template.md        # Pre-code dense motion spec template
├── components/
│   ├── README.md                      # Reusable feel-engine library guide
│   ├── spring.js                      # DampedSpring (RK4), exact halflife, Inertializer
│   ├── PopoverNotchCard.js            # 9/10 verified concave notch popover + delayed fade
│   ├── TopoGlyphField.js              # 9/10 verified FBM weather-glyph field + wake trails
│   ├── CurvedFoldCard.js              # Three.js fold + analytic normals + GGX + shadow
│   ├── LiquidNotchSDF.js              # Infinite-res SDF smin notch/lobe shader
│   ├── MaterialParticles.js           # Ground-plane particles, morph sort, Canvas2D fallback
│   └── OdometerDigit.js               # Single-step digit roll with fade/blur mask
├── tools/
│   ├── requirements.txt               # Phase-1 CPU deps + optional Phase-2/3 notes
│   ├── run_pipeline.py                # ONE-COMMAND orchestrator -> MOTION_BRIEF.md
│   ├── analyze_motion.py              # Kymographs, 2f/3f heat, flow/div/curl, VFI gate, CSV
│   ├── extract_tokens.py              # Palette, scrim, contrast & warmth polish tokens
│   ├── fit_motion.py                  # Analytical spring & cubic-bezier optimizer
│   ├── kinematics_check.py            # Velocity, accel, jerk & minimum-jerk smoothness
│   ├── inverse_shader_demo.py         # Pixel → spring/fold/GGX/light recovery proof
│   ├── zeroframe_test.py              # ZeroFrame-style motion-only sanity benchmark
│   ├── evolve.py                      # Hermes-style logger, Curator audit & skill sync
│   ├── self_check.py                  # Full regression suite (Python + JS + SVG + links + skill)
│   └── diff_viewer.py                 # SSIM, Edge Error, FLIP + interactive HTML viewer
└── rust/vim-physics/
    ├── Cargo.toml                     # Zero-dep core + optional `wasm` feature
    └── src/lib.rs                     # Springs, RK4, fold, GGX, shadows, ParticleField
```

---

<div align="center">

**Visualization is important. Physics makes it real. Measurement keeps it honest.**

</div>
