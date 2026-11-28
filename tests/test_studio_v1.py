"""Tests for Abaqus Agent Studio v1.0 (Auto-Healer, ODB Lens, Silent-Failure Guard, Smart Planner, MCP)."""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402


def _client() -> TestClient:
    import server
    return TestClient(server.app)


def test_studio_page_and_status():
    c = _client()
    r = c.get("/studio")
    assert r.status_code == 200
    assert "ABAQUS" in r.text and "studio.js" in r.text

    st = c.get("/api/studio/status")
    assert st.status_code == 200
    data = st.json()
    assert data["version"] == "1.0.0-studio"
    assert "mcpServers" in data["mcp_config"]
    assert "audit_silent_failures_tool" in data["mcp_tools"]


def test_rescue_sample_diagnoses_and_generates_patch():
    c = _client()
    r = c.get("/api/studio/rescue/sample")
    assert r.status_code == 200
    data = r.json()
    analysis = data["analysis"]
    assert analysis["status"] == "FAILED"
    assert analysis["finding_count"] >= 1
    assert analysis["trajectory"]["cutbacks"] >= 10
    assert analysis["auto_patch"] is not None
    assert "*Boundary" in analysis["auto_patch"]["diff"]
    assert analysis["physics_hint"]


def test_silent_failure_guard_catches_all_major_traps():
    c = _client()
    r = c.get("/api/studio/guard/sample")
    assert r.status_code == 200
    audit = r.json()["audit"]
    assert audit["health_score"] < 50
    ids = {i["id"] for i in audit["issues"]}
    assert "py27_fstring" in ids
    assert "silent_empty_selector" in ids
    assert "unit_trap_E_GPa" in ids
    assert "c3d8r_bending_risk" in ids


def test_odb_lens_dynamic_limit_flip():
    c = _client()
    # Default limit for MISES_HOLE_EDGE is 235 MPa -> 295.57 MPa must FAIL / OVER LIMIT
    r1 = c.post("/api/studio/odb/evaluate", json={"case_id": "plate_hole", "custom_limits": {}})
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["kpis"]["MISES_HOLE_EDGE"] > 235.0
    assert d1["overall_verdict"] != "PASS"

    # Raising yield limit to 350 MPa must deterministically flip verdict to PASS!
    r2 = c.post("/api/studio/odb/evaluate", json={"case_id": "plate_hole", "custom_limits": {"MISES_HOLE_EDGE": 350.0}})
    assert r2.status_code == 200
    d2 = r2.json()
    mises_row = next(j for j in d2["judgements"] if j["kpi"] == "MISES_HOLE_EDGE")
    assert mises_row["utilisation_pct"] < 100.0


def test_smart_parametric_multi_turn_revision_actually_mutates_load_and_mesh():
    c = _client()
    r1 = c.post("/api/studio/model/plan", json={"text": "悬臂梁 100x10x10 mm，向下 1N，网格 5mm"})
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["params"]["load_n"] == 1.0
    assert d1["params"]["seed"] == 5.0

    # Follow-up Chinese revision MUST genuinely mutate load -> 20N and seed -> 2mm!
    r2 = c.post("/api/studio/model/plan", json={
        "text": "把载荷改成 20N，网格加密到 2mm，其他不要动",
        "current_params": d1["params"],
        "current_spec_yaml": d1["spec_yaml"],
    })
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["params"]["load_n"] == 20.0
    assert d2["params"]["seed"] == 2.0
    assert d2["diff"] != ""
    assert abs(d2["analytical"]["expected_u_tip_mm"] / d1["analytical"]["expected_u_tip_mm"] - 20.0) < 0.01


def test_mcp_new_silent_failure_and_healer_tools():
    import mcp_server

    loop = asyncio.new_event_loop()
    try:
        raw = loop.run_until_complete(mcp_server.audit_silent_failures_tool(
            filename="bad.py",
            content='print(f"hi")\np.faces.getByBoundingBox(xMin=0, xMax=1)\n',
            abaqus_release="2021",
        ))
    finally:
        loop.close()
    data = json.loads(raw)
    ids = {i["id"] for i in data["issues"]}
    assert "py27_fstring" in ids
    assert "silent_empty_selector" in ids


def test_silent_failure_autofix_raises_score_from_0_to_100():
    c = _client()
    sample = c.get("/api/studio/guard/sample").json()
    assert sample["audit"]["health_score"] == 0

    fix = c.post("/api/studio/guard/autofix", json={
        "filename": sample["filename"],
        "content": sample["content"],
        "abaqus_release": "2021",
    })
    assert fix.status_code == 200
    d = fix.json()
    assert d["before_score"] == 0
    assert d["after_score"] == 100
    assert d["after_audit"]["issue_count"] == 0
    assert len(d["applied_fixes"]) >= 5
    assert "210000.0" in d["fixed_content"]
    assert "assert len(fixed_faces) > 0" in d["fixed_content"]


def test_real_inp_assembly_3d_mesh_preview():
    c = _client()
    r = c.get("/api/studio/inp/sample-assembly")
    assert r.status_code == 200
    d = r.json()
    assert d["part_count"] >= 1
    assert d["node_count"] > 50
    assert d["element_count"] > 10
    assert any(len(p["positions"]) > 0 for p in d["parts"])


def test_v2_3d_stress_mesh_and_standalone_3d_html_export():
    c = _client()
    cases = c.get("/api/studio/v2/3d-cases").json()["cases"]
    ids = {x["id"] for x in cases}
    assert "bearing_block" in ids

    m = c.get("/api/studio/v2/3d-mesh/bearing_block")
    assert m.status_code == 200
    md = m.json()
    assert len(md["nodes"]) > 1000
    assert "mises" in md["fields"]
    assert md["fields"]["mises"]["max"] > 0

    h = c.get("/api/studio/v2/3d-html/bearing_block")
    assert h.status_code == 200
    assert "text/html" in h.headers["content-type"]
    assert "THREE.BufferGeometry" in h.text
    assert "const MESH =" in h.text
    assert "Star on GitHub" in h.text
    assert len(h.content) > 400_000


def test_v3_step_fsd_nl_parser_and_meta():
    c = _client()
    meta = c.get("/api/studio/v3/fsd/meta")
    assert meta.status_code == 200
    assert "Q235" in meta.json()["materials"]
    assert "AL6061" in meta.json()["materials"]

    p = c.post(
        "/api/studio/v3/fsd/parse-nl",
        json={"instruction": "底面固定，右端承受 3.5 kN 向下载荷，选 6061 铝合金，安全系数 2.0"},
    )
    assert p.status_code == 200
    d = p.json()
    assert d["fixed_face"] == "y_min"
    assert d["load_face"] == "x_max"
    assert d["load_n"] == 3500.0
    assert d["material_id"] == "AL6061"
    assert d["safety_factor_req"] == 2.0


def test_v3_universal_healer_sample_and_inp_sweep_inspector():
    c = _client()
    s = c.get("/api/studio/v3/universal-heal/sample")
    assert s.status_code == 200
    inp_text = s.json()["inp_text"]
    assert "*Static" in inp_text and "*Cload" in inp_text

    insp = c.post("/api/studio/v3/inp-sweep/inspect", json={"inp_text": inp_text})
    assert insp.status_code == 200
    keys = {p["key"] for p in insp.json()["params"]}
    assert "elastic_E" in keys
    assert "load_scale" in keys


def test_v3_zero_install_live_playground_exists():
    pg = Path(__file__).resolve().parent.parent / "docs" / "index.html"
    assert pg.is_file() and pg.stat().st_size > 400_000
    txt = pg.read_text(encoding="utf-8")
    assert "THREE.BufferGeometry" in txt
    assert "LIVE PLAYGROUND" in txt
    assert "Star on GitHub" in txt
