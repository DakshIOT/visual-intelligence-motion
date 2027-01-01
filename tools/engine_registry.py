#!/usr/bin/env python3
"""Self-Evolving Feel Engine Registry for Visual Intelligence Motion.

Supports an unlimited, continuously growing library of reusable engines in `components/`:
  - Reads/writes `components/registry.json` (single machine-readable catalog)
  - Matches motion descriptions, flow hints & failure tags to existing engines
  - Flags `NEW_ENGINE_GAP` when no existing non-core engine fits, guiding creation of a new engine
  - Registers brand-new engines (`--add`) with zero hardcoded file lists elsewhere
  - Records runs, updates `best_feel`, and promotes `untested -> verified` when `feel >= 8`
  - Reports coverage & orphan `.js` files (`--stats` / `self_check.py`)

Usage:
  python tools/engine_registry.py --list
  python tools/engine_registry.py --stats
  python tools/engine_registry.py --match "liquid morphing dynamic island pill"
  python tools/engine_registry.py --match "curved card flip" --flow rotational_swirl_or_tilt
  python tools/engine_registry.py --add MagneticDock --file components/MagneticDock.js --solves "..." --keywords "dock,magnify,fisheye" --exports "computeDockScale"
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPONENTS_DIR = ROOT / "components"
REGISTRY_PATH = COMPONENTS_DIR / "registry.json"


def load_registry() -> dict:
    if not REGISTRY_PATH.exists():
        return {"schema_version": 1, "description": "", "engines": []}
    return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))


def save_registry(data: dict) -> None:
    REGISTRY_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _tokenize(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(t) >= 2}


def match_engines(
    query: str = "",
    flow_hint: str = "",
    failure_tags: list[str] | None = None,
    limit: int = 3,
) -> dict:
    reg = load_registry()
    q_lower = (query or "").lower()
    q_tokens = _tokenize(query)
    tags = {t.lower().strip() for t in (failure_tags or []) if t.strip()}

    scored = []
    for eng in reg.get("engines", []):
        if eng["id"] == "spring":
            continue  # spring.js is always included as universal kernel
        score = 0.0
        reasons = []

        kws = eng.get("signature_keywords", [])
        kw_hits = []
        for kw in kws:
            kw_l = kw.lower()
            if " " in kw_l:
                if kw_l in q_lower:
                    score += 3.0
                    kw_hits.append(kw)
            elif kw_l in q_tokens:
                score += 2.0
                kw_hits.append(kw)
        if kw_hits:
            reasons.append(f"keywords={kw_hits[:4]}")

        if flow_hint and flow_hint in eng.get("flow_hints", []):
            score += 1.0
            reasons.append(f"flow={flow_hint}")

        tag_hits = sorted(tags & {t.lower() for t in eng.get("failure_tags_addressed", [])})
        if tag_hits:
            score += 1.5 * len(tag_hits)
            reasons.append(f"tags={tag_hits}")

        if eng.get("status") == "verified" and score > 0:
            score += 0.3  # slight tie-break preference for field-proven engines

        if score > 0:
            scored.append(
                {
                    "id": eng["id"],
                    "file": eng["file"],
                    "status": eng["status"],
                    "best_feel": eng.get("best_feel"),
                    "score": round(score, 2),
                    "reasons": reasons,
                    "solves": eng["solves"],
                }
            )

    scored.sort(key=lambda x: (-x["score"], x["status"] != "verified", x["id"]))
    top = scored[:limit]
    # Strong match needs >= 2.0 (at least one keyword hit or tag + flow hit)
    has_strong_match = bool(top and top[0]["score"] >= 2.0)

    return {
        "always_include": "components/spring.js",
        "matches": top,
        "new_engine_gap": not has_strong_match,
        "guidance": (
            f"Reuse `{top[0]['file']}` (status: `{top[0]['status']}`)."
            if has_strong_match
            else "NEW_ENGINE_GAP — no existing feel engine strongly matches this motion. Build a clean parameterized ES module in `components/<NewEngine>.js` and register it with `python tools/engine_registry.py --add ...` (or `tools/evolve.py --engine ...`)."
        ),
    }


def registry_stats() -> dict:
    reg = load_registry()
    engines = reg.get("engines", [])
    by_status: dict[str, list[str]] = {"core": [], "verified": [], "untested": []}
    for eng in engines:
        st = eng.get("status", "untested")
        by_status.setdefault(st, []).append(eng["id"])

    reg_files = {Path(e["file"]).name for e in engines}
    disk_files = {p.name for p in COMPONENTS_DIR.glob("*.js")} if COMPONENTS_DIR.exists() else set()
    orphans = sorted(disk_files - reg_files)
    missing = sorted(reg_files - disk_files)

    non_core = [e for e in engines if e.get("status") != "core"]
    verified_nc = [e for e in non_core if e.get("status") == "verified"]
    pct = round(100.0 * len(verified_nc) / len(non_core), 1) if non_core else 0.0

    return {
        "total_engines": len(engines),
        "core": by_status.get("core", []),
        "verified": by_status.get("verified", []),
        "untested": by_status.get("untested", []),
        "non_core_verified_pct": pct,
        "orphan_js_files": orphans,
        "missing_registered_files": missing,
    }


def record_engine_run(engine_id: str, feel: float | None = None) -> dict | None:
    reg = load_registry()
    for eng in reg.get("engines", []):
        if eng["id"].lower() == engine_id.lower():
            eng["runs"] = int(eng.get("runs", 0)) + 1
            if feel is not None:
                prev = eng.get("best_feel")
                eng["best_feel"] = float(feel) if prev is None else max(float(prev), float(feel))
                if feel >= 8.0 and eng.get("status") == "untested":
                    eng["status"] = "verified"
            save_registry(reg)
            return eng
    return None


def add_engine(args: argparse.Namespace) -> dict:
    reg = load_registry()
    engines = reg.setdefault("engines", [])
    if any(e["id"].lower() == args.add.lower() for e in engines):
        raise SystemExit(f"Engine '{args.add}' already exists in registry.json")

    file_rel = args.file or f"components/{args.add}.js"
    status = args.status or ("verified" if (args.feel is not None and args.feel >= 8.0) else "untested")
    entry = {
        "id": args.add,
        "file": file_rel.replace("\\", "/"),
        "status": status,
        "best_feel": float(args.feel) if args.feel is not None else None,
        "runs": 1 if args.feel is not None else 0,
        "solves": args.solves or "Reusable motion feel engine",
        "flow_hints": [x.strip() for x in (args.flow_hints or "").split(",") if x.strip()],
        "failure_tags_addressed": [x.strip() for x in (args.tags or "").split(",") if x.strip()],
        "signature_keywords": [x.strip().lower() for x in (args.keywords or "").split(",") if x.strip()],
        "dependencies": [x.strip() for x in (args.deps or "").split(",") if x.strip()],
        "exports": [x.strip() for x in (args.exports or "").split(",") if x.strip()],
        "origin_motion": args.origin or "new-engine",
    }
    engines.append(entry)
    save_registry(reg)
    return entry


TOPIC_FILTERS: dict[str, dict] = {
    "core": {"desc": "Always-on spring & interpolation primitives", "engines": ["spring"]},
    "physics": {"desc": "Springs, curved folds, rigid/soft/cloth offline clips via Bob v2.0", "tags": ["timing", "material"], "tool": "python tools/bob_bridge.py --spec anim physics"},
    "shading": {"desc": "GLSL/SDF liquid unions, angle-driven glare, lens dispersion, hatching", "tags": ["shading", "notch"]},
    "particles": {"desc": "Material particles, confetti bursts, ASCII/glyph fields", "keywords": ["particle", "glyph", "confetti", "grass", "sand"]},
    "3d": {"desc": "Pop-up origami folds, 3D carousels, Bob GLB/RGBA & Sculta CAD", "keywords": ["3d", "fold", "book", "carousel", "cylinder", "pack"], "tool": "python tools/bob_bridge.py --status && python tools/sculta_bridge.py --status"},
    "typography": {"desc": "Odometer rolls, tabular numerals, crisp font balance", "keywords": ["odometer", "digit", "counter"]},
    "interactive": {"desc": "Drag-to-rip seams, hover morphs, notch popovers, gesture interrupts", "keywords": ["popover", "tear", "drag", "hover", "notch"]},
    "assets": {"desc": "Hybrid routing: image model vs. Bob v2.0 transparent RGBA/GLB vs. SVG vs. code", "tool": "python tools/asset_planner.py --motion \"...\""},
    "tooling": {"desc": "External bridges, grammar & research ingestion", "tool": "research/OPEN_SOURCE_INTEGRATIONS.md | grammar/motion_blueprint.gbnf | tools/research_ingest.py"},
}


def get_topic_spec(topic: str) -> dict:
    t = (topic or "core").lower().strip()
    reg = load_registry()
    all_eng = reg.get("engines", [])
    if t == "all":
        return {
            "topic": "all",
            "available_topics": sorted(TOPIC_FILTERS.keys()),
            "engines": [{"id": e["id"], "file": e["file"], "status": e["status"], "feel": e.get("best_feel")} for e in all_eng],
        }
    spec = TOPIC_FILTERS.get(t)
    if not spec:
        return {"ok": False, "error": f"Unknown topic '{topic}'", "available_topics": sorted(TOPIC_FILTERS.keys())}
    picked = []
    for e in all_eng:
        if "engines" in spec and e["id"] in spec["engines"]:
            picked.append(e)
            continue
        if "tags" in spec and set(spec["tags"]) & {x.lower() for x in e.get("failure_tags_addressed", [])}:
            picked.append(e)
            continue
        if "keywords" in spec and any(kw in " ".join(e.get("signature_keywords", [])).lower() or kw in e["solves"].lower() for kw in spec["keywords"]):
            picked.append(e)
    return {
        "topic": t,
        "summary": spec["desc"],
        "extra_tool": spec.get("tool"),
        "engines": [
            {"id": e["id"], "file": e["file"], "status": e["status"], "best_feel": e.get("best_feel"), "exports": e.get("exports", []), "solves": e["solves"]}
            for e in picked
        ],
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Self-evolving feel engine registry manager.")
    p.add_argument("--list", action="store_true", help="List all registered engines")
    p.add_argument("--topic", type=str, default=None, help="Compact on-demand spec by topic: core|physics|shading|particles|3d|typography|interactive|assets|tooling|all")
    p.add_argument("--stats", action="store_true", help="Show coverage, verified %%, and orphan checks")
    p.add_argument("--match", type=str, default=None, help="Match motion description against registry")
    p.add_argument("--flow", type=str, default="", help="Optional flow_type_hint from analyze_motion.py")
    p.add_argument("--tags", type=str, default="", help="Optional comma-separated failure tags")
    p.add_argument("--add", type=str, default=None, help="Register a new engine id")
    p.add_argument("--file", type=str, default=None, help="Relative JS path for --add")
    p.add_argument("--solves", type=str, default="", help="What motion/feel problem the new engine solves")
    p.add_argument("--keywords", type=str, default="", help="Comma-separated match keywords")
    p.add_argument("--flow-hints", type=str, default="", help="Comma-separated flow hints")
    p.add_argument("--deps", type=str, default="spring", help="Comma-separated dependencies")
    p.add_argument("--exports", type=str, default="", help="Comma-separated JS export names")
    p.add_argument("--origin", type=str, default="", help="Originating video/motion benchmark")
    p.add_argument("--feel", type=float, default=None, help="Optional initial feel score (1-10)")
    p.add_argument("--status", type=str, choices=["core", "verified", "untested"], default=None)
    args = p.parse_args()

    if args.add:
        print(json.dumps(add_engine(args), indent=2))
    elif args.topic is not None:
        print(json.dumps(get_topic_spec(args.topic), indent=2))
    elif args.stats:
        print(json.dumps(registry_stats(), indent=2))
    elif args.match is not None:
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
        print(json.dumps(match_engines(args.match, args.flow, tags), indent=2))
    elif args.list:
        reg = load_registry()
        for e in reg.get("engines", []):
            feel = f"{e['best_feel']}/10" if e.get("best_feel") is not None else "untested"
            print(f"- {e['id']:<20} [{e['status']:<8}] feel={feel:<8} runs={e.get('runs', 0)}  {e['file']}")
    else:
        print(json.dumps(registry_stats(), indent=2))


if __name__ == "__main__":
    main()
