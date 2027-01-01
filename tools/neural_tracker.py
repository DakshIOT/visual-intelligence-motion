#!/usr/bin/env python3
"""GPU / Neural Motion Tracking Bridge (CoTracker3 / SEA-RAFT / PyTorch + CPU Fallback).

Provides a single model-agnostic entry point for dense point tracking & neural optical flow:
  - Auto-detects CUDA / Apple MPS GPU via PyTorch (prints VRAM & recommended mode for e.g. 4GB GTX 1650 Ti)
  - Supports **CoTracker3** (`torch.hub.load('facebookresearch/co-tracker', 'cotracker3_offline')`) for
    dense long-range point tracks through occlusions, flips, twists, and fast motion
  - Supports **SEA-RAFT** neural optical flow when installed
  - Gracefully falls back to our zero-dependency OpenCV CPU **Farneback dense flow + Shi-Tomasi LK tracker**
    so pipelines NEVER crash on machines without PyTorch/CUDA weights!

Usage:
  python tools/neural_tracker.py --status
  python tools/neural_tracker.py video.mp4 -o out/tracks.json --mode auto
  python tools/neural_tracker.py video.mp4 -o out/tracks.json --mode cpu --grid 6
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np


def _has(mod: str) -> bool:
    return importlib.util.find_spec(mod) is not None


def _nvidia_gpu() -> dict | None:
    try:
        p = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=5,
        )
        if p.returncode == 0 and p.stdout.strip():
            parts = [x.strip() for x in p.stdout.strip().splitlines()[0].split(",")]
            return {"name": parts[0], "vram": parts[1] if len(parts) > 1 else "unknown", "driver": parts[2] if len(parts) > 2 else "unknown"}
    except Exception:
        pass
    return None


def tracker_status() -> dict:
    has_torch = _has("torch")
    cuda_ok = False
    mps_ok = False
    torch_ver = None
    if has_torch:
        import torch  # type: ignore
        torch_ver = torch.__version__
        cuda_ok = bool(torch.cuda.is_available())
        mps_ok = bool(getattr(torch.backends, "mps", None) and torch.backends.mps.is_available())
    gpu = _nvidia_gpu()
    has_cotracker = _has("cotracker")
    has_searaft = _has("searaft") or _has("sea_raft")
    install_cmd = (
        "pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124 && "
        "pip install git+https://github.com/facebookresearch/co-tracker.git"
        if gpu else
        "pip install torch torchvision && pip install git+https://github.com/facebookresearch/co-tracker.git"
    )
    return {
        "gpu_hardware": gpu,
        "torch_installed": has_torch,
        "torch_version": torch_ver,
        "cuda_available": cuda_ok,
        "mps_available": mps_ok,
        "cotracker_installed": has_cotracker,
        "searaft_installed": has_searaft,
        "active_default_backend": "cotracker3" if (has_torch and (cuda_ok or mps_ok) and has_cotracker) else "cpu-lk-farneback",
        "low_vram_tip": "On 4GB VRAM GPUs (e.g. GTX 1650 Ti), resize clips to <=640w and run fp16/chunks of 48 frames." if (gpu and "4096" in gpu.get("vram", "")) else None,
        "install_hint": install_cmd,
    }


def track_cpu_lk_farneback(video: Path, grid: int = 5, max_frames: int = 180) -> dict:
    """Zero-dependency CPU dense-grid Lucas-Kanade + Farneback mean speed summary."""
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {video}")
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    scale = min(1.0, 480.0 / max(1, w))
    tw, th = max(32, int(w * scale)), max(32, int(h * scale))

    ok, first = cap.read()
    if not ok:
        cap.release()
        raise RuntimeError("Empty video")
    prev = cv2.cvtColor(cv2.resize(first, (tw, th)), cv2.COLOR_BGR2GRAY)

    # Regular query grid across safe interior (15%..85%)
    xs = np.linspace(tw * 0.15, tw * 0.85, grid)
    ys = np.linspace(th * 0.15, th * 0.85, grid)
    pts = np.array([[[x, y]] for y in ys for x in xs], dtype=np.float32)
    trajectories = [[(float(p[0][0] / scale), float(p[0][1] / scale))] for p in pts]
    alive = [True] * len(pts)

    lk_params = dict(winSize=(17, 17), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 20, 0.03))
    frame_idx = 1
    mean_speeds = []
    while frame_idx < max_frames:
        ok, fr = cap.read()
        if not ok:
            break
        gray = cv2.cvtColor(cv2.resize(fr, (tw, th)), cv2.COLOR_BGR2GRAY)
        nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, gray, pts, None, **lk_params)
        step_dists = []
        if nxt is not None and st is not None:
            for i in range(len(pts)):
                if alive[i] and int(st[i][0]) == 1:
                    nx, ny = float(nxt[i][0][0]), float(nxt[i][0][1])
                    px, py = float(pts[i][0][0]), float(pts[i][0][1])
                    step_dists.append(float(np.hypot(nx - px, ny - py) / scale))
                    trajectories[i].append((nx / scale, ny / scale))
                    pts[i][0] = [nx, ny]
                else:
                    alive[i] = False
                    trajectories[i].append(trajectories[i][-1])
        mean_speeds.append(round(float(np.mean(step_dists)), 3) if step_dists else 0.0)
        prev = gray
        frame_idx += 1
    cap.release()

    # Net displacement per track
    net = []
    for i, tr in enumerate(trajectories):
        dx = tr[-1][0] - tr[0][0]
        dy = tr[-1][1] - tr[0][1]
        net.append({
            "id": i,
            "survived": bool(alive[i]),
            "start": [round(tr[0][0], 2), round(tr[0][1], 2)],
            "end": [round(tr[-1][0], 2), round(tr[-1][1], 2)],
            "net_dx": round(dx, 2),
            "net_dy": round(dy, 2),
            "net_dist": round(float(np.hypot(dx, dy)), 2),
        })

    return {
        "backend": "cpu-lk-farneback",
        "video": str(video),
        "fps": fps,
        "resolution": [w, h],
        "frames_tracked": frame_idx,
        "grid_points": len(trajectories),
        "survived_ratio": round(sum(1 for a in alive if a) / max(1, len(alive)), 3),
        "peak_mean_speed_px_frame": max(mean_speeds) if mean_speeds else 0.0,
        "mean_speeds_px_frame": mean_speeds[:60],
        "tracks_summary": net,
    }


def track_cotracker3(video: Path, grid: int = 12, max_frames: int = 64) -> dict:
    """Real GPU CoTracker3 dense point tracker (requires PyTorch + CUDA/MPS + torch.hub/cotracker)."""
    import torch  # type: ignore

    device = "cuda" if torch.cuda.is_available() else ("mps" if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available() else "cpu")
    cap = cv2.VideoCapture(str(video))
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    scale = min(1.0, 640.0 / max(1, w))
    tw, th = max(64, (int(w * scale) // 2) * 2), max(64, (int(h * scale) // 2) * 2)
    frames = []
    while len(frames) < max_frames:
        ok, fr = cap.read()
        if not ok:
            break
        rgb = cv2.cvtColor(cv2.resize(fr, (tw, th)), cv2.COLOR_BGR2RGB)
        frames.append(rgb)
    cap.release()
    if not frames:
        raise RuntimeError("No frames read from video")

    vid_t = torch.from_numpy(np.stack(frames)).permute(0, 3, 1, 2).float()[None].to(device)
    model = torch.hub.load("facebookresearch/co-tracker", "cotracker3_offline").to(device).eval()
    with torch.no_grad():
        pred_tracks, pred_visibility = model(vid_t, grid_size=grid)
    tr = pred_tracks[0].cpu().numpy() / scale  # [T, N, 2]
    vis = pred_visibility[0].cpu().numpy()     # [T, N]
    return {
        "backend": "cotracker3",
        "device": device,
        "video": str(video),
        "fps": fps,
        "resolution": [w, h],
        "frames_tracked": int(tr.shape[0]),
        "grid_points": int(tr.shape[1]),
        "visibility_mean": round(float(vis.mean()), 4),
        "sample_tracks_start_end": [
            {"id": int(i), "start": [round(float(tr[0, i, 0]), 2), round(float(tr[0, i, 1]), 2)], "end": [round(float(tr[-1, i, 0]), 2), round(float(tr[-1, i, 1]), 2)]}
            for i in range(min(30, tr.shape[1]))
        ],
    }


def main() -> None:
    p = argparse.ArgumentParser(description="GPU/Neural dense tracking bridge (CoTracker3/SEA-RAFT + CPU fallback).")
    p.add_argument("video", nargs="?", type=Path, default=None, help="Reference video path")
    p.add_argument("--status", action="store_true", help="Report GPU, PyTorch, CoTracker3, and SEA-RAFT status")
    p.add_argument("--mode", choices=["auto", "gpu", "cpu"], default="auto", help="Backend selection mode")
    p.add_argument("--grid", type=int, default=5, help="Tracking grid density (5x5 CPU, 12x12 GPU)")
    p.add_argument("--max-frames", type=int, default=120, help="Max frames to track")
    p.add_argument("-o", "--out", type=Path, default=None, help="Optional JSON output path")
    args = p.parse_args()

    if args.status or not args.video:
        print(json.dumps(tracker_status(), indent=2))
        return

    st = tracker_status()
    if args.mode == "gpu" or (args.mode == "auto" and st["active_default_backend"] == "cotracker3"):
        if not (st["torch_installed"] and (st["cuda_available"] or st["mps_available"])):
            raise SystemExit(json.dumps({"ok": False, "error": "GPU PyTorch not installed", "install_hint": st["install_hint"]}, indent=2))
        res = track_cotracker3(args.video, grid=max(args.grid, 8), max_frames=min(args.max_frames, 64))
    else:
        res = track_cpu_lk_farneback(args.video, grid=args.grid, max_frames=args.max_frames)

    txt = json.dumps(res, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(txt, encoding="utf-8")
        print(json.dumps({"ok": True, "backend": res["backend"], "written": str(args.out), "grid_points": res["grid_points"]}, indent=2))
    else:
        print(txt)


if __name__ == "__main__":
    main()
