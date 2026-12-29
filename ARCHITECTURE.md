# Visual Intelligence Architecture
Goal: implement any reference animation/motion/interaction in apps/websites.

## Hierarchy
1 Perception: dense frames, RIFE interpolation, RAFT/SEA-RAFT optical flow, Flow4Agent motion tokens, event diff
2 Representation: primal sketch edges, invariant anchor, motion-energy heat, prediction residual, geometry zoom crops
3 Physics: spring-mass-damper, bezier fit, fold/curl, glare, shadow, material
4 Generation: photographic assets fresh, single-element card, shared-element morph
5 Verification: screenshot diff widths/mid/settled, benchmark, failure taxonomy
6 Learning: DATA, PRESETS, LESSONS, Daksh feel 1-10, repo+skill update

Repos: claude-video, claude-video-vision, animation-video-to-code, motiscope, reverse-engineer-animation, RAFT, RIFE
Papers: Flow4Agent, Adelson-Bergen motion energy, Rao-Ballard predictive coding, Gibson optic flow, Marr primal sketch, Hoffman visual intelligence
Flow: reference -> perception -> representation -> physics -> generation -> verification -> feel -> learning -> next app/website motion
Implementation stack: Three.js/WebGL/WebGPU for 3D particles, depth, fold, glare, shadow; GSAP timelines/ScrollTrigger/Flip for choreography; Motion/Framer spring UI; Canvas2D light particles; CSS transforms simple.
Rule: choose renderer by motion physics, not habit.
ply2d danielwh2 3281 stars MIT: zero-WebGL 2.5D sprite stacking, GLB/OBJ/VOX/Aseprite import, React, depth FX, rig IK, agent skill. Use isometric/pixel/fake-3D light, Three.js real 3D/particles.
