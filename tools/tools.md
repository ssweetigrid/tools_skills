# CAD RLM — Tools Documentation

This directory contains the self-contained execution tools passed to the Root RLM and its sub-agents. 

> [!IMPORTANT]
> **Self-Containment Rule**: To ensure tools can execute inside dynamic, isolated Python REPL environments spawned by sub-agents, **all imports must be placed inside the function bodies**. Tools must not rely on module-level imports.

---

## 1. Skill Reader Tool
- **File**: [read_skill.py](file:///Users/ssweeti/Desktop/capstone_v_final/tools/read_skill.py)
- **Functions**:
  - `read_skill(name: str) -> str`: Loads a markdown file from `skills/`.
  - `list_skills() -> list[str]`: Returns a list of all available skill names.

---

## 2. Primitive Lookup Tool
- **File**: [primitive_lookup.py](file:///Users/ssweeti/Desktop/capstone_v_final/tools/primitive_lookup.py)
- **Functions**:
  - `lookup_primitive(name: str) -> dict`: Returns the parameters, verification steps, and template string for a specific primitive.
  - `list_primitives() -> list[str]`: Returns the names of all 18 supported solid primitives.

---

## 3. CadQuery Execution Tool
- **File**: [execute_cadquery.py](file:///Users/ssweeti/Desktop/capstone_v_final/tools/execute_cadquery.py)
- **Function**:
  - `execute_cadquery(code: str, run_id: str) -> dict`
- **Behavior**: Executes code inside a subprocess to isolate errors, measures geometry (volume, bounding box coordinates, faces), and exports `.step` and `.stl` files to the `outputs/` folder.

---

## 4. Mesh Inspector Tool
- **File**: [inspect_mesh.py](file:///Users/ssweeti/Desktop/capstone_v_final/tools/inspect_mesh.py)
- **Function**:
  - `inspect_mesh(stl_path: str) -> dict`
- **Behavior**: Uses `trimesh` to inspect watertightness, open boundary edges, manifoldness, and solid volume.

---

## 5. View Renderer Tool
- **File**: [render_views.py](file:///Users/ssweeti/Desktop/capstone_v_final/tools/render_views.py)
- **Function**:
  - `render_views(stl_path: str, run_id: str) -> dict`
- **Behavior**: Headless rendering tool using `matplotlib`'s `Poly3DCollection` to save 3 PNG views (front, top, isometric) in a dark studio theme.

---

## 6. Geometry Vision Verifier Tool
- **File**: [verify_geometry.py](file:///Users/ssweeti/Desktop/capstone_v_final/tools/verify_geometry.py)
- **Function**:
  - `verify_geometry(prompt: str, plan: dict, measurements: dict, mesh: dict, renders: dict) -> dict`
- **Behavior**: Multimodal vision judge using the Gemini API. Inspects PNG renders and physical dimensions to return a structured verdict (`passed`, `score`, `issues`, `feedback`).

---

## 7. Trace Writer Tool
- **File**: [write_trace.py](file:///Users/ssweeti/Desktop/capstone_v_final/tools/write_trace.py)
- **Function**:
  - `write_trace(run_id, prompt, plan, code, execution_result, mesh_report, renders, verdict) -> dict`
- **Behavior**: Writes the complete execution context and results to `outputs/traces/{run_id}/trace.json`. Includes a UTC `timestamp` field in every trace for chronological tracking.

---

## 8. Trace Loader Tool *(NEW)*
- **File**: [load_trace.py](file:///Users/ssweeti/Desktop/capstone_v_final/tools/load_trace.py)
- **Functions**:
  - `load_trace(run_id: str) -> dict`: Reads a saved trace from `outputs/traces/{run_id}/trace.json`.
  - `list_traces() -> list[str]`: Returns all `run_id` strings with saved traces.
- **Used by**: FastAPI `GET /designs/:id/trace` endpoint and the Root RLM when inspecting past runs.

