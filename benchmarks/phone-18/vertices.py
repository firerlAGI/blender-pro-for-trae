"""Measure evaluated vertices in a phone-local basis, retaining world scale."""
import bpy, json, sys
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np

assert bpy.app.background
args=sys.argv[sys.argv.index('--')+1:]
spec=json.loads(Path(__file__).with_name('frames.json').read_text())[args[0]]
up=Vector(spec['up']).normalized()
back=Vector(spec['back']).normalized()
right=back.cross(up)
rot=Matrix([right,back,up])
scale=spec['mm_per_unit']
graph=bpy.context.evaluated_depsgraph_get()
boxes={}
for o in bpy.context.scene.objects:
    if o.type not in ('MESH','CURVE','SURFACE','FONT') or o.hide_render or o.name in spec['hide']: continue
    e=o.evaluated_get(graph)
    m=e.to_mesh()
    if len(m.vertices):
        xyz=np.empty(len(m.vertices)*3,dtype=np.float32)
        m.vertices.foreach_get('co',xyz)
        mat=np.array(rot.to_4x4() @ Matrix.Translation(-Vector(spec['center'])) @ e.matrix_world)
        pts=(np.einsum('nj,ij->ni', xyz.reshape(-1,3),mat[:3,:3])+mat[:3,3])*scale
        assert np.isfinite(pts).all(),o.name
        a,b=pts.min(axis=0),pts.max(axis=0)
        boxes[o.name]=dict(min=a.round(5).tolist(),max=b.round(5).tolist(),size=(b-a).round(5).tolist(),center=((a+b)/2).round(5).tolist())
    e.to_mesh_clear()
Path(args[1]).write_text(json.dumps(boxes,ensure_ascii=False,indent=1))
