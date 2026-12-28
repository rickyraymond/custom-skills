"""Strict, finite, unit-explicit JSON job configuration."""
import copy
import json
from pathlib import Path
import numbers
import numpy as np
from .geometry import unit_axis

COMMON={'id','type','surface_center_mm','inward_axis_xyz','segments'}
FIELDS={
 'magnet_pocket': COMMON|{'magnet_diameter_mm','magnet_thickness_mm','diameter_clearance_mm','depth_clearance_mm','min_wall_mm','min_floor_mm','mouth_overlap_mm'},
 'hole':COMMON|{'radius_mm','depth_mm','mouth_overlap_mm'},
 'recess':COMMON|{'radius_mm','depth_mm','min_wall_mm','min_floor_mm','mouth_overlap_mm'},
 'counterbore':COMMON|{'radius_mm','depth_mm','counterbore_radius_mm','counterbore_depth_mm','mouth_overlap_mm'},
 'union_cylinder':COMMON|{'radius_mm','depth_mm'},
 'union_copy_region':COMMON|{'donor_box_center_mm','donor_box_extents_mm','translation_mm','radius_mm','depth_mm'},
 'union_box':{'id','type','center_mm','extents_mm'},
 'difference_box':{'id','type','center_mm','extents_mm'},
 'union_mesh':{'id','type','path','sha256','transform'},
}


def numeric(value,name,*,positive=False,nonnegative=False):
    if isinstance(value,bool) or not isinstance(value,numbers.Real) or not np.isfinite(value):
        raise ValueError(f'{name} must be a finite number')
    if positive and value<=0: raise ValueError(f'{name} must be positive')
    if nonnegative and value<0: raise ValueError(f'{name} must be nonnegative')
    return float(value)


def vector(value,name,positive=False):
    if not isinstance(value,list) or len(value)!=3: raise ValueError(f'{name} must have three values')
    return [numeric(x,name,positive=positive) for x in value]


def reject_unknown(data,allowed,where):
    unknown=set(data)-allowed
    if unknown: raise ValueError(f'Unknown {where} fields: {sorted(unknown)}')


def validate_operation(op):
    if not isinstance(op,dict): raise ValueError('Operation must be an object')
    op=copy.deepcopy(op); kind=op.get('type')
    if not isinstance(kind,str) or kind not in FIELDS: raise ValueError(f'Unsupported operation type {kind}')
    reject_unknown(op,FIELDS[kind]|{'kernel_tolerance_mm'},'operation')
    op['kernel_tolerance_mm']=numeric(op.get('kernel_tolerance_mm',0),'kernel_tolerance_mm',nonnegative=True)
    if op['kernel_tolerance_mm']>.001: raise ValueError('kernel_tolerance_mm must not exceed 0.001 mm')
    if not isinstance(op.get('id'),str) or not op['id'] or not all(x.isalnum() or x in '_-' for x in op['id']):
        raise ValueError('Operation id must be a nonempty filename-safe string')
    if 'surface_center_mm' in FIELDS[kind]:
        op['surface_center_mm']=vector(op.get('surface_center_mm'),'surface_center_mm')
        vector(op.get('inward_axis_xyz'),'inward_axis_xyz')
        op['inward_axis_xyz']=unit_axis(op['inward_axis_xyz']).tolist()
        segments=op.setdefault('segments',256)
        if isinstance(segments,bool) or not isinstance(segments,int) or not 32<=segments<=4096:
            raise ValueError('segments must be an integer from 32 to 4096')
    if kind in ('magnet_pocket','recess'):
        for field in ('min_wall_mm','min_floor_mm'):
            op[field]=numeric(op.get(field,2),field,positive=True)
    if kind=='magnet_pocket':
        for field in ('magnet_diameter_mm','magnet_thickness_mm'): op[field]=numeric(op.get(field),field,positive=True)
        for field,default in [('diameter_clearance_mm',.2),('depth_clearance_mm',.1)]:
            op[field]=numeric(op.get(field,default),field,nonnegative=True)
    if kind in ('hole','recess','counterbore','union_cylinder','union_copy_region'):
        for field in ('radius_mm','depth_mm'): op[field]=numeric(op.get(field),field,positive=True)
    if kind in ('magnet_pocket','hole','recess','counterbore'):
        op['mouth_overlap_mm']=numeric(op.get('mouth_overlap_mm',.05),'mouth_overlap_mm',positive=True)
    if kind=='counterbore':
        for field in ('counterbore_radius_mm','counterbore_depth_mm'): op[field]=numeric(op.get(field),field,positive=True)
        if op['counterbore_radius_mm']<=op['radius_mm'] or op['counterbore_depth_mm']>=op['depth_mm']:
            raise ValueError('Counterbore must be wider and shallower than through bore')
    if kind=='union_copy_region':
        for field in ('donor_box_center_mm','translation_mm'): op[field]=vector(op.get(field),field)
        op['donor_box_extents_mm']=vector(op.get('donor_box_extents_mm'),'donor_box_extents_mm',True)
    if kind in ('union_box','difference_box'):
        op['center_mm']=vector(op.get('center_mm'),'center_mm'); op['extents_mm']=vector(op.get('extents_mm'),'extents_mm',True)
    if kind=='union_mesh':
        if not isinstance(op.get('path'),str): raise ValueError('union_mesh path required')
        matrix=np.asarray(op.get('transform',np.eye(4)),dtype=float)
        if matrix.shape!=(4,4) or not np.isfinite(matrix).all() or not np.allclose(matrix[3],[0,0,0,1]) or abs(np.linalg.det(matrix[:3,:3]))<1e-12:
            raise ValueError('transform must be a finite nonsingular 4x4 affine matrix')
        op['transform']=matrix.tolist()
    return op


def validate_config(data):
    if not isinstance(data,dict): raise ValueError('Job must be an object')
    reject_unknown(data,{'schema_version','input','operations','notes','render','validation'},'job')
    data=copy.deepcopy(data)
    if type(data.get('schema_version')) is not int or data['schema_version']!=1: raise ValueError('schema_version must be 1')
    source=data.get('input',{})
    if not isinstance(source,dict): raise ValueError('input must be an object')
    reject_unknown(source,{'path','units','sha256'},'input')
    if not isinstance(source.get('path'),str) or not source['path']: raise ValueError('Input path required')
    if source.get('units')!='mm': raise ValueError('Explicit input units mm required; scale source separately if needed')
    if 'sha256' in source and (not isinstance(source['sha256'],str) or len(source['sha256'])!=64 or any(c not in '0123456789abcdefABCDEF' for c in source['sha256'])):
        raise ValueError('Input sha256 must be a 64-character hex digest')
    if not isinstance(data.get('operations'),list) or not data['operations']: raise ValueError('Nonempty operations required')
    data['operations']=[validate_operation(op) for op in data['operations']]
    if len({x['id'] for x in data['operations']})!=len(data['operations']): raise ValueError('Duplicate operation IDs')
    validation=data.setdefault('validation',{})
    if not isinstance(validation,dict): raise ValueError('validation must be an object')
    reject_unknown(validation,{'volume_tolerance_mm3','roundtrip_relative_volume_tolerance','roundtrip_bounds_tolerance_mm'},'validation')
    for k,v in [('volume_tolerance_mm3',.001),('roundtrip_relative_volume_tolerance',1e-6),('roundtrip_bounds_tolerance_mm',1e-4)]:
        validation[k]=numeric(validation.get(k,v),k,positive=True)
    render=data.setdefault('render',{})
    if not isinstance(render,dict): raise ValueError('render must be an object')
    reject_unknown(render,{'blender_executable','candidate_centers','mount_inward_axis_xyz'},'render')
    if render.get('blender_executable') is not None and not isinstance(render['blender_executable'],str): raise ValueError('blender_executable must be a path')
    if 'candidate_centers' in render:
        if not isinstance(render['candidate_centers'],dict): raise ValueError('candidate_centers must be a mapping')
        render['candidate_centers']={k:vector(v,'candidate center') for k,v in render['candidate_centers'].items()}
    if 'mount_inward_axis_xyz' in render: render['mount_inward_axis_xyz']=unit_axis(vector(render['mount_inward_axis_xyz'],'render axis')).tolist()
    return data


def read_config(path):
    path=Path(path).resolve()
    data=validate_config(json.loads(path.read_text(encoding='utf-8')))
    source=Path(data['input']['path'])
    if not source.is_absolute(): data['input']['path']=str((path.parent/source).resolve())
    for op in data['operations']:
        if op['type']=='union_mesh' and not Path(op['path']).is_absolute(): op['path']=str((path.parent/op['path']).resolve())
    return data
