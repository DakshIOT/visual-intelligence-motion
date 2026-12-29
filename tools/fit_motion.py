#!/usr/bin/env python3
"""Fit exact damped-harmonic-oscillator spring & CSS cubic-bezier curves to motion trajectories.

Accepts a CSV with time column `t` and value column (default `y`, `cy`, or `value`).
Outputs fitted spring (m=1, k, c, omega_n, zeta, overshoot%, peak_ms, settle_2pct_ms)
and fitted cubic-bezier(x1, y1, x2, y2), compares RMSE and R^2, and prints recommendation.

Usage:
  python tools/fit_motion.py path/to/trajectory.csv --col cy
  python tools/fit_motion.py --demo
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares, minimize


def spring_step_response(t: np.ndarray, k: float, c: float, t0: float = 0.0, m: float = 1.0) -> np.ndarray:
    """Analytical step response from 0 -> 1 with zero initial velocity."""
    dt = t - t0
    out = np.zeros_like(t, dtype=np.float64)
    active = dt > 0.0
    if not np.any(active):
        return out

    ta = dt[active]
    wn = math.sqrt(max(k / m, 1e-9))
    zeta = c / (2.0 * math.sqrt(max(k * m, 1e-9)))

    if zeta < 1.0 - 1e-6:
        wd = wn * math.sqrt(1.0 - zeta * zeta)
        env = np.exp(-zeta * wn * ta)
        val = 1.0 - env * (np.cos(wd * ta) + (zeta / math.sqrt(1.0 - zeta * zeta)) * np.sin(wd * ta))
    elif zeta <= 1.0 + 1e-6:
        val = 1.0 - np.exp(-wn * ta) * (1.0 + wn * ta)
    else:
        root = math.sqrt(zeta * zeta - 1.0)
        r1 = -wn * (zeta - root)
        r2 = -wn * (zeta + root)
        # Solve A + B = -1, r1*A + r2*B = 0
        b = r1 / (r2 - r1)
        a = -1.0 - b
        val = 1.0 + a * np.exp(r1 * ta) + b * np.exp(r2 * ta)

    out[active] = val
    return out


def eval_cubic_bezier(t_norm: np.ndarray, x1: float, y1: float, x2: float, y2: float) -> np.ndarray:
    """Evaluate CSS cubic-bezier(x1, y1, x2, y2) via Newton-Raphson + bisection fallback."""
    out = np.zeros_like(t_norm, dtype=np.float64)
    for i, x in enumerate(t_norm):
        if x <= 0.0:
            out[i] = 0.0
            continue
        if x >= 1.0:
            out[i] = 1.0
            continue

        u = float(x)
        for _ in range(8):
            om = 1.0 - u
            bx = 3.0 * om * om * u * x1 + 3.0 * om * u * u * x2 + u * u * u
            dbx = 3.0 * om * om * x1 + 6.0 * om * u * (x2 - x1) + 3.0 * u * u * (1.0 - x2)
            err = bx - x
            if abs(err) < 1e-7:
                break
            if abs(dbx) < 1e-6:
                break
            u = float(np.clip(u - err / dbx, 0.0, 1.0))

        # Safety bisection if Newton stalled
        om = 1.0 - u
        bx = 3.0 * om * om * u * x1 + 3.0 * om * u * u * x2 + u * u * u
        if abs(bx - x) > 1e-4:
            lo, hi = 0.0, 1.0
            for _ in range(20):
                mid = 0.5 * (lo + hi)
                om = 1.0 - mid
                bm = 3.0 * om * om * mid * x1 + 3.0 * om * mid * mid * x2 + mid * mid * mid
                if bm < x:
                    lo = mid
                else:
                    hi = mid
            u = 0.5 * (lo + hi)

        om = 1.0 - u
        out[i] = 3.0 * om * om * u * y1 + 3.0 * om * u * u * y2 + u * u * u
    return out


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> tuple[float, float]:
    err = y_true - y_pred
    rmse = float(np.sqrt(np.mean(err * err)))
    ss_res = float(np.sum(err * err))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 1e-12 else 1.0
    return rmse, r2


def fit_spring(t: np.ndarray, y: np.ndarray) -> dict:
    t0_guess = float(t[0])
    best = None
    for k0 in (40.0, 120.0, 240.0, 420.0):
        for zeta0 in (0.45, 0.72, 1.0):
            c0 = 2.0 * zeta0 * math.sqrt(k0)
            res = least_squares(
                lambda p: spring_step_response(t, p[0], p[1], p[2]) - y,
                x0=[k0, c0, t0_guess],
                bounds=([1.0, 0.1, float(t[0]) - 0.5], [3000.0, 250.0, float(t[-1])]),
                max_nfev=400,
            )
            if best is None or res.cost < best.cost:
                best = res

    k, c, t0 = [float(v) for v in best.x]
    wn = math.sqrt(k)
    zeta = c / (2.0 * wn)
    pred = spring_step_response(t, k, c, t0)
    rmse, r2 = compute_metrics(y, pred)

    if zeta < 1.0:
        wd = wn * math.sqrt(1.0 - zeta * zeta)
        overshoot_pct = 100.0 * math.exp(-math.pi * zeta / math.sqrt(1.0 - zeta * zeta))
        peak_ms = (math.pi / wd) * 1000.0
    else:
        overshoot_pct = 0.0
        peak_ms = None

    settle_ms = (4.0 / (zeta * wn)) * 1000.0 if zeta * wn > 1e-6 else None

    return {
        "model": "spring",
        "mass": 1.0,
        "stiffness_k": round(k, 2),
        "damping_c": round(c, 2),
        "t0_s": round(t0, 4),
        "omega_n": round(wn, 3),
        "zeta": round(zeta, 4),
        "regime": "underdamped" if zeta < 0.99 else ("critically_damped" if zeta <= 1.01 else "overdamped"),
        "overshoot_pct": round(overshoot_pct, 2),
        "peak_ms": round(peak_ms, 1) if peak_ms is not None else None,
        "settle_2pct_ms": round(settle_ms, 1) if settle_ms is not None else None,
        "rmse": round(rmse, 5),
        "r2": round(r2, 5),
    }


def fit_bezier(t: np.ndarray, y: np.ndarray) -> dict:
    # Estimate active duration bounds from normalized signal
    above = np.where(np.abs(y) > 0.01)[0]
    t0_init = float(t[above[0]]) if len(above) else float(t[0])
    settled = np.where(np.abs(y - 1.0) < 0.015)[0]
    t1_init = float(t[settled[0]]) if len(settled) and settled[0] > (above[0] if len(above) else 0) else float(t[-1])
    dur_init = max(t1_init - t0_init, 0.05)

    def loss(p: np.ndarray) -> float:
        x1, y1, x2, y2, t0, dur = p
        if not (0.0 <= x1 <= 1.0 and 0.0 <= x2 <= 1.0 and dur >= 0.03):
            return 1e6
        if not (-1.0 <= y1 <= 2.2 and -1.0 <= y2 <= 2.2):
            return 1e6
        tn = (t - t0) / dur
        pred = eval_cubic_bezier(tn, x1, y1, x2, y2)
        return float(np.mean((pred - y) ** 2))

    starts = [
        [0.22, 1.0, 0.36, 1.0, t0_init, dur_init],
        [0.34, 1.56, 0.64, 1.0, t0_init, dur_init],
        [0.42, 0.0, 0.58, 1.0, t0_init, dur_init],
    ]
    best = None
    for s in starts:
        res = minimize(loss, s, method="Nelder-Mead", options={"maxiter": 600})
        if best is None or res.fun < best.fun:
            best = res

    x1, y1, x2, y2, t0, dur = [float(v) for v in best.x]
    pred = eval_cubic_bezier((t - t0) / dur, x1, y1, x2, y2)
    rmse, r2 = compute_metrics(y, pred)

    return {
        "model": "cubic_bezier",
        "css": f"cubic-bezier({x1:.3f}, {y1:.3f}, {x2:.3f}, {y2:.3f})",
        "points": [round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4)],
        "t0_s": round(t0, 4),
        "duration_ms": round(dur * 1000.0, 1),
        "rmse": round(rmse, 5),
        "r2": round(r2, 5),
    }


def load_csv(path: Path, col: str | None) -> tuple[np.ndarray, np.ndarray, str]:
    with path.open("r", encoding="utf-8") as fp:
        reader = csv.DictReader(fp)
        rows = list(reader)
    if not rows:
        raise ValueError(f"Empty CSV: {path}")

    fields = list(rows[0].keys())
    if "t" not in fields:
        raise ValueError(f"CSV must contain a 't' column; found {fields}")

    if col is None:
        for candidate in ("value", "y", "cy", "x", "cx"):
            if candidate in fields:
                col = candidate
                break
        if col is None:
            raise ValueError(f"Specify --col; found {fields}")

    t = np.array([float(r["t"]) for r in rows], dtype=np.float64)
    v = np.array([float(r[col]) for r in rows], dtype=np.float64)
    return t, v, col


def normalize_trajectory(v: np.ndarray) -> tuple[np.ndarray, float, float]:
    # Median of first/last 3 points avoids single-frame jitter
    v0 = float(np.median(v[: min(3, len(v))]))
    v1 = float(np.median(v[-min(3, len(v)) :]))
    span = v1 - v0
    if abs(span) < 1e-9:
        raise ValueError("Trajectory has zero displacement between start and end")
    return (v - v0) / span, v0, v1


def detect_primary_phase(t: np.ndarray, raw: np.ndarray) -> tuple[np.ndarray, np.ndarray, list[float] | None]:
    """Extract the strongest monotonic single transition segment from a multi-phase / looping clip."""
    if len(t) < 12:
        return t, raw, None
    # Smooth lightly to find the biggest velocity lobe
    dt = max(float(np.median(np.diff(t))), 1e-4)
    vel = np.gradient(raw, dt)
    abs_v = np.abs(vel)
    peak_i = int(np.argmax(abs_v))
    peak_v = float(abs_v[peak_i])
    if peak_v < 1e-6:
        return t, raw, None

    thresh = peak_v * 0.08
    # Expand backward & forward while energy stays elevated (same sign preferred or before return)
    sign = 1.0 if vel[peak_i] >= 0 else -1.0
    i0 = peak_i
    while i0 > 0 and (abs_v[i0 - 1] >= thresh or (vel[i0 - 1] * sign > 0)):
        if vel[i0 - 1] * sign < -peak_v * 0.15:
            break
        i0 -= 1
    i1 = peak_i
    while i1 < len(t) - 1 and (abs_v[i1 + 1] >= thresh):
        if vel[i1 + 1] * sign < -peak_v * 0.25:
            break
        i1 += 1

    # Add brief quiet padding before onset & after settle for accurate t0 / damping ratio
    pad_pre = min(i0, 5)
    pad_post = min(len(t) - 1 - i1, 14)
    s0 = i0 - pad_pre
    s1 = i1 + pad_post
    # Clamp post-padding if motion visibly reverses sharply back toward start
    for k in range(i1 + 1, s1 + 1):
        if vel[k] * sign < -peak_v * 0.25:
            s1 = max(i1, k - 1)
            break

    if s1 - s0 + 1 < 8 or (s0 == 0 and s1 == len(t) - 1):
        return t, raw, None
    return t[s0 : s1 + 1], raw[s0 : s1 + 1], [round(float(t[s0]), 4), round(float(t[s1]), 4)]


def main() -> None:
    p = argparse.ArgumentParser(description="Fit spring and cubic-bezier curves to a trajectory CSV.")
    p.add_argument("csv", type=Path, nargs="?", help="Input CSV with columns t and value/y/cy/x/cx")
    p.add_argument("--col", type=str, default=None, help="Column name to fit")
    p.add_argument("--json", type=Path, default=None, help="Optional output JSON report path")
    p.add_argument("--auto-phase", action="store_true", help="Auto-slice strongest single transition from a looping/multi-phase clip")
    p.add_argument("--demo", action="store_true", help="Run synthetic recovery demo (popover spring 235/25)")
    args = p.parse_args()

    phase_window = None
    if args.demo:
        t = np.linspace(0.0, 1.2, 73)  # 60fps for 1.2s
        rng = np.random.default_rng(7)
        y = spring_step_response(t, k=235.0, c=25.0, t0=0.10) + rng.normal(0.0, 0.005, size=t.shape)
        col = "demo_spring_235_25"
        v0, v1 = 0.0, 1.0
    else:
        if args.csv is None:
            p.error("Provide a CSV path or use --demo")
        t, raw, col = load_csv(args.csv, args.col)
        if args.auto_phase:
            t, raw, phase_window = detect_primary_phase(t, raw)
        y, v0, v1 = normalize_trajectory(raw)

    spring_fit = fit_spring(t, y)
    bezier_fit = fit_bezier(t, y)
    winner = "spring" if spring_fit["rmse"] <= bezier_fit["rmse"] else "cubic_bezier"

    report = {
        "column": col,
        "phase_window_s": phase_window,
        "start_value": round(v0, 4),
        "end_value": round(v1, 4),
        "samples": len(t),
        "recommended": winner,
        "spring": spring_fit,
        "cubic_bezier": bezier_fit,
    }
    print(json.dumps(report, indent=2))
    if args.json:
        args.json.write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
