import sys,bpy
from pathlib import Path
out=Path(__file__).resolve().parents[2]/'dist/phone-fit'
sc=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:]
sc.render.resolution_percentage=int(args[0])
sc.cycles.samples=int(args[1])
for key in args[2:]:
    sc.camera=bpy.data.objects[key]
    sc.render.resolution_x,sc.render.resolution_y=sc.camera['size']
    sc.render.image_settings.file_format='PNG'
    sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
