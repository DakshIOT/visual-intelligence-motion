# Video Models
Goal: see motion/animation, implement in site/app.
Video models: 3D VAE compresses clip space+time latent, spacetime patch tokens, diffusion transformer denoises all frames jointly, spatial+temporal attention tracks identity/trajectory/momentum, text/image conditioning. Motion learned statistically, no rig/keyframes/physics engine. Flicker/drift = temporal coherence failure.
Lesson: joint space-time tokens + temporal attention. Our skill inverse: video -> tokens/flow/geometry/physics -> code motion.
