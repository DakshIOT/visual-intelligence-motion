//! Visual Intelligence Motion — Core Physics Library (`vim-physics`).
//!
//! Shared math engine for browser WASM (Three.js zero-copy typed arrays) and native Rust tooling:
//! - `DampedSpring`: analytical step response, semi-implicit Euler, RK4, overshoot & settle metrics
//! - `phase_progress` / `smootherstep`: reversible single-progress choreography helpers
//! - `CylindricalFold`: card/paper arch bulge, analytic normals, GGX glare & lift-driven shadow
//! - `ParticleField`: spring-home particles, frame-rate-normalized damping, pointer repel/fling, burst
//! - `project_isometric` & `sort_pair_indices`: ground-plane text projection & shorter morph pairing

use std::f32::consts::PI;

#[cfg(feature = "wasm")]
use wasm_bindgen::prelude::*;

/// Clamp `x` to `[lo, hi]`.
#[inline]
pub fn clamp(x: f32, lo: f32, hi: f32) -> f32 {
    x.max(lo).min(hi)
}

/// Map master progress `p` into normalized `[0, 1]` phase segment `[a, b]`.
#[inline]
pub fn phase_progress(p: f32, a: f32, b: f32) -> f32 {
    if (b - a).abs() < 1e-6 {
        return if p >= b { 1.0 } else { 0.0 };
    }
    clamp((p - a) / (b - a), 0.0, 1.0)
}

/// Perlin smootherstep / Flash & Hogan (1985) minimum-jerk trajectory: C2-continuous easing.
#[inline]
pub fn smootherstep(u: f32) -> f32 {
    let t = clamp(u, 0.0, 1.0);
    t * t * t * (t * (t * 6.0 - 15.0) + 10.0)
}

/// Alias highlighting Flash & Hogan (1985) minimum-jerk reaching profile (`10u^3 - 15u^4 + 6u^5`).
#[inline]
pub fn minimum_jerk(u: f32) -> f32 {
    smootherstep(u)
}

/// Apple Fluid Interfaces momentum projection: predict resting position from release velocity.
/// Typical `decel_rate`: `0.998` (silky scroll) or `0.990` (crisp snap).
#[inline]
pub fn project_flick_target(pos: f32, velocity_px_per_s: f32, decel_rate: f32) -> f32 {
    let d = clamp(decel_rate, 0.5, 0.9999);
    pos + (velocity_px_per_s / 1000.0) * (d / (1.0 - d))
}

/// Nonlinear rubber-banding resistance past a drag boundary (`coeff` typically `0.55`).
#[inline]
pub fn rubber_band(overshoot: f32, dimension: f32, coeff: f32) -> f32 {
    let dim = dimension.max(1.0);
    let c = coeff.max(0.01);
    (overshoot * dim * c) / (dim + c * overshoot.abs())
}

/// Daniel Holden ("The Orange Duck") fast Padé approximation of `exp(-x)` for `x >= 0`.
#[inline]
pub fn fast_neg_exp(x: f32) -> f32 {
    1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x)
}

/// Exact frame-rate-independent critically damped spring (`halflife` in seconds).
/// Uses exact `exp()` so even extreme frame drops (`dt = 1.0s`) settle accurately with zero blowup.
pub fn exact_critically_damped_spring(x: f32, v: f32, target: f32, halflife: f32, dt: f32) -> (f32, f32) {
    let h = halflife.max(1e-4);
    let d = dt.max(0.0);
    let y = (4.0 * std::f32::consts::LN_2) / (2.0 * h);
    let j0 = x - target;
    let j1 = v + j0 * y;
    let eydt = (-y * d).exp();
    (eydt * (j0 + j1 * d) + target, eydt * (v - j1 * y * d))
}

/// AAA game animation Inertializer: zero-lag C1-continuous state switching using 2 floats.
#[derive(Debug, Clone, Copy)]
pub struct Inertializer {
    pub halflife: f32,
    pub off_x: f32,
    pub off_v: f32,
}

impl Inertializer {
    pub fn new(halflife: f32) -> Self {
        Self {
            halflife: halflife.max(1e-4),
            off_x: 0.0,
            off_v: 0.0,
        }
    }

    pub fn transition(&mut self, old_x: f32, old_v: f32, new_x: f32, new_v: f32) {
        self.off_x = old_x - new_x;
        self.off_v = old_v - new_v;
    }

    pub fn step(&mut self, dt: f32, target_x: f32, target_v: f32) -> (f32, f32) {
        let (ox, ov) = exact_critically_damped_spring(self.off_x, self.off_v, 0.0, self.halflife, dt);
        self.off_x = ox;
        self.off_v = ov;
        (target_x + ox, target_v + ov)
    }
}

/// Damped harmonic oscillator: `m * x'' + c * x' + k * (x - target) = 0`.
#[derive(Debug, Clone, Copy)]
pub struct DampedSpring {
    pub mass: f32,
    pub stiffness: f32,
    pub damping: f32,
    pub position: f32,
    pub velocity: f32,
    pub target: f32,
}

impl DampedSpring {
    pub fn new(mass: f32, stiffness: f32, damping: f32, initial: f32) -> Self {
        Self {
            mass: mass.max(1e-4),
            stiffness: stiffness.max(1e-4),
            damping: damping.max(0.0),
            position: initial,
            velocity: 0.0,
            target: initial,
        }
    }

    #[inline]
    pub fn omega_n(&self) -> f32 {
        (self.stiffness / self.mass).sqrt()
    }

    #[inline]
    pub fn zeta(&self) -> f32 {
        self.damping / (2.0 * (self.stiffness * self.mass).sqrt())
    }

    /// Percent overshoot for a unit step response starting from rest (`zeta < 1`).
    pub fn overshoot_pct(&self) -> f32 {
        let z = self.zeta();
        if z >= 1.0 {
            0.0
        } else {
            100.0 * (-PI * z / (1.0 - z * z).sqrt()).exp()
        }
    }

    /// Approximate 2% settle time in seconds.
    pub fn settle_time_s(&self) -> f32 {
        let prod = self.zeta() * self.omega_n();
        if prod < 1e-6 {
            f32::INFINITY
        } else {
            4.0 / prod
        }
    }

    /// Semi-implicit (symplectic) Euler step — fast and energy-stable.
    pub fn step_euler(&mut self, dt: f32) -> f32 {
        let a = (-self.stiffness * (self.position - self.target) - self.damping * self.velocity)
            / self.mass;
        self.velocity += a * dt;
        self.position += self.velocity * dt;
        self.position
    }

    /// 4th-order Runge-Kutta step — high accuracy for stiff or reference-verification springs.
    pub fn step_rk4(&mut self, dt: f32) -> f32 {
        let accel = |x: f32, v: f32| -> f32 {
            (-self.stiffness * (x - self.target) - self.damping * v) / self.mass
        };
        let x0 = self.position;
        let v0 = self.velocity;

        let k1x = v0;
        let k1v = accel(x0, v0);

        let k2x = v0 + 0.5 * dt * k1v;
        let k2v = accel(x0 + 0.5 * dt * k1x, k2x);

        let k3x = v0 + 0.5 * dt * k2v;
        let k3v = accel(x0 + 0.5 * dt * k2x, k3x);

        let k4x = v0 + dt * k3v;
        let k4v = accel(x0 + dt * k3x, k4x);

        self.position = x0 + (dt / 6.0) * (k1x + 2.0 * k2x + 2.0 * k3x + k4x);
        self.velocity = v0 + (dt / 6.0) * (k1v + 2.0 * k2v + 2.0 * k3v + k4v);
        self.position
    }

    /// Exact closed-form step response `0 -> 1` at time `t >= 0` with zero initial velocity.
    pub fn sample_step(&self, t: f32) -> f32 {
        if t <= 0.0 {
            return 0.0;
        }
        let wn = self.omega_n();
        let z = self.zeta();
        if z < 1.0 - 1e-5 {
            let root = (1.0 - z * z).sqrt();
            let wd = wn * root;
            let env = (-z * wn * t).exp();
            1.0 - env * ((wd * t).cos() + (z / root) * (wd * t).sin())
        } else if z <= 1.0 + 1e-5 {
            1.0 - (-wn * t).exp() * (1.0 + wn * t)
        } else {
            let root = (z * z - 1.0).sqrt();
            let r1 = -wn * (z - root);
            let r2 = -wn * (z + root);
            let b = r1 / (r2 - r1);
            let a = -1.0 - b;
            1.0 + a * (r1 * t).exp() + b * (r2 * t).exp()
        }
    }
}

/// Shadow parameters driven by normalized lift `l in [0, 1]` (light from upper-left).
#[derive(Debug, Clone, Copy)]
pub struct ContactShadow {
    pub offset_x: f32,
    pub offset_y: f32,
    pub scale_x: f32,
    pub scale_y: f32,
    pub blur: f32,
    pub alpha: f32,
}

pub fn compute_contact_shadow(lift: f32, base_blur: f32, base_alpha: f32, drift: f32) -> ContactShadow {
    let l = clamp(lift, 0.0, 1.0);
    ContactShadow {
        offset_x: l * drift,
        offset_y: l * drift * 1.15,
        scale_x: 1.0 - 0.17 * l,
        scale_y: 1.0 + 0.55 * l,
        blur: base_blur + l * base_blur * 1.4,
        alpha: base_alpha * (1.0 - 0.48 * l),
    }
}

/// Parabolic cylindrical arch bulge + analytic normal for card/paper flips.
#[derive(Debug, Clone, Copy)]
pub struct CylindricalFold {
    pub width: f32,
    pub d_rest: f32,
    pub d_flip: f32,
    pub d_land: f32,
}

impl CylindricalFold {
    /// Empirically tuned defaults from Referral Bonus v3 zoom crops.
    pub fn paper_bill(width: f32) -> Self {
        Self {
            width: width.max(1e-3),
            d_rest: 0.01,
            d_flip: 0.115,
            d_land: 0.03,
        }
    }

    pub fn bulge_depth(&self, theta_rad: f32, fan: f32) -> f32 {
        let f = clamp(fan, 0.0, 1.0);
        self.width * (self.d_rest + self.d_flip * theta_rad.sin().abs() + self.d_land * (PI * f).sin())
    }

    /// Returns `(z_offset, normal_x, normal_y, normal_z)` at normalized horizontal coord `s in [-0.5, 0.5]`.
    pub fn sample(&self, s: f32, theta_rad: f32, fan: f32) -> (f32, [f32; 3]) {
        let depth = self.bulge_depth(theta_rad, fan);
        let z = depth * (1.0 - 4.0 * s * s);
        let dzdx = -8.0 * depth * s / self.width;
        let inv_len = 1.0 / (1.0 + dzdx * dzdx).sqrt();
        (z, [-dzdx * inv_len, 0.0, inv_len])
    }
}

/// GGX microfacet distribution + Schlick Fresnel specular glare (`paper F0 = 0.04`).
pub fn ggx_specular(n: [f32; 3], l: [f32; 3], v: [f32; 3], roughness: f32) -> f32 {
    let dot = |a: [f32; 3], b: [f32; 3]| a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    let norm = |a: [f32; 3]| {
        let len = dot(a, a).sqrt().max(1e-6);
        [a[0] / len, a[1] / len, a[2] / len]
    };
    let n = norm(n);
    let l = norm(l);
    let v = norm(v);
    let h = norm([l[0] + v[0], l[1] + v[1], l[2] + v[2]]);

    let n_dot_h = clamp(dot(n, h), 0.0, 1.0);
    let v_dot_h = clamp(dot(v, h), 0.0, 1.0);

    let a = roughness.max(0.04) * roughness.max(0.04);
    let a2 = a * a;
    let denom = n_dot_h * n_dot_h * (a2 - 1.0) + 1.0;
    let d_ggx = a2 / (PI * denom * denom).max(1e-5);
    let fresnel = 0.04 + 0.96 * (1.0 - v_dot_h).powi(5);
    d_ggx * fresnel
}

/// Map 2D glyph coords `(gx, gy)` onto an isometric ground plane.
#[inline]
pub fn project_isometric(gx: f32, gy: f32, origin: [f32; 2], u: [f32; 2], v: [f32; 2]) -> [f32; 2] {
    [
        origin[0] + gx * u[0] + gy * v[0],
        origin[1] + gx * u[1] + gy * v[1],
    ]
}

/// Return permutation sorting `(x, y)` points along `(axis_x, axis_y)` to reduce morph tangle.
pub fn sort_indices_along_axis(points_xy: &[f32], axis_x: f32, axis_y: f32) -> Vec<usize> {
    let n = points_xy.len() / 2;
    let mut idxs: Vec<usize> = (0..n).collect();
    idxs.sort_by(|&a, &b| {
        let pa = points_xy[2 * a] * axis_x + points_xy[2 * a + 1] * axis_y;
        let pb = points_xy[2 * b] * axis_x + points_xy[2 * b + 1] * axis_y;
        pa.partial_cmp(&pb).unwrap_or(std::cmp::Ordering::Equal)
    });
    idxs
}

/// Interactive 2D particle field with spring-home, pointer repulsion, velocity fling & burst.
/// Designed for zero-copy upload to Three.js `BufferAttribute`.
#[cfg_attr(feature = "wasm", wasm_bindgen)]
pub struct ParticleField {
    positions: Vec<f32>,  // packed x, y
    velocities: Vec<f32>, // packed vx, vy
    homes: Vec<f32>,      // packed hx, hy
    spring_k: f32,
    damp_60: f32,
    pointer_radius: f32,
    repel_strength: f32,
    fling_strength: f32,
}

#[cfg_attr(feature = "wasm", wasm_bindgen)]
impl ParticleField {
    #[cfg_attr(feature = "wasm", wasm_bindgen(constructor))]
    pub fn new(count: usize, spring_k: f32, damp_60: f32, pointer_radius: f32) -> Self {
        Self {
            positions: vec![0.0; count * 2],
            velocities: vec![0.0; count * 2],
            homes: vec![0.0; count * 2],
            spring_k,
            damp_60: clamp(damp_60, 0.1, 0.999),
            pointer_radius: pointer_radius.max(1.0),
            repel_strength: 18.0,
            fling_strength: 0.35,
        }
    }

    pub fn set_home(&mut self, index: usize, x: f32, y: f32) {
        if index * 2 + 1 < self.homes.len() {
            self.homes[index * 2] = x;
            self.homes[index * 2 + 1] = y;
        }
    }

    pub fn snap_to_homes(&mut self) {
        self.positions.copy_from_slice(&self.homes);
        self.velocities.fill(0.0);
    }

    /// Outward radial burst (used when card values morph, e.g. 6.4kW -> 0.0kW).
    pub fn burst(&mut self, cx: f32, cy: f32, impulse: f32) {
        let n = self.positions.len() / 2;
        for i in 0..n {
            let dx = self.positions[2 * i] - cx;
            let dy = self.positions[2 * i + 1] - cy;
            let len = (dx * dx + dy * dy).sqrt().max(1e-3);
            let jitter = 0.65 + 0.7 * (((i * 2654435761) & 1023) as f32 / 1023.0);
            self.velocities[2 * i] += (dx / len) * impulse * jitter;
            self.velocities[2 * i + 1] += (dy / len) * impulse * jitter;
        }
    }

    /// Advance particle springs with frame-rate-normalized damping (`dt` in seconds).
    pub fn step(&mut self, dt: f32, ptr_x: f32, ptr_y: f32, ptr_vx: f32, ptr_vy: f32, ptr_active: bool) {
        let scale = (dt * 60.0).clamp(0.05, 3.0);
        let damp = self.damp_60.powf(scale);
        let r = self.pointer_radius;
        let r2 = r * r;
        let n = self.positions.len() / 2;

        for i in 0..n {
            let ix = 2 * i;
            let iy = ix + 1;
            let px = self.positions[ix];
            let py = self.positions[iy];
            let mut vx = self.velocities[ix];
            let mut vy = self.velocities[iy];

            vx += (self.homes[ix] - px) * self.spring_k * scale;
            vy += (self.homes[iy] - py) * self.spring_k * scale;

            if ptr_active {
                let dx = px - ptr_x;
                let dy = py - ptr_y;
                let d2 = dx * dx + dy * dy;
                if d2 < r2 {
                    let d = d2.sqrt().max(1e-3);
                    let w = (1.0 - d / r).powi(2);
                    vx += w * ((dx / d) * self.repel_strength + ptr_vx * self.fling_strength) * scale;
                    vy += w * ((dy / d) * self.repel_strength + ptr_vy * self.fling_strength) * scale;
                }
            }

            vx *= damp;
            vy *= damp;
            self.velocities[ix] = vx;
            self.velocities[iy] = vy;
            self.positions[ix] = px + vx * scale;
            self.positions[iy] = py + vy * scale;
        }
    }

    pub fn positions_ptr(&self) -> *const f32 {
        self.positions.as_ptr()
    }

    pub fn positions_len(&self) -> usize {
        self.positions.len()
    }
}

/// Zero-dependency C ABI exports so browsers/Node.js can call `vim_physics.wasm`
/// directly via `WebAssembly.instantiate()` without needing `wasm-bindgen`.
#[no_mangle]
pub extern "C" fn vim_exact_spring_x(x: f32, v: f32, target: f32, halflife: f32, dt: f32) -> f32 {
    exact_critically_damped_spring(x, v, target, halflife, dt).0
}

#[no_mangle]
pub extern "C" fn vim_exact_spring_v(x: f32, v: f32, target: f32, halflife: f32, dt: f32) -> f32 {
    exact_critically_damped_spring(x, v, target, halflife, dt).1
}

#[no_mangle]
pub extern "C" fn vim_minimum_jerk(u: f32) -> f32 {
    minimum_jerk(u)
}

#[no_mangle]
pub extern "C" fn vim_project_flick(pos: f32, velocity_px_per_s: f32, decel_rate: f32) -> f32 {
    project_flick_target(pos, velocity_px_per_s, decel_rate)
}

#[no_mangle]
pub extern "C" fn vim_rubber_band(overshoot: f32, dimension: f32, coeff: f32) -> f32 {
    rubber_band(overshoot, dimension, coeff)
}

#[no_mangle]
pub extern "C" fn vim_step_sample(k: f32, c: f32, t: f32) -> f32 {
    DampedSpring::new(1.0, k, c, 0.0).sample_step(t)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn popover_spring_matches_expected_regime() {
        // Calendar Popover preset: k=235, c=25, m=1
        let s = DampedSpring::new(1.0, 235.0, 25.0, 0.0);
        let z = s.zeta();
        assert!(z > 0.80 && z < 0.83, "unexpected zeta: {z}");
        assert!(s.overshoot_pct() > 0.5 && s.overshoot_pct() < 2.5);
        assert!((s.sample_step(2.0) - 1.0).abs() < 1e-4);
    }

    #[test]
    fn rk4_converges_to_target() {
        let mut s = DampedSpring::new(1.0, 55.0, 13.0, 0.0); // Referral Bonus
        s.target = 1.0;
        for _ in 0..240 {
            s.step_rk4(1.0 / 60.0);
        }
        assert!((s.position - 1.0).abs() < 1e-3);
    }

    #[test]
    fn fold_center_bulges_most_and_normal_tilts_outward() {
        let fold = CylindricalFold::paper_bill(400.0);
        let (zc, nc) = fold.sample(0.0, PI / 2.0, 0.0);
        let (ze, ne) = fold.sample(0.5, PI / 2.0, 0.0);
        assert!(zc > ze);
        assert!(nc[0].abs() < 1e-5);
        assert!(ne[0] > 0.0);
    }

    #[test]
    fn particle_field_repels_and_returns_home() {
        let mut field = ParticleField::new(1, 0.042, 0.845, 100.0);
        field.set_home(0, 50.0, 50.0);
        field.snap_to_homes();
        field.step(1.0 / 60.0, 40.0, 50.0, 0.0, 0.0, true);
        assert!(field.positions[0] > 50.0, "particle should repel rightward");
        for _ in 0..240 {
            field.step(1.0 / 60.0, 0.0, 0.0, 0.0, 0.0, false);
        }
        assert!((field.positions[0] - 50.0).abs() < 0.2, "particle should spring home");
    }

    #[test]
    fn fluid_interaction_primitives_behave() {
        // Momentum projection goes in direction of velocity
        let target = project_flick_target(100.0, 1000.0, 0.990);
        assert!(target > 190.0 && target < 210.0, "unexpected flick target: {target}");

        // Rubber band compresses large overshoot strictly below container dimension
        let rb = rubber_band(500.0, 400.0, 0.55);
        assert!(rb > 0.0 && rb < 400.0, "unexpected rubber band: {rb}");

        // Mid-flight interruption preserves velocity instead of snapping to zero
        let mut s = DampedSpring::new(1.0, 235.0, 25.0, 0.0);
        s.target = 1.0;
        for _ in 0..8 {
            s.step_rk4(1.0 / 60.0);
        }
        let v_before = s.velocity;
        assert!(v_before > 0.5);
        s.target = 0.0; // reverse mid-flight
        assert_eq!(s.velocity, v_before);
    }

    #[test]
    fn exact_spring_and_inertializer_stay_stable() {
        // Extreme frame drop (dt = 0.5s) never overshoots or explodes
        let (x, v) = exact_critically_damped_spring(0.0, 0.0, 100.0, 0.1, 0.5);
        assert!(x > 90.0 && x <= 100.1, "unexpected settled x: {x}");
        assert!(v.abs() < 50.0);

        // Inertializer has exact C1 continuity at t = 0
        let mut inert = Inertializer::new(0.1);
        inert.transition(10.0, 5.0, 100.0, 0.0);
        let (x0, v0) = inert.step(0.0, 100.0, 0.0);
        assert!((x0 - 10.0).abs() < 1e-4);
        assert!((v0 - 5.0).abs() < 1e-4);
        let (x1, _) = inert.step(1.0, 100.0, 0.0);
        assert!((x1 - 100.0).abs() < 0.2);
    }
}
