import numpy as np
import pytest
import trimesh

@pytest.mark.parametrize('axis',[[0,0,-1],[0,0,1],[1,0,0],[.707,.707,0]])
def test_every_camera_basis_is_finite_orthonormal_for_common_pocket_axes(axis):
    from stl_workflow.previews import views_for
    views=views_for(trimesh.creation.box([20,20,20]),{'render':{'mount_inward_axis_xyz':axis}})
    for view in views:
        basis=np.array([view['horizontal'],view['vertical'],view['direction']])
        assert np.isfinite(basis).all()
        assert np.allclose(basis@basis.T,np.eye(3),atol=1e-7)


@pytest.mark.parametrize('axis',[[0,0,-1],[.707,.707,0]])
def test_camera_scale_keeps_entire_part_inside_frame(axis):
    from stl_workflow.previews import views_for
    mesh=trimesh.creation.box([30,30,10])
    for view in views_for(mesh,{'render':{'mount_inward_axis_xyz':axis}}):
        centered=mesh.vertices-np.asarray(view['center'])
        projection=centered@np.array([view['horizontal'],view['vertical']]).T
        assert np.max(np.abs(projection))<view['scale']/2*.99
