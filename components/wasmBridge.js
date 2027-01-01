/**
 * wasmBridge — Zero-dependency loader for the compiled `rust/vim-physics/pkg/vim_physics.wasm`
 * core (9.8 KB, 6/6 native Rust tests) with seamless fallback to pure JS `components/spring.js`.
 *
 * Works identically in browsers (`fetch`), modern bundlers, and Node.js (`fs.readFileSync` bytes).
 * Guarantees zero runtime crashes even in restricted CSP / offline environments where WASM cannot load.
 */

import {
  exactCriticallyDampedSpring,
  minimumJerk,
  projectFlickTarget,
  rubberBand,
  DampedSpring,
} from "./spring.js";

/**
 * Load `vim_physics.wasm` from either a URL/string or raw `Uint8Array`/`ArrayBuffer`.
 * Returns `{ backend: 'wasm' | 'js-fallback', exactSpring, minimumJerk, projectFlick, rubberBand, sampleStep }`.
 */
export async function loadVimPhysics(source = "../rust/vim-physics/pkg/vim_physics.wasm") {
  const jsFallback = () => ({
    backend: "js-fallback",
    exactSpring: (x, v, target, halflife, dt) => exactCriticallyDampedSpring(x, v, target, halflife, dt),
    minimumJerk: (u) => minimumJerk(u),
    projectFlick: (pos, velPxS, decel = 0.99) => projectFlickTarget(pos, velPxS, decel),
    rubberBand: (over, dim, coeff = 0.55) => rubberBand(over, dim, coeff),
    sampleStep: (k, c, t) => {
      const s = new DampedSpring({ mass: 1, stiffness: k, damping: c, initial: 0 });
      s.setTarget(1);
      const n = Math.max(1, Math.ceil(t * 240));
      for (let i = 0; i < n; i++) s.step(t / n);
      return s.position;
    },
  });

  try {
    let bytes;
    if (source instanceof ArrayBuffer || ArrayBuffer.isView(source)) {
      bytes = source;
    } else if (typeof source === "string" && typeof fetch === "function") {
      const resp = await fetch(source);
      if (!resp.ok) return jsFallback();
      bytes = await resp.arrayBuffer();
    } else {
      return jsFallback();
    }

    const { instance } = await WebAssembly.instantiate(bytes);
    const e = instance.exports;
    if (typeof e.vim_exact_spring_x !== "function") return jsFallback();

    return {
      backend: "wasm",
      exactSpring: (x, v, target, halflife, dt) => ({
        x: e.vim_exact_spring_x(x, v, target, halflife, dt),
        v: e.vim_exact_spring_v(x, v, target, halflife, dt),
      }),
      minimumJerk: (u) => e.vim_minimum_jerk(u),
      projectFlick: (pos, velPxS, decel = 0.99) => e.vim_project_flick(pos, velPxS, decel),
      rubberBand: (over, dim, coeff = 0.55) => e.vim_rubber_band(over, dim, coeff),
      sampleStep: (k, c, t) => e.vim_step_sample(k, c, t),
    };
  } catch {
    return jsFallback();
  }
}
