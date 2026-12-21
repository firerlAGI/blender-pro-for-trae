"""Two hand-specified seating experiments on the frozen radio models, background Blender only."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

base = Path(__file__).resolve().parent
source = Path(bpy.data.filepath)
target = Path(sys.argv[sys.argv.index('--')+1]).resolve()
sample = source.parent.name
expected = {r['sample']:r['sha256'] for r in json.loads((base/'before.json').read_text())}
if not bpy.app.background or sample not in {'V3B3','V3B4'} or source.name != 'result.blend':
    raise ValueError('Only supports V3B3 and V3B4 in background mode')
if hashlib.sha256(source.read_bytes()).hexdigest() != expected[sample]:
    raise ValueError('Input differs from the benchmark')
if sample == 'V3B3':
    shifts = dict.fromkeys(['DialBackplate','DialNeedle','DialNeedleHead','DialScale_Baseline','DialScale_Ticks'], -.00065)
else:
    shifts = {f'Speaker_GrilleBar_{i:02}':.0015 for i in range(1,6)}
    shifts['Speaker_TrimRing'] = .00032

for name,delta in shifts.items():
    obj = bpy.context.scene.objects[name]
    if obj.parent:
        raise ValueError('Cannot apply absolute offsets to a parented assembly')
    obj.location += Vector((0,delta,0))
bpy.context.view_layer.update()
target.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.save_as_mainfile(filepath=str(target/'result.blend'),copy=True)
