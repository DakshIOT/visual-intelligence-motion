<div align="center">

# 👁️ Visual Intelligence Motion

### One step closer to seeing, understanding, and coding motion like a human

![Research](https://img.shields.io/badge/research-living-blue) ![Physics](https://img.shields.io/badge/motion-physics%20%26%20math-purple) ![Vision](https://img.shields.io/badge/vision-intelligence-green) ![Skill](https://img.shields.io/badge/agent-skill-orange)

**AI samples frames. Humans construct motion.**

</div>

---

## 🧠 Why
Minor discrepancies break feel—wrong notch geometry, desynced crossfades, rigid flips, static shadows, or flat text over a living material. **Visualization and physics first, code second.**

## 🔁 One Flow
```
Reference Video
  → Dense Frames & X-T / Y-T Kymographs (Adelson–Bergen)
  → Motion Energy Heat + Residual/Surprise
  → Point Tracking (CoTracker3 / AllTracker) & Flow (SEA-RAFT)
  → Object Masks (SAM 2/3) + Background Homography (UI vs. Camera)
  → Intrinsic Decomposition (RGB↔X / Marigold IID: albedo vs. glare/shadow)
  → Spring / Bezier Physics Fit (tools/fit_motion.py)
  → Dense Motion Spec (templates/motion_spec.template.md)
  → Fresh Photographic Assets (animated parts removed)
  → Renderer by Physics (Three.js GLSL / GSAP / Motion / Canvas2D / ply2d / Rust-WASM)
  → Quantitative & Visual Diff (tools/diff_viewer.py: SSIM / Edge / FLIP / DISTS)
  → Human Feel Test (1–10)
  → Update LESSONS + DATA + PRESETS + SKILL
```

---

## 🗺️ Repository Map

### Core Docs & Agent Skill
| File | Purpose |
|---|---|
| [SKILL.md](SKILL.md) | Production agent skill (`visual-intelligence-motion`) encoding the full protocol |
| [AGENT_HANDOFF.md](AGENT_HANDOFF.md) | Fast bootstrap card for starting a new agent session |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 6-layer system architecture & renderer decision matrix |
| [LESSONS.md](LESSONS.md) | Living log of mistakes, pixel re-audits, corrections & hard rules |
| [DATA.md](DATA.md) | Motion experiment dataset & measured parameters |
| [PRESETS.md](PRESETS.md) | Verified spring presets with exact $\omega_n$, $\zeta$, overshoot %, and settle time |
| [BENCHMARK.md](BENCHMARK.md) | Quantitative diff rubric & failure taxonomy |
| [HUGGINGFACE.md](HUGGINGFACE.md) | Open models for tracking, flow, segmentation, intrinsic shading & VFI |
| [VIDEO_MODELS.md](VIDEO_MODELS.md) | Video DiT architecture notes, open weights & WebGPU limits |

### Deep Technical References
| File | Purpose |
|---|---|
| [research/RESEARCH_PAPERS.md](research/RESEARCH_PAPERS.md) | Neuroscience + vision papers (Hoffman, Gibson, Helmholtz, Marr, Adelson–Bergen, Rao–Ballard, Friston, Flow4Agent, CoTracker3, AllTracker, SEA-RAFT, SAM 2/3, RGB↔X, Marigold IID, FLIP, DISTS) |
| [research/PHYSICS_AND_MATH.md](research/PHYSICS_AND_MATH.md) | Exact ODEs, damping regimes, RK4, cubic-bezier inversion, cylindrical fold normals, GGX glare, dynamic shadows, isometric projection, kymographs, homography, Savitzky-Golay |
| [research/RENDERING_STACK.md](research/RENDERING_STACK.md) | Copy-ready patterns for Three.js/GLSL shaders, GSAP master timelines, Motion/Framer single-progress `p`, WebGPU, Canvas2D, `ply2d`, and Rust/WASM |
| [templates/motion_spec.template.md](templates/motion_spec.template.md) | Mandatory dense motion spec filled before writing animation code |

### Executable Tools & Physics Crate
| Path | Purpose |
|---|---|
| [tools/analyze_motion.py](tools/analyze_motion.py) | CPU video analyzer → `kymograph_xt/yt.png`, `motion_heat.png`, `flow_peak.png`, `edges_*.png`, `contact_sheet.png`, `motion_energy.csv`, `trajectory.csv`, `telemetry.json` |
| [tools/fit_motion.py](tools/fit_motion.py) | Fits exact damped harmonic oscillator (`k, c, ζ, ω_n, PO%, T_s`) and CSS `cubic-bezier(...)` with RMSE & R² comparison |
| [tools/diff_viewer.py](tools/diff_viewer.py) | Computes SSIM, Sobel edge error, MAE/RMSE (+ optional NVIDIA FLIP) and emits self-contained split-wipe / onion-skin / heatmap HTML viewer |
| [rust/vim-physics/](rust/vim-physics/) | Zero-dep Rust physics core (`DampedSpring`, RK4, `CylindricalFold`, `ggx_specular`, `ParticleField`, isometric projection) with optional `wasm-bindgen` feature |

---

## ⚡ Quick Start (Python Phase-1 Tools)
```bash
pip install -r tools/requirements.txt

# 1. Analyze a reference video
python tools/analyze_motion.py reference.mp4 -o out/ref

# 2. Fit exact spring & cubic-bezier parameters
python tools/fit_motion.py out/ref/trajectory.csv --col cy
# or test synthetic recovery:
python tools/fit_motion.py --demo

# 3. Compare built render against reference crop
python tools/diff_viewer.py ref_frame.png build_frame.png -o out/diff
```

## 🎯 Experiments
- **Calendar Popover Motion** — notch lobe, rummy-card icons, spring `235/25`
- **Calendar Roll Motion** — paper cylinder lip, single-step odometer, ~`0.7s` roll
- **Referral Bonus Split** — single progress `p` (`55/13`), photographic assets, cylindrical fold + glare + dynamic shadows
- **Energy Cards (Particle Grass)** — 3 isometric cards, GSAP 16.8s loop, Three.js 2,600 pts/card, CPU spring dispersal, dusk/night palette
- **Tilt Rotor Grass** — tracked in handoff (pending dataset log & post-mortem)

---

<div align="center"><b>Visualization is important. Physics makes it real. Measurement keeps it honest.</b></div>
