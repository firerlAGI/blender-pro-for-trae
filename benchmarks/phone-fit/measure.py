"""Held-out scoring. Run from a separate background Blender, never in the test workspace."""
from pathlib import Path
import json, hashlib, runpy, sys, math
import bpy
from mathutils import Vector
assert bpy.app.background
here=Path(__file__).resolve().parent
old=here.parent/'phone-18'
load=lambda p:json.loads(p.read_text())
k=sys.argv[-1]
src=old if k in ('A','B') else here
parts=load(src/'parts.json')[k]
if k=='B':
    parts['ordered']=[parts['glass'][i] for i in (0,2,1)]
spec=load(src/'frames.json')[k]
ds=load(old/'reference.json')
up=Vector(spec['up']).normalized()
back=Vector(spec['back']).normalized()
right=back.cross(up)
frame=parts['frame']
# Re-express units only in the in-memory review scene, with declared basis.
bpy.context.scene.unit_settings.scale_length=spec['mm_per_unit']/1000
profile=dict(subject=ds['subject'],sources=ds['sources'],checks=[])
probes=[]
def add(key,label,expected,axis,part,datum=None,limit=.03):
    p=dict(id=key,unit='mm',axis=tuple(axis),part=part)
    if datum:p['datum']=datum
    probes.append(p)
    profile['checks'].append(dict(id=key,label=label,expected=expected,unit='mm',source='drawing',tolerance=limit,basis='dimension'))
add('length','机身高',163.43,up,[frame,'span'])
add('width','机身宽',77.98,right,[frame,'span'])
add('depth','机身厚',8.75,back,[parts['back'],'high'],[parts['front'],'low'])
add('plateau','平台高出后盖',2.78,back,[parts['bump'],'high'],[parts['back'],'high'])
for i,n in enumerate(parts['glass'],1):
    add('sapphire'+str(i),'镜片高出平台 '+str(i),2.11,back,[n,'high'],[parts['bump'],'high'])
add('flash','闪光灯直径',6.90,right,[parts['flash'],'span'])
for c,axis,value in [('x',-right,64.16),('z',-up,13.82)]:
    add('flash_'+c,'闪光灯距'+('左边' if c=='x' else '顶边'),value,axis,[parts['flash'],'mid'],[frame,'low'])
for i,(n,(x,y)) in enumerate(zip(parts.get('ordered',parts['glass']),[(14.37,14.37),(14.37,33.61),(32.49,23.99)]),1):
    add('lens_x'+str(i),'镜头 '+str(i)+' 距左边',x,-right,[n,'mid'],[frame,'low'])
    add('lens_z'+str(i),'镜头 '+str(i)+' 距顶边',y,-up,[n,'mid'],[frame,'low'])
profile['layout']=dict(frame=frame,parts=[*parts['glass'],parts['flash']],axes=[tuple(-right),tuple(-up)])
script=here.parents[1]/'.trae/skills/blender-pro-for-trae/scripts/measure_geometry.py'
report=runpy.run_path(str(script))['inspect_scene'](profile,probes)
report['keys']=len(parts['keys'])
report['sha256']=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
report['checker']=hashlib.sha256(script.read_bytes()).hexdigest()
if k in ('A','B'):
    prev=load(old/f'{k}-checked.json')
    assert report['sha256']==prev['sha256']
    for name in ('length','width','depth','plateau','flash'):
        assert abs(report['checks'][name]['actual']-prev['checks'][name]['actual'])<.002
coords=report['checks']
distances=[]
for i in range(1,4):
    u,v=(coords.get('lens_'+c+str(i),{}).get('delta') for c in ('x','z'))
    if None not in (u,v):distances.append(math.hypot(u,v))
report['center_errors']=distances
(here/(k+'-report.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(k,report['counts'],{label:round(row['actual'],4) if row['actual'] is not None else None for label,row in coords.items()},distances)
