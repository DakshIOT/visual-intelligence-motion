#!/usr/bin/env python3
"""Inverse Graphics / Differentiable-Parameter Optimization Demo (CPU-only).

Demonstrates the exact bridge between video models (gradient optimization) and clean
interactive code (physics + shader):
  - Forward renderer R(theta) simulates a flipping card across multiple timestamps with:
      1. Damped harmonic oscillator flip angle: (stiffness k, damping c)
      2. Parabolic cylindrical arch bulge: (d_flip)
      3. Analytic surface normals rotated by flip angle
      4. Raking diffuse + GGX specular glare + Schlick Fresnel: (roughness, glare, light_x)
      5. Lift-driven dynamic contact shadow
  - Hides the ground-truth parameters theta_true.
  - Starts from a deliberately WRONG initial guess (slow, flat, matte, wrong light side).
  - Runs scipy.optimize.least_squares (numerical Jacobian backprop through R(theta))
    strictly against the rendered RGB pixels to recover ALL 6 parameters automatically!

Usage:
  python tools/inverse_shader_demo.py
  python tools/inverse_shader_demo.py -o out/inverse_demo
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import least_squares


TIMES = np.array([0.08, 0.14, 0.21, 0.29, 0.38, 0.50, 0.65], dtype=np.float64)
PARAM_NAMES = ["stiffness_k", "damping_c", "d_flip", "roughness", "glare", "light_x"]
TRUE_PARAMS = np.array([140.0, 15.0, 0.16, 0.30, 0.85, -0.55], dtype=np.float64)
INIT_PARAMS = np.array([75.0, 22.0, 0.03, 0.62, 0.20, 0.30], dtype=np.float64)
LOWER = np.array([25.0, 4.0, 0.0, 0.10, 0.0, -1.0], dtype=np.float64)
UPPER = np.array([350.0, 45.0, 0.35, 0.90, 2.0, 1.0], dtype=np.float64)


def spring_angle(t: float, k: float, c: float) -> float:
    """Underdamped/crit/overdamped step response mapped from 0 -> 0.55 rad (~31 deg)."""
    if t <= 0.0:
        return 0.0
    wn = math.sqrt(max(k, 1e-4))
    z = c / (2.0 * wn)
    if z < 1.0 - 1e-5:
        root = math.sqrt(1.0 - z * z)
        wd = wn * root
        p = 1.0 - math.exp(-z * wn * t) * (math.cos(wd * t) + (z / root) * math.sin(wd * t))
    elif z <= 1.0 + 1e-5:
        p = 1.0 - math.exp(-wn * t) * (1.0 + wn * t)
    else:
        root = math.sqrt(z * z - 1.0)
        r1 = -wn * (z - root)
        r2 = -wn * (z + root)
        b = r1 / (r2 - r1)
        a = -1.0 - b
        p = 1.0 + a * math.exp(r1 * t) + b * math.exp(r2 * t)
    return float(p * 0.68)


def render_frame(
    t: float,
    params: np.ndarray,
    w: int = 128,
    h: int = 96,
) -> np.ndarray:
    """Differentiable-friendly analytical renderer of a curved, GGX-lit, shadow-casting card."""
    k, c, d_flip, roughness, glare, light_x = [float(x) for x in params]
    theta = spring_angle(t, k, c)
    sin_t = math.sin(theta)
    cos_t = math.cos(theta)
    lift = min(1.0, abs(sin_t) / 0.65)

    # Pixel coordinates in [-1, 1] x [-1, 1]
    xs = np.linspace(-1.0, 1.0, w, dtype=np.float64)[None, :]
    ys = np.linspace(-1.0, 1.0, h, dtype=np.float64)[:, None]

    # Background gradient (cool studio slate)
    bg = np.stack(
        [
            np.full((h, w), 0.10) + 0.04 * (1.0 - ys) * 0.5,
            np.full((h, w), 0.12) + 0.04 * (1.0 - ys) * 0.5,
            np.full((h, w), 0.16) + 0.05 * (1.0 - ys) * 0.5,
        ],
        axis=-1,
    )

    # Lift-driven dynamic contact shadow (drifts down-right from upper-left light)
    sx0 = 0.05 + 0.10 * lift
    sy0 = 0.14 + 0.16 * lift
    rx = 0.66 * (1.0 - 0.17 * lift)
    ry = 0.42 * (1.0 + 0.45 * lift)
    sd_sh = np.sqrt(((xs - sx0) / rx) ** 2 + ((ys - sy0) / ry) ** 2)
    shadow_alpha = (0.48 * (1.0 - 0.48 * lift)) * np.exp(-3.2 * np.maximum(sd_sh - 0.55, 0.0) ** 2)
    bg *= (1.0 - shadow_alpha[..., None])

    # Card half-extents with flip foreshortening + cylindrical arch lift in center
    hw = 0.64
    hh = max(0.08, 0.42 * abs(cos_t))
    s = np.clip(xs / hw, -1.0, 1.0)
    arch_y = -0.14 * d_flip * (1.0 - s * s) * (1.0 + 2.5 * abs(sin_t))

    # Rounded-rect SDF for crisp anti-aliased silhouette
    px = np.abs(xs) - (hw - 0.07)
    py = np.abs(ys - arch_y) - max(0.02, hh - 0.07)
    sdf = np.hypot(np.maximum(px, 0.0), np.maximum(py, 0.0)) + np.minimum(np.maximum(px, py), 0.0) - 0.07
    card_alpha = np.clip(0.5 - sdf / 0.022, 0.0, 1.0)

    # Analytic surface normal from cylindrical fold + card pitch around X
    depth = hw * 2.0 * (0.01 + d_flip * abs(sin_t))
    s_half = 0.5 * s  # [-0.5, 0.5]
    dzdx = -8.0 * depth * s_half / (hw * 2.0)
    nx0 = -dzdx
    ny0 = np.zeros_like(nx0)
    nz0 = np.ones_like(nx0)
    # Rotate normal around X axis by theta
    ny = ny0 * cos_t - nz0 * sin_t
    nz = ny0 * sin_t + nz0 * cos_t
    nx = nx0
    n_len = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    nx, ny, nz = nx / n_len, ny / n_len, nz / n_len

    # Normalized light vector & view vector
    lv = np.array([light_x, -0.52, 0.85], dtype=np.float64)
    lv /= np.linalg.norm(lv)
    vv = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    hv = lv + vv
    hv /= np.linalg.norm(hv)

    ndotl = np.maximum(nx * lv[0] + ny * lv[1] + nz * lv[2], 0.0)
    ndoth = np.maximum(nx * hv[0] + ny * hv[1] + nz * hv[2], 0.0)
    vdoth = float(np.dot(vv, hv))

    # GGX microfacet specular + Schlick Fresnel (paper F0 = 0.04)
    a = max(roughness, 0.05) ** 2
    a2 = a * a
    denom = ndoth * ndoth * (a2 - 1.0) + 1.0
    d_ggx = a2 / np.maximum(math.pi * denom * denom, 1e-5)
    fresnel = 0.04 + 0.96 * ((1.0 - vdoth) ** 5)
    spec = d_ggx * fresnel * glare

    # Subtle engraved-card albedo stripes (helps visually verify orientation & bend)
    stripe = 0.08 * np.sin((ys - arch_y) * 26.0) * (np.abs(xs) < 0.50)
    albedo = np.stack(
        [
            0.22 + 0.08 * (1.0 - s * s) + stripe,
            0.40 + 0.12 * (1.0 - s * s) + stripe,
            0.66 + 0.10 * (1.0 - s * s) + stripe,
        ],
        axis=-1,
    )
    lit = albedo * (0.48 + 0.62 * ndotl[..., None]) + np.array([1.0, 0.97, 0.92]) * spec[..., None]
    lit = np.clip(lit, 0.0, 1.0)

    out = bg * (1.0 - card_alpha[..., None]) + lit * card_alpha[..., None]
    return np.clip(out, 0.0, 1.0)


def render_sequence(params: np.ndarray, w: int = 128, h: int = 96) -> np.ndarray:
    return np.stack([render_frame(float(t), params, w, h) for t in TIMES], axis=0)


def save_comparison_grid(
    target_seq: np.ndarray,
    init_seq: np.ndarray,
    rec_seq: np.ndarray,
    out_path: Path,
) -> None:
    picks = [0, 2, 4, 6]
    rows = []
    for label, seq in [
        ("TARGET", target_seq),
        ("INITIAL", init_seq),
        ("RECOVERED", rec_seq),
        ("ERR x6", np.clip(np.abs(target_seq - rec_seq) * 6.0, 0.0, 1.0)),
    ]:
        tiles = []
        for idx in picks:
            bgr = (seq[idx][..., ::-1] * 255).astype(np.uint8)
            tile = cv2.resize(bgr, (192, 144), interpolation=cv2.INTER_NEAREST)
            cv2.putText(tile, f"{label} t={TIMES[idx]:.2f}s", (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
            tiles.append(tile)
        rows.append(np.hstack(tiles))
    cv2.imwrite(str(out_path), np.vstack(rows))


def main() -> None:
    p = argparse.ArgumentParser(description="Recover spring, fold, GGX glare & light params purely from pixels.")
    p.add_argument("-o", "--out", type=Path, default=None, help="Optional directory to save comparison PNG & JSON")
    args = p.parse_args()

    target = render_sequence(TRUE_PARAMS)
    init = render_sequence(INIT_PARAMS)

    # Optimize normalized [0..1] parameter box for well-conditioned Jacobians
    span = UPPER - LOWER
    u_init = (INIT_PARAMS - LOWER) / span

    def residual(u: np.ndarray) -> np.ndarray:
        params = LOWER + u * span
        pred = render_sequence(params)
        return (pred - target).ravel()

    res = least_squares(
        residual,
        u_init,
        bounds=(np.zeros_like(u_init), np.ones_like(u_init)),
        method="trf",
        ftol=1e-6,
        xtol=1e-6,
        max_nfev=60,
    )
    recovered = LOWER + res.x * span
    rec_seq = render_sequence(recovered)

    init_rmse = float(np.sqrt(np.mean((init - target) ** 2)))
    rec_rmse = float(np.sqrt(np.mean((rec_seq - target) ** 2)))

    table = []
    for name, tr, ini, rc in zip(PARAM_NAMES, TRUE_PARAMS, INIT_PARAMS, recovered):
        table.append(
            {
                "param": name,
                "true": round(float(tr), 4),
                "initial": round(float(ini), 4),
                "recovered": round(float(rc), 4),
                "abs_err": round(float(abs(rc - tr)), 5),
            }
        )

    report = {
        "frames_used": len(TIMES),
        "nfev": int(res.nfev),
        "pixel_rmse_before": round(init_rmse, 5),
        "pixel_rmse_after": round(rec_rmse, 5),
        "improvement_x": round(init_rmse / max(rec_rmse, 1e-9), 1),
        "parameters": table,
    }
    print(json.dumps(report, indent=2))

    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        save_comparison_grid(target, init, rec_seq, args.out / "inverse_graphics_result.png")
        (args.out / "inverse_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Saved visual grid to: {args.out / 'inverse_graphics_result.png'}")


if __name__ == "__main__":
    main()
