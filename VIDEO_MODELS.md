# Video Models

Goal: understand how modern video models represent motion and steal their structural ideas for **inverse perception → code motion**.

## How Video DiT Models Represent Motion
- **3D VAE** compresses clip space + time latent (e.g., `4×8×8`).
- **Spacetime patch tokens** (e.g., `1×2×2`) represent joint appearance + trajectory.
- **Diffusion Transformer (DiT)** denoises all frames jointly via **full 3D / spatial+temporal attention**, tracking identity, trajectory, and momentum.
- **Flow matching** learns a straight noise-to-data transport path.
- **Coarse-to-fine generation:** high-noise passes set global layout; low-noise passes resolve micro detail.
- **Failure mode:** flicker/drift = temporal coherence failure. No explicit rig, keyframes, or physics engine.

## What We Invert Into Our Pipeline
- **Joint timeline, not isolated frame guesses** → kymographs + single master timeline `p`.
- **Spacetime patch grid** → X-T / Y-T slices + `CoTracker3` / `AllTracker` dense grids.
- **Temporal attention analogue** → track the *same* element identity across frames with `SAM 2/3` + point tracks.
- **RGB + depth + flow branches** → combine native RGB, edges, flow, and intrinsic shading (`RGB↔X` / `Marigold IID`).
- **Coarse-to-fine** → lock layout/anchor/timing first, then micro fold/glare/shadow second.
- **Residual sparsity** → motion-energy & prediction residual focus effort on phase transitions.

## Ecosystem & Reference Repos (Stars Snapshot)
- Open video / UI repos: ComfyUI (`153k`), Wan2.2 (`21k`), Wan2.1 (`17.8k`), CogVideo (`13.4k`), Hunyuan (`13k`), LTX (`11.9k`).
- HF motion models: `SIS-Motion` (flow fusion), `RynnWorld` (RGB-depth-flow), `Mage-VL` (codec tokens), `GAM` (temporal grounding).
- Local GPU tiers: Wan2.2 5B (`24 GB`), Hunyuan 1.5 (`14 GB` offload), CogVideoX (`5–10 GB`), LTX (fast + audio), ComfyUI / Wan2GP via FP8/INT8 quantization, CPU offload, VAE tiling, LoRA fine-tuning.
- **WebGPU role:** great for our real-time motion rendering, particle compute shaders, edge/glare/shadow passes, and small vision models — not practical for full video DiT training/generation in-browser yet.

## Future Integration Ideas
- Generate controlled reference variants & first/last-frame transitions for stress-testing our motion analyzer.
- Build a motion-LoRA / benchmark dataset pairing synthetic videos with **known ground-truth springs, folds, and shaders**.
- WebGPU micro-physics renderer mirroring `rust/vim-physics`.
