"""Simple command line interface; every dimensional override is recorded."""
import argparse
import json
from pathlib import Path
import sys
from .configuration import read_config
from .inspection import load_mesh,inspect_mesh,require_solid,sha256
from .pipeline import run_job,write_json


def main(argv=None):
    parser=argparse.ArgumentParser(description='Inspect and modify existing STL geometry without overwriting sources.')
    sub=parser.add_subparsers(dest='command',required=True)
    for command in ('inspect','validate'):
        p=sub.add_parser(command); p.add_argument('--input',required=True); p.add_argument('--units',choices=['mm'],required=True)
        p.add_argument('--report');
        if command=='inspect': p.add_argument('--preview-dir'); p.add_argument('--blender')
    p=sub.add_parser('validate-config'); p.add_argument('--config',required=True)
    p=sub.add_parser('candidates'); p.add_argument('--config',required=True); p.add_argument('--output-dir',required=True)
    p=sub.add_parser('modify'); p.add_argument('--config',required=True); p.add_argument('--output-dir',default='runs'); p.add_argument('--run-name')
    for field in ('diameter','thickness','diameter-clearance','depth-clearance','min-wall','min-floor'):
        p.add_argument('--'+field,type=float)
    p.add_argument('--no-previews',action='store_true',help='Validate geometry and export without images; manifest records geometry_validated')
    args=parser.parse_args(argv)
    try:
        if args.command in ('inspect','validate'):
            mesh=load_mesh(args.input); report=inspect_mesh(mesh)
            report.update(source=str(Path(args.input).resolve()),sha256=sha256(args.input),units='mm')
            if args.command=='validate': require_solid(mesh)
            if args.report: write_json(args.report,report)
            if args.command=='inspect' and args.preview_dir:
                from .previews import inspect_previews
                inspect_previews(args.input,args.preview_dir,args.blender)
            print(json.dumps(report,indent=2)); return 0
        config=read_config(args.config)
        if args.command=='validate-config': print(json.dumps(config,indent=2)); return 0
        if args.command=='candidates':
            from .previews import candidate_previews
            candidate_previews(config,args.output_dir); print(str(Path(args.output_dir).resolve())); return 0
        overrides={name:getattr(args,name) for name in ('diameter','thickness','diameter_clearance','depth_clearance','min_wall','min_floor')}
        run=run_job(config,args.output_dir,run_name=args.run_name,overrides=overrides,render=not args.no_previews)
        print(str(run)); return 0
    except (ValueError,OSError,RuntimeError,KeyError) as exc:
        print(f'ERROR: {exc}',file=sys.stderr); return 2


if __name__=='__main__': raise SystemExit(main())
