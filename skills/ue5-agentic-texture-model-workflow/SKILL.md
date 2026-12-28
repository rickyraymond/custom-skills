---
name: ue5-agentic-texture-model-workflow
description: Plan, texture and validate 3D models for Unreal Engine 5 using Seia, Blender, local PBR assets or Tripo. Use for reference matching, asset intake, budget checks and UE5 export.
---

# UE5 texture and model workflow

Read the [overview](README.md) and [setup guide](sensei/pipeline/setup.md). Use the host workspace containing `sensei/`, `environments/` and `library/` as the working directory. If there is no workspace yet, use a separate project copy. Keep project assets, cache files, credentials and billing records outside the installed skill.

1. Read the project instructions and [workflow](sensei/WORKFLOW.md). Identify the environment, reference, target scale and intended use in Unreal. Inspect existing work before changing it.
2. Review [asset intake](sensei/pipeline/generated-intake.md). Prefer existing licensed assets or local modeling where suitable. Start with a plan and cost estimate. Require explicit approval for uploads or paid generation and respect the project budget.
3. Validate the mesh and PBR maps, check scale and materials in Blender, then follow the [export guide](sensei/templates/environment/scripts/README.md) for a test import when requested. Record what was verified and any checks that still need Blender or Unreal.
