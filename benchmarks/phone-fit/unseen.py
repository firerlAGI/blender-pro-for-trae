"""Generate arbitrary workpieces after packaging. Test probes against a held-out oracle."""
import bpy, random, json, runpy, sys, math, hashlib
from mathutils import Vector
from pathlib import Path
assert bpy.app.background
this=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:]
script=Path(args[0]).resolve()/'scripts/measure_geometry.py'
inspect=runpy.run_path(str(script))['inspect_scene']
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
rng=random.Random(int(args[1]))
rows=[]
for i in range(12):
    scene.unit_settings.scale_length=rng.choice([1, .1, .001])
    s=1/(1000*scene.unit_settings.scale_length)
    w,h,d,shift,thick=[rng.uniform(5,53) for _ in range(5)]
    angle=rng.uniform(-math.pi,math.pi)
    parent=bpy.data.objects.new('Pivot',None)
    scene.collection.objects.link(parent)
    parent.location=Vector([rng.uniform(-80,80)*s for _ in range(3)])
    parent.rotation_euler.z=angle
    parent.scale=(1.3,1.2,.85)
    def box(pos,size):
        bpy.ops.mesh.primitive_cube_add(size=1)
        o=bpy.context.object
        o.parent=parent;o.location=Vector(pos)*s;o.scale=Vector(size)*s
        return o
    base=box((0,0,0),(w,h,d))
    top=box((shift,0,(thick+d)/2),(w*.28,h*.3,thick))
    # Modifier doubles the width. The probe must measure the evaluated result.
    m=base.modifiers.new('Second','ARRAY');m.count=2
    m.relative_offset_displace=(1,0,0)
    axis=[math.cos(angle),math.sin(angle),0]
    probes=[];specs=[]
    for key,a,k,r,value in [
        ('extent',axis,[base.name,'span'],None,2*w*1.3),
        ('height',[0,0,1],[top.name,'high'],[base.name,'high'],thick*.85),
        ('offset',[-t for t in axis],[top.name,'mid'],[base.name,'mid'],(w/2-shift)*1.3)]:
        p=dict(id=key,axis=a,unit='mm',part=k)
        if r:p['datum']=r
        probes.append(p)
        specs.append(dict(id=key,unit='mm',source='s',basis='dimension',expected=value,tolerance=.01,label=key))
    profile=dict(subject='synthetic',sources=dict(s='analytical fixture'),checks=specs)
    def read():return inspect(profile,probes)['checks']
    assert all(x['status']=='符合' for x in read().values())
    error=rng.uniform(.15,1.2)
    top.location.x+=error*s/1.3
    bad=read()
    assert bad['offset']['status']=='偏差' and abs(bad['offset']['delta']+error)<.001
    assert bad['extent']['status']==bad['height']['status']=='符合'
    top.location.x+=bad['offset']['delta']*s/1.3
    repaired=read()
    assert all(x['status']=='符合' for x in repaired.values())
    top.hide_render=True
    assert read()['height']['status']=='未核'
    rows.append(dict(injected_mm=error,detected_mm=bad['offset']['delta'],residual_mm=repaired['offset']['delta']))
print('Fixtures',len(rows),'max residual mm',max(abs(x['residual_mm']) for x in rows))
(this/'unseen.json').write_text(json.dumps(dict(seed=int(args[1]),probe_sha256=hashlib.sha256(script.read_bytes()).hexdigest(),runs=rows),indent=2)+'\n')
