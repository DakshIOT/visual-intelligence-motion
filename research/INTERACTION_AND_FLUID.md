# Interaction & Fluid Motion Laws

> **Core thesis:** AI samples frames, but **frames cannot see motion, fluidity, or interaction.**
> A recorded video shows *one scripted trajectory*—never what happens when a user grabs mid-flight, reverses halfway, flicks slowly vs. fast, or drags past a boundary.
> To build true visual intelligence, move up the ladder:
> **Frames → Trajectories → Spacetime Fields (vel/accel/jerk/div/curl) → Governing Laws → Live Interactive Feel.**

---

## 1. The Hierarchy of Motion Understanding

| Level | Representation | What It Captures | Blind Spot |
|---|---|---|---|
| **0 · Pixels** | Individual frames | Static layout, colors, text | Zero velocity, zero cause |
| **1 · Diffs** | Energy $E(t)$, heatmaps | *When* and *where* motion happened | No direction or identity |
| **2 · Tracks** | Trajectories $(x(t), y(t))$ | Path, overshoot, settle time | No fluid/field or shading |
| **3 · Fields** | Flow $\mathbf{u}(x,y,t)$, $\nabla\cdot\mathbf{u}$, $\nabla\times\mathbf{u}$, jerk $\dddot{x}$ | Expansion, swirl, shear, smoothness, weight | Still one scripted rollout |
| **4 · Laws** | Coupled ODEs, constraints, material shaders | **Interaction:** interrupt, flick, resist, follow-through | Needs human touch-testing |

---

## 2. Kinematics Beyond Position: Velocity, Acceleration & Jerk

Human vision is hypersensitive to **discontinuities in acceleration and jerk** (3rd derivative). Two motions with identical start, end, and duration can feel completely different—one robotic, one alive—purely because of their jerk profile.

$$\dot{x} = \frac{dx}{dt} \text{ (velocity)}, \qquad \ddot{x} = \frac{d^2x}{dt^2} \text{ (acceleration)}, \qquad \dddot{x} = \frac{d^3x}{dt^3} \text{ (jerk)}$$

### Minimum-Jerk Trajectory (Flash & Hogan, 1985)
Human arm/hand reaches naturally minimize integrated squared jerk $\int_0^T \dddot{x}(t)^2\,dt$, yielding the exact 5th-order polynomial (identical to Perlin `smootherstep`!):

$$x(u) = x_0 + (x_1 - x_0)\left(10u^3 - 15u^4 + 6u^5\right), \qquad u = \operatorname{clamp}\!\left(\frac{t - t_0}{T}, 0, 1\right)$$

- Zero velocity **and** zero acceleration at both ends → silky starts and landings.
- Use **Minimum-Jerk** as a smoothness baseline to diagnose robotic linear/abrupt eases.

### Dimensionless Jerk (Smoothness Metric from Biomechanics)
Scale-invariant measure of how jerky (or robotic/jittery) a movement is:

$$DJ = -\ln\!\left(\frac{(t_2 - t_1)^3}{v_{\text{peak}}^2} \int_{t_1}^{t_2} \dddot{x}(t)^2\,dt\right)$$

- **Higher (less negative)** = smoother, more organic movement.
- **Sharp negative spikes** = frame pops, quantized steps, abrupt stops, or broken shadow/label swaps.
- Compute on Savitzky-Golay–smoothed tracks so pixel quantization doesn't fake jerk spikes (implemented in [tools/kinematics_check.py](../tools/kinematics_check.py)).

---

## 3. Flow-Field Physics (From Dense Flow $\mathbf{u}(x,y) = (u, v)$)

Single-point curves miss fluid/material behavior. Compute spatial derivatives of optical flow to classify *what kind* of physics is happening:

| Field Quantity | Formula | Visual / Physical Meaning |
|---|---|---|
| **Speed** | $s = \sqrt{u^2 + v^2}$ | Kinetic intensity map |
| **Divergence** | $\nabla\cdot\mathbf{u} = \dfrac{\partial u}{\partial x} + \dfrac{\partial v}{\partial y}$ | **> 0:** radial expansion, zoom-in, pop, burst · **< 0:** collapse, zoom-out, pinch |
| **Curl / Vorticity** | $\omega = \dfrac{\partial v}{\partial x} - \dfrac{\partial u}{\partial y}$ | Spin, card tilt/fan, turbine blades, swirl, paper curl edge |
| **Shear Strain** | $\gamma = \dfrac{\partial u}{\partial y} + \dfrac{\partial v}{\partial x}$ | Lagged corners, cloth skew, whip drag, parallax slip |
| **Direction Coherence** | $C = \dfrac{\|\sum w_i \hat{\mathbf{u}}_i\|}{\sum w_i} \in [0, 1]$ | **~1.0:** rigid translation · **low:** particle scatter, turbulence, multi-layer counter-motion |

Computed automatically in [tools/analyze_motion.py](../tools/analyze_motion.py) (`flow_divergence.png`, `flow_curl.png`, and summary scalars in `telemetry.json`).

---

## 4. Governing Laws of Interactive "Fluid Interfaces"

Video shows *what happened once*. Interactive code needs the **laws that handle every possible user gesture**:

### A. Mid-Flight Interruption & Velocity Inheritance
- **Rule:** Never reset velocity to `0` when the target flips or a gesture interrupts an active transition.
- **How:** Keep a stateful `DampedSpring { position, velocity, target }`. When the user reverses or grabs, only update `target` (or hand off gesture release velocity `v0` directly into the spring). Continuity in position *and* velocity = alive feel.

### B. Momentum Projection (Flick-to-Rest)
When a user releases a drag at position $x_0$ with velocity $v_0$ (px/s) and exponential deceleration rate $d \in (0, 1)$ per millisecond (Apple WWDC *Fluid Interfaces*):

$$x_{\text{projected}} = x_0 + \frac{v_0}{1000} \cdot \frac{d}{1 - d}$$

- Normal scroll feel: $d \approx 0.998$ (long silky coast)
- Fast / crisp pager snap: $d \approx 0.990$ (tight stop)
- Pick the nearest detent/card to $x_{\text{projected}}$, then animate there with a spring seeded at $v_0$!

### C. Nonlinear Rubber-Banding (Boundary Resistance)
When dragging past a min/max limit by overshoot $\Delta x$ over container dimension $D$:

$$x_{\text{rubber}}(\Delta x, D, c) = \frac{\Delta x \cdot D \cdot c}{D + c \cdot |\Delta x|}, \qquad c \approx 0.55$$

As $|\Delta x| \to \infty$, displacement asymptotically approaches $D$—you *feel* the physical wall giving gently instead of freezing hard or flying off-screen.

### D. Coupled Secondary Motion (Cause → Lag → Follow-Through)
Never animate coupled elements independently with unrelated easings:
- **Card flip chain:** input/progress `p` → flip $\theta(p)$ → arch bulge $D(\theta)$ → analytic normal $\mathbf{n}(s, \theta)$ → GGX glare & raking diffuse → contact shadow $\ell(\theta)$ → overlap shadow `fan(p)`.
- **Grass / fluid wake chain:** pointer `(p, v_p)` → radial repulsion + velocity fling → weak home spring ($k \approx 0.042, d \approx 0.845$) → slow ~2s settle → ambient sway layered additively.

---

## 5. Interactive Feel Test Protocol (Beyond Video Diffing)

Video diffs cannot catch interaction bugs. Test every interactive component against these 5 live gestures:
1. **Mid-flight grab:** Interrupt at 50% progress — zero jump, zero velocity snap.
2. **Rapid toggle spam:** Reverse 5× in 1 second — stays bounded, smoothly redirects.
3. **Slow drag vs. fast flick:** Slow drag follows 1:1; fast flick projects naturally to the next detent with inherited velocity.
4. **Boundary overshoot:** Pull past start/end — smooth rubber-band curve, soft spring return.
5. **Pointer sweep & exit (particles/fluid):** Fast swipe flings particles along cursor vector; releasing lets them drift and calm over ~2s without snapping.

---

## 6. Key References
- **Flash & Hogan (1985)** — *The Coordination of Arm Movements: An Experimentally Confirmed Mathematical Model* (minimum-jerk principle)
- **Apple WWDC (2018)** — *Designing Fluid Interfaces* (velocity inheritance, momentum projection, rubber-banding)
- **Gibson (1979)** — *Ecological Approach to Visual Perception* (optic flow invariants & time-to-contact $\tau$)
- **Adelson & Bergen (1985)** — *Spatiotemporal Energy Models*
- **Balasubramanian et al. (2015)** — *On the Analysis of Movement Smoothness* (dimensionless jerk / spectral arc length)
