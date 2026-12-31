# Living Knowledge Canon — Science, Math, Papers, Books & Craft

> Our permanent research-to-code bridge. Every concept here maps directly to **executable math, engine primitives, or perception rules** inside this repo — never just passive bookmarks.

---

## 1. Human Vision & Neuroscience (*Why Feel Breaks*)
| Concept | Science | Direct Motion Rule in This Repo |
|---|---|---|
| **Beta Movement vs. Phi Phenomenon** | Gestalt apparent motion (Wertheimer 1912): static frames at tight intervals fuse into *one moving object* (Beta) or *objectless pure motion* (Phi) | High consistent cadence matters more than raw FPS; duplicate/VFI-blended frames break Beta fusion (`frame_integrity` gate in `analyze_motion.py`) |
| **Flash-Lag Effect** | ~`80–100 ms` neural latency causes the brain to **extrapolate moving objects ahead in time** | Laggy transitions feel broken/floaty; live drag/flick must preserve velocity & extrapolate (`projectFlickTarget`) |
| **Smooth Pursuit vs. Saccades** | Eyes track smooth arcs easily; sudden teleport cuts trigger disruptive saccades | Origin-aware transitions (`PopoverNotchCard`), curved trajectories, and continuous progress `p` prevent eye-strain |
| **Disney's 12 Principles** (*The Illusion of Life*, Thomas & Johnston 1981) | Squash & stretch, anticipation, slow-in/slow-out, arcs, follow-through, staging | Never jump states linearly; stagger coupled elements (`delay`/`phaseProgress`) and stage attention |

---

## 2. Physics, Math & Classic Algorithms (*What Actually Moves*)
| Source | Core Equation / Algorithm | Repo Integration |
|---|---|---|
| **Freya Holmér** — *Lerp Smoothing Is Broken* | Frame-rate-independent exponential decay: `b + (a - b) * exp(-decay * dt)` | **`components/spring.js` → `expDecay()`** *(implemented!)* |
| **Inigo Quilez** — *Smooth Minimum / SDF Bible* | Polynomial `smin(a, b, k)` + analytical AA distance fields | **`components/spring.js` → `smoothMinPoly()`** & `LiquidNotchSDF.js` *(implemented!)* |
| **Robert Bridson (2007)** — *Curl-Noise for Procedural Fluid Flow* (SIGGRAPH) | Divergence-free incompressible field `v = (∂ψ/∂y, -∂ψ/∂x)` from smooth noise | **`components/spring.js` → `curlNoise2D()`** *(implemented!)* |
| **Matthias Müller, Miles Macklin & Jan Bender** — *XPBD* & *Ten Minute Physics* | Compliance $\alpha = 1/k$ makes cloth, soft bodies & rigid contacts **timestep- & iteration-independent** | **Next engine target:** `RigidCapsulePhysics` (`gift stocks`) & Verlet/XPBD cloth |
| **Daniel Holden (*The Orange Duck*)** | Exact `halflife` critically-damped spring + **Inertialization** zero-lag blend | `exactCriticallyDampedSpring`, `Inertializer` in JS & Rust *(implemented!)* |
| **Dksie09 (`unfold`)** | Rigid-origami floor apex `r = S/cos(θ/2)`, `y = √(2S² - r²)` + ortho 32° iso cards | `components/PopUpBookFold.js` *(implemented!)* |

---

## 3. Research Papers (2024–2026 Vision, Tracking & Physics)
| Paper | Venue | Key Idea | How We Use It |
|---|---|---|---|
| **PhysGaussian** (Xie et al.) | CVPR 2024 | MPM physics directly inside 3D Gaussians (*"what you see is what you simulate"*) | Inspiration for coupling appearance & material physics (`MaterialParticles`) |
| **Spring-Gaus** (Zhong et al.) | ECCV 2024 | Elastic 3D spring-mass kernels; **decouples physics learning from appearance learning** | Mirrors our inverse-graphics rule: fit curves first, shade second! |
| **Track4Gen** (Jeong et al.) | CVPR 2025 | Joint video diffusion + point tracking stops appearance drift | Future bridge: export dense trajectories for video-model **Motion Prompting** |
| **AllTracker** (Harley et al.) | 2025 | High-resolution efficient dense all-pixel long-range tracking | Phase-2 GPU perception wrapper upgrade beyond CPU Farnebäck |
| **CoTracker3 / SEA-RAFT / SAM 2 / V-JEPA 2 / ZeroFrame** | 2024–2026 | See [RESEARCH_PAPERS.md](RESEARCH_PAPERS.md) & [WORLD_MODELS_AND_JEPA.md](WORLD_MODELS_AND_JEPA.md) | Tracked in full roadmap + `tools/zeroframe_test.py` (`IoU = 0.8926`) |

---

## 4. Modern Design Engineering & Taste (*The 7→10 Gap*)
- **Rauno Freiberg — *Invisible Details of Interaction Design*** ([rauno.me](https://rauno.me/craft/interaction-design)): physical metaphors, spatial continuity, velocity momentum, intent-driven UI (skip repeat animations when users spam actions).
- **Emil Kowalski — *Animations on the Web*** ([animations.dev](https://animations.dev/)):
  - Prefer **springs** over fixed millisecond timers for interruptible UI.
  - **Never animate from `scale(0)`** — start from `0.90–0.95` (real objects retain form).
  - Use **origin-aware scaling** from the exact trigger element.
  - Tactile micro-press **`scale(0.97)`** on active buttons.

---

## 5. Essential Books & Interactive Visual Teachers
- **Books:**
  - *The Illusion of Life* — Thomas & Johnston (12 Principles)
  - *Real-Time Rendering* — Akenine-Möller et al. (GGX, Fresnel, shadows, tone mapping)
  - *Fluid Simulation for Computer Graphics* — Robert Bridson (curl noise, advection, projection)
  - *The Nature of Code* — Daniel Shiffman (forces, springs, particles, steering)
  - *The Book of Shaders* — Patricio Gonzalez Vivo & Jen Lowe (GLSL fundamentals)
  - *Game Physics Engine Development* — Ian Millington (impulses, contacts, resting stability)
- **YouTube / Interactive Labs:**
  - **Matthias Müller — *Ten Minute Physics*** ([demos](https://matthias-research.github.io/pages/tenMinutePhysics/)) — single-file JS XPBD, cloth & rigid bodies
  - **Freya Holmér** — *Lerp Smoothing Is Broken*, *Math for Game Devs*, Bézier & splines
  - **Inigo Quilez** — SDF primitives, smooth mins, analytical AA & procedural noise
  - **Sebastian Lague / Acerola / Bartosz Ciechanowski / Red Blob Games** — visual math, shaders & interactive physics intuition

---

## 6. Daily Research → Code Evolution Protocol
1. **Discover** 1 paper, video, algorithm, or **Inspora Motion** clip targeting a recurring Curator tag (`python tools/evolve.py --curate`) or a `NEW_ENGINE_GAP`.
2. **Distill the exact equation** (never vague adjectives!) and log it here or in `research/`.
3. **Implement** the smallest reusable primitive in `components/` (registered via `tools/engine_registry.py --add`) or `tools/`.
4. **Torture-test** on a real video + browser QA across desktop & `390px` mobile.
5. **Score & Gate:** log Daksh's `1–10` feel score via `python tools/evolve.py`, run `python tools/self_check.py`, sync global skill, and push.
*(Tip: in Antigravity, use `/schedule` or the automation setup to run a weekly/daily research digest against `DATA.md` + Curator alerts automatically!)*
