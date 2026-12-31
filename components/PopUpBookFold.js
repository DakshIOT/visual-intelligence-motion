/**
 * PopUpBookFold — Rigid-origami multi-leaf accordion pop-up book carousel engine.
 *
 * Extracted from the Inspora Motion benchmark `Interactive folding rooms.` (Dakshie, 60fps).
 * Uses the exact zero-stretch closed-form floor fold equation for two hinged walls of width S
 * separated by dihedral angle Delta in (0, pi/2]:
 *
 *   r(Delta) = S / cos(Delta / 2)
 *   y(Delta) = sqrt(max(0, 2 * S^2 - r(Delta)^2))
 *
 * Every edge (O-P_L, O-P_R, P_L-F, P_R-F, and diagonal crease O-F) stays exact constant length!
 * At Delta = 90 deg the floor lies perfectly flat (y = 0); as Delta closes toward 0 deg the two
 * floor triangles fold upward into a crisp mountain tent tucked neatly between the walls.
 */

import { clamp } from "./spring.js";

/**
 * Compute exact rigid-origami vertices for one pop-up room between leaf angles thetaA and thetaB.
 * Angles are in radians measured from +Z toward +X (leftmost < rightmost).
 */
export function computeOrigamiRoomVertices({ thetaA, thetaB, width = 1.0, height = 1.08, floorDepth = 0.72 }) {
  // Clamp dihedral gap Delta into (0.015, pi/2] so floor stays rigid & non-degenerate
  const delta = clamp(thetaB - thetaA, 0.015, Math.PI * 0.5);
  const bisector = 0.5 * (thetaA + thetaB);
  const half = 0.5 * delta;

  const sinA = Math.sin(thetaA);
  const cosA = Math.cos(thetaA);
  const sinB = Math.sin(thetaB);
  const cosB = Math.cos(thetaB);
  const sinM = Math.sin(bisector);
  const cosM = Math.cos(bisector);

  const S = floorDepth;
  const r = S / Math.max(Math.cos(half), 0.70710678);
  const yFold = Math.sqrt(Math.max(0, 2 * S * S - r * r));

  // Spine bottom (O) and top (T)
  const O = [0, 0, 0];
  const T = [0, height, 0];

  // Outer bottom & top corners of left wall (leaf A) and right wall (leaf B)
  const PL = [width * sinA, 0, width * cosA];
  const TL = [width * sinA, height, width * cosA];
  const PR = [width * sinB, 0, width * cosB];
  const TR = [width * sinB, height, width * cosB];

  // Floor hinge attachment points along left & right walls at distance S from spine
  const FL = [S * sinA, 0, S * cosA];
  const FR = [S * sinB, 0, S * cosB];

  // Front origami tent peak vertex F (rises strictly upward as room folds shut)
  const F = [r * sinM, yFold, r * cosM];

  // Fold ratio [0 = flat open 90deg, 1 = fully tucked shut]
  const foldT = clamp(1 - delta / (Math.PI * 0.5), 0, 1);

  return {
    delta,
    bisector,
    foldT,
    O, T, PL, TL, PR, TR, FL, FR, F,
  };
}

/**
 * Compute smooth half-circle accordion page angles (inspired by Dksie09/unfold `lib/fold.ts`).
 * The focused room `f` in [0, roomCount-1] always receives an exact 90-degree corner; the rest
 * of the 180-degree half circle is shared with exponential distance decay exp(-0.9 * d) so
 * nearby rooms breathe while distant rooms fold flat into tight stacks.
 */
export function pageAnglesHalfFan(focus, open = 1, roomCount = 4, { decay = 0.9 } = {}) {
  const RIGHT_ANGLE = Math.PI * 0.5;
  const smoothstep = (x) => {
    const t = clamp(x, 0, 1);
    return t * t * (3 - 2 * t);
  };
  const b = [];
  const g = [];
  let sb = 0;
  let sg = 0;
  for (let i = 0; i < roomCount; i++) {
    const d = Math.abs(i - focus);
    const bb = smoothstep(1 - d);
    b.push(bb);
    sb += bb;
    const gg = (1 - bb) * Math.exp(-decay * d) + 1e-4;
    g.push(gg);
    sg += gg;
  }
  const rest = Math.PI - RIGHT_ANGLE * sb;
  const phi = [0];
  for (let i = 0; i < roomCount; i++) {
    phi.push(phi[i] + (RIGHT_ANGLE * b[i] + (rest * g[i]) / sg) * clamp(open, 0, 1));
  }
  return phi;
}

/**
 * Compute the camera yaw angle that looks dead straight into the currently focused room.
 */
export function focusCameraAngle(phi, focus, roomCount = 4) {
  const i0 = clamp(Math.floor(focus), 0, Math.max(0, roomCount - 2));
  const fr = clamp(focus - i0, 0, 1);
  const ca = 0.5 * (phi[i0] + phi[i0 + 1]);
  const cb = 0.5 * (phi[i0 + 1] + phi[i0 + 2]);
  return ca + (cb - ca) * fr;
}

/**
 * Exact orthographic isometric card projection (from Dksie09/unfold `lib/iso.ts`).
 * Projects room coordinates [xa, xb, z] onto a flat upright pop-up card facing straight out
 * from the corner so that under an OrthographicCamera pitched at `pitchDeg` (default 32 deg),
 * flat die-cut cards read as mathematically solid, flush-grounded 3D furniture (ZERO floating!).
 */
export function projectIsoCardPoint([xa, xb, z], { Sf = 0, Xc = 0, size = 1 } = {}, pitchDeg = 32) {
  const SQ = Math.SQRT1_2;
  const K = SQ * Math.tan((pitchDeg * Math.PI) / 180);
  const X = SQ * (xa - xb);
  const S = xa + xb;
  const Y = z + K * (Sf - S);
  return [0.5 + (X - Xc) / size, 0.996 - Y / size];
}

/**
 * Tight settlement gate + layer-by-layer pop-up stagger (prevents mid-fold wall/floor clipping).
 * Cards stay hidden until the room settles past ~96.5% open, then pop in front-to-back.
 */
export function computeLayeredPopUpRise(roomOpenRatio, bookOpenRatio = 1, layerIndex = 0, { stagger = 0.3 } = {}) {
  const smoothstep = (x) => {
    const t = clamp(x, 0, 1);
    return t * t * (3 - 2 * t);
  };
  const rise = smoothstep((roomOpenRatio - 0.965) / 0.035) * smoothstep((bookOpenRatio - 0.96) / 0.04);
  const vis = smoothstep((rise - layerIndex * stagger) / (1 - layerIndex * stagger + 1e-3));
  return { vis, visible: vis > 0.01, scaleY: 0.9 + 0.1 * vis, opacity: vis };
}

/**
 * Procedural paper shader (from Dksie09/unfold `lib/paperMaterial.ts` lessons):
 *   - Procedural paper grain & fiber noise
 *   - `uReveal` ink-line -> watercolor wash transition (focused room colors in; side rooms stay sketches!)
 *   - Normal-driven pen hatching on shaded faces (fades out as room reveals)
 *   - `uBlankBack` plain cardstock back for pop-up cutouts
 */
export const PAPER_VERTEX_SHADER = /* glsl */ `
varying vec2 vUv;
varying vec3 vNormal;
void main() {
  vUv = uv;
  vNormal = normalize(mat3(modelMatrix) * normal);
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`;

export const PAPER_FRAGMENT_SHADER = /* glsl */ `
uniform sampler2D uTex;
uniform float uReveal;
uniform float uInkAmt;
uniform float uSeed;
uniform float uBlankBack;
uniform float uFlat;
uniform float uOpacity;
uniform vec3 uInk;
uniform vec3 uPaper;
uniform vec3 uLight;
varying vec2 vUv;
varying vec3 vNormal;

float vimHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vimNoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(vimHash(i), vimHash(i + vec2(1.0, 0.0)), u.x),
    mix(vimHash(i + vec2(0.0, 1.0)), vimHash(i + vec2(1.0, 1.0)), u.x),
    u.y
  );
}

void main() {
  vec4 t = texture2D(uTex, vUv);
  if (t.a < 0.25) discard;
  float ink = clamp((t.a - 0.5) * 2.0, 0.0, 1.0);
  vec3 wash = t.rgb;
  if (!gl_FrontFacing && uBlankBack > 0.5) { ink = 0.0; wash = vec3(1.0); }

  float grain = vimNoise(vUv * 420.0 + uSeed) * 0.6 + vimNoise(vUv * 90.0 - uSeed) * 0.4;
  vec3 col = uPaper * (0.955 + 0.05 * grain);
  col *= mix(vec3(1.0), wash, uReveal);

  float l = abs(dot(normalize(vNormal), uLight));
  col *= mix(mix(0.8 + 0.2 * l, 0.92 + 0.08 * l, uReveal), 1.0, uFlat);

  float dark = clamp((0.78 - l) / 0.45, 0.0, 1.0) * (1.0 - 0.85 * uReveal) * (1.0 - uFlat);
  float s = (vUv.x + vUv.y * 0.55) * 46.0 + sin(vUv.y * 21.0 + uSeed) * 0.18 + vimNoise(vUv * 30.0) * 0.25;
  float d = abs(fract(s) - 0.5);
  float h = smoothstep(0.075, 0.025, d) * dark * 0.34;
  col = mix(col, uInk, h);

  col = mix(col, uInk, ink * uInkAmt);
  gl_FragColor = vec4(col, uOpacity);
}
`;

/**
 * Compute smooth accordion leaf angles for `roomCount` rooms (roomCount + 1 shared leaves)
 * from continuous progress `p` in [1, roomCount], where integer `p = i + 1` opens room `i`
 * to an exact 90-degree corner and stacks all other rooms neatly into angled side fans.
 *
 * For `p` in [0, 1), smoothly transitions the closed front cover (`p = 0`) open into room 0 (`p = 1`).
 */
export function computeAccordionLeafAngles(p, roomCount = 4, { fanStepRad = 0.165 } = {}) {
  const leafCount = roomCount + 1;
  const openHalf = Math.PI * 0.25; // 45 deg each side -> 90 deg corner
  const angles = new Array(leafCount);

  if (p < 1) {
    // Cover-to-Room-0 opening transition: t in [0..1]
    const t = clamp(p, 0, 1);
    const e = 1 - Math.pow(1 - t, 3);
    // Closed cover lies flat facing +Z (L_0 at -90 deg left, L_1 at +90 deg right -> wait, folded flat book!)
    angles[0] = -Math.PI * 0.5 + e * (Math.PI * 0.25); // -90 -> -45
    angles[1] = Math.PI * 0.5 - e * (Math.PI * 0.25);  // +90 -> +45
    for (let k = 2; k < leafCount; k++) {
      angles[k] = angles[1] + (k - 1) * fanStepRad * e + (1 - e) * 0.015 * (k - 1);
    }
    return { angles, coverOpenT: t, activeRoom: 0 };
  }

  const rPos = clamp(p - 1, 0, roomCount - 1); // [0 .. roomCount - 1]
  for (let k = 0; k < leafCount; k++) {
    // Signed offset of leaf k relative to active room center (rPos + 0.5)
    const offset = k - (rPos + 0.5);
    if (offset >= -0.5 && offset <= 0.5) {
      // Shared turning leaves inside the active room sweep smoothly across [-45deg, +45deg]
      angles[k] = (offset / 0.5) * openHalf;
    } else if (offset < -0.5) {
      // Folded tightly into LEFT fan behind active room
      const depth = -0.5 - offset; // 0 .. roomCount
      // First stacked leaf snaps close to -90deg; deeper leaves fan slightly further back
      const t = clamp(depth, 0, 1);
      const base = -openHalf - t * (Math.PI * 0.25 + 0.02);
      const extra = Math.max(0, depth - 1) * fanStepRad;
      angles[k] = base - extra;
    } else {
      // Folded tightly into RIGHT fan behind active room
      const depth = offset - 0.5;
      const t = clamp(depth, 0, 1);
      const base = openHalf + t * (Math.PI * 0.25 + 0.02);
      const extra = Math.max(0, depth - 1) * fanStepRad;
      angles[k] = base + extra;
    }
  }

  // Enforce monotonic non-crossing fan spacing so zero z-fighting happens
  const minGap = 0.025;
  for (let k = 1; k < leafCount; k++) {
    if (angles[k] < angles[k - 1] + minGap) {
      angles[k] = angles[k - 1] + minGap;
    }
  }

  return { angles, coverOpenT: 1, activeRoom: Math.round(rPos) };
}

/**
 * Analytic paper-lighting helper (angle-driven Lambert + inner-corner spine AO + subtle sheen).
 * Uses real 3D normal N, never time-driven opacity.
 */
export function computePaperShade(normal, lightDir = [0.35, 0.72, 0.60], foldAO = 0) {
  const nx = normal[0], ny = normal[1], nz = normal[2];
  const nLen = Math.hypot(nx, ny, nz) || 1;
  const lLen = Math.hypot(lightDir[0], lightDir[1], lightDir[2]) || 1;
  const ndl = Math.max(0, (nx * lightDir[0] + ny * lightDir[1] + nz * lightDir[2]) / (nLen * lLen));
  const lambert = 0.76 + 0.24 * ndl;
  const ao = 1 - clamp(foldAO, 0, 1) * 0.26;
  return clamp(lambert * ao, 0.52, 1.05);
}

/**
 * Compute pop-up interior standee lift/fold state from room `foldT` (0 = open, 1 = closed flat).
 * Tight fold-down curve (`span = 0.24`) keeps die-cut 3D furniture cleanly tucked inside
 * the room BEFORE the origami V-tent floor rises through center (zero clipping!).
 */
export function computePopUpStandeeState(foldT, { delay = 0.0, span = 0.24 } = {}) {
  const openT = clamp(1 - (foldT - delay) / Math.max(span, 1e-4), 0, 1);
  // Smooth ease-out rise so furniture snaps up crisply like real springy cardstock
  const eased = 1 - Math.pow(1 - openT, 2.2);
  return {
    openT: eased,
    tiltX: -(1 - eased) * (Math.PI * 0.46), // folds down flat cleanly before floor peaks
    scaleY: Math.max(0.01, eased),
    opacity: clamp((openT - 0.14) / 0.34, 0, 1),
    visible: openT > 0.14,
  };
}
