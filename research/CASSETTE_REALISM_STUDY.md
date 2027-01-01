# Realism & Lighting Breakthrough Study (`SAMPLES 01` Cassette Crate, `v1 → v5`)

**Benchmark:** Vintage diagonal 3D cassette crate music player (`720×900`, `60 fps`, `6.50s`).
**Daksh v1 Feel Score:** **`7/10`** *(realism & lighting gap identified before v2–v5 upgrade; final v5 score pending).*

## What Separated `7/10` From Studio-Grade Feel
1. **Molded Hardware Geometry (`Bob v2.0` `.glb`) vs. `THREE.BoxGeometry`:**
   - Sharp-cornered boxes immediately betray a CG prototype. Building the real beveled shell with 3 top-edge molded notches, raised bottom tape-head bridge, and 5 separate `brushed_steel` screws in **Bob v2.0** (`2 ms`, zero warnings, watertight) gave instant physical credibility.
2. **Photographic Printed Labels vs. Flat Canvas2D:**
   - Real analog cassette stickers have halftone grain, paper creases, scuffs, and photographic bokeh/portraits. Generating 4 hero stickers (`SUNBURST`, `LIKE A G6`, `CHANGE THE BEAT`, `PUBLIC ENEMY`) immediately elevated depth; graceful aged-analog procedural fallback kept the other 5 cohesive when image-model HTTP 429 quota hit.
3. **Studio Lighting & Obsidian Material Contrast:**
   - Adding **`RoomEnvironment` + `PMREMGenerator`** instantly creates softbox edge reflections — **HOWEVER**, default `environmentIntensity = 1.0` washes out dark ABS plastic (`0x16161a`) into mid-grey and lifts blacks on paper stickers!
   - **Tuned Invariant for Dark Product Scenes:**
     - Obsidian plastic shell: `color: 0x09090b`, `roughness: 0.24`, `metalness: 0.22`, `clearcoat: 1.0`, `clearcoatRoughness: 0.10`, `scene.environmentIntensity = 0.58`.
     - Matte paper sticker: `roughness: 0.68`, `metalness: 0.0`, **`envMapIntensity: 0.22`** (preserves deep ink blacks!).
     - Smoky acrylic window: additive diagonal softbox glare texture at `opacity: 0.44` (`clearcoat: 1.0`) over concentric-sheen recessed hubs.
     - Depth falloff: `THREE.FogExp2(0x020202, 0.095)` fades distant stack items naturally into pure matte black.

## Mistakes Caught & Fixed Automatically (`v22` Headless Chrome Gate!)
- **Bob GLTF Exporter Coordinate Trap:** Bob scripts are `Z-up`, **yet Bob's `--out .glb` exporter already converts `Z-up → Y-up` (`glTF` standard)!** Manually applying `rotation.x = Math.PI / 2` laid every cassette flat horizontally. **Fix:** inspect `new THREE.Box3().setFromObject(gltf.scene).getSize(...)` dynamically and only rotate if `sz.y < sz.z`!
- **Separate Multi-Material Parts in Bob:** Using `add()` merges parts into one material (dropping `brushed_steel` on screws). Keep distinct materials as separate named top-level parts and export with `--scene`!
- **Spool Overflow Inside Cutout Window:** Size dual hub planes strictly inside the recessed window rectangle (`0.41` plane inside `0.30*H` window with `r=98/128` outer spool ring).
- **Play Button After Scrolling:** Pressing `▶` on a paused deck must load & play `nearestCrateIndex(targetPhase)` rather than resuming the previously loaded track.
- **Image Quota Honesty:** When parallel `image-generator` calls hit HTTP 429 (`RESOURCE_EXHAUSTED`), keep every asset that succeeded, fall back cleanly with matching analog grain/vignette, and report exact counts honestly.
