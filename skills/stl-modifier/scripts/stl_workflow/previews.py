"""Matching labeled orthographic images and numerical mesh sections."""
import json,shutil,subprocess
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection,PolyCollection
from PIL import Image
from .geometry import unit_axis,GeometryError
from .inspection import load_mesh


def axes_triad(ax,h,v,d):
    for i,(name,color) in enumerate(zip('XYZ',['#cf3935','#258440','#245bd5'])):
        a,b=h[i],v[i]
        if np.hypot(a,b)>.05:
            ax.annotate('',xy=(.14+.08*a,.13+.08*b),xytext=(.14,.13),xycoords='axes fraction',arrowprops={'arrowstyle':'->','color':color,'lw':2})
            ax.text(.14+.11*a,.13+.11*b,name,transform=ax.transAxes,color=color,ha='center',va='center',weight='bold')
        else: ax.text(.02,.02,name+(' toward viewer' if d[i]>0 else ' away'),transform=ax.transAxes,color=color,fontsize=8)


def views_for(mesh,config):
    center=mesh.bounds.mean(0); scale=float(max(mesh.extents)*1.2)
    views=[]
    for name,h,v,d in [('front',[1,0,0],[0,0,1],[0,-1,0]),('back',[-1,0,0],[0,0,1],[0,1,0]),
                        ('right',[0,1,0],[0,0,1],[1,0,0]),('top',[1,0,0],[0,1,0],[0,0,1]),
                        ('bottom',[1,0,0],[0,-1,0],[0,0,-1]),('left',[0,-1,0],[0,0,1],[-1,0,0])]:
        views.append(dict(name=name,horizontal=h,vertical=v,direction=d,center=center.tolist(),scale=scale))
    render=config.get('render',{})
    axis=render.get('mount_inward_axis_xyz')
    if axis is None:
        oriented=next((o for o in config.get('operations',[]) if 'inward_axis_xyz' in o),None)
        axis=oriented['inward_axis_xyz'] if oriented else [0,1,0]
    d=-unit_axis(axis); reference=np.array([0,0,1]) if abs(d[2])<.99 else np.array([0,1,0])
    h=np.cross(reference,d); h/=np.linalg.norm(h); v=np.cross(d,h)
    locations=list(render.get('candidate_centers',{}).values())
    if not locations: locations=[o['surface_center_mm'] for o in config.get('operations',[]) if 'surface_center_mm' in o]
    mount_center=np.mean(locations,axis=0) if locations else center
    views.append(dict(name='mount',horizontal=h.tolist(),vertical=v.tolist(),direction=d.tolist(),center=mount_center.tolist(),scale=scale))
    oblique_offset=[.6,-.4,.8] if abs(d[2])>.95 else [0,0,.8]
    iso=unit_axis(d+np.array(oblique_offset))
    iso_reference=[0,0,1] if abs(iso[2])<.99 else [0,1,0]
    ih=np.cross(iso_reference,iso); ih/=np.linalg.norm(ih); iv=np.cross(iso,ih)
    views.append(dict(name='isometric',horizontal=ih.tolist(),vertical=iv.tolist(),direction=iso.tolist(),center=center.tolist(),scale=scale*1.1))
    for view in views:
        centered=mesh.vertices-np.asarray(view['center'])
        projection=centered@np.array([view['horizontal'],view['vertical']]).T
        required_scale=float(2*np.max(np.abs(projection))*1.08)
        view['scale']=max(view['scale'],required_scale)
    return views


def fallback_render(mesh,view,path):
    # Dependency-light fallback; Blender is preferred for accurate occlusion.
    h=np.asarray(view['horizontal']); v=np.asarray(view['vertical']); d=np.asarray(view['direction'])
    front=mesh.face_normals@d>0; triangles=mesh.triangles[front]
    order=np.argsort((triangles@d).mean(1))
    polys=np.stack((triangles@h,triangles@v),axis=-1)
    shade=.6+.3*(mesh.face_normals[front]@d)
    colors=shade[:,None]*np.array([.12,.53,.68])
    fig,ax=plt.subplots(figsize=(8,8)); fig.subplots_adjust(0,0,1,1)
    ax.add_collection(PolyCollection(polys[order],facecolors=colors[order],edgecolors='none'))
    cx=np.asarray(view['center'])@h; cy=np.asarray(view['center'])@v; half=view['scale']/2
    ax.set_xlim(cx-half,cx+half); ax.set_ylim(cy-half,cy+half); ax.set_aspect('equal'); ax.axis('off')
    fig.savefig(path,dpi=100,transparent=True); plt.close(fig)


def render_parts(parts,folder,config):
    folder=Path(folder); folder.mkdir(parents=True,exist_ok=True)
    original=load_mesh(next(iter(parts.values()))); views=views_for(original,config)
    exe=config.get('render',{}).get('blender_executable') or shutil.which('blender')
    if exe:
        if not Path(exe).is_file(): raise GeometryError(f'Configured Blender executable does not exist: {exe}')
        job=dict(parts={k:str(Path(v).resolve()) for k,v in parts.items()},views=views,output=str(folder.resolve()),center=original.bounds.mean(0).tolist())
        job_path=folder/'render_job.json'; job_path.write_text(json.dumps(job,indent=2))
        with (folder/'blender.log').open('w') as log:
            completed=subprocess.run([str(exe),'--background','--factory-startup','--python',str(Path(__file__).with_name('blender_render.py')),'--',str(job_path.resolve())],stdout=log,stderr=subprocess.STDOUT)
        if completed.returncode: raise GeometryError(f'Blender failed; see {folder/"blender.log"}')
        screen=json.loads((folder/'blender_screen.json').read_text())
        for label in parts:
            if screen[label]['nonmanifold_vertices'] or screen[label]['nonadjacent_bvh_overlap_pairs']:
                raise GeometryError(f'Blender {label} mesh screening flagged geometry; see blender_screen.json')
    else:
        for label,path in parts.items():
            mesh=load_mesh(path)
            for view in views: fallback_render(mesh,view,folder/f'{label}_{view["name"]}.png')
        (folder/'renderer_note.json').write_text(json.dumps({'renderer':'matplotlib fallback','limitation':'Painter sorting; use Blender for accurate occlusion and BVH screening.'},indent=2))
    return views


def show_render(ax,path,view):
    h=np.asarray(view['horizontal']); v=np.asarray(view['vertical']); c=np.asarray(view['center']); half=view['scale']/2
    ax.imshow(Image.open(path),extent=[c@h-half,c@h+half,c@v-half,c@v+half])
    ax.set_aspect('equal'); ax.set_facecolor('#eff3f7'); ax.grid(alpha=.12); ax.set_axisbelow(True)
    axes_triad(ax,h,v,np.asarray(view['direction']))


def sheet(folder,views,label,destination):
    fig,axes=plt.subplots(2,3,figsize=(15,10),layout='constrained')
    for ax,view in zip(axes.flat,views[:6]):
        show_render(ax,Path(folder)/f'{label}_{view["name"]}.png',view)
        ax.set_title(view['name'].upper(),weight='bold'); ax.set_xlabel('Horizontal projection [mm]'); ax.set_ylabel('Vertical projection [mm]')
    fig.suptitle(label.upper()+' | orthographic views | original XYZ coordinates',fontsize=16,weight='bold')
    fig.savefig(destination,dpi=150); plt.close(fig)


def section_segments(mesh,center,plane_n,h,v):
    tri=mesh.triangles; signed=(tri-center)@plane_n; segments=[]
    selected=(signed.min(1)<0)&(signed.max(1)>0)
    for t,dist in zip(tri[selected],signed[selected]):
        points=[]
        for a,b in [(0,1),(1,2),(2,0)]:
            if dist[a]*dist[b]<0:
                p=t[a]+(t[b]-t[a])*(dist[a]/(dist[a]-dist[b]))
                points.append([(p-center)@h,(p-center)@v])
        if len(points)==2: segments.append(points)
    return segments


def sections(original,after,config,path):
    pockets=[o for o in config.get('operations',[]) if o['type'] in ('magnet_pocket','recess')]
    if not pockets: return
    fig,axes=plt.subplots(1,len(pockets),figsize=(7*len(pockets),6),layout='constrained',squeeze=False)
    for ax,op in zip(axes.flat,pockets):
        center=np.array(op['surface_center_mm']); a=unit_axis(op['inward_axis_xyz'])
        reference=np.array([0,0,1]) if abs(a[2])<.99 else np.array([0,1,0]); h=np.cross(reference,a); h/=np.linalg.norm(h); plane=np.cross(a,h)
        center=center+plane*.00013
        for mesh,color,width,label in [(original,'#a8aeb5',3,'Original'),(after,'#087e67',1.6,'Modified')]:
            ax.add_collection(LineCollection(section_segments(mesh,center,plane,h,a),colors=color,linewidths=width,label=label))
        radius=(op['magnet_diameter_mm']+op['diameter_clearance_mm'])/2 if op['type']=='magnet_pocket' else op['radius_mm']
        depth=op['magnet_thickness_mm']+op['depth_clearance_mm'] if op['type']=='magnet_pocket' else op['depth_mm']
        ax.set_xlim(-radius-6,radius+6); ax.set_ylim(depth+8,-2); ax.set_aspect('equal'); ax.grid(alpha=.2); ax.legend(loc='lower left')
        ax.set_title(f'{op["id"]} | Ø {2*radius:.3f} × {depth:.3f} mm',weight='bold')
        ax.set_xlabel('Across mounting face [mm]'); ax.set_ylabel('Depth into part [mm]')
    fig.suptitle('Cavity sections | closed floors and original internal contour',fontsize=15,weight='bold')
    fig.savefig(path,dpi=160); plt.close(fig)


def generate_previews(run,config,after):
    run=Path(run); folder=run/'renders'
    views=render_parts({'before':run/'original.stl','after':run/'candidate.stl.tmp'},folder,config)
    for label in ['before','after']: sheet(folder,views,label,run/f'{label}_orthographic.png')
    view=next(v for v in views if v['name']=='mount')
    fig,axes=plt.subplots(1,2,figsize=(10,10),layout='constrained')
    locations=config.get('render',{}).get('candidate_centers',{})
    h=np.asarray(view['horizontal']); v=np.asarray(view['vertical']); center=np.asarray(view['center'])
    for ax,label in zip(axes,['before','after']):
        show_render(ax,folder/f'{label}_mount.png',view)
        ax.set_xlim(center@h-18,center@h+18)
        ax.set_title(label.upper(),weight='bold'); ax.set_xlabel('Across mounting face [mm]'); ax.set_ylabel('Height [mm]')
        for name,point in locations.items():
            ax.annotate(name,xy=(np.asarray(point)@h,np.asarray(point)@v),xytext=(center@h+14,np.asarray(point)@v+3),color='#b45600',weight='bold',arrowprops={'arrowstyle':'->','color':'#b45600'})
        if label=='after':
            for op in config['operations']:
                if op['type']!='magnet_pocket': continue
                point=np.array(op['surface_center_mm']); radius=(op['magnet_diameter_mm']+op['diameter_clearance_mm'])/2
                a=unit_axis(op['inward_axis_xyz']); helper=np.array([0,0,1]) if abs(a[2])<.99 else np.array([0,1,0])
                x=np.cross(helper,a); x/=np.linalg.norm(x); y=np.cross(a,x)
                theta=np.linspace(0,2*np.pi,257); ring=point+radius*(np.cos(theta)[:,None]*x+np.sin(theta)[:,None]*y)
                ax.plot(ring@h,ring@v,color='#edb158',lw=1.1)
                ax.text(point@h,point@v,f'Ø {2*radius:.3f}\n{op["magnet_thickness_mm"]+op["depth_clearance_mm"]:.3f} deep',ha='center',va='center',color='white',fontsize=8)
    fig.suptitle('Before / after | amber outlines show specified pocket mouths',fontsize=13,weight='bold')
    fig.savefig(run/'before_after_mount.png',dpi=160); plt.close(fig)
    view=next(v for v in views if v['name']=='isometric')
    fig,axes=plt.subplots(1,2,figsize=(12,7),layout='constrained')
    for ax,label in zip(axes,['before','after']):
        show_render(ax,folder/f'{label}_isometric.png',view); ax.set_title(label.upper(),weight='bold'); ax.set_xticks([]); ax.set_yticks([])
    fig.savefig(run/'before_after_isometric.png',dpi=150); plt.close(fig)
    sections(load_mesh(run/'original.stl'),after,config,run/'cavity_sections.png')


def inspect_previews(source,folder,blender=None):
    folder=Path(folder); config={'render':{'blender_executable':blender} if blender else {}}
    views=render_parts({'before':source},folder/'renders',config)
    sheet(folder/'renders',views,'before',folder/'orthographic.png')


def candidate_previews(config,folder):
    if not config.get('render',{}).get('candidate_centers'): raise GeometryError('Explicit candidate_centers required; candidate positions are never inferred')
    folder=Path(folder); views=render_parts({'before':config['input']['path']},folder/'renders',config)
    view=next(v for v in views if v['name']=='mount')
    fig,ax=plt.subplots(figsize=(7,10),layout='constrained'); show_render(ax,folder/'renders'/'before_mount.png',view)
    h=np.asarray(view['horizontal']); v=np.asarray(view['vertical'])
    for label,point in config['render']['candidate_centers'].items():
        ax.annotate(label,xy=(np.array(point)@h,np.array(point)@v),xytext=(np.array(point)@h+17,np.array(point)@v+3),weight='bold',arrowprops={'arrowstyle':'->'})
    ax.set_title('Explicit candidates | no cut performed'); ax.set_xlabel('Across face [mm]'); ax.set_ylabel('Height [mm]')
    fig.savefig(folder/'candidates.png',dpi=150); plt.close(fig)
