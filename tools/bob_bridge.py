#!/usr/bin/env python3
"""MIT Bridge for Bob v2.0 (https://github.com/bndrwe/bob) — Headless 3D Modeling, Physics & Path Tracer.

Calls the external `bob` / `bob.exe` single-file binary (zero dependencies, MIT license).
Used by Visual Intelligence Motion to:
  1. Generate crisp transparent RGBA 3D props/mascots/glass/metal sprites (`render(transparent=true)`)
     with zero background-cutout halos (complementing image models!).
  2. Export static or animated `.glb` assets (rigid-body `drop`, `hinge`, `cloth`, `soft`, `morph`)
     straight into Three.js / React Three Fiber web apps.
  3. Pull concise progressive-disclosure specs (`bob spec <topics>`) on demand.

Usage:
  python tools/bob_bridge.py --status
  python tools/bob_bridge.py --spec anim physics
  python tools/bob_bridge.py --template glass_orb -o orb.pipe
  python tools/bob_bridge.py --eval orb.pipe --out orb.glb --render orb.png --fast
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

INSTALL_HINT_WIN = 'irm https://raw.githubusercontent.com/bndrwe/bob/main/tools/install.ps1 | iex'
INSTALL_HINT_UNIX = 'curl -fsSL https://raw.githubusercontent.com/bndrwe/bob/main/tools/install.sh | sh'

TEMPLATES: dict[str, str] = {
    "glass_orb": """# Transparent RGBA 3D glossy glass sphere prop (zero cutout halo!)
orb = sphere(0.45, segs=64) | mat("glass", color="#58d5ff", roughness=0.05)
core = sphere(0.20, segs=48) | mat("neon", color="#ff64c8", emission=2.2)
camera((0, -1.65, 0.28), (0, 0, 0), fov=36)
light("area", at=(-1.5, -1.2, 2.2), look=(0, 0, 0), power=260, size=1.4)
light("area", at=(1.8, -0.8, 1.0), look=(0, 0, 0), power=140, size=1.2)
render(size=(768, 768), spp=48, transparent=true)
""",
    "metal_card": """# Rounded metallic card slab for transparent sprite or Three.js GLB export
card = box(0.64, 0.024, 0.90) | bevel(all, 0.012, segs=4) | mat("brushed_steel", metallic=1, roughness=0.22)
camera((0.8, -1.9, 0.45), (0, 0, 0), fov=34)
light("area", at=(-1.8, -2.0, 2.4), look=(0, 0, 0), power=320, size=2.0)
render(size=(768, 768), spp=48, transparent=true)
""",
    "physics_drop": """# Rigid-body bounce/settle reference clip & animated GLB
render(frames=60, fps=30, shutter=0.4)
ball = sphere(0.22, z0=1.2, segs=48) | mat("plastic", color="#ff5c8a", roughness=0.18) | drop(bounce=0.58, friction=0.4)
slab = box(1.8, 1.8, 0.08, z0=-0.08) | mat("ceramic", color="#f2f0e8", roughness=0.45)
camera((2.6, -2.8, 1.7), (0, 0, 0.45), fov=36)
light("area", at=(-2.4, -2.6, 3.8), look=(0, 0, 0.4), power=520, size=2.5)
""",
    "soft_jelly": """# Soft-body squash-and-spring cube (great reference for elastic feel!)
render(frames=60, fps=30)
jelly = box(0.45, 0.45, 0.45, z0=0.85) | bevel(all, 0.08, segs=5) | mat("plastic", color="#c6ff4a", roughness=0.12) | soft(stiffness=0.18)
slab = box(1.6, 1.6, 0.08, z0=-0.08) | mat("ceramic", color="#ecebe2")
camera((2.1, -2.3, 1.3), (0, 0, 0.35), fov=36)
light("area", at=(-2.0, -2.2, 3.2), look=(0, 0, 0.3), power=420, size=2.0)
""",
    "studio_prop": """# Photoreal studio room product shot preset
prop = box(0.55, 0.55, 0.55, z0=0) | bevel(all, 0.07, segs=6) | mat("ceramic", color="#2034ec", roughness=0.18)
photo()
render(size=(960, 720), spp=64)
""",
}


def find_bob() -> str | None:
    env = os.environ.get("BOB_BIN")
    if env and Path(env).exists():
        return str(Path(env))
    for name in ("bob", "bob.exe"):
        found = shutil.which(name)
        if found:
            return found
    for cand in (
        Path.home() / ".local" / "bin" / "bob.exe",
        Path.home() / ".local" / "bin" / "bob",
    ):
        if cand.exists():
            return str(cand)
    return None


def find_companion(name: str) -> str | None:
    found = shutil.which(name) or shutil.which(name + ".exe")
    if found:
        return found
    for cand in (Path.home() / ".local" / "bin" / f"{name}.exe", Path.home() / ".local" / "bin" / name):
        if cand.exists():
            return str(cand)
    return None


def bob_status() -> dict:
    bob = find_bob()
    info = {
        "installed": bool(bob),
        "path": bob,
        "version": None,
        "bob_gpu": find_companion("bob-gpu"),
        "bob_fbx": find_companion("bob-fbx"),
        "license": "MIT",
        "repo": "https://github.com/bndrwe/bob",
        "install_hint": INSTALL_HINT_WIN if os.name == "nt" else INSTALL_HINT_UNIX,
        "templates": sorted(TEMPLATES.keys()),
    }
    if bob:
        proc = subprocess.run([bob, "--version"], capture_output=True, text=True)
        if proc.returncode == 0:
            info["version"] = proc.stdout.strip().splitlines()[0]
    return info


def run_spec(topics: list[str]) -> dict:
    bob = find_bob()
    if not bob:
        return {"ok": False, "error": "bob not installed", "install_hint": bob_status()["install_hint"]}
    cmd = [bob, "spec"] + topics
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return {"ok": proc.returncode == 0, "stdout": proc.stdout, "stderr": proc.stderr}


def run_eval(
    script_path: Path,
    out_model: Path | None = None,
    render_path: Path | None = None,
    fast: bool = False,
    preview: bool = False,
    size: str | None = None,
    variant: str | None = None,
) -> dict:
    bob = find_bob()
    if not bob:
        return {"ok": False, "error": "bob not installed", "install_hint": bob_status()["install_hint"]}
    cmd = [bob, "eval", "--json"]
    if fast:
        cmd.append("--fast")
    if preview:
        cmd.append("--preview")
    if size:
        cmd += ["--size", size]
    if variant:
        cmd += ["--variant", variant]
    if out_model:
        out_model.parent.mkdir(parents=True, exist_ok=True)
        if out_model.suffix.lower() == ".glb":
            cmd.append("--scene")
        cmd += ["--out", str(out_model)]
    if render_path:
        render_path.parent.mkdir(parents=True, exist_ok=True)
        cmd += ["--render", str(render_path)]
    cmd.append(str(script_path))
    proc = subprocess.run(cmd, capture_output=True, text=True)
    parsed = None
    if proc.stdout.strip().startswith("{"):
        try:
            parsed = json.loads(proc.stdout)
        except json.JSONDecodeError:
            parsed = None
    return {
        "ok": proc.returncode == 0,
        "returncode": proc.returncode,
        "cmd": cmd,
        "report": parsed,
        "stdout": None if parsed is not None else proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def main() -> None:
    p = argparse.ArgumentParser(description="MIT wrapper for Bob v2.0 3D modeling, physics & rendering.")
    p.add_argument("--status", action="store_true", help="Check whether bob / bob-gpu / bob-fbx are installed")
    p.add_argument("--spec", nargs="*", default=None, help="Fetch compact Bob spec topics (e.g. anim physics rig)")
    p.add_argument("--template", choices=sorted(TEMPLATES.keys()), default=None, help="Emit a verified .pipe starter template")
    p.add_argument("-o", "--output", type=Path, default=None, help="Write template script to path")
    p.add_argument("--eval", type=Path, default=None, help="Evaluate a .pipe script via bob eval --json")
    p.add_argument("--out", type=Path, default=None, help="Export geometry (.glb/.stl/.obj/.3mf)")
    p.add_argument("--render", type=Path, default=None, help="Render image/frames (.png/.gif/.y4m)")
    p.add_argument("--fast", action="store_true", help="Use Bob's fast CPU rasterizer instead of path tracing")
    p.add_argument("--preview", action="store_true", help="Fast geometry & framing check")
    p.add_argument("--size", type=str, default=None, help="Override render size e.g. 768x768")
    p.add_argument("--variant", type=str, default=None, help="Override script variables in one call e.g. 'w=1.6;top=\"steel\"'")
    args = p.parse_args()

    if args.template:
        code = TEMPLATES[args.template]
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(code, encoding="utf-8")
            print(json.dumps({"ok": True, "template": args.template, "written": str(args.output)}, indent=2))
        else:
            print(code)
        return

    if args.spec is not None:
        res = run_spec(args.spec)
        if res["ok"]:
            print(res["stdout"])
        else:
            print(json.dumps(res, indent=2))
            raise SystemExit(1)
        return

    if args.eval:
        res = run_eval(args.eval, args.out, args.render, args.fast, args.preview, args.size, args.variant)
        print(json.dumps(res, indent=2))
        if not res["ok"]:
            raise SystemExit(1)
        return

    print(json.dumps(bob_status(), indent=2))


if __name__ == "__main__":
    main()
