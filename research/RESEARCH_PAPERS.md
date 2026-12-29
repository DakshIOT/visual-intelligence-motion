# Research Papers & Vision Foundations

> Goal: bridge **how human vision constructs motion** with **computational perception & inverse graphics** so an AI agent extracts true motion, geometry, material, and feel from reference videos instead of guessing from sparse screenshots.

---

## 1. Cognitive Science & Human Motion Perception

| Researcher / Work | Core Idea | Direct Engineering Application |
|---|---|---|
| **Donald Hoffman** — *Visual Intelligence* | Vision is active construction, not passive photography; the brain applies strict rules for form, depth, lighting, and motion. | Never trust raw frames alone; explicitly construct 3D geometry, fold depth, light direction, and shadow contact. |
| **James J. Gibson** — *Ecological Approach to Visual Perception* | Optic flow invariants and time-to-contact $\tau = z / \dot{z}$ guide perceived speed, approach, and impact. | Measure flow expansion/contraction and relative edge velocity to match perceived weight and approach speed. |
| **Hermann von Helmholtz** — *Unconscious Inference* | Perception resolves ambiguity (lighting vs. reflectance, 2D vs. 3D) via learned priors. | Separate albedo from shading/glare/shadows rather than baking glare into flat textures. |
| **David Marr** — *Vision* | Hierarchical representation: **primal sketch** (edges, zero-crossings) → **2½D sketch** (surface normals, depth) → **3D model**. | Extract Canny/Sobel edges & anchor silhouettes *before* fitting spring motion or shading. |
| **Adelson & Bergen (1985)** — *Spatiotemporal Energy Models for the Perception of Motion* | Motion lives as oriented energy in $(x, y, t)$ spacetime volume. | Build literal **X-T and Y-T kymograph slices** at native fps to expose easing curves, staggers, and phase boundaries in one image. |
| **Rao & Ballard (1999)** — *Predictive Coding* | Higher areas predict lower-level signals; only **prediction error (residual)** propagates upward. | Predict the next frame from rigid/spring motion and inspect the **residual** to isolate surprises, micro-bounces, jitter, or hidden layers. |
| **Karl Friston** — *Free Energy Principle* | Biological perception minimizes surprise (variational free energy). | Rank frames by motion residual / surprise so inspection focuses on phase transitions, edge-on flips, and landing flex. |
| **Gestalt Principles** — *Common Fate & Continuity* | Elements moving with coherent velocity/phase group perceptually; broken sync breaks grouping instantly. | Drive coupled elements (headline crossfade, shadow, glare, bill fold) from **one spring progress scalar `p`**. |

---

## 2. Long-Range Point Tracking & Optical Flow

**Key Shift:** Frame-to-frame optical flow ($t \to t+1$) drifts and loses identity across occlusions/flips. For UI motion reverse-engineering, **long-range point tracking** is the primary signal; optical flow is the secondary dense signal for particles/liquids/sweeps.

| Method / Paper | Repo / Source | Strength for Motion Reverse-Engineering |
|---|---|---|
| **CoTracker3** (Meta AI) | `facebookresearch/co-tracker` | Joint transformer tracking of point grids with occlusion/visibility masks; trained via pseudo-labeling on real videos. Best for tracking corners vs. center bulge on flipping cards, anchors, and spring overshoot. |
| **AllTracker** (ICCV 2025) | `alltracker.github.io` | Compact (~16M params) high-res **dense all-pixel** point tracking across hundreds of frames. Bridges optical flow and point tracking. |
| **TAPIR** (DeepMind) | `google-deepmind/tapnet` | Global matching + local refinement baseline for long-sequence sparse keypoint tracking. |
| **SEA-RAFT** (ECCV 2024) | `princeton-vl/SEA-RAFT` | Simple, fast, accurate RAFT upgrade using Mixture of Laplace loss + uncertainty/confidence map. Best secondary dense flow prior for grass, particle sweeps, fluids, and motion heat. |
| **RAFT** | `princeton-vl/RAFT` / OpenCV ONNX | Widely available ONNX export (`opencv/optical_flow_estimation_raft`) for CPU/lightweight pipelines. |
| **Flow4Agent** (ICCV) | `kevin-ssy/Optical-Flow-Guided-Feature` | Optical-flow motion priors via Temporal Granularity Optimization (TGO) & Motion Token Pruning (MTP) — guides *which* frames deserve dense attention. |

---

## 3. Object Isolation, Layering & Camera Separation

| Method | Purpose | Why It Matters |
|---|---|---|
| **SAM 2 / SAM 3 (3.1)** (Meta AI) | Promptable video object segmentation & tracking with streaming memory (point/box/text prompts). | Isolates foreground UI objects (front bill, back bill, turbine blades, truck) to measure z-order, overlap area, and pivot points, and informs which elements to *remove* from regenerated assets. |
| **Background Homography** (`cv2.findHomography`) | Computes frame-to-frame projective transform $\mathbf{H}_{t \to t+1}$ from keypoints *outside* moving foreground masks. | Separates promo-video camera zoom/pan from true UI motion (prevents the Calendar Roll camera-zoom confusion). |
| **SAMURAI / Motion-Augmented SAM** | Augments SAM 2 memory with Kalman-style motion models. | Better tracking stability during fast flips, motion blur, and temporary occlusions. |

---

## 4. Intrinsic Image Decomposition (Albedo, Normals, Glare, Shadow)

When motion timing matches but *feel* still looks fake, the culprit is almost always **material/lighting** (static box-shadow, missing raking light, flat sheen).

| Method | Venue / Source | Outputs |
|---|---|---|
| **RGB↔X** (and **V-RGBX** video extension) | SIGGRAPH / Adobe | Splits RGB into albedo, surface normals, roughness, metallicity, and lighting/shading; also synthesizes X→RGB. |
| **Marigold IID** | Hugging Face (`Marigold` appearance/lighting pipelines) | Diffusion-prior dense prediction of albedo, roughness, metallicity, shading, and surface normals per frame. |
| **Use in our pipeline** | Run on 3–5 keyframes (resting, mid-flip, peak glare, settled) | Measure glare band angle/width/peak alpha, normal curvature during fold, and contact/overlap shadow falloff directly from isolated shading channels. |

---

## 5. Perceptual Diff & Regression Metrics

Raw pixel MSE/L2 and PSNR punish harmless sub-pixel AA shifts while missing perceptually glaring shading errors. Use complementary perceptual metrics:

| Metric | Developed By | Best Use in Motion Verification |
|---|---|---|
| **FLIP** | NVIDIA / Disney | Gold standard for **CG, shaders, glare, shadows, and notch edges**. Models human visual acuity & color opponent channels and outputs a **spatial error heatmap** showing exactly what looks wrong. |
| **DISTS** | Ding et al. | Deep Image Structure & Texture Similarity. Tolerates tiny spatial misalignments while catching structural/texture mismatches—ideal for **moving UI regression checks**. |
| **LPIPS** | Zhang et al. | Deep feature similarity (VGG/AlexNet). Useful for **photographic material quality** checks; pair with structural checks because minor shifts spike scores. |
| **FVD** | Unterthiner et al. | Fréchet Video Distance — evaluates temporal consistency & distribution match across short clips. |
| **Trajectory RMSE & Peak Timing Error (ms)** | Custom (from point tracker) | Direct kinematic match: overshoot %, peak velocity frame, settle time (2% band), phase onset error. |

---

## 6. Video Frame Interpolation (VFI) Caveats

- **Native 60fps always beats interpolated fps.**
- **`RIFE`** (power-of-2 multipliers) and **`GIMM-VFI`** (continuous arbitrary-time implicit motion modeling) are great for smooth organic footage, **but optical-flow interpolation smears, ghosts, or doubles sharp high-contrast UI text and 1px borders.**
- **Mitigation:** Do not run VFI across crisp UI text unless masked out. If forced to inspect a 24–30fps clip in slow-mo, prefer **`GIMM-VFI` perceptual (LPIPS) variants** at a conservative 2× factor and verify text/notch geometry on **native** frames only.

---

## 7. Related Agent-Skill & Motion-to-Code Ecosystem

| Repo | Approach / Takeaway to Borrow |
|---|---|
| `woodlats/animation-video-to-code` | Optical flow + multimodal analysis → Framer Motion / React Native code. |
| `KumarSashank/motiscope` | Exact time-measurement & frame-picking plugin overcoming VLM timing hallucinations → GSAP/CSS/Framer/Lottie. |
| `scriptscrypt/animation-reverse-engineering` | Frame-by-frame motion dissection skill workflow. |
| `NiazMorshed2007/reanimate` | Structured reference-to-code animation skill. |
| `JuneYaooo/rea-video` | Shot-by-shot teardown and remake-plan schema. |
| `danielwh2/ply2d` | Zero-WebGL 2.5D sprite stacking (isometric/pixel/lightweight fake-3D). |

## 8. First-Principles AI, World Models & Inverse Graphics (Deep Track)

- **[HOW_VIDEO_MODELS_WORK.md](HOW_VIDEO_MODELS_WORK.md)** — Bits (`fp16`/`fp8`) → GPU SIMD/GEMM → 3D VAE latents → DiT spacetime attention → Flow Matching ODE (`v = z1 - z0`) → RGB pixels.
- **[WORLD_MODELS_AND_JEPA.md](WORLD_MODELS_AND_JEPA.md)** — **V-JEPA 2** (Meta AI, latent prediction, `V-JEPA 2-AC`, `IntPhys 2`, `CausalVQA`).
- **[DIFFERENTIABLE_PHYSICS_AND_SYNTHESIS.md](DIFFERENTIABLE_PHYSICS_AND_SYNTHESIS.md)** — **Kolmogorov complexity / MDL**, **DreamCoder**, **Mitsuba 3 (`Dr.Jit`)**, **nvdiffrast**, **Taichi**, **SDFs (`smin`)**, plus working proof [tools/inverse_shader_demo.py](../tools/inverse_shader_demo.py).

> **Honesty rule:** Always distinguish papers/repos we *study and apply mathematically* from tools actually *installed and executed* in the current environment.
