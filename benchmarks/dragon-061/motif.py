"""Render a swatch of the original glaze base colour, at UV 0..1. No re-painting."""
import bpy, sys
from pathlib import Path
assert bpy.app.background
key=sys.argv[-1]
out=Path(__file__).resolve().parents[2]/'dist/dragon-061'/key
out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
mats = [slot.material for obj in s.objects if obj.type=='MESH' and not obj.hide_render
        for slot in obj.material_slots if slot.material and slot.material.use_nodes]
mat=next(m for m in mats if any(n.type=='TEX_IMAGE' and n.image for n in m.node_tree.nodes))
print('Glaze',mat.name)
for ob in s.objects:ob.hide_render=True
m=mat.copy()
nodes=m.node_tree.nodes
bsdf=next(n for n in nodes if n.type=='BSDF_PRINCIPLED' and n.inputs['Base Color'].is_linked)
output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
emission=nodes.new('ShaderNodeEmission')
links=m.node_tree.links
links.new(bsdf.inputs['Base Color'].links[0].from_socket,emission.inputs['Color'])
links.new(emission.outputs[0],output.inputs['Surface'])
for l in list(output.inputs['Displacement'].links): links.remove(l)
bpy.ops.mesh.primitive_plane_add(size=2,location=(0,0,0))
p=bpy.context.object
p.scale.y=.5
p.data.materials.append(m)
bpy.ops.object.camera_add(location=(0,0,2),rotation=(0,0,0))
cam=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=2
cam.data.sensor_fit='HORIZONTAL'
s.camera=cam
s.render.engine='CYCLES'
s.cycles.samples=3
s.cycles.use_denoising=False
s.render.use_border=s.render.use_compositing=s.render.use_sequencer=False
s.render.resolution_percentage=100
s.render.resolution_x=2400
s.render.resolution_y=1200
s.render.pixel_aspect_x=s.render.pixel_aspect_y=1
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.view_settings.view_transform='Standard'
s.view_settings.look='None'
s.view_settings.exposure=0
s.view_settings.gamma=1
s.render.filepath=str(out/'motif.png')
bpy.ops.render.render(write_still=True)
