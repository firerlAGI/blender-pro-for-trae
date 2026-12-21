"""Run in Blender with --background --factory-startup. No file writes."""
import sys
from pathlib import Path
import bpy, bmesh

assert bpy.app.background
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.trae/skills/blender-pro-for-trae/scripts/vendor'))
import lathe_mesh, camera_frame, build_pbr_material
mesh = bpy.data.meshes.new('TestCup')
verts, faces = lathe_mesh.lathe_mesh([(0,0), (.03,0), (.04,.09), (.036,.09), (.026,.005), (0,.005)], 64)
mesh.from_pydata(verts, [], faces)
assert not mesh.validate()
bm = bmesh.new()
bm.from_mesh(mesh)
assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
assert bm.calc_volume(signed=True)>0
bm.free()
ob = bpy.data.objects.new('TestCup',mesh)
bpy.context.collection.objects.link(ob)
bpy.context.view_layer.update()
old = bpy.context.scene.camera
fit = camera_frame.run(objects=[ob.name],create='ArtCheck',projection='ORTHO',vertices=True)
assert fit['pass'] and fit['fill']>.95 and old == bpy.context.scene.camera, fit
assert camera_frame.run(objects=[ob.name],camera='ArtCheck',vertices=True)['pass']
bpy.data.cameras[bpy.data.objects['ArtCheck'].data.name].ortho_scale *= .5
assert not camera_frame.run(objects=[ob.name],camera='ArtCheck',vertices=True)['pass']
for preset in ('paint','copper','glass'):
    res = build_pbr_material.run(objects=[ob.name],name='Probe_'+preset,preset=preset)
    assert res['ok'] and ob.active_material.name == res['material']
    node = next(n for n in ob.active_material.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    assert node.inputs[{'paint':'Coat Weight','copper':'Metallic','glass':'Transmission Weight'}[preset]].default_value == 1
print('ART_OK', bpy.app.version_string)
