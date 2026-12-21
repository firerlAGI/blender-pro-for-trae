"""Matched studio views using equal relative framing. The input .blend is never saved by this script."""
import bpy, math, sys
from mathutils import Vector
from pathlib import Path
assert bpy.app.background
args=sys.argv[sys.argv.index('--')+1:]
k=args[0]
out=Path(__file__).resolve().parents[2]/'dist/dragon-061'/k
out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
import numpy as np
src=np.load(Path(__file__).parent/(k+'.npz'))
verts=np.vstack([src[name] for name in src.files if name.endswith('.v')]) / src['scale']
lo=verts.min(axis=0)
hi=verts.max(axis=0)
origin=Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]))
mm=max(hi-lo)/100
H=(hi[2]-lo[2])/mm
W=max((hi-lo)[:2])/mm
span=max(1.30*W,1.38*H)
print('Rig',origin,mm,H,W,span)
for o in s.objects:
    if o.type=='LIGHT' or (o.type in ('MESH','CURVE','SURFACE','FONT') and o.name+'.v' not in src.files):o.hide_render=True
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
    ob.location=origin+Vector(loc)*mm
    ob.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return ob
def material(name,col,r):
    m=bpy.data.materials.new(name);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*col,1)
    bs.inputs['Roughness'].default_value=r
    return m
for p,e,w,h,c in [((-225,-98,240),1.36,109,216,(1,.955,.887)),((158,-45,98),.29,78,170,(.79,.89,1)),((40,137,214),1.03,175,90,(.91,.96,1)),((-125,44,60),.132,42,143,(1,.93,.85)),((43,-34,-152),.45,154,134,(1,.99,.93))]:
    lamp=bpy.data.lights.new('Silk','AREA')
    lamp.shape='RECTANGLE';lamp.energy=e*(mm/.001)**2
    lamp.size=w*mm;lamp.size_y=h*mm;lamp.color=c
    obj(lamp,p,(0,0,42))
bpy.ops.mesh.primitive_plane_add(size=3000*mm,location=origin+Vector((0,0,-.025*mm)))
floor=bpy.context.object
floor.data.materials.append(material('Paper',(.62,.633,.65),.85))
neutral=material('Clay',(.52,.54,.56),.62)
mid=(0,0,H*.495)
views={
'angle':((.38,-1,.30),mid,span),
'front':((0,-1,0),mid,span),
'back':((0,1,0),mid,span),
'side':((1,0,0),mid,span),
'left':((-1,0,0),mid,span),
'detail':((0,-1,.035),(0,0,H*.50),W*.92),
'rim':((.2,-1,.58),(0,0,H*.876),min(W*.99,H*.82)),
'top':((0,-.001,1),mid,W*1.38),
'base':((.1,-.5,-1),mid,max(W*1.40,H*.98)),
'white':((.38,-1,.30),mid,span)}
if args[1:]==['hero']:
    views['hero']=((-.158,-1,.178),(0,0,H*.49),max(H*1.19,W*1.46))
    s.cycles.samples=22
spin = args[1:] == ['spin']
if spin:
    s.render.use_persistent_data=True
    (out/'spin').mkdir(exist_ok=True)
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.file_format='JPEG'
    s.render.image_settings.quality=92
    s.cycles.samples=6
    s.cycles.max_bounces=4
    views={}
    for i in range(24):
        a=i*math.pi/12
        views['spin/%02d'%i]=((math.sin(a),-math.cos(a),.137),mid,span)
for key in (views if spin else (args[1:] or views)):
    vec,aim,scale=views[key]
    cam=bpy.data.cameras.new('Reference')
    cam.type='ORTHO';cam.ortho_scale=scale*mm;cam.clip_start=.025*mm;cam.clip_end=3000*mm
    s.camera=obj(cam,Vector(aim)+Vector(vec).normalized()*420,aim)
    s.render.resolution_x=750 if spin else 1000
    s.render.resolution_y=648 if spin else 864
    if key=='hero':
        s.render.resolution_x=1056
        s.render.resolution_y=1320
    floor.hide_render=key in ('base','front','back','side','left','detail')
    s.render.film_transparent=floor.hide_render
    bpy.context.view_layer.material_override=neutral if key=='white' else None
    s.render.filepath=str(out/(key+('.jpg' if spin else '.png')))
    bpy.ops.render.render(write_still=True)
