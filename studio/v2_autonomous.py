"""Abaqus Agent Studio v2.0 — Autonomous Engineering Loop Engines.

1. Interactive 3D ODB Stress Field Extractor (reuses post/export_odb_mesh.py -> abaqus-agent-mesh/2 JSON)
2. Standalone Shareable Interactive 3D Stress HTML Exporter (double-click in browser, NO Abaqus needed!)
3. Autonomous Physics-Guided Design Optimization Loop (multi-iteration real Abaqus 2021 weight minimization
   under simultaneous Mises stress & tip deflection constraints)
4. Multi-Round Autonomous Self-Healing Loop (SyntaxCheck -> Guard -> Patch -> Solve -> Verify up to N rounds)
"""

from __future__ import annotations

import json
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any

from studio.advanced import STUDIO_WORK, run_inp_syntaxcheck
from studio.engine import (
    ROOT,
    analyze_failure_bundle,
    default_cantilever_spec,
    parse_sta_trajectory,
)
from tools.abaqus_cmd import get_abaqus_cmd

EXPORT_ODB_MESH = ROOT / "post" / "export_odb_mesh.py"
THREE_JS_PATH = ROOT / "frontend" / "vendor" / "three.min.js"
ORBIT_JS_PATH = ROOT / "frontend" / "vendor" / "OrbitControls.js"
STEEL_DENSITY_G_MM3 = 7.85e-3  # 7.85 g/cm^3 = 0.00785 g/mm^3


# ── 1. Real 3D ODB Stress Field Extractor ────────────────────────────────────

def find_builtin_3d_meshes() -> dict[str, dict[str, Any]]:
    """Locate real pre-computed or extractable Abaqus 2021 3D stress meshes."""
    entries: dict[str, dict[str, Any]] = {}

    # 0. Real Industrial STEP L-Bracket FSD Result (100x80x50mm, 2 bores + fillet, C3D10)
    lb_mesh = ROOT / "data" / "samples" / "l_bracket_fsd_mesh.json"
    if lb_mesh.is_file():
        entries["l_bracket_fsd"] = {
            "id": "l_bracket_fsd",
            "title": "STEP 工业 L 型支架 FSD (C3D10 自动求解 · Mises 124.9 MPa · SF=1.88)",
            "mesh_json": lb_mesh,
            "odb_path": None,
        }

    # 1. Real 3-part Bearing Block Assembly (57,030 nodes, real contact + Mises stress!)
    bb_meshes = list((ROOT / "cases" / "bearing_block" / "runs").glob("*/mesh.json"))
    pub_bb = ROOT / "data" / "samples" / "bearing_block_mesh.json"
    if bb_meshes:
        entries["bearing_block"] = {
            "id": "bearing_block",
            "title": "3部件工业轴承座装配 (BearingBlock · 4步接触真实 Mises 场)",
            "mesh_json": bb_meshes[0],
            "odb_path": bb_meshes[0].parent / "BearingBlock.odb",
        }
    elif pub_bb.is_file():
        entries["bearing_block"] = {
            "id": "bearing_block",
            "title": "3部件工业轴承座装配 (BearingBlock · 4步接触真实 Mises 场)",
            "mesh_json": pub_bb,
            "odb_path": None,
        }

    # 2. Plate with Hole (real stress concentration Kt ~ 3.0)
    ph_dir = ROOT / "artifacts" / "winpc_sprint_20261128" / "demo3_odb_report" / "run_plate_hole"
    ph_odb = next((p for p in ph_dir.glob("*.odb") if "syntaxcheck" not in p.name.lower()), None) if ph_dir.exists() else None
    if ph_odb is None:
        fallback = ROOT / "course" / "materials" / "module5" / "cases" / "PlateWithHole.odb"
        ph_odb = fallback if fallback.exists() else None
    if ph_odb is not None:
        entries["plate_hole"] = {
            "id": "plate_hole",
            "title": "开孔板拉伸 (PlateWithHole · 孔边应力集中 295.6 MPa 3D 场)",
            "mesh_json": ph_dir / "mesh.json" if (ph_dir / "mesh.json").exists() else None,
            "odb_path": ph_odb,
        }

    # 3. 3D Cantilever Beam (C3D20R)
    c_dir = ROOT / "artifacts" / "winpc_sprint_20261128" / "demo3_odb_report" / "run_cantilever"
    c_odb = next((p for p in c_dir.glob("*.odb") if "syntaxcheck" not in p.name.lower()), None) if c_dir.exists() else None
    if c_odb is None:
        fallback = ROOT / "course" / "materials" / "module5" / "cases" / "Cantilever.odb"
        c_odb = fallback if fallback.exists() else None
    if c_odb is not None:
        entries["cantilever"] = {
            "id": "cantilever",
            "title": "3D 悬臂梁弯曲 (Cantilever · C3D20R 真实位移与 Mises 场)",
            "mesh_json": c_dir / "mesh.json" if (c_dir / "mesh.json").exists() else None,
            "odb_path": c_odb,
        }

    return entries


def extract_odb_3d_mesh(odb_path: Path, out_json: Path | None = None) -> dict[str, Any]:
    """Run real `abaqus python post/export_odb_mesh.py` on ANY .odb to get 3D surface + Mises + U."""
    odb_path = Path(odb_path).resolve()
    if not odb_path.is_file():
        raise FileNotFoundError(f"ODB not found: {odb_path}")

    abq = get_abaqus_cmd()
    if not abq:
        raise RuntimeError("未检测到本地 Abaqus 命令，无法实时提取 .odb 3D 应力场。")

    if out_json is None:
        run_dir = STUDIO_WORK / ("mesh3d_" + uuid.uuid4().hex[:8])
        run_dir.mkdir(parents=True, exist_ok=True)
        out_json = run_dir / "mesh.json"
    else:
        out_json.parent.mkdir(parents=True, exist_ok=True)

    proc = subprocess.run(
        [abq, "python", str(EXPORT_ODB_MESH), "--", str(odb_path), str(out_json)],
        cwd=str(out_json.parent),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=180,
    )
    if not out_json.is_file():
        raise RuntimeError(f"3D ODB 应力场提取失败：{proc.stdout[-400:]} {proc.stderr[-400:]}")
    return json.loads(out_json.read_text(encoding="utf-8"))


def load_3d_mesh_for_case(case_id: str) -> dict[str, Any]:
    """Load (or extract & cache) real 3D ODB stress mesh for a built-in case or studio run."""
    # Check if case_id is a studio run_id inside STUDIO_WORK
    safe_id = "".join(c for c in case_id if c.isalnum() or c in ("_", "-"))
    studio_mesh = STUDIO_WORK / safe_id / "mesh.json"
    if studio_mesh.is_file():
        data = json.loads(studio_mesh.read_text(encoding="utf-8"))
        data["case_id"] = safe_id
        data["title"] = f"真机优化/求解结果 ({safe_id})"
        return data

    entries = find_builtin_3d_meshes()
    if case_id not in entries:
        raise FileNotFoundError(f"Unknown 3D stress case: {case_id}")
    entry = entries[case_id]
    mesh_fp = entry.get("mesh_json")
    if mesh_fp and Path(mesh_fp).is_file():
        data = json.loads(Path(mesh_fp).read_text(encoding="utf-8"))
    else:
        cache_fp = STUDIO_WORK / "mesh_cache" / f"{case_id}_mesh.json"
        if cache_fp.is_file():
            data = json.loads(cache_fp.read_text(encoding="utf-8"))
        else:
            data = extract_odb_3d_mesh(Path(entry["odb_path"]), cache_fp)
    data["case_id"] = case_id
    data["title"] = entry["title"]
    return data


# ── 2. Standalone Shareable Interactive 3D Stress HTML Report ────────────────

def build_standalone_3d_html(
    mesh_data: dict[str, Any],
    title: str = "Abaqus Interactive 3D Stress Report",
    meta: dict[str, Any] | None = None,
) -> str:
    """Generate a single self-contained HTML file with inline Three.js + real 3D Mises stress field & deformation slider.

    Double-click in Chrome/Edge on ANY PC/Mac (NO Abaqus, NO internet, NO server required!)
    to rotate the 3D Mises contour, switch Mises/|U|, animate deformation, toggle Light/Dark mode,
    export PNG snapshot, and share with bosses/professors/clients (with subtle viral GitHub CTA).
    """
    three_src = THREE_JS_PATH.read_text(encoding="utf-8") if THREE_JS_PATH.is_file() else ""
    orbit_src = ORBIT_JS_PATH.read_text(encoding="utf-8") if ORBIT_JS_PATH.is_file() else ""
    compact_mesh = json.dumps(
        {
            "nodes": mesh_data.get("nodes", []),
            "tris": mesh_data.get("tris", []),
            "fields": mesh_data.get("fields", {}),
            "displacement": mesh_data.get("displacement", []),
            "bbox": mesh_data.get("bbox"),
        },
        separators=(",", ":"),
    )
    mises_info = (mesh_data.get("fields") or {}).get("mises") or {}
    u_info = (mesh_data.get("fields") or {}).get("u_mag") or {}
    mises_max = mises_info.get("max", 0.0)
    u_max = u_info.get("max", 0.0)
    node_cnt = len(mesh_data.get("nodes", [])) // 3
    tri_cnt = len(mesh_data.get("tris", [])) // 3

    extra_html = ""
    if meta:
        sf = meta.get("safety_factor")
        verdict = meta.get("verdict", "")
        v_col = "#4ade80" if verdict == "PASS" else "#f87171"
        extra_html = (
            f"<br/>材料：<b>{meta.get('material', '')}</b> ｜ 质量：<b>{meta.get('mass_g', '')} g</b>"
            f"<br/>安全系数：<b style='color:{v_col}'>SF = {sf} ({verdict})</b>"
        )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<title>{title} — Interactive 3D FEA Report</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: "Microsoft YaHei", system-ui, sans-serif; background: #080c14; color: #f1f5f9; overflow: hidden; }}
  #hud {{ position: fixed; top: 16px; left: 16px; z-index: 10; background: rgba(15,22,36,0.9);
    backdrop-filter: blur(10px); border: 1px solid rgba(56,189,248,0.38); border-radius: 12px;
    padding: 14px 18px; width: 340px; box-shadow: 0 12px 32px rgba(0,0,0,0.45); }}
  h1 {{ font-size: 15px; color: #38bdf8; margin-bottom: 6px; }}
  .meta {{ font-size: 12px; color: #94a3b8; margin-bottom: 10px; line-height: 1.55; }}
  .meta b {{ color: #f1f5f9; }}
  .ctrl {{ margin-top: 8px; font-size: 12px; display: flex; flex-direction: column; gap: 4px; }}
  input[type=range] {{ width: 100%; accent-color: #38bdf8; }}
  .btns {{ display: flex; gap: 6px; margin-top: 8px; flex-wrap: wrap; }}
  button {{ flex: 1; padding: 6px 8px; border-radius: 7px; border: 1px solid rgba(148,163,184,0.28);
    background: #151f33; color: #f1f5f9; cursor: pointer; font-size: 11.5px; font-weight: 600; white-space: nowrap; }}
  button.active {{ background: #2563eb; border-color: #38bdf8; }}
  #legend {{ position: fixed; right: 20px; top: 50%; transform: translateY(-50%); z-index: 10;
    background: rgba(15,22,36,0.88); border: 1px solid rgba(148,163,184,0.22); border-radius: 10px;
    padding: 12px; font-size: 11.5px; text-align: center; color: #f1f5f9; }}
  .bar {{ width: 18px; height: 220px; margin: 8px auto; border-radius: 4px;
    background: linear-gradient(to top, #0000ff, #00ffff, #00ff00, #ffff00, #ff0000); }}
  #brand-badge {{ position: fixed; bottom: 14px; right: 18px; z-index: 10;
    background: rgba(15,22,36,0.86); border: 1px solid rgba(56,189,248,0.32); border-radius: 999px;
    padding: 6px 14px; font-size: 11.5px; color: #cbd5e1; display: flex; align-items: center; gap: 8px; }}
  #brand-badge a {{ color: #38bdf8; text-decoration: none; font-weight: 700; }}
  #canvas-wrap {{ width: 100vw; height: 100vh; }}
</style>
<script>{three_src}</script>
<script>{orbit_src}</script>
</head>
<body>
<div id="hud">
  <h1>{title}</h1>
  <div class="meta">
    实机 Abaqus ODB 3D 交互报告（无需安装 Abaqus）<br/>
    外表面节点：<b>{node_cnt}</b> ｜ 三角面片：<b>{tri_cnt}</b><br/>
    最大 Mises：<b>{mises_max:.3f} MPa</b> ｜ 最大位移：<b>{u_max:.5g} mm</b>{extra_html}
  </div>
  <div class="btns">
    <button id="b-mises" class="active">Mises 应力</button>
    <button id="b-umag">位移 |U|</button>
    <button id="b-anim">▶ 动画</button>
  </div>
  <div class="btns">
    <button id="b-bg">☀️ 报告白底</button>
    <button id="b-snap">📷 导出高清图</button>
  </div>
  <div class="ctrl">
    <span>变形放大倍数：<b id="v-scale">Auto</b></span>
    <input type="range" id="s-scale" min="0" max="100" value="35" />
  </div>
</div>
<div id="legend">
  <div id="l-title">S, Mises (MPa)</div>
  <div id="l-max">{mises_max:.2f}</div>
  <div class="bar"></div>
  <div id="l-min">0.00</div>
</div>
<div id="brand-badge">
  <span>Generated by <b>Abaqus Agent v3.0</b> · 零安装 3D 有限元报告</span>
  <a href="https://github.com/Tomsabay/abaqus_agent" target="_blank" rel="noopener">⭐ Star on GitHub</a>
</div>
<div id="canvas-wrap"></div>
<script>
const MESH = {compact_mesh};
function rainbow(t) {{
  t = Math.max(0, Math.min(1, t));
  let r=0, g=0, b=0;
  if (t < 0.25) {{ b = 1; g = t / 0.25; }}
  else if (t < 0.5) {{ g = 1; b = 1 - (t - 0.25) / 0.25; }}
  else if (t < 0.75) {{ g = 1; r = (t - 0.5) / 0.25; }}
  else {{ r = 1; g = 1 - (t - 0.75) / 0.25; }}
  return [r, g, b];
}}
const wrap = document.getElementById('canvas-wrap');
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(42, innerWidth/innerHeight, 0.01, 50000);
const renderer = new THREE.WebGLRenderer({{ antialias: true, preserveDrawingBuffer: true }});
renderer.setSize(innerWidth, innerHeight);
renderer.setClearColor(0x080c14);
wrap.appendChild(renderer.domElement);
const controls = new THREE.OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
scene.add(new THREE.AmbientLight(0xffffff, 0.78));
const dl = new THREE.DirectionalLight(0xffffff, 0.65); dl.position.set(1, 2, 1.5); scene.add(dl);

const baseNodes = new Float32Array(MESH.nodes);
const disp = new Float32Array(MESH.displacement || new Array(baseNodes.length).fill(0));
const posArr = new Float32Array(baseNodes);
const geo = new THREE.BufferGeometry();
geo.setAttribute('position', new THREE.BufferAttribute(posArr, 3));
geo.setIndex(MESH.tris);
geo.computeBoundingBox();
const bb = geo.boundingBox;
const center = bb.getCenter(new THREE.Vector3());
const size = bb.getSize(new THREE.Vector3());
const maxDim = Math.max(size.x, size.y, size.z, 1);
let maxU = 0;
for (let i = 0; i < disp.length; i += 3) {{
  const m = Math.hypot(disp[i], disp[i+1], disp[i+2]);
  if (m > maxU) maxU = m;
}}
const autoScaleMax = maxU > 1e-12 ? (maxDim * 0.22) / maxU : 1.0;

const colorArr = new Float32Array(baseNodes.length);
geo.setAttribute('color', new THREE.BufferAttribute(colorArr, 3));
const mat = new THREE.MeshPhongMaterial({{ vertexColors: true, side: THREE.DoubleSide, shininess: 35 }});
const mesh = new THREE.Mesh(geo, mat);
mesh.position.set(-center.x, -center.y, -center.z);
scene.add(mesh);
const wire = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({{ color: 0x0f172a, wireframe: true, transparent: true, opacity: 0.16 }}));
wire.position.copy(mesh.position);
scene.add(wire);

camera.position.set(maxDim * 1.35, maxDim * 0.95, maxDim * 1.45);
controls.update();

let curField = 'mises', animating = false, phase = 0, lightBg = false;
function applyField(name) {{
  curField = name;
  const f = (MESH.fields || {{}})[name] || {{ values: [], min: 0, max: 1 }};
  const vals = f.values || [], mn = f.min || 0, mx = Math.max(f.max || 1, mn + 1e-12);
  for (let i = 0; i < vals.length; i++) {{
    const [r, g, b] = rainbow((vals[i] - mn) / (mx - mn));
    colorArr[i*3] = r; colorArr[i*3+1] = g; colorArr[i*3+2] = b;
  }}
  geo.attributes.color.needsUpdate = true;
  document.getElementById('l-title').textContent = name === 'mises' ? 'S, Mises (MPa)' : 'U, Magnitude (mm)';
  document.getElementById('l-max').textContent = mx.toPrecision(4);
  document.getElementById('l-min').textContent = mn.toPrecision(3);
}}
function applyDeform(frac) {{
  const s = frac * autoScaleMax;
  for (let i = 0; i < baseNodes.length; i++) posArr[i] = baseNodes[i] + disp[i] * s;
  geo.attributes.position.needsUpdate = true;
  geo.computeVertexNormals();
  document.getElementById('v-scale').textContent = s.toFixed(1) + '×';
}}
applyField('mises');
applyDeform(0.35);

document.getElementById('b-mises').onclick = () => {{ applyField('mises'); document.getElementById('b-mises').classList.add('active'); document.getElementById('b-umag').classList.remove('active'); }};
document.getElementById('b-umag').onclick = () => {{ applyField('u_mag'); document.getElementById('b-umag').classList.add('active'); document.getElementById('b-mises').classList.remove('active'); }};
document.getElementById('b-anim').onclick = (e) => {{ animating = !animating; e.target.classList.toggle('active', animating); e.target.textContent = animating ? '⏸ 暂停' : '▶ 动画'; }};
document.getElementById('b-bg').onclick = (e) => {{
  lightBg = !lightBg;
  renderer.setClearColor(lightBg ? 0xffffff : 0x080c14);
  e.target.textContent = lightBg ? '🌙 深色护眼' : '☀️ 报告白底';
}};
document.getElementById('b-snap').onclick = () => {{
  renderer.render(scene, camera);
  const a = document.createElement('a');
  a.download = 'abaqus_3d_stress_snapshot.png';
  a.href = renderer.domElement.toDataURL('image/png');
  a.click();
}};
document.getElementById('s-scale').oninput = (e) => {{ animating = false; applyDeform(Number(e.target.value) / 100); }};

function tick() {{
  requestAnimationFrame(tick);
  if (animating) {{ phase += 0.05; applyDeform((Math.sin(phase) * 0.5 + 0.5) * 0.85); }}
  controls.update();
  renderer.render(scene, camera);
}}
tick();
addEventListener('resize', () => {{ camera.aspect = innerWidth/innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight); }});
</script>
</body>
</html>"""


# ── 3. Autonomous Physics-Guided Design Optimization Loop (REAL Abaqus!) ─────

def run_autonomous_design_optimization(
    *,
    length_mm: float = 100.0,
    load_n: float = 500.0,
    max_mises_mpa: float = 180.0,
    max_deflection_mm: float = 0.8,
    max_iterations: int = 3,
    init_w_mm: float = 18.0,
    init_h_mm: float = 18.0,
) -> dict[str, Any]:
    """Autonomous closed-loop minimum-weight cantilever design on REAL local Abaqus 2021.

    Every iteration builds a real C3D20R model, solves it in Abaqus/Standard, extracts
    real ODB KPIs (MISES_MAX, U_tip), checks exact engineering constraints, and applies
    beam-mechanics sensitivity updates to drive mass down toward the Pareto optimum!
    """
    from agent.orchestrator import AbaqusOrchestrator

    abq = get_abaqus_cmd()
    if not abq:
        raise RuntimeError("未检测到本地 Abaqus 命令，自主真机优化需要本地 Abaqus 求解器。")

    opt_id = "opt_" + uuid.uuid4().hex[:8]
    opt_root = STUDIO_WORK / opt_id
    opt_root.mkdir(parents=True, exist_ok=True)

    # Keep aspect ratio H/W = 1.5 (bending-efficient rectangular section) after iter 1
    w = float(init_w_mm)
    h = float(init_h_mm)
    history: list[dict[str, Any]] = []
    best_feasible: dict[str, Any] | None = None
    t_all = time.time()

    for it in range(1, max(1, min(max_iterations, 5)) + 1):
        iter_dir = opt_root / f"iter_{it}"
        iter_dir.mkdir(parents=True, exist_ok=True)
        mass_g = round(length_mm * w * h * STEEL_DENSITY_G_MM3, 2)
        seed_it = round(max(2.5, min(5.0, min(w, h) / 2.2)), 2)

        spec = default_cantilever_spec(
            L=length_mm, W=round(w, 2), H=round(h, 2), load_n=load_n, seed=seed_it, elem="C3D20R"
        )
        t0 = time.time()
        orch = AbaqusOrchestrator(
            spec_dict=spec,
            workdir=str(iter_dir),
            runner_cfg={"cpus": 2, "export_images": False},
        )
        res = orch.run()
        wall_s = round(time.time() - t0, 2)
        kpis = res.get("kpis") or {}
        mises = float(kpis.get("MISES_MAX", 0.0))
        u_tip = abs(float(kpis.get("U_tip", 0.0)))

        stress_ratio = mises / max_mises_mpa if max_mises_mpa > 0 else 0.0
        defl_ratio = u_tip / max_deflection_mm if max_deflection_mm > 0 else 0.0
        feasible = (res.get("status") == "COMPLETED") and (stress_ratio <= 1.0) and (defl_ratio <= 1.0)

        # Physics-guided decision log for the next iteration
        # Bending stress ~ 1/(W*H^2), deflection ~ 1/(W*H^3). With W = 0.65*H -> sigma ~ 1/H^3, delta ~ 1/H^4.
        target_util = 0.88  # aim for ~88% utilization (12% real engineering safety margin)
        if res.get("status") != "COMPLETED":
            err_msg = (res.get("error") or {}).get("message", "solver failed")
            scale_h = 1.15
            reason = f"本轮求解异常 ({res.get('status')}: {err_msg[:60]}) → 增大截面 {scale_h:.2f}× 重试"
        elif not feasible:
            governing = "应力超限" if stress_ratio >= defl_ratio else "挠度超限"
            scale_h = max((stress_ratio / target_util) ** (1.0 / 3.0), (defl_ratio / target_util) ** (1.0 / 4.0))
            reason = f"{governing} (σ={mises:.1f}/{max_mises_mpa:g} MPa, δ={u_tip:.3f}/{max_deflection_mm:g} mm) → 按弯矩灵敏度放大截面 {scale_h:.2f}×"
        else:
            governing = "应力主导" if stress_ratio >= defl_ratio else "挠度主导"
            scale_h = max((stress_ratio / target_util) ** (1.0 / 3.0), (defl_ratio / target_util) ** (1.0 / 4.0))
            reason = f"全部满足约束 ({governing}利用率 {max(stress_ratio, defl_ratio)*100:.1f}%) → 减重寻优缩放 {scale_h:.2f}×"

        rec = {
            "iteration": it,
            "W_mm": round(w, 2),
            "H_mm": round(h, 2),
            "seed_mm": seed_it,
            "mass_g": mass_g,
            "status": res.get("status"),
            "wall_seconds": wall_s,
            "mises_mpa": round(mises, 2),
            "u_tip_mm": round(u_tip, 5),
            "stress_util_pct": round(stress_ratio * 100.0, 1),
            "defl_util_pct": round(defl_ratio * 100.0, 1),
            "feasible": feasible,
            "agent_decision": reason,
            "iter_dir": str(iter_dir),
        }
        history.append(rec)

        if feasible and (best_feasible is None or rec["mass_g"] < best_feasible["mass_g"]):
            best_feasible = rec

        # Update (W, H) for next iteration: switch to efficient rectangular section (H/W ≈ 1.55)
        if it < max_iterations:
            # Current section equivalent H_eq under W = 0.65 * H
            cur_area_factor = (w * (h ** 2) / 0.65) ** (1.0 / 3.0)
            next_h = max(6.0, min(60.0, cur_area_factor * scale_h))
            next_w = max(5.0, min(40.0, next_h * 0.65))
            # Avoid exact duplicate geometry
            if abs(next_h - h) < 0.3 and abs(next_w - w) < 0.3:
                next_h = round(h * (1.06 if not feasible else 0.94), 2)
                next_w = round(w * (1.06 if not feasible else 0.94), 2)
            w, h = round(next_w, 2), round(next_h, 2)

    winner = best_feasible or history[-1]
    baseline_mass = history[0]["mass_g"]
    mass_saved_pct = round((baseline_mass - winner["mass_g"]) / baseline_mass * 100.0, 1) if baseline_mass > 0 else 0.0

    # Export real 3D Mises stress mesh for the winning optimal design!
    winner_dir = Path(winner["iter_dir"])
    winner_odb = next((p for p in winner_dir.glob("*.odb") if "syntaxcheck" not in p.name.lower()), None)
    mesh_ready = False
    if winner_odb is not None:
        try:
            mesh_out = opt_root / "mesh.json"
            extract_odb_3d_mesh(winner_odb, mesh_out)
            mesh_ready = mesh_out.is_file()
        except Exception:
            mesh_ready = False

    # Strip internal absolute dir paths from API response
    clean_history = [{k: v for k, v in h_item.items() if k != "iter_dir"} for h_item in history]
    clean_winner = {k: v for k, v in winner.items() if k != "iter_dir"}

    result = {
        "opt_id": opt_id,
        "total_wall_seconds": round(time.time() - t_all, 2),
        "targets": {
            "length_mm": length_mm,
            "load_n": load_n,
            "max_mises_mpa": max_mises_mpa,
            "max_deflection_mm": max_deflection_mm,
        },
        "iterations": clean_history,
        "best_design": clean_winner,
        "baseline_mass_g": baseline_mass,
        "mass_saved_pct": mass_saved_pct,
        "mesh_3d_case_id": opt_id if mesh_ready else None,
    }
    (opt_root / "optimization_summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


# ── 4. Multi-Round Autonomous Self-Healing Loop ──────────────────────────────

def run_multi_round_auto_heal(inp_text: str, max_rounds: int = 3) -> dict[str, Any]:
    """Autonomous multi-round self-healing loop on REAL Abaqus 2021.

    Round loop: syntaxcheck -> diagnose -> patch -> solve -> verify .sta -> repeat until COMPLETED!
    Handles cascading multi-fault decks (e.g. missing density / unit trap + force-control divergence).
    """
    abq = get_abaqus_cmd()
    if not abq:
        raise RuntimeError("未检测到本地 Abaqus 命令。")

    loop_id = "loop_" + uuid.uuid4().hex[:8]
    loop_dir = STUDIO_WORK / loop_id
    loop_dir.mkdir(parents=True, exist_ok=True)

    cur_inp = inp_text
    rounds: list[dict[str, Any]] = []
    t_all = time.time()
    final_completed = False

    for r in range(1, max(1, min(max_rounds, 4)) + 1):
        rdir = loop_dir / f"round_{r}"
        rdir.mkdir(parents=True, exist_ok=True)
        job = f"HealR{r}"
        inp_fp = rdir / f"{job}.inp"
        inp_fp.write_text(cur_inp, encoding="utf-8")

        # Step A: Fast syntaxcheck first
        syn = run_inp_syntaxcheck(cur_inp, f"{job}.inp")
        if not syn["passed"]:
            patch = (syn["diagnosis"] or {}).get("auto_patch")
            rounds.append({
                "round": r,
                "phase": "syntaxcheck",
                "status": "FAILED_SYNTAX",
                "wall_seconds": syn["wall_seconds"],
                "errors": syn["errors"][:4],
                "patch_applied": patch["summary"] if patch else None,
                "diff": patch["diff"] if patch else "",
            })
            if patch and patch.get("patched_inp"):
                cur_inp = patch["patched_inp"]
                continue
            break

        # Step B: Real Abaqus/Standard Solve
        t0 = time.time()
        subprocess.run(
            [abq, f"job={job}", f"input={inp_fp.name}", "interactive"],
            cwd=str(rdir),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=240,
        )
        wall_s = round(time.time() - t0, 2)
        sta_text = (rdir / f"{job}.sta").read_text(encoding="utf-8", errors="replace") if (rdir / f"{job}.sta").exists() else ""
        msg_text = (rdir / f"{job}.msg").read_text(encoding="utf-8", errors="replace") if (rdir / f"{job}.msg").exists() else ""
        traj = parse_sta_trajectory(sta_text)

        if traj["completed"]:
            final_completed = True
            rounds.append({
                "round": r,
                "phase": "solve",
                "status": "COMPLETED",
                "wall_seconds": wall_s,
                "increments": traj["increments"],
                "cutbacks": traj["cutbacks"],
                "patch_applied": None,
                "diff": "",
            })
            break

        diag = analyze_failure_bundle(msg_text=msg_text, sta_text=sta_text, inp_text=cur_inp)
        patch = diag.get("auto_patch")
        rounds.append({
            "round": r,
            "phase": "solve",
            "status": "DIVERGED",
            "wall_seconds": wall_s,
            "increments": traj["increments"],
            "cutbacks": traj["cutbacks"],
            "final_step_time": traj["final_step_time"],
            "root_cause": diag["findings"][0]["title"] if diag["findings"] else "未收敛",
            "patch_applied": patch["summary"] if patch else None,
            "diff": patch["diff"] if patch else "",
        })
        if patch and patch.get("patched_inp"):
            cur_inp = patch["patched_inp"]
        else:
            break

    return {
        "loop_id": loop_id,
        "completed": final_completed,
        "total_rounds": len(rounds),
        "total_wall_seconds": round(time.time() - t_all, 2),
        "rounds": rounds,
    }
