# Open-Source Integrations & Architectural Patterns (`v18`)

We integrate three complementary open-source ecosystems cleanly — matching each tool's license and actual engineering strength:

| Tool | License | Role in `visual-intelligence-motion` | Wrapper / Pattern | Integration Boundary |
|---|---|---|---|---|
| **[bndrwe/bob](https://github.com/bndrwe/bob)** (`v2.0`) | **MIT** | 3D modeling, rigid/soft/cloth/fluid physics, character rigs, CPU path tracer, **transparent RGBA PNG sprites** & **animated `.glb` exports** | [`tools/bob_bridge.py`](../tools/bob_bridge.py) | Calls external `bob` / `bob.exe` (`1.56 MB`, zero deps). Keeps live 60fps interactive UI in JS/TS/GLSL/Swift/Rust-WASM. |
| **[wrong-nebula/sculta](https://github.com/wrong-nebula/sculta)** (`v0.6.0`) | **MIT** | Precision B-rep CAD, watertightness `lint`, dimensioned SVG drawings, `.glb`/`.stl` `inspect`, `3 MB` WASM (`npx -y sculta-3d`) | [`tools/sculta_bridge.py`](../tools/sculta_bridge.py) | Calls native `sculta` if present or `npx -y sculta-3d` WASM fallback. |
| **[firecrawl/firecrawl](https://github.com/firecrawl/firecrawl)** (`v2.11.0`) | **AGPL-3.0** | Optional external web/JS-page scraper converting motion showcases & articles to clean Markdown | [`tools/research_ingest.py`](../tools/research_ingest.py) | **Zero AGPL source code vendored.** Calls external `npx -y firecrawl-cli@latest scrape <url>` only, with stdlib `urllib` fallback. |

## Adopted Design Patterns (for Small & Frontier Models Alike)
1. **1-Screen Core Spec + Progressive Disclosure (`--topic`):** Inspired by Bob's `bob spec <topic>` pattern — `SKILL.md` stays compact (`<10 KB`) while `python tools/engine_registry.py --topic <name>` loads only the relevant subset (`core`, `physics`, `shading`, `particles`, `3d`, `typography`, `interactive`, `assets`, `tooling`, `all`).
2. **Constrained Output Grammar (`.gbnf`):** Inspired by Sculta's `grammar/sculta_pipe.gbnf` — [`grammar/motion_blueprint.gbnf`](../grammar/motion_blueprint.gbnf) locks local/smaller models (Qwen, Llama, etc.) onto strictly valid `motion_blueprint.json` output on the first pass.
3. **Named Semantic Anchors:** Prefer semantic names (`top_rim`, `spine`, `notch`, `vertical`) over fragile numeric indices in procedural fold/card engines.
4. **Single-Run Actionable Checks:** Every bridge returns structured JSON (`ok`, `returncode`, actionable `stderr` / `install_hint`) so agents self-correct in one turn.

## Quick Commands
```bash
# Bob v2.0 (3D RGBA sprites, glass/metal renders, physics clips & GLBs)
python tools/bob_bridge.py --status
python tools/bob_bridge.py --template glass_orb -o orb.pipe
python tools/bob_bridge.py --eval orb.pipe --render orb.png --out orb.glb

# Sculta (precision CAD, watertight lint, SVG blueprint, GLB inspect)
python tools/sculta_bridge.py --status
python tools/sculta_bridge.py --inspect orb.glb

# Research ingestion (external Firecrawl CLI or stdlib fallback)
python tools/research_ingest.py --status
python tools/research_ingest.py https://example.com --mode fallback

# On-demand progressive spec topics (keeps LLM context tiny!)
python tools/engine_registry.py --topic physics
```
