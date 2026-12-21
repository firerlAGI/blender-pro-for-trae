"""Use Blender --background --factory-startup --disable-autoexec -P tests/character_smoke.py.
Optionally pass -- path/to/character_guard.py to exercise the installed skill."""
from pathlib import Path
import bpy,sys,runpy,json
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path(__file__).parent))
script=Path(sys.argv[-1]) if '--' in sys.argv else root/'.trae/skills/blender-pro-for-trae/scripts/character_guard.py'
api=runpy.run_path(str(script))
assert bpy.app.background
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cube_add(size=2)
ob=bpy.context.object
ob.name='Body'
ob.location=(20,15,-5)
ob.scale=(1,1,2)
p=dict(objects=['Body'],facing='-Y', checks=[
    dict(name='front',metric='width',at=[.2,.5,.8],min=-.01,max=.01,source='rectangular front fixture'),
    dict(name='right',metric='depth',at=[.2,.5,.8],min=-.01,max=.01,source='rectangular side fixture')])
inspect,require=api['inspect_scene'],api['require_scene']
evidence={v:dict(match=True,observation='Synthetic flat-sided control '+v) for v in ('front','side','three_quarter')}
def stopped(report, proof=evidence):
    try:require(p, report, proof)
    except RuntimeError:return
    raise AssertionError('Should not reach save stage')
r=inspect(p)
assert r['decision']=='review',r
require(p,r,evidence)
stopped(r,{})
ob.location.z+=1
stopped(r)
m=ob.modifiers.new('Test','SIMPLE_DEFORM')
m.deform_method='TAPER'
m.deform_axis='Z'
m.factor=.35
bpy.context.view_layer.update()
changed=inspect(p,r)
assert changed['mesh_id']!=r['mesh_id']
stopped(r)
other=json.loads(json.dumps(p))
other['checks'][0]['max']=.5
try:
    runpy.run_path(str(script))['inspect_scene'](other)
except RuntimeError as error:
    assert 'baseline changed' in str(error)
else:
    raise AssertionError('Missing previous report silently reset the plan')
ob.hide_render=True
assert inspect(p)['decision']=='unverified'
stopped(r)
print('PASS Blender preflight: evaluated modifier, missing evidence, stale review, shape failure, hidden object')

# A separate control goes through an actual edit / remeasure / confirm cycle.
bpy.ops.wm.read_factory_settings(use_empty=True)
mesh=bpy.data.meshes.new('Section test')
verts=[(x,y,z) for z in (0,.5,1) for x,y in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))]
faces=[(j+i,j+(i+1)%4,j+(i+1)%4+4,j+i+4) for j in (0,4) for i in range(4)]
mesh.from_pydata(verts,[],faces+[(3,2,1,0),(8,9,10,11)])
body=bpy.data.objects.new('Body',mesh)
bpy.context.scene.collection.objects.link(body)
p['checks']=[
    dict(name='front',source='inset control front',metric='width',at=[.25,.5,.75],min=-.16,max=-.14),
    dict(name='right',source='inset control side',metric='forward',at=[.25,.5,.75],min=-.08,max=-.07)]
r=inspect(p)
assert r['failed']==['front','right'],r
stopped(r)
for axis, failures in [('x',['right']),('y',[])]:
    for v in list(mesh.vertices)[4:8]:
        setattr(v.co,axis,.7*getattr(v.co,axis))
    mesh.update()
    r=inspect(p,r)
    assert r['failed']==failures,r
    if failures:
        stopped(r)
assert r['decision']=='review'
incomplete=dict(evidence, side=dict(match=False,observation='Synthetic rejection'))
stopped(r,incomplete)
proof={v:dict(match=True,observation='Synthetic inset control '+v) for v in evidence}
require(p,r,proof)
print('PASS Blender repair: both failed -> only side failed -> review -> negative review stopped -> synthetic approval')

# Contact and plan-lock regression. New scene, so a new plan is allowed.
from tempfile import TemporaryDirectory
bpy.ops.wm.read_factory_settings(use_empty=True)
def cube(name, x):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x,0,0))
    ob=bpy.context.object
    ob.name=name
    return ob
body=cube('Body',0)
arm=cube('Link',1)
tip=cube('Tip',2.04)
floor=cube('Set',-3)
p=dict(objects=['Body'], facing='-Y',exclude={'Set':'background prop'}, checks=[
    dict(name=k,metric=k,at=[.2,.5,.8],min=-.01,max=.01,source='straight-sided test')
    for k in ['width','depth']])
s=bpy.context.scene
assert api['_KEY'] not in s
assert api['audit_scene'](p)['contacts']['detached']==['Tip']
assert api['_KEY'] not in s
r=inspect(p)
assert r['failed']==['detached/Tip']
stopped(r)
def rejects_change():
    for alt in [dict(p,exclude={'Set':'background prop','Tip':'prop'}),dict(p,facing='+Y')]:
        try:runpy.run_path(str(script))['inspect_scene'](alt)
        except RuntimeError as e:assert 'baseline changed' in str(e)
        else:raise AssertionError('Mutated plan passed')
rejects_change()
tip.location.x=2
r=inspect(p)
assert r['decision']=='review',r
require(p,r,proof)
tip.location.x=1.95
stopped(r)
r=inspect(p)
require(p,r,proof)
with TemporaryDirectory() as tmp:
    target=str(Path(tmp)/'reviewed.blend')
    try:api['save_reviewed'](target,p,r,{})
    except RuntimeError:pass
    else:raise AssertionError('Missing review was saved')
    assert not Path(target).exists()
    api['save_reviewed'](target,p,r,proof)
    try:api['save_reviewed'](target,p,r,proof)
    except FileExistsError:pass
    else:raise AssertionError('Existing file overwritten')
    bpy.ops.wm.open_mainfile(filepath=target,load_ui=False,use_scripts=False)
    rejects_change()
    require(p,r,proof)
    tip=bpy.data.objects['Tip']
    tip.location.x=2.05
    bpy.ops.object.select_all(action='DESELECT')
    arm=bpy.data.objects['Link']
    for ob in [arm,tip]:ob.select_set(True)
    bpy.context.view_layer.objects.active=arm
    bpy.ops.object.join()
    result=inspect(p)
    assert result['contacts']['islands']==3 and result['failed']==['detached/Link'],result
    s=bpy.context.scene
    del s[api['_KEY']]
    try:inspect(p)
    except RuntimeError as e:assert 'missing or altered' in str(e)
    else:raise AssertionError('Cleared property unknown')
print('PASS Blender contact graph, touching faces, joined island, stale attachment, lock reload, safe save')
