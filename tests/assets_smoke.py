"""Use a fresh Blender background process. Never save or edit the library."""
from pathlib import Path
import bpy, sys, runpy

assert bpy.app.background and not bpy.data.filepath
root = Path(__file__).resolve().parents[1]
args = sys.argv[sys.argv.index('--')+1:]
index = Path(args[0])
api = runpy.run_path(str(Path(args[1]) if len(args)>1 else root/'.trae/skills/blender-pro-for-trae/scripts/assets.py'))
assert any('chair' in row['id'] for row in api['search'](index, '家具 椅子'))
assert api['search'](index, 'pbr/Wood049')[0]['kind']=='material'
scene = bpy.context.scene
world = scene.world
before = set(scene.objects)
scene.cursor.location=(3,2,1)
for key in ['furniture-kit/chair','nature-kit/tree-oak','food-kit/apple','factory-kit/robot-arm-a']:
    row=api['insert'](index,key,scale=2)
    obj=scene.objects[row['object']]
    assert tuple(obj.location)==(3,2,1) and obj.instance_collection and obj.scale.x==2
    assert any(o.type=='MESH' for o in obj.instance_collection.all_objects)
    print(key,obj.name,row['size'])
assert before.issubset(set(scene.objects)) and len(scene.objects)==len(before)+4
for key in ['pbr/Wood049','pbr/Metal034','hdri/venice_sunset']:
    row=api['insert'](index,key)
    a=getattr(bpy.data,row['kind']+'s')[row['name']]
    assert a.use_fake_user and not row['assigned'] and scene.world==world
    tex=[n.image for n in a.node_tree.nodes if n.type in ('TEX_IMAGE','TEX_ENVIRONMENT')]
    assert tex and all(i.packed_file and i.size[0]>=1024 for i in tex)
    print(key,len(tex))
print('ASSETS_OK')
