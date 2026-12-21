"""Run under Blender 4.5 --factory-startup --disable-autoexec --python-exit-code 1."""
import bpy
import runpy
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parents[1]
output = Path(sys.argv[-1]).resolve()
output.mkdir(exist_ok=False)
live = runpy.run_path(str(root/'.trae/skills/blender-pro-for-trae/scripts/blender_pro_live.py'))
live['register']()
state = live['_poll_export'].__globals__
wm = bpy.context.window_manager
scene = bpy.context.scene
wm.prolive_folder = str(output)
wm.prolive_size = '540'
wm.prolive_title = '青花龙纹瓶' if bpy.data.filepath else '自动取景'
if not bpy.data.filepath:
    for obj in list(scene.objects):
        if obj.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(obj, do_unlink=True)
    scene.camera = None
    wm.prolive_sound = wm.prolive_captions = False


def snapshot():
    return (bpy.data.filepath, scene.camera, scene.frame_current, scene.render.engine,
            scene.render.filepath, scene.world, scene.render.resolution_x, scene.render.resolution_y,
            [(o.name, o.hide_render, o.active_material) for o in scene.objects])


def wait():
    deadline = time.monotonic()+600
    while state['_job']:
        assert time.monotonic() < deadline
        live['_poll_export']()
        time.sleep(.25)


try:
    before = snapshot()
    assert bpy.ops.prolive.breakdown() == {'FINISHED'}
    assert bpy.ops.prolive.breakdown() == {'CANCELLED'}
    assert bpy.ops.prolive.cancel_breakdown() == {'FINISHED'}
    wait()
    assert snapshot() == before and not state['_last_output']
    assert bpy.ops.prolive.breakdown() == {'FINISHED'}
    wait()
    assert snapshot() == before
    file = state['_last_output']
    print('OUTPUT', file, flush=True)
    assert file.suffix == '.mp4' and file.stat().st_size > 1024
    clip = bpy.data.movieclips.load(str(file))
    assert clip.frame_duration == 300 and clip.size[0] == 540, (clip.frame_duration, clip.size[:])
    bpy.data.movieclips.remove(clip)
finally:
    live['unregister']()
assert not hasattr(bpy.types, 'PROLIVE_PT_breakdown')
