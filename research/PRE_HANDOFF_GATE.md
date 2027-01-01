# Autonomous Pre-Handoff Gate (Why Humans Shouldn't Have to Send Screenshots)

Across our hardest benchmarks (`PopUpBookFold`, `CylinderPortalCarousel`, `HoloPackTear`), the same pattern repeated:
the **first build looked good in our own head**, and only after the user uploaded screenshots did we spot what was missing.

## Root Causes Caught & Permanently Automated
| Mistake We Needed User Screenshots to Catch | Permanent Automated Guard |
|---|---|
| Only inspecting 3–5 cherry-picked keyframes (missing curling strips, back faces, hover morphs, card shuffles) | `pre_handoff_audit.py --ref-dir` requires full-timeline contact sheets covering **every interaction beat** |
| WebGL default `300×150` startup blur masked because QA resized viewport first | `webgl-startup-resize` blocker + initial-load QA before resizing |
| Wide desktop Chrome flattening lens warp tested only at `1.2:1` | `aspect-coupled-shader` blocker + mandatory `ASPECT_MATRIX` (`390×844`, `1280×800`, `16:9`, `2:1`, `1920×1080`) |
| Wrong optical-flow travel sign (`-X` instead of `+X`) | Verify dominant flow sign from `analyze_motion.py` *before* writing phase equations |
| Cream-colored `fillRect` gradient creating a visible box over radial backgrounds | `opaque-fade-rect-risk` warning → use `destination-out` on an offscreen scratch canvas |
| DOM hints/prompts occluded beneath higher-`z-index` fullscreen canvases | `canvas-zindex-label-check` warning → render strip labels directly on the peeling canvas |
| One-sided 3D props missing back seam/barcode when spinning past `90°` | `spin-missing-backface` warning → always build the real back face |

## Mandatory Command Before Showing ANY Demo
```bash
python tools/pre_handoff_audit.py path/to/index.html --ref-dir path/to/out
```
If `ok` is `false`, **fix every blocker before presenting the live URL.**

*(Also pairs with `tools/bob_bridge.py` single-run JSON geometry checks and `tools/sculta_bridge.py --lint` for 3D assets, plus `grammar/motion_blueprint.gbnf` so smaller/local models emit valid blueprints on the first try.)*
