"""Read-only studio views. Normalize to plaza length, not city bounding box."""
import bpy, json, sys, math
from pathlib import Path
from mathutils import Vector, Matrix
assert bpy.app.background
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]).resolve()
out.mkdir(parents=True,exist_ok=True)
spec=json.loads(Path(__file__).with_name('frames.json').read_text())[out.name]
origin=Vector(spec['center'])
length=spec['length']
rot=Matrix.Rotation(math.radians(spec.get('north_degrees',0)),3,'Z')
sc=bpy.context.scene
for o in sc.objects:
    if o.type=='LIGHT' or o.name in spec.get('hide',[]):
        o.hide_render=True
sc.render.engine='CYCLES'
sc.cycles.device='CPU'
sc.cycles.samples=10
sc.cycles.max_bounces=4
sc.cycles.transparent_max_bounces=8
sc.cycles.use_denoising=True
sc.cycles.seed=42
sc.render.use_compositing=False
sc.render.use_sequencer=False
sc.render.use_border=False
sc.render.use_freestyle=False
sc.render.use_motion_blur=False
sc.render.film_transparent=True
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGBA'
sc.render.pixel_aspect_x=sc.render.pixel_aspect_y=1
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=-0.35
sc.view_settings.gamma=1
sc.world=bpy.data.worlds.new('Daylight')
sc.world.use_nodes=True
bg=sc.world.node_tree.nodes['Background']
bg.inputs[0].default_value=(.65,.78,1,1)
bg.inputs[1].default_value=.83

def place(data,delta,aim):
    ob=bpy.data.objects.new('Review',data)
    sc.collection.objects.link(ob)
    ob.location=aim+rot@Vector(delta)*length
    ob.rotation_euler=(rot@(-Vector(delta)).to_track_quat('-Z','Y').to_matrix()).to_euler()
    return ob

sun=bpy.data.lights.new('Day','SUN')
sun.energy=3.6
sun.angle=.16
sun.color=(1,.915,.78)
place(sun,(-.88,-.46,1.7),origin)
mat=bpy.data.materials.new('Neutral')
mat.use_nodes=True
mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.44,.48,.5,1)
# Camera position in units of plaza length relative to aim. Due north is +Y.
views={
    'angle':((1.48,-2.8,3.45),(0,-.13,.08),2.08,1260,1150),
    'plan':((0,0,4),(0,-.22,0),1.92,960,1320),
    'axis':((0,3.6,1.58),(0,-.26,.145),1.34,1180,1060),
    'core':((.015,-1.65,3),(0,-.03,0),1.08,960,1280),
    'walk':((0,.39,.12),(0,-.24,.06),.70,1320,870),
    'white':((1.48,-2.8,3.45),(0,-.13,.08),2.08,1260,1150)
}
for name in args[1:] or views:
    delta,mid,coverage,w,h=views[name]
    target=origin+rot@Vector(mid)*length
    cam=bpy.data.cameras.new('View')
    cam.type='ORTHO'
    cam.ortho_scale=length*coverage
    if name=='walk':
        cam.type='PERSP'
        cam.lens=24
    cam.clip_start=.00005*length
    cam.clip_end=20*length
    sc.camera=place(cam,delta,target)
    if name=='plan':
        # At the vertical pole tracking has no unique roll. Pin image up to north.
        sc.camera.rotation_euler=rot.to_euler()
    bpy.context.view_layer.material_override=mat if name=='white' else None
    sc.render.resolution_x=w
    sc.render.resolution_y=h
    sc.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
