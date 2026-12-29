# Dense Motion Spec: `<Motion Name>`

> Fill this spec **before writing any animation code.** Every number must come from measured frames/kymographs/tracks or be explicitly tagged `[EST]`.

## 1. Source & Measurement Honesty
- Source file / duration / native fps / resolution:
- Extraction method: (`native fps` / `X fps extract` / `kymograph` / `CoTracker3` / `SEA-RAFT` / `visual crop`)
- Sampling limitations stated honestly:
- Camera motion vs. UI motion separated? (yes / no / N/A — describe homography or promo zoom)

## 2. Geometry & Anchor Inventory (from Zoom Crops)
- Invariant anchor(s) (elements that must NOT drift):
- Container aspect ratio, corner radius, margins, gap:
- Notch / lip / badge / cutout micro-geometry:
- Responsive test widths: `320`, `360`, `430`, `570`, `600`

## 3. Phase Timeline (Single Progress `p` or Master Clock)
| Phase | Start (s) | End (s) | `p` range | What moves | What stays STATIC |
|---|---|---|---|---|---|
| Hold | 0.00 | | | | |
| Trigger / Anticipation | | | | | |
| Primary Motion | | | | | |
| Peak / Crossfade | | | | | |
| Overshoot / Settle | | | | | |
| Reverse / Loop | | | | | |

## 4. Physics & Math Parameters
- Primary curve: spring `(m, k, c)` → `ζ = __`, `ω_n = __`, `PO = __%`, `T_s = __ms` OR `cubic-bezier(x1,y1,x2,y2)`
- Fit residual (RMSE px) from `tools/fit_motion.py`:
- Secondary stagger / delay per element:
- Particle params (if applicable): count, basis vectors `u, v`, spring `k`, damping `d`, pointer radius `R`, morph pairing method

## 5. Micro Material, Typography & Visual Polish Layer (7/10 → 9.5/10!)
- Asset strategy: photographic generated fresh / vector / procedural — animated parts REMOVED from backgrounds?
- Font family / weights / tracking (avoid OS fallback like `Segoe UI` if ref is `Inter`/SF Pro):
- Icon scale, internal row padding balance (zero dead blank bands), corner radii:
- Color temperature & encoding (warm vs. cool scrim hex/alpha, gradient brand marks, phone drop shadow):
- Stacking context check: which active anchors/rings must live directly under the root container?
- Fold / curl / bend geometry: (`d_rest`, `d_flip`, `d_land`, strip count OR GLSL vertex mesh)
- Glare / raking light: light direction `L`, angle-driven function (NOT time-driven), peak alpha / roughness
- Contact shadow: offset, scaleX/Y, blur, alpha as function of lift `ℓ`
- Overlap shadow: upper element onto lower element vs. separation
- Color ramp: day / dusk / night stops (avoid muddy linear RGB grey)

## 6. Renderer Choice & Fallbacks
- Selected stack: (Three.js GLSL / Three.js Points / GSAP / Motion / Canvas2D / ply2d / CSS / Rust-WASM)
- Why this matches the motion physics:
- Fallback if CDN / WebGL fails:

## 7. Verification Targets
- Diff artifacts generated: contact sheet, kymograph comparison, onion-skin / FLIP HTML viewer
- Known gaps / approximations:
- Daksh feel score (1–10): `pending`
