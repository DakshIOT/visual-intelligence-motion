/**
 * CylinderPortalCarousel — Concave/convex 3D ring carousel with hyperbolic edge-flare & chromatic lens post-pass.
 *
 * Extracted from a 2700x2160 60fps 5-card continuous 3D carousel benchmark (`3.6s`/card, `18.0s`/loop).
 * Features:
 *   - True double-sided cylindrical curved cards on a 360-degree ring (back arc visible & mirrored!)
 *   - Smooth SDF rounded-corner fragment shader with subtle edge sheen
 *   - Full-screen hyperbolic lens post-processing shader:
 *       * Vertical edge flare (`y *= 1 + flare * e^3`) matching bell-curve motion heat
 *       * Radial chromatic RGB dispersion + directional streak blur on outer left/right wings
 *       * Center hero card stays 100% razor sharp!
 */

import { clamp } from "./spring.js";

export const CARD_VERTEX_SHADER = /* glsl */ `
uniform float uCurveRadius;
uniform float uCardWidth;
varying vec2 vUv;
varying vec3 vNormalView;

void main() {
  vUv = uv;
  vec3 pos = position;
  // Bend each card smoothly along the cylinder arc of radius uCurveRadius
  float theta = pos.x / max(uCurveRadius, 0.2);
  pos.x = sin(theta) * uCurveRadius;
  pos.z += (cos(theta) - 1.0) * uCurveRadius;

  vec3 nLocal = normalize(vec3(sin(theta), 0.0, cos(theta)));
  vNormalView = normalize(normalMatrix * nLocal);
  gl_Position = projectionMatrix * modelViewMatrix * vec4(pos, 1.0);
}
`;

export const CARD_FRAGMENT_SHADER = /* glsl */ `
precision highp float;
uniform sampler2D uMap;
uniform float uAspect;       // height / width
uniform float uCornerRadius; // normalized to width (e.g. 0.055)
uniform float uBackDim;      // slight atmospheric fade for back-arc mirrored cards
varying vec2 vUv;
varying vec3 vNormalView;

float sdRoundBox(vec2 p, vec2 b, float r) {
  vec2 q = abs(p) - b + vec2(r);
  return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

void main() {
  // Exact SDF rounded-rectangle alpha mask (anti-aliased at any zoom)
  vec2 p = vec2(vUv.x - 0.5, (vUv.y - 0.5) * uAspect);
  vec2 b = vec2(0.5, 0.5 * uAspect);
  float d = sdRoundBox(p, b, uCornerRadius);
  float aa = max(fwidth(d), 0.002);
  float alpha = 1.0 - smoothstep(-aa, aa, d);
  if (alpha < 0.01) discard;

  vec4 tex = texture2D(uMap, vUv);
  // Subtle translucent glass feel on back-facing cards circling the far arc
  float frontMix = gl_FrontFacing ? 1.0 : uBackDim;
  float edgeGlow = smoothstep(-0.015, 0.0, d) * 0.08;
  vec3 col = tex.rgb + vec3(edgeGlow);
  // Blend slightly brighter toward studio off-white on far back faces
  vec3 bg = vec3(0.949, 0.953, 0.965);
  col = mix(bg, col, frontMix);

  gl_FragColor = vec4(col, alpha * (gl_FrontFacing ? 1.0 : 0.92));
}
`;

export const HYPERBOLIC_LENS_VERTEX = /* glsl */ `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = vec4(position.xy, 0.0, 1.0);
}
`;

export const HYPERBOLIC_LENS_FRAGMENT = /* glsl */ `
precision highp float;
uniform sampler2D uSceneTex;
uniform float uLensStrength;  // 0.0 = flat, 1.0 = exact hyperbolic funnel + silky chromatic streak
uniform float uScreenAspect;  // viewport width / height (keeps lens locked to 3D ring on ANY desktop/ultrawide!)
uniform vec3 uBgColor;
varying vec2 vUv;

// Interleaved gradient noise eliminates ALL discrete tap banding inside smooth blur streaks!
float ign(vec2 p) {
  return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715))));
}

void main() {
  vec2 centered = vUv - 0.5;
  // Aspect-independent height-normalized X coordinate (locks lens zone directly to the 3D carousel geometry!)
  // Center hero card stays in [0 .. ~0.62]; flanking cards span [~0.84 .. ~1.52] on EVERY desktop monitor!
  float xUnit = abs(centered.x) * 2.0 * max(uScreenAspect, 0.5);
  float edgeSpan = max(uScreenAspect, 1.25);

  float edge = smoothstep(0.84, 1.56, xUnit);
  // Smooth C1/C2 bell ramp eliminates the hard shoulder inflection kink!
  float edgePow = edge * edge * (2.2 - 1.2 * edge);

  // Strong vertical hyperbolic bell flare + gentle horizontal pull outward
  float yScale = 1.0 / (1.0 + uLensStrength * 1.45 * edgePow);
  float xWarp = centered.x * (1.0 - uLensStrength * 0.14 * edgePow);
  vec2 baseUv = vec2(0.5 + xWarp, 0.5 + centered.y * yScale);

  // Silky 24-tap jittered horizontal streak blur + RGB chromatic dispersion (normalized by aspect!)
  float blurSpan = (uLensStrength * 0.072 * edgePow) / max(edgeSpan * 0.72, 1.0);
  float chroma = (uLensStrength * 0.044 * edgePow) / max(edgeSpan * 0.72, 1.0);
  float dir = centered.x >= 0.0 ? 1.0 : -1.0;

  if (blurSpan < 0.0004) {
    gl_FragColor = texture2D(uSceneTex, vUv);
    return;
  }

  float jitter = (ign(gl_FragCoord.xy) - 0.5) / 24.0;
  vec3 acc = vec3(0.0);
  float wSum = 0.0;
  const int TAPS = 24;
  for (int i = 0; i < TAPS; i++) {
    float f = ((float(i) + 0.5) / float(TAPS) - 0.5) + jitter;
    float w = exp(-4.8 * f * f);
    vec2 offs = vec2(f * blurSpan * 2.8, f * blurSpan * 0.22 * dir * sign(centered.y));
    vec2 uvR = clamp(baseUv + offs + vec2(dir * chroma, 0.0), 0.001, 0.999);
    vec2 uvG = clamp(baseUv + offs, 0.001, 0.999);
    vec2 uvB = clamp(baseUv + offs - vec2(dir * chroma, 0.0), 0.001, 0.999);
    acc.r += texture2D(uSceneTex, uvR).r * w;
    acc.g += texture2D(uSceneTex, uvG).g * w;
    acc.b += texture2D(uSceneTex, uvB).b * w;
    wSum += w;
  }
  vec3 col = acc / max(wSum, 1e-4);

  // Luminous soft bloom mist fading smoothly into crisp studio white beyond outer wing
  float mist = smoothstep(1.30, 1.62, xUnit) * 0.56 * uLensStrength;
  col = mix(col, uBgColor, mist);

  gl_FragColor = vec4(col, 1.0);
}
`;

/**
 * Compute world-space cylindrical ring pose for card `index` of `count` at continuous `phase` (in cards).
 * Matches measured reference direction (+X left -> right):
 *   When card 2 (Northwalk) is center, card 3 (Compass) approaches on LEFT and card 1 (Rerank) exits on RIGHT!
 */
export function computeRingCardPose(index, count, phase, { radius = 2.48 } = {}) {
  const n = Math.max(1, count);
  const angle = ((phase - index) / n) * Math.PI * 2;
  const x = Math.sin(angle) * radius;
  const z = Math.cos(angle) * radius;
  const facing = clamp(Math.cos(angle), -1, 1);
  return {
    angle,
    x,
    y: 0,
    z,
    rotY: angle,
    facing,
    isFront: facing >= 0,
  };
}
