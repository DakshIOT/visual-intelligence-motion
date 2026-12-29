# From 0s & 1s to Fluid Motion: How GPUs & Video Models Actually Work

> **The question:** *"We give a video model a text prompt and it generates fluid motion with NO hand-written physics code. How does a GPU turn 0s and 1s into living motion?"*

This document removes the "black box magic" from bottom to top — from individual bits to 4K fluid video.

---

## 1. Layer 0: Bits (`0` & `1`) → Floating-Point Numbers

A GPU never stores "a card," "a shadow," or "a wave." Everything is **binary bits interpreted as numbers**:

- **Integers (`uint8`):** Each pixel channel (`R, G, B`) is 8 bits representing `0..255`.
- **Floating-point (`fp32` / `fp16` / `bf16` / `fp8`):** Neural network weights and activations use scientific notation in binary:
  $$(-1)^{\text{sign}} \times (1.\text{mantissa}) \times 2^{\text{exponent}}$$
  A modern video model stores **billions** of these numbers (weights $\mathbf{W}$). Those numbers *are* the model's memory of the physical world.

---

## 2. Layer 1: What a GPU Actually Does (Massively Parallel Multiply-Add)

- A **CPU** has a handful of super-fast cores built for complex branching (`if/else`, OS tasks, DOM logic).
- A **GPU** has **thousands of simple cores** grouped into warps/wavefronts executing **SIMD** (*Single Instruction, Multiple Data*) — the exact same math formula applied simultaneously to millions of pixels or matrix entries.
- Almost every neural network operation boils down to **GEMM** (*General Matrix Multiply*) and **Fused Multiply-Add (`a * b + c`)**:
  $$\mathbf{Y} = \mathbf{X}\mathbf{W} + \mathbf{b}$$
  Tensor Cores accelerate small matrix blocks (e.g., $4\times 4$ or $16\times 16$ tiles) in a single clock cycle using `fp16`/`bf16`/`fp8` precision.

> **Key mental model:** A GPU doesn't "understand physics." It just runs billions of parallel dot products (`sum(a_i * b_i)`) and simple nonlinearities per frame.

---

## 3. Layer 2: Compressing a Video Into Numbers (The 3D VAE)

Processing raw `1920×1080×3` RGB frames across 120 frames = **746 million numbers per 2-second clip** — way too big for full attention.

A **3D Variational Autoencoder (3D VAE)** compresses space *and* time:
$$\text{Video } [B, 3, T, H, W] \xrightarrow{\text{3D VAE Encoder}} \text{Latents } [B, C, t, h, w]$$
- Typical compression: e.g., $4\times$ or $8\times$ in time and $8\times$ in height/width.
- The **backbone transformer never touches raw pixels** — it works strictly inside this compact latent grid.
- At the very end, the **3D VAE Decoder** unpacks the final latent numbers back into viewable RGB frames.

---

## 4. Layer 3: Spacetime Tokens & Attention (How Motion Stays Coherent)

Inside a **Video Diffusion Transformer (DiT)**:

1. **Patchification:** The 3D latent tensor is sliced into tiny 3D cuboids (space + a few consecutive frames). Each cuboid is flattened into a vector called a **token**, tagged with 3D positional embeddings `(t, y, x)`.
2. **Text Conditioning:** Your prompt (*"paper bill flipping smoothly in warm light"*) is encoded by a language model (e.g., T5) into numeric vectors.
3. **Self-Attention (the motion connector):** For every token $Q$ (*query*), compute its dot-product similarity against every other token $K$ (*key*) across **both space and time**, normalize via softmax, and mix their values $V$:
   $$\operatorname{Attention}(Q, K, V) = \operatorname{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}}\right)V$$
   This is how a patch of a *bill's corner in frame 18* "talks to" *its shadow in frame 1* — keeping identity, trajectory, and momentum coherent without an explicit rig or keyframes.
4. **AdaLN-Zero Conditioning:** The flow timestep $t$ and prompt embeddings dynamically scale and shift LayerNorm layers inside each Transformer block, guiding *what* happens and *how much noise remains*.

---

## 5. Layer 4: Flow Matching (Straight-Line Denoising From Static → Video)

Modern video models (Sora-class, Wan, Movie Gen, etc.) largely replaced noisy curved DDPM paths with **Flow Matching / Rectified Flow**:

1. Start with pure random Gaussian noise: $z_0 \sim \mathcal{N}(0, I)$.
2. Linear interpolation during training toward a clean latent video $z_1$:
   $$z_\tau = (1 - \tau)z_0 + \tau z_1, \qquad \tau \in [0, 1]$$
3. **Training target (shockingly simple!):** Predict the straight-line **velocity vector**:
   $$v_{\text{target}} = z_1 - z_0$$
   The neural network $\mathbf{v}_\theta(z_\tau, \tau, \text{prompt})$ is trained via **backpropagation (calculus)**: compute prediction error $\|\mathbf{v}_\theta - (z_1 - z_0)\|^2$, take partial derivatives $\frac{\partial \mathcal{L}}{\partial \theta}$, nudge billions of weights slightly downhill. Repeat on millions of videos.
4. **Generation (ODE integration):** Start from fresh noise $z_0$, query $\mathbf{v}_\theta$ to get the velocity arrow toward a realistic video, step forward $z_{\tau + \Delta\tau} = z_\tau + \Delta\tau \cdot \mathbf{v}_\theta$, and repeat **~10–50 steps** (coarse layout first, micro glare/blur last).
5. Decode with the 3D VAE → **fluid motion appears with zero hand-written physics code.**

---

## 6. Why Video Models Feel Fluid — Yet Cannot Replace Interactive Code

| Property | Video Model (3D VAE + DiT + Flow Matching) | Real Interactive Code (Physics + Shaders) |
|---|---|---|
| **How motion is stored** | Billions of opaque floating-point weights | ~2 KB of explicit ODEs, normals & shaders |
| **Fluidity / micro-lighting** | Effortlessly learned from millions of real clips | Hard to guess every micro-detail by hand |
| **Interactivity** | **Zero** — plays one frozen movie | **100%** — grabs, reverses, flicks, resizes live |
| **Sharp UI text & geometry** | Drifts, hallucinates letters, flickers | Pixel-perfect forever at any resolution |
| **Compute cost** | Huge GPU per clip | 60–120fps on a phone battery |

> **The big connection:** A **GPU fragment/vertex shader** (`GLSL`/`WebGPU`) is the *miniature, deterministic cousin* of a video model — both run continuous math across every point/pixel in parallel. The breakthrough is **combining AI's gradient optimization with clean, compact, interactive code** (see [DIFFERENTIABLE_PHYSICS_AND_SYNTHESIS.md](DIFFERENTIABLE_PHYSICS_AND_SYNTHESIS.md)).
