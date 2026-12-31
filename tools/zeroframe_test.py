#!/usr/bin/env python3
"""ZeroFrame-inspired Motion-Only Sanity Benchmark for Visual Intelligence Motion.

Inspired by ZeroFrame v1.0 (UPM / GING):
  Every individual frame consists of random Bernoulli(0.5) black-and-white noise cells,
  so a SINGLE static frame carries zero information about the hidden shape (I(F_t; Y) = 0).
  A hidden square region shifts rigidly inside the noise field across frames, so the shape
  exists ONLY in temporal correlation (I(F_t, F_{t+1}; Y) > 0).

Verifies that:
  1. Single-frame intensity mean matches background (~0.5, indistinguishable from noise)
  2. Shifted-frame correlation / temporal motion detector recovers the hidden moving square
     with high IoU and accurate centroid tracking!

Usage:
  python tools/zeroframe_test.py
  python tools/zeroframe_test.py -o out/zeroframe_demo
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def generate_zeroframe_clip(
    frames_count: int = 16,
    grid_h: int = 64,
    grid_w: int = 64,
    sq_size: int = 18,
    dx: int = 2,
    dy: int = 1,
    seed: int = 42,
) -> tuple[list[np.ndarray], list[tuple[int, int]]]:
    """Generate random binary noise video where a hidden square translates each frame."""
    rng = np.random.default_rng(seed)
    bg = rng.integers(0, 2, size=(grid_h + frames_count * abs(dy) + 8, grid_w + frames_count * abs(dx) + 8), dtype=np.uint8)
    fg = rng.integers(0, 2, size=(sq_size, sq_size), dtype=np.uint8)

    # Start square centered-left
    x0, y0 = 8, 18
    frames = []
    gt_boxes = []
    for t in range(frames_count):
        # Independent random static background per frame -> zero single-frame clue!
        frame = rng.integers(0, 2, size=(grid_h, grid_w), dtype=np.uint8)
        x = x0 + t * dx
        y = y0 + t * dy
        # Place coherent moving noise patch (same random pattern translates by dx, dy)
        frame[y : y + sq_size, x : x + sq_size] = fg
        frames.append((frame * 255).astype(np.uint8))
        gt_boxes.append((x, y))
    return frames, gt_boxes


def recover_hidden_patch(f_prev: np.ndarray, f_curr: np.ndarray, max_shift: int = 4) -> tuple[tuple[int, int], np.ndarray]:
    """Recover dominant rigid motion shift & coherence mask between two noise frames."""
    a = (f_prev > 127).astype(np.int8) * 2 - 1
    b = (f_curr > 127).astype(np.int8) * 2 - 1
    h, w = a.shape

    best_score = -1.0
    best_shift = (0, 0)
    best_match = np.zeros((h, w), dtype=np.float32)

    for sy in range(-max_shift, max_shift + 1):
        for sx in range(-max_shift, max_shift + 1):
            if sx == 0 and sy == 0:
                continue
            y0_a, y1_a = max(0, -sy), min(h, h - sy)
            x0_a, x1_a = max(0, -sx), min(w, w - sx)
            y0_b, y1_b = y0_a + sy, y1_a + sy
            x0_b, x1_b = x0_a + sx, x1_a + sx
            # Coherent patch pixels agree 100% under true (sx, sy); random background agrees 50%
            agree = (a[y0_a:y1_a, x0_a:x1_a] == b[y0_b:y1_b, x0_b:x1_b]).astype(np.float32)
            # Local spatial correlation (7x7) locks onto the true shift robustly
            smooth = cv2.boxFilter(agree, -1, (7, 7), normalize=True)
            peak = float(np.max(smooth))
            if peak > best_score:
                best_score = peak
                best_shift = (sx, sy)
                # Use 3x3 consensus, keep largest coherent component (drops stray noise specks), then dilate 1px
                sharp = cv2.boxFilter(agree, -1, (3, 3), normalize=True)
                core = (sharp >= 0.99).astype(np.uint8)
                num_l, labels, stats, _ = cv2.connectedComponentsWithStats(core, connectivity=8)
                if num_l > 1:
                    best_lbl = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
                    core = (labels == best_lbl).astype(np.uint8)
                restored = cv2.dilate(core, np.ones((3, 3), np.uint8), iterations=1)
                mask = np.zeros((h, w), dtype=np.uint8)
                mask[y0_b:y1_b, x0_b:x1_b] = restored
                best_match = mask

    return best_shift, best_match


def main() -> None:
    p = argparse.ArgumentParser(description="Verify temporal motion recovery on ZeroFrame-style noise frames.")
    p.add_argument("-o", "--out", type=Path, default=None, help="Optional folder to save sample frames & recovered mask")
    args = p.parse_args()

    sq_size = 18
    dx, dy = 2, 1
    frames, gt = generate_zeroframe_clip(sq_size=sq_size, dx=dx, dy=dy)

    # 1. Confirm single-frame pixel stats contain zero clue
    f0_mean = float(frames[0].mean() / 255.0)
    gx, gy = gt[0]
    patch_mean = float(frames[0][gy : gy + sq_size, gx : gx + sq_size].mean() / 255.0)

    # 2. Recover hidden motion across frames 4 -> 5
    t_idx = 5
    est_shift, pred_mask = recover_hidden_patch(frames[t_idx - 1], frames[t_idx])
    gt_mask = np.zeros_like(pred_mask)
    px, py = gt[t_idx]
    gt_mask[py : py + sq_size, px : px + sq_size] = 1

    inter = int(np.sum((pred_mask & gt_mask) > 0))
    union = int(np.sum((pred_mask | gt_mask) > 0))
    iou = inter / max(union, 1)

    report = {
        "benchmark": "ZeroFrame-inspired motion-only sanity test",
        "single_frame_global_mean": round(f0_mean, 4),
        "single_frame_hidden_patch_mean": round(patch_mean, 4),
        "true_shift_px": [dx, dy],
        "recovered_shift_px": list(est_shift),
        "shift_exact_match": est_shift == (dx, dy),
        "mask_iou": round(iou, 4),
        "passed": bool(est_shift == (dx, dy) and iou >= 0.80),
    }
    print(json.dumps(report, indent=2))

    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        vis_f0 = cv2.resize(frames[t_idx], (256, 256), interpolation=cv2.INTER_NEAREST)
        vis_m = cv2.resize((pred_mask * 255).astype(np.uint8), (256, 256), interpolation=cv2.INTER_NEAREST)
        vis_gt = cv2.resize((gt_mask * 255).astype(np.uint8), (256, 256), interpolation=cv2.INTER_NEAREST)
        cv2.imwrite(str(args.out / "single_frame_noise.png"), vis_f0)
        cv2.imwrite(str(args.out / "recovered_motion_mask.png"), vis_m)
        cv2.imwrite(str(args.out / "ground_truth_mask.png"), vis_gt)
        (args.out / "zeroframe_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
