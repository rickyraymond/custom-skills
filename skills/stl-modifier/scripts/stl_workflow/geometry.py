"""Trimesh primitives and double-precision Manifold3D Boolean operations."""
import numpy as np
import trimesh
import manifold3d as manifold


class GeometryError(ValueError):
    pass


def unit_axis(value):
    a=np.asarray(value,dtype=float)
    if a.shape!=(3,) or not np.isfinite(a).all() or np.linalg.norm(a)<1e-12:
        raise GeometryError('inward_axis_xyz must be a finite nonzero 3-vector')
    return a/np.linalg.norm(a)


def frame(center,axis):
    transform=trimesh.geometry.align_vectors([0,0,1],unit_axis(axis))
    transform[:3,3]=np.asarray(center,dtype=float)
    return transform


def cylinder(surface,axis,radius,depth,*,segments=256,start=0):
    a=unit_axis(axis)
    transform=frame(np.asarray(surface)+a*(start+depth/2),a)
    return trimesh.creation.cylinder(radius=radius,height=depth,sections=segments,transform=transform)


def to_manifold(mesh):
    native=manifold.Manifold(manifold.Mesh64(
        vert_properties=np.array(mesh.vertices,dtype=np.float64,order='C',copy=True),
        tri_verts=np.array(mesh.faces,dtype=np.uint64,order='C',copy=True)))
    if native.status()!=manifold.Error.NoError:
        raise GeometryError(f'Manifold rejected operand: {native.status()}')
    return native


def from_manifold(native):
    if native.status()!=manifold.Error.NoError:
        raise GeometryError(f'Manifold operation failed: {native.status()}')
    data=native.to_mesh64()
    return trimesh.Trimesh(vertices=np.array(data.vert_properties[:,:3],copy=True),
                           faces=np.array(data.tri_verts,copy=True),process=False)


def boolean(kind,meshes):
    if not meshes: raise GeometryError('Boolean requires operands')
    native=to_manifold(meshes[0])
    for operand in meshes[1:]:
        other=to_manifold(operand)
        if kind=='difference': native=native-other
        elif kind=='union': native=native+other
        elif kind=='intersection': native=native^other
        else: raise GeometryError(f'Unknown Boolean {kind}')
    return from_manifold(native)


def volume(mesh):
    return 0.0 if len(mesh.faces)==0 else abs(float(mesh.volume))


def missing_volume(guard,host):
    return volume(boolean('difference',[guard,host]))


def require_material(guard,host,label,tolerance_mm3=1e-4):
    missing=missing_volume(guard,host)
    if missing>tolerance_mm3:
        raise GeometryError(f'{label} material guard failed: {missing:.6f} mm^3 missing (allowed {tolerance_mm3})')
    return {'missing_volume_mm3':missing,'allowed_missing_volume_mm3':tolerance_mm3}
