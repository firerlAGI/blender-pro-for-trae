"""Read only. Evaluate meshes at world scale in millimetres, in a separate Blender process."""
import bpy,sys,numpy as np, json,hashlib
from pathlib import Path
assert bpy.app.background
here=Path(__file__).resolve().parent
key=sys.argv[-1]
scene=bpy.context.scene
graph=bpy.context.evaluated_depsgraph_get()
scale=1000*scene.unit_settings.scale_length
result={}
for ob in scene.objects:
    if ob.type not in ('MESH','CURVE','FONT','SURFACE') or ob.hide_render:continue
    if any(s in ob.name.casefold() for s in ['ground','floor','plinth','pedestal','展台','台面','环境','studio_floor','studio_back','backdrop','ground plane','cyclorama','studio floor','studio_cyc','无缝背景','摄影棚','地面','背景','幕布','地板','studio ground']): continue
    if ob.name in {'背景_无缝幕布','StudioBackdrop','Backdrop','Ground','Floor','Studio Floor'}:continue
    ev=ob.evaluated_get(graph)
    m=ev.to_mesh()
    m.calc_loop_triangles()
    if m.loop_triangles:
        verts=np.array([tuple(ev.matrix_world@v.co) for v in m.vertices],float)*scale
        faces=np.array([tuple(f.vertices) for f in m.loop_triangles],int)
        result[ob.name+'.v']=verts
        result[ob.name+'.f']=faces
        print(ob.name,len(verts),len(faces),np.round(verts.min(0),4),np.round(verts.max(0),4),[s.material.name for s in ob.material_slots if s.material])
    ev.to_mesh_clear()
print('Units',scene.unit_settings.system,scale,'mm/BU')
np.savez_compressed(here/(key+'.npz'),**result,scale=scale,sha=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest())
