# Hugging Face & Open Vision Models

| Role | Model / Repo | Output | Best Use |
|---|---|---|---|
| **Long-range point tracking (primary)** | `facebookresearch/co-tracker` (**CoTracker3**) | `(x, y, visible)` trajectories across clip | Corner lag vs. center bulge, spring overshoot, occlusions |
| **Dense all-pixel tracking** | **AllTracker** (ICCV 2025, `alltracker.github.io`) | High-res dense flow across hundreds of frames | Combined shape deformation + rigid UI motion |
| **Dense optical flow (secondary)** | `princeton-vl/SEA-RAFT` (**SEA-RAFT**) | `(u, v)` flow + Laplace uncertainty/confidence | Particles, grass waves, sweeps, motion heat |
| **Lightweight ONNX flow** | `opencv/optical_flow_estimation_raft` | ONNX RAFT flow | CPU / cross-platform inference without full PyTorch |
| **Object segmentation & tracking** | **SAM 2 / SAM 3 (3.1)** | Per-frame instance masks | Isolate UI layers, separate foreground from background homography |
| **Intrinsic decomposition** | **RGB↔X / V-RGBX**, **Marigold IID** | Albedo, normals, roughness, metallicity, shading | Extract exact glare angle, raking light, overlap shadow falloff |
| **Flow-guided attention prior** | **Flow4Agent** (TGO/MTP motion tokens) | Motion-prior tokens | Focus compute/inspection on high-motion phases |
| **Frame interpolation (caution)** | **RIFE**, **GIMM-VFI** (prefer LPIPS variants) | Slow-mo intermediate frames | Organic footage only; **avoid over crisp UI text** (ghosts letters) |
