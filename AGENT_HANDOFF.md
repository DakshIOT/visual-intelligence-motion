# Agent Handoff
**Goal:** Perceive motion/animation/interaction accurately from reference videos and implement indistinguishable, feel-accurate interactive code in apps & websites.

**Read first:** `SKILL.md` → `ARCHITECTURE.md` → `EVOLUTION.md` → `LESSONS.md` → `research/RESEARCH_PAPERS.md` → `research/PHYSICS_AND_MATH.md` → `research/AAA_GAME_ANIMATION.md` → `research/RENDERING_STACK.md` → `PRESETS.md` → `BENCHMARK.md` → `DATA.md` → `HUGGINGFACE.md` → `VIDEO_MODELS.md`.

**Health check:** `python tools/self_check.py` (verifies every tool, JS engine, SVG, link, and global skill sync).

**One flow:** reference video → `python tools/run_pipeline.py <video> -o out/job` (`MOTION_BRIEF.md`, kymographs, flow/div/curl, spring/bezier fit, jerk) → optional GPU layer (CoTracker3/AllTracker, SEA-RAFT, SAM 2/3 + homography, RGB↔X/Marigold IID) → fresh photographic assets (animated parts removed) → choose renderer by physics (Three.js GLSL / GSAP / Motion / Canvas2D / ply2d / Rust-WASM `rust/vim-physics`) → build → `tools/diff_viewer.py` (widths `320/360/430/570/600`, open/mid/peak/settled) → 5-gesture live test + Daksh feel `1–10` → update `LESSONS.md` / `DATA.md` / `PRESETS.md`.

**Experiments:** Calendar Popover, Calendar Roll, Referral Bonus Split, Energy Cards (v1 + v2 pixel redo), Tilt Rotor Grass (pending full log).

**Hard guardrails:** Never claim fluid watching. State frame-sampling limits honestly. Never substitute SVG/CSS illustrations for photographic references. Micro fold/glare/shadow details break feel. Push when Daksh says.
