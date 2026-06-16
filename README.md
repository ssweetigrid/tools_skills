# 🛠️ CAD RLM — Text-to-CAD Synthesis Engine

A recursive language model system that generates solid 3D CAD models from a plain English description. Type a prompt like *"a cone with 30mm base and 60mm height"* and get a validated `.step` file, orthographic renders, and an execution trace.

---

## ⚡ Quick Start

### 1. Set Up Environment

CadQuery depends on compiled C++ geometry libraries (OpenCASCADE) that **cannot be installed via pip alone**. Use Conda:

```bash
# Step 1 — Create a fresh conda environment
conda create -n cad-rlm python=3.10 -y
conda activate cad-rlm

# Step 2 — Install CadQuery via the cadquery conda channel
conda install -c cadquery -c conda-forge cadquery=2.7.0 -y

# Step 3 — Install the remaining dependencies
pip install -r requirements.txt
```

> **Already using Anaconda base?** If cadquery is already installed in your base environment (run `python3 -c "import cadquery"` to check), you can skip straight to Step 3 and run everything without creating a new env.

---

### 2. Add Your Gemini API Key

Open `.env` in the project root and paste your key:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

Get a free key at → [https://aistudio.google.com/](https://aistudio.google.com/)

> If no key is set, the system runs in **mock mode** — CAD compilation, mesh inspection, and rendering still work, only Gemini-powered code generation is skipped.

---

### 3. Generate a CAD Model

```bash
# Pass your design as a command-line argument
python3 generate.py "A hollow cylinder with outer radius 20mm, inner radius 15mm, height 50mm"

# Or run interactively (prompts you to type a query)
python3 generate.py
```

---

## 📁 What Gets Generated

Every run creates these files in `outputs/`:

| File | Description |
|------|-------------|
| `outputs/<name>.step` | CAD solid (opens in Fusion 360, FreeCAD, SolidWorks) |
| `outputs/<name>.stl` | Mesh file (for 3D printing or mesh analysis) |
| `outputs/<name>_front.png` | Front view render |
| `outputs/<name>_top.png` | Top view render |
| `outputs/<name>_iso.png` | Isometric view render |
| `outputs/traces/<name>/trace.json` | Full execution log with Gemini verdict |

---

## 🧪 Run the Test Suite

To verify all 8 tools and the primitives library are working correctly:

```bash
python3 test_foundation.py
```

Expected final line:
```
ALL TESTS COMPLETED SUCCESSFULLY! Week 1 is green.
```

---

## 📂 Project Structure

```
capstone_v_final/
├── generate.py          ← Main entry point (run this)
├── test_foundation.py   ← Tool validation test suite
├── requirements.txt     ← pip dependencies (cadquery via conda separately)
├── .env                 ← Your Gemini API key goes here
├── tools/               ← 8 self-contained execution tools
│   ├── execute_cadquery.py    compile CadQuery code in subprocess
│   ├── inspect_mesh.py        check watertightness & mesh quality
│   ├── render_views.py        headless 3D renders (front/top/iso)
│   ├── verify_geometry.py     Gemini vision verification judge
│   ├── write_trace.py         save full execution trace to JSON
│   ├── load_trace.py          read a saved trace by run_id
│   ├── read_skill.py          load reasoning skills from skills/
│   └── primitive_lookup.py    look up shape templates from library
├── skills/              ← Reasoning guides for RLM sub-agents
└── primitives/
    └── library.json     ← 18 supported solid primitives with templates
```
