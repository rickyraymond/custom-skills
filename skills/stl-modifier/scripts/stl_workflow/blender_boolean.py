"""Explicit complex-edit adapter; run with Blender's own Python API.

blender -b --factory-startup --python blender_boolean.py -- base.stl tool.stl output.stl DIFFERENCE
Output must be a NEW path. Validate the result with `python -m stl_workflow validate`.
The main pipeline never silently falls back to this adapter.
"""
import sys
from pathlib import Path
import bpy


def main():
    args=sys.argv[sys.argv.index('--')+1:]
    if len(args)!=4: raise ValueError('Expected base.stl tool.stl NEW_output.stl UNION|DIFFERENCE|INTERSECT')
    base_path,tool_path,output,operation=args
    output=Path(output).resolve()
    if output.exists() or output in (Path(base_path).resolve(),Path(tool_path).resolve()):
        raise FileExistsError('Output must be a new path and cannot overwrite either input')
    if operation not in ('UNION','DIFFERENCE','INTERSECT'): raise ValueError('Invalid Boolean operation')
    def load(path):
        if bpy.app.version>=(4,0,0): bpy.ops.wm.stl_import(filepath=str(Path(path).resolve()))
        else: bpy.ops.import_mesh.stl(filepath=str(Path(path).resolve()))
        return bpy.context.object
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    base=load(base_path); tool=load(tool_path)
    modifier=base.modifiers.new('Explicit exact Boolean','BOOLEAN'); modifier.solver='EXACT'; modifier.operation=operation; modifier.object=tool
    bpy.context.view_layer.objects.active=base; bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(tool,do_unlink=True)
    bpy.ops.object.select_all(action='DESELECT'); base.select_set(True)
    output.parent.mkdir(exist_ok=True,parents=True)
    if bpy.app.version>=(4,0,0): bpy.ops.wm.stl_export(filepath=str(output),export_selected_objects=True)
    else: bpy.ops.export_mesh.stl(filepath=str(output),use_selection=True)


if __name__=='__main__': main()
