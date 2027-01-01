# Dataset
| Motion | Source | Spring/Timing | Key Tech / Notes | Feel |
|---|---|---|---|---|
| Calendar Popover | video 6s 60fps (`1080×1080`) | `235/25` ($\zeta=0.815$), ~2px overshoot (`0.33-0.82%`), jerk `-2.782`, delayed content fade `p:0.54->0.92` | concave U-lobe notch (`83/53px`), 12 rings on top, today-23 handoff, `Inter` v2 polish | **`9/10` (v2 promoted; v1 was 7/10)** |
| Calendar Roll | video 5s 60fps | `~0.7s` roll, then odometer `0.4s` | paper cylinder lip, single-step odometer, camera zoom separated | pending |
| Referral Bonus Split | video 5s 60fps | `k=55, c=13` ($\zeta=0.876$), flip `1.0–1.2s`, fan `1.5–1.7s`, portrait `1.8s` | photographic assets, medallion crossfade, fold + glare + lift shadow | pending |
| Energy Cards (particle grass) | video 16.8s 60fps (`motion-test4`, 84 @5fps) | stagger `0.55s`/card, night `6.8–8.6s`, charge `9.4–12.6s`, truck `13.3–14.7s`, loop `16.8s` | v1 canvas particles + generated assets | pending |
| Energy Cards v2 pixel redo | same video, 16 timestamps + zoom crops | GSAP `16.8s` loop, Three.js `2600` pts/card, `k=0.042 d=0.845`, pointer `R=0.34W` | bladeless turbines, truckless depot, 3-stop day→dusk→night | pending |
| Tilt Rotor Grass | referenced in `AGENT_HANDOFF.md` | pending measurement | awaiting frame extraction & `LESSONS.md` entry | pending |
| VELUM 2026 Weather Card | 10.3s 57fps (1542x1266) | 43x54 grid (20px FFT), ~28fps stepped, halflife 0.08s cursor spring, 13.5Hz random inner churn | 3-frame heat traced exact cursor loop + 3 static exclusion zones. 3x zoom crop r | **`9.0/10`** |

## Curated Benchmark & Evolution Queue — Inspora Motion
- **Primary Source:** `https://www.inspora.design/?category=Motion` *(curated UI/web/app motion gallery with inline looping `<video>` previews — no login required when verified 2026-12-31)*

### Tier 1 — Field-Test Untested Existing Engines (`components/`)
| Target Engine | Inspora Post | Creator | Why It Torture-Tests the Engine | Status |
|---|---|---|---|---|
| `CurvedFoldCard` | [Interactive folding rooms.](https://www.inspora.design/posts/interactive-folding-rooms) | Dakshie | Multi-panel 3D pop-up fold between scenes (directly hits Curator tag `shading` 3×) | queued |
| `CurvedFoldCard` | [Magical coupon animation](https://www.inspora.design/posts/magical-coupon-animation) | Mehran | Iridescent holographic glare cards dissolving to sparkles (`£40.20` readout) | **`10/10` (`MaterialParticles` + `OdometerDigit` verified)** |
| `LiquidNotchSDF` | [Skydive icon](https://www.inspora.design/posts/skydive-icon) | Gavin Nelson | Glassy pill button morphing smoothly into glowing cloud icon | **`9.0/10` (`SPOT ON` qualitative approval; `LiquidNotchSDF` verified)** |
| `LiquidNotchSDF` | [carousel turns into top navigation](https://www.inspora.design/posts/carousel-turns-into-top-navigation) | Raksha T | Shared-element morph from rounded cards into top circular strip | queued |
| `LiquidNotchSDF` | [dark / light toggle](https://www.inspora.design/posts/dark-light-toggle) | Sergi Zal | Pill eclipse transition with cratered moon ↔ sun & starry sky | queued |
| `MaterialParticles` | [Orbs components](https://www.inspora.design/posts/orbs-components) | Adi | Three dotted orb shaders (`Moon`, `Ripple`, `Drape`) in one frame | queued |
| `MaterialParticles` | [Dust particle deletion](https://www.inspora.design/posts/dust-particle-deletion) | Irakli Lolashvili | Particle disintegration & dispersal physics | queued |
| `OdometerDigit` | [Drag to filter animation](https://www.inspora.design/posts/drag-to-filter-animation) | zadriel | Box-select histogram filter + updating tiles (`6,778`, `+0.03%`, `2000-2026`) | queued |
| `MaterialParticles` | [Isometric renewable energy](https://www.inspora.design/posts/isometric-renewable-energy) | Zafar Ismatullaev | Same motion family as pending `Energy Cards` rows above | queued |

### Tier 2 — `NEW_ENGINE_GAP` Candidates (Grow Infinite Engine Library)
| Proposed New Engine | Inspora Post | Creator | New Primitive Needed | Status |
|---|---|---|---|---|
| `RigidCapsulePhysics` | [gift stocks](https://www.inspora.design/posts/gift-stocks) | Sasha | 2D/3D gravity + collision packing inside curved glass capsule (`8/5`) | queued |
| `CaretLightShader` | [Lamp follows cursor](https://www.inspora.design/posts/lamp-follows-cursor) | Anirudh Pareek | Caret-tracked moving light casting dynamic radial glow on typography | queued |
| `EraserDebrisMask` | [digital eraser](https://www.inspora.design/posts/digital-eraser) | Vaibhav Aggarwal | Destructive erase mask spawning persistent sweepable crumb particles | queued |
| `SlotPaperExtrusion` | [AI receipt animation](https://www.inspora.design/posts/ai-receipt-animation) | Shaig | Slot-clipped paper extrusion unrolling upward (`$24.80`) | **`10.0/10` (`SlotPaperExtrusion` added & verified)** |
| `DitherWaveShader` | [dither waves](https://www.inspora.design/posts/dither-waves) | Cristian Javier | Multicolored dithered pixel-wave shader sweeping over UI cards | queued |
| `EdgeGlowShader` | [SwiftUI edge glow](https://www.inspora.design/posts/swiftui-edge-glow) | sucodee | Multi-stop animated screen-edge glow synced to state (`€680.00`) | queued |
| `AudioDotWaveform` | [Audio-reactive voice visualizer](https://www.inspora.design/posts/audio-reactive-voice-visualizer) | Jakub Antalik | Multicolor audio-reactive dot/ASCII waveform states (`Thinking` / `Listening`) | queued |
| `DistortionWaveShader` | [Distortion Waves Library](https://www.inspora.design/posts/distortion-waves-library) | Jakub Antalik | Rainbow distortion/blur waves around active transfer cards | queued |
| `ZipFoldCollapse` | [zipping files](https://www.inspora.design/posts/zipping-files) | keshav | Folder zip collapse pulling multiple badges into one icon | queued |
| Holo Pack Opener v2 (COBALT/BUBBLEGUM) | 17.37s 60fps (1920x1080) | 34-slice curling strip, 22-band ribbon sheet, shuffled 2-tier burst, hl=0.07/0.145s | v1->v2: faceless 3D bases + live SVG faces, silver underside curl, destination-o | **`8.0/10`** |
| SAMPLES 01 Vintage Cassette Crate (v1->v5) | 6.5s 60fps (720x900) | k=389.3, c=31.4, zeta=0.795, Gaussian lift, WASM+JS | Bob v2.0 GLB (already Y-up! Box3 guard), RoomEnvironment envIntensity=0.58, obsi | **`7.0/10`** |
| Magical Coupon Vortex | 3.0s 60fps (2160x2160) | 2600 pts C-arc Bezier, min-jerk WASM, 2.45s total | 10/10 first showing! source-over pastel rainbow glitter (avoid lighter white blo | **`10.0/10`** |
| Magical Coupon Odometer | 3.0s 60fps (2160x2160) | single-step roll, static £ & ., tabular-nums, WASM min-jerk | 10/10! CSS overflow:hidden shifts inline-block baseline vs static chars — wrap £ | **`10.0/10`** |
| SkyDive Liquid-Glass SDF Icon | 10.0s 60fps 4K (3840x2160, 640p proxy) | 7-lobe sminPoly k=0.0085, rimMask Fresnel, min-dim WebGL coords, figure-8 dart orbit, WASM | Qualitative approval ('SPOT ON', no numeric given — logged conservatively 9.0).  | **`9.0/10`** |
| Marlow Coffee Thermal Receipt | 29.5s 30fps (1490x1080, 960p auto-downscale) | clipped slot feed, Floyd-Steinberg 1-bit dither, Bayer 4x4 btn sweep, serrated tear stub, grab-offset pendulum, WASM | 10/10! New 16th engine SlotPaperExtrusion.js. Layout rules: push card stage down | **`10.0/10`** |
