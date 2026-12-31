# Hybrid Asset Generation Strategy (Image Models + Code)

**Core Rule:** **Code owns motion, physics, light & interaction. Image models own rich pixels that math cannot easily fake.** Combining both is how even lightweight coding models hit `9–10/10` visual quality without fighting endless hand-coded SVG/CSS hacks.

## The 3-Tier Split
| What Needs to Appear | Best Tool | Why |
|---|---|---|
| **Motion, curves, springs, 3D folding, glare, dynamic shadows, cursor physics, live digits** | **Code (`components/` + GLSL/Canvas2D/SVG)** | Image models cannot react at 120Hz, inherit drag velocity, or fold rigid origami |
| **Clean UI icons, arrows, simple brand marks, borders, notches** | **Vectors (SVG / Lucide / Simple Icons)** | Infinite sharpness, tiny bytes, crisp styling & dark/light theming |
| **Photos, portraits, rich materials (grass/wood/metal/paper), characters, hand-drawn props/stickers, coins, complex micro-graphics** | **Image Model (pluggable)** | Beats hand-coded SVG polygons by 10× in minutes — fixes recurring `material` & `icons` failure tags |

## Proven Examples From Our Own Repo
- **`Calendar Popover` (`9/10`):** Vector-first (`Inter` + crisp brand marks + single SVG notch). Zero raster images needed.
- **`VELUM 2026` (`9/10`):** Code-first (`Canvas2D` FBM glyph field). Procedural math beat any static image.
- **`Interactive folding rooms` (`PopUpBookFold`):** *Procedural* ink cutouts worked cleanly — **AND** swapping in image-model **die-cut illustrated stickers** (on `#FFFFFF`, alpha-cut + white sticker rim + auto-grounded bottom edge!) lets you turn any room theme (cyberpunk, coffee shop, wedding, nursery) into a pop-up book in minutes!
- **`Referral Bonus Split` & `Energy Cards`:** **Hybrid / Asset-Heavy** — photographic plates & crisp props generated fresh with moving parts stripped out!

## The 4 Hard Rules for Generated Assets
1. **No-Doubling Law:** Never bake moving parts (turbine blades, trucks, digits, cursors, glare streaks, drop shadows) into a static generated background plate. Code owns *everything* that moves.
2. **Pure `#FFFFFF` Cutout Rule:** Generate standalone props/stickers on a flat solid `#FFFFFF` (or transparent) background with generous margin and zero cast floor shadow.
3. **Auto-Ground Bottom Edge:** Always trim transparent bottom padding so a cutout's lowest painted pixel sits flush on `y = 0` (fixes the floating-furniture bug caught in `PopUpBookFold` v2!).
4. **Visual QA Gate First:** Open and inspect **every** generated image (text spelling, orientation, lighting, stray artifacts) before wiring it into code.

## Model-Agnostic Provider Adapters
`tools/asset_planner.py` never locks you to one AI tool:
- **Antigravity:** Built-in `image-generator` subagent (Nano Banana)
- **Gemini API:** `gemini-2.5-flash-image` / Imagen
- **Local / External:** Flux, SDXL, ComfyUI, OpenAI image generation
- **No image tool available?** Fall back cleanly to procedural Canvas2D/SVG and flag the asset swap for later.

## Run It
```bash
python tools/asset_planner.py --motion "3d paper pop-up room book with bed desk fridge and flowers"
python tools/asset_planner.py --motion "referral bonus photo card flip with coins"
```
`tools/run_pipeline.py` runs `asset_planner.py` automatically and writes **§9 Hybrid Asset Plan** right inside `MOTION_BRIEF.md`.
