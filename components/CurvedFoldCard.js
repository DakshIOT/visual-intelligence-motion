/**
 * CurvedFoldCard — Three.js feel engine for flipping paper/cards/bills.
 *
 * Replaces fragile 18-strip CSS `preserve-3d` hacks with a single subdivided mesh,
 * analytic surface normals, double-sided front/back swap at edge-on theta=pi/2,
 * angle-driven GGX specular glare + Schlick Fresnel, raking diffuse, and a
 * coupled lift-driven contact shadow helper.
 *
 * Pass your `THREE` namespace explicitly so there is zero bundler/CDN lock-in.
 */

import { clamp, computeContactShadow } from "./spring.js";

export const FOLD_VERTEX_SHADER = /* glsl */ `
uniform float uWidth;
uniform float uBulge;

varying vec2 vUv;
varying vec3 vNormalView;
varying vec3 vPosView;

void main() {
  vUv = uv;
  vec3 p = position;
  float s = p.x / max(uWidth, 1e-4); // [-0.5, 0.5]

  // Parabolic cylindrical arch: centre leads, corners lag
  float zBulge = uBulge * (1.0 - 4.0 * s * s);
  float dzdx = -8.0 * uBulge * s / max(uWidth, 1e-4);
  p.z += zBulge;

  // Analytic surface normal (zero strip seams)
  vec3 nLocal = normalize(vec3(-dzdx, 0.0, 1.0));
  vec4 mvPos = modelViewMatrix * vec4(p, 1.0);
  vPosView = mvPos.xyz;
  vNormalView = normalize(normalMatrix * nLocal);
  gl_Position = projectionMatrix * mvPos;
}
`;

export const FOLD_FRAGMENT_SHADER = /* glsl */ `
uniform sampler2D uFrontMap;
uniform sampler2D uBackMap;
uniform vec3 uLightDir;
uniform float uRoughness;
uniform float uGlareStrength;
uniform float uHasMaps;
uniform vec3 uFrontColor;
uniform vec3 uBackColor;

varying vec2 vUv;
varying vec3 vNormalView;
varying vec3 vPosView;

float ggxDistribution(float NdotH, float roughness) {
  float a = max(roughness, 0.05) * max(roughness, 0.05);
  float a2 = a * a;
  float denom = NdotH * NdotH * (a2 - 1.0) + 1.0;
  return a2 / max(3.14159265 * denom * denom, 1e-5);
}

void main() {
  vec2 uvFlipped = gl_FrontFacing ? vUv : vec2(1.0 - vUv.x, vUv.y);
  vec4 albedo = uHasMaps > 0.5
    ? (gl_FrontFacing ? texture2D(uFrontMap, uvFlipped) : texture2D(uBackMap, uvFlipped))
    : vec4(gl_FrontFacing ? uFrontColor : uBackColor, 1.0);

  vec3 N = normalize(gl_FrontFacing ? vNormalView : -vNormalView);
  vec3 L = normalize(uLightDir);
  vec3 V = normalize(-vPosView);
  vec3 H = normalize(L + V);

  float NdotL = max(dot(N, L), 0.0);
  float NdotH = max(dot(N, H), 0.0);
  float VdotH = max(dot(V, H), 0.0);

  // Schlick Fresnel (paper F0 = 0.04) + GGX microfacet sheen (angle-driven, NEVER time-driven)
  float fresnel = 0.04 + 0.96 * pow(1.0 - VdotH, 5.0);
  float spec = ggxDistribution(NdotH, uRoughness) * fresnel * uGlareStrength;

  vec3 lit = albedo.rgb * (0.76 + 0.34 * NdotL) + vec3(1.0, 0.98, 0.94) * spec;
  gl_FragColor = vec4(lit, albedo.a);
}
`;

export function createCurvedFoldCard(THREE, options = {}) {
  const {
    width = 3.2,
    height = 1.4,
    segmentsX = 48,
    segmentsY = 8,
    frontMap = null,
    backMap = null,
    frontColor = 0xdbe6f6,
    backColor = 0xe8dfd3,
    roughness = 0.32,
    glareStrength = 0.72,
    dRest = 0.01,
    dFlip = 0.115,
    dLand = 0.03,
    lightDir = [-0.52, 0.48, 0.85],
  } = options;

  const geometry = new THREE.PlaneGeometry(width, height, segmentsX, segmentsY);
  const hasMaps = Boolean(frontMap && backMap);
  const whiteTex = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1);
  whiteTex.needsUpdate = true;

  const uniforms = {
    uWidth: { value: width },
    uBulge: { value: width * dRest },
    uFrontMap: { value: frontMap || whiteTex },
    uBackMap: { value: backMap || whiteTex },
    uHasMaps: { value: hasMaps ? 1.0 : 0.0 },
    uFrontColor: { value: new THREE.Color(frontColor) },
    uBackColor: { value: new THREE.Color(backColor) },
    uLightDir: { value: new THREE.Vector3(...lightDir).normalize() },
    uRoughness: { value: roughness },
    uGlareStrength: { value: glareStrength },
  };

  const material = new THREE.ShaderMaterial({
    vertexShader: FOLD_VERTEX_SHADER,
    fragmentShader: FOLD_FRAGMENT_SHADER,
    uniforms,
    side: THREE.DoubleSide,
    transparent: true,
  });

  const mesh = new THREE.Mesh(geometry, material);

  /** Update flip angle (radians), fan settle progress [0..1], and return coupled shadow state. */
  function update(thetaRad, fan = 0) {
    const f = clamp(fan, 0, 1);
    const bulge = width * (dRest + dFlip * Math.abs(Math.sin(thetaRad)) + dLand * Math.sin(Math.PI * f));
    uniforms.uBulge.value = bulge;
    mesh.rotation.x = thetaRad;

    const lift = clamp(Math.abs(Math.sin(thetaRad)), 0, 1);
    return {
      bulge,
      lift,
      shadow: computeContactShadow(lift),
    };
  }

  function dispose() {
    geometry.dispose();
    material.dispose();
    whiteTex.dispose();
  }

  return { mesh, uniforms, update, dispose };
}
