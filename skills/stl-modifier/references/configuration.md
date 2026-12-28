# JSON configuration and CLI

Copy `assets/magnet-pocket.example.json` only as a schema example. Its point/axis describe a 30 × 30 × 10 mm block centered at the origin; they are not recommended placement for another STL. Resolve the user's actual coordinates first.

Top level: `schema_version: 1`, `input`, nonempty `operations`; optional `notes`, `render`, `validation`. `input` contains a path, explicit units `mm`, and optional SHA-256. Unknown fields and invalid/nonfinite dimensions are rejected. Source scale is not inferred from STL metadata.

## Magnet pocket

Required placement is `surface_center_mm: [x,y,z]` at the exterior mouth and `inward_axis_xyz` pointing into material. The axis is normalized. Magnet diameter and thickness are independent from clearances:

- `magnet_diameter_mm` + `diameter_clearance_mm` = cavity diameter.
- `magnet_thickness_mm` + `depth_clearance_mm` = cavity depth.
- Diameter clearance is the **total** diameter increase, not clearance per side.
- `min_wall_mm` and `min_floor_mm` are full volumetric coverage requirements; choose them for the part. The engine default is 2 mm each; do not describe it as a universal FDM strength rule.
- `mouth_overlap_mm` defaults to 0.05 mm outward, preventing coplanar cuts without deepening the pocket.
- `segments` defaults to 256. `kernel_tolerance_mm` defaults to zero; explicit bounded cleanup is explained in geometry.md.

IDs are unique filename-safe strings. A null location or zero axis is invalid; candidates can be previewed without running the operation. To inspect before a job is configured, use `inspect` directly.

## Implemented handlers

| `type` | Additional fields |
| --- | --- |
| `magnet_pocket` | Placement, actual magnet diameter/thickness, clearances, minimum wall/floor |
| `recess` | Placement, `radius_mm`, `depth_mm`, minimum wall/floor |
| `hole` | Placement, `radius_mm`, `depth_mm`; explicit breakthrough allowed |
| `counterbore` | Hole fields plus `counterbore_radius_mm`, `counterbore_depth_mm`; wider/shallower step |
| `union_cylinder` | Placement, `radius_mm`, `depth_mm` |
| `union_box`, `difference_box` | `center_mm`, positive `extents_mm` |
| `union_mesh` | `path`, optional `sha256`, affine `transform` (identity by default) |
| `union_copy_region` | Placement, radius/depth clip, `donor_box_center_mm`, `donor_box_extents_mm`, `translation_mm` |

All types also take `id`, `type` and optional `kernel_tolerance_mm`; placed cylinders take `segments`. Refer to `scripts/stl_workflow/configuration.py` for accepted fields when implementing an advanced job; do not invent unsupported configuration keys. Union results must remain connected and operations must make a nonzero volume change.

## Rendering and candidates

`render.blender_executable` selects an installed Blender. `render.mount_inward_axis_xyz` controls the detail-view direction. `render.candidate_centers` maps labels to explicit XYZ positions, e.g. `{"A":[x1,y1,z1],"B":[x2,y2,z2]}`. Generate candidates with `candidates --config job.json --output-dir outputs/candidates`; this renders the original and performs no modification.

If no Blender executable is configured/found, Matplotlib is used and reports approximate painter-based occlusion with no Blender BVH screening. A configured missing Blender path is an error. `--no-previews` is an explicit geometry-only run with manifest status `geometry_validated`; the normal deliverable includes previews.

## Changing dimensions

```powershell
& $PythonExe $EntryPoint modify --config job.json --diameter 20 --thickness 5 --diameter-clearance 0.2 --depth-clearance 0.1 --output-dir outputs/runs
```

Those overrides apply to all magnet pockets and appear in `resolved_config.json`. Edit individual operations for differing magnets, placement or orientation. `--min-wall` and `--min-floor` likewise override magnet-pocket guards; use only for a stated, justified design decision rather than bypassing an unmet user requirement. Regenerate from the original input and complete operation list, not from the previous modified export. Existing run names and source overwrites are rejected.
