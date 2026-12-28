"""Portable skill entry point. No dependency on the original task directory."""
from pathlib import Path
import importlib
import importlib.metadata
import json
import os
import platform
import shutil
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
VENDOR=HERE/'_vendor'


def enable_vendor():
    metadata=VENDOR/'runtime.json'
    if not metadata.is_file(): return False
    data=json.loads(metadata.read_text())
    compatible=(data['python']==list(sys.version_info[:2]) and data['platform']==sys.platform
                and data['machine'].lower()==platform.machine().lower())
    if compatible: sys.path.insert(0,str(VENDOR))
    return compatible


def doctor():
    libraries={}; missing={}
    for module,distribution in [('numpy','numpy'),('scipy','scipy'),('trimesh','trimesh'),
                                ('manifold3d','manifold3d'),('rtree','rtree'),('matplotlib','matplotlib'),('PIL','Pillow')]:
        try:
            importlib.import_module(module)
            libraries[distribution]=importlib.metadata.version(distribution)
        except (ImportError,OSError) as exc: missing[distribution]=str(exc)
    blender=[]
    on_path=shutil.which('blender')
    if on_path: blender.append(on_path)
    if sys.platform=='win32':
        program_files=Path(os.environ.get('ProgramFiles','C:/Program Files'))
        blender.extend(str(p) for p in sorted((program_files/'Blender Foundation').glob('Blender*/blender.exe'),reverse=True))
    return dict(geometry_ready=not missing,python_executable=sys.executable,python_version=platform.python_version(),
                skill_directory=str(HERE.parent),vendor_enabled=str(VENDOR) in sys.path,
                libraries=libraries,missing_libraries=missing,blender_executables=list(dict.fromkeys(blender)))


def main(argv=None):
    enable_vendor()
    args=list(sys.argv[1:] if argv is None else argv)
    if args==['doctor']:
        report=doctor(); print(json.dumps(report,indent=2)); return 0 if report['geometry_ready'] else 2
    try:
        from stl_workflow.cli import main as geometry_main
        return geometry_main(args)
    except (ImportError,OSError) as exc:
        print(f'ERROR: Geometry runtime unavailable: {exc}. Run this script with doctor and read references/runtime.md.',file=sys.stderr)
        return 2


if __name__=='__main__': raise SystemExit(main())
