#!/usr/bin/env python3
"""One-command regression & evolution self-check for Visual Intelligence Motion.

Verifies every active layer stays healthy as the brain, engine, and skill evolve:
  1. Python tools: fit_motion --demo, kinematics_check --demo, zeroframe_test, inverse_shader_demo
  2. fit_motion --auto-phase on a synthetic looping open+close spring clip
  3. Node.js runtime verification across ALL ES modules in components/
  4. All assets/*.svg XML well-formedness & README.md local link integrity
  5. Optional global Antigravity skill sync check (Windows default path if present)

Usage:
  python tools/self_check.py
"""

from __future__ import annotations

import csv
import json
import math
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GLOBAL_SKILL = Path.home() / ".gemini" / "config" / "skills" / "visual-intelligence-motion"


def run(cmd: list[str], cwd: Path | None = None) -> tuple[bool, str]:
    proc = subprocess.run(cmd, cwd=str(cwd or ROOT), capture_output=True, text=True)
    return proc.returncode == 0, (proc.stdout + "\n" + proc.stderr).strip()


def check(name: str, ok: bool, detail: str = "") -> bool:
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] {name}" + (f" — {detail}" if detail else ""))
    return ok


def main() -> None:
    passed = 0
    failed = 0

    def record(ok: bool) -> None:
        nonlocal passed, failed
        if ok:
            passed += 1
        else:
            failed += 1

    # 1. fit_motion --demo
    ok, out = run([sys.executable, "tools/fit_motion.py", "--demo"])
    detail = ""
    if ok:
        d = json.loads(out)
        ok = d["spring"]["r2"] > 0.999 and d["recommended"] == "spring"
        detail = f"k={d['spring']['stiffness_k']}, c={d['spring']['damping_c']}, R2={d['spring']['r2']}"
    record(check("fit_motion.py --demo", ok, detail))

    # 2. fit_motion --auto-phase on looping clip
    with tempfile.TemporaryDirectory() as td:
        loop_csv = Path(td) / "loop.csv"
        with loop_csv.open("w", newline="", encoding="utf-8") as fp:
            w = csv.writer(fp)
            w.writerow(["t", "cy"])
            k, c = 235.0, 25.0
            wn = math.sqrt(k)
            z = c / (2 * wn)
            wd = wn * math.sqrt(1 - z * z)
            for i in range(180):
                t = i / 60.0
                dt = t - 0.3 if t < 1.8 else t - 1.8
                val = 0.0 if dt <= 0 else 1.0 - math.exp(-z * wn * dt) * (math.cos(wd * dt) + (z / math.sqrt(1 - z * z)) * math.sin(wd * dt))
                p = val if t < 1.8 else 1.0 - val
                w.writerow([round(t, 5), round(500.0 - p * 200.0, 3)])
        ok, out = run([sys.executable, "tools/fit_motion.py", str(loop_csv), "--col", "cy", "--auto-phase"])
        detail = ""
        if ok:
            d = json.loads(out)
            ok = d["phase_window_s"] is not None and d["spring"]["r2"] > 0.999
            detail = f"phase={d['phase_window_s']}, R2={d['spring']['r2']}"
        record(check("fit_motion.py --auto-phase (loop)", ok, detail))

    # 3. kinematics_check --demo
    ok, out = run([sys.executable, "tools/kinematics_check.py", "--demo"])
    detail = ""
    if ok:
        d = json.loads(out)
        mj_dj = d["minimum_jerk_demo"]["dimensionless_jerk"]
        lin_dj = d["linear_ramp_demo"]["dimensionless_jerk"]
        ok = mj_dj > lin_dj  # less negative = smoother
        detail = f"min_jerk={mj_dj} vs linear={lin_dj}"
    record(check("kinematics_check.py --demo", ok, detail))

    # 4. zeroframe_test.py
    ok, out = run([sys.executable, "tools/zeroframe_test.py"])
    detail = ""
    if ok:
        d = json.loads(out)
        ok = bool(d.get("passed"))
        detail = f"shift={d['recovered_shift_px']}, IoU={d['mask_iou']}"
    record(check("zeroframe_test.py", ok, detail))

    # 5. inverse_shader_demo.py
    ok, out = run([sys.executable, "tools/inverse_shader_demo.py"])
    detail = ""
    if ok:
        d = json.loads(out)
        ok = d["pixel_rmse_after"] < 1e-3
        detail = f"rmse {d['pixel_rmse_before']} -> {d['pixel_rmse_after']} ({d['nfev']} evals)"
    record(check("inverse_shader_demo.py", ok, detail))

    # 5b. evolve.py --curate & --dry-run (Hermes-style memory/curator loop)
    ok, out = run([sys.executable, "tools/evolve.py", "--curate"])
    detail = ""
    if ok:
        d = json.loads(out)
        ok = d["memory_events"] >= 1
        detail = f"events={d['memory_events']}, avg_feel={d['avg_feel_score']}, alerts={len(d['curator_alerts'])}"
    record(check("evolve.py --curate", ok, detail))

    ok, out = run([sys.executable, "tools/evolve.py", "--motion", "DryCheck", "--feel", "8", "--note", "sanity", "--dry-run"])
    record(check("evolve.py --dry-run", ok and '"dry_run": true' in out, "preview OK" if ok else out[:80]))

    # 5c. extract_tokens.py syntax/import + synthetic video check
    with tempfile.TemporaryDirectory() as td:
        syn = Path(td) / "tok.mp4"
        tok_out = Path(td) / "tok.json"
        make_cmd = (
            f"import cv2, numpy as np; "
            f"w=cv2.VideoWriter(r'{syn}', cv2.VideoWriter_fourcc(*'mp4v'), 30, (64,64)); "
            f"[w.write(np.full((64,64,3), 245 if i<5 else 205, np.uint8)) for i in range(10)]; w.release()"
        )
        ok_mk, _ = run([sys.executable, "-c", make_cmd])
        ok, out = run([sys.executable, "tools/extract_tokens.py", str(syn), "-o", str(tok_out)]) if ok_mk else (False, "video gen failed")
        detail = ""
        if ok:
            d = json.loads(out)
            ok = bool(d["scrim_estimate"]["dim_detected"])
            detail = f"dim={d['scrim_estimate']['estimated_alpha']}, start={d['start_frame']['border_hex']}"
        record(check("extract_tokens.py", ok, detail))

    # 5d. engine_registry.py — infinite engine registry integrity & gap detection
    ok, out = run([sys.executable, "tools/engine_registry.py", "--stats"])
    detail = ""
    if ok:
        st = json.loads(out)
        ok = (not st["orphan_js_files"]) and (not st["missing_registered_files"]) and st["total_engines"] >= 7
        detail = f"total={st['total_engines']}, verified={len(st['verified'])}, untested={len(st['untested'])}, orphans={st['orphan_js_files']}"
    record(check("engine_registry.py --stats", ok, detail))

    ok_m1, out_m1 = run([sys.executable, "tools/engine_registry.py", "--match", "liquid gooey morphing dynamic island pill"])
    ok_m2, out_m2 = run([sys.executable, "tools/engine_registry.py", "--match", "xyzzy nonexistent quantum ballet"])
    match_ok = False
    match_detail = ""
    if ok_m1 and ok_m2:
        m1, m2 = json.loads(out_m1), json.loads(out_m2)
        top_id = m1["matches"][0]["id"] if m1["matches"] else None
        match_ok = (top_id == "LiquidNotchSDF") and (not m1["new_engine_gap"]) and bool(m2["new_engine_gap"])
        match_detail = f"liquid->{top_id}, unknown->gap:{m2['new_engine_gap']}"
    record(check("engine_registry.py --match & gap", match_ok, match_detail))

    # 5e. stack_selector.py — auto language/renderer routing per app/site
    ok_s1, out_s1 = run([sys.executable, "tools/stack_selector.py", "--target", "web-react", "--motion", "3d origami pop-up book shader"])
    ok_s2, out_s2 = run([sys.executable, "tools/stack_selector.py", "--target", "ios", "--motion", "liquid gooey card"])
    ok_s3, out_s3 = run([sys.executable, "tools/stack_selector.py", "--target", "web-vanilla", "--particles", "30000", "--motion", "fluid sand"])
    s_ok = False
    s_detail = ""
    if ok_s1 and ok_s2 and ok_s3:
        d1, d2, d3 = json.loads(out_s1), json.loads(out_s2), json.loads(out_s3)
        s_ok = ("GLSL" in d1["shader_language"]) and ("Swift" in d2["primary_language"]) and ("Rust" in d3["compute_language"])
        s_detail = f"react->{d1['shader_language'][:4]}, ios->{d2['primary_language']}, 30k->{d3['compute_language'][:12]}"
    record(check("stack_selector.py (multi-target)", s_ok, s_detail))

    # 5f. asset_planner.py — hybrid code vs. image-model asset strategy
    ok_a1, out_a1 = run([sys.executable, "tools/asset_planner.py", "--motion", "referral bonus photo card flip with coins"])
    ok_a2, out_a2 = run([sys.executable, "tools/asset_planner.py", "--motion", "clean weather ascii glyph card"])
    a_ok = False
    a_detail = ""
    if ok_a1 and ok_a2:
        da1, da2 = json.loads(out_a1), json.loads(out_a2)
        a_ok = (da1["strategy"] in ("hybrid", "asset-heavy") and len(da1["generate_with_image_model"]) >= 1) and (da2["strategy"] == "code-only")
        a_detail = f"photo->{da1['strategy']}({len(da1['generate_with_image_model'])}), ascii->{da2['strategy']}"
    record(check("asset_planner.py (hybrid routing)", a_ok, a_detail))

    # 5g. scene_blueprint.py --demo (closed-form keyframes + camera model + QA gates)
    ok_bp, out_bp = run([sys.executable, "tools/scene_blueprint.py", "--demo"])
    bp_ok = False
    bp_detail = ""
    if ok_bp:
        dbp = json.loads(out_bp)
        kfs = dbp.get("motion_curve", {}).get("closed_form_keyframes", [])
        bp_ok = (len(kfs) == 11) and (abs(kfs[0]["value"]) < 1e-4) and (kfs[-1]["value"] > 0.95) and bool(dbp.get("qa_gates", {}).get("require_startup_canvas_resize_check"))
        bp_detail = f"keyframes={len(kfs)}, end={kfs[-1]['value'] if kfs else None}"
    record(check("scene_blueprint.py --demo", bp_ok, bp_detail))

    # 5h. capture_and_diff.py --manifest (deterministic responsive capture matrix)
    ok_cp, out_cp = run([sys.executable, "tools/capture_and_diff.py", "--manifest"])
    cp_ok = False
    cp_detail = ""
    if ok_cp:
        dcp = json.loads(out_cp)
        cp_ok = dcp["total_captures"] == 30 and len(dcp["assertions"]) >= 4
        cp_detail = f"captures={dcp['total_captures']}, playwright={dcp['playwright_available']}"
    record(check("capture_and_diff.py --manifest", cp_ok, cp_detail))

    # 5i. analyze_motion.py camera zoom + hard shot-cut detection (real synthetic frames)
    cam_cut_code = r"""
import json, sys, cv2, numpy as np
sys.path.insert(0, 'tools')
from analyze_motion import detect_shot_cuts, estimate_camera_motion
rng = np.random.default_rng(7)
tex = rng.integers(30, 225, (180, 240, 3), dtype=np.uint8)
tex = cv2.GaussianBlur(tex, (3, 3), 0)
# Camera zoom clip (1.0 -> 1.18x)
zframes = []
for s in [1.0, 1.06, 1.12, 1.18]:
    M = cv2.getRotationMatrix2D((120, 90), 0, s)
    zframes.append(cv2.warpAffine(tex, M, (240, 180)))
cam = estimate_camera_motion(zframes)
# Hard cut clip (blue/warm texture -> solid dark green)
cframes = [tex.copy() for _ in range(5)] + [np.full((180, 240, 3), (20, 120, 20), dtype=np.uint8) for _ in range(5)]
cuts = detect_shot_cuts(cframes, 30.0)
print(json.dumps({"cam": cam["camera_vs_ui_hint"], "zoom": cam["zoom_ratio"], "cuts": len(cuts["cuts"]), "shots": len(cuts["shots"])}))
"""
    ok_cc, out_cc = run([sys.executable, "-c", cam_cut_code])
    cc_ok = False
    cc_detail = ""
    if ok_cc:
        dcc = json.loads(out_cc)
        cc_ok = (dcc["cam"] == "camera_zoom") and (dcc["zoom"] > 1.10) and (dcc["cuts"] == 1) and (dcc["shots"] == 2)
        cc_detail = f"cam={dcc['cam']} ({dcc['zoom']}x), cuts={dcc['cuts']}, shots={dcc['shots']}"
    record(check("analyze_motion (camera zoom + shot cuts)", cc_ok, cc_detail))

    # 5j. Open-source bridges & GBNF grammar (Bob v2.0 MIT, Sculta MIT, Firecrawl external-CLI only)
    ok_bb, out_bb = run([sys.executable, "tools/bob_bridge.py", "--status"])
    bb_ok = False
    bb_detail = ""
    if ok_bb:
        dbb = json.loads(out_bb)
        bb_ok = (dbb.get("license") == "MIT") and (len(dbb.get("templates", [])) >= 4)
        bb_detail = f"installed={dbb['installed']}, ver={dbb.get('version')}"
    record(check("bob_bridge.py --status", bb_ok, bb_detail))

    ok_sc, out_sc = run([sys.executable, "tools/sculta_bridge.py", "--status"])
    sc_ok = False
    sc_detail = ""
    if ok_sc:
        dsc = json.loads(out_sc)
        sc_ok = dsc.get("license") == "MIT"
        sc_detail = f"available={dsc['available']}, mode={dsc['mode']}"
    record(check("sculta_bridge.py --status", sc_ok, sc_detail))

    ok_ri, out_ri = run([sys.executable, "tools/research_ingest.py", "--status"])
    ri_ok = False
    ri_detail = ""
    if ok_ri:
        dri = json.loads(out_ri)
        ri_ok = "Zero AGPL" in dri.get("license_boundary", "")
        ri_detail = f"npx={dri['npx_available']}, fallback=urllib"
    record(check("research_ingest.py --status", ri_ok, ri_detail))

    ok_tp, out_tp = run([sys.executable, "tools/engine_registry.py", "--topic", "physics"])
    tp_ok = False
    tp_detail = ""
    if ok_tp:
        dtp = json.loads(out_tp)
        tp_ok = (dtp.get("topic") == "physics") and (len(dtp.get("engines", [])) >= 1)
        tp_detail = f"engines={len(dtp.get('engines', []))}"
    record(check("engine_registry.py --topic", tp_ok, tp_detail))

    gbnf = ROOT / "grammar" / "motion_blueprint.gbnf"
    g_txt = gbnf.read_text(encoding="utf-8") if gbnf.exists() else ""
    g_ok = gbnf.exists() and ("root ::=" in g_txt) and ("keyframes" in g_txt)
    record(check("grammar/motion_blueprint.gbnf", g_ok, f"{gbnf.stat().st_size} bytes" if gbnf.exists() else "missing"))

    ok_pa, out_pa = run([sys.executable, "tools/pre_handoff_audit.py", "--demo"])
    pa_detail = ""
    if ok_pa:
        dpa = json.loads(out_pa)
        pa_detail = f"caught={dpa['bad_caught_blockers']}, clean_ok={dpa['good_ok']}"
    record(check("pre_handoff_audit.py --demo", ok_pa, pa_detail))

    # 5k. neural_tracker.py --status + CPU LK dense-grid smoke test on synthetic shifted video
    ok_nt, out_nt = run([sys.executable, "tools/neural_tracker.py", "--status"])
    nt_detail = ""
    if ok_nt:
        dnt = json.loads(out_nt)
        nt_detail = f"backend={dnt['active_default_backend']}, gpu={dnt['gpu_hardware']['name'] if dnt.get('gpu_hardware') else 'none'}"
    record(check("neural_tracker.py --status", ok_nt, nt_detail))

    with tempfile.TemporaryDirectory() as td:
        mv = Path(td) / "shift.mp4"
        mk = (
            f"import cv2, numpy as np; rng=np.random.default_rng(3); "
            f"bg=cv2.GaussianBlur(rng.integers(40,220,(120,160,3),dtype=np.uint8),(3,3),0); "
            f"w=cv2.VideoWriter(r'{mv}', cv2.VideoWriter_fourcc(*'mp4v'), 30, (160,120)); "
            f"[w.write(cv2.warpAffine(bg, np.float32([[1,0,i*2],[0,1,0]]), (160,120))) for i in range(8)]; w.release()"
        )
        ok_mv, _ = run([sys.executable, "-c", mk])
        ok_trk, out_trk = run([sys.executable, "tools/neural_tracker.py", str(mv), "--mode", "cpu", "--grid", "3", "--max-frames", "8"]) if ok_mv else (False, "gen fail")
        trk_ok = False
        trk_detail = ""
        if ok_trk:
            dtrk = json.loads(out_trk)
            trk_ok = dtrk["backend"] == "cpu-lk-farneback" and dtrk["grid_points"] == 9 and dtrk["peak_mean_speed_px_frame"] > 0.5
            trk_detail = f"pts={dtrk['grid_points']}, survived={dtrk['survived_ratio']}, peak={dtrk['peak_mean_speed_px_frame']}"
        record(check("neural_tracker.py (CPU LK track)", trk_ok, trk_detail))

    # 5l. Compiled Rust/WASM engine runtime test (`rust/vim-physics/pkg/vim_physics.wasm`)
    ok_hf, out_hf = run([sys.executable, "tools/hyperframes_bridge.py", "--status"])
    hf_detail = ""
    if ok_hf:
        dhf = json.loads(out_hf)
        hf_detail = f"npx={dhf['npx_available']}, ffmpeg={dhf['ffmpeg_available']}"
    record(check("hyperframes_bridge.py --status", ok_hf and "Apache-2.0" in out_hf, hf_detail))

    wasm_path = ROOT / "rust" / "vim-physics" / "pkg" / "vim_physics.wasm"
    if wasm_path.exists():
        wjs = (
            "import fs from 'node:fs';"
            "const b = fs.readFileSync('./rust/vim-physics/pkg/vim_physics.wasm');"
            "const { instance } = await WebAssembly.instantiate(b);"
            "const e = instance.exports;"
            "const sx = e.vim_exact_spring_x(0,0,100,0.1,0.5);"
            "const mj = e.vim_minimum_jerk(0.5);"
            "const fl = e.vim_project_flick(0,1000,0.99);"
            "if (!(sx > 95 && sx < 100.1 && Math.abs(mj - 0.5) < 1e-5 && fl > 90)) process.exit(1);"
            "console.log(`bytes=${b.length} sx=${sx.toFixed(2)} mj=${mj.toFixed(2)} fl=${fl.toFixed(1)}`);"
        )
        ok_w, out_w = run(["node", "--input-type=module", "-e", wjs])
        record(check("rust/vim-physics WASM runtime", ok_w, out_w.splitlines()[-1] if out_w else "wasm failed"))
    else:
        record(check("rust/vim-physics WASM runtime", False, "pkg/vim_physics.wasm missing"))

    # 6. Node.js ES module checks — dynamically verifies EVERY engine in components/registry.json
    node_script = """
import fs from 'node:fs';
import { DampedSpring, PRESETS, exactCriticallyDampedSpring, Inertializer, projectFlickTarget, rubberBand } from './components/spring.js';
import { computePopoverNotchGeometry, computePopoverFrameState } from './components/PopoverNotchCard.js';
import { FOLD_VERTEX_SHADER, FOLD_FRAGMENT_SHADER } from './components/CurvedFoldCard.js';
import { NOTCH_FRAGMENT_SHADER } from './components/LiquidNotchSDF.js';
import { MaterialParticles, projectIsometric } from './components/MaterialParticles.js';
import { odometerTransforms } from './components/OdometerDigit.js';
import { fbm, classifyFieldCell } from './components/TopoGlyphField.js';

const reg = JSON.parse(fs.readFileSync('./components/registry.json', 'utf8'));
for (const eng of reg.engines) {
  const mod = await import('./' + eng.file);
  for (const exp of eng.exports || []) {
    if (!(exp in mod)) throw new Error(`Missing export ${exp} in ${eng.file}`);
  }
}

const s = new DampedSpring({ ...PRESETS.popover, initial: 0 });
s.setTarget(1); for (let i=0;i<120;i++) s.step(1/60);
if (Math.abs(s.position - 1) > 0.01) throw new Error('spring settle');

const inert = new Inertializer(0.1);
inert.transition(10, 5, 100, 0);
const t0 = inert.step(0, 100, 0);
const t1 = inert.step(1.0, 100, 0);
if (Math.abs(t0.x - 10) > 1e-5 || Math.abs(t1.x - 100) > 1e-2) throw new Error('inertializer');

const drop = exactCriticallyDampedSpring(0, 0, 100, 0.1, 0.5);
if (!(drop.x > 95 && drop.x <= 100.01)) throw new Error('exact spring');

const geo = computePopoverNotchGeometry({ containerWidth: 430, calLeft: 24, calTop: 260, calWidth: 382, calHeight: 330, anchorCx: 215, anchorCy: 515, anchorHeight: 41 });
const st = computePopoverFrameState(0.45);
if (!geo.pathD.startsWith('M ') || st.contentOpacity !== 0) throw new Error('popover');

const p = new MaterialParticles({ count: 20 });
p.setHomes(Array.from({length:20}, (_,i)=>[i,i]), { snap: true });
p.step(1/60, { x: 5, y: 5, vx: 1, vy: 0, active: true });
if (!FOLD_VERTEX_SHADER || !FOLD_FRAGMENT_SHADER || !NOTCH_FRAGMENT_SHADER) throw new Error('shaders');
if (projectIsometric(10, 0)[0] !== 8.85) throw new Error('iso');
if (!odometerTransforms(0.5, 1).blur) throw new Error('odo');
if (projectFlickTarget(0, 1000, 0.99) < 90 || rubberBand(500, 400, 0.55) >= 400) throw new Error('fluid');
const fval = fbm(1.2, 2.3);
const gShore = classifyFieldCell(0.41, 4, 5, 1.0, 0.5, ['V','E','L','U','M']);
if (!(fval > 0 && fval < 1.2) || !gShore || gShore.tier !== 1) throw new Error('topo glyph');
console.log(`${reg.engines.length}/${reg.engines.length} registered JS engines verified`);
"""
    ok, out = run(["node", "--input-type=module", "-e", node_script])
    record(check("components/*.js (Node ESM)", ok, out.splitlines()[-1] if out else ""))

    # 7. SVG XML & README links
    svgs = sorted((ROOT / "assets").glob("*.svg"))
    svg_ok = True
    bad_svg = []
    for sp in svgs:
        try:
            ET.parse(sp)
        except Exception as exc:
            svg_ok = False
            bad_svg.append(f"{sp.name}: {exc}")
    record(check("assets/*.svg XML", svg_ok, f"{len(svgs)} SVGs valid" if svg_ok else ", ".join(bad_svg)))

    md = (ROOT / "README.md").read_text(encoding="utf-8")
    links = sorted({l for l in re.findall(r"\]\(([^)#]+)\)", md) if not l.startswith(("http://", "https://", "mailto:"))})
    broken = [l for l in links if not (ROOT / l).exists()]
    record(check("README.md local links", not broken, f"{len(links)} checked, broken={broken}"))

    # 8. Optional global skill sync check
    if GLOBAL_SKILL.exists():
        drift = []
        for rel in ["SKILL.md", "LESSONS.md", "DATA.md", "BENCHMARK.md", "EVOLUTION.md", "memory/history.jsonl", "components/registry.json", "components/spring.js", "components/PopUpBookFold.js", "components/ExplodedAssembly.js", "components/ScrollWorldCamera.js", "components/IsometricAnatomy.js", "tools/zeroframe_test.py", "tools/evolve.py", "tools/extract_tokens.py", "tools/engine_registry.py", "tools/stack_selector.py", "tools/asset_planner.py", "tools/scene_blueprint.py", "tools/capture_and_diff.py", "tools/bob_bridge.py", "tools/sculta_bridge.py", "tools/research_ingest.py", "tools/hyperframes_bridge.py", "tools/pre_handoff_audit.py", "tools/neural_tracker.py", "grammar/motion_blueprint.gbnf", "research/STACK_DECISION_MATRIX.md", "research/ASSET_GENERATION.md", "research/KNOWLEDGE_CANON.md", "research/OPEN_SOURCE_INTEGRATIONS.md", "research/PRE_HANDOFF_GATE.md", "research/UI_TASTE_AND_CRAFT.md", "research/LESSONS_ARCHIVE.md"]:
            src = ROOT / rel
            dst = GLOBAL_SKILL / rel
            if not dst.exists() or src.read_bytes() != dst.read_bytes():
                drift.append(rel)
        record(check("Global skill sync", not drift, "in sync" if not drift else f"out of sync: {drift}"))
    else:
        print("[SKIP] Global skill sync — folder not found on this machine")

    print(f"\nSummary: {passed} passed, {failed} failed")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
