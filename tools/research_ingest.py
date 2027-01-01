#!/usr/bin/env python3
"""External Research Ingestion Helper (invokes Firecrawl CLI externally — ZERO AGPL code vendored!).

License note: `firecrawl/firecrawl` is AGPL-3.0. This helper does NOT copy, import, or bundle any
Firecrawl source code. It simply invokes the optional external `firecrawl-cli` via `npx` (when
available) to convert JS-heavy motion showcase sites, design blogs, or research articles into clean
Markdown for our `DATA.md` / `research/KNOWLEDGE_CANON.md` evolution queue.

Falls back cleanly to stdlib `urllib` text extraction when `firecrawl-cli` is not used/unavailable.

Usage:
  python tools/research_ingest.py --status
  python tools/research_ingest.py https://www.inspora.design/?category=Motion --mode fallback
  python tools/research_ingest.py https://example.com -o research/ingested/example.md
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import urllib.request
from pathlib import Path


def ingest_status() -> dict:
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    return {
        "npx_available": bool(npx),
        "firecrawl_api_key_set": bool(os.environ.get("FIRECRAWL_API_KEY")),
        "external_cli": "npx -y firecrawl-cli@latest scrape <url>",
        "license_boundary": "Zero AGPL-3.0 code vendored; external CLI invocation only.",
        "fallback": "Python stdlib urllib HTML->text extractor",
    }


def _html_to_text(raw: str) -> str:
    txt = re.sub(r"(?is)<(script|style|noscript).*?>.*?</\1>", " ", raw)
    txt = re.sub(r"(?i)</(p|div|h[1-6]|li|tr|br)>", "\n", txt)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html.unescape(txt)
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in txt.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def scrape_with_firecrawl_cli(url: str, timeout_s: int = 45) -> dict:
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    if not npx:
        return {"ok": False, "error": "npx not available"}
    cmd = [npx, "-y", "firecrawl-cli@latest", "scrape", url]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"firecrawl-cli timed out after {timeout_s}s"}
    if proc.returncode == 0 and proc.stdout.strip():
        return {"ok": True, "engine": "firecrawl-cli", "markdown": proc.stdout.strip()}
    return {"ok": False, "engine": "firecrawl-cli", "error": (proc.stderr or proc.stdout).strip()[:400]}


def scrape_fallback(url: str, timeout_s: int = 15) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "visual-intelligence-motion-research/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            body = resp.read().decode("utf-8", errors="replace")
        return {"ok": True, "engine": "urllib-fallback", "markdown": _html_to_text(body)[:24000]}
    except Exception as exc:
        return {"ok": False, "engine": "urllib-fallback", "error": str(exc)}


def main() -> None:
    p = argparse.ArgumentParser(description="Clean external-CLI web research ingester (Firecrawl CLI optional + urllib fallback).")
    p.add_argument("url", nargs="?", default=None, help="Target URL to scrape into Markdown")
    p.add_argument("--status", action="store_true", help="Show CLI / fallback availability")
    p.add_argument("--mode", choices=["auto", "firecrawl", "fallback"], default="auto", help="Ingestion engine preference")
    p.add_argument("-o", "--out", type=Path, default=None, help="Optional Markdown output file path")
    args = p.parse_args()

    if args.status or not args.url:
        print(json.dumps(ingest_status(), indent=2))
        return

    res = None
    if args.mode in ("auto", "firecrawl"):
        res = scrape_with_firecrawl_cli(args.url)
        if not res["ok"] and args.mode == "auto":
            fb = scrape_fallback(args.url)
            fb["note"] = f"firecrawl-cli unavailable ({res.get('error', '')[:120]}); used urllib fallback"
            res = fb
    else:
        res = scrape_fallback(args.url)

    if args.out and res.get("ok"):
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(f"<!-- source: {args.url} | engine: {res['engine']} -->\n\n{res['markdown']}\n", encoding="utf-8")
        print(json.dumps({"ok": True, "engine": res["engine"], "written": str(args.out), "bytes": args.out.stat().st_size}, indent=2))
        return

    print(json.dumps(res, indent=2))
    if not res.get("ok"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
