"""Run inside Blender: blender -b --factory-startup --python this.py -- job.json.

Uses explicit camera bases, orthographic projection and true depth buffering.
Also screens original/final mesh for nonadjacent BVH overlaps. Does not edit STL.
"""
import bpy,bmesh,json,sys
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree


def import_stl(path):
    if hasattr(bpy.ops.wm,'stl_import') and bpy.app.version>=(4,0,0): bpy.ops.wm.stl_import(filepath=str(path))
    else: bpy.ops.import_mesh.stl(filepath=str(path))
    return bpy.context.object


def main():
    job=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    output=Path(job['output']); output.mkdir(exist_ok=True,parents=True)
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene
    scene.render.engine='BLENDER_EEVEE_NEXT' if bpy.app.version>=(4,2,0) else 'BLENDER_EEVEE'
    if hasattr(scene,'eevee'):
        if hasattr(scene.eevee,'use_gtao'): scene.eevee.use_gtao=True; scene.eevee.gtao_distance=4
        if hasattr(scene.eevee,'taa_render_samples'): scene.eevee.taa_render_samples=32
    scene.render.resolution_x=800; scene.render.resolution_y=800; scene.render.resolution_percentage=100
    scene.render.film_transparent=True; scene.render.image_settings.file_format='PNG'
    scene.view_settings.view_transform='Standard'
    scene.world.color=(.6,.6,.6)
    for name,loc,power,size in [('Key',(-110,-150,220),130000,150),('Fill',(140,40,170),100000,120),('Back',(-60,100,120),80000,100)]:
        data=bpy.data.lights.new(name,'AREA'); data.energy=power; data.size=size
        obj=bpy.data.objects.new(name,data); scene.collection.objects.link(obj); obj.location=loc
        obj.rotation_euler=(Vector(job['center'])-obj.location).to_track_quat('-Z','Y').to_euler()
    cd=bpy.data.cameras.new('Orthographic'); cam=bpy.data.objects.new('Orthographic',cd)
    scene.collection.objects.link(cam); scene.camera=cam; cd.type='ORTHO'; cd.clip_end=10000
    checks={}
    for label,path in job['parts'].items():
        obj=import_stl(path)
        material=bpy.data.materials.new(label); material.diffuse_color=(.06,.37,.57,1) if label=='before' else (.08,.49,.39,1)
        obj.data.materials.append(material)
        bm=bmesh.new(); bm.from_mesh(obj.data); bm.faces.ensure_lookup_table()
        tree=BVHTree.FromBMesh(bm,epsilon=0)
        overlaps=tree.overlap(tree)
        pairs={tuple(sorted((i,j))) for i,j in overlaps if i!=j}
        nonadj=[(i,j) for i,j in pairs if not set(bm.faces[i].verts).intersection(bm.faces[j].verts)]
        checks[label]={'nonadjacent_bvh_overlap_pairs':len(nonadj),'sample_pairs':nonadj[:20],
                       'method':'Blender BVH epsilon=0; shared-vertex contacts excluded. Screening, not exact proof.',
                       'nonmanifold_vertices':sum(not v.is_manifold for v in bm.verts)}
        bm.free()
        for view in job['views']:
            d=Vector(view['direction']).normalized(); h=Vector(view['horizontal']).normalized(); v=Vector(view['vertical']).normalized()
            center=Vector(view['center']); cam.location=center+d*500
            cam.rotation_euler=Matrix((h,v,d)).transposed().to_euler(); cd.ortho_scale=view['scale']
            scene.render.filepath=str(output/f'{label}_{view["name"]}.png')
            bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(obj,do_unlink=True)
    checks['blender_version']=bpy.app.version_string
    (output/'blender_screen.json').write_text(json.dumps(checks,indent=2))


if __name__=='__main__': main()
