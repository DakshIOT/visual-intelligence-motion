# Evolution Log — Visual Intelligence Motion

> Tracks how the **Brain** (research & rules), **Engine** (Python/JS/Rust tools), and **Skill** (global Antigravity agent protocol) have evolved together from day 1 — including **real bugs caught and fixed**.

| Gen | Commit | What Evolved | Real Bug / Gap Solved |
|---|---|---|---|
| **v0 · Seed Notes** | `6ccc5d9` | 10 conceptual markdown files (`README`, `LESSONS`, `DATA`, `ARCHITECTURE`, `SKILL`, etc.) | Good philosophy, zero executable tooling or verified math |
| **v1 · Perception + Physics Core** | `5eeb457` | `research/` (papers, physics/math, Three.js/GSAP/Motion/Rust stack), `tools/` (`analyze_motion.py`, `fit_motion.py`, `diff_viewer.py`), `rust/vim-physics/` crate, `templates/motion_spec.template.md`, upgraded `SKILL.md` | Caught & fixed frame-0 **"vacated hole"** centroid bug using temporal-median background subtraction (`R² = 0.99998`) |
| **v2 · Visual Showcase** | `efbfc29` | 3 mathematically generated SVG diagrams (`pipeline_architecture`, `spring_regimes`, `fold_glare_geometry`), Mermaid workflow, LaTeX math `README.md` | Made architecture, damping curves, and fold/glare math instantly readable |
| **v3 · Fields & Interaction** | `38add69` | `research/INTERACTION_AND_FLUID.md`, `tools/kinematics_check.py` (velocity/accel/jerk, Min-Jerk), flow divergence/curl/coherence, fluid laws (`project_flick_target`, `rubber_band`) in Rust | Caught classic Farnebäck **aperture problem** on flat untextured rectangles; logged honestly |
| **v4 · First-Principles AI Bridge** | `eb7a89e` | `HOW_VIDEO_MODELS_WORK.md`, `WORLD_MODELS_AND_JEPA.md` (V-JEPA 2), `DIFFERENTIABLE_PHYSICS_AND_SYNTHESIS.md` (MDL/Mitsuba/nvdiffrast/Taichi/SDF), **`tools/inverse_shader_demo.py`** + proof PNG + `zero_to_motion.svg` | Proved gradient optimization recovers 6 hidden spring+fold+GGX+light params from pixels (`RMSE 0.08065 → 0.00000`) |
| **v5 · Model-Agnostic Brief** | `7e420de` | `tools/run_pipeline.py` (one command → **`MOTION_BRIEF.md`**) | Stops relying on top frontier models squinting at raw frames |
| **v6 · Feel Engines & Global Skill** | `ebb7895` | `components/` (`spring.js`, `CurvedFoldCard.js`, `LiquidNotchSDF.js`, `MaterialParticles.js`, `OdometerDigit.js`) + self-contained global Antigravity skill install | Eliminated rewriting fragile physics math from scratch every chat |
| **v7 · First Real `9/10` Build!** | `0f83245` / `5fb99a9` / `e3c3792` | Live run on `1080×1080` `60fps` Calendar Popover (**`7/10 → 9/10 ⭐`**), **`fit_motion.py --auto-phase`**, **`components/PopoverNotchCard.js`**, stacking-context/delayed-fade/polish rules | Fixed looping-clip `R² = -0.029 → 0.99999`, CSS stacking trap, toggle-after-scrub sync, and `Segoe UI`→`Inter` + spacing/color polish |
| **v8 · 2026 Research Batch** | `5a8bd1c` / `63c1656` | Integrated 10 unique sources + PDF + *Sculta/Bob/Rust3D* blueprint; **`tools/zeroframe_test.py`**, **3-frame differencing** (`motion_heat_3frame.png`), **`frame_integrity`** duplicate/VFI gate | Verified ZeroFrame motion-only shift `[2,1]` + `IoU = 0.8926` (fixed erosion/speckle via largest connected component + 1px dilate) |
| **v9 · AAA Game Animation** | `f68e51e` / `aa7e018` / `0224329` | `research/AAA_GAME_ANIMATION.md`, **`exactCriticallyDampedSpring` (`halflife`)**, **`Inertializer`** in JS & Rust, `.gitignore` | Caught & fixed Padé cubic tail error at `dt = 1.0s` (`99.495 → 99.9997`) using exact `exp()` |
| **v10 · Self-Check Suite** | `673919e` | `EVOLUTION.md` + `tools/self_check.py` validating every tool, JS engine, SVG, link, and global skill sync | Verified `9/9 PASS`; prevents silent regressions |
| **v11 · Hermes Evolution & Tokens** | `6aad6e0` / `613ed13` | `memory/history.jsonl`, `tools/evolve.py`, `tools/extract_tokens.py`, plus **2nd real `9/10` build** (`VELUM 2026` → `components/TopoGlyphField.js`) | Automated Hermes-style memory/skill/curator loop, surfaced surface/scrim tokens, and fixed `evolve.py` sync-before-check ordering |
| **v12 · Infinite Engine Registry & Inspora Queue** | `e8ee424` | **`components/registry.json`**, **`tools/engine_registry.py`**, dynamic registry check in `self_check.py`, `--engine` promotion in `evolve.py`, §7 engine routing in `MOTION_BRIEF.md`, plus curated **Inspora Motion** queue in `DATA.md` | Replaced fixed hardcoded component list with an unlimited self-growing engine registry; closed `TopoGlyphField` drift in `SKILL.md` |
| **v13 · Unfold Source Study & Auto Stack Selector** | `6cc02e8` | **Engine #8 `components/PopUpBookFold.js`** upgraded to `Dksie09/unfold`-grade math (`pageAnglesHalfFan`, `focusCameraAngle`, `projectIsoCardPoint`, `computeLayeredPopUpRise`, `PAPER_VERTEX/FRAGMENT_SHADER`), **`tools/stack_selector.py`**, **`research/STACK_DECISION_MATRIX.md`** | Matched `Dksie09/unfold` `floorApex` identically + captured 6 missing tricks & auto per-app language/stack routing |
| **v14 · Hybrid Asset Planner** | *(pushed with v15)* | **`tools/asset_planner.py`**, **`research/ASSET_GENERATION.md`**, wired into `run_pipeline.py` → `MOTION_BRIEF.md` §9; plus startup WebGL `resize()` lesson logged | Fixes `300×150` initial-load Three.js blur trap; equips *any* model with an explicit code-vs-image-model asset plan & auto-grounding rules |
| **v15 · Living Knowledge Canon & Research Math** | `f67fef6` | **`research/KNOWLEDGE_CANON.md`**, `expDecay`, `smoothMinPoly`, `curlNoise2D` in `components/spring.js`, `assets/infinite_evolution_loop.svg`, upgraded `README.md` | Grounded brain in verified science & turned 3 iconic algorithms into executable zero-dep primitives |
| **v16 · Camera/Shot Separation, Blueprint & Capture Harness** | *(this commit)* | **`estimate_camera_motion()`** (ORB + RANSAC pan/zoom/tilt/skew) & **`detect_shot_cuts()`** in `analyze_motion.py`, **`tools/scene_blueprint.py`** (`motion_blueprint.json` + closed-form spring keyframes), **`tools/capture_and_diff.py`** (multi-width manifest + `canvas.width` blur check + optional Playwright runner), wired into `run_pipeline.py` | Closed the last Phase-1 blind spots: promo zooms vs. UI motion, multi-shot clips, machine-readable blueprints & automated low-res canvas checks |

---

## How to Evolve Safely After Every Change
```bash
python tools/self_check.py
```
If all checks print `PASS`, sync to your global skill (`C:\Users\daksh\.gemini\config\skills\visual-intelligence-motion\`) and push to GitHub.

## Next Evolutionary Leaps
1. **`tools/extract_tokens.py`** — auto-measure palette/scrim hexes, corner radii, row gaps, and density ratios into `MOTION_BRIEF.md` (aim for `9/10` on **v1**, not v2).
2. **Auto camera-zoom vs. UI-action splitting** — RANSAC homography inside `analyze_motion.py`.
3. **`tools/capture_and_diff.py`** — exact DOM-box Playwright capture across `320/360/430/570/600` widths + `p = 0, 0.25, 0.5, 1.0`.
4. **Torture-test remaining engines** (`CurvedFoldCard.js`, `OdometerDigit.js`, `MaterialParticles.js`, `LiquidNotchSDF.js`) on real clips to `9/10`.
5. **Phase-2 GPU eyes** (`CoTracker3`, `AllTracker`, `SAM 2`, `Marigold IID` / `RGB↔X`) + **UI Motion Matching** as `DATA.md` scales.
