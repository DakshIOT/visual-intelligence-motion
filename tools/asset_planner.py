#!/usr/bin/env python3
"""Hybrid Asset Planner for Visual Intelligence Motion.

Tells ANY coding model (frontier or lightweight) EXACTLY which pieces to:
  1. Generate with an image model (photos, characters, rich textures, hand-drawn die-cut stickers, emblems)
  2. Pull/render as crisp vectors (UI icons, arrows, simple brand marks)
  3. Keep strictly in code (anything that moves, folds, morphs, counts, casts angle-driven glare, or reacts to cursor)

Also emits ready-to-run prompt templates with the "No-Doubling" guardrail (strip animated parts!)
and graceful fallback guidance when an environment lacks an image-generation tool.

Usage:
  python tools/asset_planner.py --motion "3d paper pop-up room book with bed desk fridge and flowers"
  python tools/asset_planner.py --motion "isometric solar house wind turbine grass particles"
  python tools/asset_planner.py --motion "clean calendar popover with spotify figma netflix icons"
  python tools/asset_planner.py --motion "referral bonus photo card flip with coins"
"""

from __future__ import annotations

import argparse
import json
import re


def _has(text: str, words: list[str]) -> bool:
    t = text.lower()
    return any(re.search(rf"\b{re.escape(w)}\b", t) if " " not in w else (w in t) for w in words)


def plan_assets(motion_desc: str = "", tokens: dict | None = None) -> dict:
    m = (motion_desc or "").lower().strip()

    needs_photo = _has(m, ["photo", "photographic", "portrait", "person", "face", "product", "bottle", "food", "car", "truck", "house", "building", "coin", "medal", "referral", "bill", "banknote", "landscape", "sky", "real", "texture", "grass", "sand", "snow", "fabric", "metal", "wood", "leather"])
    needs_illustration = _has(m, ["illustration", "illustrated", "hand-drawn", "sketch", "sticker", "cutout", "pop-up", "popup", "book", "room", "furniture", "bed", "desk", "fridge", "beanbag", "character", "mascot", "orb", "cartoon", "anime", "watercolor", "gouache", "doodle", "flower", "plant"])
    needs_icons = _has(m, ["icon", "icons", "logo", "logos", "brand", "spotify", "figma", "netflix", "badge", "badges", "avatar", "emoji", "app icon", "symbol", "emblem"])
    needs_3d_props = _has(m, ["isometric", "energy", "turbine", "solar", "depot", "station", "coupon", "ticket", "receipt", "capsule", "gift", "stock"])
    is_pure_shader_or_type = _has(m, ["ascii", "glyph", "weather card", "dither", "shader", "toggle", "slider", "odometer", "counter", "liquid", "gooey", "popover"]) and not (needs_photo or needs_illustration or needs_3d_props)

    to_generate: list[dict] = []
    use_vectors: list[str] = []
    keep_in_code: list[str] = [
        "All motion trajectories, springs, easing, stagger, and interactive drag/flick velocity",
        "Dynamic shadows, angle-driven glare (GGX/Fresnel), and fold curvature/normals",
        "All animated numbers, live status labels, progress-coupled fades, and cursor effects",
    ]

    bg_hex = None
    if tokens and isinstance(tokens, dict):
        bg_hex = tokens.get("start_frame", {}).get("border_hex")

    if needs_photo:
        to_generate.append({
            "slot": "background_plate_or_hero_surface",
            "style": "flat front-on photographic plate (no perspective distortion, no harsh cast shadows)",
            "aspect_ratio": "match card/viewport aspect",
            "background": "clean neutral or matching reference matte" + (f" ({bg_hex})" if bg_hex else ""),
            "prompt_template": (
                "Clean, high-resolution front-on photographic plate for '{motion}'. "
                "Even diffuse studio lighting, sharp focus, zero motion blur. "
                "IMPORTANT: Leave out ALL moving parts (no spinning blades, no moving vehicles, no floating numbers/text, no UI buttons, no fake glare streaks)."
            ).format(motion=motion_desc or "this UI scene"),
            "post_process": [
                "Inspect generated PNG visually (verify exact orientation, zero baked moving parts, clean edges).",
                "Compress to WebP/PNG matching 2x display resolution.",
            ],
        })
        keep_in_code.append("Remove blades/trucks/coins/numbers from generated photo plate so code animates them cleanly (NO doubling).")

    if needs_illustration or needs_3d_props:
        to_generate.append({
            "slot": "die_cut_illustrated_props_or_stickers",
            "style": "consistent hand-drawn/isometric illustration on solid white or transparent background",
            "aspect_ratio": "1:1 per prop (or single sprite sheet on pure white)",
            "background": "pure #FFFFFF solid background (easy alpha cutout) or transparent PNG",
            "prompt_template": (
                "Single isolated illustrated UI prop for '{motion}', crisp consistent ink line weight, "
                "soft pastel flat wash shading, centered with generous margin on a pure solid #FFFFFF background. "
                "No cast floor shadow, no text, no frame border, no background clutter."
            ).format(motion=motion_desc or "this UI scene"),
            "post_process": [
                "Remove solid #FFFFFF background -> crisp alpha PNG.",
                "Optional: stamp 8-12px white die-cut paper sticker rim (for pop-up / collage styles).",
                "Auto-ground lowest opaque pixel flush to bottom edge so cutouts NEVER float above the floor!",
            ],
        })
        keep_in_code.append("Pop-up folding angles, orthographic/3D placement, contact shadows, and ink-to-wash shader reveal (`uReveal`).")

    if needs_icons:
        use_vectors.append("Prefer exact brand SVGs (Simple Icons / Lucide / Heroicons / official marks) over raster images for crisp 1x-3x sharpness.")
        use_vectors.append("If a custom micro-illustration icon cannot be drawn cleanly in <12 SVG primitives, generate it at 512x512 on pure #FFFFFF and alpha-cut.")
        keep_in_code.append("Icon scale balance, spacing (`justify-content: space-evenly`), hover spring, and stacking order (`z-index`).")

    if to_generate:
        strategy = "hybrid" if (needs_icons or not needs_photo) else "asset-heavy"
    elif is_pure_shader_or_type:
        strategy = "code-only"
    else:
        strategy = "code-first-optional-assets"

    return {
        "strategy": strategy,
        "motion_input": motion_desc or "(unspecified)",
        "generate_with_image_model": to_generate,
        "use_vector_icons": use_vectors,
        "keep_strictly_in_code": keep_in_code,
        "provider_adapters": [
            "Bob v2.0 (`tools/bob_bridge.py`) — MIT headless 3D props/glass/metal/soft/cloth RGBA PNG (`transparent=true`, zero cutout halos!) & animated `.glb`",
            "Sculta (`tools/sculta_bridge.py`) — MIT precision B-rep CAD parts, `lint`, SVG blueprints & GLB inspect (`npx -y sculta-3d` WASM)",
            "Antigravity built-in `image-generator` subagent (Nano Banana) — photographic plates & cute organic mascots",
            "Gemini API image generation (`gemini-2.5-flash-image` / Imagen)",
            "External local/cloud model (Flux, SDXL, ComfyUI, OpenAI image gen)",
        ],
        "fallback_if_no_image_model": (
            "If this environment has no image-generation tool, use crisp procedural Canvas2D/SVG artwork "
            "(matching reference palette & stroke weight) and clearly note the visual gap as a follow-up asset swap."
        ),
        "qa_gate_before_wiring": [
            "Visually inspect every generated image before referencing it in code.",
            "Confirm zero hallucinated/misspelled text or numerals.",
            "Confirm zero animated elements baked into static backgrounds (`doubling` tag).",
            "Confirm cutout bottom edge is auto-grounded flush (no floating padding).",
        ],
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Hybrid code vs. image-model asset planner for UI/3D motion.")
    p.add_argument("--motion", type=str, default="", help="Plain-English motion/scene description")
    p.add_argument("--tokens", type=str, default=None, help="Optional path to design_tokens.json")
    args = p.parse_args()

    tok = None
    if args.tokens:
        import pathlib
        tp = pathlib.Path(args.tokens)
        if tp.exists():
            tok = json.loads(tp.read_text(encoding="utf-8"))

    print(json.dumps(plan_assets(args.motion, tok), indent=2))


if __name__ == "__main__":
    main()
