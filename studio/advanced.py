"""Advanced Studio v1.1 engines:
1. Silent-Failure Auto-Fixer (deterministic code/INP repair raising health score 0 -> 100)
2. Universal Any-ODB Introspector (works on ANY Abaqus .odb via abaqus python odbAccess)
3. Universal Any-INP 3D Surface Mesh Previewer (reuses post.parse_inp)
4. 1-Second Real Abaqus syntaxcheck Gate (catches deck errors without solver tokens)
"""

from __future__ import annotations

import difflib
import json
import re
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any

from post.parse_inp import parse_inp
from studio.engine import ROOT, analyze_failure_bundle, audit_silent_failures
from tools.abaqus_cmd import get_abaqus_cmd

STUDIO_WORK = ROOT / "artifacts" / "studio_runs"
BATCH_CONTOURS = ROOT / "course" / "materials" / "module5" / "scripts" / "batch_contours.py"

# Python 2.7 / 3.10 dual-compatible ODB introspector run inside `abaqus python`
_ODB_INSPECTOR_PY27 = r'''# -*- coding: utf-8 -*-
from __future__ import print_function
import json
import math
import os
import sys
from odbAccess import openOdb

odb_path = sys.argv[1]
out_json = sys.argv[2]

odb = openOdb(odb_path, readOnly=True)
try:
    asm = odb.rootAssembly
    instances = []
    for iname in sorted(asm.instances.keys()):
        inst = asm.instances[iname]
        instances.append({
            "name": str(iname),
            "nodes": len(inst.nodes),
            "elements": len(inst.elements),
            "node_sets": sorted([str(k) for k in inst.nodeSets.keys()])[:15],
            "element_sets": sorted([str(k) for k in inst.elementSets.keys()])[:15],
        })

    steps_info = []
    last_frame = None
    last_step_name = ""
    for sname in odb.steps.keys():
        st = odb.steps[sname]
        frames = st.frames
        steps_info.append({
            "name": str(sname),
            "procedure": str(getattr(st, "procedure", "")),
            "num_frames": len(frames),
            "last_time": float(frames[-1].frameValue) if len(frames) else 0.0,
        })
        if len(frames):
            last_frame = frames[-1]
            last_step_name = str(sname)

    kpis = {}
    field_names = []
    if last_frame is not None:
        fouts = last_frame.fieldOutputs
        field_names = sorted([str(k) for k in fouts.keys()])

        if "S" in fouts.keys():
            s_vals = fouts["S"].values
            max_mises = None
            for v in s_vals:
                m = getattr(v, "mises", None)
                if m is not None and (max_mises is None or float(m) > max_mises):
                    max_mises = float(m)
            if max_mises is not None:
                kpis["MISES_MAX"] = max_mises

        if "U" in fouts.keys():
            u_vals = fouts["U"].values
            max_mag = None
            min_u2 = None
            max_u1 = None
            for v in u_vals:
                mag = getattr(v, "magnitude", None)
                if mag is not None and (max_mag is None or float(mag) > max_mag):
                    max_mag = float(mag)
                d = getattr(v, "data", None)
                if d is not None and len(d) >= 2:
                    if min_u2 is None or float(d[1]) < min_u2:
                        min_u2 = float(d[1])
                    if max_u1 is None or abs(float(d[0])) > abs(max_u1):
                        max_u1 = float(d[0])
            if max_mag is not None:
                kpis["U_MAG_MAX"] = max_mag
            if min_u2 is not None:
                kpis["U2_MIN"] = min_u2
            if max_u1 is not None:
                kpis["U1_EXTREME"] = max_u1

        if "PEEQ" in fouts.keys():
            p_vals = fouts["PEEQ"].values
            max_p = None
            for v in p_vals:
                d = getattr(v, "data", None)
                if d is not None and (max_p is None or float(d) > max_p):
                    max_p = float(d)
            if max_p is not None:
                kpis["PEEQ_MAX"] = max_p

        if "RF" in fouts.keys():
            rf_vals = fouts["RF"].values
            sum_rf = [0.0, 0.0, 0.0]
            max_rf_node = 0.0
            for v in rf_vals:
                d = getattr(v, "data", None)
                if d is not None:
                    for idx in range(min(3, len(d))):
                        sum_rf[idx] += float(d[idx])
                    mag = getattr(v, "magnitude", None)
                    if mag is not None and float(mag) > max_rf_node:
                        max_rf_node = float(mag)
            kpis["RF_NODE_MAX"] = max_rf_node
            kpis["RF_NET_MAG"] = math.sqrt(sum_rf[0]**2 + sum_rf[1]**2 + sum_rf[2]**2)

    payload = {
        "odb_name": os.path.basename(odb_path),
        "odb_bytes": os.path.getsize(odb_path),
        "kernel_python": sys.version.split()[0],
        "instances": instances,
        "total_nodes": sum([x["nodes"] for x in instances]),
        "total_elements": sum([x["elements"] for x in instances]),
        "steps": steps_info,
        "last_step": last_step_name,
        "field_variables": field_names,
        "kpis": kpis,
    }
    fh = open(out_json, "w")
    try:
        fh.write(json.dumps(payload, indent=2, sort_keys=True))
    finally:
        fh.close()
finally:
    odb.close()
'''


def _convert_fstring_line(line: str) -> str:
    """Convert simple single-line Python f-strings f"...{expr}..." to "...{}".format(expr)."""
    def _repl(match: re.Match[str]) -> str:
        quote = match.group(1)
        body = match.group(2)
        exprs: list[str] = []

        def _extract(m: re.Match[str]) -> str:
            inner = m.group(1).strip()
            if ":" in inner:
                expr, fmt = inner.split(":", 1)
                exprs.append(expr.strip())
                return "{:" + fmt + "}"
            exprs.append(inner)
            return "{}"

        new_body = re.sub(r"\{([^{}]+)\}", _extract, body)
        if not exprs:
            return quote + new_body + quote
        return f'{quote}{new_body}{quote}.format({", ".join(exprs)})'

    return re.sub(r'(?<![A-Za-z0-9_])f(["\'])((?:\\.|(?!\1).)*)\1', _repl, line)


def autofix_silent_failures(filename: str, content: str, abaqus_release: str = "2021") -> dict[str, Any]:
    """Deterministically repair caught silent-failure traps in .py / .inp and re-audit."""
    before = audit_silent_failures(filename, content, abaqus_release)
    ext = Path(filename or "script.py").suffix.lower()
    lines = content.splitlines()
    applied: list[str] = []

    if ext == ".py":
        new_lines: list[str] = []
        is_py27 = abaqus_release in ("2019", "2020", "2021", "2022", "2023", "")
        has_section = "Section(" in content and "SectionAssignment(" not in content
        injected_assignment = False

        for idx, ln in enumerate(lines):
            cur = ln

            # 1. pathlib -> os
            if is_py27 and re.search(r"\bfrom\s+pathlib\s+import\b|\bimport\s+pathlib\b", cur):
                cur = "import os  # [Auto-Fix] replaced pathlib for Abaqus Py2.7 compatibility"
                applied.append("替换 pathlib → import os（兼容 Abaqus Py2.7）")

            # 2. Strip function type annotations
            if is_py27 and re.search(r"^\s*def\s+\w+\([^)]*:\s*\w+", cur):
                cur = re.sub(r"(\b\w+)\s*:\s*[A-Za-z0-9_\[\], |]+(?=\s*[=,\)])", r"\1", cur)
                cur = re.sub(r"\)\s*->\s*[A-Za-z0-9_\[\], |]+\s*:", "):", cur)
                applied.append("移除函数类型注解（兼容 Abaqus Py2.7）")

            # 3. f-string -> .format()
            if is_py27 and re.search(r'(^|[\s(=,+])f["\']', cur):
                cur = _convert_fstring_line(cur)
                applied.append('转换 f-string → .format()（兼容 Abaqus Py2.7）')

            # 4. E=210 GPa -> 210000 MPa unit trap
            if re.search(r"Elastic\s*\(\s*table\s*=\s*\(\s*\(\s*2[01]\d(\.0)?\s*,", cur):
                cur = re.sub(r"(Elastic\s*\(\s*table\s*=\s*\(\s*\(\s*)(2[01]\d(?:\.0)?)", r"\g<1>210000.0", cur)
                applied.append("修正单位制陷阱：弹性模量 210 (GPa) → 210000.0 (MPa)")

            # 5. C3D8R -> C3D20R
            if re.search(r"\bC3D8R\b", cur):
                cur = re.sub(r"\bC3D8R\b", "C3D20R", cur)
                applied.append("升级单元类型：C3D8R → C3D20R（消除弯曲沙漏/自锁）")

            new_lines.append(cur)

            # 6. Inject missing SectionAssignment right after HomogeneousSolidSection
            if has_section and not injected_assignment and "HomogeneousSolidSection(" in cur:
                indent = re.match(r"^(\s*)", cur).group(1)
                m_sec = re.search(r"name\s*=\s*['\"]([^'\"]+)['\"]", cur)
                sec_name = m_sec.group(1) if m_sec else "Sec-1"
                new_lines.append(
                    f"{indent}p.SectionAssignment(region=(p.cells,), sectionName='{sec_name}')  "
                    "# [Auto-Fix] assign section to prevent ErrElemMissingSection"
                )
                injected_assignment = True
                applied.append(f"补齐漏掉的 SectionAssignment(sectionName='{sec_name}')")

            # 7. Inject assert len(var) > 0 right after unprotected geometric selector
            m_sel = re.match(r"^(\s*)(\w+)\s*=\s*.*\b(getByBoundingBox|getByBoundingCylinder|getByBoundingSphere|findAt)\s*\(", cur)
            if m_sel:
                window = "\n".join(lines[idx + 1 : min(len(lines), idx + 6)])
                if not re.search(r"\bassert\b|len\s*\(|_require_", window):
                    indent, var_name = m_sel.group(1), m_sel.group(2)
                    new_lines.append(
                        f"{indent}assert len({var_name}) > 0, '几何选择 {var_name} 为空！请核对包围盒坐标与容差'  # [Auto-Fix]"
                    )
                    applied.append(f"为几何选择器 {var_name} 注入防空断言 assert len({var_name}) > 0")

        fixed_content = "\n".join(new_lines) + ("\n" if content.endswith("\n") else "")

    elif ext == ".inp":
        fixed_content = content
        if re.search(r"\*Elastic\s*\r?\n\s*2[01]\d(\.0)?\s*,", fixed_content, re.IGNORECASE):
            fixed_content = re.sub(
                r"(\*Elastic\s*\r?\n\s*)2[01]\d(?:\.0)?(\s*,)",
                r"\g<1>210000.\g<2>",
                fixed_content,
                flags=re.IGNORECASE,
            )
            applied.append("修正 INP 弹性模量 210 → 210000. (mm-MPa-t)")
        if re.search(r"type\s*=\s*C3D8R", fixed_content, re.IGNORECASE):
            fixed_content = re.sub(r"type\s*=\s*C3D8R", "type=C3D20R", fixed_content, flags=re.IGNORECASE)
            applied.append("升级单元类型 C3D8R → C3D20R")
    else:
        fixed_content = content

    after = audit_silent_failures(filename, fixed_content, abaqus_release)
    diff_text = "\n".join(
        difflib.unified_diff(
            content.splitlines(),
            fixed_content.splitlines(),
            fromfile=f"{filename} (before)",
            tofile=f"{filename} (auto-fixed)",
            n=2,
            lineterm="",
        )
    )
    return {
        "before_score": before["health_score"],
        "after_score": after["health_score"],
        "applied_fixes": applied,
        "fixed_content": fixed_content,
        "diff": diff_text,
        "after_audit": after,
    }


def inspect_any_odb(odb_path: Path, export_contour: bool = True) -> dict[str, Any]:
    """Run real `abaqus python` introspector on ANY local .odb and optionally export Mises contour PNG."""
    odb_path = Path(odb_path).resolve()
    if not odb_path.is_file():
        raise FileNotFoundError(f"找不到 ODB 文件：{odb_path}")

    abq = get_abaqus_cmd()
    if not abq:
        raise RuntimeError("本机未检测到 Abaqus 命令，无法直接读取自定义 .odb。")

    run_id = "odb_" + uuid.uuid4().hex[:8]
    workdir = STUDIO_WORK / run_id
    workdir.mkdir(parents=True, exist_ok=True)
    script_path = workdir / "inspect_odb.py"
    out_json = workdir / "odb_summary.json"
    script_path.write_text(_ODB_INSPECTOR_PY27, encoding="utf-8")

    t0 = time.time()
    proc = subprocess.run(
        [abq, "python", str(script_path), str(odb_path), str(out_json)],
        cwd=str(workdir),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=120,
    )
    if not out_json.is_file():
        raise RuntimeError(f"ODB 读取失败：{proc.stdout[-400:]} {proc.stderr[-400:]}")

    summary = json.loads(out_json.read_text(encoding="utf-8"))
    summary["run_id"] = run_id
    summary["inspect_seconds"] = round(time.time() - t0, 2)

    images: list[str] = []
    if export_contour and "S" in (summary.get("field_variables") or []) and BATCH_CONTOURS.is_file():
        contour_dir = workdir / "contours"
        try:
            subprocess.run(
                [
                    abq, "cae", f"noGUI={BATCH_CONTOURS}", "--",
                    str(odb_path), "--out", str(contour_dir),
                    "--field", "S", "--invariant", "Mises",
                ],
                cwd=str(workdir),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=120,
            )
            for png in sorted(contour_dir.glob("*_deformed.png")):
                dst = workdir / png.name
                dst.write_bytes(png.read_bytes())
                images.append(f"/api/studio/run-image/{run_id}/{dst.name}")
        except Exception:
            pass
    summary["images"] = images

    # Write a standalone downloadable HTML report for this custom ODB!
    kpi_rows = "".join(
        f"<tr><td><code>{k}</code></td><td><b>{v:.6g}</b></td></tr>"
        for k, v in (summary.get("kpis") or {}).items()
    )
    inst_rows = "".join(
        f"<tr><td>{x['name']}</td><td>{x['nodes']}</td><td>{x['elements']}</td></tr>"
        for x in summary.get("instances", [])
    )
    html_report = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>ODB 自动提数报告 - {summary['odb_name']}</title>
<style>body{{font-family:"Microsoft YaHei",sans-serif;max-width:960px;margin:28px auto;padding:0 18px;color:#0f172a}}
table{{width:100%;border-collapse:collapse;margin:14px 0}}th,td{{border:1px solid #cbd5e1;padding:8px 10px;text-align:left}}
th{{background:#f1f5f9}}</style></head><body>
<h1>Abaqus ODB 自动提数与体检报告 — {summary['odb_name']}</h1>
<p>总节点数：<b>{summary['total_nodes']}</b> ｜ 总单元数：<b>{summary['total_elements']}</b> ｜ 末分析步：<b>{summary['last_step']}</b> ｜ 内核 Python：<b>{summary['kernel_python']}</b></p>
<h2>关键场变量极值 (KPI)</h2><table><thead><tr><th>指标</th><th>实测值</th></tr></thead><tbody>{kpi_rows}</tbody></table>
<h2>装配实例统计</h2><table><thead><tr><th>Instance</th><th>节点数</th><th>单元数</th></tr></thead><tbody>{inst_rows}</tbody></table>
</body></html>"""
    (workdir / "custom_odb_report.html").write_text(html_report, encoding="utf-8")
    summary["html_report_url"] = f"/api/studio/run-file/{run_id}/custom_odb_report.html"
    return summary


def preview_any_inp_mesh(inp_text: str, filename: str = "model.inp") -> dict[str, Any]:
    """Parse ANY Abaqus .inp into multi-part Three.js surface mesh + metadata + Silent-Failure audit."""
    run_id = "inp_" + uuid.uuid4().hex[:8]
    workdir = STUDIO_WORK / run_id
    workdir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename or "model.inp").name
    inp_path = workdir / safe_name
    inp_path.write_text(inp_text, encoding="utf-8")

    t0 = time.perf_counter()
    parsed = parse_inp(inp_path)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    materials = re.findall(r"^\*Material\s*,\s*name\s*=\s*([^\r\n,]+)", inp_text, re.IGNORECASE | re.MULTILINE)
    steps = re.findall(r"^\*Step\s*,\s*name\s*=\s*([^\r\n,]+)", inp_text, re.IGNORECASE | re.MULTILINE)
    guard = audit_silent_failures(safe_name, inp_text, "2021")

    # Compact parts list for browser Three.js rendering
    parts_out = []
    for part in parsed.get("parts") or []:
        parts_out.append({
            "name": part.get("name", "Part"),
            "element_type": part.get("element_type", ""),
            "node_count": part.get("node_count", 0),
            "element_count": part.get("element_count", 0),
            "positions": part.get("nodes") or part.get("positions") or part.get("vertices") or [],
            "indices": part.get("tris") or part.get("indices") or part.get("triangles") or [],
        })

    return {
        "filename": safe_name,
        "parse_ms": elapsed_ms,
        "part_count": parsed.get("part_count", len(parts_out)),
        "node_count": parsed.get("node_count", 0),
        "element_count": parsed.get("element_count", 0),
        "bbox": parsed.get("bbox"),
        "materials": materials,
        "steps": steps,
        "parts": parts_out,
        "guard_audit": guard,
    }


def run_inp_syntaxcheck(inp_text: str, filename: str = "check.inp") -> dict[str, Any]:
    """Run real local Abaqus syntaxcheck (~2 seconds, zero solver tokens) and diagnose .dat."""
    abq = get_abaqus_cmd()
    if not abq:
        raise RuntimeError("本机未检测到 Abaqus 命令，无法执行真机 syntaxcheck。")

    run_id = "syn_" + uuid.uuid4().hex[:8]
    workdir = STUDIO_WORK / run_id
    workdir.mkdir(parents=True, exist_ok=True)
    job_name = "SyntaxCheck"
    inp_path = workdir / f"{job_name}.inp"
    inp_path.write_text(inp_text, encoding="utf-8")

    t0 = time.time()
    proc = subprocess.run(
        [abq, f"job={job_name}", f"input={inp_path.name}", "syntaxcheck", "interactive"],
        cwd=str(workdir),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=90,
    )
    wall_s = round(time.time() - t0, 2)
    dat_file = workdir / f"{job_name}.dat"
    dat_text = dat_file.read_text(encoding="utf-8", errors="replace") if dat_file.exists() else ""

    errors = [ln.strip() for ln in dat_text.splitlines() if "***ERROR" in ln.upper()]
    warnings = [ln.strip() for ln in dat_text.splitlines() if "***WARNING" in ln.upper()]
    diag = analyze_failure_bundle(dat_text=dat_text, log_text=proc.stdout + "\n" + proc.stderr, inp_text=inp_text)
    passed = (len(errors) == 0) and ("EXITED WITH AN ERROR" not in (proc.stdout + proc.stderr).upper())

    return {
        "filename": filename,
        "passed": passed,
        "wall_seconds": wall_s,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors[:12],
        "warnings": warnings[:12],
        "diagnosis": diag,
    }
