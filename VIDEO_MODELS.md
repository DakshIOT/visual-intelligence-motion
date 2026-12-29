# Video Models
Goal: see motion/animation, implement in site/app.
Video models: 3D VAE compresses clip space+time latent, spacetime patch tokens, diffusion transformer denoises all frames jointly, spatial+temporal attention tracks identity/trajectory/momentum, text/image conditioning. Motion learned statistically, no rig/keyframes/physics engine. Flicker/drift = temporal coherence failure.
Lesson: joint space-time tokens + temporal attention. Our skill inverse: video -> tokens/flow/geometry/physics -> code motion.

Deep analysis local, not pushed yet.
Training: curated clips + dense recaption, 3D VAE 4x8x8, spacetime tokens 1x2x2, full 3D attention, flow matching straight noise path, joint image+video variable size, staged resolution/duration, expert high-noise layout low-noise detail.
Implement in ours: joint timeline not frame guesses; spacetime patch grid; temporal attention analogue = track same element across time; dense caption/spec of motion; flow+depth+RGB branches; codec I/P residual sparsity; motion-token fusion; temporal grounding events; coarse-to-fine layout then micro; dataset scaling.
Repos stars: ComfyUI 153k, Wan2.2 21k, Wan2.1 17.8k, CogVideo 13.4k, Hunyuan 13k, LTX 11.9k.
HF: SIS-Motion flow fusion, RynnWorld RGB-depth-flow, Mage-VL codec tokens, GAM temporal grounding.
Open local GPU: Wan2.2 5B 24GB, Hunyuan1.5 14GB offload, CogVideoX 5-10GB, LTX fast/audio, ComfyUI/Wan2GP. Behind: CUDA/PyTorch, quantization FP8/INT8, CPU offload, VAE tiling, LoRA fine-tune.
WebGPU: good for our motion rendering, flow/edge/glare/shadow compute shaders, small models; not full video DiT training/generation practical in browser yet.
Integrate: generate reference variants, first/last frame, motion LoRA dataset, WebGPU micro physics renderer, accuracy benchmark.
