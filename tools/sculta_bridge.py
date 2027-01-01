#!/usr/bin/env python3
"""MIT Bridge for Sculta (https://github.com/wrong-nebula/sculta) — Precision B-rep CAD, Lint & WASM.

Calls the external `sculta` binary if installed, or falls back to `npx -y sculta-3d` (3 MB WASM)
when Node.js is available. Complements Bob v2.0 (animation/physics/path tracing):
  - Use **Bob** for animation, soft/cloth/fluid physics, fur/weather, glass/metal path-traced RGBA sprites & GLB clips.
  - Use **Sculta** for precision mechanical B-rep CAD, watertight `lint`, SVG engineering drawings (`draw`),
    STEP/3MF/STL export, and inspecting existing `.glb` assets (`inspect`).

Usage:
  python tools/sculta_bridge.py --status
  python tools/sculta_bridge.py --spec
  python tools/sculta_bridge.py --lint part.sculta
  python tools/sculta_bridge.py --inspect model.glb
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

INSTALL_HINT_WIN = 'irm https://raw.githubusercontent.com/wrong-nebula/sculta/main/scripts/install.ps1 | iex'
INSTALL_HINT_UNIX = 'curl -fsSL https://raw.githubusercontent.com/wrong-nebula/sculta/main/scripts/install.sh | sh'


def detect_sculta_cmd() -> tuple[list[str] | None, str]:
    env = os.environ.get("SCULTA_BIN")
    if env and Path(env).exists():
        return [env], "native-env"
    for name in ("sculta", "sculta.exe"):
        found = shutil.which(name)
        if found:
            return [found], "native-path"
    for cand in (Path.home() / ".local" / "bin" / "sculta.exe", Path.home() / ".local" / "bin" / "sculta"):
        if cand.exists():
            return [str(cand)], "native-local"
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    if npx:
        return [npx, "-y", "sculta-3d"], "npx-wasm"
    return None, "missing"


def sculta_status() -> dict:
    cmd, mode = detect_sculta_cmd()
    return {
        "available": cmd is not None,
        "mode": mode,
        "command": cmd,
        "license": "MIT",
        "repo": "https://github.com/wrong-nebula/sculta",
        "note": "Uses native binary if present, else zero-install `npx -y sculta-3d` WASM (~3 MB).",
        "install_hint": INSTALL_HINT_WIN if os.name == "nt" else INSTALL_HINT_UNIX,
    }


def run_sculta(subargs: list[str]) -> dict:
    cmd, mode = detect_sculta_cmd()
    if not cmd:
        return {"ok": False, "error": "Neither sculta nor npx found", "install_hint": sculta_status()["install_hint"]}
    full = cmd + subargs
    proc = subprocess.run(full, capture_output=True, text=True)
    return {
        "ok": proc.returncode == 0,
        "mode": mode,
        "returncode": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def main() -> None:
    p = argparse.ArgumentParser(description="MIT wrapper for Sculta B-rep CAD, lint, SVG blueprint & GLB inspection.")
    p.add_argument("--status", action="store_true", help="Report native / npx-wasm availability")
    p.add_argument("--spec", action="store_true", help="Print Sculta's 1-page language spec")
    p.add_argument("--eval", type=Path, default=None, help="Evaluate a .sculta script")
    p.add_argument("--out", type=Path, default=None, help="Output path for --eval or --draw")
    p.add_argument("--render", type=Path, default=None, help="Optional preview PNG for --eval")
    p.add_argument("--lint", type=Path, default=None, help="Lint a .sculta part for thin walls/gaps/overlaps")
    p.add_argument("--draw", type=Path, default=None, help="Export dimensioned SVG engineering drawing")
    p.add_argument("--inspect", type=Path, default=None, help="Measure an existing GLB/STL/OBJ file")
    args = p.parse_args()

    if args.spec:
        res = run_sculta(["spec"])
    elif args.lint:
        res = run_sculta(["lint", str(args.lint)])
    elif args.inspect:
        res = run_sculta(["inspect", str(args.inspect)])
    elif args.draw:
        sub = ["draw"] + (["--out", str(args.out)] if args.out else []) + [str(args.draw)]
        res = run_sculta(sub)
    elif args.eval:
        sub = ["eval"]
        if args.out:
            sub += ["--out", str(args.out)]
        if args.render:
            sub += ["--render", str(args.render)]
        sub.append(str(args.eval))
        res = run_sculta(sub)
    else:
        print(json.dumps(sculta_status(), indent=2))
        return

    print(json.dumps(res, indent=2))
    if not res["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
