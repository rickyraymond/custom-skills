---
name: environment-workflow
description: Plan, build, resume or review 3D environments from references or existing scenes. Use for Blender blockouts, modular scenery, asset selection, set dressing, lighting, camera matching and staging in Unreal Engine or another target engine.
---

# Environment Workflow

## Find the active scene

Start at the project root. Read applicable project instructions, the environment brief and any existing asset manifest or work log. Use the scene the user named, then the project's active scene setting. If multiple scenes remain plausible, resolve the target before editing. A single scene file and a reference are enough to start.

Use the project's own status command and review settings when documented. Otherwise inspect the scene, available exports and latest captures directly. Compare saved progress with the actual files and check for newer hand edits or an unsaved session. Preserve those edits, existing approvals and unrelated work. Never initialize over an existing environment.

For a review request, report findings without modifying the scene. For a narrow change, run only the affected stages and regression checks. A Blender-only task can end at the scene review. If a tool is unavailable, continue with the evidence and tools you have and identify which checks remain unverified.

## Build and review

1. **Match the view.** Identify the primary reference and what each supporting image contributes. Separate proposed concepts from approved targets. For an existing scene, capture a baseline before editing. Record units, a known dimension, camera position, lens or field of view, and aspect ratio. For scenes assembled at runtime, use a gameplay capture as the baseline.
2. **Block out the space.** Inventory existing meshes before adding proxies. Establish scale, silhouettes and negative space from the target camera. Check overhead layout, walking clearance, sight lines and interaction distances where relevant. Compare a neutral render with the reference at the same framing. Present the grey layout at the project's layout review.
3. **Test a representative asset.** Record dimensions, quantity, source, usage rights and intended placement. Prefer existing assets where suitable. Model precision parts locally. Check scale, axes, pivots, normals, UVs and material maps on a sample before producing a batch. Track generated assets and costs in the project. Scene approval alone does not authorize paid generation or uploads. If a provider is unavailable, proceed with proxies or licensed local assets.
4. **Assemble and light.** For modular kits, test a repeat, a corner and an opening on the project grid before filling the scene. Check seams, collisions, intersections, floating props and visible repetition. Preserve approved camera framing and routes while dressing. Compare a lit view, the matching baseline and close-ups of changed areas. Identify changes caused by lighting separately from geometry changes.
5. **Stage in the target engine when requested.** Follow the project's import and build instructions. Import a pilot into a separate test map or scene. Verify dimensions, orientation, pivots, materials, collision and rendering on the intended platform before expanding the batch. Keep generated builds away from live maps. Check gameplay paths and runtime assembly in play mode. Record import, editor and runtime results separately.

## Save the handoff

Follow the project's review mode. When a stage requires approval, present its evidence and wait before advancing that stage. Keep prior decisions tied to their revision. Flag any decision invalidated by a later change. A successful import or status check does not establish visual approval.

Update the existing brief, manifest and dated log after changes. If the project has no tracking files and needs a resumable handoff, copy the [scene record](assets/scene-record.md) into the project's working area once per environment. Keep project names, paths, captures and decisions there. Record the last verified revision, open issues and the next specific action. Rerun any project status check and reconcile discrepancies before reporting completion.
