# Geometry Agent Harness — Final Plan
## RLM + Temporal + FastAPI + CadQuery + MeshLib + ForgeCAD

---

## 1. One-Line Summary

**User types a prompt → RLM plans with skills → CadQuery builds geometry → MeshLib inspects → Vision judge verifies → ForgeCAD receives the result → Human approves → Trace saved.**

Everything is orchestrated by Temporal. Everything is exposed via FastAPI. The RLM is the brain inside the Planning Worker.

---

## 2. The Five Layers (read top to bottom)

```
┌─────────────────────────────────────────┐
│  LAYER 1 — INTERFACE                    │
│  FastAPI  (what the engineer touches)   │
│  POST /designs  ·  WS stream  ·         │
│  approve/reject signals  ·  GET trace   │
└──────────────┬──────────────────────────┘
               │ starts / signals / queries
┌──────────────▼──────────────────────────┐
│  LAYER 2 — ORCHESTRATION               │
│  Temporal Workflow                      │
│  Owns: stage order · retries ·          │
│  approval waits · artifact references   │
│  Does NOT own: geometry logic           │
└──────────────┬──────────────────────────┘
               │ dispatches activities
┌──────────────▼──────────────────────────┐
│  LAYER 3 — REASONING                   │
│  RLM  (fast_rlm.run inside W·01)       │
│  Owns: skills · primitive planning ·    │
│  sub-agent spawning · code compilation  │
└──────────────┬──────────────────────────┘
               │ calls tools
┌──────────────▼──────────────────────────┐
│  LAYER 4 — GEOMETRY                    │
│  CadQuery (solids) · MeshLib (mesh) ·  │
│  Renderer (PNGs) · Gemini (vision)     │
│  Owns: all geometry truth              │
└──────────────┬──────────────────────────┘
               │ writes to
┌──────────────▼──────────────────────────┐
│  LAYER 5 — OUTPUT                      │
│  ForgeCAD (editable code)              │
│  Artifact Store (STEP·STL·renders)     │
│  Trace Store (JSON per run)            │
└─────────────────────────────────────────┘
```

---

## 3. What Each Component Owns (PRD §05)

| Component | Owns | Never does |
|---|---|---|
| **FastAPI** | API surface, WS stream, Temporal client calls | Business logic, geometry |
| **Temporal** | Stage order, retries, approval wait, artifact refs | Geometry logic, primitive detail |
| **RLM** | Skills, PrimitivePlan, sub-agent spawning, code compilation | CadQuery syntax as first step |
| **CadQuery** | Canonical solid generation | Mesh inspection |
| **MeshLib** | Mesh inspection + repair | Solid generation |
| **Renderer** | Multi-view PNGs | Geometry authority |
| **ForgeCAD** | Editable output surface | Geometry authority |
| **Trace Store** | Full run artifact per attempt | Workflow state |

---

## 4. Mermaid — Full Architecture

```mermaid
flowchart TD

    %% ── ENGINEER ──────────────────────────────────────
    ENG(["👤 Engineer\nprompt · rubric · approval"])

    %% ── LAYER 1: FASTAPI ──────────────────────────────
    subgraph L1 ["Layer 1 · FastAPI  harness/api/app.py"]
        FA1["POST /api/v1/designs\nStart workflow"]
        FA2["WS  /ws/v1/designs/:id/stream\nLive stage updates"]
        FA3["GET /api/v1/designs/:id/status"]
        FA4["GET /api/v1/designs/:id/evidence\nRenders · measurements · trace"]
        FA5["POST /api/v1/designs/:id/approve\nApprove · reject · iterate signal"]
        FA6["GET /api/v1/designs/:id/trace\nFetch trace artifact"]
    end

    %% ── LAYER 2: TEMPORAL ─────────────────────────────
    subgraph L2 ["Layer 2 · Temporal Workflow  harness/workflows/design_workflow.py"]
        direction TB
        WF["DesignWorkflow\nOwns: stage order · retries · signals · artifact refs\nDoes NOT embed geometry payloads — stores refs only"]

        subgraph STAGES ["Durable Stages"]
            direction LR
            S1(["PLANNING"])
            S2(["GENERATING"])
            S3(["INSPECTING"])
            S4(["VERIFYING"])
            S5(["AWAITING_APPROVAL"])
            S6(["EMITTING"])
            S7(["DONE"])
            SE(["FAILED"])

            S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7
            S2 -->|"repair · max 3"| S2
            S4 -->|"refine · max 5"| S2
            S5 -->|"reject signal"| SE
            S5 -->|"iterate signal"| S1
        end
    end

    %% ── LAYER 3: RLM ──────────────────────────────────
    subgraph L3 ["Layer 3 · RLM  harness/workers/planning_worker.py"]
        direction TB
        ROOT["Root RLM REPL\nfast_rlm.run(prompt, tools=[...])\nRuns inside planning_activity W·01"]

        subgraph PLAN ["Planning — Root RLM calls tools directly"]
            R1["read_skill('intent_extraction')\n→ intent dict"]
            R2["list_primitives() + lookup_primitive(name)\n→ param schema"]
            R3["read_skill('primitive_planning')\n→ PrimitivePlan JSON"]
            R4["read_skill('dimension_reasoning')\n→ all dimensions resolved"]
            R5["read_skill('verification_planning')\n→ checks list"]
            R1 --> R2 --> R3 --> R4 --> R5
        end

        R5 --> ROOT_COMPILE["Root RLM compiles\nCadQuery code from PrimitivePlan"]

        subgraph SUB ["Sub-Agents — spawned via await llm_query()"]
            direction LR
            SA1["🔁 Repair Sub-Agent\nllm_query(traceback, tools=[read_skill, lookup_primitive])\n→ fixed_code · inner loop max 3"]
            SA2["🔍 Verify Sub-Agent\nllm_query(evidence, tools=[verify_geometry])\n→ verdict · independent model"]
            SA3["🔁 Refine Sub-Agent\nllm_query(feedback, tools=[read_skill, lookup_primitive])\n→ improved_code · outer loop max 5"]
        end
    end

    %% ── LAYER 4: GEOMETRY ─────────────────────────────
    subgraph L4 ["Layer 4 · Geometry  harness/workers/  +  tools/"]
        direction LR

        subgraph GW ["Geometry Worker  W·02+03+04"]
            G1["execute_cadquery(code)\nCadQuery subprocess · OCCT measurements\n→ STEP · STL · bbox · volume · faces"]
            G2["inspect_mesh(stl_path)\nMeshLib · watertight · manifold · repair\n→ mesh report"]
            G3["render_views(stl_path)\nFront · Top · Isometric PNGs\n→ render paths"]
        end

        subgraph VW ["Verifier Worker  W·05"]
            G4["verify_geometry(prompt, plan, measurements, mesh, renders)\nGemini vision · renders + metrics vs intent\n→ passed · score · issues · feedback"]
        end
    end

    %% ── LAYER 5: OUTPUT ───────────────────────────────
    subgraph L5 ["Layer 5 · Output  harness/workers/handoff_worker.py"]
        O1["forgecad_emit\nCadQuery → editable .forge.js code\n+ STEP · STL · review notes"]
        O2["write_trace\nPrimitivePlan · code · measurements\nmesh · renders · verdict → trace.json"]
        O3(["📐 ForgeCAD\neditable code · preview · export"])
        O4(["🗄️ Artifact Store\noutputs/ STEP · STL · PNGs · traces"])
    end

    %% ── TOOLS BOX ─────────────────────────────────────
    subgraph TL ["🔧 Tools  tools/  (plain Python functions, self-contained)"]
        direction LR
        T1["read_skill · list_skills"]
        T2["lookup_primitive · list_primitives"]
        T3["execute_cadquery"]
        T4["inspect_mesh"]
        T5["render_views"]
        T6["verify_geometry"]
        T7["write_trace"]
    end

    %% ── LIBRARIES ─────────────────────────────────────
    subgraph LB ["📚 Libraries on disk"]
        direction LR
        LB1["skills/*.md\n8 reasoning prompts"]
        LB2["primitives/library.json\n18 primitives + schemas"]
        LB3["outputs/traces/\nTrace corpus flywheel"]
    end

    %% ── CONNECTIONS ───────────────────────────────────
    ENG -->|HTTP| FA1
    ENG <-->|WebSocket| FA2
    ENG -->|signal| FA5

    FA1 -->|"start workflow"| WF
    FA3 & FA4 & FA6 -->|"Temporal query"| WF
    FA5 -->|"Temporal signal"| WF

    WF -->|"W·01 planning_activity"| ROOT
    WF -->|"W·02 geometry_activity"| G1
    WF -->|"W·03 inspect_activity"| G2
    WF -->|"W·04 render_activity"| G3
    WF -->|"W·05 verifier_activity"| G4
    WF -->|"W·06 handoff_activity"| O1 & O2

    ROOT --> PLAN --> ROOT_COMPILE
    ROOT_COMPILE -->|"code"| G1
    G1 -->|"fails"| SA1
    SA1 -->|"fixed_code"| G1
    G3 -->|"renders ready"| SA2
    SA2 -->|"verdict"| G4
    G4 -->|"fails"| SA3
    SA3 -->|"improved_code"| G1

    ROOT -.->|calls| T1 & T2
    SA1 -.->|"passed explicitly"| T1 & T2
    SA2 -.->|"passed explicitly"| T6
    SA3 -.->|"passed explicitly"| T1 & T2
    G1 -.-> T3
    G2 -.-> T4
    G3 -.-> T5
    G4 -.-> T6
    O2 -.-> T7

    T1 -.-> LB1
    T2 -.-> LB2
    T7 -.-> LB3

    O1 --> O3
    O2 --> O4
    O4 --> FA4

    %% ── STYLES ────────────────────────────────────────
    style L1 fill:#0d1b2a,color:#fff,stroke:#2563eb
    style L2 fill:#0a1020,color:#fff,stroke:#7c4dff
    style STAGES fill:#06080e,color:#fff,stroke:#5b4dcc
    style L3 fill:#061828,color:#fff,stroke:#00a39c
    style PLAN fill:#040e18,color:#fff,stroke:#0f8a7c
    style SUB fill:#1a0808,color:#fff,stroke:#e74c3c
    style L4 fill:#061410,color:#fff,stroke:#3ecf8e
    style GW fill:#040e08,color:#fff,stroke:#27ae60
    style VW fill:#040e08,color:#fff,stroke:#2ecc71
    style L5 fill:#0e0614,color:#fff,stroke:#9b59b6
    style TL fill:#1a1400,color:#fff,stroke:#c9973a
    style LB fill:#081408,color:#fff,stroke:#3ecf8e
    style SA1 fill:#300000,color:#fff,stroke:#e74c3c
    style SA2 fill:#003000,color:#fff,stroke:#2ecc71
    style SA3 fill:#301000,color:#fff,stroke:#e67e22
```

---

## 5. Temporal State Machine

```mermaid
stateDiagram-v2
    [*] --> PLANNING

    PLANNING --> GENERATING : RLM produces valid PrimitivePlan
    PLANNING --> FAILED : intent unclear or schema invalid

    GENERATING --> GENERATING : Repair sub-agent fixes code  max 3
    GENERATING --> FAILED : max repairs exhausted
    GENERATING --> INSPECTING : CadQuery execution succeeded

    INSPECTING --> GENERATING : mesh repair needed  re-generate
    INSPECTING --> VERIFYING : mesh passes

    VERIFYING --> GENERATING : Refine sub-agent improves code  max 5
    VERIFYING --> FAILED : max refinements exhausted
    VERIFYING --> AWAITING_APPROVAL : geometry passed

    AWAITING_APPROVAL --> EMITTING : approve signal
    AWAITING_APPROVAL --> FAILED : reject signal
    AWAITING_APPROVAL --> PLANNING : iterate signal  new prompt

    EMITTING --> DONE : ForgeCAD + trace written
    EMITTING --> FAILED : handoff error

    DONE --> [*]
    FAILED --> [*]
```

---

## 6. Folder Structure

```
project_root/
│
├── tools/                        ← 7 plain Python functions
│   ├── __init__.py               exports all tools
│   ├── read_skill.py             read_skill(name)  list_skills()
│   ├── primitive_lookup.py       lookup_primitive(name)  list_primitives()
│   ├── execute_cadquery.py       execute_cadquery(code, run_id) → subprocess
│   ├── inspect_mesh.py           inspect_mesh(stl_path) → MeshLib
│   ├── render_views.py           render_views(stl_path, run_id) → 3 PNGs
│   ├── verify_geometry.py        verify_geometry(...) → Gemini vision
│   └── write_trace.py            write_trace(...) → JSON artifact
│
├── skills/                       ← reasoning prompts (markdown, NOT code)
│   ├── overview.md
│   ├── intent_extraction.md
│   ├── part_decomposition.md
│   ├── primitive_planning.md
│   ├── dimension_reasoning.md
│   ├── verification_planning.md
│   ├── repair_guidance.md
│   └── refinement_guidance.md
│
├── primitives/
│   └── library.json              ← 18 primitives with param schemas
│
├── harness/
│   │
│   ├── api/
│   │   └── app.py                ← FastAPI  all endpoints from PRD §10
│   │
│   ├── workflows/
│   │   ├── design_workflow.py    ← Temporal workflow  coarse stages only
│   │   ├── activities.py         ← W·01 through W·06 definitions
│   │   └── worker.py             ← Temporal worker runner
│   │
│   └── workers/
│       ├── planning_worker.py    ← W·01  runs fast_rlm.run()
│       ├── geometry_worker.py    ← W·02+03+04  CadQuery + MeshLib + render
│       ├── verifier_worker.py    ← W·05  vision judge
│       └── handoff_worker.py     ← W·06  ForgeCAD emit + trace
│
├── outputs/
│   ├── *.step  *.stl             STEP and STL exports
│   ├── *_front.png               renders
│   └── traces/{run_id}/
│       └── trace.json            primitive trace per run
│
├── .env                          GEMINI_API_KEY · TEMPORAL_HOST
├── config.py
├── requirements.txt
└── main.py                       entry point
```

---

## 7. How RLM and Temporal Connect (the key question)

They live in **different layers** and solve **different problems**.

```
Temporal sees:                     RLM sees:
──────────────                     ─────────────────────────────────
"W·01 started"                     The full user prompt + tools
"W·01 returned PrimitivePlan"      Skills library to reason with
"W·02 started"                     Primitive library schemas
"W·02 returned STL path"           Sub-agents it can spawn
"W·05 started"                     The failing traceback (if any)
"W·05 returned PASS"               The vision verdict (if any)
"Approval signal received"
```

**Rule from PRD §09:** Temporal stores stage boundaries + artifact **references**.
It does NOT embed PrimitivePlan JSON, renders, or trace payloads in its history.
Those go in `outputs/traces/`. Temporal just holds the path.

The RLM runs **entirely inside W·01 (planning_activity)**.
One Temporal activity = one complete RLM reasoning session.
When the RLM is done, it hands a `PrimitivePlan` back to Temporal as the activity result.
Temporal then dispatches W·02 (geometry) with that plan.

---

## 8. Temporal Activity → Worker Map

| Activity | Worker file | Does |
|---|---|---|
| `W·01 planning_activity` | `planning_worker.py` | Runs RLM → returns PrimitivePlan |
| `W·02 geometry_activity` | `geometry_worker.py` | Runs CadQuery → returns STEP/STL + measurements |
| `W·03 inspect_activity` | `geometry_worker.py` | Runs MeshLib → returns mesh report |
| `W·04 render_activity` | `geometry_worker.py` | Runs renderer → returns render paths |
| `W·05 verifier_activity` | `verifier_worker.py` | Runs vision judge → returns verdict |
| `W·06 handoff_activity` | `handoff_worker.py` | Runs ForgeCAD emit + write_trace |

---

## 9. FastAPI Endpoints (PRD §10 — all required)

```
POST   /api/v1/designs                    Start workflow from prompt + rubric
GET    /api/v1/designs/:id/status         Phase · score · failure reason
GET    /api/v1/designs/:id/evidence       Measurements · renders · trace links
GET    /api/v1/designs/:id/code           Current ForgeCAD source
GET    /api/v1/designs/:id/trace          Fetch primitive trace artifact
POST   /api/v1/designs/:id/approve        Approve · reject · iterate signal
POST   /api/v1/designs/:id/iterate        Send revision instructions
POST   /api/v1/designs/:id/params         Parameter changes into running workflow
POST   /api/v1/designs/:id/export         STEP · STL · ForgeCAD · preview pack
WS     /ws/v1/designs/:id/stream          Live stage · previews · gates
```

---

## 10. The Three Sub-Agents

| Sub-Agent | Triggered when | Gets tools | Returns | Max |
|---|---|---|---|---|
| **Repair** | `execute_cadquery` fails | `read_skill, lookup_primitive` | `fixed_code` string | 3 |
| **Verify** | After render_views | `verify_geometry` | `{passed, score, issues}` | 1 per iteration |
| **Refine** | Verify returns `passed=False` | `read_skill, lookup_primitive` | `improved_code` string | 5 |

**Critical rule from the fast-rlm image:**
Sub-agents do NOT inherit tools automatically.
Root RLM must pass each tool explicitly: `await llm_query("task", tools=[fn])`

---

## 11. Build Order (Week by Week)

### Week 1 — Foundation
- Create folder structure
- Build 7 tools in `tools/`
- Build `primitives/library.json`
- Build 8 skills in `skills/`
- Test locally: `execute_cadquery(cone_code)` → STEP file

### Week 2 — RLM Loop (no Temporal yet)
- Install fast-rlm
- Write `harness/workers/planning_worker.py`
- Test: `fast_rlm.run("A cone 30mm base 45mm height", tools=[...])` → PrimitivePlan → STEP
- Confirm inner loop (repair sub-agent) triggers and fixes

### Week 3 — Temporal
- Write `harness/workflows/design_workflow.py` (state machine)
- Write `harness/workflows/activities.py` (6 activities)
- Write `harness/workers/*.py` (4 workers)
- Run `temporal server start-dev` + worker
- Test: prompt → Temporal → planning → geometry → trace written

### Week 4 — FastAPI + Approval Gate
- Write `harness/api/app.py` (all 10 endpoints)
- Wire WebSocket stream to Temporal query
- Implement approval_gate (Temporal Signal wait in `AWAITING_APPROVAL`)
- Test full loop: `POST /designs` → WS stream → approve → STEP download

### Week 5–8 — Verification + ForgeCAD + Eval
- Build verifier_worker with Gemini vision
- Build handoff_worker with ForgeCAD adapter
- Add outer loop (refine sub-agent, max 5)
- Persist traces → build eval harness from corpus

---

## 12. Quick Start

```bash
# Install
pip install -r requirements.txt

# Configure
echo "GEMINI_API_KEY=your-key" >> .env
echo "TEMPORAL_HOST=localhost:7233" >> .env

# Terminal 1 — Temporal dev server
temporal server start-dev

# Terminal 2 — Temporal worker
python -m harness.workflows.worker

# Terminal 3 — FastAPI
uvicorn harness.api.app:app --port 8000 --reload

# Test
curl -X POST http://localhost:8000/api/v1/designs \
  -d '{"prompt": "A cone with base 30mm and height 45mm."}'
```

---

## 13. Performance Gates (PRD §11)

| Metric | Target |
|---|---|
| Valid single-part first pass | > 80% |
| Average repair iterations | < 2 |
| Outputs with trace artifact | 100% |
| Silent geometry failures | 0 |
| MVP single-part time | < 5 min |
| Human gate for risky exports | 100% |
| Temporal events before Continue-As-New | < 40k |
