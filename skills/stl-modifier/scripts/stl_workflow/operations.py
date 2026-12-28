"""Operation registry: explicit tools, constrained changes and full material guards."""
import numpy as np
import trimesh
from .configuration import validate_operation
from .geometry import GeometryError,boolean,cylinder,volume,require_material,unit_axis,to_manifold,from_manifold
from .inspection import require_solid,load_mesh,sha256

HANDLERS={}


def register(name):
    def decorate(function): HANDLERS[name]=function; return function
    return decorate


def _mouth_check(mesh,op,radius):
    a=unit_axis(op['inward_axis_xyz']); c=np.asarray(op['surface_center_mm'])
    # A thin perimeter ring identifies the mouth plane. Existing center voids are
    # checked by the independent full-floor guard below.
    disk=cylinder(c,a,radius,.01,segments=op['segments'],start=.001)
    interior=cylinder(c,a,radius*.98,.03,segments=op['segments'])
    ring=boolean('difference',[disk,interior])
    require_material(ring,mesh,'mouth',1e-4)


def _pocket(mesh,op,radius,depth,guards=True):
    _mouth_check(mesh,op,radius)
    c=op['surface_center_mm']; a=op['inward_axis_xyz']; segments=op['segments']
    eps=op['mouth_overlap_mm']
    tool=cylinder(c,a,radius,depth+eps,segments=segments,start=-eps)
    details={'cavity_diameter_mm':2*radius,'cavity_depth_mm':depth,'inward_axis_xyz':a}
    if guards:
        floor=cylinder(c,a,radius,op['min_floor_mm'],segments=segments,start=depth)
        details['floor_guard']=require_material(floor,mesh,'floor')
        outer=cylinder(c,a,radius+op['min_wall_mm'],depth-.001,segments=segments,start=.001)
        inner=cylinder(c,a,radius,depth+.002,segments=segments)
        wall=boolean('difference',[outer,inner])
        details['wall_guard']=require_material(wall,mesh,'wall')
        details['minimum_wall_requirement_mm']=op['min_wall_mm']; details['minimum_floor_requirement_mm']=op['min_floor_mm']
    return boolean('difference',[mesh,tool]),tool,'difference',details


@register('magnet_pocket')
def magnet_pocket(mesh,op,source):
    return _pocket(mesh,op,(op['magnet_diameter_mm']+op['diameter_clearance_mm'])/2,
                   op['magnet_thickness_mm']+op['depth_clearance_mm'])


@register('recess')
def recess(mesh,op,source): return _pocket(mesh,op,op['radius_mm'],op['depth_mm'])


@register('hole')
def hole(mesh,op,source):
    # Through holes are allowed to enter an existing void; positive removed volume still required.
    eps=op['mouth_overlap_mm']
    tool=cylinder(op['surface_center_mm'],op['inward_axis_xyz'],op['radius_mm'],op['depth_mm']+eps,segments=op['segments'],start=-eps)
    return boolean('difference',[mesh,tool]),tool,'difference',{}


@register('counterbore')
def counterbore(mesh,op,source):
    eps=op['mouth_overlap_mm']
    tools=[cylinder(op['surface_center_mm'],op['inward_axis_xyz'],r,d+eps,segments=op['segments'],start=-eps)
           for r,d in [(op['radius_mm'],op['depth_mm']),(op['counterbore_radius_mm'],op['counterbore_depth_mm'])]]
    tool=boolean('union',tools)
    return boolean('difference',[mesh,tool]),tool,'difference',{}


@register('union_cylinder')
def union_cylinder(mesh,op,source):
    tool=cylinder(op['surface_center_mm'],op['inward_axis_xyz'],op['radius_mm'],op['depth_mm'],segments=op['segments'])
    return boolean('union',[mesh,tool]),tool,'union',{}


@register('union_copy_region')
def union_copy_region(mesh,op,source):
    donor_box=trimesh.creation.box(op['donor_box_extents_mm']); donor_box.apply_translation(op['donor_box_center_mm'])
    donor=boolean('intersection',[source,donor_box]); require_solid(donor)
    donor.apply_translation(op['translation_mm'])
    clip=cylinder(op['surface_center_mm'],op['inward_axis_xyz'],op['radius_mm'],op['depth_mm'],segments=op['segments'])
    tool=boolean('intersection',[donor,clip]); require_solid(tool)
    return boolean('union',[mesh,tool]),tool,'union',{'fill_method':'Translated intact source band clipped to explicit cylinder; preserves donor interior/exterior contour'}


@register('union_box')
@register('difference_box')
def box_operation(mesh,op,source):
    tool=trimesh.creation.box(op['extents_mm']); tool.apply_translation(op['center_mm'])
    kind='union' if op['type']=='union_box' else 'difference'
    return boolean(kind,[mesh,tool]),tool,kind,{}


@register('union_mesh')
def union_mesh(mesh,op,source):
    if op.get('sha256') and sha256(op['path'])!=op['sha256']: raise GeometryError('Union operand hash mismatch')
    tool=load_mesh(op['path']); tool.apply_transform(op['transform']); require_solid(tool)
    return boolean('union',[mesh,tool]),tool,'union',{'operand_sha256':sha256(op['path'])}


def apply_operation(mesh,op,*,source=None):
    op=validate_operation(op)
    before=require_solid(mesh)
    result,tool,kind,details=HANDLERS[op['type']](mesh.copy(),op,source if source is not None else mesh)
    if op['kernel_tolerance_mm']:
        result=from_manifold(to_manifold(result).simplify(op['kernel_tolerance_mm']))
    details['kernel_tolerance_mm']=op['kernel_tolerance_mm']
    after=require_solid(result,components=before['connected_components'])
    delta=float(result.volume-mesh.volume)
    if (kind=='difference' and delta>=-1e-5) or (kind=='union' and delta<=1e-5):
        raise GeometryError(f'Operation {op["id"]} made no positive-volume {kind} change')
    # Both removed and added geometry must be confined to the actual Boolean tool.
    added=boolean('difference',[result,mesh]); removed=boolean('difference',[mesh,result])
    unexpected=volume(removed) if kind=='union' else volume(added)
    changed=added if kind=='union' else removed
    outside=volume(boolean('difference',[changed,tool]))
    residual_budget=.02 if op['kernel_tolerance_mm'] else 1e-4
    if unexpected>residual_budget or outside>residual_budget:
        raise GeometryError(f'Boolean changed geometry outside authorized tool beyond numerical residual tolerance: unexpected={unexpected}, outside={outside}, allowed={residual_budget} mm^3')
    details.update(id=op['id'],type=op['type'],added_volume_mm3=volume(added),removed_volume_mm3=volume(removed),
                   outside_tool_change_mm3=outside,unexpected_change_mm3=unexpected,numerical_residual_budget_mm3=residual_budget,integrity=after)
    return result,details


def validate_cavities(mesh,operations,*,tolerance_mm3=.001):
    """Recheck full floor and side material in the final, exported solid.

    A 0.001 mm^3 residual allowance covers STL float32 coordinate quantization;
    it does not waive dimensional thresholds or permit a physical bore.
    """
    reports=[]
    for data in operations:
        if data['type'] not in ('magnet_pocket','recess'): continue
        op=validate_operation(data)
        radius=(op['magnet_diameter_mm']+op['diameter_clearance_mm'])/2 if op['type']=='magnet_pocket' else op['radius_mm']
        depth=op['magnet_thickness_mm']+op['depth_clearance_mm'] if op['type']=='magnet_pocket' else op['depth_mm']
        c=op['surface_center_mm']; a=op['inward_axis_xyz']; n=op['segments']
        floor=cylinder(c,a,radius,op['min_floor_mm'],segments=n,start=depth)
        wall=boolean('difference',[cylinder(c,a,radius+op['min_wall_mm'],depth-.001,segments=n,start=.001),
                                   cylinder(c,a,radius,depth+.002,segments=n)])
        cavity=cylinder(c,a,radius,depth,segments=n)
        occupied=volume(boolean('intersection',[cavity,mesh]))
        if occupied>tolerance_mm3:
            raise GeometryError(f'Final cavity void failed: {occupied:.6f} mm^3 occupied in {op["id"]}')
        reports.append(dict(id=op['id'],min_wall_mm=op['min_wall_mm'],min_floor_mm=op['min_floor_mm'],
                            cavity_occupied_volume_mm3=occupied,
                            floor=require_material(floor,mesh,'final floor',tolerance_mm3),
                            wall=require_material(wall,mesh,'final wall',tolerance_mm3)))
    return reports
