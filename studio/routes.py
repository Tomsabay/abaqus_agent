"""FastAPI router for Abaqus Agent Studio v1.0 (/studio & /api/studio/*)."""

from __future__ import annotations

import asyncio
import difflib
import json
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any

import yaml
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from reporting import export_offline_run_report
from reporting.limits import judge_kpis, load_limits, overall_verdict
from studio.advanced import (
    autofix_silent_failures,
    inspect_any_odb,
    preview_any_inp_mesh,
    run_inp_syntaxcheck,
)
from studio.engine import (
    ROOT,
    analyze_failure_bundle,
    audit_silent_failures,
    parse_sta_trajectory,
    plan_with_openai_compatible_llm,
    smart_parametric_plan,
)
from studio.v2_autonomous import (
    build_standalone_3d_html,
    find_builtin_3d_meshes,
    load_3d_mesh_for_case,
    run_autonomous_design_optimization,
    run_multi_round_auto_heal,
)
from studio.v3_fsd import (
    FACE_LABELS,
    MATERIAL_PRESETS,
    build_nonlinear_instability_sample_inp,
    ensure_sample_step_part,
    inspect_inp_tunable_params,
    parse_step_nl_instruction,
    run_inp_parametric_sweep,
    run_step_fsd_pipeline,
    run_universal_inp_healer,
)
from tools.abaqus_cmd import detect_abaqus_release, get_abaqus_cmd

router = APIRouter()
FRONTEND_DIR = ROOT / "frontend"
STUDIO_WORK = ROOT / "artifacts" / "studio_runs"
LIMITS_PATH = (
    ROOT / "course" / "materials" / "module5" / "limits.yaml"
    if (ROOT / "course" / "materials" / "module5" / "limits.yaml").is_file()
    else ROOT / "data" / "samples" / "limits.yaml"
)
TEMPLATE_DOCX = ROOT / "course" / "materials" / "module5" / "report_template.docx"


def _builtin_samples_meta() -> dict[str, Path]:
    nonconv_priv = ROOT / "course" / "materials" / "module4" / "nonconv" / "run_baseline_direct_1e-5"
    nonconv_pub = ROOT / "data" / "samples" / "nonconv_fail"
    return {
        "cantilever": ROOT / "artifacts" / "winpc_sprint_20261128" / "demo3_odb_report" / "run_cantilever",
        "plate_hole": ROOT / "artifacts" / "winpc_sprint_20261128" / "demo3_odb_report" / "run_plate_hole",
        "nonconv_fail": nonconv_priv if nonconv_priv.is_dir() else nonconv_pub,
    }


@router.get("/studio")
async def serve_studio():
    """Flagship v1.0 3-in-1 Drop-in Engineering Studio."""
    page = FRONTEND_DIR / "studio.html"
    if not page.is_file():
        raise HTTPException(status_code=404, detail="studio.html not found")
    return FileResponse(str(page), media_type="text/html; charset=utf-8")


@router.get("/api/studio/status")
async def studio_status():
    """Live environment health + MCP config snippet."""
    abq_cmd = ""
    abq_ver = ""
    abq_ok = False
    try:
        abq_cmd = get_abaqus_cmd()
        abq_ver = detect_abaqus_release() or "2021"
        abq_ok = bool(abq_cmd)
    except Exception:
        abq_ok = False

    mcp_config = {
        "mcpServers": {
            "abaqus-agent": {
                "command": sys.executable,
                "args": [str(ROOT / "mcp_server.py")],
            }
        }
    }
    return {
        "version": "1.0.0-studio",
        "abaqus_available": abq_ok,
        "abaqus_release": abq_ver or "Not Detected (Offline Sandbox Ready)",
        "python_version": sys.version.split()[0],
        "mcp_config": mcp_config,
        "mcp_tools": [
            "audit_silent_failures_tool",
            "diagnose_solver_logs_tool",
            "generate_spec",
            "validate_spec",
            "start_run",
            "check_contracts_tool",
            "run_simulation_diff_tool",
            "get_kpi_recipe_tool",
        ],
    }


# ── Module 1: Non-Convergence Auto-Healer ────────────────────────────────────

class RescueTextRequest(BaseModel):
    msg_text: str = ""
    sta_text: str = ""
    dat_text: str = ""
    log_text: str = ""
    inp_text: str = ""


class RescueSolveRequest(BaseModel):
    patched_inp: str
    job_name: str = "HealedJob"


@router.get("/api/studio/rescue/sample")
async def rescue_load_sample():
    """Load real Abaqus plastic-cantilever divergence sample (works even without Abaqus installed!)."""
    sample_dir = _builtin_samples_meta()["nonconv_fail"]
    inp = (sample_dir / "CantileverPlastic.inp").read_text(encoding="utf-8", errors="replace")
    sta = (sample_dir / "CantileverPlastic.sta").read_text(encoding="utf-8", errors="replace")
    msg = (sample_dir / "CantileverPlastic_msg_body.txt").read_text(encoding="utf-8", errors="replace")
    analysis = analyze_failure_bundle(msg_text=msg, sta_text=sta, inp_text=inp)
    return {
        "sample_name": "弹塑性悬臂梁力控 -5000 N 发散实机样本（真实 Abaqus .msg/.sta/.inp）",
        "inp_text": inp,
        "sta_text": sta,
        "msg_excerpt": "\n".join(msg.splitlines()[-45:]),
        "analysis": analysis,
    }


@router.post("/api/studio/rescue/analyze")
async def rescue_analyze(req: RescueTextRequest):
    return analyze_failure_bundle(
        msg_text=req.msg_text,
        sta_text=req.sta_text,
        dat_text=req.dat_text,
        log_text=req.log_text,
        inp_text=req.inp_text,
    )


@router.post("/api/studio/rescue/upload")
async def rescue_upload(files: list[UploadFile] = File(...)):
    """Drag-and-drop multiple job files (.msg / .sta / .dat / .log / .inp)."""
    buckets = {"msg": "", "sta": "", "dat": "", "log": "", "inp": ""}
    names = []
    for f in files:
        raw = await f.read()
        text = raw.decode("utf-8", errors="replace")
        ext = Path(f.filename or "").suffix.lower().lstrip(".")
        names.append(f.filename)
        if ext in buckets:
            buckets[ext] += "\n" + text
        elif "msg" in (f.filename or "").lower():
            buckets["msg"] += "\n" + text
    analysis = analyze_failure_bundle(
        msg_text=buckets["msg"],
        sta_text=buckets["sta"],
        dat_text=buckets["dat"],
        log_text=buckets["log"],
        inp_text=buckets["inp"],
    )
    return {"uploaded_files": names, "inp_text": buckets["inp"], "analysis": analysis}


@router.post("/api/studio/rescue/apply-and-solve")
async def rescue_apply_and_solve(req: RescueSolveRequest):
    """Apply patched .inp and run REAL local Abaqus solver synchronously (in thread)."""
    if not req.patched_inp.strip():
        raise HTTPException(status_code=400, detail="patched_inp is empty")

    def _run() -> dict[str, Any]:
        abq = get_abaqus_cmd()
        if not abq:
            raise RuntimeError("本机未检测到 Abaqus 命令，无法执行真机重算（诊断与补丁生成可离线使用）。")
        run_id = "heal_" + uuid.uuid4().hex[:8]
        workdir = STUDIO_WORK / run_id
        workdir.mkdir(parents=True, exist_ok=True)
        safe_job = "".join(c for c in req.job_name if c.isalnum() or c == "_")[:24] or "HealedJob"
        inp_path = workdir / f"{safe_job}.inp"
        inp_path.write_text(req.patched_inp, encoding="utf-8")

        t0 = time.time()
        proc = subprocess.run(
            [abq, f"job={safe_job}", f"input={inp_path.name}", "interactive"],
            cwd=str(workdir),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=300,
        )
        wall_s = round(time.time() - t0, 2)
        sta_file = workdir / f"{safe_job}.sta"
        sta_text = sta_file.read_text(encoding="utf-8", errors="replace") if sta_file.exists() else ""
        traj = parse_sta_trajectory(sta_text)
        return {
            "run_id": run_id,
            "job_name": safe_job,
            "wall_seconds": wall_s,
            "returncode": proc.returncode,
            "completed": bool(traj["completed"]),
            "trajectory": traj,
            "odb_exists": (workdir / f"{safe_job}.odb").exists(),
        }

    try:
        return await asyncio.to_thread(_run)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Module 2: ODB Lens & 1-Click Word/Excel/HTML Delivery Report ─────────────

class OdbEvaluateRequest(BaseModel):
    case_id: str = "plate_hole"
    custom_limits: dict[str, float] = Field(default_factory=dict)


def _load_odb_sample(case_id: str) -> dict[str, Any]:
    samples = _builtin_samples_meta()
    run_dir = samples.get(case_id)
    if run_dir and (run_dir / "result.json").exists():
        res = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
        kpis = res.get("kpis") or {}
        imgs = [p.name for p in sorted(run_dir.glob("*.png"))]
        return {"case_id": case_id, "run_dir": run_dir, "model_name": res.get("model_name", case_id), "kpis": kpis, "images": imgs}

    # Fallback to course/materials/module5/cases frozen real ODB KPI JSONs
    m5 = ROOT / "course" / "materials" / "module5" / "cases"
    if case_id == "cantilever" and (m5 / "Cantilever_kpi_result.json").exists():
        d = json.loads((m5 / "Cantilever_kpi_result.json").read_text(encoding="utf-8"))
        return {"case_id": "cantilever", "run_dir": m5, "model_name": "Cantilever", "kpis": d.get("kpis", {}), "images": []}
    if (m5 / "PlateWithHole_kpi_result.json").exists():
        d = json.loads((m5 / "PlateWithHole_kpi_result.json").read_text(encoding="utf-8"))
        return {"case_id": "plate_hole", "run_dir": m5, "model_name": "PlateWithHole", "kpis": d.get("kpis", {}), "images": []}
    pub_ph = ROOT / "data" / "samples" / "plate_hole_result.json"
    if pub_ph.is_file():
        d = json.loads(pub_ph.read_text(encoding="utf-8"))
        return {"case_id": "plate_hole", "run_dir": pub_ph.parent, "model_name": d.get("model_name", "PlateWithHole"), "kpis": d.get("kpis", {}), "images": []}
    raise HTTPException(status_code=404, detail=f"ODB sample '{case_id}' not found")


@router.post("/api/studio/odb/evaluate")
async def odb_evaluate(req: OdbEvaluateRequest):
    """Evaluate real ODB KPIs against editable engineering limits (deterministic pass/fail)."""
    sample = _load_odb_sample(req.case_id)
    limits_data = load_limits(LIMITS_PATH)
    # Apply any live slider overrides from the UI
    for k, val in req.custom_limits.items():
        if k in limits_data:
            limits_data[k] = limits_data[k].__class__(
                name=limits_data[k].name,
                label=limits_data[k].label,
                value=float(val),
                unit=limits_data[k].unit,
                direction=limits_data[k].direction,
                absolute=limits_data[k].absolute,
                source="用户在 Studio 限值面板实时设定",
            )
    judgements = judge_kpis(sample["kpis"], limits_data)
    verdict_text = overall_verdict(judgements)
    all_ok = all(j.ok for j in judgements if j.judged) and any(j.judged for j in judgements)

    rows = []
    for j in judgements:
        rows.append({
            "kpi": j.name,
            "label": j.label,
            "measured": j.actual,
            "limit": j.limit.value if j.limit else None,
            "unit": j.unit,
            "direction": j.limit.direction if j.limit else "max",
            "utilisation_pct": round(j.utilisation_pct, 2) if j.utilisation_pct is not None else None,
            "status": "PASS" if j.ok else ("FAIL" if j.judged else "UNJUDGED"),
            "verdict_cn": j.verdict,
            "source": j.source,
        })

    return {
        "case_id": sample["case_id"],
        "model_name": sample["model_name"],
        "overall_verdict": "PASS" if all_ok else "FAIL",
        "overall_verdict_cn": verdict_text,
        "kpis": sample["kpis"],
        "judgements": rows,
        "images": [f"/api/studio/odb/image/{sample['case_id']}/{img}" for img in sample["images"]],
        "can_export_docx": sample["run_dir"].is_dir() and (sample["run_dir"] / "result.json").exists(),
    }


@router.get("/api/studio/odb/image/{case_id}/{filename}")
async def odb_image(case_id: str, filename: str):
    sample = _load_odb_sample(case_id)
    safe = Path(filename).name
    fp = sample["run_dir"] / safe
    if not fp.is_file() or fp.suffix.lower() not in (".png", ".jpg", ".jpeg"):
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(str(fp), media_type="image/png")


@router.get("/api/studio/odb/export/{case_id}/{fmt}")
async def odb_export(case_id: str, fmt: str):
    """1-click download real Word (.docx), Excel (.xlsx), HTML (.html), or Markdown (.md) report."""
    sample = _load_odb_sample(case_id)
    run_dir = sample["run_dir"]
    if not (run_dir / "result.json").exists():
        raise HTTPException(status_code=400, detail="Full run bundle required for report export")

    fmt = fmt.lower()
    out_dir = STUDIO_WORK / "exports"
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"{sample['model_name']}_{uuid.uuid4().hex[:6]}"

    if fmt == "docx":
        out_path = out_dir / f"{stem}_计算书.docx"
        subprocess.run(
            [
                sys.executable, str(ROOT / "reporting" / "build_docx_report.py"),
                str(run_dir), "--template", str(TEMPLATE_DOCX),
                "--limits", str(LIMITS_PATH), "--out", str(out_path),
            ],
            cwd=str(ROOT), check=True, capture_output=True, text=True, errors="replace",
        )
        return FileResponse(
            str(out_path),
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename=f"{sample['model_name']}_计算书.docx",
        )

    if fmt == "xlsx":
        out_path = out_dir / f"{stem}_数据册.xlsx"
        cant_dir = _builtin_samples_meta()["cantilever"]
        plate_dir = _builtin_samples_meta()["plate_hole"]
        dirs = [str(d) for d in (cant_dir, plate_dir) if (d / "result.json").exists()] or [str(run_dir)]
        subprocess.run(
            [
                sys.executable, str(ROOT / "reporting" / "build_xlsx_workbook.py"),
                *dirs, "--limits", str(LIMITS_PATH), "--out", str(out_path),
            ],
            cwd=str(ROOT), check=True, capture_output=True, text=True, errors="replace",
        )
        return FileResponse(
            str(out_path),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=f"{sample['model_name']}_数据册.xlsx",
        )

    if fmt in ("html", "md"):
        out_path = out_dir / f"{stem}_report.{fmt}"
        export_offline_run_report(run_dir, out_path, template="engineering_delivery", export_format=fmt)
        media = "text/html; charset=utf-8" if fmt == "html" else "text/markdown; charset=utf-8"
        return FileResponse(str(out_path), media_type=media, filename=f"{sample['model_name']}_report.{fmt}")

    raise HTTPException(status_code=400, detail=f"Unsupported format: {fmt}")


# ── Module 3: Silent-Failure Guard ───────────────────────────────────────────

class GuardAuditRequest(BaseModel):
    filename: str = "script.py"
    content: str
    abaqus_release: str = "2021"


@router.post("/api/studio/guard/audit")
async def guard_audit(req: GuardAuditRequest):
    return audit_silent_failures(req.filename, req.content, req.abaqus_release)


@router.get("/api/studio/guard/sample")
async def guard_sample():
    """Return a realistic buggy Abaqus script demonstrating 4 simultaneous silent-failure traps."""
    sample_code = '''# AI 生成的悬臂梁建模脚本（暗藏 4 个典型静默算错/编译炸弹）
from pathlib import Path
from abaqus import *
from abaqusConstants import *

def build_beam(L: float = 100.0):
    model = mdb.Model(name='Beam')
    p = model.Part(name='Part-1', dimensionality=THREE_D, type=DEFORMABLE_BODY)
    # 陷阱 1: 单位制把钢的 E=210000 MPa 误写成 210 GPa（位移直接错 1000 倍，求解器不报错！）
    model.Material(name='Steel').Elastic(table=((210.0, 0.3),))
    model.HomogeneousSolidSection(name='Sec-1', material='Steel')
    # 陷阱 2: 建了截面但漏掉 SectionAssignment
    # 陷阱 3: 包围盒选面后没有任何非空断言
    fixed_faces = p.faces.getByBoundingBox(zMin=-0.01, zMax=0.01)
    p.Set(name='FIXED', faces=fixed_faces)
    # 陷阱 4: C3D8R 单层粗网弯曲沙漏风险 + Python 2.7 不兼容 f-string
    p.setElementType(regions=(p.cells,), elemTypes=(mesh.ElemType(elemCode=C3D8R),))
    print(f"Built beam L={L} mm")
'''
    audit = audit_silent_failures("ai_generated_beam.py", sample_code, "2021")
    return {"filename": "ai_generated_beam.py", "content": sample_code, "audit": audit}


# ── Module 4: Smart Parametric Modeling & Universal LLM ─────────────────────

class ModelPlanRequest(BaseModel):
    text: str
    current_params: dict[str, Any] | None = None
    current_spec_yaml: str = ""
    llm_mode: str = "smart_local"   # smart_local | openai_compatible
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""


class ModelSolveRequest(BaseModel):
    spec_yaml: str


@router.post("/api/studio/model/plan")
async def model_plan(req: ModelPlanRequest):
    rel = "2021"
    try:
        rel = detect_abaqus_release() or "2021"
    except Exception:
        pass

    prev_yaml = req.current_spec_yaml or ""
    if req.llm_mode == "openai_compatible" and req.llm_base_url and req.llm_model:
        try:
            res = await asyncio.to_thread(
                plan_with_openai_compatible_llm,
                req.text,
                base_url=req.llm_base_url,
                api_key=req.llm_api_key,
                model=req.llm_model,
                current_spec_yaml=prev_yaml,
                abaqus_release=rel,
            )
            diff_text = "\n".join(difflib.unified_diff(prev_yaml.splitlines(), res["spec_yaml"].splitlines(), fromfile="before.yaml", tofile="after.yaml", lineterm="")) if prev_yaml else ""
            return {"mode": "llm", "model_used": res["model_used"], "spec_yaml": res["spec_yaml"], "diff": diff_text, "params": req.current_params or {}, "analytical": None}
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"LLM API 调用失败：{e}")

    res = smart_parametric_plan(req.text, req.current_params, abaqus_release=rel)
    diff_text = "\n".join(difflib.unified_diff(prev_yaml.splitlines(), res["spec_yaml"].splitlines(), fromfile="before.yaml", tofile="after.yaml", lineterm="")) if prev_yaml else ""
    return {
        "mode": "smart_local",
        "params": res["params"],
        "spec_yaml": res["spec_yaml"],
        "diff": diff_text,
        "analytical": res["analytical"],
    }


@router.post("/api/studio/model/solve")
async def model_solve(req: ModelSolveRequest):
    """Run real Abaqus orchestrator from Studio spec_yaml and return KPIs + contours."""
    spec = yaml.safe_load(req.spec_yaml)
    if not isinstance(spec, dict):
        raise HTTPException(status_code=400, detail="Invalid spec_yaml")

    def _run() -> dict[str, Any]:
        from agent.orchestrator import AbaqusOrchestrator
        run_id = "model_" + uuid.uuid4().hex[:8]
        workdir = STUDIO_WORK / run_id
        workdir.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        orch = AbaqusOrchestrator(
            spec_dict=spec,
            workdir=str(workdir),
            runner_cfg={"cpus": 2, "export_images": True},
        )
        res = orch.run()
        wall_s = round(time.time() - t0, 2)
        imgs = [f"/api/studio/run-image/{run_id}/{p.name}" for p in sorted(workdir.glob("*.png"))]
        return {
            "run_id": run_id,
            "status": res.get("status", "UNKNOWN"),
            "wall_seconds": wall_s,
            "kpis": res.get("kpis") or {},
            "images": imgs,
        }

    try:
        return await asyncio.to_thread(_run)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/studio/run-image/{run_id}/{filename}")
async def studio_run_image(run_id: str, filename: str):
    safe_run = "".join(c for c in run_id if c.isalnum() or c == "_")
    safe_file = Path(filename).name
    fp = STUDIO_WORK / safe_run / safe_file
    if not fp.is_file() or fp.suffix.lower() not in (".png", ".jpg", ".jpeg"):
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(str(fp), media_type="image/png")


@router.get("/api/studio/run-file/{run_id}/{filename}")
async def studio_run_file(run_id: str, filename: str):
    safe_run = "".join(c for c in run_id if c.isalnum() or c == "_")
    safe_file = Path(filename).name
    fp = STUDIO_WORK / safe_run / safe_file
    if not fp.is_file() or fp.suffix.lower() not in (".html", ".md", ".json"):
        raise HTTPException(status_code=404, detail="File not found")
    media = "text/html; charset=utf-8" if fp.suffix.lower() == ".html" else "text/plain; charset=utf-8"
    return FileResponse(str(fp), media_type=media, filename=safe_file)


# ── v1.1 Advanced Endpoints: Auto-Fix, Universal Any-ODB, Any-INP 3D & syntaxcheck ──

@router.post("/api/studio/guard/autofix")
async def guard_autofix(req: GuardAuditRequest):
    """Deterministically auto-fix silent-failure traps and re-audit (0 -> 100 health score)."""
    return autofix_silent_failures(req.filename, req.content, req.abaqus_release)


class CustomOdbPathRequest(BaseModel):
    odb_path: str
    export_contour: bool = True


@router.post("/api/studio/odb/inspect-path")
async def odb_inspect_path(req: CustomOdbPathRequest):
    """Inspect ANY local Abaqus .odb file on disk via real abaqus python odbAccess."""
    try:
        return await asyncio.to_thread(inspect_any_odb, Path(req.odb_path), req.export_contour)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/studio/odb/upload-inspect")
async def odb_upload_inspect(file: UploadFile = File(...)):
    """Drag-and-drop upload ANY .odb file and auto-extract steps, instances, KPIs & contour."""
    if not (file.filename or "").lower().endswith(".odb"):
        raise HTTPException(status_code=400, detail="请上传 .odb 格式的 Abaqus 结果文件")
    up_dir = STUDIO_WORK / ("up_" + uuid.uuid4().hex[:8])
    up_dir.mkdir(parents=True, exist_ok=True)
    dst = up_dir / Path(file.filename).name
    dst.write_bytes(await file.read())
    try:
        return await asyncio.to_thread(inspect_any_odb, dst, True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class InpActionRequest(BaseModel):
    filename: str = "model.inp"
    inp_text: str


@router.post("/api/studio/inp/preview-mesh")
async def inp_preview_mesh(req: InpActionRequest):
    """Parse ANY .inp into 3D surface mesh triangles + Silent-Failure audit."""
    try:
        return await asyncio.to_thread(preview_any_inp_mesh, req.inp_text, req.filename)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"INP 解析失败：{e}")


@router.post("/api/studio/inp/upload-mesh")
async def inp_upload_mesh(file: UploadFile = File(...)):
    raw = (await file.read()).decode("utf-8", errors="replace")
    try:
        return await asyncio.to_thread(preview_any_inp_mesh, raw, file.filename or "uploaded.inp")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"INP 解析失败：{e}")


@router.get("/api/studio/inp/sample-assembly")
async def inp_sample_assembly():
    """Load real multi-part BearingBlock.inp assembly (Steel Housing + Bronze Bushing + Cover Plate)."""
    candidates = list((ROOT / "cases" / "bearing_block" / "runs").glob("*/BearingBlock.inp"))
    if not candidates:
        for fb in (
            ROOT / "cases" / "steel_frame_blast" / "SteelFrameBlast.inp",
            ROOT / "course" / "materials" / "module4" / "nonconv" / "run_baseline_direct_1e-5" / "CantileverPlastic.inp",
            ROOT / "data" / "samples" / "nonconv_fail" / "CantileverPlastic.inp",
        ):
            if fb.is_file():
                candidates = [fb]
                break
    src = candidates[0]
    text = src.read_text(encoding="utf-8", errors="replace")
    res = await asyncio.to_thread(preview_any_inp_mesh, text, src.name)
    res["inp_text"] = text
    return res


@router.post("/api/studio/inp/syntaxcheck")
async def inp_syntaxcheck(req: InpActionRequest):
    """Run real 2-second Abaqus syntaxcheck without consuming solver tokens."""
    try:
        return await asyncio.to_thread(run_inp_syntaxcheck, req.inp_text, req.filename)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── v2.0 Autonomous Engineering Loop Endpoints ───────────────────────────────

@router.get("/api/studio/v2/3d-cases")
async def v2_list_3d_cases():
    entries = find_builtin_3d_meshes()
    return {
        "cases": [{"id": k, "title": v["title"]} for k, v in entries.items()],
    }


@router.get("/api/studio/v2/3d-mesh/{case_id}")
async def v2_get_3d_mesh(case_id: str):
    """Return real Abaqus ODB 3D exterior surface mesh + Mises stress + displacement vectors."""
    try:
        return await asyncio.to_thread(load_3d_mesh_for_case, case_id)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/studio/v2/3d-html/{case_id}")
async def v2_export_3d_html(case_id: str):
    """Download a single standalone interactive 3D stress contour HTML report (no Abaqus needed!)."""
    from fastapi.responses import Response

    try:
        mesh = await asyncio.to_thread(load_3d_mesh_for_case, case_id)
        html_doc = build_standalone_3d_html(mesh, title=mesh.get("title", case_id))
        return Response(
            content=html_doc.encode("utf-8"),
            media_type="text/html; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{case_id}_interactive_3d_stress.html"'},
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class AutonomousOptimizeRequest(BaseModel):
    length_mm: float = 100.0
    load_n: float = 500.0
    max_mises_mpa: float = 180.0
    max_deflection_mm: float = 0.8
    max_iterations: int = 3
    init_w_mm: float = 18.0
    init_h_mm: float = 18.0


@router.post("/api/studio/v2/optimize")
async def v2_autonomous_optimize(req: AutonomousOptimizeRequest):
    """Run real multi-iteration Abaqus 2021 minimum-weight optimization under stress & deflection constraints."""
    try:
        return await asyncio.to_thread(
            run_autonomous_design_optimization,
            length_mm=req.length_mm,
            load_n=req.load_n,
            max_mises_mpa=req.max_mises_mpa,
            max_deflection_mm=req.max_deflection_mm,
            max_iterations=req.max_iterations,
            init_w_mm=req.init_w_mm,
            init_h_mm=req.init_h_mm,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class MultiRoundHealRequest(BaseModel):
    inp_text: str
    max_rounds: int = 3


@router.post("/api/studio/v2/auto-heal-loop")
async def v2_multi_round_heal(req: MultiRoundHealRequest):
    """Run autonomous multi-round SyntaxCheck -> Patch -> Solve -> Verify loop on real Abaqus."""
    try:
        return await asyncio.to_thread(run_multi_round_auto_heal, req.inp_text, req.max_rounds)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── v3.0 "FSD for FEA" Endpoints (STEP CAD -> 3D Stress & Universal Any-INP) ─

class StepParseNlRequest(BaseModel):
    instruction: str


class StepFsdSampleRequest(BaseModel):
    instruction: str = ""
    fixed_face: str = "x_min"
    load_face: str = "x_max"
    load_n: float = 2500.0
    load_dir: list[float] = Field(default_factory=lambda: [0.0, -1.0, 0.0])
    material_id: str = "Q235"
    mesh_size_mm: float = 0.0
    safety_factor_req: float = 1.5


@router.get("/api/studio/v3/fsd/meta")
async def v3_fsd_meta():
    return {
        "materials": MATERIAL_PRESETS,
        "faces": FACE_LABELS,
        "sample_step_name": "L_Bracket_Mounting.step",
    }


@router.post("/api/studio/v3/fsd/parse-nl")
async def v3_fsd_parse_nl(req: StepParseNlRequest):
    return parse_step_nl_instruction(req.instruction)


@router.post("/api/studio/v3/fsd/run-sample")
async def v3_fsd_run_sample(req: StepFsdSampleRequest):
    """Run Full Self-Driving STEP -> Abaqus C3D10 Solve -> 3D Stress HTML + Word on built-in industrial L-Bracket."""
    try:
        step_fp = await asyncio.to_thread(ensure_sample_step_part)
        cfg = parse_step_nl_instruction(req.instruction) if req.instruction.strip() else {
            "fixed_face": req.fixed_face,
            "load_face": req.load_face,
            "load_n": req.load_n,
            "load_dir": req.load_dir,
            "material_id": req.material_id,
            "safety_factor_req": req.safety_factor_req,
        }
        return await asyncio.to_thread(
            run_step_fsd_pipeline,
            step_path=step_fp,
            fixed_face=cfg["fixed_face"],
            load_face=cfg["load_face"],
            load_n=float(cfg["load_n"]),
            load_dir=cfg["load_dir"],
            material_id=cfg["material_id"],
            mesh_size_mm=req.mesh_size_mm,
            safety_factor_req=float(cfg["safety_factor_req"]),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/studio/v3/fsd/upload-run")
async def v3_fsd_upload_run(
    file: UploadFile = File(...),
    instruction: str = "",
    fixed_face: str = "x_min",
    load_face: str = "x_max",
    load_n: float = 2500.0,
    material_id: str = "Q235",
    safety_factor_req: float = 1.5,
):
    """Upload ANY .step / .stp CAD part from SolidWorks/UG/CATIA and run full Abaqus FSD solve."""
    raw = await file.read()
    safe_name = Path(file.filename or "part.step").name
    if Path(safe_name).suffix.lower() not in (".step", ".stp"):
        raise HTTPException(status_code=400, detail="请上传 .step 或 .stp 三维 CAD 文件")
    up_dir = STUDIO_WORK / ("step_up_" + uuid.uuid4().hex[:8])
    up_dir.mkdir(parents=True, exist_ok=True)
    step_fp = up_dir / safe_name
    step_fp.write_bytes(raw)
    cfg = parse_step_nl_instruction(instruction) if instruction.strip() else {
        "fixed_face": fixed_face,
        "load_face": load_face,
        "load_n": load_n,
        "load_dir": [0.0, -1.0, 0.0],
        "material_id": material_id,
        "safety_factor_req": safety_factor_req,
    }
    try:
        return await asyncio.to_thread(
            run_step_fsd_pipeline,
            step_path=step_fp,
            fixed_face=cfg["fixed_face"],
            load_face=cfg["load_face"],
            load_n=float(cfg["load_n"]),
            load_dir=cfg["load_dir"],
            material_id=cfg["material_id"],
            safety_factor_req=float(cfg["safety_factor_req"]),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/studio/v3/fsd/artifact/{run_id}/{filename}")
async def v3_fsd_artifact(run_id: str, filename: str):
    safe_id = "".join(c for c in run_id if c.isalnum() or c in ("_", "-"))
    safe_file = Path(filename).name
    fp = STUDIO_WORK / safe_id / safe_file
    if not fp.is_file() or safe_file not in ("report_3d.html", "report.docx", "fsd_summary.json"):
        raise HTTPException(status_code=404, detail="Artifact not found")
    mt = "text/html; charset=utf-8" if safe_file.endswith(".html") else (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document" if safe_file.endswith(".docx") else "application/json"
    )
    return FileResponse(str(fp), media_type=mt, filename=f"{safe_id}_{safe_file}")


class UniversalHealRequest(BaseModel):
    inp_text: str = ""
    use_buckling_sample: bool = False
    job_name: str = "UniHealJob"
    max_rounds: int = 2


@router.get("/api/studio/v3/universal-heal/sample")
async def v3_universal_heal_sample():
    return {
        "name": "BucklingStrip_Nonlinear.inp",
        "description": "几何非线性细长压杆屈曲失稳（2.6×欧拉临界载荷，Round 0 真机发散 → 自主升级阻尼稳定化与时间步长直至 COMPLETED）",
        "inp_text": build_nonlinear_instability_sample_inp(),
    }


@router.post("/api/studio/v3/universal-heal/run")
async def v3_universal_heal_run(req: UniversalHealRequest):
    inp = build_nonlinear_instability_sample_inp() if (req.use_buckling_sample or not req.inp_text.strip()) else req.inp_text
    try:
        return await asyncio.to_thread(
            run_universal_inp_healer,
            inp_text=inp,
            job_name=req.job_name,
            max_rounds=req.max_rounds,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class InpSweepInspectRequest(BaseModel):
    inp_text: str


class InpSweepRunRequest(BaseModel):
    inp_text: str
    param_key: str
    values: list[float]


@router.post("/api/studio/v3/inp-sweep/inspect")
async def v3_inp_sweep_inspect(req: InpSweepInspectRequest):
    return {"params": inspect_inp_tunable_params(req.inp_text)}


@router.post("/api/studio/v3/inp-sweep/run")
async def v3_inp_sweep_run(req: InpSweepRunRequest):
    try:
        return await asyncio.to_thread(
            run_inp_parametric_sweep,
            inp_text=req.inp_text,
            param_key=req.param_key,
            values=req.values,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
