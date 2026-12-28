"""Reproducible run directories, per-operation validation and STL round trips."""
from datetime import datetime,timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import shutil
import numpy as np
from . import __version__
from .configuration import validate_config
from .geometry import GeometryError
from .inspection import load_mesh,require_solid,sha256
from .operations import apply_operation,validate_cavities


def write_json(path,data):
    Path(path).write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def source_code_hash():
    digest=hashlib.sha256()
    for path in sorted(Path(__file__).parent.glob('*.py')):
        digest.update(path.name.encode()); digest.update(path.read_bytes())
    return digest.hexdigest()


def run_job(config,output_root,*,run_name=None,overrides=None,render=True):
    config=validate_config(config)
    for op in config['operations']:
        if op['type']=='magnet_pocket':
            for key,field in [('diameter','magnet_diameter_mm'),('thickness','magnet_thickness_mm'),
                              ('diameter_clearance','diameter_clearance_mm'),('depth_clearance','depth_clearance_mm'),
                              ('min_wall','min_wall_mm'),('min_floor','min_floor_mm')]:
                if (overrides or {}).get(key) is not None: op[field]=overrides[key]
    config=validate_config(config)
    source_path=Path(config['input']['path']).resolve()
    source_hash=sha256(source_path)
    if config['input'].get('sha256',source_hash).lower()!=source_hash: raise GeometryError('Source hash mismatch; re-inspect changed source')
    config['input'].update(path=str(source_path),sha256=source_hash)
    encoded=json.dumps(config,sort_keys=True,allow_nan=False).encode()
    config_hash=hashlib.sha256(encoded).hexdigest()
    if run_name is None: run_name=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')+'_'+config_hash[:8]
    if not isinstance(run_name,str) or not run_name or any(not (c.isalnum() or c in '-_') for c in run_name):
        raise ValueError('run_name must be a simple filename, without path separators')
    root=Path(output_root).resolve(); root.mkdir(parents=True,exist_ok=True)
    run=root/run_name; run.mkdir(exist_ok=False)
    (run/'operations').mkdir()
    manifest=dict(status='started',workflow_version=__version__,script_sha256=source_code_hash(),
                  created_utc=datetime.now(timezone.utc).isoformat(),source_path=str(source_path),source_sha256=source_hash,
                  config_sha256=config_hash,python=platform.python_version(),operations=[],
                  versions={p:importlib.metadata.version(p) for p in ['trimesh','manifold3d','numpy','scipy','matplotlib','Pillow','rtree']})
    write_json(run/'resolved_config.json',config)
    write_json(run/'manifest.json',manifest)
    try:
        shutil.copyfile(source_path,run/'original.stl')
        original=load_mesh(source_path); initial=require_solid(original)
        write_json(run/'source_inspection.json',initial)
        current=original.copy()
        for number,op in enumerate(config['operations'],1):
            current,details=apply_operation(current,op,source=original)
            write_json(run/'operations'/f'{number:03}_{op["id"]}.json',details)
            manifest['operations'].append(details)
            write_json(run/'manifest.json',manifest)
        # Keep the candidate hidden under a temporary extension until validation passes.
        temporary=run/'candidate.stl.tmp'
        temporary.write_bytes(current.export(file_type='stl'))
        reloaded=load_mesh(temporary); checked=require_solid(reloaded,components=initial['connected_components'])
        tolerance=config['validation']
        if not np.allclose(current.bounds,reloaded.bounds,rtol=0,atol=tolerance['roundtrip_bounds_tolerance_mm']):
            raise GeometryError('STL roundtrip changed bounding dimensions beyond tolerance')
        if abs(current.volume-reloaded.volume)>max(tolerance['volume_tolerance_mm3'],abs(current.volume)*tolerance['roundtrip_relative_volume_tolerance']):
            raise GeometryError('STL roundtrip changed volume beyond tolerance')
        manifest['roundtrip']=checked
        manifest['final_cavity_guards']=validate_cavities(reloaded,config['operations'],tolerance_mm3=tolerance['volume_tolerance_mm3'])
        manifest['roundtrip_volume_difference_mm3']=float(reloaded.volume-current.volume)
        manifest['output_sha256']=sha256(temporary)
        if sha256(source_path)!=source_hash: raise GeometryError('Source changed while job ran')
        # Render before publication too, so a renderer failure leaves no final STL.
        if render:
            from .previews import generate_previews
            generate_previews(run,config,reloaded)
            manifest['status']='complete'
        else: manifest['status']='geometry_validated'
        temporary.rename(run/'modified.stl')
        write_json(run/'manifest.json',manifest)
        return run
    except Exception as exc:
        manifest.update(status='failed',error=str(exc),error_type=type(exc).__name__)
        write_json(run/'manifest.json',manifest)
        raise
