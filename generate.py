#!/usr/bin/env python3
"""
generate.py

Interactive / CLI prompt-to-CAD synthesis engine for CAD RLM.
Accepts a natural language design prompt, invokes Gemini to generate 
the CadQuery 2.7.0 code, executes it, verifies the mesh quality, 
renders 3D orthographic and isometric views, and runs multimodal 
vision verification.
"""

import os
import sys
import json
import urllib.request
import urllib.error

# Attempt to load dotenv for environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # Manual fallback parser if python-dotenv is not installed yet
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ[k.strip()] = v.strip().strip('"').strip("'")

# Add project root to sys.path to resolve tool imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from tools import (
    execute_cadquery,
    inspect_mesh,
    render_views,
    verify_geometry,
    write_trace
)


def load_primitive_library():
    """Loads the primitives library.json for LLM system prompt context."""
    lib_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "primitives", "library.json")
    if os.path.exists(lib_path):
        try:
            with open(lib_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def query_gemini_for_code(prompt: str, api_key: str) -> dict:
    """Queries Gemini to translate the natural language prompt into a PrimitivePlan and CadQuery code."""
    primitives_lib = load_primitive_library()
    
    system_prompt = f"""
You are the code generation agent for CAD RLM. 
Your task is to translate a natural language request into a specific CAD primitive plan and its corresponding CadQuery 2.7.0 Python code.

Supported Primitives in our Library:
{json.dumps(primitives_lib, indent=2)}

CRITICAL CADQUERY SYNTAX RULES:
1. DO NOT use `.cone()` or `.torus()` on cq.Workplane. Instead:
   - Cone: cq.Workplane("XY").add(cq.Solid.makeCone(radius1, radius2, height))
   - Torus: cq.Workplane("XY").add(cq.Solid.makeTorus(ring_radius, tube_radius))
2. Your CadQuery code must compile and assign the final solid shape to a variable named `result`.
3. Provide precise dimensions extracted from the user query. Default to standard values if missing.

Return ONLY a JSON object conforming exactly to this schema:
{{
  "primitive": "string (name of the matched primitive from library)",
  "parameters": {{
     "param_name": float_value
  }},
  "code": "string (executable CadQuery code starting with 'import cadquery as cq' and ending with assigning to the 'result' variable)"
}}
"""

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    
    payload = {
        "contents": [{
            "parts": [
                {"text": system_prompt},
                {"text": f"USER PROMPT: {prompt}"}
            ]
        }],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "OBJECT",
                "properties": {
                    "primitive": {"type": "STRING"},
                    "parameters": {
                        "type": "OBJECT"
                    },
                    "code": {"type": "STRING"}
                },
                "required": ["primitive", "parameters", "code"]
            }
        }
    }
    
    import ssl
    
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    
    try:
        context = ssl._create_unverified_context()
        with urllib.request.urlopen(req, timeout=45, context=context) as response:
            resp_data = json.loads(response.read().decode("utf-8"))
            text_response = resp_data["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(text_response)
    except urllib.error.HTTPError as e:
        error_content = e.read().decode("utf-8")
        raise RuntimeError(f"Gemini API request failed: HTTP {e.code} - {error_content}")
    except Exception as e:
        raise RuntimeError(f"Gemini API request failed: {str(e)}")


def sanitize_run_id(prompt: str) -> str:
    """Creates a clean filename/run identifier from the user prompt."""
    import re
    clean = re.sub(r'[^a-zA-Z0-9_\s-]', '', prompt).strip().lower()
    clean = re.sub(r'[\s-]+', '_', clean)
    return clean[:30] if clean else "custom_design"


def main():
    print("==========================================================")
    print("🚀 CAD RLM Prompt-to-CAD Local Synthesis Engine")
    print("==========================================================")

    # 1. Fetch Gemini API Key
    api_key = os.environ.get("GEMINI_API_KEY")
    is_mock = not api_key or api_key == "your_gemini_api_key_here" or "YOUR" in api_key.upper()
    if is_mock:
        print("\n⚠️ Warning: GEMINI_API_KEY is not configured or is placeholder.")
        print("Running in Local Fallback Mode. A default design will be generated.")
        print("To enable full text-to-CAD synthesis, please paste your Gemini API key in the `.env` file.")
        print("==========================================================")

    # 2. Get User Prompt
    if len(sys.argv) > 1:
        prompt = " ".join(sys.argv[1:])
    else:
        print("\nType your 3D CAD design request:")
        print("Examples:")
        print("  - A cube of size 25mm")
        print("  - A cone with base diameter 30 and height 60")
        print("  - A hollow cylinder with outer radius 15, inner radius 12, height 40")
        print("-" * 58)
        try:
            prompt = input("Query: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nAborted.")
            sys.exit(0)

    if not prompt:
        print("❌ Error: Prompt cannot be empty!")
        sys.exit(1)

    run_id = sanitize_run_id(prompt)
    print(f"\n✨ Processing: '{prompt}'")
    print(f"📁 Run ID: '{run_id}'")

    # 3. Call Gemini to generate CAD plan & code
    generation_plan = None
    if not is_mock:
        print("\n🤖 Querying Gemini for CAD plan and code generation...")
        try:
            generation_plan = query_gemini_for_code(prompt, api_key)
        except Exception as e:
            print(f"\n⚠️ Gemini API request failed: {e}")
            print("Running in Local Fallback Mode instead...")
            is_mock = True

    if is_mock:
        print("\n🤖 Running local fallback generator (creating a default shape based on your request)...")
        if "box" in prompt.lower() or "cube" in prompt.lower():
            generation_plan = {
                "primitive": "box",
                "parameters": {"length": 20.0, "width": 20.0, "height": 20.0},
                "code": "import cadquery as cq\nresult = cq.Workplane(\"XY\").box(20.0, 20.0, 20.0)"
            }
        elif "cylinder" in prompt.lower() or "tube" in prompt.lower():
            generation_plan = {
                "primitive": "cylinder",
                "parameters": {"radius": 10.0, "height": 30.0},
                "code": "import cadquery as cq\nresult = cq.Workplane(\"XY\").cylinder(30.0, 10.0)"
            }
        else:
            generation_plan = {
                "primitive": "cone",
                "parameters": {"base_diameter": 30.0, "top_diameter": 0.0, "height": 45.0},
                "code": "import cadquery as cq\nresult = cq.Workplane(\"XY\").add(cq.Solid.makeCone(15.0, 0.0, 45.0))"
            }

    primitive = generation_plan.get("primitive")
    params = generation_plan.get("parameters")
    code = generation_plan.get("code")

    print(f"✅ Matched Primitive: '{primitive}'")
    print(f"📐 Parameters: {json.dumps(params, indent=2)}")
    print("\n💻 Generated CadQuery Code:")
    print("-" * 58)
    print(code)
    print("-" * 58)

    # 4. Compile CadQuery
    print("\n⚙️ Compiling CadQuery in isolated subprocess...")
    exec_res = execute_cadquery(code, run_id)
    if not exec_res.get("success"):
        print(f"❌ Compiler Error: {exec_res.get('error')}")
        sys.exit(1)

    print(f"✅ Compilation Successful!")
    print(f"   - Volume: {exec_res.get('volume'):.2f} mm³")
    print(f"   - Faces Count: {exec_res.get('faces_count')}")
    print(f"   - Bounding Box: {exec_res.get('bbox')}")
    print(f"   - STEP CAD Path: {exec_res.get('step_path')}")
    print(f"   - STL Mesh Path: {exec_res.get('stl_path')}")

    # 5. Inspect Mesh Quality
    print("\n🔎 Inspecting mesh quality via trimesh...")
    mesh_res = inspect_mesh(exec_res["stl_path"])
    if not mesh_res.get("success"):
        print(f"❌ Mesh Inspection Error: {mesh_res.get('error')}")
        sys.exit(1)
    
    print(f"✅ Mesh Quality:")
    print(f"   - Watertight: {mesh_res.get('is_watertight')}")
    print(f"   - Open Boundary Edges: {mesh_res.get('open_edges')}")
    print(f"   - Is Manifold Solid: {mesh_res.get('is_manifold')}")
    print(f"   - Passes Quality: {mesh_res.get('passes')}")

    # 6. Render 3 Views
    print("\n🖼️ Rendering front, top, and isometric studio views...")
    render_res = render_views(exec_res["stl_path"], run_id)
    if not render_res.get("success"):
        print(f"❌ Rendering Error: {render_res.get('error')}")
        sys.exit(1)
    
    print("✅ Views rendered successfully:")
    for view, path in render_res["renders"].items():
        print(f"   - {view.capitalize()} View: {path}")

    # 7. Run Multimodal Gemini Vision Verification
    print("\n👁️ Invoking Gemini Vision Judge to verify final geometry...")
    plan_dict = {
        "id": run_id,
        "primitive": primitive,
        "parameters": params
    }
    verdict = verify_geometry(prompt, plan_dict, exec_res, mesh_res, render_res["renders"])
    
    print("\n⚖️ Verification Verdict:")
    print("-" * 58)
    print(f"Passed: {verdict.get('passed')}")
    print(f"Score: {verdict.get('score')}/100")
    if verdict.get("issues"):
        print("Issues Found:")
        for issue in verdict.get("issues"):
            print(f"  - {issue}")
    print(f"Feedback: {verdict.get('feedback')}")
    print("-" * 58)

    # 8. Write trace log
    print("\n📝 Saving execution telemetry trace...")
    trace_res = write_trace(
        run_id=run_id,
        prompt=prompt,
        plan=plan_dict,
        code=code,
        execution_result=exec_res,
        mesh_report=mesh_res,
        renders=render_res["renders"],
        verdict=verdict
    )
    if trace_res.get("success"):
        print(f"✅ Trace saved to: {trace_res.get('trace_path')}")
    else:
        print(f"⚠️ Warning: Failed to save trace: {trace_res.get('error')}")

    print("\n🎉 Process complete! Enjoy your CAD design files.")
    print("==========================================================")


if __name__ == "__main__":
    main()
