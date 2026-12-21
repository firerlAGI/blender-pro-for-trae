"""Neutral presentation of saved towers. Only overwrites render settings in memory."""
from pathlib import Path
import sys,argparse,math
import bpy
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument('dest',type=Path)
parser.add_argument('zmin',type=float)
parser.add_argument('zmax',type=float)
parser.add_argument('--xy',type=float,nargs=2,default=(0,0))
parser.add_argument('--height',type=int,default=1720)
parser.add_argument('--samples',type=int,default=10)
parser.add_argument('--background-objects',nargs='*',default=[])
parser.add_argument('--views',nargs='+',default=['front','angle','white'])
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
assert bpy.app.background and args.zmax>args.zmin
scene = bpy.context.scene
args.dest.mkdir(exist_ok=True,parents=True)
height = args.zmax-args.zmin
center = Vector((*args.xy,(args.zmin+args.zmax)/2))
for ob in scene.objects:
    if ob.type=='LIGHT' or ob.name in args.background_objects:
        ob.hide_render=True
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=args.samples
scene.cycles.max_bounces=6
scene.cycles.transparent_max_bounces=12
scene.cycles.use_denoising=True
scene.cycles.seed=42
scene.render.use_compositing=False
scene.render.use_sequencer=False
scene.render.use_border=False
scene.render.use_freestyle=False
scene.render.use_motion_blur=False
scene.render.film_transparent=True
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.pixel_aspect_x=scene.render.pixel_aspect_y=1
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=-1.65
scene.view_settings.gamma=1
scene.world=bpy.data.worlds.new('Uniform studio')
scene.world.use_nodes=True
bg=scene.world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value=(.53,.64,.82,1)
bg.inputs['Strength'].default_value=.62
def add(data,loc,target):
    obj=bpy.data.objects.new('Compare',data)
    scene.collection.objects.link(obj)
    obj.location=loc
    obj.rotation_euler=(target-loc).to_track_quat('-Z','Y').to_euler()
    return obj

for direction,energy,size,color in [
    ((-1,-1.5,1.4),135,1.05,(1,.93,.83)),
    ((1.4,-.65,.2),38,.84,(.64,.80,1)),
    ((.5,1.2,.9),180,.74,(.75,.83,1))]:
    data=bpy.data.lights.new('Panel','AREA')
    data.energy=energy*height**2
    data.color=color
    data.size=size*height
    add(data,center+Vector(direction)*height,center)
mat=bpy.data.materials.new('Neutral clay')
mat.use_nodes=True
shader=mat.node_tree.nodes.get('Principled BSDF')
shader.inputs['Base Color'].default_value=(.47,.49,.51,1)
shader.inputs['Roughness'].default_value=.6
for name in args.views:
    direction,mid,coverage,width={
       'front':((0,-1,0),.5,1.10,.40),
       'angle':((.75,-1,.095),.5,1.10,.40),
       'white':((.75,-1,.095),.5,1.10,.40),
       'side':((1,0,0),.5,1.10,.40),
       'top':((.75,-1,.48),.715,.30,.95),
       'waist':((.75,-1,.02),.415,.29,.95),
       'base':((.75,-1,.38),.10,.34,.95)
    }[name]
    focus=center+Vector((0,0,(mid-.5)*height))
    view=Vector(direction).normalized()
    cam=bpy.data.cameras.new('Comparison')
    cam.type='ORTHO'
    cam.clip_start=height*.001
    cam.clip_end=height*15
    cam.ortho_scale=height*coverage
    scene.camera=add(cam,focus+view*(height*4),focus)
    bpy.context.view_layer.material_override=mat if name=='white' else None
    scene.render.resolution_y=args.height
    scene.render.resolution_x=round(width*args.height)
    scene.render.filepath=str((args.dest/(name+'.png')).resolve())
    bpy.ops.render.render(write_still=True)
