# Benchmark & Failure Taxonomy

Use this rubric on every replication before presenting as "done" or logging `Feel` in [DATA.md](DATA.md).

## 1. Quantitative Metrics
| Metric | Tool | Good Target | What It Catches |
|---|---|---|---|
| **Timing error (ms)** | `analyze_motion.py` phase table vs. build | `≤ ±33 ms` (±2 frames @ 60fps) | Early/late swaps, wrong stagger, sluggish roll |
| **Trajectory RMSE** | `fit_motion.py` / `CoTracker3` | `≤ 0.02` normalized | Wrong easing family, missing bounce |
| **Overshoot error (%)** | `fit_motion.py` | `≤ ±2%` | Over-damped stiffness or sloppy spring |
| **SSIM (keyframe crop)** | `diff_viewer.py` | `≥ 0.90` structural UI | Layout drift, scale mismatch, missing elements |
| **Edge Error Ratio** | `diff_viewer.py` (Sobel) | `≤ 0.25` | Notch curves, lip shape, border radius, icon glyphs |
| **FLIP (optional)** | `flip-evaluator` (NVIDIA) | Lower = closer (inspect heatmap) | Glare, raking light, shadow falloff, subtle shading |
| **DISTS (optional)** | `pyiqa` | `≤ 0.12` on moving frames | Texture/material fidelity tolerant to minor shift |
| **Responsive matrix** | Playwright / manual widths | Pass `320 / 360 / 430 / 570 / 600` | Overflow, clipped fans, desynced SVG overlays |
| **Daksh Feel (1–10)** | Human QA | `≥ 8/10` to promote preset | Everything metrics miss (weight, snap, charm) |

## 2. Failure Taxonomy (Tag Every Miss in `LESSONS.md`)
- `notch` — wrong notch/lobe/corner/lip silhouette vs. zoom crop
- `desync` — SVG/overlay/content drifts across widths or swaps mid-motion instead of at settled phase
- `shading` — flat flip, missing fold curvature, time-driven glare instead of angle-driven, static shadow
- `material` — SVG/CSS substitute where reference is photographic, or flat text over particle material
- `timing` — wrong duration, phase overlap, wrong stagger, wrong camera-vs-UI attribution
- `overshoot` — too bouncy, too sluggish, wrong damping ratio $\zeta$
- `icons` — approximated/wrong glyph geometry or icon styling
- `overflow` — fans/badges/cards clipped at narrow widths (`320–360px`)
- `doubling` — animated element left baked into background image AND overlaid in code
- `state-label` — toggle/text reflects target state instead of live progress `p`
- `stacking` — active anchor circle, notch halo, or ring trapped under a sibling `z-index` stacking context
- `polish` — font fallback (`Segoe UI` vs `Inter`/SF Pro), dead vertical whitespace, icon scale mismatch, wrong scrim temperature, flat vs. gradient brand marks, or harsh corner radii (the `7/10 → 9/10` gap!)
