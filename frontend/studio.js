/* Abaqus Agent Studio v1.0 Frontend Controller */
(function () {
  "use strict";

  const state = {
    rescuePatchedInp: "",
    rescueBeforeTraj: null,
    odbCase: "plate_hole",
    odbCustomLimits: {},
    modelParams: { model_type: "cantilever", L: 100, W: 10, H: 10, load_n: 1, stress_mpa: 100, seed: 5, element: "C3D20R" },
    modelSpecYaml: "",
    mcpConfigText: "",
    three: null,
  };

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => [...document.querySelectorAll(sel)];
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  // ── 1. Tabs & Modals ───────────────────────────────────────────────────
  $$(".mode-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      $$(".mode-tab").forEach((b) => b.classList.remove("active"));
      $$(".panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      const target = $("#tab-" + btn.dataset.tab);
      if (target) target.classList.add("active");
      if (btn.dataset.tab === "model") {
        initThreeViewport();
        resizeThreeViewport();
      }
      if (btn.dataset.tab === "odb") {
        initStress3DViewport();
        resizeStress3DViewport();
        if (!state.stress3dLoaded) loadStress3DCase(state.active3dCase || "bearing_block");
      }
    });
  });

  $("#btn-llm-modal").addEventListener("click", () => { $("#modal-llm").style.display = "flex"; });
  $("#btn-mcp-modal").addEventListener("click", () => { $("#modal-mcp").style.display = "flex"; });
  $$(".close-modal").forEach((b) => b.addEventListener("click", () => {
    $("#modal-llm").style.display = "none";
    $("#modal-mcp").style.display = "none";
  }));

  // LLM settings in localStorage
  function loadLlmSettings() {
    $("#llm-mode").value = localStorage.getItem("abq_llm_mode") || "smart_local";
    $("#llm-base-url").value = localStorage.getItem("abq_llm_url") || "https://api.deepseek.com/v1";
    $("#llm-model").value = localStorage.getItem("abq_llm_model") || "deepseek-chat";
    $("#llm-api-key").value = localStorage.getItem("abq_llm_key") || "";
  }
  loadLlmSettings();
  $$(".llm-preset").forEach((b) => b.addEventListener("click", () => {
    $("#llm-mode").value = "openai_compatible";
    $("#llm-base-url").value = b.dataset.url;
    $("#llm-model").value = b.dataset.model;
  }));
  $("#btn-save-llm").addEventListener("click", () => {
    localStorage.setItem("abq_llm_mode", $("#llm-mode").value);
    localStorage.setItem("abq_llm_url", $("#llm-base-url").value.trim());
    localStorage.setItem("abq_llm_model", $("#llm-model").value.trim());
    localStorage.setItem("abq_llm_key", $("#llm-api-key").value.trim());
    $("#modal-llm").style.display = "none";
  });
  $("#btn-copy-mcp").addEventListener("click", () => {
    navigator.clipboard?.writeText(state.mcpConfigText);
    $("#btn-copy-mcp").textContent = "✓ 已复制配置";
    setTimeout(() => { $("#btn-copy-mcp").textContent = "📋 复制 MCP 配置"; }, 1600);
  });

  // ── 2. Status Boot ─────────────────────────────────────────────────────
  async function loadStatus() {
    try {
      const res = await fetch("/api/studio/status").then((r) => r.json());
      const pill = $("#env-pill");
      if (res.abaqus_available) {
        pill.classList.add("ready");
        $("#env-text").textContent = `Abaqus ${res.abaqus_release} 已就绪`;
      } else {
        $("#env-text").textContent = "离线沙盒模式（无本地 Abaqus）";
      }
      state.mcpConfigText = JSON.stringify(res.mcp_config, null, 2);
      $("#mcp-json-pre").textContent = state.mcpConfigText;
      $("#mcp-tools-list").innerHTML = (res.mcp_tools || []).map((t) => `<span class="chip">${esc(t)}</span>`).join("");
    } catch (e) {
      $("#env-text").textContent = "服务状态异常";
    }
  }

  // ── 3. TAB 1: Non-Convergence Auto-Healer ──────────────────────────────
  function renderTrajSvg(beforeTraj, afterTraj) {
    const W = 620, H = 200, padL = 42, padR = 16, padT = 18, padB = 28;
    const bRows = (beforeTraj && beforeTraj.rows) || [];
    const aRows = (afterTraj && afterTraj.rows) || [];
    const maxX = Math.max(bRows.length, aRows.length, 5);
    const xMap = (i) => padL + ((i - 1) / Math.max(1, maxX - 1)) * (W - padL - padR);
    const yMap = (t) => padT + (1 - Math.min(1.05, Math.max(0, t)) / 1.05) * (H - padT - padB);

    const pathOf = (rows) => rows.map((r, i) => `${i === 0 ? "M" : "L"}${xMap(r.attempt_idx).toFixed(1)},${yMap(r.step_time).toFixed(1)}`).join(" ");
    const dotsOf = (rows, color) => rows.map((r) => `<circle cx="${xMap(r.attempt_idx).toFixed(1)}" cy="${yMap(r.step_time).toFixed(1)}" r="${r.cutback ? 3.5 : 2.8}" fill="${r.cutback ? "#f59e0b" : color}" />`).join("");

    const y100 = yMap(1.0).toFixed(1);
    const svg = `
      <svg viewBox="0 0 ${W} ${H}" width="100%" height="200">
        <line x1="${padL}" y1="${y100}" x2="${W - padR}" y2="${y100}" stroke="#38bdf8" stroke-dasharray="4 4" stroke-opacity="0.6" />
        <text x="${padL - 6}" y="${Number(y100) + 4}" fill="#94a3b8" font-size="10" text-anchor="end">1.0</text>
        <text x="${padL - 6}" y="${H - padB + 3}" fill="#94a3b8" font-size="10" text-anchor="end">0.0</text>
        <line x1="${padL}" y1="${H - padB}" x2="${W - padR}" y2="${H - padB}" stroke="#334155" />
        <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${H - padB}" stroke="#334155" />
        ${bRows.length ? `<path d="${pathOf(bRows)}" fill="none" stroke="#ef4444" stroke-width="2.4" />${dotsOf(bRows, "#ef4444")}` : ""}
        ${aRows.length ? `<path d="${pathOf(aRows)}" fill="none" stroke="#22c55e" stroke-width="2.8" />${dotsOf(aRows, "#22c55e")}` : ""}
        <text x="${W / 2}" y="${H - 6}" fill="#94a3b8" font-size="10.5" text-anchor="middle">求解尝试序号 Attempt #（红=修复前发散 · 黄点=回切 · 绿=修复后 100% 收敛）</text>
      </svg>`;
    $("#rescue-chart").innerHTML = svg;
  }

  function renderRescueAnalysis(analysis, afterTraj = null) {
    state.rescueBeforeTraj = analysis.trajectory;
    const st = $("#r-status");
    st.textContent = analysis.status;
    st.className = "m-value " + (analysis.status === "COMPLETED" ? "ok" : analysis.status === "FAILED" ? "fail" : "warn");
    $("#r-tail").textContent = analysis.trajectory.tail_line || "已解析日志";
    $("#r-counts").textContent = `${analysis.trajectory.increments} / ${analysis.trajectory.cutbacks} / ${analysis.trajectory.iterations}`;
    $("#r-steptime").textContent = `停在 Step Time = ${(analysis.trajectory.final_step_time || 0).toFixed(3)}`;
    $("#r-ms").textContent = `${analysis.elapsed_ms} ms`;
    $("#r-findings-cnt").textContent = `命中 ${analysis.finding_count} 条根因规则`;

    renderTrajSvg(analysis.trajectory, afterTraj);

    const hintEl = $("#rescue-physics-hint");
    if (analysis.physics_hint) {
      hintEl.style.display = "block";
      hintEl.innerHTML = `<b>⚡ 物理极限透视：</b>${esc(analysis.physics_hint)}`;
    } else {
      hintEl.style.display = "none";
    }

    $("#rescue-findings").innerHTML = (analysis.findings || []).map((f) => `
      <div class="finding-item ${esc(f.severity)}">
        <div class="finding-title"><span>[${esc(f.severity)}] ${esc(f.title)}</span><span class="chip">${esc(f.file)}:${f.line}</span></div>
        <div class="finding-code">${esc(f.evidence)}</div>
        <div><b>根因：</b>${esc(f.root_cause)}</div>
        <div class="finding-fix"><b>建议：</b>${esc(f.advice)}</div>
      </div>`).join("") || `<div class="finding-item" style="border-left-color:#22c55e">未检出已知报错模式。</div>`;

    const patch = analysis.auto_patch;
    if (patch) {
      state.rescuePatchedInp = patch.patched_inp;
      $("#r-patch-status").textContent = "已生成补丁";
      $("#r-patch-status").className = "m-value ok";
      $("#r-patch-sub").textContent = patch.summary;
      $("#btn-apply-solve").disabled = false;
      $("#rescue-diff").innerHTML = patch.diff.split("\n").map((ln) => {
        const cls = ln.startsWith("+") && !ln.startsWith("+++") ? "dl-add" : ln.startsWith("-") && !ln.startsWith("---") ? "dl-del" : "dl-ctx";
        return `<span class="${cls}">${esc(ln)}</span>`;
      }).join("");
    } else {
      state.rescuePatchedInp = "";
      $("#r-patch-status").textContent = "需补充 .inp";
      $("#r-patch-status").className = "m-value warn";
      $("#r-patch-sub").textContent = "同时拖入 .inp 即可自动生成修复补丁";
      $("#btn-apply-solve").disabled = true;
      $("#rescue-diff").textContent = "未检测到可自动打补丁的 .inp 内容。";
    }
    $("#heal-result-banner").style.display = "none";
  }

  async function loadRescueSample() {
    $("#r-status").textContent = "加载中...";
    const data = await fetch("/api/studio/rescue/sample").then((r) => r.json());
    renderRescueAnalysis(data.analysis);
  }
  $("#btn-rescue-sample").addEventListener("click", loadRescueSample);

  async function uploadRescueFiles(fileList) {
    if (!fileList || !fileList.length) return;
    const fd = new FormData();
    for (const f of fileList) fd.append("files", f);
    $("#r-status").textContent = "诊断中...";
    const data = await fetch("/api/studio/rescue/upload", { method: "POST", body: fd }).then((r) => r.json());
    renderRescueAnalysis(data.analysis);
  }
  $("#rescue-file-input").addEventListener("change", (e) => uploadRescueFiles(e.target.files));
  const dz = $("#rescue-dropzone");
  dz.addEventListener("dragover", (e) => { e.preventDefault(); dz.classList.add("dragover"); });
  dz.addEventListener("dragleave", () => dz.classList.remove("dragover"));
  dz.addEventListener("drop", (e) => { e.preventDefault(); dz.classList.remove("dragover"); uploadRescueFiles(e.dataTransfer.files); });

  $("#btn-apply-solve").addEventListener("click", async () => {
    if (!state.rescuePatchedInp) return;
    const btn = $("#btn-apply-solve");
    btn.disabled = true;
    btn.textContent = "⏳ 真机 Abaqus 求解中 (约 25s)...";
    const banner = $("#heal-result-banner");
    banner.style.display = "none";
    try {
      const resp = await fetch("/api/studio/rescue/apply-and-solve", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ patched_inp: state.rescuePatchedInp, job_name: "HealedPlasticBeam" }),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "求解失败");
      renderTrajSvg(state.rescueBeforeTraj, data.trajectory);
      banner.className = "heal-result-banner" + (data.completed ? "" : " err");
      banner.style.display = "block";
      banner.innerHTML = data.completed
        ? `<b>✅ 真机 Abaqus 重算通过 (COMPLETED SUCCESSFULLY)！</b><br/>耗时 <b>${data.wall_seconds} s</b> ｜ 仅用 <b>${data.trajectory.increments} 增量 / ${data.trajectory.cutbacks} 次回切</b> 完成 Step Time = 1.000，已生成真实 ODB（绿色收敛曲线已叠加到左侧图表）。`
        : `<b>⚠️ 重算未完全收敛</b>（尾行：${esc(data.trajectory.tail_line)}）`;
    } catch (e) {
      banner.className = "heal-result-banner err";
      banner.style.display = "block";
      banner.textContent = "真机重算失败：" + e.message;
    } finally {
      btn.disabled = false;
      btn.textContent = "🚀 应用补丁并真机 Abaqus 重算";
    }
  });

  // ── 4. TAB 2: ODB Lens & 1-Click Report ────────────────────────────────
  async function refreshOdb() {
    const data = await fetch("/api/studio/odb/evaluate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ case_id: state.odbCase, custom_limits: state.odbCustomLimits }),
    }).then((r) => r.json());

    $("#odb-title").textContent = `真实 ODB 结果云图 · ${data.model_name}`;
    const vp = $("#odb-verdict");
    const passed = data.overall_verdict === "PASS" || data.overall_verdict === "全部通过";
    vp.textContent = passed ? "全部满足限值 [PASS]" : "存在超限项 [OVER LIMIT]";
    vp.className = "verdict-pill " + (passed ? "PASS" : "FAIL");

    $("#odb-images").innerHTML = (data.images || []).map((url) => `<img src="${url}" alt="ODB Contour" />`).join("") || `<div style="color:#94a3b8;padding:40px;text-align:center">暂无预导出云图</div>`;

    const rowsHtml = (data.judgements || []).map((j) => {
      const over = j.status === "FAIL" || j.status === "OVER_LIMIT" || (j.utilisation_pct != null && j.utilisation_pct > 100);
      const pct = j.utilisation_pct != null ? Math.min(100, j.utilisation_pct) : 0;
      const limInput = j.limit != null
        ? `<input type="number" step="any" class="limit-input" data-kpi="${esc(j.kpi)}" value="${j.limit}" /> ${esc(j.unit || "")}`
        : `<span style="color:#64748b">未设限值</span>`;
      return `
        <tr>
          <td><b>${esc(j.label || j.kpi)}</b><br/><code style="font-size:11px;color:#94a3b8">${esc(j.kpi)}</code></td>
          <td><b>${Number(j.measured).toPrecision(5)}</b> ${esc(j.unit || "")}</td>
          <td>${limInput}</td>
          <td>${j.utilisation_pct != null ? `<span class="util-bar"><span class="util-fill ${over ? "over" : ""}" style="width:${pct}%"></span></span>${j.utilisation_pct}%` : "-"}</td>
          <td style="font-weight:700;color:${over ? "#f87171" : "#4ade80"}">${over ? "超限 ✗" : "通过 ✓"}</td>
        </tr>`;
    }).join("");
    $("#odb-table-wrap").innerHTML = `
      <table class="odb-table">
        <thead><tr><th>指标</th><th>ODB 实测</th><th>工程限值 (可改)</th><th>利用率</th><th>判定</th></tr></thead>
        <tbody>${rowsHtml}</tbody>
      </table>`;

    $$(".limit-input").forEach((inp) => {
      inp.addEventListener("change", () => {
        const v = parseFloat(inp.value);
        if (!Number.isNaN(v) && v > 0) {
          state.odbCustomLimits[inp.dataset.kpi] = v;
          refreshOdb();
        }
      });
    });
  }

  $$(".odb-case-btn").forEach((btn) => btn.addEventListener("click", () => {
    $$(".odb-case-btn, .odb-3d-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.odbCase = btn.dataset.case;
    state.active3dCase = btn.dataset.case;
    state.odbCustomLimits = {};
    refreshOdb();
    loadStress3DCase(btn.dataset.case);
  }));

  $$(".odb-3d-btn").forEach((btn) => btn.addEventListener("click", () => {
    $$(".odb-case-btn, .odb-3d-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.active3dCase = btn.dataset["3dcase"];
    loadStress3DCase(state.active3dCase);
  }));

  // ── v2.0 Interactive 3D ODB Rainbow Stress Field Renderer ──────────────
  let s3d = null;
  function rainbowColor(t) {
    t = Math.max(0, Math.min(1, t));
    let r = 0, g = 0, b = 0;
    if (t < 0.25) { b = 1; g = t / 0.25; }
    else if (t < 0.5) { g = 1; b = 1 - (t - 0.25) / 0.25; }
    else if (t < 0.75) { g = 1; r = (t - 0.5) / 0.25; }
    else { r = 1; g = 1 - (t - 0.75) / 0.25; }
    return [r, g, b];
  }

  function initStress3DViewport() {
    if (s3d || typeof THREE === "undefined") return;
    const c = $("#odb-3d-canvas");
    const w = c.clientWidth || 720, h = c.clientHeight || 420;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, w / h, 0.01, 50000);
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
    renderer.setSize(w, h);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    c.innerHTML = "";
    c.appendChild(renderer.domElement);
    const controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    scene.add(new THREE.AmbientLight(0xffffff, 0.78));
    const dl = new THREE.DirectionalLight(0xffffff, 0.65);
    dl.position.set(120, 200, 160);
    scene.add(dl);
    const group = new THREE.Group();
    scene.add(group);
    s3d = { scene, camera, renderer, controls, group, meshObj: null, geo: null, baseNodes: null, disp: null, fields: null, autoScaleMax: 1, fieldName: "mises", animating: false, phase: 0 };

    function tick() {
      requestAnimationFrame(tick);
      if (!$("#tab-odb").classList.contains("active")) return;
      if (s3d.animating && s3d.baseNodes) {
        s3d.phase += 0.05;
        applyStressDeform((Math.sin(s3d.phase) * 0.5 + 0.5) * 0.85);
      }
      controls.update();
      renderer.render(scene, camera);
    }
    tick();
  }

  function resizeStress3DViewport() {
    if (!s3d) return;
    const c = $("#odb-3d-canvas");
    if (!c.clientWidth) return;
    s3d.camera.aspect = c.clientWidth / c.clientHeight;
    s3d.camera.updateProjectionMatrix();
    s3d.renderer.setSize(c.clientWidth, c.clientHeight);
  }
  window.addEventListener("resize", resizeStress3DViewport);

  function applyStressField(fieldName) {
    if (!s3d || !s3d.geo || !s3d.fields) return;
    s3d.fieldName = fieldName;
    const f = s3d.fields[fieldName] || s3d.fields.mises || { values: [], min: 0, max: 1 };
    const vals = f.values || [];
    const mn = f.min || 0, mx = Math.max(f.max || 1, mn + 1e-12);
    const col = s3d.geo.attributes.color.array;
    for (let i = 0; i < vals.length; i++) {
      const [r, g, b] = rainbowColor((vals[i] - mn) / (mx - mn));
      col[i * 3] = r; col[i * 3 + 1] = g; col[i * 3 + 2] = b;
    }
    s3d.geo.attributes.color.needsUpdate = true;
    $("#s3d-leg-title").textContent = fieldName === "mises" ? "Mises (MPa)" : "|U| (mm)";
    $("#s3d-leg-max").textContent = mx.toPrecision(4);
    $("#s3d-leg-min").textContent = mn.toPrecision(3);
  }

  function applyStressDeform(frac) {
    if (!s3d || !s3d.geo || !s3d.baseNodes) return;
    const scale = frac * s3d.autoScaleMax;
    const pos = s3d.geo.attributes.position.array;
    for (let i = 0; i < s3d.baseNodes.length; i++) {
      pos[i] = s3d.baseNodes[i] + s3d.disp[i] * scale;
    }
    s3d.geo.attributes.position.needsUpdate = true;
    s3d.geo.computeVertexNormals();
    $("#s3d-deform-val").textContent = `${scale.toFixed(1)}×`;
  }

  async function loadStress3DCase(caseId) {
    initStress3DViewport();
    if (!s3d) return;
    state.active3dCase = caseId;
    state.stress3dLoaded = true;
    $("#odb-title").textContent = `⏳ 正在加载真实 3D ODB 应力场 (${caseId})...`;
    try {
      const data = await fetch(`/api/studio/v2/3d-mesh/${encodeURIComponent(caseId)}`).then((r) => r.json());
      while (s3d.group.children.length) s3d.group.remove(s3d.group.children[0]);

      const baseNodes = new Float32Array(data.nodes || []);
      const disp = new Float32Array(data.displacement || new Array(baseNodes.length).fill(0));
      const posArr = new Float32Array(baseNodes);
      const colArr = new Float32Array(baseNodes.length);
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.BufferAttribute(posArr, 3));
      geo.setAttribute("color", new THREE.BufferAttribute(colArr, 3));
      geo.setIndex(data.tris || []);
      geo.computeBoundingBox();

      const bb = geo.boundingBox;
      const center = bb.getCenter(new THREE.Vector3());
      const size = bb.getSize(new THREE.Vector3());
      const maxDim = Math.max(size.x, size.y, size.z, 1);
      let maxU = 0;
      for (let i = 0; i < disp.length; i += 3) {
        const m = Math.hypot(disp[i], disp[i + 1], disp[i + 2]);
        if (m > maxU) maxU = m;
      }
      s3d.autoScaleMax = maxU > 1e-12 ? (maxDim * 0.22) / maxU : 1.0;
      s3d.baseNodes = baseNodes;
      s3d.disp = disp;
      s3d.geo = geo;
      s3d.fields = data.fields || {};

      const mat = new THREE.MeshPhongMaterial({ vertexColors: true, side: THREE.DoubleSide, shininess: 35 });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(-center.x, -center.y, -center.z);
      const wire = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: 0x0f172a, wireframe: true, transparent: true, opacity: 0.14 }));
      wire.position.copy(mesh.position);
      s3d.group.add(mesh);
      s3d.group.add(wire);

      s3d.controls.target.set(0, 0, 0);
      s3d.camera.position.set(maxDim * 1.35, maxDim * 0.95, maxDim * 1.45);
      s3d.controls.update();

      applyStressField("mises");
      applyStressDeform(Number($("#s3d-deform").value) / 100);
      $("#odb-title").textContent = `🔥 3D 应力场 · ${data.title || caseId} (${baseNodes.length / 3} 表面节点)`;
    } catch (e) {
      $("#odb-title").textContent = `3D 应力场加载失败：${e.message}`;
    }
  }

  $("#s3d-btn-mises").addEventListener("click", () => {
    $("#s3d-btn-mises").classList.add("active"); $("#s3d-btn-umag").classList.remove("active");
    applyStressField("mises");
  });
  $("#s3d-btn-umag").addEventListener("click", () => {
    $("#s3d-btn-umag").classList.add("active"); $("#s3d-btn-mises").classList.remove("active");
    applyStressField("u_mag");
  });
  $("#s3d-btn-anim").addEventListener("click", (e) => {
    if (!s3d) return;
    s3d.animating = !s3d.animating;
    e.target.classList.toggle("active", s3d.animating);
    e.target.textContent = s3d.animating ? "⏸ 暂停动画" : "▶ 播放变形动画";
  });
  $("#s3d-deform").addEventListener("input", (e) => {
    if (s3d) s3d.animating = false;
    applyStressDeform(Number(e.target.value) / 100);
  });
  const dl3dHtml = () => { window.location.href = `/api/studio/v2/3d-html/${encodeURIComponent(state.active3dCase || "bearing_block")}`; };
  $("#btn-export-3d-html").addEventListener("click", dl3dHtml);
  $("#btn-export-3d-html-2").addEventListener("click", dl3dHtml);

  let s3dLightBg = false;
  $("#s3d-btn-bg")?.addEventListener("click", (e) => {
    if (!s3d) return;
    s3dLightBg = !s3dLightBg;
    s3d.renderer.setClearColor(s3dLightBg ? 0xffffff : 0x050912, s3dLightBg ? 1 : 0);
    e.target.textContent = s3dLightBg ? "🌙 深色" : "☀️ 白底报告";
  });
  $("#s3d-btn-snap")?.addEventListener("click", () => {
    if (!s3d) return;
    s3d.renderer.render(s3d.scene, s3d.camera);
    const a = document.createElement("a");
    a.download = `${state.active3dCase || "abaqus"}_3d_stress.png`;
    a.href = s3d.renderer.domElement.toDataURL("image/png");
    a.click();
  });

  // ── v2.0 TAB 5: Autonomous Structural Optimization Agent ───────────────
  let lastOptMeshId = null;

  function renderOptChart(iters) {
    const W = 640, H = 200, padL = 48, padR = 24, padT = 22, padB = 30;
    const masses = iters.map((x) => x.mass_g);
    const maxM = Math.max(...masses, 1) * 1.12;
    const xMap = (i) => padL + (i / Math.max(1, iters.length - 1)) * (W - padL - padR);
    const yMap = (m) => padT + (1 - m / maxM) * (H - padT - padB);
    const pts = iters.map((x, i) => `${i === 0 ? "M" : "L"}${xMap(i).toFixed(1)},${yMap(x.mass_g).toFixed(1)}`).join(" ");
    const dots = iters.map((x, i) => {
      const cx = xMap(i).toFixed(1), cy = yMap(x.mass_g).toFixed(1);
      const col = x.feasible ? "#22c55e" : "#ef4444";
      return `<circle cx="${cx}" cy="${cy}" r="5.5" fill="${col}" stroke="#fff" stroke-width="1.5" />
              <text x="${cx}" y="${Number(cy) - 10}" fill="#e2e8f0" font-size="11" font-weight="bold" text-anchor="middle">${x.mass_g}g</text>
              <text x="${cx}" y="${H - 10}" fill="#94a3b8" font-size="10.5" text-anchor="middle">Iter ${x.iteration}</text>`;
    }).join("");
    $("#opt-chart").innerHTML = `
      <svg viewBox="0 0 ${W} ${H}" width="100%" height="200">
        <line x1="${padL}" y1="${H - padB}" x2="${W - padR}" y2="${H - padB}" stroke="#334155" />
        <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${H - padB}" stroke="#334155" />
        <path d="${pts}" fill="none" stroke="#38bdf8" stroke-width="2.6" />
        ${dots}
        <text x="${W / 2}" y="14" fill="#93c5fd" font-size="11" text-anchor="middle">自主减重迭代演进曲线（绿点=全部满足应力与挠度约束 · 红点=超限触发加筋）</text>
      </svg>`;
  }

  $("#btn-run-opt").addEventListener("click", async () => {
    const btn = $("#btn-run-opt");
    btn.disabled = true;
    btn.textContent = "⏳ 真机 Abaqus 多轮自主寻优中...";
    $("#opt-status-note").textContent = "正在本地循环调用 Abaqus 2021 建模 → 求解 → ODB 提数 → 灵敏度减重迭代...";
    try {
      const resp = await fetch("/api/studio/v2/optimize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          length_mm: parseFloat($("#opt-L").value),
          load_n: parseFloat($("#opt-load").value),
          max_mises_mpa: parseFloat($("#opt-mises").value),
          max_deflection_mm: parseFloat($("#opt-defl").value),
          init_w_mm: parseFloat($("#opt-w0").value),
          init_h_mm: parseFloat($("#opt-h0").value),
          max_iterations: parseInt($("#opt-iters").value, 10),
        }),
      });
      const d = await resp.json();
      if (!resp.ok) throw new Error(d.detail || "优化失败");
      const best = d.best_design;
      $("#o-base-mass").textContent = `${d.baseline_mass_g} g`;
      $("#o-best-mass").textContent = `${best.mass_g} g`;
      $("#o-saved-pct").textContent = d.mass_saved_pct >= 0 ? `成功减重 -${d.mass_saved_pct}% ✓` : `加筋达标 (+${Math.abs(d.mass_saved_pct)}%)`;
      $("#o-best-sec").textContent = `${best.W_mm} × ${best.H_mm} mm`;
      $("#o-wall").textContent = `${d.iterations.length} 轮真实求解总耗时 ${d.total_wall_seconds}s`;
      $("#o-util").textContent = `${best.stress_util_pct}% / ${best.defl_util_pct}%`;
      renderOptChart(d.iterations);

      const rows = d.iterations.map((x) => `
        <tr>
          <td><b>Iter ${x.iteration}</b></td>
          <td>${x.W_mm} × ${x.H_mm} mm</td>
          <td><b>${x.mass_g} g</b></td>
          <td>${x.mises_mpa} MPa (${x.stress_util_pct}%)</td>
          <td>${x.u_tip_mm} mm (${x.defl_util_pct}%)</td>
          <td style="font-weight:700;color:${x.feasible ? "#4ade80" : "#f87171"}">${x.feasible ? "PASS ✓" : "超限 ✗"}</td>
          <td style="font-size:11.5px;color:#cbd5e1">${esc(x.agent_decision)}</td>
        </tr>`).join("");
      $("#opt-table-wrap").innerHTML = `
        <table class="odb-table">
          <thead><tr><th>轮次</th><th>截面 W×H</th><th>质量</th><th>Mises (利用率)</th><th>挠度 (利用率)</th><th>约束</th><th>Agent 物理决策</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>`;

      if (d.mesh_3d_case_id) {
        lastOptMeshId = d.mesh_3d_case_id;
        $("#btn-opt-view-3d").style.display = "inline-flex";
        $("#btn-opt-dl-3d").style.display = "inline-flex";
      }
      $("#opt-status-note").textContent = `✅ 自主寻优完成！共执行 ${d.iterations.length} 轮真机 Abaqus 求解，已提取最优结构 3D 应力场。`;
    } catch (e) {
      $("#opt-status-note").textContent = "优化失败：" + e.message;
    } finally {
      btn.disabled = false;
      btn.textContent = "🚀 启动真机 Abaqus 自主减重优化";
    }
  });

  $("#btn-opt-view-3d").addEventListener("click", () => {
    if (!lastOptMeshId) return;
    document.querySelector('.mode-tab[data-tab="odb"]').click();
    loadStress3DCase(lastOptMeshId);
  });
  $("#btn-opt-dl-3d").addEventListener("click", () => {
    if (!lastOptMeshId) return;
    window.location.href = `/api/studio/v2/3d-html/${encodeURIComponent(lastOptMeshId)}`;
  });

  $$("[data-export]").forEach((btn) => btn.addEventListener("click", () => {
    window.location.href = `/api/studio/odb/export/${state.odbCase}/${btn.dataset.export}`;
  }));

  $("#odb-file-input").addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    $("#odb-title").textContent = `⏳ 正在调用本地 abaqus python 读取 ${file.name}...`;
    $("#odb-verdict").textContent = "解析中...";
    const fd = new FormData();
    fd.append("file", file);
    try {
      const resp = await fetch("/api/studio/odb/upload-inspect", { method: "POST", body: fd });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "ODB 解析失败");
      $("#odb-title").textContent = `自定义 ODB 实测 · ${data.odb_name} (${data.total_nodes} 节点 / ${data.total_elements} 单元)`;
      $("#odb-verdict").textContent = `实测完成 (${data.inspect_seconds}s) [OK]`;
      $("#odb-verdict").className = "verdict-pill PASS";
      $("#odb-images").innerHTML = (data.images || []).map((u) => `<img src="${u}" alt="Custom ODB Mises Contour" />`).join("")
        || `<div style="color:#94a3b8;padding:30px;text-align:center">已提取全部场变量（${(data.field_variables || []).join(", ")}）</div>`;
      const kpiRows = Object.entries(data.kpis || {}).map(([k, v]) => `<tr><td><b>${esc(k)}</b></td><td><b>${Number(v).toPrecision(6)}</b></td><td>${esc(data.last_step)}</td></tr>`).join("");
      $("#odb-table-wrap").innerHTML = `
        <table class="odb-table">
          <thead><tr><th>自动发现 KPI</th><th>ODB 实测极值</th><th>末分析步</th></tr></thead>
          <tbody>${kpiRows}</tbody>
        </table>
        <div style="margin-top:10px;font-size:12px;color:#94a3b8">
          装配实例：${(data.instances || []).map((x) => `${esc(x.name)} (${x.elements}单元)`).join(" · ")} ｜
          场变量：${(data.field_variables || []).map((v) => `<code>${esc(v)}</code>`).join(" ")}
          ${data.html_report_url ? `<br/><a class="btn-primary" style="margin-top:10px" href="${data.html_report_url}" target="_blank">📄 下载该自定义 ODB 交付报告 (.html)</a>` : ""}
        </div>`;
    } catch (err) {
      $("#odb-title").textContent = `自定义 ODB 解析失败：${err.message}`;
      $("#odb-verdict").textContent = "ERROR";
      $("#odb-verdict").className = "verdict-pill FAIL";
    }
  });

  // ── 5. TAB 3: Silent-Failure Guard ─────────────────────────────────────
  function renderGuardAudit(audit) {
    $("#guard-score-num").textContent = audit.health_score;
    const ring = $("#guard-score-ring");
    ring.className = "score-ring " + (audit.health_score >= 85 ? "safe" : "high-risk");
    $("#guard-verdict").textContent = audit.health_score >= 85
      ? `✅ 安全通过（耗时 ${audit.elapsed_ms} ms）`
      : `🚨 拦截到 ${audit.issue_count} 个静默算错/编译陷阱（耗时 ${audit.elapsed_ms} ms）`;
    $("#guard-issues").innerHTML = (audit.issues || []).map((i) => `
      <div class="finding-item ${esc(i.severity)}">
        <div class="finding-title"><span>[${esc(i.severity)}] ${esc(i.title)}</span><span class="chip">第 ${i.line} 行</span></div>
        <div class="finding-code">${esc(i.snippet)}</div>
        <div><b>危害：</b>${esc(i.why)}</div>
        <div class="finding-fix"><b>修复：</b>${esc(i.fix)}</div>
      </div>`).join("") || `<div class="finding-item" style="border-left-color:#22c55e">未发现静默算错陷阱，可以放心提交求解。</div>`;
  }

  async function loadGuardSample() {
    $("#guard-autofix-banner").style.display = "none";
    const data = await fetch("/api/studio/guard/sample").then((r) => r.json());
    $("#guard-filename").value = data.filename;
    $("#guard-editor").value = data.content;
    renderGuardAudit(data.audit);
  }
  $("#btn-guard-sample").addEventListener("click", loadGuardSample);
  $("#btn-guard-run").addEventListener("click", async () => {
    $("#guard-autofix-banner").style.display = "none";
    const data = await fetch("/api/studio/guard/audit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        filename: $("#guard-filename").value,
        content: $("#guard-editor").value,
        abaqus_release: $("#guard-release").value,
      }),
    }).then((r) => r.json());
    renderGuardAudit(data);
  });
  $("#btn-guard-autofix").addEventListener("click", async () => {
    const data = await fetch("/api/studio/guard/autofix", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        filename: $("#guard-filename").value,
        content: $("#guard-editor").value,
        abaqus_release: $("#guard-release").value,
      }),
    }).then((r) => r.json());
    $("#guard-editor").value = data.fixed_content;
    renderGuardAudit(data.after_audit);
    const b = $("#guard-autofix-banner");
    b.style.display = "block";
    b.innerHTML = `<b>✨ 一键自动修复完成！健康分 ${data.before_score} → ${data.after_score}</b><br/>`
      + (data.applied_fixes || []).map((x) => `• ${esc(x)}`).join("<br/>");
  });

  // ── 6. TAB 4: AI Parametric Modeling + Live 3D Three.js Viewport ───────
  function initThreeViewport() {
    if (state.three || typeof THREE === "undefined") return;
    const container = $("#studio-3d-canvas");
    const w = container.clientWidth || 720, h = container.clientHeight || 340;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, w / h, 0.1, 2000);
    camera.position.set(130, 85, 160);
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
    renderer.setSize(w, h);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    scene.add(new THREE.AmbientLight(0xffffff, 0.65));
    const dir = new THREE.DirectionalLight(0x93c5fd, 0.9);
    dir.position.set(120, 180, 140);
    scene.add(dir);
    scene.add(new THREE.GridHelper(260, 26, 0x334155, 0x1e293b));

    const group = new THREE.Group();
    scene.add(group);
    state.three = { scene, camera, renderer, controls, group };

    function animate() {
      requestAnimationFrame(animate);
      if (!$("#tab-model").classList.contains("active")) return;
      controls.update();
      renderer.render(scene, camera);
    }
    animate();
    updateThreeGeometry();
  }

  function resizeThreeViewport() {
    if (!state.three) return;
    const c = $("#studio-3d-canvas");
    if (!c.clientWidth) return;
    state.three.camera.aspect = c.clientWidth / c.clientHeight;
    state.three.camera.updateProjectionMatrix();
    state.three.renderer.setSize(c.clientWidth, c.clientHeight);
  }
  window.addEventListener("resize", resizeThreeViewport);

  function updateThreeGeometry() {
    if (!state.three) return;
    const { group } = state.three;
    while (group.children.length) group.remove(group.children[0]);
    const p = state.modelParams;
    const matSolid = new THREE.MeshStandardMaterial({ color: 0x38bdf8, metalness: 0.25, roughness: 0.45, transparent: true, opacity: 0.88 });
    const matWire = new THREE.MeshBasicMaterial({ color: 0xe0f2fe, wireframe: true, transparent: true, opacity: 0.35 });

    if (p.model_type === "plate_hole") {
      const shape = new THREE.Shape();
      shape.moveTo(10, 0); shape.lineTo(100, 0); shape.lineTo(100, 50); shape.lineTo(0, 50); shape.lineTo(0, 10);
      shape.absarc(0, 0, 10, Math.PI / 2, 0, true);
      const geo = new THREE.ExtrudeGeometry(shape, { depth: 4, bevelEnabled: false });
      geo.center();
      group.add(new THREE.Mesh(geo, matSolid));
      group.add(new THREE.Mesh(geo, matWire));
      $("#vp-dim-badge").textContent = `开孔板 100×50 R10 · ${p.stress_mpa} MPa · Seed ${p.seed} mm`;
    } else {
      const segZ = Math.max(2, Math.round(p.L / p.seed));
      const segX = Math.max(1, Math.round(p.W / p.seed));
      const segY = Math.max(1, Math.round(p.H / p.seed));
      const geo = new THREE.BoxGeometry(p.W, p.H, p.L, segX, segY, segZ);
      group.add(new THREE.Mesh(geo, matSolid));
      group.add(new THREE.Mesh(geo, matWire));
      $("#vp-dim-badge").textContent = `悬臂梁 ${p.L}×${p.W}×${p.H} mm · ${p.load_n} N · Seed ${p.seed} mm`;
    }
  }

  function syncSlidersFromParams(p) {
    $("#m-type").value = p.model_type || "cantilever";
    $("#sl-L").value = p.L; $("#val-L").textContent = p.L;
    $("#sl-W").value = p.W; $("#val-W").textContent = p.W;
    $("#sl-H").value = p.H; $("#val-H").textContent = p.H;
    const isPlate = p.model_type === "plate_hole";
    $("#sl-load").value = isPlate ? p.stress_mpa : p.load_n;
    $("#val-load").textContent = isPlate ? `${p.stress_mpa} MPa` : `${p.load_n} N`;
    $("#sl-seed").value = p.seed; $("#val-seed").textContent = p.seed;
  }

  async function requestModelPlan(promptText) {
    const mode = localStorage.getItem("abq_llm_mode") || "smart_local";
    const resp = await fetch("/api/studio/model/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text: promptText,
        current_params: state.modelParams,
        current_spec_yaml: state.modelSpecYaml,
        llm_mode: mode,
        llm_base_url: localStorage.getItem("abq_llm_url") || "",
        llm_api_key: localStorage.getItem("abq_llm_key") || "",
        llm_model: localStorage.getItem("abq_llm_model") || "",
      }),
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.detail || "规划失败");
    if (data.params) state.modelParams = { ...state.modelParams, ...data.params };
    state.modelSpecYaml = data.spec_yaml;
    $("#model-spec-pre").textContent = data.spec_yaml;
    $("#model-plan-mode").textContent = data.mode === "llm" ? `LLM: ${data.model_used}` : "智能本地解析";
    syncSlidersFromParams(state.modelParams);
    updateThreeGeometry();
    if (data.analytical) {
      const a = data.analytical;
      $("#model-theory-text").innerHTML = `${esc(a.formula)}<br/>`
        + (a.expected_u_tip_mm != null ? `理论挠度 <b>${a.expected_u_tip_mm} mm</b> ｜ ` : "")
        + (a.expected_mises_mpa != null ? `理论最大应力 <b>${a.expected_mises_mpa} MPa</b>` : "");
    }
    return data;
  }

  ["#m-type", "#sl-L", "#sl-W", "#sl-H", "#sl-load", "#sl-seed"].forEach((id) => {
    $(id).addEventListener("input", () => {
      const isPlate = $("#m-type").value === "plate_hole";
      state.modelParams = {
        ...state.modelParams,
        model_type: $("#m-type").value,
        L: parseFloat($("#sl-L").value),
        W: parseFloat($("#sl-W").value),
        H: parseFloat($("#sl-H").value),
        load_n: isPlate ? state.modelParams.load_n : parseFloat($("#sl-load").value),
        stress_mpa: isPlate ? parseFloat($("#sl-load").value) : state.modelParams.stress_mpa,
        seed: parseFloat($("#sl-seed").value),
      };
      syncSlidersFromParams(state.modelParams);
      updateThreeGeometry();
    });
    $(id).addEventListener("change", () => requestModelPlan(""));
  });

  async function sendModelChat(text) {
    if (!text.trim()) return;
    const feed = $("#model-chat-feed");
    feed.innerHTML += `<div class="chat-msg user">${esc(text)}</div>`;
    $("#model-chat-input").value = "";
    try {
      const data = await requestModelPlan(text);
      const diffLine = data.diff ? "已更新 spec.yaml 并刷新 3D 视口（含最小 Diff）。" : "已按指令生成新模型并刷新 3D 视口。";
      feed.innerHTML += `<div class="chat-msg ai">${diffLine}</div>`;
    } catch (e) {
      feed.innerHTML += `<div class="chat-msg ai" style="border-color:#ef4444;color:#fca5a5">${esc(e.message)}</div>`;
    }
    feed.scrollTop = feed.scrollHeight;
  }

  $("#btn-model-send").addEventListener("click", () => sendModelChat($("#model-chat-input").value));
  $("#model-chat-input").addEventListener("keydown", (e) => { if (e.key === "Enter") sendModelChat($("#model-chat-input").value); });
  $$(".qchip[data-prompt]").forEach((b) => b.addEventListener("click", () => sendModelChat(b.dataset.prompt)));

  $("#btn-model-solve").addEventListener("click", async () => {
    const btn = $("#btn-model-solve");
    const box = $("#model-solve-result");
    btn.disabled = true;
    btn.textContent = "⏳ 本地 Abaqus 建模与求解中...";
    box.style.display = "none";
    try {
      const resp = await fetch("/api/studio/model/solve", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ spec_yaml: state.modelSpecYaml }),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "求解失败");
      const kpiHtml = Object.entries(data.kpis || {}).map(([k, v]) => `<div><b>${esc(k)}</b>: ${Number(v).toPrecision(5)}</div>`).join("");
      box.style.display = "block";
      box.innerHTML = `<b>✅ ${esc(data.status)} (${data.wall_seconds}s)</b>${kpiHtml}`;
    } catch (e) {
      box.style.display = "block";
      box.innerHTML = `<span style="color:#fca5a5">求解失败：${esc(e.message)}</span>`;
    } finally {
      btn.disabled = false;
      btn.textContent = "▶ 提交本地真机 Abaqus 求解";
    }
  });

  // Multi-part real .inp 3D mesh renderer in Three.js
  let loadedInpText = "";
  let loadedInpName = "";
  const PART_PALETTE = [0x38bdf8, 0xf59e0b, 0x22c55e, 0xa855f7, 0xf43f5e, 0x14b8a6];

  function renderRealInpMesh(data) {
    initThreeViewport();
    if (!state.three) return;
    const { group, camera, controls } = state.three;
    while (group.children.length) group.remove(group.children[0]);

    const box = new THREE.Box3();
    (data.parts || []).forEach((part, idx) => {
      const pos = part.positions || [];
      const ind = part.indices || [];
      if (!pos.length) return;
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
      if (ind.length) geo.setIndex(ind);
      geo.computeVertexNormals();
      const color = PART_PALETTE[idx % PART_PALETTE.length];
      const mat = new THREE.MeshStandardMaterial({ color, metalness: 0.25, roughness: 0.45, side: THREE.DoubleSide, transparent: true, opacity: 0.92 });
      const mesh = new THREE.Mesh(geo, mat);
      const wire = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: 0xe2e8f0, wireframe: true, transparent: true, opacity: 0.18 }));
      group.add(mesh);
      group.add(wire);
      box.expandByObject(mesh);
    });

    if (!box.isEmpty()) {
      const center = box.getCenter(new THREE.Vector3());
      const size = box.getSize(new THREE.Vector3());
      const maxDim = Math.max(size.x, size.y, size.z, 1);
      group.position.set(-center.x, -center.y, -center.z);
      controls.target.set(0, 0, 0);
      camera.position.set(maxDim * 1.35, maxDim * 0.95, maxDim * 1.45);
      controls.update();
    }

    $("#vp-dim-badge").textContent = `${data.filename} · ${data.part_count}部件 · ${data.node_count}节点 · ${data.element_count}单元 (${data.parse_ms}ms)`;
    $("#model-plan-mode").textContent = `实机 INP 3D 解析`;
    $("#model-spec-pre").textContent = [
      `# 真机 .inp 网格解析摘要`,
      `文件: ${data.filename}`,
      `部件数: ${data.part_count} | 总节点: ${data.node_count} | 总单元: ${data.element_count}`,
      `材料: ${(data.materials || []).join(", ") || "未检测到"}`,
      `分析步: ${(data.steps || []).join(" → ") || "未检测到"}`,
      `静默算错防火墙健康分: ${data.guard_audit ? data.guard_audit.health_score + "/100" : "-"}`,
      `部件明细:`,
      ...(data.parts || []).map((p) => `  - ${p.name}: ${p.element_type} (${p.element_count} 单元)`),
    ].join("\n");
    $("#btn-inp-syntaxcheck").style.display = "inline-flex";
    $("#inp-syntax-banner").style.display = "none";
  }

  $("#btn-load-inp-sample").addEventListener("click", async () => {
    $("#vp-dim-badge").textContent = "解析真实多体装配网格中...";
    const data = await fetch("/api/studio/inp/sample-assembly").then((r) => r.json());
    loadedInpText = data.inp_text || "";
    loadedInpName = data.filename || "BearingBlock.inp";
    renderRealInpMesh(data);
  });

  $("#inp-file-input").addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    loadedInpName = file.name;
    loadedInpText = await file.text();
    const resp = await fetch("/api/studio/inp/preview-mesh", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename: loadedInpName, inp_text: loadedInpText }),
    });
    const data = await resp.json();
    if (resp.ok) renderRealInpMesh(data);
  });

  $("#btn-inp-syntaxcheck").addEventListener("click", async () => {
    if (!loadedInpText) return;
    const btn = $("#btn-inp-syntaxcheck");
    const banner = $("#inp-syntax-banner");
    btn.disabled = true;
    btn.textContent = "⏳ syntaxcheck 预检中...";
    try {
      const resp = await fetch("/api/studio/inp/syntaxcheck", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename: loadedInpName, inp_text: loadedInpText }),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "syntaxcheck 失败");
      banner.style.display = "block";
      banner.className = "heal-result-banner" + (data.passed ? "" : " err");
      banner.innerHTML = data.passed
        ? `<b>✅ 真机 Abaqus syntaxcheck 通过！</b> 耗时 <b>${data.wall_seconds}s</b>（0 Error / ${data.warning_count} Warning，未占用求解 Token）`
        : `<b>❌ syntaxcheck 拦截到 ${data.error_count} 个错误（耗时 ${data.wall_seconds}s）</b><br/>${(data.errors || []).slice(0, 3).map((x) => esc(x)).join("<br/>")}`;
    } catch (err) {
      banner.style.display = "block";
      banner.className = "heal-result-banner err";
      banner.textContent = "syntaxcheck 失败：" + err.message;
    } finally {
      btn.disabled = false;
      btn.textContent = "⚡ 1秒 syntaxcheck";
    }
  });

  // ── 7. v3.0 FSD: STEP-to-Stress Auto-Pipeline & Universal Multi-Round Healer ─
  let f3d = null;
  let uploadedStepFile = null;
  let lastFsdCaseId = "l_bracket_fsd";

  function initFsd3DViewport() {
    if (f3d || typeof THREE === "undefined") return;
    const c = $("#fsd-3d-canvas");
    if (!c) return;
    const w = c.clientWidth || 720, h = c.clientHeight || 370;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, w / h, 0.01, 50000);
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
    renderer.setSize(w, h);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    c.innerHTML = "";
    c.appendChild(renderer.domElement);
    const controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    scene.add(new THREE.AmbientLight(0xffffff, 0.78));
    const dl = new THREE.DirectionalLight(0xffffff, 0.65);
    dl.position.set(120, 200, 160);
    scene.add(dl);
    const group = new THREE.Group();
    scene.add(group);
    f3d = { scene, camera, renderer, controls, group };
    function tickFsd() {
      requestAnimationFrame(tickFsd);
      if (!$("#tab-fsd").classList.contains("active")) return;
      controls.update();
      renderer.render(scene, camera);
    }
    tickFsd();
  }

  async function renderFsd3DCase(caseId) {
    initFsd3DViewport();
    if (!f3d) return;
    lastFsdCaseId = caseId;
    try {
      const data = await fetch(`/api/studio/v2/3d-mesh/${encodeURIComponent(caseId)}`).then((r) => r.json());
      if (!data.nodes) return;
      while (f3d.group.children.length) f3d.group.remove(f3d.group.children[0]);
      const baseNodes = new Float32Array(data.nodes);
      const disp = new Float32Array(data.displacement || new Array(baseNodes.length).fill(0));
      const posArr = new Float32Array(baseNodes);
      const colArr = new Float32Array(baseNodes.length);
      const f = (data.fields || {}).mises || { values: [], min: 0, max: 1 };
      const vals = f.values || [], mn = f.min || 0, mx = Math.max(f.max || 1, mn + 1e-12);
      for (let i = 0; i < vals.length; i++) {
        const [r, g, b] = rainbowColor((vals[i] - mn) / (mx - mn));
        colArr[i * 3] = r; colArr[i * 3 + 1] = g; colArr[i * 3 + 2] = b;
      }
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.BufferAttribute(posArr, 3));
      geo.setAttribute("color", new THREE.BufferAttribute(colArr, 3));
      geo.setIndex(data.tris || []);
      geo.computeBoundingBox();
      const bb = geo.boundingBox;
      const center = bb.getCenter(new THREE.Vector3());
      const size = bb.getSize(new THREE.Vector3());
      const maxDim = Math.max(size.x, size.y, size.z, 1);
      let maxU = 0;
      for (let i = 0; i < disp.length; i += 3) {
        const m = Math.hypot(disp[i], disp[i + 1], disp[i + 2]);
        if (m > maxU) maxU = m;
      }
      const s = maxU > 1e-12 ? (maxDim * 0.08) / maxU : 1.0;
      for (let i = 0; i < baseNodes.length; i++) posArr[i] = baseNodes[i] + disp[i] * s;
      geo.attributes.position.needsUpdate = true;
      geo.computeVertexNormals();
      const mesh = new THREE.Mesh(geo, new THREE.MeshPhongMaterial({ vertexColors: true, side: THREE.DoubleSide, shininess: 35 }));
      mesh.position.set(-center.x, -center.y, -center.z);
      const wire = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: 0x0f172a, wireframe: true, transparent: true, opacity: 0.14 }));
      wire.position.copy(mesh.position);
      f3d.group.add(mesh);
      f3d.group.add(wire);
      f3d.controls.target.set(0, 0, 0);
      f3d.camera.position.set(maxDim * 1.35, maxDim * 0.95, maxDim * 1.45);
      f3d.controls.update();
      $("#f3d-leg-max").textContent = mx.toPrecision(4);
      $("#f3d-leg-min").textContent = mn.toPrecision(3);
    } catch (e) {
      // ignore if offline mesh missing
    }
  }

  async function syncFsdFromNl() {
    const txt = $("#fsd-nl-input")?.value || "";
    if (!txt.trim()) return;
    try {
      const cfg = await fetch("/api/studio/v3/fsd/parse-nl", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ instruction: txt }),
      }).then((r) => r.json());
      if (cfg.fixed_face) $("#fsd-fixed").value = cfg.fixed_face;
      if (cfg.load_face) $("#fsd-load-face").value = cfg.load_face;
      if (cfg.material_id) $("#fsd-mat").value = cfg.material_id;
      if (cfg.load_n) $("#fsd-load-n").value = cfg.load_n;
      if (cfg.safety_factor_req) $("#fsd-sf-req").value = cfg.safety_factor_req;
    } catch (e) {}
  }

  $("#fsd-nl-input")?.addEventListener("change", syncFsdFromNl);
  $$(".fsd-preset").forEach((b) => b.addEventListener("click", () => {
    $("#fsd-nl-input").value = b.dataset.nl;
    syncFsdFromNl();
  }));
  $("#fsd-step-input")?.addEventListener("change", (e) => {
    const f = e.target.files?.[0];
    if (!f) return;
    uploadedStepFile = f;
    $("#fsd-file-badge").textContent = `已选用户 CAD：${f.name} (${(f.size / 1024).toFixed(1)} KB)`;
  });

  $("#btn-run-fsd")?.addEventListener("click", async () => {
    const btn = $("#btn-run-fsd");
    btn.disabled = true;
    btn.textContent = "⏳ 本地 Abaqus 导入 STEP → C3D10 网格 → 真机求解中...";
    $("#fsd-status-note").textContent = "正在调用本地 Abaqus 2021 CAE 自动建模、划分四面体网格并求解...";
    try {
      let resp;
      if (uploadedStepFile) {
        const fd = new FormData();
        fd.append("file", uploadedStepFile);
        const qs = new URLSearchParams({
          instruction: $("#fsd-nl-input").value || "",
          fixed_face: $("#fsd-fixed").value,
          load_face: $("#fsd-load-face").value,
          load_n: $("#fsd-load-n").value,
          material_id: $("#fsd-mat").value,
          safety_factor_req: $("#fsd-sf-req").value,
        });
        resp = await fetch(`/api/studio/v3/fsd/upload-run?${qs.toString()}`, { method: "POST", body: fd });
      } else {
        resp = await fetch("/api/studio/v3/fsd/run-sample", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            instruction: $("#fsd-nl-input").value || "",
            fixed_face: $("#fsd-fixed").value,
            load_face: $("#fsd-load-face").value,
            load_n: parseFloat($("#fsd-load-n").value),
            material_id: $("#fsd-mat").value,
            safety_factor_req: parseFloat($("#fsd-sf-req").value),
          }),
        });
      }
      const d = await resp.json();
      if (!resp.ok) throw new Error(d.detail || "STEP FSD 运行失败");

      $("#f-mises").textContent = `${d.kpis.mises_max_mpa} MPa`;
      $("#f-util").textContent = `屈服利用率 ${d.kpis.stress_util_pct}% (${d.material.name})`;
      $("#f-umag").textContent = `${Number(d.kpis.u_mag_max_mm).toPrecision(4)} mm`;
      $("#f-mesh").textContent = `${d.mesh.element_type} · ${d.mesh.nodes} 节点 / ${d.mesh.elements} 单元`;
      const sfEl = $("#f-sf");
      sfEl.textContent = `${d.safety_factor} [${d.verdict}]`;
      sfEl.className = "m-value " + (d.verdict === "PASS" ? "ok" : "fail");
      $("#f-sf-req").textContent = `要求 SF ≥ ${d.safety_factor_req} · ${d.geometry.mass_g} g`;
      $("#f-wall").textContent = `${d.total_wall_seconds} s`;
      $("#f-geom").textContent = `${d.geometry.dx}×${d.geometry.dy}×${d.geometry.dz} mm · ${d.geometry.faces} 面`;
      $("#fsd-result-title").textContent = `✅ STEP 全自动求解完成 · ${d.part_name}`;
      if (d.html_3d_url) $("#btn-fsd-dl-3d").href = d.html_3d_url;
      if (d.docx_url) {
        $("#btn-fsd-dl-docx").href = d.docx_url;
        $("#btn-fsd-dl-docx").style.display = "inline-flex";
      }
      if (d.mesh_3d_case_id) await renderFsd3DCase(d.mesh_3d_case_id);
      $("#fsd-status-note").textContent = `✅ 全流程闭环完成（${d.total_wall_seconds}s）！已生成实时 3D 应力场、独立 3D HTML 与 Word 计算书。`;
    } catch (err) {
      $("#fsd-status-note").textContent = "STEP 自动仿真失败：" + err.message;
    } finally {
      btn.disabled = false;
      btn.textContent = "🚀 启动真机 Abaqus STEP 全自动仿真 (约 26s)";
    }
  });

  $("#btn-fsd-view-3d")?.addEventListener("click", () => {
    document.querySelector('.mode-tab[data-tab="odb"]').click();
    loadStress3DCase(lastFsdCaseId || "l_bracket_fsd");
  });

  // Universal Multi-Round Healer (Nonlinear Buckling / Any .inp)
  $("#btn-universal-heal")?.addEventListener("click", async () => {
    const btn = $("#btn-universal-heal");
    btn.disabled = true;
    btn.textContent = "⏳ 真机多轮自愈中 (Round 0 → Round 1)...";
    const banner = $("#heal-result-banner");
    banner.style.display = "none";
    try {
      const resp = await fetch("/api/studio/v3/universal-heal/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ use_buckling_sample: true, job_name: "BuckleStrip", max_rounds: 2 }),
      });
      const d = await resp.json();
      if (!resp.ok) throw new Error(d.detail || "多轮自愈失败");
      const r0 = d.rounds[0];
      const rLast = d.rounds[d.rounds.length - 1];
      $("#r-status").textContent = d.healed ? "AUTO-HEALED" : "FAILED";
      $("#r-status").className = "m-value " + (d.healed ? "ok" : "fail");
      $("#r-tail").textContent = `共执行 ${d.rounds_executed} 轮真机求解（总耗时 ${d.total_wall_seconds}s）`;
      $("#r-counts").textContent = `${rLast.increments} / ${rLast.cutbacks} / —`;
      $("#r-steptime").textContent = `R0 StepTime=${r0.final_step_time} → 最终=${rLast.final_step_time}`;
      $("#r-patch-status").textContent = d.healed ? "已多轮自愈" : "需人工介入";
      $("#r-patch-sub").textContent = rLast.label;
      $("#rescue-physics-hint").style.display = "none";
      renderTrajSvg(r0.trajectory, d.rounds.length > 1 ? rLast.trajectory : null);
      const diffTxt = (rLast.diff || "").trim() || "Round 0 直接收敛，无需打补丁。";
      $("#rescue-diff").innerHTML = diffTxt.split("\n").map((ln) => {
        const cls = ln.startsWith("+") && !ln.startsWith("+++") ? "dl-add" : ln.startsWith("-") && !ln.startsWith("---") ? "dl-del" : "dl-ctx";
        return `<span class="${cls}">${esc(ln)}</span>`;
      }).join("");
      banner.className = "heal-result-banner" + (d.healed ? "" : " err");
      banner.style.display = "block";
      banner.innerHTML = `<b>${d.healed ? "✅ 通用多轮自主自愈成功！" : "⚠️ 未在限定轮数内收敛"}</b><br/>`
        + d.rounds.map((r) => `• <b>Round ${r.round}</b> (${esc(r.label)})：${r.completed ? "COMPLETED ✓" : "发散 ✗"} · ${r.increments} 增量 / ${r.cutbacks} 回切 · StepTime=${r.final_step_time} (${r.wall_seconds}s)`).join("<br/>");
    } catch (err) {
      banner.className = "heal-result-banner err";
      banner.style.display = "block";
      banner.textContent = "通用多轮自愈失败：" + err.message;
    } finally {
      btn.disabled = false;
      btn.textContent = "🔥 样本2：非线性屈曲多轮真机自愈";
    }
  });

  // Boot initial data across tabs so every tab feels alive immediately!
  loadStatus();
  renderFsd3DCase("l_bracket_fsd");
  loadRescueSample();
  refreshOdb();
  loadGuardSample();
  requestModelPlan("");
})();
