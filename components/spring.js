/**
 * Visual Intelligence Motion — Core Spring & Fluid Interaction Primitives.
 * Zero-dependency ES module mirroring `PRESETS.md` and `rust/vim-physics/src/lib.rs`.
 */

export const PRESETS = Object.freeze({
  snappy: { stiffness: 500, damping: 32, mass: 1 },
  smooth: { stiffness: 300, damping: 30, mass: 1 },
  popover: { stiffness: 235, damping: 25, mass: 1 },
  gentle: { stiffness: 120, damping: 20, mass: 1 },
  bouncy: { stiffness: 400, damping: 18, mass: 1 },
  cardSplit: { stiffness: 55, damping: 13, mass: 1 },
});

export function clamp(x, lo, hi) {
  return Math.max(lo, Math.min(hi, x));
}

/** Map single master progress `p` into normalized [0, 1] phase segment [a, b]. */
export function phaseProgress(p, a, b) {
  if (Math.abs(b - a) < 1e-6) return p >= b ? 1 : 0;
  return clamp((p - a) / (b - a), 0, 1);
}

/** Perlin smootherstep / Flash & Hogan (1985) minimum-jerk curve: 10u^3 - 15u^4 + 6u^5. */
export function minimumJerk(u) {
  const t = clamp(u, 0, 1);
  return t * t * t * (t * (t * 6 - 15) + 10);
}

/** Apple Fluid Interfaces momentum projection (decelRate: 0.998 scroll, 0.990 snap). */
export function projectFlickTarget(pos, velocityPxPerS, decelRate = 0.99) {
  const d = clamp(decelRate, 0.5, 0.9999);
  return pos + (velocityPxPerS / 1000) * (d / (1 - d));
}

/** Nonlinear rubber-banding resistance past a drag boundary (coeff typically 0.55). */
export function rubberBand(overshoot, dimension, coeff = 0.55) {
  const dim = Math.max(1, dimension);
  const c = Math.max(0.01, coeff);
  return (overshoot * dim * c) / (dim + c * Math.abs(overshoot));
}

/** Stateful damped harmonic oscillator that preserves live velocity on mid-flight interrupt. */
export class DampedSpring {
  constructor({ stiffness = 235, damping = 25, mass = 1, initial = 0 } = {}) {
    this.mass = Math.max(1e-4, mass);
    this.stiffness = Math.max(1e-4, stiffness);
    this.damping = Math.max(0, damping);
    this.position = initial;
    this.velocity = 0;
    this.target = initial;
  }

  get omegaN() {
    return Math.sqrt(this.stiffness / this.mass);
  }

  get zeta() {
    return this.damping / (2 * Math.sqrt(this.stiffness * this.mass));
  }

  get overshootPct() {
    const z = this.zeta;
    if (z >= 1) return 0;
    return 100 * Math.exp((-Math.PI * z) / Math.sqrt(1 - z * z));
  }

  get settleTimeMs() {
    const prod = this.zeta * this.omegaN;
    return prod < 1e-6 ? Infinity : (4 / prod) * 1000;
  }

  /** Mid-flight target update — deliberately preserves `this.velocity`. */
  setTarget(nextTarget) {
    this.target = nextTarget;
  }

  /** 4th-order Runge-Kutta step (`dt` in seconds). */
  step(dt) {
    const h = Math.min(Math.max(dt, 0), 0.05);
    const accel = (x, v) =>
      (-this.stiffness * (x - this.target) - this.damping * v) / this.mass;

    const x0 = this.position;
    const v0 = this.velocity;

    const k1x = v0;
    const k1v = accel(x0, v0);
    const k2x = v0 + 0.5 * h * k1v;
    const k2v = accel(x0 + 0.5 * h * k1x, k2x);
    const k3x = v0 + 0.5 * h * k2v;
    const k3v = accel(x0 + 0.5 * h * k2x, k3x);
    const k4x = v0 + h * k3v;
    const k4v = accel(x0 + h * k3x, k4x);

    this.position = x0 + (h / 6) * (k1x + 2 * k2x + 2 * k3x + k4x);
    this.velocity = v0 + (h / 6) * (k1v + 2 * k2v + 2 * k3v + k4v);
    return this.position;
  }

  isSettled(eps = 1e-3) {
    return Math.abs(this.position - this.target) < eps && Math.abs(this.velocity) < eps;
  }
}

/** Lift-driven dynamic contact shadow params (light from upper-left). */
export function computeContactShadow(lift, { baseBlur = 24, baseAlpha = 0.34, drift = 18 } = {}) {
  const l = clamp(lift, 0, 1);
  return {
    offsetX: l * drift,
    offsetY: l * drift * 1.15,
    scaleX: 1 - 0.17 * l,
    scaleY: 1 + 0.55 * l,
    blur: baseBlur + l * baseBlur * 1.4,
    alpha: baseAlpha * (1 - 0.48 * l),
  };
}

/** Daniel Holden ("The Orange Duck") fast Padé approximation of exp(-x) for small x >= 0. */
export function fastNegExp(x) {
  return 1 / (1 + x + 0.48 * x * x + 0.235 * x * x * x);
}

/**
 * Exact closed-form, frame-rate-independent critically damped spring (Spring-It-On / AAA games).
 * Tuned by one human number: `halflife` (seconds for error to halve). Uses exact Math.exp so even
 * extreme frame drops (`dt = 1.0s`) settle accurately with zero overshoot or explosion.
 */
export function exactCriticallyDampedSpring(x, v, target, halflife, dt) {
  const h = Math.max(1e-4, halflife);
  const y = (4 * Math.LN2) / (2 * h);
  const j0 = x - target;
  const j1 = v + j0 * y;
  const eydt = Math.exp(-y * Math.max(0, dt));
  return {
    x: eydt * (j0 + j1 * dt) + target,
    v: eydt * (v - j1 * y * dt),
  };
}

/**
 * AAA Game Animation Inertializer (zero-lag, C1-continuous state transitions).
 * Stores only two floats (`offX`, `offV`) — decays the discontinuity gap when switching clips/targets.
 */
export class Inertializer {
  constructor(halflife = 0.10) {
    this.halflife = Math.max(1e-4, halflife);
    this.offX = 0;
    this.offV = 0;
  }

  /** Capture exact delta when switching from `(oldX, oldV)` straight to `(newX, newV)`. */
  transition(oldX, oldV, newX, newV = 0) {
    this.offX = oldX - newX;
    this.offV = oldV - newV;
  }

  /** Advance decaying delta and return blended `(x, v)` with zero pop. */
  step(dt, targetX, targetV = 0) {
    const decayed = exactCriticallyDampedSpring(this.offX, this.offV, 0, this.halflife, dt);
    this.offX = decayed.x;
    this.offV = decayed.v;
    return {
      x: targetX + this.offX,
      v: targetV + this.offV,
    };
  }
}

/**
 * Freya Holmer frame-rate-independent exponential smoothing.
 * Replaces broken `lerp(a, b, k * dt)`. Typical `decay` values: 1 (slow) .. 25 (snappy).
 */
export function expDecay(a, b, decay, dt) {
  return b + (a - b) * Math.exp(-decay * Math.max(0, dt));
}

/**
 * Inigo Quilez polynomial smooth minimum (`smin`) for gooey/liquid unions in JS, Canvas2D & layout math.
 */
export function smoothMinPoly(a, b, k = 16) {
  const h = clamp(0.5 + (0.5 * (b - a)) / Math.max(k, 1e-6), 0, 1);
  return b * (1 - h) + a * h - k * h * (1 - h);
}

/**
 * Robert Bridson (2007) 2D divergence-free curl-noise velocity field: (d psi / dy, -d psi / dx).
 * Produces organic incompressible swirl flow for particles, smoke & weather fields with zero clumping.
 */
export function curlNoise2D(x, y, noiseFn, eps = 0.01) {
  const inv = 1 / (2 * Math.max(eps, 1e-6));
  const dpdx = (noiseFn(x + eps, y) - noiseFn(x - eps, y)) * inv;
  const dpdy = (noiseFn(x, y + eps) - noiseFn(x, y - eps)) * inv;
  return [dpdy, -dpdx];
}
