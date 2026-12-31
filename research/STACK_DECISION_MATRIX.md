# Language & Stack Decision Matrix (Per App / Site)

**Core Rule:** *Math is the real language of motion.* Languages are delivery trucks. Never force Python, Rust, CSS, or Three.js onto every project — let **`tools/stack_selector.py`** choose the best language, shader layer, and library **for that specific app/site and motion physics**.

| App / Site Target | Simple UI / Popovers / Toggles | Curved Folds / 3D / Origami | Shaders / SDF / Dither / Glow | Particles (< 15k) | Heavy Physics / Sims (15k+) |
|---|---|---|---|---|---|
| **Web (React / Next.js)** | **TS + Motion** (+ `spring.js`) | **TS + R3F / Three.js + GLSL** *(like `Dksie09/unfold`!)* | **TS + Three.js/OGL + GLSL** | **Canvas2D** or **Three.js `Points`** | **TS + WebGPU (WGSL)** or **Rust → WASM** |
| **Web (Zero-build / Vanilla)** | **JS + `spring.js` / SVG** | **JS + Three.js + GLSL** | **JS + WebGL2 GLSL** | **Canvas2D** (`TopoGlyphField.js`) | **Rust → WASM** + WebGPU |
| **iOS (Native)** | **Swift (SwiftUI)** `spring()` | **Swift + Metal / RealityKit** | **Metal (MSL)** `.layerEffect` | **SpriteKit / Metal** | **Metal Compute** |
| **Android (Native)** | **Kotlin (Compose)** `spring()` | **Kotlin + Filament / AGSL** | **AGSL RuntimeShader** (API 33+) | **Canvas / AGSL** | **Vulkan / NDK C++** |
| **Cross-Platform Mobile** | **Dart (Flutter)** / **TS (Reanimated)** | **Flutter Impeller** / **RN Skia** | **GLSL / SkSL** | **CustomPainter / Skia** | **C++ / Rust FFI** |
| **AAA / Indie Games** | Engine UI Tween | **C++ (Unreal) / C# (Unity) / Godot** | **HLSL / Godot Shader** | **Niagara / VFX Graph** | **C++ / Rust ECS + Compute** |
| **Video Perception ("Brain")** | **Python** (`OpenCV/NumPy/SciPy`) | **PyTorch** (`CoTracker3`, `SAM 2`, `SEA-RAFT`) | **CUDA / Triton** | **Python + NumPy** | **Rust (PyO3)** if CPU bottlenecks |

## Case Studies Proven in This Repo
- **Calendar Popover (`9/10`):** Simple UI + concave notch + delayed fade → **Vanilla JS + single closed SVG path + RK4 `spring.js`**. Zero WebGL bloat!
- **VELUM 2026 (`9/10`):** Crisp 43×54 ASCII/brand glyph field at ~28fps stepped → **Canvas2D + `exactCriticallyDampedSpring`**. Sharper & faster than DOM spans!
- **`Dksie09/unfold` (Source Study):** Hand-drawn 3D origami pop-up book journal → **TypeScript + Next.js + React Three Fiber + Three.js + GLSL `paperMaterial` shader + `OrthographicCamera` (`32°` pitch)**. Zero PNG assets!

## Run It Before Coding
```bash
python tools/stack_selector.py --target web-react --motion "3d paper pop-up book with watercolor shader"
python tools/stack_selector.py --target ios --motion "liquid gooey card flip"
python tools/stack_selector.py --target web-vanilla --particles 30000 --motion "fluid sand"
```
`tools/run_pipeline.py` runs `stack_selector.py` automatically and writes **§8 Recommended Language & Stack** right inside `MOTION_BRIEF.md`.
