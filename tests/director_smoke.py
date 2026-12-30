"""Blender 4.5 --background --factory-startup --disable-autoexec --python-exit-code 1 -P tests/director_smoke.py [-- <skill>]"""
from copy import deepcopy
from pathlib import Path
import bpy
import json
import runpy
import sys
import tempfile

skill = (Path(sys.argv[-1]) if '--' in sys.argv else
         Path(__file__).resolve().parents[1]/'.trae/skills/blender-pro-for-trae')
d = runpy.run_path(str(skill/'scripts/director.py'))
p = d['read'](skill/'references/director.example.json')
stories = d['read'](skill/'references/stories.example.json')
assert d['choose'](stories)['selected'] == 'place'
p.update(d['new_plan'](stories), beats=dict(setup='stop', turn='gap', payoff='together'))
p['size'] = [160, 90]
src = bpy.context.scene
src.frame_set(18)
original = (src.frame_current, src.camera, set(src.objects), src.render.filepath, src.render.engine)
cube = src.objects['Cube']
cube.location = (1, 2, 3)
cube.scale = (0.2, 0.3, 0.5)
cube.modifiers.new('Bevel','BEVEL').width = 0.09
p['actors']['asset'] = dict(shape='asset', meshes=['Cube'], pivot=[1,2,3], at=[1,1,0.5])
p['shots'][1]['cast'] = ['red','left','right','floor']
p['shots'][0]['focus'] = 'red'
wrong = deepcopy(p)
wrong['selected'] = 'pace'
count = len(bpy.data.scenes)
try:
    d['build'](wrong)
    raise AssertionError('Wrong selection should fail before scene creation')
except ValueError:
    assert len(bpy.data.scenes) == count
broken = deepcopy(p)
broken['actors']['asset']['meshes'] = ['not-found']
count = len(bpy.data.scenes)
try:
    d['build'](broken)
    raise AssertionError('Missing reference')
except ValueError:
    assert len(bpy.data.scenes) == count

s = d['build'](p)
assert bpy.context.scene == src and len(bpy.data.scenes) == count+1
assert s.objects['asset_Cube'].data != cube.data
assert len(s.objects['asset_Cube'].data.vertices) > len(cube.data.vertices)
assert len(s.timeline_markers) == 3
with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):
    for f, cam, hidden in [(1,'stop',False),(37,'gap',True),(85,'together',False)]:
        s.frame_set(f)
        bpy.context.evaluated_depsgraph_get()
        assert s.camera == s.timeline_markers[cam].camera
        assert s.objects['asset_Cube'].hide_render == hidden
    assert tuple(round(x,2) for x in s.objects['DIR_red'].location)==(0,0,0.5)
prior = s.frame_current, s.render.filepath
with tempfile.TemporaryDirectory() as tmp:
    dest = Path(tmp)/'board'
    report = d['preview'](s,dest,'board')
    assert report['frames']==9 and not report['outside'], report
    assert (s.frame_current,s.render.filepath)==prior
    assert d['read'](dest/'director.json')==p
    assert d['read'](dest/'choice.json')==d['choose'](stories)
    assert d['read'](dest/'stories.json')==stories
    samples = d['read'](dest/'framing.json')
    assert [row['frame'] for row in samples if 'cut_distance' in row]==[37,85]
    assert 0.1 < samples[0]['xy'][0] < 0.3 and samples[2]['xy'][0] > samples[0]['xy'][0]
    # Catch an incorrect active render context (all frames rendered at src.frame_current).
    assert len({f.read_bytes() for f in dest.glob('*.png')})>=6
    assert Path(report['page']).is_file()
    rev = deepcopy(p)
    rev['revision'] += 1
    rev['shots'][1]['moves']['red'][-1][1][1] = 1.5
    s2 = d['build'](rev, p)
    assert s2 is not s and json.loads(s2['director_changes'])['changed']==['gap']
    def trajectory(scene):
        with bpy.context.temp_override(scene=scene,view_layer=scene.view_layers[0]):
            pivot = next(o for o in scene.objects if o.get('director_actor')=='red')
            result = []
            for frame in range(85,121):
                scene.frame_set(frame)
                deps = bpy.context.evaluated_depsgraph_get()
                result.append(tuple(pivot.evaluated_get(deps).matrix_world.translation))
            return result
    assert trajectory(s) == trajectory(s2), 'Earlier motion leaked into a locked shot'
    assert json.loads(s['director_json'])==p
    assert s2.timeline_markers['together'].camera != s.timeline_markers['together'].camera
    filepath = Path(tmp)/'test.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(filepath),copy=True)
    assert bpy.context.scene == src and tuple(cube.location)==(1,2,3) and cube.animation_data is None
    assert original == (src.frame_current, src.camera, set(src.objects), src.render.filepath, src.render.engine)
    name=s.name
    bpy.ops.wm.open_mainfile(filepath=str(filepath),load_ui=False)
    reopened=bpy.data.scenes[name]
    assert json.loads(reopened['director_json'])==p
    with bpy.context.temp_override(scene=reopened,view_layer=reopened.view_layers[0]):
        reopened.frame_set(38)
        assert reopened.camera == reopened.timeline_markers['gap'].camera
print('PASS isolated scene, evaluated asset, cast visibility, framing, real frames, revision and reload')
