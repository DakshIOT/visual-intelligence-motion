# Rendering Stack & Code Patterns

> **Core rule:** Choose renderer by **motion physics**, not habit. Never force a 3D paper bend or 2,600 interactive particles into DOM/CSS divs when a shader does it seamlessly—and never spin up WebGL for a simple popover spring.

---

## 1. Renderer Decision Matrix

| Motion / Physics Need | Primary Renderer | Why | Fallback |
|---|---|---|---|
| **3D card/paper fold, curl, GGX glare, raking light** | **Three.js + custom GLSL** | Subdivided mesh + analytic normals eliminates CSS strip seams & `preserve-3d` flattening traps | 18 CSS `preserve-3d` strips |
| **1,000–50,000 interactive particles (spring + pointer)** | **Three.js `Points`** (+ optional **WebGPU compute**) | GPU draw with `BufferGeometry`, `vertexColors`, sprite texture, ortho pixel camera | Canvas2D sprite batch |
| **Heavy physics / 100k particles / optical math in browser** | **Rust → WebAssembly (`wasm-bindgen`)** | Zero-GC tight SIMD-friendly loops for springs, RK4, particle morph sorting, kymograph/diff | JS typed-array loop |
| **Multi-phase choreography, timelines, scrub/seek, diff capture** | **GSAP** (`timeline`, `timeScale`, `Flip`, `ScrollTrigger`) | Single deterministic master clock; `.seek(t)` makes Playwright screenshot diffs trivial | `requestAnimationFrame` clock |
| **Spring UI state, shared-element morphs, gestures** | **Motion / Framer Motion** (`useSpring`, `useTransform`, `layoutId`) | Native spring solver driven by one `p` scalar, automatic interruption & velocity handoff | Web Animations API / CSS |
| **Small crisp vector overlays (turbine blades, sparks, glow)** | **Canvas2D** | Low overhead, crisp anti-aliased strokes, easy alpha compositing over photographic scenes | Inline SVG |
| **Isometric / pixel / fake-3D lightweight sprite stacks** | **`ply2d`** (MIT, zero-WebGL) | Supports GLB/OBJ/VOX/Aseprite import, depth FX, IK rigs without WebGL context cost | CSS 3D |
| **Simple translate/scale/opacity/bezier** | **CSS Transforms / WAAPI** | Compositor-thread cheap, zero JS overhead | — |

---

## 2. Three.js + GLSL: Curved Paper Fold + Analytic Normals + GGX Glare

Use this instead of 18 CSS `preserve-3d` strips whenever WebGL is available. One subdivided `PlaneGeometry(W, H, 48, 8)` gives silky-smooth arches, zero seams, and real per-pixel lighting.

### Vertex Shader (`fold.vert.glsl`)
```glsl
uniform float uWidth;
uniform float uBulge;     // D(theta, fan): resting + flip*sin(theta) + land*sin(fan*pi)
uniform float uTheta;     // flip angle (rad)
uniform float uCurl;      // optional cylindrical roll curl factor (0 = flat/arch only)

varying vec2 vUv;
varying vec3 vNormalView;
varying vec3 vPosView;

void main() {
  vUv = uv;
  vec3 p = position;
  float s = p.x / max(uWidth, 1e-4); // [-0.5, 0.5]

  // Parabolic cylindrical arch bulge: centre leads, corners lag
  float zBulge = uBulge * (1.0 - 4.0 * s * s);
  float dzdx = -8.0 * uBulge * s / max(uWidth, 1e-4);
  p.z += zBulge;

  // Analytic surface normal in local space
  vec3 nLocal = normalize(vec3(-dzdx, 0.0, 1.0));
  if (!gl_FrontFacing) {
    nLocal = -nLocal;
  }

  vec4 mvPos = modelViewMatrix * vec4(p, 1.0);
  vPosView = mvPos.xyz;
  vNormalView = normalize(normalMatrix * nLocal);
  gl_Position = projectionMatrix * mvPos;
}
```

### Fragment Shader (`fold.frag.glsl`)
```glsl
uniform sampler2D uFrontMap;
uniform sampler2D uBackMap;
uniform vec3 uLightDir;      // normalized upper-left light in view space
uniform float uRoughness;    // satin paper ~0.28..0.42
uniform float uGlareStrength;

varying vec2 vUv;
varying vec3 vNormalView;
varying vec3 vPosView;

float ggxDistribution(float NdotH, float roughness) {
  float a = roughness * roughness;
  float a2 = a * a;
  float denom = NdotH * NdotH * (a2 - 1.0) + 1.0;
  return a2 / max(3.14159265 * denom * denom, 1e-5);
}

void main() {
  vec2 texUv = gl_FrontFacing ? vUv : vec2(1.0 - vUv.x, vUv.y);
  vec4 albedo = gl_FrontFacing
    ? texture2D(uFrontMap, texUv)
    : texture2D(uBackMap, texUv);

  vec3 N = normalize(gl_FrontFacing ? vNormalView : -vNormalView);
  vec3 L = normalize(uLightDir);
  vec3 V = normalize(-vPosView);
  vec3 H = normalize(L + V);

  float NdotL = max(dot(N, L), 0.0);
  float NdotH = max(dot(N, H), 0.0);
  float VdotH = max(dot(V, H), 0.0);

  // Raking diffuse + GGX specular + subtle Schlick Fresnel (paper F0 = 0.04)
  float fresnel = 0.04 + 0.96 * pow(1.0 - VdotH, 5.0);
  float spec = ggxDistribution(NdotH, uRoughness) * fresnel * uGlareStrength;

  // Ambient + raking light so the fold reads from shading alone
  vec3 lit = albedo.rgb * (0.78 + 0.30 * NdotL) + vec3(1.0, 0.98, 0.94) * spec;
  gl_FragColor = vec4(lit, albedo.a);
}
```

> **Material rule:** Remember `THREE.DoubleSide` on the material so front/back bills swap cleanly at edge-on $\theta = \pi/2$ with zero clipping! Also update the **contact shadow** mesh scale/blur/opacity from the same lift scalar $\ell(\theta)$.

---

## 3. GSAP Master Timeline Pattern (Deterministic Diffing!)

A single master timeline gives you:
- **Exact slow-motion feel checks** (`tl.timeScale(0.25)`)
- **Exact frame seeking for Playwright FLIP/DISTS diffing** (`window.__setTime = (t) => tl.pause(t)`)
- **Guaranteed phase sequencing** (roll → odometer → rows, never overlapping accidentally)

```ts
import gsap from "gsap";

export const state = {
  p: 0,           // single reversible progress [0..1]
  reveal: 0,
  night: 0,
  charge: 0.46,
  truckX: 0,
};

const tl = gsap.timeline({ repeat: -1 });
tl.to(state, { reveal: 1, duration: 2.2, ease: "power2.out" }, 0.0)
  .to(state, { night: 1, duration: 1.8, ease: "sine.inOut" }, 6.8)
  .to(state, { charge: 1.0, duration: 2.6, ease: "none" }, 9.4)
  .to(state, { truckX: 1, duration: 1.3, ease: "power2.in" }, 13.3)
  .to(state, { night: 0, duration: 1.2, ease: "sine.inOut" }, 14.0)
  .set(state, { reveal: 0, charge: 0.46, truckX: 0 }, 16.8);

// Expose deterministic capture hook for diff_viewer.py / Playwright
(window as any).__motion = {
  duration: tl.duration(),
  seek: (sec: number) => tl.pause(sec),
  slow: (scale = 0.25) => tl.timeScale(scale).play(),
};
```

---

## 4. Motion / Framer Motion: Single-Progress `p` Pattern

Bind every coupled property (headline crossfade, medallion opacity, fan angle, overlap shadow, toggle label) to **one spring value `p`**:

```tsx
import { useSpring, useTransform, motion } from "framer-motion";

const p = useSpring(isSplit ? 1 : 0, { stiffness: 55, damping: 13, mass: 1 });

// Phase helper: clamp((p - a) / (b - a), 0, 1)
const fan = useTransform(p, [0.35, 0.78], [0, 1]);
const leftX = useTransform(fan, [0, 1], ["0%", "-17%"]);
const rightX = useTransform(fan, [0, 1], ["0%", "17%"]);
const medallionAlpha = useTransform(p, [0.68, 0.90], [1, 0]);

// Never drive UI label from `isSplit` target — follow actual `p`!
```

---

## 5. Three.js Particle Field + CPU/WASM Spring Tradeoff

Research note from Energy Cards v2:
- **Pure vertex-shader morph** (`mix(aFrom, aTo, uMix)`) is blazing fast on GPU, **but cannot naturally overshoot, scatter under a moving pointer, or carry momentum.**
- **CPU (or Rust/WASM) spring update** writing into a `Float32Array` position buffer uploaded to `geometry.attributes.position.needsUpdate = true` handles 2,600–25,000 particles easily at 60fps with true physical feel (pointer fling, repel falloff, weak spring settle, value-change burst).
- **WebGPU Compute Shaders** bridge both worlds (100k+ particles with persistent velocity/position storage buffers), ideal when WebGPU is available and you want particle fluids/grass at scale.
- **Always include fallbacks:** manual `requestAnimationFrame` clock if GSAP CDN fails; Canvas2D petal rendering if WebGL context creation fails—never render a blank card.

---

## 6. Rust + WebAssembly (`rust/vim-physics/`)

Use Rust/WASM when:
- Particle count exceeds ~15k with per-particle pointer repulsion, burst, and neighbor/flow forces.
- Running real-time physics (`DampedSpring`, RK4, cylindrical fold normal evaluation) shared identically between browser WASM and native CLI tooling (e.g., batch trajectory fitting or verification).
- Zero garbage-collection frame hitches matter for 120Hz ProMotion feel.

Build to WASM when `cargo` + `wasm-pack` are installed:
```bash
cd rust/vim-physics
cargo test                                         # native unit tests
wasm-pack build --target web -- --features wasm    # browser ESM module
```

In JS/TS, call `step(dt, ptrX, ptrY, ptrVx, ptrVy)` and pass a zero-copy `Float32Array` view over WASM linear memory straight into Three.js `BufferAttribute`!

---

## 7. Asset Generation Rules for Motion Builds
1. **Photographic references require fresh photographic assets** — generate flat, front-on, exact-text imagery matching the stated aspect ratio; never draw SVG/CSS substitutes for engraved bills, portraits, or real objects.
2. **Strip animated parts from generated backgrounds** — bladeless wind turbines, truckless depot, empty foreground lawn, no baked-in text numbers. Code owns *everything* that moves.
3. **Alpha cutouts for moving overlays** — generate moving sprites (trucks, coins, props) isolated on flat white, flood-fill alpha cutout cleanly, verify edges before animating.
4. **Always inspect generated images directly** to confirm exact spelling, numerals, crop margins, and orientation before wiring into code.
