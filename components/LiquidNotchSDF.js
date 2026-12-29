/**
 * LiquidNotchSDF — Infinite-resolution SDF smooth-union notch / popover lobe shader.
 *
 * Solves `notch` and `desync` bugs across 320 / 360 / 430 / 570 / 600 widths by computing
 * both the popover panel and its connecting anchor lobe inside ONE fragment shader using
 * polynomial smooth-min (`smin`), with analytical AA and soft optical shadow penumbra.
 */

export const NOTCH_VERTEX_SHADER = /* glsl */ `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = vec4(position.xy, 0.0, 1.0);
}
`;

export const NOTCH_FRAGMENT_SHADER = /* glsl */ `
precision highp float;

uniform vec2 uResolution;   // canvas px
uniform vec4 uPanel;        // cx, cy, halfW, halfH in px
uniform float uPanelRadius;
uniform vec4 uLobe;         // cx, cy, halfW, halfH in px
uniform float uLobeRadius;
uniform float uBlend;       // smooth-union radius k in px (e.g. 14.0..26.0)
uniform vec3 uFillColor;
uniform vec3 uBgColor;
uniform vec3 uShadowColor;
uniform float uShadowBlur;
uniform float uShadowAlpha;

varying vec2 vUv;

float sdRoundBox(vec2 p, vec2 b, float r) {
  vec2 q = abs(p) - b + vec2(r);
  return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

float sminPoly(float a, float b, float k) {
  float h = clamp(0.5 + 0.5 * (b - a) / max(k, 1e-4), 0.0, 1.0);
  return mix(b, a, h) - k * h * (1.0 - h);
}

float sceneSDF(vec2 p) {
  float dPanel = sdRoundBox(p - uPanel.xy, uPanel.zw, uPanelRadius);
  float dLobe = sdRoundBox(p - uLobe.xy, uLobe.zw, uLobeRadius);
  return sminPoly(dPanel, dLobe, uBlend);
}

void main() {
  vec2 p = vUv * uResolution;
  float d = sceneSDF(p);

  // Soft shadow shifted slightly downward
  float dShadow = sceneSDF(p - vec2(0.0, -8.0));
  float shadow = exp(-max(dShadow, 0.0) / max(uShadowBlur, 1.0)) * uShadowAlpha;
  vec3 col = mix(uBgColor, uShadowColor, shadow);

  // Crisp analytical anti-aliased edge
  float aa = 1.0;
  float alpha = 1.0 - smoothstep(-aa, aa, d);
  col = mix(col, uFillColor, alpha);

  gl_FragColor = vec4(col, 1.0);
}
`;

export function createLiquidNotchSDF(THREE, { width = 430, height = 320 } = {}) {
  const uniforms = {
    uResolution: { value: new THREE.Vector2(width, height) },
    uPanel: { value: new THREE.Vector4(width * 0.5, height * 0.42, width * 0.42, height * 0.30) },
    uPanelRadius: { value: 26 },
    uLobe: { value: new THREE.Vector4(width * 0.5, height * 0.78, 42, 22) },
    uLobeRadius: { value: 18 },
    uBlend: { value: 20 },
    uFillColor: { value: new THREE.Color(0xffffff) },
    uBgColor: { value: new THREE.Color(0xe6eaf0) },
    uShadowColor: { value: new THREE.Color(0x0b1020) },
    uShadowBlur: { value: 22 },
    uShadowAlpha: { value: 0.16 },
  };

  const material = new THREE.ShaderMaterial({
    vertexShader: NOTCH_VERTEX_SHADER,
    fragmentShader: NOTCH_FRAGMENT_SHADER,
    uniforms,
    depthTest: false,
    depthWrite: false,
  });

  const geometry = new THREE.PlaneGeometry(2, 2);
  const mesh = new THREE.Mesh(geometry, material);

  function resize(w, h) {
    uniforms.uResolution.value.set(w, h);
  }

  function dispose() {
    geometry.dispose();
    material.dispose();
  }

  return { mesh, uniforms, resize, dispose };
}
