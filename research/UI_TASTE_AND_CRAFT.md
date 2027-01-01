# UI Taste, Anti-Slop & Verification Craft (`v24`)

Distilled (zero overlap!) from our Tier 1 & Tier 2 MIT/Apache-2.0 open-source audit:
- **UI Art Direction & Anti-Slop:** `Leonxlnx/taste-skill` (MIT), `Nutlope/hallmark` (MIT), `jakubkrehel/skills` (MIT)
- **Motion Verification Loop:** `NiazMorshed2007/reanimate` (MIT)
- **Deterministic Video & Explainers:** `heygen-com/hyperframes` (Apache-2.0), `alexgreensh/anidoodle` (Apache-2.0), `wheresryan22/anatomy` (MIT), `elvarofficial/teardown` (MIT), `oso95/scroll-world` (MIT)
- **WebGL Material & Lighting Craft:** `brunosimon/folio-2025` (MIT)

## 1. Anti-AI-Slop UI Checklist (Run BEFORE Calling Any UI "Done")
- **Intentional typography:** Never fall back to default system fonts (`Arial`/`Segoe UI`/`Inter` un-tuned). Set deliberate display vs. mono/label pairing, tight negative tracking on big numerals/headings (`-0.03em` to `-0.055em`), and `tabular-nums` on live counters/timers.
- **Hierarchy & breathing room:** One clear visual focal point per view. Balance internal padding symmetrically (`justify-content: space-evenly` on stacked rows; never leave awkward bottom dead gaps inside popovers/cards).
- **Color polarity & material honesty:** Match true reference temperature (`#f4f3ec` warm paper cream vs `#020202` studio obsidian). Avoid muddy default `#808080` shadows and milky purple/blue "AI SaaS" gradients.
- **Explicit state-machine completeness:** Every interactive element MUST cover `idle`, `hover`, `active/pressed`, `focus-visible`, `loading/transition`, `empty`, and `disabled` — with transitions driven by one live progress scalar `p`.
- **Accessibility & viewport sanity:** Check contrast (`>= 4.5:1` for text), `prefers-reduced-motion`, touch targets (`>= 40px` mobile), and **both** mobile (`390×844`) and wide desktop (`16:9` / `2:1`).

## 2. Production WebGL / 3D Realism Checklist (`folio-2025` + `Bob v2.0` lessons)
- **Never use raw sharp `BoxGeometry` for hero hardware:** Add rounded chamfers/bevels, molded seams/notches, and distinct metallic hardware parts (`Bob v2.0` `.glb`).
- **Tuned IBL / `RoomEnvironment` contrast:** For dark products, drop `scene.environmentIntensity` (`~0.55–0.65`) and matte paper/label `envMapIntensity` (`~0.20–0.30`) so blacks stay velvety deep while top chamfers & screws gleam bright.
- **Real grounding:** Every object sits flush on its parent (`seatOnParent()` / auto-grounded cutout bottom edge) with lift-coupled contact shadows.
- **Distance atmospheric falloff:** Use subtle `FogExp2` tuned to the exact backdrop hex so distant carousel/crate items dissolve cleanly into depth.

## 3. Motion Verification Spec (`reanimate`-Inspired 5-Round Tolerance Loop)
For every element × animated property, record **one explicit spec row** (`?` marks any unread frame — never guess a `?`!):

| Element | Property | Trigger | Start | Duration | From → To | Easing / Spring | Tolerance |
|---|---|---|---:|---:|---|---|---|
| e.g. `card_focus` | `translateY` | scroll/click | `0 ms` | `255 ms` | `0 → -0.66` | `k=389, c=31` | `±80 ms` |

- **Match tiers:**
  - *Moves the same (default):* trigger, order, stagger, timing `±80 ms`, easing family, travel direction sign.
  - *Looks the same (pixel-faithful):* add typography, color temperature, icon scale, photographic print grain, corner radii, and glare/shadow parity.
- **Cap iterations cleanly:** Fix the **single biggest measurable diff** per round (`capture_and_diff.py` + `diff_viewer.py` + `pre_handoff_audit.py`), up to **5 rounds**. Any remaining gap after round 5 is listed honestly with its reason.

## 4. Non-Overlapping Repo Map (How Everything Fits Together)
| Need | Use | Do NOT Duplicate With |
|---|---|---|
| Live interactive 60fps UI/springs | `components/spring.js` + `wasmBridge.js` | Offline MP4 renders |
| 3D beveled props, physics clips & RGBA sprites | `tools/bob_bridge.py` (`Bob v2.0`, MIT) | Raw sharp `BoxGeometry` |
| Precision CAD, watertight lint, SVG blueprints | `tools/sculta_bridge.py` (`Sculta`, MIT) | Animation/physics |
| Exploded-view machine simulator + SFX | `components/ExplodedAssembly.js` | `PopUpBookFold.js` |
| Zero-cut scroll-scrubbed 3D camera flight | `components/ScrollWorldCamera.js` | Paid SaaS video chains |
| Isometric SVG + shader explainer diagrams | `components/IsometricAnatomy.js` | Flat static diagrams |
| Export live HTML/3D animation → MP4 | `tools/hyperframes_bridge.py` (`Apache-2.0` / `ffmpeg`) | Screen recording |
| Anti-slop UI taste & state-machine polish | `research/UI_TASTE_AND_CRAFT.md` | Generic LLM defaults |
| Research site/article → Markdown | `tools/research_ingest.py` (external CLI only) | Vendoring AGPL code |
