# Geometry decisions and extension points

## Existing screw holes

A cylindrical subtraction cannot create material across an existing bore. If the user requests a closed pocket over a screw hole, record an authorized local fill/union, validate it, then subtract the pocket. If keeping a center opening is wanted instead, the full-floor pocket handler will reject it: implement and test an explicit annular seating exception rather than weakening the full-floor check or pretending a closed floor exists.

`union_copy_region` can restore a bore by copying intact nearby host geometry, translating it to the hole and clipping it to a small cylinder before union. Use this only when inspection proves that donor and target host contours correspond. The donor method from a vertically uniform cup-holder strip is not a universal bore repair. Alternative bounded cylinder/tool unions must overlap the host and avoid protrusion into the cup/interior or outside the intended profile.

Fill only the bores requested by the user. Preserve surrounding geometry and coordinate frame. Do not remesh/voxelize or automatically repair a defective input just to obtain a Boolean result.

## Guard failures

Pocket/recess side and floor guards are complete 3D volumes, not a few ray samples or a bounding-box estimate. Final exported pockets must also be empty. Both insufficient material and later operations refilling a pocket are rejected.

Choose explicit thresholds appropriate to the requested part. If a guard fails, render local sections and explain the actual conflict. A previously accepted 1.8 mm wall exception on a 25 mm cup-holder strip is not permission to reuse that threshold everywhere. Keep a user-specified threshold fixed; request a revised design when it cannot be met. For an unspecified threshold, propose a material tradeoff with dimensions and rationale. Geometric coverage does not prove load capacity.

## Numerical slivers

Manifold3D operates through Mesh64, and exact welding preserves distinct nearby source coordinates. STL export quantizes to float32, so tiny near-coincident Boolean slivers can collapse during reload. When this is the demonstrated failure, an explicit `kernel_tolerance_mm` can enable bounded Manifold simplification. The tested starting value is 0.00001 mm per operation; the maximum accepted value is 0.001 mm. Record and disclose it instead of disabling validation. This is a numerical surface bound, not a print-fit tolerance.

With explicit cleanup the engine limits outside-tool/unexpected residual volume to 0.02 mm³ per step; without cleanup the limit is 0.0001 mm³. Final cavity material/void checks allow 0.001 mm³ residual for STL quantization. Report actual residuals from the manifest. These checks are not a reason to accept a visibly incorrect model.

## Blender and future edits

For complex text, tabs or geometric additions, construct a closed tool solid with Blender's Python API, export to a new mesh, validate it, and use `union_mesh` with recorded transform/hash. `scripts/stl_workflow/blender_boolean.py` is an explicit Exact Boolean adapter; run it through Blender and validate its output with the main CLI. The normal engine never switches backends silently.

Text, shaped mounting tabs and regional dimensional deformation are extension points. Add a handler in `operations.py`, strict fields in `configuration.py`, and an analytic/physical geometry test. Keep common per-step and export validation. A local dimension edit must not silently become whole-model scaling.

Blender BVH screening excludes shared-vertex contacts and is not an exact self-intersection proof. Native Manifold import success and watertightness also do not establish physical fit or strength. Distinguish these checks in the result.
