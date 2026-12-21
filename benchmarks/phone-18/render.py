"""Comparable studio views. Only changes the in-memory background scene."""
import bpy, sys, json
from mathutils import Vector, Matrix
from pathlib import Path

assert bpy.app.background
args=sys.argv[sys.argv.index('--')+1:]
dest=Path(args[0]).resolve()
dest.mkdir(exist_ok=True, parents=True)
spec=json.loads(Path(__file__).with_name('frames.json').read_text())[dest.name]
center=Vector(spec['center'])
up=Vector(spec['up']).normalized()
back=Vector(spec['back']).normalized()
right=back.cross(up)
rot=Matrix([right,back,up]).transposed()
assert abs(rot.determinant()-1.0)<1e-4
h=spec['height']
scene=bpy.context.scene
for obj in scene.objects:
    if obj.type=='LIGHT' or obj.name in spec['hide']:
        obj.hide_render=True
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=9
scene.cycles.max_bounces=8
scene.cycles.transparent_max_bounces=16
scene.cycles.use_denoising=True
scene.cycles.seed=42
scene.render.use_compositing=False
scene.render.use_sequencer=False
scene.render.use_border=False
scene.render.use_freestyle=False
scene.render.use_motion_blur=False
scene.render.film_transparent=True
scene.render.resolution_percentage=85
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.pixel_aspect_x=scene.render.pixel_aspect_y=1
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=-0.35
scene.view_settings.gamma=1
scene.world=bpy.data.worlds.new('Studio')
scene.world.use_nodes=True
bg=scene.world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value=(.68,.74,.83,1)
bg.inputs['Strength'].default_value=.30

def add(data,direction,distance,target):
    ob=bpy.data.objects.new('Studio',data)
    scene.collection.objects.link(ob)
    d=Vector(direction).normalized()
    ob.location=target+(rot@d)*distance*h
    ob.rotation_euler=(rot@(-d).to_track_quat('-Z','Y').to_matrix()).to_euler()
    return ob

for side in [-1,1]:
    for direction,energy,size,sy,color in [
        ((-.85*side,side,1.35),34,1.3,.9,(1,.95,.87)),
        ((1.3*side,.42*side,.2),18,.24,1.5,(.72,.85,1)),
        ((.48*side,side,-.68),8,.74,.18,(.95,.98,1)),
        ((-1.6*side,.24*side,-.15),12,.19,1.35,(1,.97,.9))]:
        light=bpy.data.lights.new('Softbox','AREA')
        light.energy=energy*h*h
        light.color=color
        light.shape='RECTANGLE'
        light.size=size*h
        light.size_y=sy*h
        add(light,direction,1.42,center)
mat=bpy.data.materials.new('Clay')
mat.use_nodes=True
bs=mat.node_tree.nodes['Principled BSDF']
bs.inputs['Base Color'].default_value=(.4,.44,.5,1)
bs.inputs['Roughness'].default_value=.58
views={
 'angle':((.52,1,.16),0,1.14,800,1360),
 'rear':((0,1,0),0,1.11,800,1360),
 'front':((0,-1,0),0,1.11,800,1360),
 'white':((.52,1,.16),0,1.14,800,1360),
 'camera':((.12,1,.22),.345,.555,1100,790),
 'volume':((-1,.17,.03),0,1.10,800,1360), 'side':((1,.17,.03),0,1.10,800,1360),
 'port':((0,-.12,-1),-.483,.57,1100,405),
 'screen':((-.05,-1,.15),.375,.554,1100,705),
}
for key in args[1:] or views:
    d,z,coverage,w,hpx=views[key]
    cam=bpy.data.cameras.new('Orthographic')
    cam.type='ORTHO'
    cam.clip_start=h*.0005
    cam.clip_end=h*15
    cam.ortho_scale=h*coverage
    scene.camera=add(cam,d,4,center+up*(h*z))
    bpy.context.view_layer.material_override=mat if key=='white' else None
    scene.render.resolution_x=w
    scene.render.resolution_y=hpx
    scene.render.filepath=str(dest/(key+'.png'))
    bpy.ops.render.render(write_still=True)
