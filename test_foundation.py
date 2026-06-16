#!/usr/bin/env python3
"""
test_foundation.py

Local verification script for Week 1 foundation.
Compiles a cone using CadQuery, inspects the mesh, renders three views, and writes the run trace.
"""

import os
import json
import sys

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from tools import (
    execute_cadquery,
    inspect_mesh,
    render_views,
    verify_geometry,
    write_trace,
    read_skill,
    list_skills,
    lookup_primitive,
    list_primitives
)


def run_test():
    print("=== Week 1 Foundation local verification test ===")
    run_id = "local_test_cone"
    
    # 1. Test skills & primitives listing
    print("\n--- Testing read_skill & list_skills ---")
    skills = list_skills()
    print(f"Available skills: {skills}")
    if not skills:
        print("FAIL: No skills found!")
        sys.exit(1)
        
    sample_skill = read_skill("intent_extraction")
    print(f"Successfully read 'intent_extraction' skill ({len(sample_skill)} characters).")
    
    print("\n--- Testing lookup_primitive & list_primitives ---")
    primitives = list_primitives()
    print(f"Available primitives: {primitives}")
    if "cone" not in primitives:
        print("FAIL: 'cone' not in primitives list!")
        sys.exit(1)
        
    cone_schema = lookup_primitive("cone")
    print(f"Cone template: {cone_schema['template']}")
    
    # 2. Test execute_cadquery
    print("\n--- Testing execute_cadquery ---")
    cone_code = """import cadquery as cq
# A cone with base 30mm diameter (radius 15.0) and height 45mm
result = cq.Workplane("XY").add(cq.Solid.makeCone(15.0, 0.0, 45.0))
"""
    print("Running CadQuery compilation in subprocess...")
    exec_result = execute_cadquery(cone_code, run_id)
    
    if not exec_result.get("success"):
        print(f"FAIL: execute_cadquery failed with error: {exec_result.get('error')}")
        sys.exit(1)
        
    print("SUCCESS: execute_cadquery completed successfully!")
    print(f"Volume: {exec_result.get('volume')} mm³")
    print(f"Bounding Box: {exec_result.get('bbox')}")
    print(f"Faces Count: {exec_result.get('faces_count')}")
    print(f"STEP Path: {exec_result.get('step_path')}")
    print(f"STL Path: {exec_result.get('stl_path')}")
    
    # 3. Test inspect_mesh
    print("\n--- Testing inspect_mesh ---")
    stl_path = exec_result["stl_path"]
    mesh_report = inspect_mesh(stl_path)
    
    if not mesh_report.get("success"):
        print(f"FAIL: inspect_mesh failed with error: {mesh_report.get('error')}")
        sys.exit(1)
        
    print("SUCCESS: inspect_mesh completed successfully!")
    print(f"Is Watertight: {mesh_report.get('is_watertight')}")
    print(f"Open Boundary Edges: {mesh_report.get('open_edges')}")
    print(f"Is Manifold Solid: {mesh_report.get('is_manifold')}")
    print(f"Passes Mesh Quality: {mesh_report.get('passes')}")
    
    # 4. Test render_views
    print("\n--- Testing render_views ---")
    render_report = render_views(stl_path, run_id)
    
    if not render_report.get("success"):
        print(f"FAIL: render_views failed with error: {render_report.get('error')}")
        sys.exit(1)
        
    print("SUCCESS: render_views completed successfully!")
    print(f"Generated Renders: {render_report.get('renders')}")
    
    # Verify render file paths actually exist
    for view_name, path in render_report["renders"].items():
        if os.path.exists(path):
            print(f"  - Render '{view_name}' exists at: {path}")
        else:
            print(f"FAIL: Render '{view_name}' not found at: {path}")
            sys.exit(1)
            
    # 5. Test verify_geometry (mock mode or actual API call)
    print("\n--- Testing verify_geometry (mock/real mode) ---")
    prompt = "A cone with base diameter 30mm and height 45mm"
    plan = {
        "id": "cone_body",
        "primitive": "cone",
        "parameters": {"base_diameter": 30.0, "top_diameter": 0.0, "height": 45.0}
    }
    verdict = verify_geometry(prompt, plan, exec_result, mesh_report, render_report["renders"])
    print(f"Verdict: {json.dumps(verdict, indent=2)}")
    
    # 6. Test write_trace
    print("\n--- Testing write_trace ---")
    trace_report = write_trace(
        run_id=run_id,
        prompt=prompt,
        plan=plan,
        code=cone_code,
        execution_result=exec_result,
        mesh_report=mesh_report,
        renders=render_report["renders"],
        verdict=verdict
    )
    
    if not trace_report.get("success"):
        print(f"FAIL: write_trace failed with error: {trace_report.get('error')}")
        sys.exit(1)
        
    trace_path = trace_report["trace_path"]
    print(f"SUCCESS: write_trace completed! Trace path: {trace_path}")
    if os.path.exists(trace_path):
        print(f"Verified trace file exists at {trace_path}.")
    else:
        print(f"FAIL: trace file does not exist at {trace_path}!")
        sys.exit(1)
        
    print("\n===============================================")
    print("ALL TESTS COMPLETED SUCCESSFULLY! Week 1 is green.")
    print("===============================================")


if __name__ == "__main__":
    run_test()
