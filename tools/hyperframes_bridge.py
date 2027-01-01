#!/usr/bin/env python3
"""HTML -> MP4 Video Render Bridge (HyperFrames Apache-2.0 external CLI + local ffmpeg fallback).

Lets Visual Intelligence Motion export live HTML / CSS / Canvas2D / Three.js demos into crisp
MP4 videos for side-by-side comparison against reference clips or sharing on social/decks!
  - Uses external `npx -y hyperframes` when available (`Apache-2.0`, zero source vendored!)
  - Also supports local **image-sequence -> MP4** assembly via `ffmpeg` (`--encode-frames <dir>`)

Usage:
  python tools/hyperframes_bridge.py --status
  python tools/hyperframes_bridge.py --encode-frames out/frames -o out/demo.mp4 --fps 60
  python tools/hyperframes_bridge.py --render path/to/index.html -o out/demo.mp4
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path


def bridge_status() -> dict:
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    ffmpeg = shutil.which("ffmpeg")
    return {
        "npx_available": bool(npx),
        "ffmpeg_available": bool(ffmpeg),
        "external_cli": "npx -y hyperframes",
        "license": "Apache-2.0 (external CLI only — zero source vendored)",
        "repo": "https://github.com/heygen-com/hyperframes",
        "fallback": "ffmpeg image-sequence -> H.264 MP4 encoder" if ffmpeg else "missing ffmpeg",
    }


def encode_frames_to_mp4(frames_dir: Path, out_mp4: Path, fps: int = 60, pattern: str = "frame_%04d.png") -> dict:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"ok": False, "error": "ffmpeg not found on PATH"}
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg, "-y",
        "-framerate", str(fps),
        "-i", str(frames_dir / pattern),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
        str(out_mp4),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return {
        "ok": proc.returncode == 0 and out_mp4.exists(),
        "engine": "ffmpeg-libx264",
        "out": str(out_mp4),
        "bytes": out_mp4.stat().st_size if out_mp4.exists() else 0,
        "stderr": "" if proc.returncode == 0 else proc.stderr.strip()[:400],
    }


def render_with_hyperframes(input_path: Path, out_mp4: Path, timeout_s: int = 120) -> dict:
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    if not npx:
        return {"ok": False, "error": "npx not available"}
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [npx, "-y", "hyperframes", "render", str(input_path), "-o", str(out_mp4)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"hyperframes timed out after {timeout_s}s"}
    return {
        "ok": proc.returncode == 0 and out_mp4.exists(),
        "engine": "hyperframes-cli",
        "out": str(out_mp4),
        "stdout": proc.stdout.strip()[:400],
        "stderr": proc.stderr.strip()[:400],
    }


def main() -> None:
    p = argparse.ArgumentParser(description="HTML->MP4 bridge (HyperFrames Apache-2.0 CLI + ffmpeg fallback).")
    p.add_argument("--status", action="store_true", help="Check npx/hyperframes & ffmpeg availability")
    p.add_argument("--render", type=Path, default=None, help="Render HTML project via external HyperFrames CLI")
    p.add_argument("--encode-frames", type=Path, default=None, help="Encode PNG frame sequence via ffmpeg")
    p.add_argument("--pattern", type=str, default="frame_%04d.png", help="Frame filename pattern for --encode-frames")
    p.add_argument("--fps", type=int, default=60, help="Target FPS for MP4 output")
    p.add_argument("-o", "--out", type=Path, default=Path("out/render.mp4"), help="Output MP4 path")
    args = p.parse_args()

    if args.encode_frames:
        res = encode_frames_to_mp4(args.encode_frames, args.out, args.fps, args.pattern)
    elif args.render:
        res = render_with_hyperframes(args.render, args.out)
    else:
        print(json.dumps(bridge_status(), indent=2))
        return

    print(json.dumps(res, indent=2))
    if not res["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
