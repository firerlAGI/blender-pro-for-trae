"""Measure the two separate deck meshes in the B sample, irrespective of camera."""
import bpy
import json
import hashlib
from pathlib import Path

base=Path(__file__).resolve().parent
assert bpy.app.background
sha=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
assert sha==json.loads((base/'parts.json').read_text())['B']['sha256']
decks={}
for ob in bpy.context.scene.objects:
    if not ob.name.startswith('Boardwalk_'):continue
    # Generator saved each of the two rails in path order, top then bottom.
    vertices=[ob.matrix_world @ v.co for v in ob.data.vertices]
    n=len(vertices)//4
    assert n>1 and n*4==len(vertices)
    path=[]
    for i in range(n):
        a,b=vertices[i],vertices[i+n]
        assert 4.1 < (a-b).length < 5.1
        path.append((a+b)/2)
    decks[ob.name]=round(sum((p-q).length for p,q in zip(path,path[1:])),2)
assert len(decks)==2
print(decks)
(base/'walk.json').write_text(json.dumps(decks,indent=2)+'\n')
