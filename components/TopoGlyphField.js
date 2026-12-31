/**
 * TopoGlyphField — Proven 9/10 interactive topographic ASCII/brand-letter weather field.
 *
 * Extracted from the verified VELUM 2026 real-video build (`9/10` first-pass feel score, Daksh 2026-12-31).
 * Features:
 *   - 3-octave domain-warped FBM contour field (~70% dense coverage with meandering lakes)
 *   - 5-tier glyph ramp: blank | bright shoreline brand word | . : ; | + = * | ? % $ #
 *   - Fast stochastic inner-glyph cycling (~13.5 Hz per-cell hash) + crisp ~28fps stepped cadence
 *   - Exact critically damped spring cursor wake (`spring.js`), carve/swirl modes, wake trails & ripples
 *   - Protected rectangular exclusion zones so logos & headlines never get overlapped
 */

import { exactCriticallyDampedSpring, clamp } from "./spring.js";

const LEVEL2 = [".", ":", ";"];
const LEVEL3 = ["+", "=", "*"];
const LEVEL4 = ["?", "%", "$", "#"];

export function hash2(ix, iy) {
  let n = Math.imul(ix, 374761393) + Math.imul(iy, 668265263);
  n = (n ^ (n >>> 13)) | 0;
  n = Math.imul(n, 1274126177);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967295;
}

export function valueNoise(x, y) {
  const ix = Math.floor(x);
  const iy = Math.floor(y);
  const fx = x - ix;
  const fy = y - iy;
  const ux = fx * fx * (3 - 2 * fx);
  const uy = fy * fy * (3 - 2 * fy);
  const a = hash2(ix, iy);
  const b = hash2(ix + 1, iy);
  const c = hash2(ix, iy + 1);
  const d = hash2(ix + 1, iy + 1);
  return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy;
}

export function fbm(x, y, octaves = 3) {
  let v = 0;
  let amp = 0.56;
  let freq = 1.0;
  for (let i = 0; i < octaves; i++) {
    v += amp * valueNoise(x * freq, y * freq);
    const nx = x * 0.8 - y * 0.6;
    const ny = x * 0.6 + y * 0.8;
    x = nx + 17.3;
    y = ny + 31.7;
    freq *= 2.04;
    amp *= 0.48;
  }
  return v;
}

/** Pure cell classifier used by both Canvas2D renderer and headless tests. */
export function classifyFieldCell(field, c, r, qt, seed, shorelineChars = ["V", "E", "L", "U", "M"]) {
  if (field < 0.385) return null;
  const wordLen = Math.max(1, shorelineChars.length);
  const innerTick = Math.floor(qt * 13.5 + seed * 37.0);
  const shoreTick = Math.floor(qt * 4.5 + seed * 19.0);
  const rngPick = hash2(c * 31 + innerTick, r * 17 + innerTick * 3);

  if (field < 0.435) {
    return {
      ch: shorelineChars[Math.floor(hash2(c * 13 + shoreTick, r * 29 + shoreTick * 5) * wordLen) % wordLen],
      alpha: 0.90 + 0.10 * seed,
      tier: 1,
    };
  }
  if (field < 0.48) {
    return {
      ch: LEVEL2[Math.floor(rngPick * LEVEL2.length) % LEVEL2.length],
      alpha: 0.46 + 0.34 * hash2(c + innerTick * 7, r * 3 + innerTick),
      tier: 2,
    };
  }
  if (field < 0.54) {
    return {
      ch: LEVEL3[Math.floor(rngPick * LEVEL3.length) % LEVEL3.length],
      alpha: 0.52 + 0.34 * hash2(c * 5 + innerTick, r * 11 + innerTick * 2),
      tier: 3,
    };
  }
  return {
    ch: LEVEL4[Math.floor(rngPick * LEVEL4.length) % LEVEL4.length],
    alpha: 0.58 + 0.38 * hash2(c * 9 + innerTick * 2, r * 7 + innerTick),
    tier: 4,
  };
}

export function createTopoGlyphField(canvas, options = {}) {
  const {
    cols = 43,
    rows = 54,
    bgColor = "#073bf4",
    glyphRGB = "244, 248, 255",
    shorelineWord = "VELUM",
    fontFamily = '"JetBrains Mono", ui-monospace, Consolas, monospace',
    exclusions = [],
    steppedFps = 28,
    mode = "carve",
  } = options;

  const ctx = canvas.getContext("2d");
  let shorelineChars = shorelineWord.toUpperCase().split("");
  let interactionMode = mode;
  let stepped = Boolean(steppedFps);
  let cssW = 420;
  let cssH = 526;
  let dpr = 1;

  const cellSeed = new Float32Array(cols * rows);
  const excluded = new Uint8Array(cols * rows);
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const idx = r * cols + c;
      cellSeed[idx] = hash2(c * 7 + 13, r * 11 + 29);
      const nx = (c + 0.5) / cols;
      const ny = (r + 0.5) / rows;
      excluded[idx] = exclusions.some((z) => nx >= z.x0 && nx <= z.x1 && ny >= z.y0 && ny <= z.y1) ? 1 : 0;
    }
  }

  const ptr = { targetX: 0.5, targetY: 0.5, x: 0.5, y: 0.5, vx: 0, vy: 0, inside: false, strength: 0, strengthV: 0, lastDropX: -1, lastDropY: -1 };
  const trails = [];
  const ripples = [];

  function resize(w, h) {
    cssW = Math.max(120, w);
    cssH = Math.max(120, h);
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
  }

  function stepPhysics(dt) {
    const sx = exactCriticallyDampedSpring(ptr.x, ptr.vx, ptr.targetX, 0.08, dt);
    const sy = exactCriticallyDampedSpring(ptr.y, ptr.vy, ptr.targetY, 0.08, dt);
    ptr.x = sx.x; ptr.vx = sx.v;
    ptr.y = sy.x; ptr.vy = sy.v;
    const st = exactCriticallyDampedSpring(ptr.strength, ptr.strengthV, ptr.inside ? 1 : 0, ptr.inside ? 0.09 : 0.24, dt);
    ptr.strength = st.x; ptr.strengthV = st.v;

    if (ptr.inside && Math.hypot(ptr.x - ptr.lastDropX, ptr.y - ptr.lastDropY) > 0.035) {
      trails.push({ x: ptr.x, y: ptr.y, r: 0.14, amp: 0.22 });
      if (trails.length > 18) trails.shift();
      ptr.lastDropX = ptr.x;
      ptr.lastDropY = ptr.y;
    }
    for (let i = trails.length - 1; i >= 0; i--) {
      trails[i].amp *= Math.pow(0.28, dt);
      trails[i].r += dt * 0.08;
      if (trails[i].amp < 0.008) trails.splice(i, 1);
    }
    for (let i = ripples.length - 1; i >= 0; i--) {
      ripples[i].radius += dt * 0.55;
      ripples[i].amp *= Math.pow(0.22, dt);
      if (ripples[i].amp < 0.01 || ripples[i].radius > 1.2) ripples.splice(i, 1);
    }
  }

  function render(t) {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = bgColor;
    ctx.fillRect(0, 0, cssW, cssH);

    const cellW = cssW / cols;
    const cellH = cssH / rows;
    ctx.font = `500 ${Math.max(7, cellH * 0.86).toFixed(2)}px ${fontFamily}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";

    const qt = stepped ? Math.floor(t * steppedFps) / steppedFps : t;
    const aspect = cssH / cssW;

    for (let r = 0; r < rows; r++) {
      const ny = (r + 0.5) / rows;
      const cy = (r + 0.5) * cellH;
      for (let c = 0; c < cols; c++) {
        const idx = r * cols + c;
        if (excluded[idx]) continue;

        const nx = (c + 0.5) / cols;
        const cx = (c + 0.5) * cellW;
        let sx = nx;
        let sy = ny * aspect;
        if (interactionMode === "swirl" && ptr.strength > 0.01) {
          const dx = nx - ptr.x;
          const dy = (ny - ptr.y) * aspect;
          const dist = Math.hypot(dx, dy);
          if (dist < 0.34) {
            const ang = (1 - dist / 0.34) ** 2 * 1.15 * ptr.strength;
            const ca = Math.cos(ang), sa = Math.sin(ang);
            sx = ptr.x + dx * ca - dy * sa;
            sy = ptr.y * aspect + dx * sa + dy * ca;
          }
        }

        const wx = sx * 3.35 + Math.sin(qt * 0.24) * 0.55 + qt * 0.14;
        const wy = sy * 3.05 + Math.cos(qt * 0.19) * 0.50 - qt * 0.10;
        const warp = fbm(wx * 0.8 + 4.1, wy * 0.8 + qt * 0.16);
        let field = fbm(wx + (warp - 0.5) * 1.45, wy + (warp - 0.5) * 1.45);

        if (ptr.strength > 0.01) {
          const d = Math.hypot(nx - ptr.x, (ny - ptr.y) * aspect);
          const rad = interactionMode === "carve" ? 0.20 : 0.16;
          if (d < rad) field -= (1 - d / rad) ** 2 * 0.31 * ptr.strength;
        }
        for (const tr of trails) {
          const d = Math.hypot(nx - tr.x, (ny - tr.y) * aspect);
          if (d < tr.r) field -= (1 - d / tr.r) ** 2 * tr.amp;
        }
        for (const rp of ripples) {
          const band = Math.abs(Math.hypot(nx - rp.x, (ny - rp.y) * aspect) - rp.radius);
          if (band < 0.09) field -= Math.cos((band / 0.09) * Math.PI * 0.5) * rp.amp;
        }

        const glyph = classifyFieldCell(field, c, r, qt, cellSeed[idx], shorelineChars);
        if (!glyph) continue;
        ctx.fillStyle = `rgba(${glyphRGB}, ${clamp(glyph.alpha, 0.2, 1).toFixed(3)})`;
        ctx.fillText(glyph.ch, cx, cy);
      }
    }
  }

  return {
    resize,
    stepPhysics,
    render,
    setPointer: (nx, ny, inside = true) => { ptr.targetX = clamp(nx, 0, 1); ptr.targetY = clamp(ny, 0, 1); ptr.inside = inside; },
    pulse: (nx, ny, amp = 0.52) => { ripples.push({ x: clamp(nx, 0, 1), y: clamp(ny, 0, 1), radius: 0.02, amp }); },
    setShoreline: (word) => { const c = word.toUpperCase().replace(/[^A-Z0-9]/g, ""); if (c.length) shorelineChars = c.split(""); },
    setMode: (next) => { interactionMode = next === "swirl" ? "swirl" : "carve"; },
    setStepped: (on) => { stepped = Boolean(on); },
  };
}
