"""Real Boolean fixtures; expected dimensions/containment are independent literals."""
import copy
import numpy as np
import pytest
import trimesh


def pocket(**kw):
    data = dict(id='p', type='magnet_pocket', surface_center_mm=[0,0,6],
                inward_axis_xyz=[0,0,-1], magnet_diameter_mm=6,
                magnet_thickness_mm=4, diameter_clearance_mm=0,
                depth_clearance_mm=0, min_wall_mm=2, min_floor_mm=2,
                mouth_overlap_mm=.05, segments=128)
    data.update(kw)
    return data


def test_pocket_has_requested_depth_not_depth_plus_mouth_overlap():
    from stl_workflow.operations import apply_operation
    box=trimesh.creation.box([30,30,12])
    result, report=apply_operation(box,pocket(),source=box)
    assert result.is_volume
    assert result.contains([[0,0,1.99],[0,0,2.01],[3.1,0,4]]).tolist()==[True,False,True]
    assert abs(box.volume-result.volume-113.051)<.03
    assert report['cavity_depth_mm']==4
    assert box.contains([[0,0,5]]).tolist()==[True]


def test_arbitrary_axis_places_mouth_on_surface():
    from stl_workflow.operations import apply_operation
    box=trimesh.creation.box([12,30,30])
    result,_=apply_operation(box,pocket(surface_center_mm=[6,0,0],inward_axis_xyz=[-7,0,0]),source=box)
    assert result.contains([[1.99,0,0],[2.01,0,0],[4,3.1,0]]).tolist()==[True,False,True]
    assert np.allclose(result.bounds,box.bounds)


@pytest.mark.parametrize('kw,reason',[
    ({'magnet_thickness_mm':11},'floor'),
    ({'magnet_diameter_mm':28},'wall'),
    ({'surface_center_mm':[0,0,20]},'mouth'),
])
def test_inadequate_material_or_misplaced_mouth_is_rejected(kw,reason):
    from stl_workflow.operations import apply_operation
    from stl_workflow.geometry import GeometryError
    box=trimesh.creation.box([30,30,12])
    with pytest.raises(GeometryError,match=reason):
        apply_operation(box,pocket(**kw),source=box)


def test_existing_through_bore_must_be_filled_for_full_floor():
    from stl_workflow.operations import apply_operation
    from stl_workflow.geometry import boolean, cylinder, GeometryError
    box=trimesh.creation.box([30,30,12])
    bore=cylinder([0,0,7],[0,0,-1],1.5,15,segments=128)
    original=boolean('difference',[box,bore])
    with pytest.raises(GeometryError,match='floor'):
        apply_operation(original,pocket(),source=original)
    filled,_=apply_operation(original,dict(id='fill',type='union_cylinder',surface_center_mm=[0,0,6],inward_axis_xyz=[0,0,-1],radius_mm=1.7,depth_mm=12,segments=128),source=original)
    result,_=apply_operation(filled,pocket(),source=original)
    assert result.contains([[0,0,1.9],[0,0,2.1],[0,0,-5]]).tolist()==[True,False,True]


def test_nonmanifold_input_is_rejected():
    from stl_workflow.inspection import require_solid
    from stl_workflow.geometry import GeometryError
    box=trimesh.creation.box([10,10,10]); box.update_faces(np.arange(len(box.faces))!=0)
    with pytest.raises(GeometryError): require_solid(box)


def test_exact_weld_preserves_nearby_distinct_points():
    from stl_workflow.inspection import exact_weld
    mesh=trimesh.Trimesh(vertices=[[0,0,0],[1e-10,0,0],[0,1,0]],faces=[[0,1,2]],process=False)
    assert len(exact_weld(mesh).vertices)==3


def test_disconnected_union_is_rejected():
    from stl_workflow.operations import apply_operation
    from stl_workflow.geometry import GeometryError
    box=trimesh.creation.box([30,30,12])
    with pytest.raises(GeometryError):
        apply_operation(box,dict(id='bad',type='union_cylinder',surface_center_mm=[100,0,0],inward_axis_xyz=[0,0,1],radius_mm=2,depth_mm=3,segments=128),source=box)


def test_copy_region_fills_only_clipped_target_not_entire_donor():
    from stl_workflow.operations import apply_operation
    from stl_workflow.geometry import boolean,cylinder
    source=trimesh.creation.box([30,30,30])
    source=boolean('difference',[source,cylinder([0,-16,5],[0,1,0],2,32,segments=128)])
    result,report=apply_operation(source,dict(id='copy',type='union_copy_region',
        donor_box_center_mm=[0,0,-5],donor_box_extents_mm=[30,30,6],
        translation_mm=[0,0,10],surface_center_mm=[0,-15,5],inward_axis_xyz=[0,1,0],
        radius_mm=2.2,depth_mm=30,segments=128),source=source)
    assert result.contains([[0,0,5]]).tolist()==[True]
    assert np.allclose(result.bounds,[-np.ones(3)*15,np.ones(3)*15])
    assert report['added_volume_mm3']>300


def test_explicit_kernel_tolerance_is_recorded_and_preserves_dimensions():
    from stl_workflow.operations import apply_operation
    box=trimesh.creation.box([30,30,12])
    result,report=apply_operation(box,pocket(kernel_tolerance_mm=.00001),source=box)
    assert np.allclose(result.bounds,[[-15,-15,-6],[15,15,6]],atol=1e-5)
    assert report['kernel_tolerance_mm']==.00001


def test_final_cavity_validation_rejects_new_floor_breakthrough():
    from stl_workflow.operations import apply_operation,validate_cavities
    from stl_workflow.geometry import boolean,cylinder,GeometryError
    box=trimesh.creation.box([30,30,12]); op=pocket()
    result,_=apply_operation(box,op,source=box)
    broken=boolean('difference',[result,cylinder([0,0,1],[0,0,-1],1,10,segments=128)])
    with pytest.raises(GeometryError,match='floor'):
        validate_cavities(broken,[op])


def test_final_cavity_validation_rejects_refilled_pocket():
    from stl_workflow.operations import apply_operation,validate_cavities
    from stl_workflow.geometry import GeometryError
    box=trimesh.creation.box([30,30,12]); op=pocket()
    cut,_=apply_operation(box,op,source=box)
    filled,_=apply_operation(cut,dict(id='oops',type='union_cylinder',surface_center_mm=[0,0,6],inward_axis_xyz=[0,0,-1],radius_mm=3,depth_mm=4,segments=128),source=box)
    with pytest.raises(GeometryError,match='void'):
        validate_cavities(filled,[op])
