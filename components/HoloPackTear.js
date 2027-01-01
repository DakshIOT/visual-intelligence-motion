/**
 * HoloPackTear — Interactive foil booster-pack tear-open, progressive curling strip mesh,
 * rainbow light ribbon sheet, tumbling confetti physics & cursor-angle iridescent holographic
 * foil card glare engine.
 *
 * Combines hybrid image-model 3D toy mascot bases with code-owned physics, light & expressions:
 *   - Progressive left-to-right metallic foil strip tear seam + curling 3D ribbon slice math
 *     (shows colored ribbed outer foil bending upward + metallic silver underside on torn side!)
 *   - Seamless rainbow ribbon sheet oozing from ONLY the torn seam span `[0..tearX]` with crisp
 *     razor-thin translucent white band seams, erupting to the viewport top edge on burst
 *   - Frame-rate-normalized tumbling confetti & 4-point sparkles (gravity + drag + flutter)
 *   - Cursor-angle-driven holographic rainbow thin-film foil sheen + diagonal glass streak
 *   - Alive vector mascot face states (idle blink, cursor look, nervous `> <`, happy `^ ^`,
 *     heart `♥ ♥`, wink, wide sparkle `o`, star eyes `✦ ✦`)
 */

import { clamp } from "./spring.js";

/** Build a deterministic jagged metallic foil tear polyline across `width` px. */
export function buildJaggedTearPoints(width, height = 10, segments = 24, seed = 17) {
  const pts = [];
  for (let i = 0; i <= segments; i++) {
    const t = i / segments;
    const x = t * width;
    const h = Math.sin(i * 12.9898 + seed * 78.233) * 43758.5453;
    const r = h - Math.floor(h);
    const y = (r - 0.5) * height * (i === 0 || i === segments ? 0.3 : 1.0);
    pts.push([x, y]);
  }
  return pts;
}

/**
 * Compute progressive 3D curling foil strip slice geometry for a left-to-right tear (`tearP` 0..1).
 * Slices left of `tearX` curl upward and twist forward showing the metallic silver inner face,
 * while slices right of `tearX` stay flat and sealed onto the booster pouch.
 */
export function buildCurlingTearStripSlices(width, stripHeight, tearP, { slices = 28 } = {}) {
  const p = clamp(tearP, 0, 1);
  const tearX = p * width * 1.04;
  const out = [];
  for (let i = 0; i < slices; i++) {
    const u0 = i / slices;
    const u1 = (i + 1) / slices;
    const x0 = u0 * width;
    const x1 = u1 * width;
    const xm = (x0 + x1) * 0.5;
    const distPast = tearX - xm;
    if (distPast <= 0) {
      out.push({ x0, x1, liftY: 0, shiftX: 0, curlScaleY: 1, showBack: false, torn: 0 });
      continue;
    }
    const torn = clamp(distPast / (width * 0.42), 0, 1);
    const liftY = -Math.pow(torn, 1.15) * (stripHeight * 1.18) - Math.sin(torn * Math.PI) * 14;
    const shiftX = Math.pow(torn, 1.35) * 26;
    const ang = torn * Math.PI * 1.08;
    const cosA = Math.cos(ang);
    out.push({
      x0, x1, liftY, shiftX,
      curlScaleY: cosA,
      showBack: cosA < 0.08,
      torn,
    });
  }
  return out;
}

/**
 * Map live cursor offsets `nx, ny` in [-1..1] onto physically responsive holographic foil parameters
 * (3D tilt angles, diagonal gloss bar position, thin-film rainbow hue angle & glare strength).
 */
export function computeHoloFoilAngle(nx, ny, { maxTiltDeg = 14 } = {}) {
  const cx = clamp(nx, -1, 1);
  const cy = clamp(ny, -1, 1);
  const dist = clamp(Math.hypot(cx, cy), 0, 1.414);
  return {
    rotateY: cx * maxTiltDeg,
    rotateX: -cy * maxTiltDeg,
    glareX: 50 + cx * 48,
    glareY: 50 + cy * 48,
    foilAngleDeg: 115 + cx * 55 + cy * 35,
    glareAlpha: clamp(0.18 + dist * 0.58, 0.14, 0.85),
    hueShiftDeg: Math.round(cx * 120 - cy * 80),
  };
}

/** Compute smooth upward arching offset for one wavy rainbow ribbon band. */
export function computeRibbonWaveY(u, timeS, bandIndex = 0, amplitude = 26) {
  return (
    Math.sin(u * Math.PI * 5.2 + timeS * 3.4 + bandIndex * 0.55) * amplitude * (0.45 + 0.55 * u) +
    Math.cos(u * Math.PI * 2.4 - timeS * 2.1 + bandIndex * 0.28) * amplitude * 0.32
  );
}

/**
 * Compute one smooth continuous wave-ribbon polygon point pair at normalized height `u` in [0..1]
 * spanning from the torn pack seam `[0..tearSpan]` outward toward the top viewport edge.
 */
export function computeRibbonBandEdge(u, bandNorm, originX, originY, seamHalfW, fanSpread, riseH, timeS, phaseSeed = 0) {
  const flare = Math.pow(u, 0.84);
  const xBase = originX + bandNorm * (seamHalfW + fanSpread * flare);
  const wave =
    Math.sin(u * Math.PI * 4.4 - timeS * 4.2 + bandNorm * 4.6 + phaseSeed) * (10 + 18 * u) +
    Math.cos(u * Math.PI * 2.2 - timeS * 2.5 + bandNorm * 2.1) * (5 + 6 * u);
  const y = originY - u * riseH;
  return [xBase + wave, y];
}

/** Lightweight Canvas2D/DOM confetti + sparkle physics pool (gravity + drag + flutter). */
export class ConfettiBurst {
  constructor(palette = ["#ff5c8a", "#ffd93d", "#6bcb77", "#4d96ff", "#9b5de5", "#00bbf9", "#ff8c42", "#ffffff"]) {
    this.palette = palette;
    this.particles = [];
  }

  spawn(originX, originY, count = 155, spreadRad = 1.75) {
    for (let i = 0; i < count; i++) {
      const ang = -Math.PI * 0.5 + (Math.random() - 0.5) * spreadRad;
      const spd = 280 + Math.random() * 720;
      const kind = i % 5 === 0 ? "sparkle" : i % 3 === 0 ? "dot" : "ribbon";
      this.particles.push({
        x: originX + (Math.random() - 0.5) * 160,
        y: originY + (Math.random() - 0.5) * 24,
        vx: Math.cos(ang) * spd,
        vy: Math.sin(ang) * spd - 120,
        w: kind === "dot" ? 5.5 + Math.random() * 5.5 : 8 + Math.random() * 11,
        h: kind === "ribbon" ? 4 + Math.random() * 5 : 8,
        rot: Math.random() * Math.PI * 2,
        vrot: (Math.random() - 0.5) * 15,
        phase: Math.random() * Math.PI * 2,
        life: 1.0,
        decay: 0.23 + Math.random() * 0.20,
        color: this.palette[i % this.palette.length],
        kind,
      });
    }
  }

  step(dt) {
    const g = 700;
    const drag = Math.pow(0.955, dt * 60);
    for (let i = this.particles.length - 1; i >= 0; i--) {
      const p = this.particles[i];
      p.phase += dt * 8.0;
      p.vy += g * dt;
      p.vx = p.vx * drag + Math.sin(p.phase) * 32 * dt;
      p.vy *= Math.pow(0.985, dt * 60);
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.rot += p.vrot * dt;
      p.life -= p.decay * dt;
      if (p.life <= 0) this.particles.splice(i, 1);
    }
  }

  draw(ctx) {
    for (const p of this.particles) {
      ctx.save();
      ctx.globalAlpha = clamp(p.life * 1.4, 0, 1);
      ctx.translate(p.x, p.y);
      ctx.rotate(p.rot);
      ctx.fillStyle = p.color;
      if (p.kind === "dot") {
        ctx.beginPath(); ctx.arc(0, 0, p.w * 0.5, 0, Math.PI * 2); ctx.fill();
      } else if (p.kind === "sparkle") {
        const s = p.w * 0.78;
        ctx.beginPath();
        ctx.moveTo(0, -s); ctx.quadraticCurveTo(0, 0, s, 0);
        ctx.quadraticCurveTo(0, 0, 0, s); ctx.quadraticCurveTo(0, 0, -s, 0);
        ctx.quadraticCurveTo(0, 0, 0, -s);
        ctx.fill();
      } else {
        ctx.scale(1, Math.cos(p.phase * 1.2) * 0.82 + 0.18);
        ctx.fillRect(-p.w * 0.5, -p.h * 0.5, p.w, p.h);
      }
      ctx.restore();
    }
  }
}
