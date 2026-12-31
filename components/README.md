# Reusable Feel Engine Library (`components/`)

Parameterized, dependency-minimal ES modules built from real post-mortems in [LESSONS.md](../LESSONS.md) so **any coding model** configures proven physics instead of rewriting fragile math from scratch.

> **Infinite Engine Library:** This folder has **no fixed cap**. Every engine is indexed in [registry.json](registry.json). Whenever a new clip triggers `NEW_ENGINE_GAP` in `MOTION_BRIEF.md` and reaches **`feel ≥ 8/10`**, register it as a reusable ES module so every future run inherits it automatically:
> ```bash
> python tools/engine_registry.py --list
> python tools/engine_registry.py --match "liquid gooey tab bar"
> python tools/engine_registry.py --add MyNewEngine --solves "..." --keywords "tab,goo" --exports "computeTab"
> ```

| Module | Solves | Dependencies |
|---|---|---|
| [spring.js](spring.js) | `DampedSpring` (RK4), **`exactCriticallyDampedSpring` (`halflife`)**, **`Inertializer`** (AAA zero-lag blend), `PRESETS`, `phaseProgress`, `minimumJerk`, `projectFlickTarget`, `rubberBand`, `computeContactShadow` | None |
| [PopoverNotchCard.js](PopoverNotchCard.js) | **9/10 verified** single-element concave U-lobe popover SVG path + delayed content fade (`p: 0.54 → 0.92`) + anchor swap & ripple state | None |
| [TopoGlyphField.js](TopoGlyphField.js) | **9/10 verified** FBM topographic ASCII/brand-letter weather field, fast random inner-glyph churn, wake trails, ripples & exclusion zones | None (imports `spring.js`) |
| [CurvedFoldCard.js](CurvedFoldCard.js) | Subdivided paper/card flip mesh, parabolic bulge, analytic normals, double-sided swap, angle-driven GGX glare + Schlick Fresnel + lift shadow | Pass-in `THREE` |
| [LiquidNotchSDF.js](LiquidNotchSDF.js) | Infinite-resolution fragment-shader `smin` notch/lobe + analytical AA + soft penumbra (zero `320–600px` desync) | Pass-in `THREE` |
| [MaterialParticles.js](MaterialParticles.js) | Isometric ground-plane basis, sorted-axis morph pairing, frame-rate-normalized damping, pointer repel + velocity fling, burst + Canvas2D fallback | None |
| [OdometerDigit.js](OdometerDigit.js) | Single-step vertical digit roll + top/bottom fade/blur mask (static currency symbol & decimal) | None |

## Quick Usage
```js
import { DampedSpring, PRESETS, phaseProgress } from "./components/spring.js";
import { createCurvedFoldCard } from "./components/CurvedFoldCard.js";
import { MaterialParticles, projectIsometric } from "./components/MaterialParticles.js";

// Drive an entire multi-phase transition from ONE spring scalar `p`:
const master = new DampedSpring(PRESETS.cardSplit);
master.setTarget(1);
// On each frame:
const p = master.step(dt);
const flip = phaseProgress(p, 0.12, 0.56);
const fan = phaseProgress(p, 0.52, 0.90);
const { shadow } = card.update(flip * Math.PI, fan);
```

## Fallback Rule
Always ship graceful fallbacks: if `THREE` / WebGL fails to initialize, drop `MaterialParticles` to `.drawCanvas2D(ctx)` and keep springs running via `spring.js` with `requestAnimationFrame` — never render a blank component.
