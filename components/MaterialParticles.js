/**
 * MaterialParticles — Ground-plane isometric particle engine (Canvas2D or Three.js BufferAttribute).
 *
 * Implements the Energy Cards v2 feel laws:
 *   - Isometric basis mapping `origin + gx * u + gy * v` (values live IN the material)
 *   - Sorted-axis equal-count morph pairing (shorter, cleaner particle travel)
 *   - Frame-rate-normalized damping (`d^(60 * dt)`)
 *   - Weak spring-home + pointer repulsion + pointer velocity fling + value-change burst
 */

export function projectIsometric(gx, gy, origin = [0, 0], u = [0.885, 0.505], v = [0.46, -0.545]) {
  return [origin[0] + gx * u[0] + gy * v[0], origin[1] + gx * u[1] + gy * v[1]];
}

/** Sort `[x, y, ...]` targets along an axis so morph transitions don't tangle unnecessarily. */
export function sortPointsAlongAxis(pointsXY, axisX = 1, axisY = 0) {
  const n = Math.floor(pointsXY.length / 2);
  const idxs = Array.from({ length: n }, (_, i) => i);
  idxs.sort((a, b) => {
    const pa = pointsXY[2 * a] * axisX + pointsXY[2 * a + 1] * axisY;
    const pb = pointsXY[2 * b] * axisX + pointsXY[2 * b + 1] * axisY;
    return pa - pb;
  });
  const out = new Float32Array(n * 2);
  for (let i = 0; i < n; i++) {
    out[2 * i] = pointsXY[2 * idxs[i]];
    out[2 * i + 1] = pointsXY[2 * idxs[i] + 1];
  }
  return out;
}

/** Resample an arbitrary list of `[x,y]` pairs to exact count `targetCount`. */
export function resamplePoints(pairs, targetCount) {
  const out = new Float32Array(targetCount * 2);
  if (!pairs.length) return out;
  for (let i = 0; i < targetCount; i++) {
    const src = pairs[(i * pairs.length) / targetCount | 0];
    out[2 * i] = src[0];
    out[2 * i + 1] = src[1];
  }
  return out;
}

export class MaterialParticles {
  constructor({
    count = 2600,
    springK = 0.042,
    damp60 = 0.845,
    pointerRadius = 110,
    repelStrength = 18,
    flingStrength = 0.35,
  } = {}) {
    this.count = count;
    this.positions = new Float32Array(count * 2);
    this.velocities = new Float32Array(count * 2);
    this.homes = new Float32Array(count * 2);
    this.angles = new Float32Array(count); // tiny clipping/petal orientation
    for (let i = 0; i < count; i++) {
      this.angles[i] = ((i * 2654435761) & 1023) / 1023 * Math.PI;
    }

    this.springK = springK;
    this.damp60 = damp60;
    this.pointerRadius = Math.max(1, pointerRadius);
    this.repelStrength = repelStrength;
    this.flingStrength = flingStrength;
  }

  /** Set morph targets cleanly (resamples + sorts along slope to minimize crossing). */
  setHomes(rawXYPairs, { snap = false, burst = false, burstImpulse = 9.0, sortAxis = [0.885, 0.505] } = {}) {
    const resampled = resamplePoints(rawXYPairs, this.count);
    const sorted = sortPointsAlongAxis(resampled, sortAxis[0], sortAxis[1]);
    this.homes.set(sorted);

    if (snap) {
      this.positions.set(this.homes);
      this.velocities.fill(0);
    } else if (burst) {
      let cx = 0;
      let cy = 0;
      for (let i = 0; i < this.count; i++) {
        cx += this.positions[2 * i];
        cy += this.positions[2 * i + 1];
      }
      this.burst(cx / this.count, cy / this.count, burstImpulse);
    }
  }

  burst(cx, cy, impulse = 9.0) {
    for (let i = 0; i < this.count; i++) {
      const ix = 2 * i;
      const dx = this.positions[ix] - cx;
      const dy = this.positions[ix + 1] - cy;
      const len = Math.max(1e-3, Math.hypot(dx, dy));
      const jitter = 0.65 + 0.7 * (((i * 2654435761) & 1023) / 1023);
      this.velocities[ix] += (dx / len) * impulse * jitter;
      this.velocities[ix + 1] += (dy / len) * impulse * jitter;
    }
  }

  step(dt, ptr = { x: 0, y: 0, vx: 0, vy: 0, active: false }) {
    const scale = Math.min(3, Math.max(0.05, dt * 60));
    const damp = Math.pow(this.damp60, scale);
    const r = this.pointerRadius;
    const r2 = r * r;

    for (let i = 0; i < this.count; i++) {
      const ix = 2 * i;
      const iy = ix + 1;
      const px = this.positions[ix];
      const py = this.positions[iy];
      let vx = this.velocities[ix] + (this.homes[ix] - px) * this.springK * scale;
      let vy = this.velocities[iy] + (this.homes[iy] - py) * this.springK * scale;

      if (ptr.active) {
        const dx = px - ptr.x;
        const dy = py - ptr.y;
        const d2 = dx * dx + dy * dy;
        if (d2 < r2) {
          const d = Math.max(1e-3, Math.sqrt(d2));
          const w = (1 - d / r) ** 2;
          vx += w * ((dx / d) * this.repelStrength + ptr.vx * this.flingStrength) * scale;
          vy += w * ((dy / d) * this.repelStrength + ptr.vy * this.flingStrength) * scale;
        }
      }

      vx *= damp;
      vy *= damp;
      this.velocities[ix] = vx;
      this.velocities[iy] = vy;
      this.positions[ix] = px + vx * scale;
      this.positions[iy] = py + vy * scale;
    }
  }

  /** Lightweight Canvas2D fallback renderer (tiny rotated grass clippings/petals). */
  drawCanvas2D(ctx, { color = "#f7fafc", length = 3.6, width = 1.6, alpha = 0.92 } = {}) {
    ctx.save();
    ctx.fillStyle = color;
    ctx.globalAlpha = alpha;
    for (let i = 0; i < this.count; i++) {
      const x = this.positions[2 * i];
      const y = this.positions[2 * i + 1];
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(this.angles[i]);
      ctx.fillRect(-length * 0.5, -width * 0.5, length, width);
      ctx.restore();
    }
    ctx.restore();
  }
}
