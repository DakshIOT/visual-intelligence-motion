/**
 * ExplodedAssembly — 3D exploded-view simulator math with named semantic part layers,
 * staggered axial/radial separation, focus isolation & optional Web Audio tactile SFX.
 *
 * Complements `PopUpBookFold.js` and `DiagonalCrateStack.js` without overlap:
 * designed for interactive product teardowns, machines, hardware explainers & cutaway views.
 */

import { clamp, minimumJerk, phaseProgress } from "./spring.js";

/**
 * Compute exploded transform for one named part in a mechanical/hardware assembly.
 * `part`: `{ id, group: 'base'|'structure'|'mechanism'|'shell'|'subject', offset: [x,y,z], rotOffset?: [rx,ry,rz], order?: 0..1 }`
 */
export function computeExplodedPartPose(part, progress, { spread = 1.0, focusId = null, staggerSpan = 0.28 } = {}) {
  const p = clamp(progress, 0, 1);
  const start = clamp((part.order ?? 0) * (1 - staggerSpan), 0, 1 - 0.05);
  const end = clamp(start + staggerSpan + 0.12, start + 0.05, 1);
  const u = minimumJerk(phaseProgress(p, start, end));

  const [ox = 0, oy = 0, oz = 0] = part.offset || [0, 0, 0];
  const [rx = 0, ry = 0, rz = 0] = part.rotOffset || [0, 0, 0];
  const isFocused = !focusId || focusId === part.id;

  return {
    id: part.id,
    group: part.group || "structure",
    t: u,
    position: [ox * u * spread, oy * u * spread, oz * u * spread],
    rotation: [rx * u, ry * u, rz * u],
    opacity: isFocused ? 1.0 : 0.22,
    highlighted: Boolean(focusId && focusId === part.id),
  };
}

/** Sort assembly parts cleanly by explosion order or distance from camera eye `[cx,cy,cz]`. */
export function sortAssemblyByDepth(poses, camPos = [0, 2, 6]) {
  return [...poses].sort((a, b) => {
    const da = Math.hypot(a.position[0] - camPos[0], a.position[1] - camPos[1], a.position[2] - camPos[2]);
    const db = Math.hypot(b.position[0] - camPos[0], b.position[1] - camPos[1], b.position[2] - camPos[2]);
    return db - da; // back-to-front painter order
  });
}

/** Lightweight procedural Web Audio detent click when a part crosses a threshold (zero MP3 assets). */
export function playDetentSfx(audioCtx, { freqHz = 420, durationS = 0.045, gain = 0.06 } = {}) {
  if (!audioCtx || typeof audioCtx.createOscillator !== "function") return false;
  const now = audioCtx.currentTime;
  const osc = audioCtx.createOscillator();
  const amp = audioCtx.createGain();
  osc.type = "triangle";
  osc.frequency.setValueAtTime(freqHz, now);
  osc.frequency.exponentialRampToValueAtTime(Math.max(40, freqHz * 0.35), now + durationS);
  amp.gain.setValueAtTime(gain, now);
  amp.gain.exponentialRampToValueAtTime(0.0008, now + durationS);
  osc.connect(amp);
  amp.connect(audioCtx.destination);
  osc.start(now);
  osc.stop(now + durationS + 0.01);
  return true;
}
