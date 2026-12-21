"""Matched studio views in mm. The input .blend is never saved by this script."""
import bpy, math, sys
from mathutils import Vector
from pathlib import Path
assert bpy.app.background
args=sys.argv[sys.argv.index('--')+1:]
k=args[0]
out=Path(__file__).resolve().parents[2]/'dist/cup-061'/k
out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
mm=.001/s.unit_settings.scale_length
for o in s.objects:
    if o.type=='LIGHT' or o.name in ('Backdrop','Ground','Floor','Studio Floor'):o.hide_render=True
s.render.engine='CYCLES'
s.cycles.samples=14
s.cycles.use_denoising=True
s.cycles.max_bounces=6
s.cycles.seed=443
s.render.resolution_percentage=100
s.render.pixel_aspect_x=s.render.pixel_aspect_y=1
s.render.use_compositing=s.render.use_sequencer=s.render.use_border=False
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.film_transparent=False
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=-.2
s.view_settings.gamma=1
s.world=bpy.data.worlds.new('Pale studio')
s.world.use_nodes=True
bg=s.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.75,.83,.98,1)
bg.inputs[1].default_value=.36
def obj(data,loc,aim):
    ob=bpy.data.objects.new('Studio',data)
    s.collection.objects.link(ob)
    ob.location=Vector(loc)*mm
    ob.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return ob
def material(name,col,r):
    m=bpy.data.materials.new(name);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*col,1)
    bs.inputs['Roughness'].default_value=r
    return m
for p,e,w,h,c in [((-150,-165,230),1.16,122,230,(1,.955,.887)),((158,-45,98),.29,78,170,(.79,.89,1)),((40,137,214),1.03,175,90,(.91,.96,1)),((-125,44,60),.132,42,143,(1,.93,.85)),((43,-34,-152),.45,154,134,(1,.99,.93))]:
    lamp=bpy.data.lights.new('Silk','AREA')
    lamp.shape='RECTANGLE';lamp.energy=e*(mm/.001)**2
    lamp.size=w*mm;lamp.size_y=h*mm;lamp.color=c
    obj(lamp,p,(0,0,42))
bpy.ops.mesh.primitive_plane_add(size=3000*mm,location=(0,0,-.025*mm))
floor=bpy.context.object
floor.data.materials.append(material('Paper',(.62,.633,.65),.85))
neutral=material('Clay',(.52,.54,.56),.62)
views={
'angle':((-.46,-1,.46),(19,0,45),165),
'front':((0,-1,.014),(21,0,46),165),
'top':((0,-.001,1),(21,0,45),165),
'white':((-.46,-1,.46),(19,0,45),165),
'back':((.72,1,.24),(16,0,46),165),
'base':((.15,-.84,-1.05),(20,0,44),165),
'rim':((.26,-1,.63),(1,0,82),106),
'joint':((.28,-1,.10),(55,0,26),68)}
for key in args[1:] or views:
    vec,aim,scale=views[key]
    cam=bpy.data.cameras.new('Reference')
    cam.type='ORTHO';cam.ortho_scale=scale*mm;cam.clip_start=.025*mm;cam.clip_end=3000*mm
    s.camera=obj(cam,Vector(aim)+Vector(vec).normalized()*420,aim)
    s.render.resolution_x=1000
    s.render.resolution_y=864
    floor.hide_render=key=='base'
    s.render.film_transparent=key=='base'
    bpy.context.view_layer.material_override=neutral if key=='white' else None
    s.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
