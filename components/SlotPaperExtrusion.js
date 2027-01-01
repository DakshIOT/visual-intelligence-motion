/**
 * SlotPaperExtrusion — Physical thermal-receipt paper extrusion, serrated tear perforation,
 * dithered halftone rasterization, and grab-offset pendulum tear-off physics.
 *
 * Solves `NEW_ENGINE_GAP` for receipt printers, ticket dispensers, boarding-pass reveals,
 * and tactile paper pull-off interactions.
 */

/**
 * Compute authentic thermal-printer Floyd-Steinberg 1-bit dither onto an RGBA ImageData buffer.
 * Preserves crisp editorial contrast without muddy midtones.
 */
export function applyFloydSteinbergDither(imageData, { contrast = 1.18, ink = [26, 26, 25], paper = [245, 243, 238] } = {}) {
  const { width, height, data } = imageData;
  const lum = new Float32Array(width * height);
  for (let i = 0; i < width * height; i++) {
    const r = data[i * 4];
    const g = data[i * 4 + 1];
    const b = data[i * 4 + 2];
    const raw = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
    lum[i] = Math.max(0, Math.min(1, (raw - 0.5) * contrast + 0.5));
  }

  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const idx = y * width + x;
      const oldV = lum[idx];
      const newV = oldV >= 0.52 ? 1 : 0;
      const err = oldV - newV;
      lum[idx] = newV;
      if (x + 1 < width) lum[idx + 1] += err * (7 / 16);
      if (y + 1 < height) {
        if (x > 0) lum[idx + width - 1] += err * (3 / 16);
        lum[idx + width] += err * (5 / 16);
        if (x + 1 < width) lum[idx + width + 1] += err * (1 / 16);
      }
      const c = newV ? paper : ink;
      data[idx * 4] = c[0];
      data[idx * 4 + 1] = c[1];
      data[idx * 4 + 2] = c[2];
      data[idx * 4 + 3] = 255;
    }
  }
  return imageData;
}

/**
 * Compute SVG polygon / clip-path string for a crisp serrated saw-tooth bottom tear edge.
 */
export function buildSerratedEdgePoints(width, height, { toothWidth = 7, toothDepth = 5, insetTop = 0 } = {}) {
  const count = Math.max(4, Math.floor(width / toothWidth));
  const step = width / count;
  const pts = [`0% ${insetTop}%`, `100% ${insetTop}%`, `100% ${((height - toothDepth) / height * 100).toFixed(2)}%`];
  for (let i = count; i >= 0; i--) {
    const xPct = (i * step / width * 100).toFixed(2);
    const yPx = i % 2 === 0 ? height : height - toothDepth;
    pts.push(`${xPct}% ${(yPx / height * 100).toFixed(2)}%`);
  }
  return pts.join(", ");
}

/**
 * Compute paper extrusion progress with subtle stepped thermal-motor feed micro-cadence
 * (mimics authentic line-printer head feed without looking choppy).
 */
export function sampleExtrusionFeed(progress, { steps = 36, microJitter = 0.008 } = {}) {
  const p = Math.max(0, Math.min(1, progress));
  const stepped = Math.floor(p * steps) / steps;
  const smooth = p;
  return Math.max(0, Math.min(1, smooth * (1 - microJitter) + stepped * microJitter));
}

/**
 * Compute grab-offset pendulum rotation angle & dynamic lift shadow when tearing/dragging a receipt.
 * Pulling near the right edge rotates the paper clockwise; left edge rotates counter-clockwise.
 */
export function computeTearPendulumPose({ pullX = 0, pullY = 0, vx = 0, grabOffsetX = 0, torn = false } = {}) {
  const lever = Math.max(-1, Math.min(1, grabOffsetX));
  const dragAngle = (pullX * 0.095) + (vx * 0.35) + (lever * Math.min(1, Math.hypot(pullX, pullY) / 90) * 10);
  const clampedAngle = torn ? Math.max(-42, Math.min(42, dragAngle)) : Math.max(-24, Math.min(24, dragAngle));
  const lift = Math.min(1, Math.hypot(pullX, pullY) / 140);
  return {
    angleDeg: clampedAngle,
    shadowOffsetY: 10 + lift * 22,
    shadowBlur: 18 + lift * 28,
    shadowAlpha: torn ? 0.30 : 0.16 + lift * 0.14,
  };
}

/**
 * Deterministic 4x4 Bayer matrix threshold in [0..1) for dithered progress buttons.
 */
const BAYER_4X4 = [
  [0, 8, 2, 10],
  [12, 4, 14, 6],
  [3, 11, 1, 9],
  [15, 7, 13, 5],
];
export function bayerThreshold4x4(x, y) {
  return (BAYER_4X4[y & 3][x & 3] + 0.5) / 16;
}
