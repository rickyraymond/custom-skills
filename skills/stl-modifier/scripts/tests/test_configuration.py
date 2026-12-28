import copy
import pytest

def job():
    return {'schema_version':1,'input':{'path':'source.stl','units':'mm'},
            'operations':[{'id':'p','type':'magnet_pocket','surface_center_mm':[0,0,5],
             'inward_axis_xyz':[0,0,-1],'magnet_diameter_mm':6,'magnet_thickness_mm':2,
             'diameter_clearance_mm':.2,'depth_clearance_mm':.1,'min_wall_mm':2,'min_floor_mm':2}]}

@pytest.mark.parametrize('field,value',[
 ('magnet_diameter_mm',-1),('magnet_thickness_mm',float('nan')),
 ('magnet_diameter_mm',True),('surface_center_mm',None),
 ('inward_axis_xyz',[0,0,0]),('min_floor_mm',-2),
 ('diameter_clearance_mm',float('inf')),('typo_depth',4),
])
def test_invalid_geometry_configuration_is_rejected(field,value):
    from stl_workflow.configuration import validate_config
    data=job(); data['operations'][0][field]=value
    with pytest.raises(ValueError): validate_config(data)

def test_valid_config_is_resolved_without_mutating_input():
    from stl_workflow.configuration import validate_config
    data=job(); result=validate_config(data)
    assert result['operations'][0]['segments']>=128
    assert 'segments' not in data['operations'][0]


@pytest.mark.parametrize('field,value',[('input',None),('render',[]),('validation',None),('operations',[{'id':'x','type':[]}])])
def test_malformed_nested_types_raise_readable_validation_error(field,value):
    from stl_workflow.configuration import validate_config
    data=job(); data[field]=value
    with pytest.raises(ValueError): validate_config(data)
