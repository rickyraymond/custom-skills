import json
from pathlib import Path
import pytest
import trimesh
from test_configuration import job

def prepare(tmp_path):
    source=tmp_path/'source.stl'; trimesh.creation.box([30,30,10]).export(source)
    data=job(); data['input']['path']=str(source)
    return source,data

def test_export_roundtrip_and_recorded_dimension_override(tmp_path):
    from stl_workflow.pipeline import run_job
    source,data=prepare(tmp_path); original=source.read_bytes()
    run=run_job(data,tmp_path/'runs',run_name='first',overrides={'diameter':8,'thickness':3},render=False)
    result=trimesh.load_mesh(run/'modified.stl')
    assert result.is_volume
    assert result.contains([[3.8,0,4],[4.2,0,4],[0,0,1.8],[0,0,2]]).tolist()==[False,True,True,False]
    config=json.loads((run/'resolved_config.json').read_text())
    assert config['operations'][0]['magnet_diameter_mm']==8
    assert config['operations'][0]['magnet_thickness_mm']==3
    manifest=json.loads((run/'manifest.json').read_text())
    assert manifest['status']=='geometry_validated'
    assert manifest['roundtrip']['valid_solid']
    assert source.read_bytes()==original

def test_existing_run_is_never_overwritten(tmp_path):
    from stl_workflow.pipeline import run_job
    source,data=prepare(tmp_path); folder=tmp_path/'runs'/'existing'; folder.mkdir(parents=True)
    marker=folder/'modified.stl'; marker.write_bytes(b'leave alone')
    with pytest.raises(FileExistsError): run_job(data,folder.parent,run_name='existing',render=False)
    assert marker.read_bytes()==b'leave alone'

def test_failed_operation_has_diagnostics_without_final_stl(tmp_path):
    from stl_workflow.pipeline import run_job
    source,data=prepare(tmp_path); data['operations'][0]['magnet_thickness_mm']=9
    with pytest.raises(ValueError): run_job(data,tmp_path/'runs',run_name='bad',render=False)
    assert not (tmp_path/'runs'/'bad'/'modified.stl').exists()
    manifest=json.loads((tmp_path/'runs'/'bad'/'manifest.json').read_text())
    assert manifest['status']=='failed'

def test_source_hash_mismatch_blocks_execution(tmp_path):
    from stl_workflow.pipeline import run_job
    source,data=prepare(tmp_path); data['input']['sha256']='0'*64
    with pytest.raises(ValueError,match='hash'): run_job(data,tmp_path/'runs',render=False)

def test_run_name_cannot_escape_output_root(tmp_path):
    from stl_workflow.pipeline import run_job
    source,data=prepare(tmp_path)
    with pytest.raises(ValueError): run_job(data,tmp_path/'runs',run_name='../source',render=False)

def test_no_op_cut_publishes_no_final_stl(tmp_path):
    from stl_workflow.pipeline import run_job
    source,data=prepare(tmp_path)
    data['operations']=[dict(id='remote',type='hole',surface_center_mm=[100,0,0],inward_axis_xyz=[0,0,1],radius_mm=2,depth_mm=3)]
    with pytest.raises(ValueError): run_job(data,tmp_path/'runs',run_name='noop',render=False)
    assert not (tmp_path/'runs'/'noop'/'modified.stl').exists()
