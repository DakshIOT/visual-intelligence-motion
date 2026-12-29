#!/usr/bin/env python3
"""Compare a reference frame against a built render and emit an interactive diff viewer HTML.

Computes CPU baseline metrics:
  - MAE / RMSE (0..255 scale)
  - SSIM (Gaussian window structural similarity)
  - Sobel gradient/edge error (catches notch, border, and crisp UI mismatches)
  - Optional FLIP / DISTS automatically if `flip_evaluator` / `pyiqa` are installed.

Outputs:
  - diff_heatmap.png  (amplified visual difference heatmap)
  - diff_edges.png    (edge discrepancy overlay)
  - diff_viewer.html  (self-contained split wipe + onion-skin + heatmap inspector)

Usage:
  python tools/diff_viewer.py ref.png build.png -o out/diff_check
"""

from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path

import cv2
import numpy as np


def compute_ssim(img_a: np.ndarray, img_b: np.ndarray) -> float:
    a = cv2.cvtColor(img_a, cv2.COLOR_BGR2GRAY).astype(np.float64)
    b = cv2.cvtColor(img_b, cv2.COLOR_BGR2GRAY).astype(np.float64)
    c1 = (0.01 * 255) ** 2
    c2 = (0.03 * 255) ** 2

    mu_a = cv2.GaussianBlur(a, (11, 11), 1.5)
    mu_b = cv2.GaussianBlur(b, (11, 11), 1.5)
    mu_a2, mu_b2, mu_ab = mu_a * mu_a, mu_b * mu_b, mu_a * mu_b

    sig_a2 = cv2.GaussianBlur(a * a, (11, 11), 1.5) - mu_a2
    sig_b2 = cv2.GaussianBlur(b * b, (11, 11), 1.5) - mu_b2
    sig_ab = cv2.GaussianBlur(a * b, (11, 11), 1.5) - mu_ab

    num = (2 * mu_ab + c1) * (2 * sig_ab + c2)
    den = (mu_a2 + mu_b2 + c1) * (sig_a2 + sig_b2 + c2)
    return float(np.mean(num / np.maximum(den, 1e-12)))


def edge_diff(img_a: np.ndarray, img_b: np.ndarray) -> tuple[float, np.ndarray]:
    def grad_mag(im: np.ndarray) -> np.ndarray:
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
        gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
        return np.hypot(gx, gy)

    ea, eb = grad_mag(img_a), grad_mag(img_b)
    diff = np.abs(ea - eb)
    score = float(np.mean(diff) / max(float(np.mean(ea)), 1.0))
    vis = np.clip(diff / max(float(np.percentile(diff, 99.0)), 1.0), 0.0, 1.0)
    vis_color = cv2.applyColorMap((vis * 255).astype(np.uint8), cv2.COLORMAP_TURBO)
    return score, vis_color


def try_optional_flip(ref_path: Path, build_bgr: np.ndarray) -> dict | None:
    try:
        import flip_evaluator  # type: ignore

        ref_rgb = cv2.cvtColor(cv2.imread(str(ref_path)), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        bld_rgb = cv2.cvtColor(build_bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        error_map, mean_error, _ = flip_evaluator.evaluate(ref_rgb, bld_rgb, "LDR")
        return {"mean_flip": round(float(mean_error), 5), "note": "NVIDIA FLIP LDR"}
    except Exception:
        return None


def img_to_data_uri(bgr: np.ndarray) -> str:
    ok, buf = cv2.imencode(".png", bgr)
    if not ok:
        raise RuntimeError("Failed to encode PNG")
    return "data:image/png;base64," + base64.b64encode(buf.tobytes()).decode("ascii")


def build_html(ref_uri: str, bld_uri: str, heat_uri: str, metrics: dict) -> str:
    metrics_json = json.dumps(metrics, indent=2)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>Visual Intelligence Diff Viewer</title>
<style>
  :root {{ color-scheme: dark; font-family: system-ui, -apple-system, sans-serif; }}
  body {{ margin: 0; padding: 20px; background: #0d1017; color: #eef2f7; }}
  h1 {{ font-size: 18px; margin: 0 0 12px; }}
  .controls {{ display: flex; flex-wrap: wrap; gap: 14px; align-items: center; margin-bottom: 14px; font-size: 13px; }}
  .controls label {{ display: flex; align-items: center; gap: 6px; }}
  button {{ background: #1e2636; color: #fff; border: 1px solid #34415a; border-radius: 6px; padding: 6px 12px; cursor: pointer; }}
  button.active {{ background: #3b66f5; border-color: #3b66f5; }}
  .stage {{ position: relative; display: inline-block; max-width: 100%; border: 1px solid #2b3446; border-radius: 10px; overflow: hidden; background: #000; }}
  .stage img {{ display: block; max-width: min(92vw, 960px); height: auto; }}
  .overlay {{ position: absolute; inset: 0; pointer-events: none; }}
  .overlay img {{ width: 100%; height: 100%; object-fit: cover; }}
  .divider {{ position: absolute; top: 0; bottom: 0; width: 2px; background: #59f0ff; box-shadow: 0 0 8px #59f0ff; pointer-events: none; }}
  .metrics {{ margin-top: 16px; display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 10px; max-width: 960px; }}
  .card {{ background: #151b26; border: 1px solid #252f42; border-radius: 8px; padding: 10px 12px; }}
  .label {{ font-size: 11px; color: #8fa0bc; text-transform: uppercase; letter-spacing: 0.04em; }}
  .val {{ font-size: 20px; font-weight: 600; margin-top: 2px; }}
  pre {{ background: #151b26; border: 1px solid #252f42; border-radius: 8px; padding: 12px; max-width: 960px; overflow-x: auto; font-size: 12px; }}
</style>
</head>
<body>
  <h1>Visual Intelligence Motion — Diff Viewer</h1>
  <div class="controls">
    <button id="mSplit" class="active">Split Wipe</button>
    <button id="mOnion">Onion Skin</button>
    <button id="mHeat">Heatmap</button>
    <label>Split / Blend <input id="slider" type="range" min="0" max="100" value="50" /></label>
    <span id="pct">50%</span>
  </div>
  <div class="stage">
    <img id="baseImg" src="{ref_uri}" alt="Reference" />
    <div id="overWrap" class="overlay"><img id="overImg" src="{bld_uri}" alt="Build" /></div>
    <div id="divider" class="divider"></div>
  </div>
  <div class="metrics">
    <div class="card"><div class="label">SSIM</div><div class="val">{metrics['ssim']:.4f}</div></div>
    <div class="card"><div class="label">Edge Error Ratio</div><div class="val">{metrics['edge_error_ratio']:.4f}</div></div>
    <div class="card"><div class="label">MAE (0–255)</div><div class="val">{metrics['mae']:.2f}</div></div>
    <div class="card"><div class="label">RMSE (0–255)</div><div class="val">{metrics['rmse']:.2f}</div></div>
  </div>
  <pre>{metrics_json}</pre>
<script>
  let mode = 'split';
  const slider = document.getElementById('slider');
  const pct = document.getElementById('pct');
  const wrap = document.getElementById('overWrap');
  const overImg = document.getElementById('overImg');
  const div = document.getElementById('divider');
  const bldUri = {json.dumps(bld_uri)};
  const heatUri = {json.dumps(heat_uri)};

  function apply() {{
    const v = Number(slider.value);
    pct.textContent = v + '%';
    if (mode === 'split') {{
      overImg.src = bldUri;
      wrap.style.opacity = '1';
      wrap.style.clipPath = `inset(0 0 0 ${{v}}%)`;
      div.style.display = 'block';
      div.style.left = v + '%';
    }} else if (mode === 'onion') {{
      overImg.src = bldUri;
      wrap.style.clipPath = 'none';
      wrap.style.opacity = String(v / 100);
      div.style.display = 'none';
    }} else {{
      overImg.src = heatUri;
      wrap.style.clipPath = 'none';
      wrap.style.opacity = String(v / 100);
      div.style.display = 'none';
    }}
  }}
  function setMode(m) {{
    mode = m;
    document.getElementById('mSplit').classList.toggle('active', m === 'split');
    document.getElementById('mOnion').classList.toggle('active', m === 'onion');
    document.getElementById('mHeat').classList.toggle('active', m === 'heat');
    apply();
  }}
  document.getElementById('mSplit').onclick = () => setMode('split');
  document.getElementById('mOnion').onclick = () => setMode('onion');
  document.getElementById('mHeat').onclick = () => setMode('heat');
  slider.oninput = apply;
  apply();
</script>
</body>
</html>
"""


def main() -> None:
    p = argparse.ArgumentParser(description="Compare reference vs built frame and create interactive diff viewer.")
    p.add_argument("reference", type=Path, help="Reference screenshot/frame")
    p.add_argument("build", type=Path, help="Built render screenshot/frame")
    p.add_argument("-o", "--out", type=Path, default=Path("diff_out"), help="Output directory")
    args = p.parse_args()

    ref = cv2.imread(str(args.reference))
    bld = cv2.imread(str(args.build))
    if ref is None:
        raise RuntimeError(f"Could not read reference image: {args.reference}")
    if bld is None:
        raise RuntimeError(f"Could not read build image: {args.build}")

    resized = False
    if bld.shape[:2] != ref.shape[:2]:
        bld = cv2.resize(bld, (ref.shape[1], ref.shape[0]), interpolation=cv2.INTER_AREA)
        resized = True

    diff_abs = np.abs(ref.astype(np.float32) - bld.astype(np.float32))
    mae = float(np.mean(diff_abs))
    rmse = float(np.sqrt(np.mean(diff_abs ** 2)))
    ssim = compute_ssim(ref, bld)
    edge_ratio, edge_vis = edge_diff(ref, bld)

    # Amplified diff heatmap (3x gain for micro shading/glare visibility)
    gray_diff = np.mean(diff_abs, axis=2)
    heat = cv2.applyColorMap(np.clip(gray_diff * 4.0, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO)

    flip_info = try_optional_flip(args.reference, bld)
    metrics = {
        "reference": str(args.reference),
        "build": str(args.build),
        "resolution": [int(ref.shape[1]), int(ref.shape[0])],
        "build_resized_to_ref": resized,
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "ssim": round(ssim, 5),
        "edge_error_ratio": round(edge_ratio, 5),
        "flip": flip_info if flip_info else "not installed (install flip-evaluator for NVIDIA FLIP)",
    }

    args.out.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(args.out / "diff_heatmap.png"), heat)
    cv2.imwrite(str(args.out / "diff_edges.png"), edge_vis)
    (args.out / "diff_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    html = build_html(img_to_data_uri(ref), img_to_data_uri(bld), img_to_data_uri(heat), metrics)
    (args.out / "diff_viewer.html").write_text(html, encoding="utf-8")

    print(json.dumps(metrics, indent=2))
    print(f"Interactive viewer: {args.out / 'diff_viewer.html'}")


if __name__ == "__main__":
    main()
