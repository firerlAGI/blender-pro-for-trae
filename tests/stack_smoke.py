import sys, pathlib
import bpy
sys.path.insert(0,str(pathlib.Path.cwd()/'.trae/skills/blender-pro-for-trae/scripts/vendor'))
import apply_stack
for _ in range(2):
    r=apply_stack.run(objects=['Cube'],preset='midpoly',width=.03)
    assert r['objects']['Cube']['stack']==['HS_Bevel','HS_WeightedNormal'],r
    assert r['objects']['Cube']['tris_final']>12
print('STACK_OK')
