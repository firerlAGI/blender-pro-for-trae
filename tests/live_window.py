"""Run in a separate Blender window with the project cup and a disposable output directory."""
import bpy
import json
from pathlib import Path
import runpy
import sys
import traceback

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[-1])
file = root/'.trae/skills/blender-pro-for-trae/scripts/blender_pro_live.py'
live = runpy.run_path(str(file))
control = live['control']
s = bpy.context.scene
a = next(x for x in bpy.context.screen.areas if x.type == 'VIEW_3D')
v = a.spaces.active


def show(*data):
    print('LIVE', *data, flush=True)


def settings():
    return (s.render.engine, s.cycles.device, s.cycles.preview_samples, s.cycles.use_preview_denoising,
            s.render.preview_pixel_size, s.cycles.preview_denoising_start_sample, v.shading.type,
            v.shading.use_scene_world_render, v.shading.use_scene_lights_render, s.cycles.samples,
            v.shading.use_scene_lights, v.shading.use_scene_world, v.shading.studiolight_intensity)


def capture():
    import numpy as np
    for attempt in range(12):
        target = control('SNAPSHOT', root=out)
        yield .65
        path = out / target['frame']
        if not path.exists():
            show('failed',control())
            raise AssertionError('missing view.png')
        img = bpy.data.images.load(str(path))
        pixels = np.empty(len(img.pixels), np.float32)
        img.pixels.foreach_get(pixels)
        bpy.data.images.remove(img)
        rgb = pixels.reshape(-1,4)[:,:3]
        bright = float((rgb.max(axis=1) > .45).mean())
        show('frame', attempt, round(bright, 3), path)
        if bright > .10:
            return target
        yield 2.5
    raise AssertionError('No lit viewport frame in test scene')


def steps():
    yield 1.0
    v.overlay.show_overlays = False
    v.show_gizmo = False
    v.region_3d.view_perspective = 'CAMERA'
    v.region_3d.view_camera_zoom = 4
    original = settings()
    show('initial', original)
    show(control('AUTO','SCENE'))
    v.show_region_ui = True
    yield .45
    sidebar = next(r for r in a.regions if r.type == 'UI')
    with bpy.context.temp_override(area=a, region=sidebar):
        sidebar.active_panel_category = 'Pro Live'
        sidebar.tag_redraw()
        a.tag_redraw()
    yield 5.5
    assert sidebar.active_panel_category == 'Pro Live'
    show('after',control())
    assert v.shading.type == 'RENDERED'
    first = yield from capture()
    yield 1.0
    show('capture',control())
    assert (out / first['frame']).exists()
    obj = next(o for o in s.objects if o.type == 'MESH' and 'Ground' not in o.name)
    show('changing',obj.name)
    for i in range(8):
        obj.location.x += 2.25
        yield .10
    show('editing',control())
    assert v.shading.type == 'MATERIAL'
    yield 5.0
    show('idle',control())
    assert v.shading.type == 'RENDERED'
    second = yield from capture()
    yield 1.0
    assert (out / second['frame']).exists()
    obj.location.x -= 18
    show(runpy.run_path(str(file))['control']('FAST','STUDIO'))
    yield 2.0
    fast = yield from capture()
    for mode in ('MODEL','LOOK','FINE'):
        show(control(mode))
        yield .3
        assert s.cycles.preview_samples == live['MODES'][mode]
    yield 7.0
    studio = yield from capture()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'saved.blend'), copy=True)
    yield .3
    assert control()['mode'] == 'FINE' and v.shading.type == 'RENDERED'
    show(control('STOP'))
    yield .4
    show('restored',settings())
    assert original == settings()
    assert len(s.objects) > 0
    assert control('STATUS')['mode'] == 'OFF'
    control('FAST','SCENE')
    v.shading.type = 'WIREFRAME'
    for i in range(12):
        yield .2
        show('manual', control()['mode'], v.shading.type)
        if control()['mode'] == 'OFF':
            break
    assert control()['mode'] == 'OFF' and v.shading.type == 'WIREFRAME'
    v.shading.type = original[6]
    assert settings() == original
    live['unregister']()
    (out/'pass').write_text(json.dumps([first, second, fast, studio]))
    show('PASS')


flow = steps()


def step():
    try:
        return next(flow)
    except StopIteration:
        pass
    except Exception:
        traceback.print_exc()
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(step, first_interval=.3)
