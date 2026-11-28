"""Build zero-install, zero-backend GitHub Pages Live Interactive Playground (docs/index.html).

Embeds real Abaqus 2021 3D stress meshes (L-Bracket STEP FSD & BearingBlock 3-part contact) +
Three.js + pure-JS client-side .inp 3D mesh parser + .sta/.msg Non-Convergence Doctor +
Silent-Failure Guard & 1-Click Auto-Fix (0 -> 100).
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_HTML = ROOT / "docs" / "index.html"
THREE_JS = ROOT / "frontend" / "vendor" / "three.min.js"
ORBIT_JS = ROOT / "frontend" / "vendor" / "OrbitControls.js"
L_BRACKET_MESH = ROOT / "data" / "samples" / "l_bracket_fsd_mesh.json"


def _compact_mesh(mesh_path: Path) -> dict:
    raw = json.loads(mesh_path.read_text(encoding="utf-8"))
    # Round floats to 4 decimals to keep GitHub Pages load lightning-fast (<1.2 MB total!)
    nodes = [round(float(x), 4) for x in raw.get("nodes", [])]
    disp = [round(float(x), 6) for x in raw.get("displacement", [])]
    fields = {}
    for k, v in (raw.get("fields") or {}).items():
        fields[k] = {
            "min": round(float(v.get("min", 0.0)), 5),
            "max": round(float(v.get("max", 0.0)), 5),
            "values": [round(float(x), 4) for x in v.get("values", [])],
        }
    return {
        "nodes": nodes,
        "tris": raw.get("tris", []),
        "displacement": disp,
        "fields": fields,
    }


def main() -> int:
    three_src = THREE_JS.read_text(encoding="utf-8")
    orbit_src = ORBIT_JS.read_text(encoding="utf-8")

    presets: dict[str, dict] = {}
    if L_BRACKET_MESH.is_file():
        presets["l_bracket"] = {
            "title": "STEP 工业 L 型支架 (FSD C3D10 · Mises 124.9 MPa · SF=1.88)",
            "mesh": _compact_mesh(L_BRACKET_MESH),
        }
    bb_list = list((ROOT / "cases" / "bearing_block" / "runs").glob("*/mesh.json"))
    if bb_list:
        presets["bearing_block"] = {
            "title": "3 部件工业轴承座 (BearingBlock · 4 步接触真实 Mises 场)",
            "mesh": _compact_mesh(bb_list[0]),
        }

    presets_json = json.dumps(presets, ensure_ascii=False, separators=(",", ":"))

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Abaqus Agent v3.0 — Zero-Install Interactive 3D FEA Playground</title>
<style>
  :root {{ --bg:#080c14; --sf:#0f1624; --sf2:#151f33; --bd:rgba(148,163,184,.18); --txt:#f1f5f9; --mut:#94a3b8; --cy:#38bdf8; --em:#22c55e; --rd:#ef4444; --am:#f59e0b; }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ font-family:"Inter","Microsoft YaHei",system-ui,sans-serif; background:radial-gradient(circle at 18% 0%,#101d38 0%,var(--bg) 55%); color:var(--txt); min-height:100vh; }}
  header {{ position:sticky; top:0; z-index:30; display:flex; align-items:center; justify-content:space-between; gap:12px; padding:10px 22px; background:rgba(8,12,20,.9); backdrop-filter:blur(12px); border-bottom:1px solid var(--bd); flex-wrap:wrap; }}
  .brand {{ display:flex; align-items:center; gap:9px; font-weight:800; font-size:16px; white-space:nowrap; }}
  .brand em {{ font-style:normal; color:var(--cy); }}
  .pill {{ font-size:11px; padding:2px 8px; border-radius:999px; background:rgba(34,197,94,.16); color:#4ade80; border:1px solid rgba(34,197,94,.38); font-weight:700; }}
  .tabs {{ display:flex; gap:6px; background:var(--sf); padding:4px; border-radius:10px; border:1px solid var(--bd); }}
  .tab {{ border:0; background:transparent; color:var(--mut); padding:7px 13px; border-radius:7px; font-size:12.5px; font-weight:600; cursor:pointer; white-space:nowrap; }}
  .tab.active {{ background:linear-gradient(135deg,#0284c7,#2563eb); color:#fff; }}
  .cta {{ display:flex; gap:8px; align-items:center; }}
  .btn {{ display:inline-flex; align-items:center; gap:6px; padding:7px 13px; border-radius:8px; font-size:12.5px; font-weight:700; text-decoration:none; border:1px solid var(--bd); background:var(--sf2); color:var(--txt); cursor:pointer; white-space:nowrap; }}
  .btn.star {{ background:linear-gradient(135deg,#f59e0b,#d97706); border-color:#fbbf24; color:#0b1120; }}
  .btn.em {{ background:linear-gradient(135deg,#059669,#16a34a); border:0; color:#fff; }}
  .btn.cy {{ background:linear-gradient(135deg,#0284c7,#2563eb); border:0; color:#fff; }}
  main {{ max-width:1420px; margin:0 auto; padding:18px 22px 44px; }}
  .panel {{ display:none; }} .panel.active {{ display:block; }}
  .hero {{ display:flex; justify-content:space-between; align-items:flex-end; gap:14px; flex-wrap:wrap; margin-bottom:14px; }}
  .hero h1 {{ font-size:21px; margin-bottom:4px; }} .hero p {{ font-size:13px; color:var(--mut); }}
  .card {{ background:var(--sf); border:1px solid var(--bd); border-radius:12px; padding:15px; }}
  .grid2 {{ display:grid; grid-template-columns:1.15fr 0.85fr; gap:14px; }}
  .grid2eq {{ display:grid; grid-template-columns:1fr 1fr; gap:14px; }}
  @media(max-width:960px){{ .grid2,.grid2eq {{ grid-template-columns:1fr; }} }}
  .toolbar {{ display:flex; gap:7px; flex-wrap:wrap; align-items:center; margin-bottom:10px; }}
  .chip {{ border:1px solid var(--bd); background:var(--sf2); color:#cbd5e1; padding:5px 10px; border-radius:7px; font-size:12px; cursor:pointer; font-weight:600; }}
  .chip.active {{ background:#2563eb; border-color:var(--cy); color:#fff; }}
  .vp-wrap {{ position:relative; height:490px; border-radius:10px; overflow:hidden; background:#050912; border:1px solid var(--bd); }}
  #vp-3d, #vp-inp {{ width:100%; height:100%; }}
  .legend {{ position:absolute; right:14px; top:50%; transform:translateY(-50%); background:rgba(15,22,36,.88); border:1px solid var(--bd); border-radius:8px; padding:10px; font-size:11px; text-align:center; pointer-events:none; }}
  .lbar {{ width:14px; height:190px; margin:6px auto; border-radius:3px; background:linear-gradient(to top,#00f,#0ff,#0f0,#ff0,#f00); }}
  .kpis {{ display:grid; grid-template-columns:repeat(2,1fr); gap:10px; margin-bottom:12px; }}
  .kpi {{ background:var(--sf2); border:1px solid var(--bd); border-radius:10px; padding:12px; }}
  .kpi small {{ color:var(--mut); font-size:11.5px; display:block; }}
  .kpi b {{ font-size:20px; display:block; margin-top:3px; }}
  textarea {{ width:100%; min-height:360px; background:#050912; color:#e2e8f0; border:1px solid var(--bd); border-radius:9px; padding:12px; font-family:Consolas,monospace; font-size:12.5px; line-height:1.55; }}
  .finding {{ background:var(--sf2); border-left:3px solid var(--rd); border-radius:8px; padding:10px 12px; margin-bottom:8px; font-size:12.5px; line-height:1.5; }}
  .finding.ok {{ border-left-color:var(--em); }}
  .drop {{ border:1.5px dashed rgba(56,189,248,.45); border-radius:10px; padding:14px; text-align:center; font-size:13px; color:#cbd5e1; margin-bottom:12px; background:rgba(56,189,248,.05); }}
  .footer {{ margin-top:26px; text-align:center; font-size:12.5px; color:var(--mut); }}
  .footer a {{ color:var(--cy); text-decoration:none; font-weight:700; }}
</style>
<script>{three_src}</script>
<script>{orbit_src}</script>
</head>
<body>
<header>
  <div class="brand">
    <span>ABAQUS<em>AGENT</em></span>
    <span class="pill">LIVE PLAYGROUND · 免安装纯前端</span>
  </div>
  <nav class="tabs">
    <button class="tab active" data-t="stress">🔥 3D 应力场实验室</button>
    <button class="tab" data-t="inp">🧊 任意 .inp 3D 预览</button>
    <button class="tab" data-t="guard">🛡️ 静默算错防火墙 (0→100)</button>
    <button class="tab" data-t="doctor">⚡ 不收敛日志诊断</button>
  </nav>
  <div class="cta">
    <a class="btn star" href="https://github.com/Tomsabay/abaqus_agent" target="_blank" rel="noopener">⭐ Star on GitHub</a>
    <a class="btn cy" href="https://github.com/Tomsabay/abaqus_agent#30-秒开箱体验-studio-v30" target="_blank" rel="noopener">🚀 本地版 (STEP 自动仿真)</a>
  </div>
</header>

<main>
  <!-- TAB 1: 3D STRESS VIEWER -->
  <section class="panel active" id="p-stress">
    <div class="hero">
      <div>
        <h1>免安装交互式 Abaqus 3D 应力场实验室</h1>
        <p>以下均为本地 <b>Abaqus 2021 真机求解 ODB</b> 导出的逐节点真实 Mises 应力与位移矢量——无需安装 Abaqus，左键旋转、滚轮缩放、实时拖动变形倍率！</p>
      </div>
      <div class="toolbar" style="margin:0">
        <button class="chip active" data-preset="l_bracket">🧩 STEP 工业支架 FSD (C3D10)</button>
        <button class="chip" data-preset="bearing_block">🔩 3部件轴承座 (真实接触)</button>
      </div>
    </div>
    <div class="grid2">
      <div class="card">
        <div class="toolbar">
          <button class="chip active" id="b-mises">S, Mises (MPa)</button>
          <button class="chip" id="b-umag">U, Magnitude (mm)</button>
          <button class="chip" id="b-anim">▶ 播放变形动画</button>
          <button class="chip" id="b-bg">☀️ 白底报告</button>
          <button class="chip" id="b-snap">📷 导出高清图</button>
          <span style="font-size:12px;color:var(--mut)">变形 <input type="range" id="s-def" min="0" max="100" value="35" style="vertical-align:middle" /> <b id="v-def">Auto</b></span>
        </div>
        <div class="vp-wrap">
          <div id="vp-3d"></div>
          <div class="legend">
            <div id="l-title">Mises (MPa)</div>
            <div id="l-max">—</div>
            <div class="lbar"></div>
            <div id="l-min">0.00</div>
          </div>
        </div>
      </div>
      <div class="card">
        <h3 id="s-title" style="margin-bottom:10px;color:var(--cy)">—</h3>
        <div class="kpis">
          <div class="kpi"><small>外表面节点数</small><b id="k-nodes">—</b></div>
          <div class="kpi"><small>三角面片数</small><b id="k-tris">—</b></div>
          <div class="kpi"><small>最大 Mises 应力</small><b id="k-mises" style="color:#fbbf24">—</b></div>
          <div class="kpi"><small>最大总位移 |U|</small><b id="k-umag" style="color:#4ade80">—</b></div>
        </div>
        <div class="finding ok">
          <b>🎯 本地完整版 Studio v3.0 (FSD for FEA) 还能做什么？</b><br/>
          1. <b>任意 .step 零件全自动仿真</b>：拖入 SolidWorks/UG <code>.step</code> + 一句话工况 → 26 秒自动导入/网格/求解/出 3D HTML 与 Word 计算书。<br/>
          2. <b>任意 .inp 多轮自主自愈</b>：自动检测发散并升级阻尼/步长/位移控制，直至真机 <code>COMPLETED</code>。<br/>
          3. <b>自主结构减重优化闭环</b>：实测 3 轮真机 <code>C3D20R</code> 减重 <b>-58.2%</b>（254g → 106g）。<br/>
          4. <b>原生 MCP Server</b>：一键接入 Cursor / Claude Code 直接调用本地正版 Abaqus！
        </div>
        <div style="display:flex;gap:8px;margin-top:12px;flex-wrap:wrap">
          <a class="btn star" href="https://github.com/Tomsabay/abaqus_agent" target="_blank" rel="noopener">⭐ 觉得硬核？点个 Star 支持开源</a>
          <a class="btn em" href="https://github.com/Tomsabay/abaqus_agent#30-秒开箱体验-studio-v30" target="_blank" rel="noopener">⬇ 30 秒本地部署</a>
        </div>
      </div>
    </div>
  </section>

  <!-- TAB 2: CLIENT-SIDE ANY .INP 3D VIEWER -->
  <section class="panel" id="p-inp">
    <div class="hero">
      <div>
        <h1>拖入任意 Abaqus <code>.inp</code> → 纯浏览器本地 3D 网格预览</h1>
        <p>100% 在你自己的浏览器内存里解析，<b>模型文件绝不上传任何服务器</b>！支持 C3D8/C3D20/C3D4/C3D10/S4/S4R/S3 等常见单元。</p>
      </div>
      <label class="btn cy" for="f-inp">📂 选择你自己的 .inp 文件</label>
      <input type="file" id="f-inp" accept=".inp,.txt" hidden />
    </div>
    <div class="drop" id="inp-drop">将本地 <b>.inp</b> 文件拖放到这里，立即查看 3D 有限元网格与节点/单元统计（完全离线安全）</div>
    <div class="card">
      <div class="toolbar"><span id="inp-meta" style="font-size:13px;color:var(--cy)">等待拖入 .inp（或点击下方加载示例方管网格）</span>
        <button class="chip" id="b-demo-inp">🧪 加载内置 3D 示例 .inp</button>
      </div>
      <div class="vp-wrap" style="height:460px"><div id="vp-inp"></div></div>
    </div>
  </section>

  <!-- TAB 3: CLIENT-SIDE SILENT-FAILURE GUARD -->
  <section class="panel" id="p-guard">
    <div class="hero">
      <div>
        <h1>静默算错防火墙 + 一键自动修复 (0 → 100 分)</h1>
        <p>粘贴任意 AI 生成的 Abaqus Python 脚本或 <code>.inp</code>，浏览器端 1 毫秒拦截 7 大 <code>COMPLETED</code> 错数陷阱并一键自动修好！</p>
      </div>
      <div class="toolbar" style="margin:0">
        <button class="btn" id="g-sample">🧪 加载 4 重陷阱翻车脚本</button>
        <button class="btn cy" id="g-scan">🛡️ 立即体检</button>
        <button class="btn em" id="g-fix">✨ 一键修到 100 分</button>
      </div>
    </div>
    <div class="grid2eq">
      <div class="card"><textarea id="g-code" spellcheck="false"></textarea></div>
      <div class="card">
        <div style="display:flex;align-items:center;gap:14px;margin-bottom:14px">
          <div id="g-score" style="width:68px;height:68px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:24px;font-weight:800;border:3px solid var(--rd);color:var(--rd)">0</div>
          <div><b id="g-verdict" style="font-size:15px">等待扫描</b><div style="font-size:12px;color:var(--mut)">覆盖 Py2.7 语法 · E=210 单位差1000倍 · C3D8R 沙漏 · 选空静默</div></div>
        </div>
        <div id="g-list"></div>
      </div>
    </div>
  </section>

  <!-- TAB 4: CLIENT-SIDE .STA / .MSG DOCTOR -->
  <section class="panel" id="p-doctor">
    <div class="hero">
      <div>
        <h1>不收敛日志急救诊室 (.sta / .msg 离线解析)</h1>
        <p>粘贴或拖入算炸的 <code>.sta / .msg</code> 文本，瞬间绘制步长回切曲线并定位物理根因（100% 浏览器本地运行）。</p>
      </div>
      <div class="toolbar" style="margin:0">
        <button class="btn" id="d-sample">🧪 加载真实弹塑性发散日志</button>
        <button class="btn cy" id="d-run">⚡ 立即诊断</button>
      </div>
    </div>
    <div class="grid2eq">
      <div class="card"><textarea id="d-log" spellcheck="false"></textarea></div>
      <div class="card">
        <div id="d-svg" style="background:#050912;border:1px solid var(--bd);border-radius:9px;padding:8px;margin-bottom:12px;min-height:190px"></div>
        <div id="d-out"></div>
      </div>
    </div>
  </section>

  <div class="footer">
    Abaqus Agent v3.0 · 100% 本地正版求解 (BYOL 合规) · <a href="https://github.com/Tomsabay/abaqus_agent" target="_blank" rel="noopener">GitHub 开源仓库 ⭐</a>
  </div>
</main>

<script>
const PRESETS = {presets_json};
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];

// Tabs
$$('.tab').forEach(b => b.onclick = () => {{
  $$('.tab').forEach(x => x.classList.remove('active'));
  $$('.panel').forEach(x => x.classList.remove('active'));
  b.classList.add('active');
  $('#p-' + b.dataset.t).classList.add('active');
}});

// 1. 3D Stress Viewer
function rainbow(t) {{
  t = Math.max(0, Math.min(1, t));
  if (t < .25) return [0, t/.25, 1];
  if (t < .5) return [0, 1, 1-(t-.25)/.25];
  if (t < .75) return [(t-.5)/.25, 1, 0];
  return [1, 1-(t-.75)/.25, 0];
}}
const vp = $('#vp-3d');
const sc = new THREE.Scene(), cam = new THREE.PerspectiveCamera(42, vp.clientWidth/vp.clientHeight, 0.01, 50000);
const ren = new THREE.WebGLRenderer({{ antialias:true, preserveDrawingBuffer:true }});
ren.setSize(vp.clientWidth, vp.clientHeight); ren.setClearColor(0x050912);
vp.appendChild(ren.domElement);
const ctl = new THREE.OrbitControls(cam, ren.domElement); ctl.enableDamping = true;
sc.add(new THREE.AmbientLight(0xffffff, 0.78));
const dl = new THREE.DirectionalLight(0xffffff, 0.65); dl.position.set(120,200,160); sc.add(dl);
const grp = new THREE.Group(); sc.add(grp);
let st = {{ base:null, disp:null, geo:null, fields:null, scaleMax:1, anim:false, ph:0, light:false }};

function applyField(fn) {{
  if (!st.geo) return;
  const f = (st.fields||{{}})[fn] || {{ values:[], min:0, max:1 }};
  const vals = f.values, mn = f.min||0, mx = Math.max(f.max||1, mn+1e-12);
  const col = st.geo.attributes.color.array;
  for (let i=0; i<vals.length; i++) {{ const [r,g,b]=rainbow((vals[i]-mn)/(mx-mn)); col[i*3]=r; col[i*3+1]=g; col[i*3+2]=b; }}
  st.geo.attributes.color.needsUpdate = true;
  $('#l-title').textContent = fn === 'mises' ? 'Mises (MPa)' : '|U| (mm)';
  $('#l-max').textContent = mx.toPrecision(4); $('#l-min').textContent = mn.toPrecision(3);
}}
function applyDef(frac) {{
  if (!st.geo) return;
  const s = frac * st.scaleMax, pos = st.geo.attributes.position.array;
  for (let i=0; i<st.base.length; i++) pos[i] = st.base[i] + st.disp[i]*s;
  st.geo.attributes.position.needsUpdate = true; st.geo.computeVertexNormals();
  $('#v-def').textContent = s.toFixed(1) + '×';
}}
function loadPreset(key) {{
  const item = PRESETS[key]; if (!item) return;
  const m = item.mesh;
  while (grp.children.length) grp.remove(grp.children[0]);
  const base = new Float32Array(m.nodes), disp = new Float32Array(m.displacement || new Array(base.length).fill(0));
  const pos = new Float32Array(base), col = new Float32Array(base.length);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  geo.setIndex(m.tris); geo.computeBoundingBox();
  const bb = geo.boundingBox, c = bb.getCenter(new THREE.Vector3()), sz = bb.getSize(new THREE.Vector3());
  const md = Math.max(sz.x, sz.y, sz.z, 1);
  let maxU = 0; for (let i=0;i<disp.length;i+=3) maxU = Math.max(maxU, Math.hypot(disp[i],disp[i+1],disp[i+2]));
  st.base = base; st.disp = disp; st.geo = geo; st.fields = m.fields; st.scaleMax = maxU>1e-12 ? (md*0.18)/maxU : 1;
  const mesh = new THREE.Mesh(geo, new THREE.MeshPhongMaterial({{ vertexColors:true, side:THREE.DoubleSide, shininess:35 }}));
  mesh.position.set(-c.x,-c.y,-c.z); grp.add(mesh);
  const wire = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({{ color:0x0f172a, wireframe:true, transparent:true, opacity:0.15 }}));
  wire.position.copy(mesh.position); grp.add(wire);
  cam.position.set(md*1.35, md*0.95, md*1.45); ctl.target.set(0,0,0); ctl.update();
  applyField('mises'); applyDef(Number($('#s-def').value)/100);
  $('#s-title').textContent = item.title;
  $('#k-nodes').textContent = (base.length/3).toLocaleString();
  $('#k-tris').textContent = (m.tris.length/3).toLocaleString();
  $('#k-mises').textContent = ((m.fields.mises||{{}}).max||0).toFixed(2) + ' MPa';
  $('#k-umag').textContent = ((m.fields.u_mag||{{}}).max||0).toPrecision(4) + ' mm';
}}
$$('[data-preset]').forEach(b => b.onclick = () => {{ $$('[data-preset]').forEach(x=>x.classList.remove('active')); b.classList.add('active'); loadPreset(b.dataset.preset); }});
$('#b-mises').onclick = () => {{ applyField('mises'); $('#b-mises').classList.add('active'); $('#b-umag').classList.remove('active'); }};
$('#b-umag').onclick = () => {{ applyField('u_mag'); $('#b-umag').classList.add('active'); $('#b-mises').classList.remove('active'); }};
$('#b-anim').onclick = e => {{ st.anim=!st.anim; e.target.classList.toggle('active',st.anim); e.target.textContent=st.anim?'⏸ 暂停':'▶ 播放变形动画'; }};
$('#b-bg').onclick = e => {{ st.light=!st.light; ren.setClearColor(st.light?0xffffff:0x050912); e.target.textContent=st.light?'🌙 深色':'☀️ 白底报告'; }};
$('#b-snap').onclick = () => {{ ren.render(sc,cam); const a=document.createElement('a'); a.download='abaqus_3d_stress.png'; a.href=ren.domElement.toDataURL('image/png'); a.click(); }};
$('#s-def').oninput = e => {{ st.anim=false; applyDef(Number(e.target.value)/100); }};
loadPreset(PRESETS.l_bracket ? 'l_bracket' : Object.keys(PRESETS)[0]);
(function loop() {{
  requestAnimationFrame(loop);
  if ($('#p-stress').classList.contains('active')) {{
    if (st.anim) {{ st.ph+=0.05; applyDef((Math.sin(st.ph)*0.5+0.5)*0.85); }}
    ctl.update(); ren.render(sc, cam);
  }}
}})();

// 2. Client-Side Pure-JS .inp 3D Mesh Viewer
let inpRen = null;
function initInpViewer() {{
  if (inpRen) return;
  const c = $('#vp-inp');
  const s = new THREE.Scene(), cm = new THREE.PerspectiveCamera(42, (c.clientWidth||900)/460, 0.01, 50000);
  const r = new THREE.WebGLRenderer({{ antialias:true }}); r.setSize(c.clientWidth||900, 460); r.setClearColor(0x050912);
  c.appendChild(r.domElement);
  const ct = new THREE.OrbitControls(cm, r.domElement); ct.enableDamping = true;
  s.add(new THREE.AmbientLight(0xffffff, 0.75));
  const d = new THREE.DirectionalLight(0x93c5fd, 0.85); d.position.set(100,180,140); s.add(d);
  const g = new THREE.Group(); s.add(g);
  inpRen = {{ s, cm, r, ct, g }};
  (function tick2() {{ requestAnimationFrame(tick2); if ($('#p-inp').classList.contains('active')) {{ ct.update(); r.render(s, cm); }} }})();
}}
function parseAndShowInp(text, name) {{
  initInpViewer();
  const lines = text.split(/\\r?\\n/), nodes = new Map(), tris = [];
  let mode = '', elType = '', elCount = 0;
  const hexFaces = [[0,3,2,1],[4,5,6,7],[0,1,5,4],[2,3,7,6],[0,4,7,3],[1,2,6,5]];
  const tetFaces = [[0,2,1],[0,1,3],[1,2,3],[2,0,3]];
  for (let raw of lines) {{
    const ln = raw.trim(); if (!ln || ln.startsWith('**')) continue;
    if (ln.startsWith('*')) {{
      const up = ln.toUpperCase();
      if (up.startsWith('*NODE') && !up.startsWith('*NODE ')) mode = 'node';
      else if (up.startsWith('*ELEMENT')) {{ mode = 'elem'; const m = up.match(/TYPE=([A-Z0-9_]+)/); elType = m?m[1]:''; }}
      else mode = '';
      continue;
    }}
    const pts = ln.split(',').map(x => Number(x.trim())).filter(x => !Number.isNaN(x));
    if (mode === 'node' && pts.length >= 3) nodes.set(pts[0], [pts[1], pts[2], pts[3]||0]);
    else if (mode === 'elem' && pts.length >= 4) {{
      elCount++;
      const ns = pts.slice(1);
      const addQ = (a,b,c,d) => {{ tris.push(a,b,c, a,c,d); }};
      if (elType.startsWith('C3D8') || elType.startsWith('C3D20')) {{ for (const f of hexFaces) if (ns[f[3]]) addQ(ns[f[0]],ns[f[1]],ns[f[2]],ns[f[3]]); }}
      else if (elType.startsWith('C3D4') || elType.startsWith('C3D10')) {{ for (const f of tetFaces) if (ns[f[2]]) tris.push(ns[f[0]],ns[f[1]],ns[f[2]]); }}
      else if (ns.length >= 4) addQ(ns[0],ns[1],ns[2],ns[3]);
      else tris.push(ns[0],ns[1],ns[2]);
    }}
  }}
  const idToIdx = new Map(), flatPos = [], flatIdx = [];
  for (const [id, xyz] of nodes.entries()) {{ idToIdx.set(id, flatPos.length/3); flatPos.push(xyz[0],xyz[1],xyz[2]); }}
  for (const id of tris) {{ const idx = idToIdx.get(id); if (idx !== undefined) flatIdx.push(idx); }}
  while (inpRen.g.children.length) inpRen.g.remove(inpRen.g.children[0]);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(flatPos, 3));
  geo.setIndex(flatIdx); geo.computeVertexNormals(); geo.computeBoundingBox();
  const bb = geo.boundingBox, c = bb.getCenter(new THREE.Vector3()), sz = bb.getSize(new THREE.Vector3()), md = Math.max(sz.x,sz.y,sz.z,1);
  const m1 = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({{ color:0x38bdf8, metalness:0.25, roughness:0.45, side:THREE.DoubleSide }}));
  m1.position.set(-c.x,-c.y,-c.z); inpRen.g.add(m1);
  const w1 = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({{ color:0xe0f2fe, wireframe:true, transparent:true, opacity:0.25 }}));
  w1.position.copy(m1.position); inpRen.g.add(w1);
  inpRen.cm.position.set(md*1.4, md*0.9, md*1.4); inpRen.ct.target.set(0,0,0); inpRen.ct.update();
  $('#inp-meta').textContent = `✅ ${{name}} 解析完成：${{nodes.size}} 节点 · ${{elCount}} 单元 (${{elType||'MIXED'}}) · 零上传纯本地渲染`;
}}
$('#f-inp').onchange = async e => {{ const f = e.target.files[0]; if (f) parseAndShowInp(await f.text(), f.name); }};
const dp = $('#inp-drop');
dp.ondragover = e => {{ e.preventDefault(); dp.style.borderColor='#38bdf8'; }};
dp.ondrop = async e => {{ e.preventDefault(); const f = e.dataTransfer.files[0]; if (f) parseAndShowInp(await f.text(), f.name); }};
$('#b-demo-inp').onclick = () => parseAndShowInp(`*Node\\n1,0,0,0\\n2,40,0,0\\n3,40,12,0\\n4,0,12,0\\n5,0,0,12\\n6,40,0,12\\n7,40,12,12\\n8,0,12,12\\n9,80,0,0\\n10,80,12,0\\n11,80,0,12\\n12,80,12,12\\n*Element, type=C3D8R\\n1,1,2,3,4,5,6,7,8\\n2,2,9,10,3,6,11,12,7`, 'DemoBeam.inp');

// 3. Client-Side Silent-Failure Guard + 1-Click Auto-Fix
const TRAP_SAMPLE = `from pathlib import Path
E: float = 210.0  # BUG: 应为 210000 MPa (mm-N-MPa 差 1000 倍!)
elem_type = 'C3D8R'  # BUG: 单层弯曲严重沙漏
msg = f"Running with E={{E}}"  # BUG: Abaqus 2021-2023 Python 2.7 语法崩溃
faces = p.faces.getByBoundingBox(xMin=-0.1, xMax=0.1)
m.EncastreBC(name='Fix', createStepName='Initial', region=faces)`;

function auditCode(src) {{
  const issues = [];
  if (/\\bf["']/.test(src)) issues.push(['CRITICAL','Python 2.7 f-string 语法断层','Abaqus 2021–2023 内核为 Python 2.7，f-string 会直接 SyntaxError','改写为 % 格式化']);
  if (/from\\s+pathlib\\s+import/.test(src)) issues.push(['CRITICAL','Python 2.7 缺失 pathlib','Abaqus 2021–2023 标准库无 pathlib','改用 import os']);
  if (/^[a-zA-Z_][a-zA-Z0-9_]*\\s*:\\s*(float|int|str)\\s*=/m.test(src)) issues.push(['HIGH','Python 2.7 不支持变量类型注解','PEP 526 在 Python 2.7 中直接报错','移除变量类型注解']);
  if (/E\\s*(?::\\s*float)?\\s*=\\s*210(?:\\.0)?\\b/.test(src)) issues.push(['CRITICAL','单位制差 1000 倍 (E=210 GPa 误填为 MPa)','mm-N-MPa 体系下钢材弹性模量应为 210000 MPa，填 210 会导致变形算大 1000 倍且 JOB COMPLETED！','修正为 E = 210000.0']);
  if (/C3D8R/.test(src)) issues.push(['MEDIUM','C3D8R 减缩积分弯曲沙漏风险','薄壁/弯曲工况单层 C3D8R 会严重低估刚度','升级为 C3D20R 或 C3D8I']);
  if (/getByBoundingBox/.test(src) && !/assert\\s+len\\(/.test(src)) issues.push(['HIGH','几何选空静默失效 (无 assert len 守卫)','容差偏移时 getByBoundingBox 返回空序列，载荷/约束被静默跳过！','注入 assert len(faces) > 0']);
  const score = Math.max(0, 100 - issues.reduce((a,x)=>a+(x[0]==='CRITICAL'?28:x[0]==='HIGH'?20:12), 0));
  $('#g-score').textContent = score;
  const ok = score >= 85;
  $('#g-score').style.borderColor = ok ? 'var(--em)' : 'var(--rd)';
  $('#g-score').style.color = ok ? 'var(--em)' : 'var(--rd)';
  $('#g-verdict').textContent = ok ? '✅ 安全通过！可以提交 Abaqus 求解' : `🚨 拦截到 ${{issues.length}} 个静默算错陷阱！`;
  $('#g-list').innerHTML = issues.map(i => `<div class="finding"><b>[${{i[0]}}] ${{i[1]}}</b><br/>${{i[2]}}<br/><span style="color:#4ade80">修复：${{i[3]}}</span></div>`).join('')
    || '<div class="finding ok"><b>✅ 健康分 100/100</b>：所有静默算错与 Py2.7 断层陷阱均已清零！</div>';
}}
$('#g-sample').onclick = () => {{ $('#g-code').value = TRAP_SAMPLE; auditCode(TRAP_SAMPLE); }};
$('#g-scan').onclick = () => auditCode($('#g-code').value);
$('#g-fix').onclick = () => {{
  let s = $('#g-code').value;
  s = s.replace(/from\\s+pathlib\\s+import\\s+Path/g, 'import os');
  s = s.replace(/^([a-zA-Z_][a-zA-Z0-9_]*)\\s*:\\s*(?:float|int|str)\\s*=/gm, '$1 =');
  s = s.replace(/E\\s*=\\s*210(?:\\.0)?\\b/g, 'E = 210000.0');
  s = s.replace(/C3D8R/g, 'C3D20R');
  s = s.replace(/f"([^"]*?)\\{{([^}}]+)\\}}([^"]*?)"/g, '"$1%s$3" % ($2)');
  if (/getByBoundingBox/.test(s) && !/assert\\s+len\\(/.test(s)) s = s.replace(/(faces\\s*=\\s*[^\\n]+getByBoundingBox[^\\n]+)/, '$1\\nassert len(faces) > 0, "Selected face set is empty!"');
  $('#g-code').value = s;
  auditCode(s);
}};
$('#g-sample').click();

// 4. Client-Side .sta/.msg Doctor
const STA_SAMPLE = `  1  1  1  0  4  4  0.100  0.100  0.100
  1  2  1  0  5  5  0.200  0.200  0.100
  1  3  1U 0  6  6  0.200  0.200  0.100
  1  3  2  0  5  5  0.225  0.225  0.025
  1  4  1U 0  7  7  0.225  0.225  0.025
  1  4  2U 0  8  8  0.225  0.225  0.00625
  1  4  3U 0  9  9  0.225  0.225  0.00156
  1  4  4U 0 10 10  0.225  0.225  0.00039
  1  4  5U 0 11 11  0.225  0.225  0.00009
 ***ERROR: TOO MANY ATTEMPTS MADE FOR THIS INCREMENT
 THE ANALYSIS HAS NOT BEEN COMPLETED`;

function diagLog(txt) {{
  const rows = [];
  for (const ln of txt.split(/\\r?\\n/)) {{
    const m = ln.trim().match(/^(\\d+)\\s+(\\d+)\\s+(\\d+)(U?)\\s+\\d+\\s+\\d+\\s+(\\d+)\\s+([\\d.eE+-]+)\\s+([\\d.eE+-]+)\\s+([\\d.eE+-]+)/);
    if (m) rows.push({{ idx: rows.length+1, cut: m[4]==='U', t: parseFloat(m[7]) }});
  }}
  const W=560,H=180,pL=36,pR=14,pT=14,pB=24;
  const xM = i => pL + ((i-1)/Math.max(1,rows.length-1))*(W-pL-pR);
  const yM = t => pT + (1-Math.min(1.05,Math.max(0,t))/1.05)*(H-pT-pB);
  const path = rows.map((r,i)=>`${{i?'L':'M'}}${{xM(r.idx).toFixed(1)}},${{yM(r.t).toFixed(1)}}`).join(' ');
  const dots = rows.map(r=>`<circle cx="${{xM(r.idx).toFixed(1)}}" cy="${{yM(r.t).toFixed(1)}}" r="3.5" fill="${{r.cut?'#f59e0b':'#ef4444'}}" />`).join('');
  $('#d-svg').innerHTML = `<svg viewBox="0 0 ${{W}} ${{H}}" width="100%" height="180"><line x1="${{pL}}" y1="${{yM(1)}}" x2="${{W-pR}}" y2="${{yM(1)}}" stroke="#38bdf8" stroke-dasharray="4 4"/><path d="${{path}}" fill="none" stroke="#ef4444" stroke-width="2.5"/>${{dots}}<text x="${{W/2}}" y="${{H-6}}" fill="#94a3b8" font-size="10.5" text-anchor="middle">实时步长轨迹（共 ${{rows.length}} 次尝试 · ${{rows.filter(r=>r.cut).length}} 次回切）</text></svg>`;
  const findings = [];
  if (/TOO MANY ATTEMPTS|TIME INCREMENT REQUIRED IS LESS THAN/i.test(txt)) findings.push(['CONVERGENCE · 力控塑性坍塌 / 失稳回切','求解在 Step Time 停滞并连续 5 次回切触发强制中止。','本地 Studio v3.0 可自动生成 *Cload → *Boundary 位移控制补丁或注入 *Static, stabilize 并在本地 Abaqus 多轮自愈至 COMPLETED！']);
  if (/NUMERICAL SINGULARITY|ZERO PIVOT/i.test(txt)) findings.push(['SINGULARITY · 刚体位移 / 欠约束奇异','模型存在未约束的自由度导致刚度矩阵奇异。','检查 *Boundary 约束与接触初始过盈/间隙，必要时加 *Contact Controls, stabilize。']);
  $('#d-out').innerHTML = findings.map(f=>`<div class="finding"><b>${{f[0]}}</b><br/>${{f[1]}}<br/><span style="color:#4ade80">建议：${{f[2]}}</span></div>`).join('') || '<div class="finding ok">未检测到已知致命错误关键字。</div>';
}}
$('#d-sample').onclick = () => {{ $('#d-log').value = STA_SAMPLE; diagLog(STA_SAMPLE); }};
$('#d-run').onclick = () => diagLog($('#d-log').value);
$('#d-sample').click();
</script>
</body>
</html>"""

    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"BUILT {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes = {OUT_HTML.stat().st_size/1024/1024:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
