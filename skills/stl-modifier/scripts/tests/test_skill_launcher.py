"""Observable behavior of the new self-contained skill entry point."""
import json,os,subprocess,sys
from pathlib import Path
import trimesh

SKILL=Path(__file__).resolve().parents[2]
ENTRY=SKILL/'scripts'/'stl.py'

def run(args,cwd):
    env=os.environ.copy(); env.pop('PYTHONPATH',None)
    return subprocess.run([sys.executable,str(ENTRY),*args],cwd=cwd,env=env,capture_output=True,text=True)

def test_doctor_works_without_prior_task_pythonpath(tmp_path):
    result=run(['doctor'],tmp_path)
    assert result.returncode==0,result.stderr
    data=json.loads(result.stdout)
    assert data['geometry_ready'] is True
    assert data['libraries']['manifold3d']=='3.5.4'

def test_inspect_runs_from_unrelated_working_directory(tmp_path):
    source=tmp_path/'block.stl'; trimesh.creation.box([30,30,10]).export(source)
    original=source.read_bytes()
    result=run(['inspect','--input',str(source),'--units','mm'],tmp_path)
    assert result.returncode==0,result.stderr
    report=json.loads(result.stdout)
    assert report['dimensions_mm']==[30,30,10]
    assert report['valid_solid'] is True
    assert source.read_bytes()==original

def test_missing_input_fails_cleanly_without_creating_outputs(tmp_path):
    result=run(['validate','--input',str(tmp_path/'missing.stl'),'--units','mm'],tmp_path)
    assert result.returncode==2
    assert 'ERROR:' in result.stderr
    assert not list(tmp_path.iterdir())
