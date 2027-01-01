/**
 * IsometricAnatomy — Interactive isometric SVG + shader-layer explainer geometry helper.
 *
 * Designed for crisp technical diagrams, machine cutaways, and educational UI figures
 * (grouped cleanly into `base -> structure -> mechanism -> controls -> lit_subject`).
 * Ensures every part sits flush on another part with exact 30-degree true isometric projection.
 */

const COS30 = Math.sqrt(3) / 2; // 0.8660254
const SIN30 = 0.5;

/** Project 3D world `(x, y, z)` (Z up) onto 2D isometric SVG coords `(sx, sy)`. */
export function projectIso3D(x, y, z = 0, { originX = 0, originY = 0, scale = 1 } = {}) {
  return [
    originX + (x - y) * COS30 * scale,
    originY + ((x + y) * SIN30 - z) * scale,
  ];
}

/** Painter's algorithm depth key for crisp overlap sorting (`larger = closer to viewer`). */
export function isoDepthKey(x, y, z = 0, layerBias = 0) {
  return x + y + z * 0.65 + layerBias;
}

/** Build SVG polygon `points` string for an axis-aligned isometric box's 3 visible faces. */
export function buildIsoBoxFaces(x, y, z, dx, dy, dz, opts = {}) {
  const p = (ix, iy, iz) => projectIso3D(ix, iy, iz, opts).map((v) => v.toFixed(2)).join(",");
  return {
    top: `${p(x, y, z + dz)} ${p(x + dx, y, z + dz)} ${p(x + dx, y + dy, z + dz)} ${p(x, y + dy, z + dz)}`,
    left: `${p(x, y + dy, z)} ${p(x + dx, y + dy, z)} ${p(x + dx, y + dy, z + dz)} ${p(x, y + dy, z + dz)}`,
    right: `${p(x + dx, y, z)} ${p(x + dx, y + dy, z)} ${p(x + dx, y + dy, z + dz)} ${p(x + dx, y, z + dz)}`,
    depth: isoDepthKey(x + dx * 0.5, y + dy * 0.5, z + dz * 0.5),
  };
}

/** Return grounded `z` so a child part sits strictly flush on top of its parent part (zero floating!). */
export function seatOnParent(parentPart, clearance = 0) {
  return (parentPart?.z ?? 0) + (parentPart?.dz ?? 0) + clearance;
}
