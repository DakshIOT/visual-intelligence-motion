# Agent Handoff
**Goal:** Perceive motion/animation/interaction accurately from reference videos and implement indistinguishable, feel-accurate interactive code in apps & websites.

**Read first:** `SKILL.md` → `ARCHITECTURE.md` → `LESSONS.md` → `research/RESEARCH_PAPERS.md` → `research/PHYSICS_AND_MATH.md` → `research/RENDERING_STACK.md` → `PRESETS.md` → `BENCHMARK.md` → `DATA.md` → `HUGGINGFACE.md` → `VIDEO_MODELS.md`.

**One flow:** reference video → `tools/analyze_motion.py` (frames, kymographs, energy heat, edges, trajectory) → optional GPU layer (CoTracker3/AllTracker, SEA-RAFT, SAM 2/3 + homography, RGB↔X/Marigold IID) → `tools/fit_motion.py` → fill `templates/motion_spec.template.md` → fresh photographic assets (animated parts removed) → choose renderer by physics (Three.js GLSL / GSAP / Motion / Canvas2D / ply2d / Rust-WASM `rust/vim-physics`) → build → `tools/diff_viewer.py` (widths `320/360/430/570/600`, open/mid/peak/settled) → Daksh feel `1–10` → update `LESSONS.md` / `DATA.md` / `PRESETS.md`.

**Experiments:** Calendar Popover, Calendar Roll, Referral Bonus Split, Energy Cards (v1 + v2 pixel redo), Tilt Rotor Grass (pending full log).

**Hard guardrails:** Never claim fluid watching. State frame-sampling limits honestly. Never substitute SVG/CSS illustrations for photographic references. Micro fold/glare/shadow details break feel. Push when Daksh says.
