/**
 * ScrollWorldCamera — Continuous zero-cut scroll-scrubbed 3D camera flight spline.
 *
 * Replaces expensive pre-rendered AI video chains with real-time 60/120fps Catmull-Rom
 * camera interpolation (`position`, `lookAt`, `fov` breathing, active chapter progress).
 * Works directly with Three.js, React Three Fiber, or any WebGL/WebGPU renderer.
 */

import { clamp, minimumJerk } from "./spring.js";

function catmullRom1D(p0, p1, p2, p3, t) {
  const t2 = t * t;
  const t3 = t2 * t;
  return 0.5 * (
    2 * p1 +
    (-p0 + p2) * t +
    (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
    (-p0 + 3 * p1 - 3 * p2 + p3) * t3
  );
}

function sampleVec3Catmull(points, u) {
  const n = points.length;
  if (n === 0) return [0, 0, 0];
  if (n === 1) return [...points[0]];
  const scaled = clamp(u, 0, 1) * (n - 1);
  const i = Math.min(n - 2, Math.floor(scaled));
  const localT = scaled - i;
  const p0 = points[Math.max(0, i - 1)];
  const p1 = points[i];
  const p2 = points[i + 1];
  const p3 = points[Math.min(n - 1, i + 2)];
  return [
    catmullRom1D(p0[0], p1[0], p2[0], p3[0], localT),
    catmullRom1D(p0[1], p1[1], p2[1], p3[1], localT),
    catmullRom1D(p0[2], p1[2], p2[2], p3[2], localT),
  ];
}

/**
 * Sample continuous scroll-world camera state at normalized scroll `scrollU in [0, 1]`.
 * `waypoints`: `[{ pos: [x,y,z], lookAt: [x,y,z], fov?: number, label?: string }, ...]`
 */
export function sampleScrollWorldCamera(waypoints, scrollU, { fovBoost = 6, smooth = true } = {}) {
  const n = waypoints.length;
  if (n === 0) {
    return { position: [0, 0, 5], lookAt: [0, 0, 0], fov: 40, chapterIndex: 0, chapterProgress: 0, label: "" };
  }
  const u = clamp(scrollU, 0, 1);
  const e = smooth ? minimumJerk(u) : u;
  const posPts = waypoints.map((w) => w.pos);
  const lookPts = waypoints.map((w) => w.lookAt);

  const scaled = u * Math.max(1, n - 1);
  const chapterIndex = Math.min(n - 1, Math.round(scaled));
  const segIdx = Math.min(n - 2, Math.floor(scaled));
  const chapterProgress = n > 1 ? clamp(scaled - segIdx, 0, 1) : 1;

  const baseFov = waypoints[chapterIndex]?.fov ?? 38;
  // Subtle speed-coupled FOV breathing peaking mid-flight between chapters (cinematic zero-cut feel!)
  const speedPulse = Math.sin(chapterProgress * Math.PI);

  return {
    position: sampleVec3Catmull(posPts, e),
    lookAt: sampleVec3Catmull(lookPts, e),
    fov: baseFov + speedPulse * fovBoost,
    chapterIndex,
    chapterProgress,
    label: waypoints[chapterIndex]?.label ?? "",
  };
}

/** Map scroll pixel offset safely into normalized `[0, 1]` with velocity smoothing target. */
export function normalizeScrollProgress(scrollY, totalScrollableHeight) {
  const maxScroll = Math.max(1, totalScrollableHeight);
  return clamp(scrollY / maxScroll, 0, 1);
}
