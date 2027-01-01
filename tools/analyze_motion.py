#!/usr/bin/env python3
"""Phase-1 Visual Intelligence Motion Analyzer (CPU-only).

Extracts dense perception signals from a reference animation video:
  - Native fps / frame count / resolution / duration telemetry (honest reporting)
  - Per-frame motion energy E(t) and surprise/residual spikes |E'(t)|
  - Automatic phase segmentation (hold / moving / peak)
  - Literal X-T and Y-T kymograph slices (Adelson & Bergen spacetime energy)
  - Cumulative motion-energy heat map
  - Farneback dense optical flow visualization at peak motion frame
  - Canny primal-sketch edge overlays (start / peak / settled)
  - Contact sheet with timestamp badges
  - Optional ROI / moving-centroid trajectory CSV ready for fit_motion.py

Usage:
  python tools/analyze_motion.py reference.mp4 -o out/ref_analysis
  python tools/analyze_motion.py reference.mp4 -o out/ref_analysis --slice-x 0.5 --slice-y 0.5 --grid 16
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Extract motion telemetry, kymographs, heat, flow & edges from a video.")
    p.add_argument("video", type=Path, help="Path to reference video file")
    p.add_argument("-o", "--out", type=Path, default=Path("motion_analysis"), help="Output directory")
    p.add_argument("--stride", type=int, default=1, help="Read every Nth frame (1 = native fps)")
    p.add_argument("--max-frames", type=int, default=600, help="Safety cap on loaded frames")
    p.add_argument("--slice-x", type=float, default=0.5, help="Normalized X column [0..1] for Y-T kymograph")
    p.add_argument("--slice-y", type=float, default=0.5, help="Normalized Y row [0..1] for X-T kymograph")
    p.add_argument("--grid", type=int, default=12, help="Number of frames on the contact sheet")
    p.add_argument("--roi", type=str, default=None, help="Optional tracking box x,y,w,h in pixels for trajectory.csv")
    return p.parse_args()


def load_frames(video_path: Path, stride: int, max_frames: int, max_width: int = 960) -> tuple[list[np.ndarray], dict]:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {video_path}")

    native_fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    total_reported = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    src_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    src_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    scale = min(1.0, max_width / max(src_width, 1))
    width = max(2, int(round(src_width * scale / 2) * 2)) if scale < 1.0 else src_width
    height = max(2, int(round(src_height * scale / 2) * 2)) if scale < 1.0 else src_height

    frames: list[np.ndarray] = []
    idx = 0
    while len(frames) < max_frames:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % stride == 0:
            if scale < 1.0:
                frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)
            frames.append(frame)
        idx += 1
    cap.release()

    if len(frames) < 2:
        raise RuntimeError(f"Need at least 2 frames to analyze motion (got {len(frames)})")

    eff_fps = native_fps / stride
    resize_note = f" Auto-downscaled from {src_width}x{src_height} -> {width}x{height} to prevent float32 OOM." if scale < 1.0 else ""
    meta = {
        "video": str(video_path),
        "width": width,
        "height": height,
        "source_width": src_width,
        "source_height": src_height,
        "native_fps": round(native_fps, 4),
        "stride": stride,
        "effective_fps": round(eff_fps, 4),
        "frames_reported": total_reported,
        "frames_analyzed": len(frames),
        "duration_s": round(len(frames) / eff_fps, 4),
        "sampling_note": (
            "Analyzed native fps frames" if stride == 1 else f"Sampled every {stride} frames ({eff_fps:.2f} fps)"
        )
        + ". Optical flow preview uses CPU Farneback (not RAFT/SEA-RAFT/CoTracker3)."
        + resize_note,
    }
    return frames, meta


def detect_phases(energies: np.ndarray, eff_fps: float) -> list[dict]:
    if energies.size == 0:
        return []
    noise_floor = max(float(np.percentile(energies, 20)) * 1.5, 0.25)
    peak_val = float(np.max(energies))
    active_thresh = max(noise_floor, peak_val * 0.08)

    labels = ["moving" if e >= active_thresh else "hold" for e in energies]
    phases: list[dict] = []
    start = 0
    for i in range(1, len(labels) + 1):
        if i == len(labels) or labels[i] != labels[start]:
            seg_e = energies[start:i]
            phases.append(
                {
                    "kind": labels[start],
                    "start_frame": start,
                    "end_frame": i - 1,
                    "start_s": round(start / eff_fps, 4),
                    "end_s": round((i - 1) / eff_fps, 4),
                    "duration_s": round(max(1, i - start) / eff_fps, 4),
                    "mean_energy": round(float(np.mean(seg_e)), 4),
                    "max_energy": round(float(np.max(seg_e)), 4),
                }
            )
            start = i
    return phases


def save_kymographs(frames: list[np.ndarray], out_dir: Path, slice_x: float, slice_y: float) -> None:
    h, w = frames[0].shape[:2]
    cx = int(np.clip(round(slice_x * (w - 1)), 0, w - 1))
    cy = int(np.clip(round(slice_y * (h - 1)), 0, h - 1))

    # Y-T: shape (height, T, 3) -> time runs left->right, vertical position top->bottom
    yt = np.stack([f[:, cx, :] for f in frames], axis=1)
    # X-T: shape (width, T, 3) -> time runs left->right, horizontal position left->right
    xt = np.stack([f[cy, :, :] for f in frames], axis=1)

    cv2.imwrite(str(out_dir / "kymograph_yt.png"), yt)
    cv2.imwrite(str(out_dir / "kymograph_xt.png"), xt)


def save_contact_sheet(frames: list[np.ndarray], eff_fps: float, out_path: Path, count: int) -> None:
    n = len(frames)
    idxs = np.unique(np.linspace(0, n - 1, min(count, n), dtype=int))
    cols = 4
    rows = int(np.ceil(len(idxs) / cols))

    h, w = frames[0].shape[:2]
    thumb_w = 320
    thumb_h = max(1, int(round(h * thumb_w / w)))
    sheet = Image.new("RGB", (cols * thumb_w, rows * thumb_h), (18, 20, 26))
    draw = ImageDraw.Draw(sheet)

    for k, fi in enumerate(idxs):
        rgb = cv2.cvtColor(frames[int(fi)], cv2.COLOR_BGR2RGB)
        im = Image.fromarray(rgb).resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        gx, gy = (k % cols) * thumb_w, (k // cols) * thumb_h
        sheet.paste(im, (gx, gy))
        label = f"f{int(fi):03d}  {int(fi) / eff_fps:.3f}s"
        draw.rectangle([gx + 4, gy + 4, gx + 128, gy + 24], fill=(0, 0, 0))
        draw.text((gx + 10, gy + 8), label, fill=(255, 255, 255))

    sheet.save(out_path)


def save_flow_preview(prev_bgr: np.ndarray, curr_bgr: np.ndarray, out_dir: Path) -> dict:
    """Compute Farneback dense flow and derive physical field invariants (speed, div, curl, coherence)."""
    g0 = cv2.cvtColor(prev_bgr, cv2.COLOR_BGR2GRAY)
    g1 = cv2.cvtColor(curr_bgr, cv2.COLOR_BGR2GRAY)
    flow = cv2.calcOpticalFlowFarneback(g0, g1, None, 0.5, 3, 15, 3, 5, 1.2, 0)
    u, v = flow[..., 0], flow[..., 1]
    mag, ang = cv2.cartToPolar(u, v)

    hsv = np.zeros((*g0.shape, 3), dtype=np.uint8)
    hsv[..., 0] = (ang * 180 / np.pi / 2).astype(np.uint8)
    hsv[..., 1] = 255
    norm_mag = np.clip(mag / max(float(np.percentile(mag, 99)), 1e-3), 0.0, 1.0)
    hsv[..., 2] = (norm_mag * 255).astype(np.uint8)
    cv2.imwrite(str(out_dir / "flow_peak.png"), cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR))

    # Spatial derivatives -> divergence (expansion/zoom/pop) & curl/vorticity (spin/swirl/fan)
    du_dx = cv2.Sobel(u, cv2.CV_32F, 1, 0, ksize=3) / 8.0
    du_dy = cv2.Sobel(u, cv2.CV_32F, 0, 1, ksize=3) / 8.0
    dv_dx = cv2.Sobel(v, cv2.CV_32F, 1, 0, ksize=3) / 8.0
    dv_dy = cv2.Sobel(v, cv2.CV_32F, 0, 1, ksize=3) / 8.0

    div = du_dx + dv_dy
    curl = dv_dx - du_dy

    def save_signed_map(field: np.ndarray, filename: str) -> None:
        scale = max(float(np.percentile(np.abs(field), 99)), 1e-3)
        norm = np.clip((field / scale) * 0.5 + 0.5, 0.0, 1.0)
        vis = cv2.applyColorMap((norm * 255).astype(np.uint8), cv2.COLORMAP_TWILIGHT_SHIFTED)
        cv2.imwrite(str(out_dir / filename), vis)

    save_signed_map(div, "flow_divergence.png")
    save_signed_map(curl, "flow_curl.png")

    # Speed-weighted direction coherence [0..1] (1 = rigid translation, low = scatter/swirl)
    active = mag > max(float(np.percentile(mag, 85)), 0.25)
    if np.any(active):
        wx = float(np.sum(u[active]))
        wy = float(np.sum(v[active]))
        wsum = float(np.sum(mag[active]))
        coherence = float(np.hypot(wx, wy) / max(wsum, 1e-6))
    else:
        coherence = 0.0

    mean_div = float(np.mean(np.abs(div)))
    mean_curl = float(np.mean(np.abs(curl)))
    if coherence > 0.78:
        hint = "rigid_translation"
    elif mean_div > mean_curl * 1.35 and mean_div > 0.02:
        hint = "radial_expand_zoom_or_pop"
    elif mean_curl > mean_div * 1.35 and mean_curl > 0.02:
        hint = "rotational_swirl_or_tilt"
    else:
        hint = "mixed_or_fluid_field"

    return {
        "mean_speed_px_frame": round(float(np.mean(mag)), 4),
        "max_speed_px_frame": round(float(np.max(mag)), 4),
        "mean_abs_divergence": round(mean_div, 5),
        "mean_abs_curl": round(mean_curl, 5),
        "direction_coherence": round(coherence, 4),
        "motion_type_hint": hint,
    }


def save_edges(frame_bgr: np.ndarray, out_path: Path) -> None:
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 60, 160)
    cv2.imwrite(str(out_path), edges)


def track_trajectory(
    frames: list[np.ndarray], eff_fps: float, roi_str: str | None, out_csv: Path
) -> dict:
    """Export foreground object centroid via temporal-median background subtraction (optional ROI).

    Using the temporal median instead of frame 0 avoids the 'vacated hole' artifact that pulls
    the centroid halfway back toward the start position. If the object holds still for >50% of
    the clip, falls back to tracking the current-frame diff against frame_last (or frame 0)
    when median background swallows the object.
    """
    h, w = frames[0].shape[:2]
    if roi_str:
        rx, ry, rw, rh = [int(v) for v in roi_str.split(",")]
        rx = max(0, min(rx, w - 1))
        ry = max(0, min(ry, h - 1))
        rw = max(1, min(rw, w - rx))
        rh = max(1, min(rh, h - ry))
    else:
        rx, ry, rw, rh = 0, 0, w, h

    grays_roi = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)[ry : ry + rh, rx : rx + rw].astype(np.float32) for f in frames]
    # Sample up to 25 evenly spaced frames for a fast median background estimate
    bg_idxs = np.unique(np.linspace(0, len(grays_roi) - 1, min(25, len(grays_roi)), dtype=int))
    bg = np.median(np.stack([grays_roi[int(k)] for k in bg_idxs], axis=0), axis=0)

    # Check whether the object is visible above background on frame 0
    method = "median_bg"
    base_diff = np.abs(grays_roi[0] - bg)
    if float(np.sum(base_diff > 18.0)) < 25.0:
        # Object spent >50% of clip at rest position — use inter-frame motion leading centroid fallback
        method = "prev_frame_motion"

    rows = []
    prev_cx, prev_cy = rx + rw / 2.0, ry + rh / 2.0
    for i, gray in enumerate(grays_roi):
        if method == "median_bg":
            diff = np.abs(gray - bg)
        else:
            ref = grays_roi[i - 1] if i > 0 else grays_roi[0]
            diff = np.abs(gray - ref)
        mask = (diff > 18.0).astype(np.float32)
        mass = float(np.sum(mask))
        if mass > 25.0:
            ys, xs = np.nonzero(mask)
            cx = rx + float(np.mean(xs))
            cy = ry + float(np.mean(ys))
            prev_cx, prev_cy = cx, cy
        else:
            cx, cy = prev_cx, prev_cy
        rows.append((i, round(i / eff_fps, 5), round(cx, 3), round(cy, 3), round(mass, 1)))

    with out_csv.open("w", newline="", encoding="utf-8") as fp:
        writer = csv.writer(fp)
        writer.writerow(["frame", "t", "cx", "cy", "changed_pixels"])
        writer.writerows(rows)

    return {"roi": [rx, ry, rw, rh], "method": method, "csv": str(out_csv), "samples": len(rows)}


def check_frame_integrity(grays: list[np.ndarray], energies: np.ndarray) -> dict:
    """Lightweight input-quality gate (inspired by Abbas & Naser, TJER 2025).

    Flags duplicated frames (near-zero consecutive diff) and suspected VFI/blended frames
    (periodic local dips in Laplacian sharpness between sharper neighboring frames).
    Does NOT replace a trained CNN forensic detector — reports simple measurable heuristics honestly.
    """
    n = len(grays)
    if n < 4:
        return {"duplicate_frames": 0, "duplicate_ratio": 0.0, "suspected_vfi_frames": 0, "suspected_vfi_ratio": 0.0, "warning": None}

    dup_count = int(np.sum(energies < 0.05))
    dup_ratio = dup_count / max(len(energies), 1)

    sharpness = np.array([float(cv2.Laplacian(g, cv2.CV_32F).var()) for g in grays], dtype=np.float32)
    # Moving-frame sharpness dip: sharper neighbors on both sides by >12% while frame itself is moving
    vfi_sus = 0
    for i in range(1, n - 1):
        if energies[i - 1] > 0.4 and energies[i] > 0.4:
            neigh_mean = 0.5 * (sharpness[i - 1] + sharpness[i + 1])
            if neigh_mean > 1.0 and sharpness[i] < neigh_mean * 0.88:
                vfi_sus += 1
    vfi_ratio = vfi_sus / max(n - 2, 1)

    # Ignore normal "hold" stretches when warning about duplicates: only flag alternating/repeated during active clips
    active_dups = 0
    for i in range(1, len(energies) - 1):
        if energies[i] < 0.05 and (energies[i - 1] > 0.4 or energies[i + 1] > 0.4):
            active_dups += 1

    warnings = []
    if active_dups >= 3:
        warnings.append(f"{active_dups} duplicate frames inside active motion (possible low-fps clip padded to 60fps)")
    if vfi_ratio > 0.12:
        warnings.append(f"suspected blended/VFI frames ({vfi_ratio*100:.1f}% sharp-dip ratio) — verify curves on native source")

    return {
        "duplicate_frames": dup_count,
        "active_duplicate_frames": active_dups,
        "duplicate_ratio": round(float(dup_ratio), 4),
        "suspected_vfi_frames": vfi_sus,
        "suspected_vfi_ratio": round(float(vfi_ratio), 4),
        "method": "heuristic (near-zero diff + Laplacian sharpness dip; not a trained CNN)",
        "warning": "; ".join(warnings) if warnings else None,
    }


def detect_shot_cuts(frames: list[np.ndarray], eff_fps: float, corr_thresh: float = 0.72, luma_thresh: float = 28.0) -> dict:
    """Detect hard scene/shot cuts using HSV histogram correlation + mean luminance jump."""
    n = len(frames)
    if n < 2:
        return {"cuts": [], "shots": [{"shot": 1, "start_frame": 0, "end_frame": max(0, n - 1), "start_s": 0.0, "end_s": 0.0}]}

    hists = []
    lumas = []
    for f in frames:
        hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [32, 32], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        hists.append(hist)
        lumas.append(float(np.mean(hsv[..., 2])))

    cuts = []
    for i in range(1, n):
        corr = float(cv2.compareHist(hists[i - 1], hists[i], cv2.HISTCMP_CORREL))
        luma_jump = abs(lumas[i] - lumas[i - 1])
        if corr < corr_thresh or luma_jump > luma_thresh:
            # Debounce cuts closer than 6 frames
            if not cuts or (i - cuts[-1]["frame"]) >= 6:
                cuts.append({
                    "frame": i,
                    "t_s": round(i / eff_fps, 4),
                    "hist_corr": round(corr, 4),
                    "luma_jump": round(luma_jump, 2),
                })

    shots = []
    start = 0
    for idx, c in enumerate(cuts):
        shots.append({
            "shot": idx + 1,
            "start_frame": start,
            "end_frame": c["frame"] - 1,
            "start_s": round(start / eff_fps, 4),
            "end_s": round((c["frame"] - 1) / eff_fps, 4),
        })
        start = c["frame"]
    shots.append({
        "shot": len(cuts) + 1,
        "start_frame": start,
        "end_frame": n - 1,
        "start_s": round(start / eff_fps, 4),
        "end_s": round((n - 1) / eff_fps, 4),
    })
    return {"cuts": cuts, "shots": shots}


def estimate_camera_motion(frames: list[np.ndarray]) -> dict:
    """Separate global camera pan/zoom/rotation/perspective skew from local UI motion via ORB + RANSAC.

    Samples frames across the clip against the first frame (and peak span) to avoid mistaking
    a camera push-in or pan for an expanding/translating UI element.
    """
    n = len(frames)
    if n < 2:
        return {"camera_vs_ui_hint": "static_camera", "zoom_ratio": 1.0, "pan_px": [0.0, 0.0], "rotation_deg": 0.0, "perspective_skew": 0.0, "inlier_ratio": 0.0, "samples": 0}

    orb = cv2.ORB_create(nfeatures=800)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    g0 = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY)
    kp0, des0 = orb.detectAndCompute(g0, None)
    if des0 is None or len(kp0) < 8:
        return {"camera_vs_ui_hint": "insufficient_texture", "zoom_ratio": 1.0, "pan_px": [0.0, 0.0], "rotation_deg": 0.0, "perspective_skew": 0.0, "inlier_ratio": 0.0, "samples": 0}

    # Check up to 8 evenly spaced frames against frame 0
    idxs = np.unique(np.linspace(1, n - 1, min(8, n - 1), dtype=int))
    best_zoom = 1.0
    best_pan = [0.0, 0.0]
    best_rot = 0.0
    best_skew = 0.0
    best_inlier = 0.0
    valid_samples = 0

    for fi in idxs:
        gi = cv2.cvtColor(frames[int(fi)], cv2.COLOR_BGR2GRAY)
        kpi, desi = orb.detectAndCompute(gi, None)
        if desi is None or len(kpi) < 8:
            continue
        matches = bf.match(des0, desi)
        if len(matches) < 8:
            continue
        matches = sorted(matches, key=lambda m: m.distance)[:160]
        src = np.float32([kp0[m.queryIdx].pt for m in matches])
        dst = np.float32([kpi[m.trainIdx].pt for m in matches])

        M, inliers = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=3.0)
        if M is None or inliers is None:
            continue
        inlier_ratio = float(np.mean(inliers))
        if inlier_ratio < 0.35:
            continue
        valid_samples += 1

        sx = float(np.hypot(M[0, 0], M[1, 0]))
        sy = float(np.hypot(M[0, 1], M[1, 1]))
        zoom = 0.5 * (sx + sy)
        rot_deg = float(np.degrees(np.arctan2(M[1, 0], M[0, 0])))
        # Measure pan at the frame CENTER (not corner 0,0) so centered zooms report ~0 pan!
        h0, w0 = g0.shape[:2]
        fc = np.array([w0 * 0.5, h0 * 0.5, 1.0], dtype=np.float64)
        fc_dst = M @ fc
        tx, ty = float(fc_dst[0] - fc[0]), float(fc_dst[1] - fc[1])

        H, h_inl = cv2.findHomography(src, dst, cv2.RANSAC, 3.0)
        skew = 0.0
        if H is not None and h_inl is not None and abs(float(H[2, 2])) > 1e-6:
            skew = float(np.hypot(H[2, 0] / H[2, 2], H[2, 1] / H[2, 2]))

        if abs(zoom - 1.0) + np.hypot(tx, ty) / 500.0 >= abs(best_zoom - 1.0) + np.hypot(*best_pan) / 500.0:
            best_zoom = zoom
            best_pan = [tx, ty]
            best_rot = rot_deg
            best_skew = skew
            best_inlier = inlier_ratio

    pan_mag = float(np.hypot(*best_pan))
    zoom_delta = abs(best_zoom - 1.0)
    has_zoom = zoom_delta > 0.04 and best_inlier >= 0.55
    has_pan = pan_mag > 10.0 and best_inlier >= 0.55
    has_rot = abs(best_rot) > 2.5 and best_inlier >= 0.55

    if has_zoom and has_pan:
        hint = "camera_pan_and_zoom"
    elif has_zoom:
        hint = "camera_zoom"
    elif has_pan:
        hint = "camera_pan"
    elif has_rot:
        hint = "camera_tilt_or_roll"
    elif valid_samples == 0:
        hint = "local_ui_or_low_background_match"
    else:
        hint = "static_camera"

    return {
        "camera_vs_ui_hint": hint,
        "zoom_ratio": round(best_zoom, 4),
        "pan_px": [round(best_pan[0], 2), round(best_pan[1], 2)],
        "rotation_deg": round(best_rot, 3),
        "perspective_skew": round(best_skew, 6),
        "inlier_ratio": round(best_inlier, 4),
        "samples": valid_samples,
        "method": "ORB + RANSAC partial-affine & homography vs frame 0",
    }


def main() -> None:
    args = parse_args()
    out_dir = args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    frames, meta = load_frames(args.video, args.stride, args.max_frames)
    eff_fps = meta["effective_fps"]

    grays = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32) for f in frames]
    energies = []
    energies_3f = []
    heat_acc = np.zeros_like(grays[0], dtype=np.float32)
    heat_3f_acc = np.zeros_like(grays[0], dtype=np.float32)

    for i in range(1, len(grays)):
        diff = np.abs(grays[i] - grays[i - 1])
        energies.append(float(np.mean(diff)))
        heat_acc += diff

    # Three-frame differencing (Biswas et al., 2023): suppresses ghost / vacated-hole trails
    for i in range(1, len(grays) - 1):
        d_prev = np.abs(grays[i] - grays[i - 1])
        d_next = np.abs(grays[i + 1] - grays[i])
        d3 = np.minimum(d_prev, d_next)
        energies_3f.append(float(np.mean(d3)))
        heat_3f_acc += d3

    energies_arr = np.array(energies, dtype=np.float32)
    energies_3f_arr = np.array(energies_3f, dtype=np.float32)
    residual_arr = np.abs(np.diff(energies_arr, prepend=energies_arr[0])) if energies_arr.size else np.array([])
    peak_idx = int(np.argmax(energies_arr)) + 1 if energies_arr.size else 0

    phases = detect_phases(energies_arr, eff_fps)
    integrity = check_frame_integrity(grays, energies_arr)
    shots_info = detect_shot_cuts(frames, eff_fps)
    camera_info = estimate_camera_motion(frames)

    # Save energy CSV
    with (out_dir / "motion_energy.csv").open("w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp)
        w.writerow(["frame", "t", "energy", "residual"])
        for i in range(len(energies_arr)):
            w.writerow([i + 1, round((i + 1) / eff_fps, 5), round(float(energies_arr[i]), 5), round(float(residual_arr[i]), 5)])

    # Save 2-frame and 3-frame motion heat maps
    heat_norm = np.clip(heat_acc / max(float(np.percentile(heat_acc, 99.5)), 1e-3), 0.0, 1.0)
    heat_color = cv2.applyColorMap((heat_norm * 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
    cv2.imwrite(str(out_dir / "motion_heat.png"), heat_color)

    heat3_norm = np.clip(heat_3f_acc / max(float(np.percentile(heat_3f_acc, 99.5)), 1e-3), 0.0, 1.0)
    heat3_color = cv2.applyColorMap((heat3_norm * 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
    cv2.imwrite(str(out_dir / "motion_heat_3frame.png"), heat3_color)

    # Save kymographs, optical flow field physics, edges, contact sheet
    save_kymographs(frames, out_dir, args.slice_x, args.slice_y)
    flow_stats = (
        save_flow_preview(frames[peak_idx - 1], frames[peak_idx], out_dir)
        if peak_idx >= 1
        else {}
    )
    save_edges(frames[0], out_dir / "edges_start.png")
    save_edges(frames[peak_idx], out_dir / "edges_peak.png")
    save_edges(frames[-1], out_dir / "edges_end.png")
    save_contact_sheet(frames, eff_fps, out_dir / "contact_sheet.png", args.grid)

    traj_info = track_trajectory(frames, eff_fps, args.roi, out_dir / "trajectory.csv")

    telemetry = {
        **meta,
        "peak_motion_frame": peak_idx,
        "peak_motion_s": round(peak_idx / eff_fps, 4),
        "peak_energy": round(float(np.max(energies_arr)), 5) if energies_arr.size else 0.0,
        "mean_energy": round(float(np.mean(energies_arr)), 5) if energies_arr.size else 0.0,
        "mean_3frame_energy": round(float(np.mean(energies_3f_arr)), 5) if energies_3f_arr.size else 0.0,
        "frame_integrity": integrity,
        "camera_motion": camera_info,
        "shot_analysis": shots_info,
        "flow_field": flow_stats,
        "phases": phases,
        "trajectory": traj_info,
        "outputs": [
            "motion_energy.csv",
            "motion_heat.png",
            "motion_heat_3frame.png",
            "kymograph_yt.png",
            "kymograph_xt.png",
            "flow_peak.png",
            "flow_divergence.png",
            "flow_curl.png",
            "edges_start.png",
            "edges_peak.png",
            "edges_end.png",
            "contact_sheet.png",
            "trajectory.csv",
        ],
    }
    (out_dir / "telemetry.json").write_text(json.dumps(telemetry, indent=2), encoding="utf-8")

    print(f"Analyzed {meta['frames_analyzed']} frames ({meta['duration_s']:.3f}s @ {eff_fps:.2f} fps)")
    print(f"Peak motion at frame {peak_idx} ({peak_idx / eff_fps:.3f}s), {len(phases)} phases detected")
    print(f"Outputs written to: {out_dir}")


if __name__ == "__main__":
    main()
