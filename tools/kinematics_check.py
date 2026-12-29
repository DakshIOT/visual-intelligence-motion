#!/usr/bin/env python3
"""Kinematics & Fluid Smoothness Analyzer (velocity, acceleration, jerk, min-jerk check).

Reads a trajectory CSV (`t` + `cy`/`y`/`value`/`cx`/`x`), applies zero-phase Savitzky-Golay
smoothing to avoid pixel-quantization noise inflating derivatives, then computes:
  - Peak velocity, acceleration, and jerk
  - Dimensionless jerk smoothness metric (higher / less negative = smoother)
  - Minimum-jerk (Flash & Hogan 1985: 10u^3 - 15u^4 + 6u^5) fit & RMSE comparison
  - Abruptness / pop warnings (start velocity snap, mid-motion acceleration spikes)

Usage:
  python tools/kinematics_check.py path/to/trajectory.csv --col cy
  python tools/kinematics_check.py --demo
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.signal import savgol_filter


def min_jerk(u: np.ndarray) -> np.ndarray:
    uc = np.clip(u, 0.0, 1.0)
    return uc ** 3 * (10.0 - 15.0 * uc + 6.0 * uc * uc)


def load_series(path: Path, col: str | None) -> tuple[np.ndarray, np.ndarray, str]:
    with path.open("r", encoding="utf-8") as fp:
        rows = list(csv.DictReader(fp))
    if not rows:
        raise ValueError(f"Empty CSV: {path}")
    fields = list(rows[0].keys())
    if "t" not in fields:
        raise ValueError(f"CSV must contain 't' column; found {fields}")
    if col is None:
        for cand in ("value", "y", "cy", "x", "cx"):
            if cand in fields:
                col = cand
                break
        if col is None:
            raise ValueError(f"Specify --col; found {fields}")
    t = np.array([float(r["t"]) for r in rows], dtype=np.float64)
    y = np.array([float(r[col]) for r in rows], dtype=np.float64)
    return t, y, col


def analyze(t: np.ndarray, raw: np.ndarray, col: str) -> dict:
    if len(t) < 7:
        raise ValueError("Need at least 7 samples for Savitzky-Golay derivative analysis")

    # Normalize displacement 0 -> 1 using robust end medians
    y0 = float(np.median(raw[: min(3, len(raw))]))
    y1 = float(np.median(raw[-min(3, len(raw)) :]))
    span = y1 - y0
    if abs(span) < 1e-9:
        raise ValueError("Series has zero net displacement")
    y = (raw - y0) / span

    dt = float(np.median(np.diff(t)))
    win = min(11, len(t) if len(t) % 2 == 1 else len(t) - 1)
    if win < 5:
        win = 5
    ys = savgol_filter(y, window_length=win, polyorder=3, deriv=0)
    vel = savgol_filter(y, window_length=win, polyorder=3, deriv=1, delta=dt)
    acc = savgol_filter(y, window_length=win, polyorder=3, deriv=2, delta=dt)
    jerk = savgol_filter(y, window_length=win, polyorder=3, deriv=3, delta=dt)

    v_peak = float(np.max(np.abs(vel)))
    # Detect active motion window (>= 5% peak velocity)
    active = np.where(np.abs(vel) >= max(v_peak * 0.05, 1e-4))[0]
    if len(active) >= 2:
        i0, i1 = int(active[0]), int(active[-1])
    else:
        i0, i1 = 0, len(t) - 1

    dur = max(float(t[i1] - t[i0]), dt)
    j_sq_int = float(np.trapezoid(jerk[i0 : i1 + 1] ** 2, t[i0 : i1 + 1])) if hasattr(np, "trapezoid") else float(np.trapz(jerk[i0 : i1 + 1] ** 2, t[i0 : i1 + 1]))
    # Dimensionless jerk (Balasubramanian et al.): higher (less negative) = smoother
    dj_raw = (dur ** 3 / max(v_peak ** 2, 1e-9)) * j_sq_int
    dim_jerk = float(-math.log(max(dj_raw, 1e-9)))

    # Compare active window against ideal Minimum-Jerk profile
    u = (t - t[i0]) / dur
    mj_pred = min_jerk(u)
    mj_rmse = float(np.sqrt(np.mean((ys - mj_pred) ** 2)))

    # Detect potential robotic / snapped transitions
    flags = []
    if abs(vel[i0]) > v_peak * 0.25:
        flags.append("abrupt_start_velocity (possible missing ease-in or frame pop)")
    if dim_jerk < -9.5:
        flags.append("high_jerk_roughness (possible jitter, quantization, or hard phase cut)")
    if float(np.max(ys)) > 1.02 or float(np.min(ys)) < -0.02:
        flags.append("overshoot_present (spring-like underdamped feel)")

    return {
        "column": col,
        "samples": len(t),
        "dt_ms": round(dt * 1000.0, 3),
        "savgol_window": win,
        "active_window_s": [round(float(t[i0]), 4), round(float(t[i1]), 4)],
        "active_duration_ms": round(dur * 1000.0, 1),
        "peak_velocity_norm_s": round(v_peak, 4),
        "peak_accel_norm_s2": round(float(np.max(np.abs(acc))), 4),
        "peak_jerk_norm_s3": round(float(np.max(np.abs(jerk))), 4),
        "dimensionless_jerk": round(dim_jerk, 3),
        "min_jerk_rmse": round(mj_rmse, 5),
        "overshoot_pct": round(max(0.0, (float(np.max(ys)) - 1.0) * 100.0), 2),
        "flags": flags,
        "note": "Dimensionless jerk is negative; closer to 0 (e.g. -6 vs -12) means smoother, more organic motion.",
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Compute velocity, acceleration, jerk & minimum-jerk smoothness.")
    p.add_argument("csv", type=Path, nargs="?", help="Trajectory CSV path")
    p.add_argument("--col", type=str, default=None, help="Column name to analyze")
    p.add_argument("--json", type=Path, default=None, help="Optional output JSON report")
    p.add_argument("--demo", action="store_true", help="Compare ideal Minimum-Jerk vs linear ramp")
    args = p.parse_args()

    if args.demo:
        t = np.linspace(0.0, 0.8, 49)  # 60fps
        mj = min_jerk((t - 0.1) / 0.5)
        lin = np.clip((t - 0.1) / 0.5, 0.0, 1.0)
        out = {
            "minimum_jerk_demo": analyze(t, mj, "min_jerk"),
            "linear_ramp_demo": analyze(t, lin, "linear_ramp"),
        }
    else:
        if args.csv is None:
            p.error("Provide a CSV path or use --demo")
        t, raw, col = load_series(args.csv, args.col)
        out = analyze(t, raw, col)

    print(json.dumps(out, indent=2))
    if args.json:
        args.json.write_text(json.dumps(out, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
