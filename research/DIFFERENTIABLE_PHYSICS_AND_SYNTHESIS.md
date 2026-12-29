# Differentiable Physics, Inverse Graphics & Visual Program Synthesis

> **The bridge between video models and code:**
> - **Video models** use backpropagation (gradients) to tune **10 billion opaque weights** → fluid, gorgeous, non-interactive.
> - **Differentiable physics / inverse rendering** uses **the exact same gradient math** to tune **10–50 clean, human-readable parameters** (`k, c, fold_depth, roughness, glare, light_dir, shadow_alpha`) → **fluid, crisp, AND 100% interactive code.**

---

## 1. Intelligence = Compression (Kolmogorov Complexity & MDL)

- **Kolmogorov Complexity $K(x)$:** The length of the **shortest computer program** that generates data $x$.
- **Minimum Description Length (MDL):** The best explanation minimizes:
  $$\min_{M}\; L(M) + L(D \mid M)$$
  - $L(M)$: length of the program/model (simplicity / Occam's razor)
  - $L(D \mid M)$: residual error left unexplained by the model (accuracy!)

**Example — Referral Bonus Split:**
- Raw 5s @ 60fps MP4: **~10,000,000 bytes** (opaque pixels, zero interactivity)
- Our recovered physical program (`DampedSpring(55, 13)` + `CylindricalFold(0.115W)` + `GGX` glare + `ContactShadow` + photographic bills): **~2,000 bytes of code** — **5,000× compression**, *plus* infinite interactivity!

> **Mathematical definition of "understanding motion":** finding the **shortest physical program** whose rendered output minimizes perceptual residual against the reference video.

This connects directly to **visual program synthesis** research:
- **DreamCoder:** Alternates between solving tasks via program search and **compressing reusable abstractions** into a growing library — literally what our `PRESETS.md` + `LESSONS.md` + `rust/vim-physics/` library does manually today!
- **Neuro-symbolic synthesis:** A vision/LLM proposes the *program structure* (e.g., "single spring + cylindrical fold + GGX glare + contact shadow"), and **continuous optimization** dials in the exact physical numbers.

---

## 2. Differentiable Rendering & Inverse Graphics (The Three Pillars)

Instead of guessing parameters by eye, write a **forward renderer** $R(\theta)$ that produces frames from parameters $\theta$, compute loss $\mathcal{L} = \|R(\theta) - I_{\text{ref}}\|$, and backpropagate gradients $\frac{\partial \mathcal{L}}{\partial \theta}$ to descend straight to the exact parameters:

$$\theta_{t+1} = \theta_t - \eta \nabla_\theta \mathcal{L}\big(R(\theta_t), I_{\text{ref}}\big)$$

| Framework | Strength | Best Use in Motion Reverse-Engineering |
|---|---|---|
| **Mitsuba 3** (`Dr.Jit`) | Full physically-based **path tracing** + auto-diff | Complex optics: caustics, refraction, translucent glass, volumetric glow, global illumination |
| **nvdiffrast** (NVIDIA) | Ultra-fast **hardware rasterization** primitives in PyTorch | Real-time mesh deformation, custom PBR/GGX shaders, texture & bump optimization from video |
| **Taichi** | Differentiable **continuum physics** (MPM, fluids, cloth, soft bodies) | Recovering Young's modulus (stiffness), viscosity, friction, plasticity from deforming/splashing videos |
| **JAX / PyTorch / SciPy** | Clean CPU/GPU auto-diff or Jacobian least-squares | Lightweight springs, folds, curves & analytical shaders (see our working CPU demo!) |

> **Working Proof in This Repo:** Run **`python tools/inverse_shader_demo.py`**!
> It takes target frames of a **flipping, arching, GGX-lit, shadow-casting card** with *hidden* parameters (`k, c, d_flip, roughness, glare_strength, light_x`), starts from a **completely wrong flat/matte guess**, and recovers all 6 physical/shader parameters purely by optimizing pixel residuals against the frames!

---

## 3. Signed Distance Fields (SDFs): Infinite-Resolution Geometry

Many UI artifacts in [LESSONS.md](../LESSONS.md) came from fighting polygons/SVGs (notch curves, pill lips, soft halo shadows, rounded cards).

An **SDF** defines any 2D/3D shape as a continuous math function returning the **signed distance to the nearest edge** ($<0$ inside, $=0$ boundary, $>0$ outside):
- **Rounded rectangle:** `length(max(abs(p) - b + r, 0)) - r`
- **Smooth boolean union (liquid notch/lobe morph!):**
  $$\operatorname{smin}(a, b, k) = -\frac{1}{k}\ln\left(e^{-ka} + e^{-kb}\right)$$
  The Calendar Popover **notch lobe** is *literally* a smooth-min (`smin`) blend between a bar and a card in a fragment shader — razor-sharp at every zoom level and every width from `320px` to `600px`!
- **Free soft shadows & anti-aliasing:** Because $d$ is continuous distance, `smoothstep(-aa, +aa, d)` gives crisp AA edges and `exp(-k * max(d, 0))` gives smooth optical penumbras.

---

## 4. Putting All Three Together: The Complete Visual Intelligence Loop

1. **Perceive like `V-JEPA`:** Focus on abstract dynamics, phase order, velocity/jerk, permanence, and occlusion — not JPEG noise.
2. **Propose the shortest program (`MDL`):** Identify the *minimal physical law* (spring + fold + glare + shadow, OR SDF `smin` notch, OR ground-plane particle field).
3. **Optimize like a video model (Backprop / Inverse Graphics):** Use gradients (Mitsuba / nvdiffrast / Taichi / `scipy`) against reference frames + perceptual loss (`FLIP`/`DISTS`) to recover exact physical & material parameters automatically.
4. **Ship as crisp, interactive code:** Real GPU shaders (`GLSL`/`WebGPU`), stateful physics (`DampedSpring` with velocity inheritance), zero drift, 120Hz under a human finger.
