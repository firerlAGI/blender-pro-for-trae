"""Check relative positions and proportions in the two archived scenes."""
from pathlib import Path
import json,sys,hashlib
import bpy
from mathutils import Vector

assert bpy.app.background
here=Path(__file__).resolve().parent
group=sys.argv[-1]
scene=bpy.context.scene
graph=bpy.context.evaluated_depsgraph_get()
spec=json.loads((here/'parts.json').read_text())[group]
reference=json.loads((here/'reference.json').read_text())
digest=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
assert digest==spec['sha256']
boxes={}
for key,names in spec['landmarks'].items():
    pts=[]
    for name in names:
        ob=scene.objects[name].evaluated_get(graph)
        assert not ob.hide_render
        pts.extend(ob.matrix_world@Vector(v) for v in ob.bound_box)
    boxes[key]=[[round(min(a),3),round(max(a),3)] for a in zip(*pts)]

def center(k,i):
    return sum(boxes[k][i])/2

def extent(k,i):
    a,b=boxes[k][i]
    return b-a

values={}
def add(k,v,why):
    values[k]=(v,why)

add('length',extent('park',1),'广场主铺装的南北跨度，不包括外围地面')
add('width',extent('park',0),'广场主铺装的最大东西跨度')
add('axis','南北向' if extent('park',1)>extent('park',0) else '东西向','模型北为 +Y，东为 +X。按广场长边判断')
for k in ('shape','garden'):
    add(k,*spec[k])
for k in ('opera','museum','library','ifc','ctf'):
    if k in boxes:
        offset=center(k,0)-center('park',0)
        add(k,'东侧' if offset>0 else '西侧',f'主体包围盒中心距广场中线 {offset:+.1f} 米，东为正')
if 'ifc' in boxes and 'ctf' in boxes:
    east=boxes['ctf'][2][1]
    west=boxes['ifc'][2][1]
    add('ratio',round(east/west,3),f'主体含塔冠，东塔顶 {east:.1f} 米，西塔顶 {west:.1f} 米')
if 'island' in boxes:
    add('island','南侧' if center('island',1)<boxes['park'][1][0] else '其他位置','比较岛屿中心与广场南端')
if 'tower' in boxes and 'river' in boxes:
    add('tower','南岸' if center('tower',1)<boxes['river'][1][0] else '未在南岸','比较广州塔轴线位置与珠江水面南界')
checks={}
for item in reference['checks']:
    key=item['id']
    actual,evidence=values.get(key,(None,'场景范围或几何不足，未判断方位'))
    expected=item['expected']
    status='未核'
    if actual is not None:
        ok=(abs(expected-actual)<=item['tolerance'] if 'tolerance' in item else expected==actual)
        status='符合' if ok else '偏差'
    checks[key]=dict(item,actual=actual,evidence=evidence,status=status,source=reference['sources'][item['source']])
result=dict(subject=reference['subject'],sha256=digest,checks=checks,boxes=boxes)
(here/f'{group}-checked.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(group,{k:r['actual'] for k,r in checks.items()})
