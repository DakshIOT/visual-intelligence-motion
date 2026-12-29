# Spring & Physics Presets

Exact parameters for mass $m = 1$ with governing ODE $m\ddot{x} + c\dot{x} + k(x - x^*) = 0$:

$$\omega_n = \sqrt{\frac{k}{m}}, \qquad \zeta = \frac{c}{2\sqrt{km}}, \qquad PO = 100 \cdot \exp\!\left(-\frac{\pi\zeta}{\sqrt{1 - \zeta^2}}\right), \qquad T_s \approx \frac{4}{\zeta\omega_n}$$

| Preset | $k$ (stiffness) | $c$ (damping) | $\omega_n$ (rad/s) | $\zeta$ | Overshoot % | ~2% Settle | Best For |
|---|---:|---:|---:|---:|---:|---:|---|
| `snappy` | 500 | 32 | 22.36 | 0.716 | 4.0% | ~250 ms | Crisp buttons, toggles, micro-confirmations |
| `smooth` | 300 | 30 | 17.32 | 0.866 | 0.4% | ~267 ms | Drawers, sheet repositions, smooth layout shifts |
| `popover` | 235 | 25 | 15.33 | 0.815 | 1.2% | ~320 ms | Calendar Popover notch reveal, floating menus |
| `gentle` | 120 | 20 | 10.95 | 0.913 | 0.1% | ~400 ms | Soft panels, ambient elevation, calm transitions |
| `bouncy` | 400 | 18 | 20.00 | 0.450 | 20.5% | ~444 ms | Playful badges, attention pops (use sparingly) |
| `card-split` | 55 | 13 | 7.42 | 0.876 | 0.3% | ~615 ms | Referral Bonus Split master progress `p` (deliberate physical flip) |

## Discrete 60fps Particle Springs
For per-frame velocity loops $v \leftarrow (v + k_{\text{frame}}(\text{home} - x)) \cdot d_{60}$ (normalize to $\Delta t$ via $d_{\Delta t} = d_{60}^{60\Delta t}$):

| Preset | $k_{\text{frame}}$ | $d_{60}$ | Pointer Radius | Feel |
|---|---:|---:|---:|---|
| `grass-petals` (Energy Cards v2) | 0.042 | 0.845 | `0.34 * W` | Loose drift, wide scatter, ~2s calm reform |
| `crisp-glyphs` (Energy Cards v1) | 0.055 | 0.820 | `78 px` | Tighter snap-back (less floaty) |

## Inverse Design Helper
Want a custom settle time $T_s$ (seconds) with damping ratio $\zeta$?
- 0% overshoot: $\zeta = 1.0$
- ~5% overshoot: $\zeta = 0.690$
- ~10% overshoot: $\zeta = 0.591$
- ~15% overshoot: $\zeta = 0.517$

Compute: $\omega_n = \dfrac{4}{\zeta T_s}$, $k = m\omega_n^2$, $c = 2\zeta\sqrt{km}$.
Or recover directly from a video track with `python tools/fit_motion.py trajectory.csv`.
