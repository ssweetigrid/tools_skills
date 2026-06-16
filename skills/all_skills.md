# CAD RLM — Reasoning Skills Reference

This guide summarizes the 9 reasoning skills guides used across the planning, generation, and verification phases.

---

## The 9 Reasoning Skills

### 1. Overview
- **File**: [overview.md](file:///Users/ssweeti/Desktop/capstone_v_final/skills/overview.md)
- **Role**: High-level workflow guide explaining how the multi-phase pipeline operates and how the skills interconnect.

### 2. Intent Extraction
- **File**: [intent_extraction.md](file:///Users/ssweeti/Desktop/capstone_v_final/skills/intent_extraction.md)
- **Role**: Instructions on parsing user descriptions, extracting explicit/implicit sizes, variable parameters, and mechanical tolerances.

### 3. Part Decomposition
- **File**: [part_decomposition.md](file:///Users/ssweeti/Desktop/capstone_v_final/skills/part_decomposition.md)
- **Role**: Guidance on breaking a complex shape into a tree of primitive additions (unions) and subtractions (cuts/holes) before coding.

### 4. Primitive Planning
- **File**: [primitive_planning.md](file:///Users/ssweeti/Desktop/capstone_v_final/skills/primitive_planning.md)
- **Role**: Formatting instructions for building the structured `PrimitivePlan` JSON using names and schemas from the primitives library.

### 5. Dimension Reasoning
- **File**: [dimension_reasoning.md](file:///Users/ssweeti/Desktop/capstone_v_final/skills/dimension_reasoning.md)
- **Role**: Math and alignment guide explaining centering rules in CadQuery, calculating stacking offsets, and choosing clearance fit tolerances.

### 6. Verification Planning
- **File**: [verification_planning.md](file:///Users/ssweeti/Desktop/capstone_v_final/skills/verification_planning.md)
- **Role**: Criteria for formulating expected volume, bounding box coordinates, and topological face count limits before compiling.

### 7. Repair Guidance
- **File**: [repair_guidance.md](file:///Users/ssweeti/Desktop/capstone_v_final/skills/repair_guidance.md)
- **Role**: Troubleshooting rules used by the **Repair Sub-Agent** to read python/CadQuery tracebacks and compile corrected script iterations (max 3 retries).

### 8. Refinement Guidance
- **File**: [refinement_guidance.md](file:///Users/ssweeti/Desktop/capstone_v_final/skills/refinement_guidance.md)
- **Role**: Troubleshooting instructions used by the **Refinement Sub-Agent** to inspect vision verifier feedback (e.g., misalignments, wrong sizes) and refine parameter fields (max 5 retries).

### 9. CadQuery Cookbook *(NEW)*
- **File**: [cadquery_cookbook.md](file:///Users/ssweeti/Desktop/capstone_v_final/skills/cadquery_cookbook.md)
- **Role**: Practical code cheat-sheet for the Root RLM during code compilation. Contains correct API patterns for all 18 primitive constructions, translate/rotate, union/cut CSG, edge finishing, stacking with center offsets, and circular hole patterns. **Must be read before generating any CadQuery script.**
