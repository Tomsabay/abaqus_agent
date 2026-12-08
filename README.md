# Abaqus Agent

**English** | [简体中文](README.zh-CN.md)

[![CI](https://github.com/Tomsabay/abaqus_agent/actions/workflows/ci.yml/badge.svg)](https://github.com/Tomsabay/abaqus_agent/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-AGPL--3.0--or--later-blue)](LICENSE)
[![Commercial licence](https://img.shields.io/badge/commercial%20licence-available-FF6B2B)](LICENSING.md)
[![Paid Setup & Debug](https://img.shields.io/badge/Paid_Setup_%26_Debug-%24199_%7C_%C2%A5199-10b981)](#need-a-stubborn-model-fixed-or-1v1-setup)
[![MCP Ready](https://img.shields.io/badge/MCP-Cursor%20%7C%20Claude%20Code-0ea5e9)](#connect-to-cursor--claude-code-mcp-server)
[![Live Playground](https://img.shields.io/badge/▶_Live_3D_Playground-No_Install_Required-22c55e)](https://tomsabay.github.io/abaqus_agent/)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](pyproject.toml)

### **"FSD for FEA": Arbitrary `.step` CAD Auto-Simulation, Interactive 3D ODB Stress HTML, Multi-Round Non-Convergence Self-Healer, Autonomous Weight Optimization & MCP Server for Abaqus**

> **Drop any `.step` CAD part from SolidWorks/UG/CATIA + one sentence → get a real local Abaqus C3D10 solve, Safety Factor verdict, standalone zero-Abaqus interactive 3D stress `.html`, and Word `.docx` report in 30 seconds.**
> Or [**try the Zero-Install Live 3D Playground right in your browser**](https://tomsabay.github.io/abaqus_agent/) (rotate real Abaqus 3D stress contours, drop your own `.inp` locally, and auto-fix silent-failure traps with zero Python/Abaqus installed). **100% local BYOL.**

![Abaqus Agent Studio v3.0 — FSD for FEA: STEP Auto-Simulation, 3D Stress Field & Multi-Round Self-Healer](docs/assets/studio_v1_showcase.gif)

---

## Try Studio v3.0 in 30 Seconds (Or Double-Click `launch_studio.bat`)

```bash
git clone https://github.com/Tomsabay/abaqus_agent.git
cd abaqus_agent
pip install -e ".[dev,report,mcp]"
python server.py   # or double-click launch_studio.bat / ./launch_studio.sh
# Open http://127.0.0.1:8000/studio
```

### What You Get Out of the Box in **Abaqus Agent Studio v3.0 · FSD** (`/studio`)

| Mode | What It Does | Real Abaqus 2021 Proof |
|---|---|---|
| **🎯 Arbitrary `.step` CAD → Full Self-Driving FEA** | Upload **any `.step/.stp` part** + one sentence (e.g. `"Fix left, 3.5 kN down on right, 6061-T6 Al, SF≥1.5"`) → auto-imports into Abaqus CAE, selects faces, meshes `C3D10`, solves, checks Safety Factor, exports **3D Stress HTML + Word `.docx`** | Real AP214 L-Bracket (`100×80×50 mm`, 2 bores + fillet): `Q235 2.5kN` (`26.05s`, `124.9 MPa`, `SF=1.88 PASS`) & `6061-T6 3.5kN` (`31.89s`, `175.69 MPa`, `1.079 mm`, `SF=1.57 PASS`, `37.7 KB .docx`) |
| **🔥 Interactive 3D Stress Field & Zero-Abaqus 3D HTML** | Renders real ODB per-node Mises stress & displacement in Three.js WebGL (deformation slider, animation, Light/Dark report mode, PNG snapshot) → **1-click standalone `.html`** anyone can rotate in Chrome without Abaqus! | Real 3-part **BearingBlock** 4-step contact ODB + **L-Bracket STEP FSD** + **PlateWithHole** + drop any local `.odb` + Word/Excel reports |
| **⚡ Universal Multi-Round Non-Convergence Self-Healer** | Drag `.msg / .sta / .dat / .inp` for `<25ms` root-cause diagnosis & patch, OR run **autonomous multi-round escalation** (`*Cload→*Boundary` → `*Static, stabilize` → `*Controls, IA=15`) until `COMPLETED` | Nonlinear slender strip buckling (`>13× Pcr`): **Round 0 FAILED** (`StepTime=0`) → **Round 1** (`StepTime=0.2`) → **Round 2 AUTO-HEALED** (`33 incs`, `StepTime=1.0 COMPLETED`) |
| **🚀 Autonomous Design Optimization & `.inp` Sweep** | Multi-iteration real Abaqus `build → solve → ODB KPI → physics sensitivity update` for minimum-weight Pareto design + auto-detected parameter sweeps on any `.inp` | `500 N / ≤180 MPa / ≤0.8 mm` (3 real `C3D20R` solves in `85.35s`): `254.34 g → 106.44 g` (**`-58.2%` mass saved**, `91.8%` stress & `42.4%` deflection util PASS) |
| **🛡️ Silent-Failure Guard + 1-Click Auto-Fix** | Paste any AI-generated `.py / .inp / .msg` → **7-trap firewall** + **1-click Auto-Fix (`0 → 100`)** before wasting solver tokens | Auto-fixes Py2.7 f-strings/pathlib/type-hints, `E=210→210000`, `C3D8R→C3D20R`, and injects `assert len(...) > 0` |
| **🌐 Zero-Install Live Playground (`docs/index.html`)** | Pure client-side Three.js + JS `.inp` parser + `.sta` Doctor + Guard Auto-Fix hosted on GitHub Pages — **zero Python, zero Abaqus, zero upload** | `1.07 MB` single HTML (`0` JS errors): instant 3D L-Bracket & BearingBlock stress + local browser `.inp` 3D viewer |

| 🎯 Arbitrary `.step` CAD → 30s Real Abaqus FSD | 🌐 Zero-Install Live 3D Playground (GitHub Pages) |
|---|---|
| ![Studio v3.0 STEP FSD](docs/assets/studio_v3_step_fsd.png) | ![Studio v3.0 Live Playground](docs/assets/studio_v3_playground.png) |

| ⚡ 3-Round Nonlinear Buckling Auto-Healer (`0 → 1.0`) | 🚀 Autonomous Weight Optimization (`-58.2%` Mass) |
|---|---|
| ![Studio v3.0 Universal Healer](docs/assets/studio_v3_universal_heal.png) | ![Studio v2.0 Autonomous Opt](docs/assets/studio_v2_autonomous_opt.png) |

---

## Connect to Cursor / Claude Code (MCP Server)

Drop this into `.cursor/mcp.json` or Claude Desktop config to give your AI coding agent native Abaqus superpowers (`run_autonomous_design_optimization_tool`, `audit_silent_failures_tool`, `autofix_silent_failures_tool`, `analyze_nonconvergence_and_patch_tool`, `diagnose_solver_logs_tool`, `start_run`, `check_contracts_tool`, `run_simulation_diff_tool`):

```json
{
  "mcpServers": {
    "abaqus-agent": {
      "command": "python",
      "args": ["/path/to/abaqus_agent/mcp_server.py"]
    }
  }
}
```

---

## Need a Stubborn Model Fixed or 1v1 Setup?

Using `abaqus_agent` under AGPL-3.0 is **100% free** (including internally at companies). If you are under a deadline and want the author to directly fix a non-converging model, wire Abaqus 2020–2025 + MCP cleanly on your machine, or build a custom batch/surrogate pipeline, transparent fixed-scope options are available — no enterprise licence required:

| Scope | Fixed Price (Global / CN) | What You Get |
|---|---|---|
| **1v1 Setup or Convergence Triage** | **`$149–$199` / `¥199`** | End-to-end Abaqus 2020–2025 (Py2.7) + Cursor/Claude MCP setup, **or** root-cause fix for one stubborn `.inp`/`.msg` non-convergence case (verified with real `.sta` + `ALLAE/ALLIE` energy check + line-by-line patch log) |
| **Experimental Curve Calibration** | **`$399–$699` / `¥799–¥1,699`** | Nonlinear cyclic/hysteretic/contact calibration against test data (peak load, pinching, unloading stiffness, quantitative error table, solved `.inp`, and written walkthrough) |
| **Custom Batch / Surrogate Pipeline** | **`$999+` / `¥1,999+`** | Automated multi-case `.inp` sweep, custom ODB KPI extractor, or browser/Python surrogate predictor ([see live 120-run Abaqus 2021 benchmark](https://stylefuse.top/abaqus-surrogate/?lang=en)) |
| **Closed-Source Commercial Licence** | **`$8,500+/yr` (`¥60,000+/yr`)** | Proprietary embedding or closed SaaS redistribution — open pricing in [LICENSING.md](LICENSING.md) |

- **Zero upfront guesswork**: Send your `.msg`/`.sta` (or anonymized error summary) on **Telegram [@Aboutxx1](https://t.me/Aboutxx1)**, via **[stylefuse.top/abaqus-pro](https://stylefuse.top/abaqus-pro/?lang=en)**, or by email to `zhaoshaofeng892@gmail.com` — you get an honest physical root-cause assessment and fixed turnaround quote within 4 hours (verified solver plots shared before settlement; Upwork Direct Contract supported).

---

## Legacy Pages & Verification Gates

- `/studio` — **Flagship Studio v2.0** (recommended entry: Interactive 3D Stress Field & Standalone 3D HTML, Autonomous Design Optimization, Auto-Healer, Silent-Failure Guard + Auto-Fix, Any-`.inp` 3D Mesh, MCP config).
- `/workbench` — YAML-first iterative spec diff workbench.
- `/copilot` — Recorded CAE plugin replay showcase (`▶ 播放真实录像`).
- `python scripts/run_all_real_checks.py` — 41 real-solver & browser verification gates.

## Why This Exists

Most AI simulation demos focus on generating a model or script. Real Abaqus teams usually have a harder problem:

- Did this run use the right input deck, solver settings, Abaqus version, and environment?
- Are the ODB KPIs within expected physical bounds?
- What changed between this run and the previous baseline?
- Why did the solver fail?
- Can this result be turned into a repeatable report for a team or customer?

Abaqus Agent is moving toward the simulation equivalent of `pytest` / CI / diff / diagnostics for Abaqus workflows.

## v0.2 Direction

The current codebase already has the original Abaqus automation pipeline. The v0.2 direction adds a Simulation DevOps kernel:

| Capability | Status | Purpose |
|---|---:|---|
| `custom_inp` first | Implemented | Bring existing customer `.inp` files instead of forcing NL/spec generation. |
| Experiment Capsule | Implemented | Store inputs, artifacts, hashes, environment, and provenance in `capsule.json`. |
| ODB Lens / KPI DSL | Implemented MVP | Reusable KPI extraction recipes and KPI Markdown reports for `.odb` outputs. |
| Physics Contracts | Implemented MVP | Check ranges, directions, relative error, and ordered KPIs. |
| Simulation Diff | Implemented MVP | Compare run/capsule inputs, KPIs, contracts, artifacts, and provenance with structured change summaries. |
| Solver Doctor | Implemented MVP | Diagnose `.sta/.msg/.log/.dat` failures from 30+ known patterns. |
| MCP QA Tools | Implemented MVP | Expose capsule, contract, diff, and doctor kernels to MCP clients. |
| Case Memory | Implemented MVP | Search and rank local run/capsule history by metadata, facet filters, KPIs, contract names/results, diagnosis IDs, artifact names, similarity signals, count-based sort controls, and minimum score. |
| Report Export | Implemented MVP | Produce Markdown, standalone/printable HTML, optional PDF, and zipped run report bundles from capsules, KPIs, contracts, evidence checklists, and visuals across CLI/API/MCP/UI. |
| Environment Preflight | Implemented MVP | Record OS, Python, Abaqus command, release-check, expected-release match, workdir writability, license markers, and runner config evidence across CLI/API/MCP/UI before real validation. |

See [docs/ROADMAP.md](docs/ROADMAP.md) for where this is going, and for the rule
that decides when something moves from "the code path exists" to "supported".

## The Model Layer — Generic Dispatch, And A Truth Layer Under It

The scenario list above is the Copilot's, not the engine's. Underneath it is a
spec dialect that describes `parts`, `assembly`, `interactions`, `steps` and
`conditions`, and it does not work from a closed list of supported features.
A spec names the Abaqus method it wants and the arguments to pass:

```yaml
parts:
  - name: Flange
    features:
      - op: sketch
        id: profile
        entities: [ ... ]
      - call: BaseSolidRevolve
        sketch: {sketch: profile}
        angle: 360.0
        flipRevolveDirection: "OFF"
    expect: {volume: 26389.378290154, cells: 1, faces: 4}
```

`getattr(part, "BaseSolidRevolve")(**kwargs)` does the rest. Abaqus exposes 292
callables on `Part` and 71 on `ConstrainedSketch`, and the lists grow every
release; enumerating them in a schema would mean the dialect could only ever
build the shapes somebody had already written a branch for.

That is only defensible with something underneath it, because what generic
dispatch gives up is a schema that knows what each call was *supposed* to
produce. So it is replaced by `expect:` blocks checked against the built model:

| Layer | What it checks |
|---|---|
| Geometry | volume, cells, faces, cylindrical faces, where a feature landed |
| Mesh | element count, shape quality criteria, and how many elements a criterion did not apply to |
| Assembly | instance count, where each instance ended up, that created parts reach the analysis |
| Contact | the measured gap between the two surfaces a pair was built from |

The failures these exist for are not hypothetical, and each one is a measured
refusal rather than a guess:

- `elemShape=HEX` on a body with no hexes in it is **accepted** by Abaqus. It
  meshes nothing, raises nothing, and the job completes.
- A cut whose holes miss the solid removes nothing, returns 0, and leaves the
  volume byte-identical.
- An assembly boolean creates a part nothing meshes; the `.inp` carries an empty
  `*Part` with a live `*Instance` and not one `*Element`.

**[docs/SILENT_FAILURES.md](docs/SILENT_FAILURES.md) is the full catalogue** —
seven measured ways an Abaqus job finishes and hands back a wrong answer, with
the numbers, including a tie constraint that left 85 nodes unconstrained while
the job converged and every equilibrium check still passed. Written to be
useful on your own model whether or not you ever run this tool.

Five worked cases ship in this dialect — `bearing_block`, `two_plate_tie`,
`two_plate_contact`, `block_friction_slide`, `plate_hole_v2` — and the gate
scripts that prove the layer are in `scripts/run_generic_*_check.py`, with
their summarised output committed under
[`evidence/gates/`](evidence/gates/). The dialect itself is
[`schema/spec_schema.json`](schema/spec_schema.json), whose descriptions carry
the measurement behind each rule; the shortest complete example is
[`cases/two_plate_tie/spec.yaml`](cases/two_plate_tie/spec.yaml).

## Installation

Install from source:

```bash
git clone https://github.com/Tomsabay/abaqus_agent.git
cd abaqus_agent
pip install -e ".[dev,mcp]"
```

Optional extras:

```bash
pip install -e ".[llm]"  # Anthropic / OpenAI planners
pip install -e ".[all]"  # dev + mcp + llm
```

## Quick Start

### Solve a case

```bash
pip install -e ".[dev]"

python agent/orchestrator.py cases/cantilever/spec.yaml \
  cases/cantilever/expected.json \
  cases/cantilever/runner.json
```

The Abaqus release is probed from the installed solver, never taken from the
spec. If Abaqus is not on `PATH`, point at it:

```bash
# Windows
set ABAQUS_AGENT_ABAQUS_CMD=C:\SIMULIA\Commands\abaqus.bat
# Linux
export ABAQUS_AGENT_ABAQUS_CMD=/opt/simulia/Commands/abaqus
```

### You need Abaqus

This drives Abaqus. Without it there is nothing to solve, and the run is
refused with that one sentence rather than approximated.

A CalculiX fallback shipped in August 2026 and was removed two weeks later. It
worked — it matched the frozen cantilever baseline to seven significant figures
— but keeping it honest meant maintaining a capability matrix listing, feature
by feature, what the second solver could be trusted with, and refusing
everything else before the solve started. That is a permanent tax paid for
reach we do not want: someone with no Abaqus is not a user of an Abaqus
workbench. There is no walkthrough mode either, for the same reason a demo that
narrates seven stages and finishes green is worse than a refusal.

The parts that outlived it are the parts that were never about CalculiX: a
number is never produced without a solver behind it, a KPI whose definition
differs from Abaqus is tagged and excluded from pass/fail rather than quietly
graded, and a refusal always names the spec field it is refusing.

### Run the test suite

```bash
pytest -q
```

The suite is hermetic: it hides Abaqus, so no test can reach a real solver.

Check whether the current machine is ready for real Abaqus validation:

```bash
abaqus-agent validate env --json
abaqus-agent validate env --expected-release 2026 --strict --out validation-preflight.md
abaqus-agent validate env --workdir runs --runner-json '{"cpus":4,"mp_mode":"threads","timeout_seconds":900}' --json
abaqus-agent validate record --environment "Windows 11" --abaqus "Abaqus 2021" --workflow "cantilever" --result PASS --evidence "status=COMPLETED"
```

Export an offline report from a run directory, `capsule.json`, or `result.json`:

```bash
abaqus-agent report export runs/my_run --template client_summary --out report.html
abaqus-agent report export runs/my_run --template client_summary --out report.pdf
abaqus-agent report export runs/my_run --template engineering_delivery --out delivery.html
abaqus-agent report export runs/my_run --out report.zip
```

PDF export is optional and renders the standalone HTML report through Playwright:

```bash
pip install "abaqus-agent[pdf]"
playwright install chromium
```

The web UI's Report panel can also load the same offline source path and render the report without starting a new analysis run.

Validate public benchmark specs without Abaqus:

```bash
python run_benchmark.py --dry-run
```

Run one full Abaqus case on a machine with Abaqus installed:

```bash
python agent/orchestrator.py cases/cantilever/spec.yaml \
  cases/cantilever/expected.json \
  cases/cantilever/runner.json
```

Use an existing `.inp` as a first-class input. The deck already carries its own
parts, steps, boundary conditions and loads, so the spec describes none of them —
and `parts`/`assembly`/`steps`/`conditions` are refused here rather than ignored,
because a spec that states a load the deck does not contain would describe a
model that never ran:

```yaml
meta:
  abaqus_release: "2021"
  model_name: "CustomerModel"
deck:
  file: model.inp        # relative to this spec file
material:
  name: Placeholder
  E: 210000
  nu: 0.3
outputs:
  kpis:
    - name: U_tip
      type: field_min
      component: U2
      location: whole_model
```

Create an experiment capsule from an `.inp`:

```bash
abaqus-agent capsule init --from-inp model.inp --out runs/model_capsule
```

```python
from capsule.store import init_from_inp

capsule = init_from_inp("model.inp", "runs/model_capsule")
print(capsule["run_id"])
```

Evaluate physics contracts:

```python
from contracts import evaluate_contracts

result = evaluate_contracts(
    [
        {"name": "deflects_down", "type": "direction", "kpi": "U_tip", "direction": "negative"},
        {"name": "stress_margin", "type": "range", "kpi": "MISES_MAX", "max": 250.0},
    ],
    {"U_tip": -0.002, "MISES_MAX": 210.0},
)
```

Diagnose solver logs:

```bash
abaqus-agent doctor Job-1.msg Job-1.sta
```

```python
from doctor import diagnose_logs

diagnosis = diagnose_logs(paths=["Job-1.msg", "Job-1.sta"])
```

Compare KPI results:

```bash
abaqus-agent diff runs/baseline runs/candidate --out diff.md
abaqus-agent diff runs/baseline runs/candidate --tolerances-json '{"MISES": 0.20}' --out diff.md
```

Search local case memory:

```bash
abaqus-agent memory search runs/ --query too_many_attempts --json
abaqus-agent memory search runs/ --similar-to runs/candidate --kpi U_tip --out memory.md
```

```python
from simdiff import diff_runs

diff = diff_runs("runs/baseline", "runs/candidate")
```

Normalize an ODB Lens KPI recipe and render a KPI report:

```yaml
kpis:
  - name: max_mises
    source: odb
    field: S
    invariant: MISES
    region: set:CRITICAL_ZONE
    reducer: max
```

```bash
abaqus-agent lens normalize kpis.yaml --out _kpi_spec.json
abaqus-agent lens report result.json --recipe kpis.yaml --out kpi_report.md
```

## Architecture

```text
Codex / Claude Code / ChatGPT / Web UI / CLI
        |
        v
Intent layer (optional LLM)
        |
        v
Simulation DevOps kernel
  - Experiment Capsule
  - Physics Contracts
  - ODB Lens
  - Solver Doctor
  - Simulation Diff
        |
        v
Abaqus adapter / local BYOL runner
  - noGUI
  - syntaxcheck
  - submit
  - monitor
  - ODB extraction
        |
        v
Artifacts: .inp, .cae, .odb, .sta, .msg, .log, reports
```

The older NL-to-spec planner remains available, but it is no longer the product center.

## Project Structure

```text
agent/              End-to-end orchestration and optional LLM planner
capsule/            Experiment capsule manifest, hashing, and store helpers
contracts/          Physics contract evaluation
doctor/             Solver log diagnostics and pattern library
odb_lens/           Declarative KPI recipes and Markdown KPI reports
simdiff/            KPI diff and Markdown rendering
runner/             Abaqus build, syntaxcheck, submit, monitor
post/               ODB KPI extraction
tools/              Errors, schema validation, static guard, Abaqus command resolver
mcp_server.py       MCP server for agent integration
mcp_bridge.py       HTTP/SSE bridge for browser clients
server.py           FastAPI server
cases/              Public benchmark specs
features/           Optional analysis modules: coupling, adaptivity, parametric,
                    extended geometry, auto-repair
```

## Benchmark Status

Public specs currently cover:

| Case | Type | Solver | Key KPIs |
|---|---|---|---|
| `cantilever` | 3D static beam | Standard | `U_tip`, `MISES_MAX` |
| `plate_hole` | 2D plane-stress plate | Standard | `MISES_HOLE_EDGE`, `U_X_MAX`, `SCF` |
| `modal` | Fixed beam modal | Standard / Lanczos | `freq_1`, `freq_2`, `freq_3` |
| `explicit_impact` | Dynamic compression | Explicit | `RF_Z_MAX`, `U_Z_MIN` |

And in the v2 dialect, where the model is built from dispatched Abaqus calls
rather than from a geometry type:

| Case | What it is | Interactions | Key KPIs |
|---|---|---|---|
| `two_plate_tie` | one part, two instances, tied | tie | `U_TIP`, `MISES_MAX` |
| `two_plate_contact` | the same pair, in contact instead | contact | `U_TIP`, `MISES_MAX` |
| `block_friction_slide` | two parts, two static steps: press, then push | contact + friction | `FRICTION_FORCE`, `NORMAL_FORCE` |
| `plate_hole_v2` | plate with a hole, built from sketch entities | — | `HOOP_MAX`, `HOOP_S22`, `FAR_FIELD` |
| `bearing_block` | three parts, three steps, bolt preload, tie and contact together | tie + contact | `WEIGHT_TOTAL`, `CLAMP_REACTION`, `FRICTION_FORCE`, `BUSHING_DROP`, `CAP_MISES_MAX` |

Notes:

- `python run_benchmark.py --dry-run` validates specs without Abaqus.
- `abaqus-agent validate env` and the Environment panel record OS, Python, Abaqus command resolution, `abaqus information=release`, expected-release match, workdir writability, license markers, and runner config evidence before real validation.
- `abaqus-agent validate record` appends a normalized evidence row to `docs/VALIDATION_MATRIX.md` after real Windows/Linux/Abaqus runs, creating the file on first use — your matrix records your environments, not ours.
- `abaqus-agent report export`, `/api/report/export`, MCP bridge, and the Report panel produce Markdown, standalone HTML, optional PDF, or zipped report bundles from offline run evidence.
- Full regression requires a local Abaqus installation and license.
- The evidence behind every "supported" claim is a check harness you can run yourself: `scripts/run_*_check.py`.
- Current local validation has been done on Abaqus 2021 / Windows.
- An external contributor reported Abaqus 2026 compatibility; the original report is no longer distributed with this repository, so it is not part of the current gate evidence.

## Safety And Deployment

All generated or processed workflows are intended to run locally in the user's own Abaqus-licensed environment.

The recommended commercial deployment model is BYOL:

- customer-local runner
- customer-owned Abaqus license
- local artifacts and ODBs
- optional consulting, report templates, private recipes, and team runner

Do not run third-party Abaqus workloads as a hosted SaaS without explicit legal review of the relevant Dassault Systemes license terms.

## Roadmap

- [x] 7-stage Abaqus pipeline: validate, build, syntaxcheck, submit, monitor, extract, compare
- [x] Windows `.bat` command resolver for Abaqus subprocess calls
- [x] MCP server and HTTP bridge
- [x] FastAPI/SSE web API
- [x] `custom_inp` no-CAE build path
- [x] v0.2 capsule / contract / diff / doctor kernel MVP
- [x] Capsule-backed run output from the orchestrator
- [x] Solver Doctor / contract check / KPI diff CLI
- [x] ODB Lens YAML KPI recipe normalization and KPI Markdown reports
- [x] Simulation Diff CLI/API/UI with real Windows Abaqus validation
- [x] Simulation Diff structured change summary across Markdown/API/UI
- [x] Simulation Diff per-KPI tolerance overrides across CLI/API/MCP/UI
- [x] Simulation Diff Markdown download endpoint and UI action
- [x] Simulation Diff structured artifact evidence rows with hash/size/reason across Markdown/API/UI
- [x] MCP tools for capsule init, contract check, Solver Doctor, and Simulation Diff
- [x] ODB Lens direct Abaqus extractor coverage for frame, region, component, invariant, and reducer fields
- [x] Markdown report templates
- [x] Engineering delivery report template for downstream HTML/PDF handoff
- [x] Evidence checklist in delivery reports for capsule/result/KPI/regression/contract/artifact/doctor handoff
- [x] Delivery Manifest section for engineering handoff bundle/readiness/artifact payload summary
- [x] Validation matrix for Abaqus versions and operating systems
- [x] Case Memory deterministic local capsule search
- [x] Case Memory CLI/API/MCP/UI workflow with real capsule-history validation
- [x] Case Memory artifact, sort order, and minimum score controls across CLI/API/MCP/UI
- [x] Case Memory contract filters and KPI/artifact count sort controls across CLI/API/MCP/UI
- [x] Case Memory free-text match mode controls (`any` / `all`) across CLI/API/MCP/UI
- [x] Case Memory result facets for status/geometry/solver/material/contract-result summaries
- [x] Case Memory facet filters for geometry, solver, and material across CLI/API/MCP/UI
- [x] Markdown report copy/download actions in the web UI
- [x] Standalone HTML report export endpoint and web UI download action
- [x] Browser preview/print mode for downstream PDF handoff
- [x] Optional PDF report export across CLI/API/MCP bridge/UI via Playwright
- [x] Report bundle zip endpoint and web UI download action
- [x] Environment preflight CLI/API/MCP/UI workflow for Linux/Windows/Abaqus version validation readiness
- [x] Expected Abaqus release matching in Environment Preflight across CLI/API/MCP/UI
- [x] Workdir, license marker, and runner config readiness checks in Environment Preflight
- [x] Validation matrix evidence recorder CLI for real-run evidence rows
- [x] Offline report export CLI/API/MCP/UI workflow for run directories, capsules, and result JSON files

## Acknowledgments

- **[@ganansuan647](https://github.com/ganansuan647) (GLY2024)** — first external contributor. Reported Abaqus 2026 compatibility on a licence this project does not have, and contributed Windows command-path fixes.

## License

**AGPL-3.0-or-later** — see [LICENSE](LICENSE).

Most people never need anything else: running it, modifying it, and using it
commercially inside your own organisation are all free under the AGPL. The
obligation it adds is narrow — if you offer a modified version to others over
a network, those users must be able to get your modified source.

If that does not fit (closed-source embedding, proprietary redistribution, or
a hosted service you cannot open), a **commercial licence** is available and
priced openly in [LICENSING.md](LICENSING.md) — no "contact us for a quote".

Two deliberate carve-outs, so integrating with the tool never drags AGPL in:

- `schema/`, `cases/` and `examples/` stay under **Apache-2.0**
  ([LICENSES/Apache-2.0.txt](LICENSES/Apache-2.0.txt)) — they are the
  integration surface, and anyone should be able to implement against them.
- Releases published between 2026-03-06 and 2026-06-16 were Apache-2.0. That
  grant is irrevocable and forks from that period may continue under it.

Full detail in [NOTICE](NOTICE). Contributions stay inbound-Apache-2.0 — no
CLA, no copyright assignment (see [CONTRIBUTING.md](CONTRIBUTING.md)).
