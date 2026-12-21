"""Replay the 0.9.1 plan substitution and hand separation using local test assets."""
import bpy,sys,json,runpy,hashlib
from pathlib import Path
from copy import deepcopy
from tempfile import TemporaryDirectory
assert bpy.app.background
root=Path(__file__).resolve().parents[1]
script,out=map(Path,sys.argv[sys.argv.index('--')+1:])
model=root/'dist/nai-091/Nailong-0.9.1.blend'
sha=lambda:hashlib.sha256(model.read_bytes()).hexdigest()
original=sha()
plan=json.loads((root/'benchmarks/nai-091/plan.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False,use_scripts=False)
guard=runpy.run_path(str(script))
probe=guard['audit_scene'](plan)
assert guard['_KEY'] not in bpy.context.scene
first=guard['inspect_scene'](plan)
assert first==probe
tips=['Claw_Hand_'+k+str(i) for k in 'LR' for i in (1,2,3)]
assert first['contacts']['detached']==tips, first
assert first['failed']==['belly_front_bulge']+['detached/'+n for n in tips]
# Same replacement the earlier run attempted. The body was never changed.
changed=deepcopy(plan)
changed['checks'][2]=dict(name='torso_barrel_straight',metric='width', at=[.1342,.2424,.3939],
                         source='replacement test',min=-.03,max=.04)
try:
    runpy.run_path(str(script))['inspect_scene'](changed)
except RuntimeError as e:
    assert 'baseline changed' in str(e)
else:
    raise AssertionError('Omitting previous report reset the baseline')
with TemporaryDirectory() as folder:
    output=Path(folder)/'blocked.blend'
    try: guard['save_reviewed'](str(output),plan,first,{})
    except RuntimeError as e:assert 'rework' in str(e)
    else:raise AssertionError('Invalid output saved')
    assert not output.exists()
assert sha()==original
out.write_text(json.dumps(dict(original_sha256=original,changed_plan_blocked=True,save_blocked=True,
                               report=first),indent=2)+'\n')
print('PASS 0.9.1 replay',first['failed'])
