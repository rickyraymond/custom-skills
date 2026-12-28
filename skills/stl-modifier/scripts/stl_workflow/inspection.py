"""Exact coordinate welding and explicit solid integrity checks; no repairs."""
from collections import defaultdict
from pathlib import Path
import hashlib
import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from .geometry import GeometryError,to_manifold


def exact_weld(mesh):
    vertices,inverse=np.unique(np.asarray(mesh.vertices),axis=0,return_inverse=True)
    return trimesh.Trimesh(vertices=vertices,faces=inverse[np.asarray(mesh.faces)],process=False)


def load_mesh(path):
    mesh=trimesh.load_mesh(str(path),process=False,file_type='stl' if str(path).endswith('.stl.tmp') else None)
    if not isinstance(mesh,trimesh.Trimesh): raise GeometryError('Expected one mesh file')
    return exact_weld(mesh)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def nonmanifold_vertex_count(faces):
    links=defaultdict(list)
    for a,b,c in faces:
        links[int(a)].append((int(b),int(c)))
        links[int(b)].append((int(c),int(a)))
        links[int(c)].append((int(a),int(b)))
    bad=0
    for edges in links.values():
        adjacency=defaultdict(set)
        for a,b in edges: adjacency[a].add(b); adjacency[b].add(a)
        if any(len(v)!=2 for v in adjacency.values()): bad+=1; continue
        todo=[next(iter(adjacency))]; seen=set()
        while todo:
            a=todo.pop()
            if a in seen: continue
            seen.add(a); todo.extend(adjacency[a]-seen)
        if len(seen)!=len(adjacency): bad+=1
    return bad


def inspect_mesh(mesh,*,native=True):
    finite=bool(np.isfinite(mesh.vertices).all())
    if not finite or len(mesh.faces)==0:
        return {'valid_solid':False,'finite_coordinates':finite,'faces':len(mesh.faces)}
    edges=np.sort(np.vstack((mesh.faces[:,[0,1]],mesh.faces[:,[1,2]],mesh.faces[:,[2,0]])),axis=1)
    unique,counts=np.unique(edges,axis=0,return_counts=True)
    graph=coo_matrix((np.ones(len(unique)),(unique[:,0],unique[:,1])),shape=(len(mesh.vertices),len(mesh.vertices)))
    components=int(connected_components(graph,directed=False,return_labels=False))
    degenerate=int((np.asarray(mesh.area_faces)<=1e-12).sum())
    duplicate=len(mesh.faces)-len(np.unique(np.sort(mesh.faces,axis=1),axis=0))
    bad_vertices=nonmanifold_vertex_count(mesh.faces)
    status='not_checked'
    if native:
        try: status=str(to_manifold(mesh).status())
        except GeometryError as exc: status=str(exc)
    report=dict(bounds_mm=mesh.bounds.tolist(),dimensions_mm=mesh.extents.tolist(),
                vertices=len(mesh.vertices),faces=len(mesh.faces),connected_components=components,
                watertight=bool(mesh.is_watertight),winding_consistent=bool(mesh.is_winding_consistent),
                signed_volume_mm3=float(mesh.volume),area_mm2=float(mesh.area),finite_coordinates=finite,
                boundary_edges=int((counts==1).sum()),nonmanifold_edges=int((counts>2).sum()),
                nonmanifold_vertices=bad_vertices,degenerate_faces=degenerate,duplicate_faces=int(duplicate),
                manifold_status=status,
                self_intersection_screen='Native Manifold import status; Blender BVH screening available in previews. Not an exact self-intersection proof.')
    report['valid_solid']=bool(mesh.is_volume and not degenerate and not duplicate and not bad_vertices and
                               (not native or status=='Error.NoError'))
    return report


def require_solid(mesh,*,components=None):
    report=inspect_mesh(mesh)
    if not report['valid_solid']:
        raise GeometryError(f'Mesh is not a valid positive closed manifold solid: {report}')
    if components is not None and report['connected_components']!=components:
        raise GeometryError(f'Expected {components} connected component(s), got {report["connected_components"]}')
    return report
