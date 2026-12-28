---
name: stl-modifier
description: "Use when inspecting or modifying existing STL meshes for FDM 3D printing, including magnet pockets, screw-hole conversions, holes, counterbores, recesses, mounting additions, or requests for a reusable Trimesh and Manifold3D workflow."
---

# STL Modifier

Modify existing meshes with Python, Trimesh and Manifold3D; use Blender Python for complex tools and accurate viewport renders. Preserve source geometry and coordinates while producing a new validated STL, matching XYZ previews and a reproducible JSON job.

## Start here

Resolve this skill's own directory. The reusable entry point is **`scripts/stl.py`**; run it through a Python interpreter, from any working directory. It includes the tested geometry engine and local Windows/Python 3.12 geometry dependencies, independent of the chat that created this skill.

Run `python <skill>/scripts/stl.py doctor` first. If Python or dependencies need attention, read [references/runtime.md](references/runtime.md). Read [references/configuration.md](references/configuration.md) when creating or changing a job. Run `--help` for command options.

## Workflow

1. Inspect the original; state dimensions, unit assumption, orientation, connected components, watertightness, winding and detected defects. STL has no units. Generate orthographic/isometric XYZ views. Preserve the source hash and original coordinate frame.
2. Resolve placement and dimensions from the user's instructions and inspected geometry. If geometry is ambiguous, produce labeled candidate views and wait for selection; continue independent inspection meanwhile. Do not copy example coordinates or infer a magnet location. A pocket mouth is a source XYZ surface point plus an **inward** axis.
3. Save a task-local JSON config with explicit operations, tolerances and material thresholds. Subtraction cannot fill a screw bore: obtain a keep/fill choice when needed. Record authorized fills as local unions before pocket subtraction. Read [references/geometry.md](references/geometry.md) for bore filling, material failures and advanced changes.
4. Run `modify` into a new task output directory. Validate every step and the STL reload, including full wall/floor material and final pocket emptiness. If a material requirement fails, show the measured conflict; do not silently move/resize the feature or weaken a user-required threshold.
5. Inspect actual before/after views and sections. Prefer Blender when available; disclose approximate occlusion if using the fallback. Supply the new STL, resolved JSON, manifest, previews and a snapshot of the Python helpers/requirements with the task's deliverables. Keep source files and previous runs intact.

## Quick reference

| Need | Command after `python <skill>/scripts/stl.py` |
| --- | --- |
| Inspect and XYZ previews | `inspect --input part.stl --units mm --preview-dir outputs/inspection --blender <executable>` |
| Review explicit candidates | `candidates --config job.json --output-dir outputs/candidates` |
| Validate job | `validate-config --config job.json` |
| Apply/revise dimensions | `modify --config job.json --diameter 20 --thickness 5 --output-dir outputs/runs` |
| Validate exported STL | `validate --input modified.stl --units mm` |

CLI dimensional overrides apply to every magnet pocket and are recorded. Edit per-operation JSON for differing magnets. Proposed fit clearances are **+0.20 mm total diameter** and **+0.10 mm depth**; state them as configurable starting values. Wall/floor thresholds depend on the part; no prior cup-holder dimensions or material exceptions are defaults for a new model.

Holes, counterbores, cylindrical recesses and explicit unions are implemented. Text, complex tabs and local dimensional changes use validated custom tools or new handlers; do not claim unsupported handlers already exist. Mesh checks do not establish magnetic holding force, printed fit or mechanical load capacity.
