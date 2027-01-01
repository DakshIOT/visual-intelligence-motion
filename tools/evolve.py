#!/usr/bin/env python3
"""Hermes-inspired Evolution & Curator Engine for Visual Intelligence Motion.

Implements the persistent self-improvement loop (borrowed from Nous Research Hermes Agent concepts):
  - Memory (facts): appends structured records to `memory/history.jsonl` + updates `DATA.md`
  - Lessons (error patching): logs dated entries + `BENCHMARK.md` failure tags to `LESSONS.md`
  - Offline verification gate: runs `tools/self_check.py` after updates
  - Sync: optionally copies updated repo files into global Antigravity skill folder
  - Curator (`--curate`): checks bloat, recurring failure tags & unpromoted pending experiments

Usage:
  python tools/evolve.py --curate
  python tools/evolve.py --motion "Referral Bonus v4" --feel 9 --source "5s 60fps" --physics "55/13" --tags "shading,material" --note "Three.js CurvedFoldCard eliminated strip seams" --sync
  python tools/evolve.py --motion "Test" --feel 8 --note "dry run" --dry-run
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

from engine_registry import load_registry, record_engine_run, registry_stats

ROOT = Path(__file__).resolve().parent.parent
MEMORY_PATH = ROOT / "memory" / "history.jsonl"
LESSONS_PATH = ROOT / "LESSONS.md"
DATA_PATH = ROOT / "DATA.md"
GLOBAL_SKILL = Path.home() / ".gemini" / "config" / "skills" / "visual-intelligence-motion"

SYNC_FILES = [
    "SKILL.md",
    "ARCHITECTURE.md",
    "EVOLUTION.md",
    "LESSONS.md",
    "PRESETS.md",
    "BENCHMARK.md",
    "DATA.md",
    "HUGGINGFACE.md",
    "VIDEO_MODELS.md",
    "AGENT_HANDOFF.md",
]
SYNC_DIRS = ["tools", "components", "research", "templates", "memory", "grammar"]


def load_history() -> list[dict]:
    if not MEMORY_PATH.exists():
        return []
    out = []
    for line in MEMORY_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def sync_global_skill() -> bool:
    if not GLOBAL_SKILL.exists():
        print(f"Global skill folder not found ({GLOBAL_SKILL}); skipping sync.")
        return False
    for name in SYNC_FILES:
        src = ROOT / name
        if src.exists():
            shutil.copy2(src, GLOBAL_SKILL / name)
    for dname in SYNC_DIRS:
        src_d = ROOT / dname
        dst_d = GLOBAL_SKILL / dname
        if src_d.exists():
            if dst_d.exists():
                shutil.rmtree(dst_d)
            shutil.copytree(src_d, dst_d, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    print(f"Synced global skill -> {GLOBAL_SKILL}")
    return True


def curate_report() -> dict:
    history = load_history()
    lessons_bytes = LESSONS_PATH.stat().st_size if LESSONS_PATH.exists() else 0
    skill_bytes = (ROOT / "SKILL.md").stat().st_size if (ROOT / "SKILL.md").exists() else 0

    tag_counts: Counter[str] = Counter()
    scores = []
    promoted = []
    for ev in history:
        for t in ev.get("failure_tags", []):
            if t:
                tag_counts[t] += 1
        if isinstance(ev.get("feel"), (int, float)):
            scores.append(ev["feel"])
            if ev["feel"] >= 8:
                promoted.append(ev["motion"])

    pending_rows = 0
    if DATA_PATH.exists():
        for line in DATA_PATH.read_text(encoding="utf-8").splitlines():
            if line.startswith("|") and "pending" in line.lower():
                pending_rows += 1

    reg_stats = registry_stats()
    reg_engines = load_registry().get("engines", [])

    alerts = []
    if lessons_bytes > 24_000:
        alerts.append("LESSONS.md > 24KB — compress repeated lessons into SKILL.md invariants or components/ modules.")
    if skill_bytes > 10_000:
        alerts.append("SKILL.md > 10KB — keep procedural skill concise; push reference details into research/.")
    if reg_stats["orphan_js_files"]:
        alerts.append(f"Unregistered component JS files: {reg_stats['orphan_js_files']} — register via tools/engine_registry.py --add.")
    for tag, cnt in tag_counts.most_common(3):
        if cnt >= 2:
            matching_untested = [
                e["id"] for e in reg_engines
                if e.get("status") == "untested" and tag in e.get("failure_tags_addressed", [])
            ]
            if matching_untested:
                alerts.append(
                    f"Recurring failure tag '{tag}' ({cnt}x) — field-test existing untested engine(s): {matching_untested}!"
                )
            else:
                alerts.append(
                    f"Recurring failure tag '{tag}' ({cnt}x) — build an automated check or reusable component for it!"
                )

    return {
        "memory_events": len(history),
        "promoted_motions_ge_8": promoted,
        "avg_feel_score": round(sum(scores) / len(scores), 2) if scores else None,
        "top_failure_tags": tag_counts.most_common(6),
        "pending_data_rows": pending_rows,
        "engine_library": reg_stats,
        "lessons_bytes": lessons_bytes,
        "skill_bytes": skill_bytes,
        "curator_alerts": alerts,
    }


def append_evolution(args: argparse.Namespace) -> dict:
    tags = [t.strip() for t in (args.tags or "").split(",") if t.strip()]
    today = dt.date.today().isoformat()
    event = {
        "date": today,
        "motion": args.motion,
        "feel": args.feel,
        "source": args.source or "unspecified",
        "physics": args.physics or "pending",
        "failure_tags": tags,
        "note": args.note or "",
    }

    lesson_block = (
        f"\n## {args.motion} ({today}, feel {args.feel}/10)\n"
        f"- **Source:** {event['source']} | **Physics:** {event['physics']} | **Tags:** {', '.join(tags) if tags else 'none'}\n"
        f"- **Lesson / Fix:** {event['note']}\n"
    )
    data_row = f"| {args.motion} | {event['source']} | {event['physics']} | {event['note'][:80]} | **`{args.feel}/10`** |\n"

    if args.dry_run:
        print(json.dumps({"dry_run": True, "event": event, "lesson_preview": lesson_block.strip(), "data_row": data_row.strip()}, indent=2))
        return event

    MEMORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    with MEMORY_PATH.open("a", encoding="utf-8") as fp:
        fp.write(json.dumps(event) + "\n")

    with LESSONS_PATH.open("a", encoding="utf-8") as fp:
        fp.write(lesson_block)

    with DATA_PATH.open("a", encoding="utf-8") as fp:
        fp.write(data_row)

    print(f"Logged evolution event for '{args.motion}' ({args.feel}/10).")

    if args.engine:
        updated = record_engine_run(args.engine, feel=args.feel)
        if updated:
            print(f"Updated engine '{updated['id']}' -> status={updated['status']}, best_feel={updated['best_feel']}, runs={updated['runs']}")
        else:
            print(f"Note: engine '{args.engine}' not found in components/registry.json — register it first with tools/engine_registry.py --add.")

    # Sync global skill BEFORE running self_check so sync verification reflects this update
    if args.sync:
        sync_global_skill()

    # Offline verification gate (like Hermes GEPA check)
    if not args.skip_check:
        rc = subprocess.run([sys.executable, str(ROOT / "tools" / "self_check.py")], cwd=str(ROOT)).returncode
        if rc != 0:
            print("WARNING: self_check.py failed after evolution update — inspect before pushing!")
            raise SystemExit(rc)

    print("\nCurator summary:")
    print(json.dumps(curate_report(), indent=2))
    return event


def main() -> None:
    p = argparse.ArgumentParser(description="Hermes-style evolution logger, curator & skill sync tool.")
    p.add_argument("--curate", action="store_true", help="Print Curator bloat/tag/promotion report")
    p.add_argument("--sync", action="store_true", help="Sync updated files into global Antigravity skill folder")
    p.add_argument("--motion", type=str, default=None, help="Experiment / motion name")
    p.add_argument("--feel", type=float, default=None, help="Daksh human feel score (1-10)")
    p.add_argument("--source", type=str, default="", help="Source video description")
    p.add_argument("--physics", type=str, default="", help="Key measured spring/timing parameters")
    p.add_argument("--tags", type=str, default="", help="Comma-separated BENCHMARK.md failure tags")
    p.add_argument("--engine", type=str, default="", help="Optional components/registry.json engine id to record run/promote")
    p.add_argument("--note", type=str, default="", help="Key mistake, fix, or breakthrough learned")
    p.add_argument("--dry-run", action="store_true", help="Preview without modifying repo files")
    p.add_argument("--skip-check", action="store_true", help="Skip self_check.py gate")
    args = p.parse_args()

    if args.curate:
        print(json.dumps(curate_report(), indent=2))
        return

    if args.motion is None:
        if args.sync:
            sync_global_skill()
            return
        p.error("Provide --curate, --sync, or --motion with --feel and --note")

    if args.feel is None:
        p.error("--feel (1-10) is required when logging --motion")

    append_evolution(args)


if __name__ == "__main__":
    main()
