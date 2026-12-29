# Physics & Motion Mathematics Reference

> Exact equations used to measure, fit, simulate, and render realistic motion. No vague "make it feel bouncy" heuristics.

---

## 1. Damped Harmonic Oscillator (UI & Physics Springs)

Governing ODE for displacement $x(t)$ toward target $x^*$ with mass $m$, stiffness $k$, damping $c$:

$$m\ddot{x} + c\dot{x} + k(x - x^*) = 0$$

Canonical parameters:

$$\omega_n = \sqrt{\frac{k}{m}} \quad (\text{natural frequency, rad/s}), \qquad \zeta = \frac{c}{2\sqrt{km}} \quad (\text{damping ratio})$$

### Three Regimes (from initial $x(0) = x_0$, $\dot{x}(0) = v_0$, error $e_0 = x_0 - x^*$)

1. **Underdamped ($\zeta < 1$)** — overshoots & settles:
   $$\omega_d = \omega_n\sqrt{1 - \zeta^2}$$
   $$x(t) = x^* + e^{-\zeta\omega_n t}\left(e_0\cos(\omega_d t) + \frac{v_0 + \zeta\omega_n e_0}{\omega_d}\sin(\omega_d t)\right)$$
   - **Percent Overshoot** (step response, $v_0 = 0$):
     $$PO = 100 \cdot \exp\left(-\frac{\pi\zeta}{\sqrt{1 - \zeta^2}}\right)$$
   - **Peak Time:** $t_p = \dfrac{\pi}{\omega_d}$
   - **Approx. 2% Settle Time:** $t_s \approx \dfrac{4}{\zeta\omega_n}$

2. **Critically Damped ($\zeta = 1$)** — fastest arrival with zero overshoot:
   $$x(t) = x^* + \left(e_0 + (v_0 + \omega_n e_0)t\right)e^{-\omega_n t}$$

3. **Overdamped ($\zeta > 1$)** — sluggish, no overshoot:
   $$r_{1,2} = -\omega_n\left(\zeta \mp \sqrt{\zeta^2 - 1}\right), \qquad x(t) = x^* + A e^{r_1 t} + B e^{r_2 t}$$
   where $B = \dfrac{v_0 - r_1 e_0}{r_2 - r_1}$ and $A = e_0 - B$.

### Useful Preset Conversions
- Want **exact 5% overshoot**? Solve $PO = 5 \implies \zeta \approx 0.690$.
- Want **exact 10% overshoot**? $\zeta \approx 0.591$.
- Want **exact 15% overshoot**? $\zeta \approx 0.517$.
- Want settle in $T_s$ seconds with damping ratio $\zeta$?
  $$\omega_n = \frac{4}{\zeta T_s}, \qquad k = m\omega_n^2, \qquad c = 2\zeta\sqrt{km}$$
- **Discrete-frame spring (per-frame CPU loop at $\Delta t = 1/60$):**
  Watch stability! For explicit Euler, $k_{\text{step}}$ is only stable when small. **Semi-implicit (symplectic) Euler** or **exact analytical stepping** is strongly preferred:
  ```
  // Semi-implicit Euler (energy-stable, preserves crisp overshoot)
  let a = (-k * (x - target) - c * v) / m;
  v += a * dt;
  x += v * dt;
  ```
  For frame-rate-independent particles (like Energy Cards' discrete update $v \leftarrow (v + k_{\text{frame}}(target - x)) \cdot d$):
  normalize damping to 60 fps via $d_{\Delta t} = d_{60}^{60 \cdot \Delta t}$ and substep when $\Delta t > 1/60$.

### RK4 Integrator (High-Accuracy Coupled / Nonlinear Springs)
For $\dot{y} = f(y)$ with state $y = (x, v)$:
$$k_1 = f(y), \quad k_2 = f\!\left(y + \tfrac{\Delta t}{2}k_1\right), \quad k_3 = f\!\left(y + \tfrac{\Delta t}{2}k_2\right), \quad k_4 = f(y + \Delta t k_3)$$
$$y_{n+1} = y_n + \frac{\Delta t}{6}(k_1 + 2k_2 + 2k_3 + k_4)$$

---

## 2. Single-Progress Phase Mapping (Exact Reversible Choreography)

Drive coupled multi-phase UI transitions from **one spring scalar $p \in [0, 1]$** so reverse transitions play in exact inverse order for free:

$$\text{phase}(p; a, b) = \operatorname{clamp}\!\left(\frac{p - a}{b - a},\; 0,\; 1\right)$$

Smoothstep / smootherstep shaping on each sub-segment:
$$S_1(u) = u^2(3 - 2u), \qquad S_2(u) = u^3(u(6u - 15) + 10)$$

> **Invariant rule:** UI labels, toggles, badges, and headlines MUST read from actual $p(t)$ (e.g., `p > 0.5`), never from target state, or mid-animation frames contradict themselves.

---

## 3. Cubic Bezier Easing & Exact Inversion

For CSS `cubic-bezier(x_1, y_1, x_2, y_2)` with endpoints $P_0=(0,0)$, $P_3=(1,1)$:

$$B_x(u) = 3(1-u)^2 u x_1 + 3(1-u)u^2 x_2 + u^3$$
$$B_y(u) = 3(1-u)^2 u y_1 + 3(1-u)u^2 y_2 + u^3$$

Given normalized time $t \in [0,1]$, solve $B_x(u) = t$ via **Newton-Raphson** (fallback to bisection if $|B_x'(u)| < 10^{-6}$):
$$u_{k+1} = u_k - \frac{B_x(u_k) - t}{B_x'(u_k)}$$
Then evaluate easing output $y = B_y(u)$.

**Common equivalents:**
- Smooth out (quint-like): `(0.22, 1, 0.36, 1)`
- Material standard: `(0.2, 0, 0, 1)`
- Emphasized decelerate: `(0.05, 0.7, 0.1, 1)`

---

## 4. Cylindrical / Conical Paper Fold Geometry & Analytic Normals

For a card/bill of width $W$ parameterized horizontally by $s \in [-0.5, 0.5]$ and vertically by $r \in [-0.5, 0.5]$, rotating by flip angle $\theta$:

### Cylindrical Arch Bulge (Centre Leads, Corners Lag)
$$z(s, \theta) = D(\theta)\,(1 - 4s^2)$$
where bulge depth $D(\theta)$ scales with rotation & landing flex:
$$D(\theta, \text{fan}) = W\Big(d_{\text{rest}} + d_{\text{flip}}\sin\theta + d_{\text{land}}\sin(\pi \cdot \text{fan})\Big)$$
Empirically (from Referral Bonus zoom crops):
- $d_{\text{rest}} \approx 0.007\text{–}0.015$ (paper is never mathematically flat)
- $d_{\text{flip}} \approx 0.115$ (peaks near edge-on $\theta = \pi/2$)
- $d_{\text{land}} \approx 0.02\text{–}0.04$ (landing flex pulse)

### Analytic Slope & Surface Normal (Zero Faceting!)
$$\frac{\partial z}{\partial s} = -8 D(\theta)\, s$$
With local physical coordinate $x = s W$:
$$\frac{\partial z}{\partial x} = -\frac{8 D(\theta)\, s}{W}, \qquad \mathbf{T}_x = \left(1, 0, \frac{\partial z}{\partial x}\right), \qquad \mathbf{T}_y = (0, 1, 0)$$
$$\mathbf{n}(s) = \frac{\mathbf{T}_x \times \mathbf{T}_y}{\|\mathbf{T}_x \times \mathbf{T}_y\|} = \frac{\left(-\dfrac{\partial z}{\partial x},\; 0,\; 1\right)}{\sqrt{1 + \left(\dfrac{\partial z}{\partial x}\right)^2}}$$

Then rotate $\mathbf{n}$ by the card's rigid transform $R_x(\theta) R_z(\phi)$ to obtain the world-space normal for per-pixel lighting.

### Optional Paper-Curl Cylinder (Calendar Roll)
When a page curls off the bottom edge with rolling radius $R$ and curl line $y_c$:
- Points with $y \le y_c$ stay flat on the page ($z = 0$).
- Points with $y > y_c$ wrap around the cylinder of arc $L = y - y_c$, angle $\alpha = L / R$:
  $$y' = y_c + R\sin\alpha, \qquad z' = R(1 - \cos\alpha)$$
  For full rolls ($\alpha > \pi$), back-face shading darkens inner paper lip slightly (lip stays thin until approaching the top anchor, then expands!).

---

## 5. Angle-Driven Specular Glare (Blinn-Phong / GGX) & Dynamic Shadows

**Rule:** Shine is a function of **normal vs. light/view angle**, never wall-clock time. Reversing a transition retraces the glare automatically.

### Blinn-Phong & GGX Microfacet Term
Given unit surface normal $\mathbf{n}$, light direction $\mathbf{l}$, view direction $\mathbf{v}$, and halfway vector $\mathbf{h} = \dfrac{\mathbf{l}+\mathbf{v}}{\|\mathbf{l}+\mathbf{v}\|}$:
- **Diffuse raking light:** $I_d = \max(0, \mathbf{n}\cdot\mathbf{l})$
- **Blinn-Phong sheen:** $I_s = \max(0, \mathbf{n}\cdot\mathbf{h})^{p_{\text{gloss}}}$ (paper/satin: $p \in [12, 48]$)
- **GGX normal distribution** (roughness $\alpha_r = \text{roughness}^2$):
  $$D_{\text{GGX}}(\mathbf{n}\cdot\mathbf{h}) = \frac{\alpha_r^2}{\pi\Big((\mathbf{n}\cdot\mathbf{h})^2(\alpha_r^2 - 1) + 1\Big)^2}$$
- **Schlick Fresnel** (grazing edge sheen, paper $F_0 \approx 0.04$):
  $$F(\mathbf{v}\cdot\mathbf{h}) = F_0 + (1 - F_0)(1 - \mathbf{v}\cdot\mathbf{h})^5$$

### Lift-Driven Contact Shadow
As normalized lift $\ell \in [0, 1]$ increases (with light from upper-left):
- Offset: $\Delta x = \ell \cdot s_x$, $\Delta y = \ell \cdot s_y$ (drift down-right)
- Scale: $\text{scale}_x = 1 - 0.17\ell$, $\text{scale}_y = 1 + 0.55\ell$
- Blur radius: $\sigma(\ell) = \sigma_0 + k_\sigma \ell$
- Opacity: $\alpha(\ell) = \alpha_0 (1 - 0.48\ell)$ (energy spreads over larger area)
- **Overlap shadow** (upper card onto lower card): offset, blur, and alpha scale monotonically with separation $\text{fan}(p)$.

---

## 6. Isometric / Affine Ground-Plane Projection (Material Particles)

To embed text/numbers *inside* an isometric grass/sand/snow surface, map 2D glyph coords $(g_x, g_y)$ through the measured ground-plane basis vectors $(\mathbf{u}, \mathbf{v})$ and origin $\mathbf{o}$:

$$\mathbf{p}_{\text{screen}} = \mathbf{o} + g_x \mathbf{u} + g_y \mathbf{v}$$

From Energy Cards v2 measurements:
- $\mathbf{u} = (0.885, 0.505)$ (rightward down ~30° ground slope)
- $\mathbf{v} = (0.460, -0.545)$ (up-right foreshortened letter-up axis)
- **Keep glyph height constant** (e.g. `18%` is physically shorter than `6.4kW`—never stretch horizontally).

### Particle Repulsion + Velocity Fling + Home Spring
For each particle $i$ with position $\mathbf{x}_i$, velocity $\mathbf{v}_i$, home $\mathbf{h}_i$, pointer $\mathbf{p}$, pointer velocity $\mathbf{v}_p$, influence radius $R$:
$$d = \|\mathbf{x}_i - \mathbf{p}\|, \qquad w = \max\!\left(0, 1 - \frac{d}{R}\right)^2$$
$$\mathbf{f}_{\text{repel}} = w \left(F_r \frac{\mathbf{x}_i - \mathbf{p}}{d + \varepsilon} + F_v \mathbf{v}_p\right)$$
$$\mathbf{f}_{\text{home}} = k(\mathbf{h}_i - \mathbf{x}_i)$$
Use **weak spring + high-ish damping** (Energy Cards v2: $k = 0.042$, damp $= 0.845$, $R = 0.34W$) so disturbed particles drift and settle over ~2s rather than snapping back rigidly.

### Morph Pairing (Shorter, Non-Tangled Particle Transitions)
Instead of randomly reassigning particle $i$ from old value glyph to new value glyph, **resample both shapes to equal count $N$** and pair by sorting along the ground-plane axis (or polar angle / approximate Sinkhorn optimal transport). Mean travel distance drops sharply and morphs feel intentional.

---

## 7. Spatiotemporal Kymographs, Homography & Filtering

### X-T / Y-T Kymograph (Adelson & Bergen Energy Slice)
Given video volume $I(x, y, t)$:
- **Vertical slice** at column $x_0$: $K_Y(t, y) = I(x_0, y, t)$ — exposes vertical motion curves, bounce/overshoot, roll height, and odometer travel directly as pixel curves!
- **Horizontal slice** at row $y_0$: $K_X(t, x) = I(x, y_0, t)$ — exposes horizontal fans, reveal sweeps, and stagger offsets!
- **Motion-energy curve:**
  $$E(t) = \frac{1}{HW} \sum_{x,y} |I(x, y, t) - I(x, y, t-1)|$$
  Segment phases automatically where $E(t)$ crosses adaptive thresholds (hold $\leftrightarrow$ moving $\leftrightarrow$ peak $\leftrightarrow$ settle).

### Background Homography (Removing Camera Zoom/Pan)
On keypoints $\{(\mathbf{q}_j, \mathbf{q}_j')\}$ strictly **outside** foreground object masks, solve the $3\times 3$ homography $\mathbf{H}$ via RANSAC (`cv2.findHomography`):
$$\mathbf{q}' \sim \mathbf{H}\mathbf{q}$$
Warp frame $t+1$ by $\mathbf{H}^{-1}$ to register it to frame $t$. Any remaining residual motion is **pure UI/object motion**, not promo camera zoom!

### Smoothing Noisy Point Tracks (Zero Phase Shift)
- Use a **Savitzky-Golay filter** (`scipy.signal.savgol_filter`) rather than a moving average—it removes quantization noise while preserving sharp peak velocity and overshoot!
- Compute numerical velocity $\dot{x}(t)$ and acceleration $\ddot{x}(t)$ from the filtered curve to detect impulse starts and exact phase boundaries.

### Color Palette Interpolation (Day → Dusk → Night)
Never linearly lerp RGB straight from bright day to dark navy—it passes through muddy grey. Use a **3-stop perceptual ramp** (prefer **OKLab** or **Lab**, or add a dusk/dawn tint bell):
$$w_{\text{dusk}}(n) = \sin(\pi n), \qquad n \in [0, 1]$$
where $n = 0$ is day, $n = 1$ is night, and $w_{\text{dusk}}$ peaks at mid-transition (lavender/amber intermediate).
