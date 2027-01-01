# Motion Replication Lessons (Active)

> Older early sessions archived verbatim in [research/LESSONS_ARCHIVE.md](research/LESSONS_ARCHIVE.md).

## Calendar Popover real-video run + Daksh 7/10 audit (2026-12-30, media_1798574471736_488fc712.mp4, 1080x1080 60fps)
Pipeline receipts (`run_pipeline.py` on native-60fps 540p copy + full 1080p isolated tracking f104-f144):
- **Timeline:** hold 0.00-0.37s -> promo camera zoom-in 0.38-1.25s -> hold 1.27-1.73s -> **popover open 1.75-2.13s** -> hold open 2.15-4.13s -> **popover close 4.45-4.72s** -> zoom-out 4.90-5.80s.
- **Real overshoot measured from 1080p pixels:** `top_y` 850->531 (f129-f133) -> settled 533 (f135+); `left_x` 345->279 -> settled 280 (~2px, 0.33%-0.82% overshoot); `dimensionless_jerk = -2.782` (silky smooth).
- **Delayed content fade:** `txt_std` stayed invisible (`13.42`) until f125, then faded in rapidly over ~83ms (`f126-f131`) -> `phaseProgress(p, 0.54, 0.92)`.
- **Micro details caught from zoom crops:** 12 brushed-metal binding rings layered ABOVE popover top edge; smooth concave U-lobe (`83px` wrapping `53px` black circle `24`, ~15px halo); **today-23 black pill fades to plain dark text when 24 opens**; 2 receding stacked paper sheets at bottom; row 6 (`28 Dropbox..3`) visible below popover; scrim warm-neutral (`#DFDFDF`, ~13.2% dim).
- **Pipeline bug discovered:** fitting one `0->1` step across a full looping clip (`open + close`) fails (`R^2 = -0.029`). **TODO:** add automatic single-phase slicing to `fit_motion.py`.
- **QA stacking-context bug caught:** `.cal-card { z-index: 2 }` trapped `#day24Circle` (`z-index: 26`) beneath sibling `.popover-layer` (`z-index: 22`) even though notch arc aligned to `0.02px`. Fix: promote `#day24Circle` directly under `.phone` at `z-index: 32`.
- **Toggle-after-scrub bug caught:** scrubbing `#scrubber` updated label via live `p` but left `targetOpen` stale -> sync `spring.position = manualP; spring.velocity = 0` and toggle from live `p > 0.5`.
- **Daksh Feel Score (v1):** **7/10** → **v2:** **9/10 (PROMOTED!)** (typography/spacing/color/size pass took it straight from 7 → 9!).
- **v2 Polish fixes from side-by-side:** loaded **`Inter`** (Windows fell back to narrow `Segoe UI`), increased icon & type scale (`pop-icon` 30-38px, `pop-date/total` 15-19px, `balance` 40-56px weight 600), distributed vertical row space evenly with `justify-content: space-evenly` (killed empty white gap below Netflix), softened popover corners (`br=30px`), widened popover (`0.92 * calW`), warm-neutral scrim (`#141412` @ `0.132`), diagonal crimson gradient on Netflix `N`, softer brushed-steel rings, removed heavy outer phone drop shadow.
- **New rule:** *Never stop at motion/layout accuracy — side-by-side audit **typography (font family, weight, tracking), icon scale, internal row padding balance, color temperature/encoding, and corner radii**, because those separate 7/10 from 9.5/10!*
- **Auto-crop diff rule:** Never let `diff_viewer.py` auto-crop grab surrounding controls/shadows; crop exact matched bounding boxes or scores mislead (`SSIM 0.743` vs visual match).

## VELUM 2026 Weather Card (2026-12-31, feel 9.0/10)
- **Source:** 10.3s 57fps (1542x1266) | **Physics:** 43x54 grid (20px FFT), ~28fps stepped, halflife 0.08s cursor spring, 13.5Hz random inner churn | **Tags:** timing
- **Lesson / Fix:** 3-frame heat traced exact cursor loop + 3 static exclusion zones. 3x zoom crop revealed VELUM brand letters on bright shoreline band. Initial density was too empty -> tuned FBM for ~70% continents + carved lake. Daksh scored 9/10 first showing; sped up & randomized inner glyph cycling (13.5Hz hash). Extracted TopoGlyphField.js.

## Interactive Folding Rooms vs. `Dksie09/unfold` Source Study (2027-01-01)
- **Source studied:** `https://github.com/Dksie09/unfold` (MIT, Next.js + React Three Fiber + drei + Three.js + GLSL `paperMaterial` shader + Canvas2D procedural baker, zero PNG assets).
- **What our blind pipeline + math nailed identically:**
  - Exact closed-form rigid-origami floor equation: our `r = S / cos(Δ/2), y = sqrt(2S² - r²)` matched `lib/fold.ts` `floorApex` **character-for-character** from video perception alone!
  - Shared `N + 1` spine-hinged pages, double-sided faces, white die-cut flat furniture cards, `Caveat` handwriting, `#2b1fd6` ink.
- **6 genuine breakthroughs we missed (now evolved into `components/PopUpBookFold.js` & `research/STACK_DECISION_MATRIX.md`):**
  1. **`OrthographicCamera` (`32°` pitch) + exact isometric card projection (`projectIsoCardPoint`)**: flat die-cut cards line up pixel-for-pixel with the real 3D room corner (`Y = z + K*(Sf - S)`), completely eliminating the back-corner perspective skew / floating illusion!
  2. **Procedural GLSL `paperMaterial` shader (`uReveal`)**: instead of baked hatch textures, active rooms smoothly wash from pure blue-ink line art into watercolor color (`mix(1.0, wash, uReveal)`), while normal-driven pen hatching fades out as faces turn toward the light!
  3. **Exponential half-circle `pageAnglesHalfFan` (`exp(-0.9 * d)`) + orbiting `focusCameraAngle`**: the focused room always gets an exact `90°` corner and faces dead straight toward the camera.
  4. **Tight settlement gate (`smooth((open - 0.965) / 0.035)`) + layer-by-layer pop-up stagger (`j * 0.3`)**: guarantees zero mid-fold clipping against rising V-tent floors.
  5. **Wobbly `Line2` edges & procedural texture baking after font load**: zero static PNG assets.
  6. **App-appropriate stack selection (`tools/stack_selector.py`)**: don't force one language everywhere — match `TS+R3F+GLSL` for rich 3D web apps, `JS+SVG` for simple popovers, `Canvas2D` for crisp glyph fields, `Swift+Metal` for iOS, `Kotlin+AGSL` for Android, `Rust->WASM` for 15k+ physics sims, and `Python` for video perception!
- **Failure tags reinforced:** `shading`, `material`, `desync`, `polish`.

## WebGL Initial-Load Blur Trap (`folding-rooms-replica` v4, 2027-01-01)
- **Bug:** Attaching `resize()` only to `window.addEventListener('resize', resize)` without calling it immediately on startup caused Three.js to keep its default **`300×150` px** internal buffer stretched across Daksh's full screen (blurring diagonal pen hatching into blue dots). Browser QA initially masked it because it resized the viewport before screenshotting!
- **Invariant / Fix:** Always call `renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2)); renderer.setSize(w, h, false); resize();` **immediately after creating `WebGLRenderer`**, use `2×` supersampled HiDPI Canvas2D textures (`ctx.scale(2, 2)`) with `LinearMipmapLinearFilter` + anisotropy, and run initial-load visual QA **without** resizing first.
- **Failure tag:** `polish`.

## Aspect-Independent Post-Processing Lens Invariant (`cylinder-portal-carousel` v3, 2027-01-01)
- **Bug:** Measuring edge distortion/blur directly in raw screen UV (`abs(vUv.x - 0.5) * 2.0`) looked `10/10` in a compact `1.15–1.3:1` preview pane, yet broke completely on wide `1.85:1` desktop Chrome — the entire 3D ring sat inside the un-warped middle `54%`, leaving flanking cards floating flat with zero hyperbolic wing flare!
- **Invariant / Fix:** Always express screen-space lens/vignette/blur zones that couple to a 3D scene in **height-normalized units** (`float xUnit = abs(vUv.x - 0.5) * 2.0 * uScreenAspect;`) and verify across **BOTH** `1280×800` **AND** wide `1920×1080` desktop aspect ratios!
- **Failure tags:** `desync`, `polish`.

## Physical Tear, Live Vector Expressions & Surface Craft (`holo-pack-opener` v1 → v2, 2027-01-01, Daksh feel 8/10)
- **What broke in v1 (caught by side-by-side full-timeline audit + Daksh's 13 reference crops):**
  1. **Flat fake tear strip:** translating a flat rectangle sideways instead of ripping progressively left-to-right along a jagged white-rimmed seam and curling the torn left flap to reveal its brushed silver metallic underside (`buildCurlingTearStripSlices`).
  2. **Disconnected burst FX:** spawning ribbons from a center point only after clicking instead of leaking a tightly fused 22-band pastel-neon ribbon sheet (with crisp translucent white band seams) out of **only the torn seam span `[0..tearX]`** as the user drags.
  3. **Oval patch / dead static mascots on hover:** slapping a translucent oval sticker over baked eyes breaks immersion immediately, and static cards kill delight on hover. Fix: generate/inpaint spotless **faceless 3D bases (`*_base.png`)** using automated connected-component detection (checking preview sheets visually!) and let code draw alive, crisp vector faces (idle blink, cursor look, nervous `> <` + sweat drop, laughing `^ ^`, red hearts `♥ ♥`, wink, awe `o`, 4-point star eyes `✦ ✦`).
  4. **One-sided pack & static reset:** missing the double-sided back face (centered vertical heat-seal fin, copy, white barcode sticker) revealed during the **3D spinning entrance** on reset, and skipping card shuffling + 2-tier depth burst + peeking card rising from inside the torn slit.
  5. **Flat card surfaces:** omitting subtle procedural glitter micro-speckle grain, soft radial ground shadow underneath each floating mascot, continuous diagonal glass reflection streak (subtle at rest, gliding on tilt), and persistent prismatic rainbow border washes on rare cards.
  6. **Overlay z-index & canvas feather traps:** drawing the curling foil strip on a higher-`z-index` canvas hid the DOM `"TEAR HERE —→"` prompt underneath it (fix: render the label directly on the strip canvas so it peels with the foil); fading ribbons with a cream-colored `fillRect` gradient painted a visible rectangle against a radial studio background (fix: feather with `globalCompositeOperation = 'destination-out'` inside an offscreen scratch canvas).
- **Rules added:**
  - Always extract **full-timeline contact sheets** covering *every* interaction beat (idle, drag-in-progress, peak burst, every hovered state, reset transition) — never audit only start + end frames.
  - When a character changes expression during interaction, own the face in **code/SVG over a spotless faceless 3D body**, never with sticker patches.
  - Always alpha-feather procedural FX sheets with `destination-out` on an offscreen buffer instead of painting background-colored fade rectangles.
  - For double-sided physical objects that spin or flip, always build the real back face (seam, print, barcode/texture).
- **Failure tags:** `material`, `shading`, `polish`, `icons`.


## Holo Pack Opener v2 (COBALT/BUBBLEGUM) (2027-01-01, feel 8.0/10)
- **Source:** 17.37s 60fps (1920x1080) | **Physics:** 34-slice curling strip, 22-band ribbon sheet, shuffled 2-tier burst, hl=0.07/0.145s | **Tags:** material, shading, polish, icons
- **Lesson / Fix:** v1->v2: faceless 3D bases + live SVG faces, silver underside curl, destination-out feather, 3D back barcode spin. Full details logged above.

## SAMPLES 01 Vintage Cassette Crate (v1->v5) (2027-01-01, feel 7.0/10)
- **Source:** 6.5s 60fps (720x900) | **Physics:** k=389.3, c=31.4, zeta=0.795, Gaussian lift, WASM+JS | **Tags:** shading, material, polish
- **Lesson / Fix:** Bob v2.0 GLB (already Y-up! Box3 guard), RoomEnvironment envIntensity=0.58, obsidian ABS 0x09090b, matte label envMap=0.22, 4/9 photo labels (HTTP 429 rest). See research/CASSETTE_REALISM_STUDY.md.

## Magical Coupon Vortex (2027-01-01, feel 10.0/10)
- **Source:** 3.0s 60fps (2160x2160) | **Physics:** 2600 pts C-arc Bezier, min-jerk WASM, 2.45s total | **Tags:** polish, material
- **Lesson / Fix:** 10/10 first showing! source-over pastel rainbow glitter (avoid lighter white blowout), motion_heat_3frame C-arc, live WASM core, pointer scatter.

## Magical Coupon Odometer (2027-01-01, feel 10.0/10)
- **Source:** 3.0s 60fps (2160x2160) | **Physics:** single-step roll, static £ & ., tabular-nums, WASM min-jerk | **Tags:** polish
- **Lesson / Fix:** 10/10! CSS overflow:hidden shifts inline-block baseline vs static chars — wrap £ and . in identical height/overflow/vertical-align boxes for 0px baseline parity.

## SkyDive Liquid-Glass SDF Icon (2027-01-01, feel 9.0/10)
- **Source:** 10.0s 60fps 4K (3840x2160, 640p proxy) | **Physics:** 7-lobe sminPoly k=0.0085, rimMask Fresnel, min-dim WebGL coords, figure-8 dart orbit, WASM | **Tags:** shading, material, polish
- **Lesson / Fix:** Qualitative approval ('SPOT ON', no numeric given — logged conservatively 9.0). Fixes: tight sminPoly k=0.0085 for sculpted valleys, clamp dart rim stretch (no detached orb), mask SDF grad to outer rim (zero Voronoi inner creases), analyze_motion.py auto-downscale max_width=960 (prevents 4K float32 OOM).

## Marlow Coffee Thermal Receipt (2027-01-01, feel 10.0/10)
- **Source:** 29.5s 30fps (1490x1080, 960p auto-downscale) | **Physics:** clipped slot feed, Floyd-Steinberg 1-bit dither, Bayer 4x4 btn sweep, serrated tear stub, grab-offset pendulum, WASM | **Tags:** material, polish
- **Lesson / Fix:** 10/10! New 16th engine SlotPaperExtrusion.js. Layout rules: push card stage down for tall upward extrusion headroom, place paper-slot-mask z-index flush at slot mouth, keep drag hints clear of hero receipt photo.
