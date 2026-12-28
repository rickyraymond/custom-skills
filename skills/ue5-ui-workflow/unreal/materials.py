"""Create-only UE 5.6 UI materials. Run from the host's Python commandlet."""
import unreal as u

def author(folder):
    assets = u.EditorAssetLibrary
    lib = u.MaterialEditingLibrary
    assets.make_directory(folder)
    for name, axis, edge in [('M_UI_Shade', 'R', 0.95), ('M_UI_Footer', 'G', 0.75)]:
        path = folder + '/' + name
        if assets.does_asset_exist(path):
            u.log('UI preserve ' + path)
            continue
        mat = u.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, u.Material, u.MaterialFactoryNew())
        assert mat, path
        mat.set_editor_property('material_domain', u.MaterialDomain.MD_UI)
        mat.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT)

        def node(cls, x, y, **props):
            obj = lib.create_material_expression(mat, cls, x, y)
            for prop, value in props.items():
                obj.set_editor_property(prop, value)
            return obj

        tint = node(u.MaterialExpressionVectorParameter, -350, -300,
                    parameter_name='Ink', default_value=u.LinearColor(.003, .014, .021, 1))
        alpha = node(u.MaterialExpressionScalarParameter, -520, 220,
                     parameter_name='Strength', default_value=edge)
        uv = node(u.MaterialExpressionTextureCoordinate, -1160, 0)
        mask = node(u.MaterialExpressionComponentMask, -960, 0, r=axis=='R', g=axis=='G', b=False, a=False)
        assert lib.connect_material_expressions(uv, '', mask, '')
        if axis == 'R':
            reverse = node(u.MaterialExpressionOneMinus, -760, 0)
            assert lib.connect_material_expressions(mask, '', reverse, '')
            mask = reverse
        fade = node(u.MaterialExpressionPower, -540, 0, const_exponent=1.35 if axis=='R' else 4.)
        mul = node(u.MaterialExpressionMultiply, -240, 80)
        assert lib.connect_material_expressions(mask, '', fade, 'Base')
        assert lib.connect_material_expressions(fade, '', mul, 'A')
        assert lib.connect_material_expressions(alpha, '', mul, 'B')
        assert lib.connect_material_property(tint, '', u.MaterialProperty.MP_EMISSIVE_COLOR)
        assert lib.connect_material_property(mul, '', u.MaterialProperty.MP_OPACITY)
        lib.recompile_material(mat)
        assert assets.save_loaded_asset(mat, False)
        u.log('UI created ' + path)
