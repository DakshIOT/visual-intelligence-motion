# AAA Game Animation Math for UI & Motion

> **Key lesson:** **Steal the *math* from AAA C++ game engines — skip the C++ build headaches.**
> Techniques popularized by **Daniel Holden (*The Orange Duck*, Ubisoft La Forge / Epic Games)** for *For Honor*, *The Last of Us Part II*, and Unreal Engine 5 solve the exact same problems UI & interaction engineers fight every day: **pops on interruption, frame-rate instability, and floaty crossfades.**

---

## 1. Exact Frame-Rate-Independent Critically Damped Spring (*Spring-It-On*)

Standard Euler/RK4 springs explode or drift if a phone drops from `120 Hz` to `20 Hz`. Daniel Holden's **exact closed-form critically damped spring** solves $\zeta = 1$ analytically — **mathematically impossible to blow up at any $\Delta t$** — and lets you tune **one human number: `halflife`** (seconds for distance to halve).

Given current position $x$, velocity $v$, goal $x^*$, and `halflife` $h$:

$$y = \frac{4\ln 2}{2h} = \frac{2\ln 2}{h}, \qquad e = e^{-y\Delta t}$$

$$j_0 = x - x^*, \qquad j_1 = v + j_0 y$$

$$x' = e\,(j_0 + j_1 \Delta t) + x^*, \qquad v' = e\,(v - j_1 y \Delta t)$$

- **Zero overshoot, fastest possible arrival** for a given `halflife`.
- **Fast Padé approximation** (used in games):
  $$e^{-x} \approx \frac{1}{1 + x + 0.48x^2 + 0.235x^3}$$
- **Typical UI `halflife` values:** crisp micro-interactions `0.04–0.07s`, popovers/drawers `0.09–0.13s`, gentle sheets `0.18–0.28s`.

Implemented in [components/spring.js](../components/spring.js) (`exactCriticallyDampedSpring`) and [rust/vim-physics/src/lib.rs](../rust/vim-physics/src/lib.rs) (`exact_critically_damped_spring`).

---

## 2. Inertialization (Zero-Lag Seamless Interruptions)

Normal UI/game crossfading evaluates **both** the old and new animation simultaneously — wasting memory and creating floaty double-motion when users spam taps.

**Inertialization** flips the trick upside-down:
1. **Switch instantly** to the new animation/target $(x_{\text{new}}, v_{\text{new}})$.
2. At the exact switch frame, record the **residual gap**:
   $$\Delta x_0 = x_{\text{old}} - x_{\text{new}}, \qquad \Delta v_0 = v_{\text{old}} - v_{\text{new}}$$
3. Decay $(\Delta x, \Delta v) \to (0, 0)$ using the exact critically damped spring above, and output:
   $$x_{\text{out}}(t) = x_{\text{new}}(t) + \Delta x(t), \qquad v_{\text{out}}(t) = v_{\text{new}}(t) + \Delta v(t)$$

- At $t = 0$: $x_{\text{out}} = x_{\text{new}} + (x_{\text{old}} - x_{\text{new}}) = x_{\text{old}}$ and $v_{\text{out}} = v_{\text{old}}$ — **exact $C^1$ position + velocity continuity (zero pop!)**
- Memory cost: just **two floats** (`offX`, `offV`).

Implemented in [components/spring.js](../components/spring.js) (`Inertializer`) and [rust/vim-physics/src/lib.rs](../rust/vim-physics/src/lib.rs) (`Inertializer`).

---

## 3. Motion Matching → Future "UI Motion Matching"

Instead of hand-wiring brittle `if/else` state machines, AAA locomotion engines keep a **database of real motion captures** and continuously search for the frame/clip best matching the player's current pose, velocity, and desired trajectory.

**Our UI analogue (as [DATA.md](../DATA.md) scales):**
Once we store 30–50+ real measured UI/3D motions (with `ζ`, `halflife`, jerk, divergence/curl, overshoot %, phase sequence, and human feel scores), an agent won't just match by name (*"Calendar Popover"*) — it will query the **nearest measured physics curve** matching the user's requested *intent, gesture, and energy*!

---

## 4. C++ vs. Rust vs. Python (Architectural Verdict)

| Layer | Choice | Why |
|---|---|---|
| **Brain / Vision / Research** | **Python** | Unbeatable AI/CV ecosystem (`PyTorch`, `CoTracker3`, `SAM 2`, `Marigold IID`, `scipy`, `cv2`). |
| **Web / App Runtime** | **JS / TS + GLSL / WebGPU** | Direct browser/DOM/React/Three.js integration with zero build friction. |
| **Future Tiny Standalone Engine ("Motion Bob / Sculta")** | **Rust** (`rust/vim-physics/`) | Same bare-metal, zero-GC speed as C++, **far cleaner WASM (`wasm-pack`)**, single `Cargo` toolchain, compile-time memory & thread safety. |
| **C++** | **Reference for math only** | Best only when embedding straight into existing AAA engines (`Unreal`, `PhysX`, `Jolt`, `Havok`). |

---

## References
- **Daniel Holden (*The Orange Duck*):** *Spring-It-On: The Game Developer's Spring-Roll-Call* — `theorangeduck.com`
- **Daniel Holden:** *Inertialization* & *Code vs. Data Driven Displacement* — `theorangeduck.com` / `github.com/orangeduck/Motion-Matching`
- **David Bollo (GDC 2018):** *Inertialization: High-Performance Animation Transitions in Gears of War*
