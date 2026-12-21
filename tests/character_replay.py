"""Run in background Blender against a supplied old baseline and delivered .blend.
This evaluates retained files only. No reference numbers ship with the plugin."""
from pathlib import Path
import sys, json, runpy
import bpy

assert bpy.app.background
script, first, last, output = sys.argv[sys.argv.index('--')+1:]
api=runpy.run_path(script)
# Conservative test expectations, expressed in fractions of selected mesh height.
# Not measurements from a registered side photograph.
plan = dict(objects=['Nailong_Body'], facing='-Y', checks=[
    dict(name='waist',metric='width',at=[.15,.47,.72],max=-.04,
         source='Test requires visibly separated masses in front view'),
    dict(name='chin_chest',metric='forward',at=[.15,.47,.72],max=-.04,
         source='Test requires a readable recess below chin in side view')])
records = {}
for key,file in [('blockout',first),('delivery',last)]:
    bpy.ops.wm.open_mainfile(filepath=str(Path(file).resolve()),load_ui=False,use_scripts=False)
    result=api['inspect_scene'](plan, records.get('blockout'))
    records[key]=result
    print(key, result)
    assert result['decision']=='rework'
    assert {'waist','chin_chest'}.issubset(result['failed'])
    try:
        api['require_scene'](plan,result,{})
    except RuntimeError as error:
        assert 'rework' in str(error)
    else:
        raise AssertionError('Invalid silhouette reached delivery')
# The low probe at 15% is below the unchanged central region: tiny edits
# here did not improve either failure. Re-reading an identical mesh must
# still request a repair and distinguish zero change from a regression.
assert all(x['regressed'] for x in records['delivery']['checks'].values())
repeat = api['inspect_scene'](plan, records['delivery'])
assert all(x['unchanged'] for x in repeat['checks'].values())
Path(output).write_text(json.dumps(dict(plan=plan, **records),indent=2)+'\n')
