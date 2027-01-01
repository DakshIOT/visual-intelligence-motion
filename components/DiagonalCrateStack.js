/**
 * DiagonalCrateStack — Reusable math for diagonal 3D record/cassette crate carousels
 * with Gaussian pop-forward selection lift, infinite modular wrap, and synced deck reel spin.
 *
 * Extracted from a 720x900 60fps dark vintage cassette player benchmark (`SAMPLES 01`).
 * Works seamlessly with Three.js meshes, React Three Fiber, or CSS/Canvas2D stacks.
 */

import { clamp } from "./spring.js";

/** Wrap signed item offset `(index - phase)` cleanly into `[-count/2, +count/2)`. */
export function wrapSignedOffset(index, phase, count) {
  const n = Math.max(1, count);
  let d = (index - phase) % n;
  if (d > n * 0.5) d -= n;
  if (d < -n * 0.5) d += n;
  return d;
}

/**
 * Compute 3D position, pop-out lift, and tilt for one cassette/record in a diagonal crate stack.
 *
 * Measured motion signature (`motion_heat_3frame.png`):
 *   - Tapes glide diagonally from bottom-left (front) to top-right (back).
 *   - Whichever tape enters `|d| < 1` pops UP (+Y) and slightly FORWARD (+Z/-X) on a smooth
 *     Gaussian bell curve (`exp(-d^2 * liftSharpness)`), clearing neighboring cassette ridges.
 */
export function computeCrateItemPose(
  index,
  phase,
  count,
  {
    stepX = 0.62,
    stepY = 0.34,
    stepZ = -0.58,
    liftY = 0.58,
    liftX = -0.14,
    liftZ = 0.42,
    liftSharpness = 2.6,
    baseRotY = -0.46,
    baseRotX = 0.09,
    baseRotZ = -0.02,
    popRotYOffset = 0.14,
    hoverAmt = 0,
  } = {}
) {
  const d = wrapSignedOffset(index, phase, count);
  const bell = Math.exp(-d * d * liftSharpness);
  const h = clamp(hoverAmt, 0, 1);
  const pop = clamp(bell + h * 0.32, 0, 1.35);

  return {
    offset: d,
    focusWeight: clamp(bell, 0, 1),
    x: d * stepX + pop * liftX,
    y: d * stepY + pop * liftY,
    z: d * stepZ + pop * liftZ,
    rotX: baseRotX - pop * 0.05,
    rotY: baseRotY + pop * popRotYOffset,
    rotZ: baseRotZ,
    scale: 1 + bell * 0.055 + h * 0.03,
    edgeFade: clamp(1 - Math.max(0, Math.abs(d) - (count * 0.34)) / 1.4, 0, 1),
  };
}

/** Find the integer index closest to continuous `phase`, wrapped into `[0, count - 1]`. */
export function nearestCrateIndex(phase, count) {
  const n = Math.max(1, count);
  return ((Math.round(phase) % n) + n) % n;
}

/** Advance dual cassette reel hub angles safely while playing (`speedRadPerS` typically `2.6`). */
export function stepReelAngles(state, dt, isPlaying, speedRadPerS = 2.6) {
  const target = isPlaying ? speedRadPerS : 0;
  const blend = 1 - Math.exp(-Math.max(0, dt) * 10);
  const vel = state.vel + (target - state.vel) * blend;
  return {
    leftAngle: state.leftAngle + vel * dt,
    rightAngle: state.rightAngle + vel * 1.18 * dt,
    vel,
  };
}
