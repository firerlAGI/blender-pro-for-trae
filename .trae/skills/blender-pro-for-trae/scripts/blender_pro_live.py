# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Blender Pro for TRAE contributors
# License: https://www.gnu.org/licenses/gpl-3.0.html

"""Blender Pro Live. Install as a single-file add-on or call control() in the connected UI."""
bl_info = {
    "name": "Blender Pro Live", "author": "firerlagi", "version": (0, 8, 0),
    "blender": (4, 5, 0), "location": "View3D > Sidebar > Pro Live",
    "description": "Live Cycles preview and one-click breakdown videos with Chinese captions",
    "category": "3D View",
}

import json
import sys
import subprocess
import shutil
from pathlib import Path
import tempfile
import time
import traceback

import bpy

KEY = "blender_pro_live_v1"
MODES = {"AUTO": 16, "FAST": 0, "MODEL": 8, "LOOK": 32, "FINE": 128}
IDLE = 1.6


def _session():
    return bpy.app.driver_namespace.get(KEY)


def _view():
    if bpy.app.background:
        raise RuntimeError("Live needs a Blender window, not a background process")
    window = bpy.context.window
    if not window:
        raise RuntimeError("No active Blender window")
    areas = [a for a in window.screen.areas if a.type == 'VIEW_3D']
    if not areas:
        raise RuntimeError("Open a 3D viewport first")
    area = bpy.context.area if bpy.context.area in areas else max(areas, key=lambda a: a.width*a.height)
    return window, area


def _device():
    # Do not change persistent device preferences or silently enable a disabled GPU.
    prefs = bpy.context.preferences.addons['cycles'].preferences
    backend = prefs.compute_device_type
    if backend != 'NONE':
        devices = [d.name for d in prefs.get_devices_for_type(backend) if d.type == backend and d.use]
        if devices:
            return 'GPU', backend, devices, getattr(prefs, 'metalrt', None) if backend == 'METAL' else None
    return 'CPU', 'CPU', [], None


class Live:
    def __init__(self):
        self.window, self.area = _view()
        self.scene = self.window.scene
        self.space = self.area.spaces.active
        self.device, self.backend, self.devices, self.metalrt = _device()
        self.original = []
        self.last_capture = None
        self.paused = False
        self.closed = False
        self.timer = self.tick
        self.hooks = [('depsgraph_update_post', self.edited), ('save_pre', self.suspend),
                      ('save_post', self.resume), ('save_post_fail', self.resume),
                      ('load_pre', self.stop), ('undo_pre', self.stop), ('redo_pre', self.stop)]
        self.last_edit = 0.0
        self.burst = 0
        self.expected = None

    def set(self, obj, attr, value):
        old = getattr(obj, attr)
        if old != value:
            if not any(o == obj and a == attr for o, a, _ in self.original):
                self.original.append((obj, attr, old))
            setattr(obj, attr, value)

    def restore(self, manual=False):
        # Restore properties in reverse order while their enclosing modes still exist.
        for obj, attr, old in reversed(self.original):
            if attr == 'type' and manual:
                continue
            try:
                setattr(obj, attr, old)
            except (ReferenceError, TypeError, RuntimeError):
                traceback.print_exc()
        self.original.clear()
        self.expected = None

    def apply(self, fast=False):
        s, shading = self.scene, self.space.shading
        self.fast = fast or self.mode == 'FAST'
        if not self.fast:
            self.set(s.render, 'engine', 'CYCLES')
            self.set(s.cycles, 'device', self.device)
            self.set(s.cycles, 'preview_pause', False)
            self.set(s.cycles, 'preview_samples', MODES[self.mode])
            self.set(s.cycles, 'use_preview_denoising', True)
            self.set(s.cycles, 'preview_denoising_start_sample', 2)
            self.set(s.render, 'preview_pixel_size', '2' if self.mode in ('MODEL', 'AUTO') else '1')
        self.expected = 'MATERIAL' if self.fast else 'RENDERED'
        self.set(shading, 'type', self.expected)
        scene_light = self.lighting == 'SCENE'
        for attr in ('use_scene_world_render', 'use_scene_lights_render', 'use_scene_world', 'use_scene_lights'):
            self.set(shading, attr, scene_light)
        if not scene_light:
            if any(l.name == 'studio.exr' for l in bpy.context.preferences.studio_lights):
                self.set(shading, 'studio_light', 'studio.exr')
            self.set(shading, 'studiolight_intensity', 1.0)
        self.area.tag_redraw()

    def start(self):
        bpy.app.driver_namespace[KEY] = self
        for name, callback in self.hooks:
            getattr(bpy.app.handlers, name).append(callback)
        bpy.app.timers.register(self.timer, first_interval=0.15)

    def status(self):
        return dict(mode=self.mode, lighting=self.lighting, viewport=self.space.shading.type,
                    engine='EEVEE' if self.fast else 'CYCLES',
                    samples=0 if self.fast else MODES[self.mode], device=self.device,
                    backend=self.backend, devices=self.devices, metalrt_setting=self.metalrt,
                    scene=self.scene.name, area=self.area.as_pointer(),
                    capture=self.last_capture)

    def valid(self):
        try:
            return (self.window in list(bpy.context.window_manager.windows)
                    and self.window.scene == self.scene and self.area in list(self.window.screen.areas)
                    and self.area.spaces.active == self.space)
        except ReferenceError:
            return False

    def edited(self, scene, depsgraph):
        if self.mode != 'AUTO' or self.paused or scene != self.scene:
            return
        if any(isinstance(u.id, (bpy.types.Object, bpy.types.Mesh, bpy.types.Curve)) and
               (u.is_updated_geometry or u.is_updated_transform) for u in depsgraph.updates):
            now = time.monotonic()
            self.burst = self.burst+1 if now-self.last_edit < .42 else 1
            self.last_edit = now

    def tick(self):
        try:
            if self.closed:
                return None
            if not self.valid():
                self.stop()
                return None
            if self.paused:
                return .15
            if self.space.shading.type != self.expected:
                # A manual shading-mode choice takes precedence.
                self.stop(manual=True)
                return None
            if self.mode == 'AUTO':
                quiet = time.monotonic()-self.last_edit
                if self.fast and quiet > IDLE:
                    self.burst = 0
                    self.apply()
                elif not self.fast and self.burst >= 3 and quiet < .45:
                    self.apply(True)
            return .15
        except Exception:
            traceback.print_exc()
            self.stop()
            return None

    def suspend(self, *_):
        self.paused = True
        self.restore()

    def resume(self, *_):
        if self.valid():
            self.apply()
            self.paused = False
        else:
            self.stop()

    def request(self, root):
        # Cycles uses a separate composited layer on Metal. POST_PIXEL may contain
        # only overlays. Capture only this View3D area after the UI has redrawn.
        if self.paused or self.window != bpy.context.window:
            raise RuntimeError('Bring the Live window to the foreground first')
        folder = Path(root).resolve(strict=True) / 'blender-pro-output'
        folder.mkdir(exist_ok=True)
        if folder.is_symlink() or folder.resolve() != folder:
            raise ValueError('Expected a local output directory')
        target = Path(tempfile.mkdtemp(prefix='live-', dir=folder))
        self.last_capture = None
        image = target / 'view.png'
        with bpy.context.temp_override(window=self.window, area=self.area):
            result = bpy.ops.screen.screenshot_area(filepath=str(image))
        if 'FINISHED' not in result or not image.is_file():
            raise RuntimeError('Could not capture the viewport')
        meta = dict(mode=self.mode, shading=self.space.shading.type, lighting=self.lighting,
                    scene=self.scene.name, taken=time.time(), frame=image.relative_to(folder.parent).as_posix())
        (target/'frame.json').write_text(json.dumps(meta), encoding='utf8')
        self.last_capture = meta
        return meta

    def stop(self, *_, manual=False):
        if self.closed:
            return
        self.closed = True
        if _session() is self:
            del bpy.app.driver_namespace[KEY]
        for name, callback in self.hooks:
            hooks = getattr(bpy.app.handlers, name)
            if callback in hooks:
                hooks.remove(callback)
        if bpy.app.timers.is_registered(self.timer):
            bpy.app.timers.unregister(self.timer)
        self.restore(manual=manual)
        if self.valid():
            self.area.tag_redraw()


def control(mode='STATUS', lighting=None, root=None):
    """Call from Blender's main thread. SNAPSHOT needs an explicit trusted project root."""
    session = _session()
    if session and not session.valid():
        session.stop()
        session = None
    if mode == 'STOP':
        if session:
            session.stop()
        return {'mode': 'OFF'}
    if mode == 'STATUS':
        return session.status() if session else {'mode': 'OFF'}
    if mode == 'SNAPSHOT':
        if not session or not root or not Path(root).is_absolute():
            raise ValueError('Activate Live and specify the absolute project root')
        return session.request(root)
    if mode not in MODES or lighting not in (None, 'SCENE', 'STUDIO'):
        raise ValueError('Invalid mode or lighting')
    if session is None:
        session = Live()
        if not hasattr(bpy.types, 'PROLIVE_PT_view'):
            register()
    try:
        session.mode = mode
        if not _session():
            session.start()
        session.lighting = lighting or getattr(session, 'lighting', 'STUDIO')
        session.burst = 0
        session.apply()
        return session.status()
    except Exception:
        session.stop()
        raise


class PROLIVE_OT_control(bpy.types.Operator):
    bl_idname = "prolive.control"
    bl_label = "Blender Pro Live"
    action: bpy.props.StringProperty()

    def execute(self, context):
        try:
            current = _session()
            if self.action in ('SCENE', 'STUDIO'):
                control(current.mode if current else 'AUTO', self.action)
            else:
                control(self.action)
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class PROLIVE_PT_view(bpy.types.Panel):
    bl_label = "Blender Pro Live"
    bl_idname = "PROLIVE_PT_view"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Pro Live'

    def draw(self, context):
        layout, session = self.layout, _session()
        if session and session.area != context.area:
            layout.label(text='已在另一视口开启')
            layout.operator('prolive.control', text='关闭并还原').action = 'STOP'
            return
        if session:
            layout.label(text='快速预览 · EEVEE' if session.fast else
                         f'Cycles · {session.backend} · {MODES[session.mode]} 采样')
        layout.operator('prolive.control', text='自动切换', icon='AUTO',
                        depress=bool(session and session.mode == 'AUTO')).action = 'AUTO'
        for choices in [(('FAST','快速'),('MODEL','造型')), (('LOOK','材质'),('FINE','精看')),
                        (('STUDIO','棚拍环境'),('SCENE','场景灯光'))]:
            row = layout.row(align=True)
            for key, label in choices:
                active = session and key in (session.mode, session.lighting)
                row.operator('prolive.control', text=label, depress=bool(active)).action = key
        if session:
            layout.operator('prolive.control', text='关闭并还原', icon='LOOP_BACK').action = 'STOP'


# The render worker runs exclusively in a disposable background Blender process.
STAGES = (
    ('模型线框', 'WIREFRAME', '用线条勾勒表面与轮廓'),
    ('灰模成形', 'CLAY', '用统一灰色检查体块比例'),
    ('环境布光', 'LIGHTING', '观察光影如何塑造体积'),
    ('色彩贴图', 'COLOR', '呈现表面底色与纹理'),
    ('材质成品', 'FINISH', '还原材质与光泽'),
)


def _camera(scene):
    """Frame evaluated bounds when the scene has no camera."""
    from mathutils import Vector
    if scene.camera:
        return
    graph = bpy.context.evaluated_depsgraph_get()
    points = [item.matrix_world @ Vector(corner)
              for item in graph.object_instances
              if item.object.type in {'MESH', 'CURVE', 'FONT', 'SURFACE', 'META', 'VOLUME'}
              and not item.object.hide_render for corner in item.object.bound_box]
    if not points:
        raise ValueError('没有可取景的物体')
    low, high = (Vector(fn(axis) for axis in zip(*points)) for fn in (min, max))
    center = (low + high) / 2
    extent = max((high - low).length, .001)
    data = bpy.data.cameras.new('Breakdown')
    obj = bpy.data.objects.new('Breakdown', data)
    scene.collection.objects.link(obj)
    obj.location = center + Vector((.55, -1, .42)).normalized() * extent * 2
    obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()
    data.clip_start, data.clip_end = extent * .001, extent * 10
    scene.camera = obj
    bpy.context.view_layer.update()
    pos, _ = obj.camera_fit_coords(graph, [v for p in points for v in p])
    obj.location = pos + (pos - center) * .18


def _override(wire):
    material = bpy.data.materials.new('Breakdown override')
    material.use_nodes = True
    tree = material.node_tree
    shader = tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (.42, .44, .47, 1)
    shader.inputs['Roughness'].default_value = .86
    if wire:
        edges = tree.nodes.new('ShaderNodeWireframe')
        edges.use_pixel_size = True
        edges.inputs[0].default_value = 1.1
        mix = tree.nodes.new('ShaderNodeMixRGB')
        mix.inputs[1].default_value = (.004, .013, .026, 1)
        mix.inputs[2].default_value = (.17, .72, 1.2, 1)
        emission = tree.nodes.new('ShaderNodeEmission')
        tree.links.new(edges.outputs[0], mix.inputs[0])
        tree.links.new(mix.outputs[0], emission.inputs[0])
        tree.links.new(emission.outputs[0], tree.nodes.get('Material Output').inputs['Surface'])
    return material


def _grid(tree):
    """Use a UV guide on dense objects whose actual edges would fill the frame."""
    coords = tree.nodes.new('ShaderNodeTexCoord')
    separate = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(coords.outputs['UV'], separate.inputs[0])

    def math_node(op, value, operand):
        node = tree.nodes.new('ShaderNodeMath')
        node.operation = op
        tree.links.new(value, node.inputs[0])
        if isinstance(operand, (int, float)):
            node.inputs[1].default_value = operand
        else:
            tree.links.new(operand, node.inputs[1])
        return node.outputs[0]

    axes = [math_node('PINGPONG', math_node('MULTIPLY', separate.outputs[i], count), 1)
            for i, count in enumerate((96, 64))]
    return math_node('LESS_THAN', math_node('MINIMUM', *axes), .053)


def _wire_pass(scene, layer):
    layer.material_override = None
    wire = _override(True)
    grid = wire.copy()
    tree = grid.node_tree
    mix = next(n for n in tree.nodes if n.type == 'MIX_RGB')
    tree.links.new(_grid(tree), mix.inputs[0])
    for obj in layer.objects:
        if obj.library or obj.hide_render:
            continue
        for mod in obj.modifiers:
            if mod.type == 'SUBSURF':
                mod.show_render = False
        if obj.type not in {'MESH', 'CURVE', 'FONT', 'SURFACE', 'META'}:
            continue
        data = obj.data
        if not obj.material_slots and not data.library:
            data.materials.append(wire)
        dense = obj.type == 'MESH' and len(data.polygons) > 12000 and data.uv_layers.active
        for slot in obj.material_slots:
            slot.link = 'OBJECT'
            slot.material = grid if dense else wire
    scene.world = _studio_world(.02)


def _studio_world(strength):
    world = bpy.data.worlds.new('Breakdown studio')
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    mix = nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value = (.72*strength, .78*strength, .9*strength, 1)
    mix.inputs[2].default_value = (.007, .016, .031, 1)
    links.new(nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'], mix.inputs[0])
    links.new(mix.outputs[0], nodes.get('Background').inputs['Color'])
    return world


def _key(scene, power, angle):
    from mathutils import Vector
    sun = bpy.data.lights.new('Breakdown key', 'SUN')
    sun.energy, sun.angle = power, angle
    key = bpy.data.objects.new('Breakdown key', sun)
    scene.collection.objects.link(key)
    key.rotation_euler = (scene.camera.matrix_world.to_quaternion() @
                          Vector((.7, -.8, -1))).to_track_quat('-Z', 'Y').to_euler()
    return key


def _base_colors():
    # The beauty frame has already been rendered. Preserve existing base-color links.
    for mat in bpy.data.materials:
        if not mat.use_nodes or mat.library:
            continue
        tree = mat.node_tree
        for out in list(tree.nodes):
            if out.type != 'OUTPUT_MATERIAL' or not out.is_active_output:
                continue
            surface = out.inputs['Surface']
            if not surface.is_linked:
                continue
            shader = surface.links[0].from_node
            base = shader.inputs.get('Base Color')
            if base is None:
                continue
            diffuse = tree.nodes.new('ShaderNodeBsdfDiffuse')
            if base.is_linked:
                tree.links.new(base.links[0].from_socket, diffuse.inputs['Color'])
            else:
                diffuse.inputs['Color'].default_value = base.default_value
            tree.links.new(diffuse.outputs[0], surface)


def _passes(scene, folder, width, height, layer):
    render = scene.render
    render.engine = 'CYCLES'
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.cycles.device = 'CPU'
    scene.cycles.time_limit = 0
    render.use_sequencer = render.use_compositing = render.use_border = False
    render.use_stamp = render.use_multiview = render.use_freestyle = False
    render.use_motion_blur = render.film_transparent = False
    render.pixel_aspect_x = render.pixel_aspect_y = 1
    render.resolution_x, render.resolution_y, render.resolution_percentage = width, height, 100
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGB'
    render.image_settings.color_depth = '8'
    render.use_file_extension = True
    for view in scene.view_layers:
        view.use = view == layer
    _camera(scene)
    # No lamp and no environment lighting is common for unlit modeling files.
    lamps = [o for o in layer.objects if o.type == 'LIGHT' and not o.hide_render]
    world = scene.world
    if not lamps and (not world or not world.use_nodes or
                      not any(n.type == 'TEX_ENVIRONMENT' for n in world.node_tree.nodes)):
        scene.world = _studio_world(.48)
        lamps.append(_key(scene, 3.8, .35))

    def still(index):
        print('PROLIVE', STAGES[index][0], flush=True)
        render.filepath = str(folder / f'{index}.png')
        if 'FINISHED' not in bpy.ops.render.render(write_still=True, scene=scene.name):
            raise RuntimeError('阶段渲染失败')

    still(4)
    _base_colors()
    still(3)
    layer.material_override = _override(False)
    still(2)
    for lamp in lamps:
        lamp.hide_render = True
    scene.world = _studio_world(.63)
    _key(scene, 1.35, .8)
    still(1)
    _wire_pass(scene, layer)
    scene.cycles.use_denoising = False
    still(0)


def _chimes(folder):
    import math
    import wave
    from array import array
    rate = 44100
    track = array('h', [0]) * (10 * rate)
    for at, freq in zip((.04, 1.77, 3.57, 5.5, 7.85), (440, 554.37, 659.25, 880, 1174.66)):
        start = int(at * rate)
        for i in range(rate * 2):
            t = i / rate
            phase = math.tau * freq * t
            amp = 5500 * (1 - math.exp(-190*t)) * math.exp(-3*t)
            track[start+i] += int(amp * (math.sin(phase) + .27*math.sin(2.68*phase)))
    if sys.byteorder == 'big':
        track.byteswap()
    with wave.open(str(folder/'tones.wav'), 'wb') as stream:
        stream.setparams((1, 2, rate, 0, 'NONE', ''))
        stream.writeframes(track.tobytes())


def _assemble(folder, width, height, captions, sound, title):
    """Use Blender's sequencer and bundled encoder, with type outside the camera frame."""
    cut = bpy.data.scenes.new('Pro Live · Breakdown')
    bpy.context.window.scene = cut
    cut.view_settings.view_transform = 'Standard'
    cut.frame_start, cut.frame_end = 1, 300
    r = cut.render
    r.fps, r.fps_base = 30, 1
    unit = width / 1080
    top = round(200*unit) if captions else 0
    bottom = round(370*unit) if captions else 0
    total = (height + top + bottom + 1) // 2 * 2
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, total, 100
    r.image_settings.file_format = 'FFMPEG'
    r.ffmpeg.format, r.ffmpeg.codec = 'MPEG4', 'H264'
    r.ffmpeg.constant_rate_factor = 'HIGH'
    r.ffmpeg.audio_codec = 'AAC' if sound else 'NONE'
    r.filepath = str(folder/'breakdown.mp4')
    r.use_file_extension = False
    strips = cut.sequence_editor_create().strips
    if sound:
        _chimes(folder)
        strips.new_sound('Chimes', str(folder/'tones.wav'), 1, 1)
    def solid(name, channel, y, size, start=1, end=301):
        bar = strips.new_effect(name, 'COLOR', channel, start, frame_end=end)
        bar.color = (.031, .067, .106)
        bar.blend_type = 'ALPHA_OVER'
        bar.transform.scale_y = size/total
        bar.transform.offset_y = y-total/2
        return bar

    def label(text, channel, y, size, start=1, end=301, accent=False, right=False):
        line = strips.new_effect(text, 'TEXT', channel, start, frame_end=end)
        line.text = text
        line.font_size = size*unit
        line.anchor_x = 'RIGHT' if right else 'LEFT'
        line.location = (.94 if right else .06, y/total)
        line.use_bold = size >= 48
        line.color = (.94, .78, .52, 1) if accent else (.94, .96, .99, 1)
        return line

    if captions:
        solid('Header', 12, total-top/2, top+2)
        solid('Footer', 13, bottom/2, bottom+2)
        label(title or '制作过程', 14, total-top/2, 43)
        label('C G   /   B R E A K D O W N', 15, total-top/2, 26, accent=True, right=True)
    starts = (1, 47, 102, 155, 222, 301)
    previous = None
    for i, (name, en, note) in enumerate(STAGES):
        start, end = starts[i:i+2]
        image = strips.new_image(name, str(folder/f'{i}.png'), i+2, start)
        image.frame_final_duration = min(end+23, 301)-start
        image.transform.offset_y = (bottom-top)/2
        for frame, scale in ((1, 1.), (110, 1.035), (185, 1.16), (286, 1.)):
            for axis in ('scale_x', 'scale_y'):
                setattr(image.transform, axis, scale)
                image.transform.keyframe_insert(data_path=axis, frame=frame)
        if previous:
            wipe = strips.new_effect('Reveal', 'WIPE', 8, start, input1=previous, input2=image)
            wipe.blur_width = .055 if i in (1, 3) else .72
            wipe.angle = -.24 if i == 3 else .12
        previous = image
        if captions:
            label(f'0{i+1}', 16, 254*unit, 52, start, end, True)
            label(name, 17, 254*unit, 58, start, end).location.x = .166
            label(en, 18, 254*unit, 32, start, end, True, True)
            label(note, 19, 156*unit, 42, start, end)
            for k in range(5):
                bar = solid('Step', 20+k, 82*unit, max(2, 5*unit), start, end)
                bar.transform.scale_x = .162
                bar.transform.offset_x = (k-2)*width*.178
                bar.color = (.94,.78,.52) if k <= i else (.18,.25,.32)
    if 'FINISHED' not in bpy.ops.render.render(animation=True, scene=cut.name):
        raise RuntimeError('视频编码失败')


def _worker(folder):
    config = json.loads((folder/'job.json').read_text(encoding='utf8'))
    scene = bpy.data.scenes[config['scene']]
    bpy.context.window.scene = scene
    layer = scene.view_layers[config['layer']]
    bpy.context.window.view_layer = layer
    r = scene.render
    ratio = r.resolution_y*r.pixel_aspect_y / (r.resolution_x*r.pixel_aspect_x)
    width = config['width']
    height = max(8, round(width*ratio/2)*2)
    _passes(scene, folder, width, height, layer)
    _assemble(folder, width, height, config['captions'], config['sound'], config['title'])


_job = None
_message = ''
_last_output = None


class BreakdownJob:
    def __init__(self, context):
        wm = context.window_manager
        if not Path(__file__).is_file():
            raise ValueError('请先从磁盘安装 Blender Pro Live 插件')
        scene = context.scene
        r = scene.render
        if not .25 <= r.resolution_y*r.pixel_aspect_y / (r.resolution_x*r.pixel_aspect_x) <= 3:
            raise ValueError('请使用宽高比在 1:3 与 4:1 之间的画幅')
        if context.mode != 'OBJECT':
            raise ValueError('请先切换到物体模式')
        if not any(o.type in {'MESH','SURFACE','CURVE','FONT','META','VOLUME','CURVES'}
                   or o.is_instancer for o in context.view_layer.objects if not o.hide_render):
            raise ValueError('当前视图层没有可渲染的模型')
        root = Path(bpy.path.abspath(wm.prolive_folder)) if wm.prolive_folder else (
            Path(bpy.data.filepath).parent if bpy.data.filepath else Path.home())
        self.output = root.expanduser().resolve() / 'blender-pro-output'
        if self.output.is_symlink():
            raise ValueError('请选择普通输出目录')
        self.output.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='prolive-')
        self.folder = Path(self.temp.name)
        self.cancelled = False
        config = dict(scene=scene.name, layer=context.view_layer.name,
                      title=wm.prolive_title.strip()[:10], width=int(wm.prolive_size),
                      captions=wm.prolive_captions, sound=wm.prolive_sound)
        (self.folder/'job.json').write_text(json.dumps(config), encoding='utf8')
        copy = self.folder/'snapshot.blend'
        result = bpy.ops.wm.save_as_mainfile(filepath=str(copy), copy=True,
                                            check_existing=False, relative_remap=True)
        if 'FINISHED' not in result or not copy.is_file():
            raise RuntimeError('无法创建临时场景副本')
        with (self.folder/'render.log').open('wb') as log:
            self.process = subprocess.Popen([
                bpy.app.binary_path, '-b', '--factory-startup', '--disable-autoexec',
                str(copy), '--python-exit-code', '1', '-P', str(Path(__file__).resolve()),
                '--', '--prolive-breakdown', str(self.folder)
            ], stdout=log, stderr=subprocess.STDOUT)

    def cancel(self):
        self.cancelled = True
        if self.process.poll() is None:
            self.process.kill()

    def collect(self):
        global _message, _last_output
        movie = self.folder/'breakdown.mp4'
        if self.cancelled:
            _message = '已取消导出'
            return
        success = self.process.returncode == 0 and movie.is_file() and movie.stat().st_size > 0
        base = time.strftime('Breakdown-%Y%m%d-%H%M%S-')
        source = movie if success else self.folder/'render.log'
        with tempfile.NamedTemporaryFile(prefix=base, suffix=source.suffix, dir=self.output,
                                         delete=False) as dest:
            try:
                with source.open('rb') as stream:
                    shutil.copyfileobj(stream, dest)
            except Exception:
                dest.close()
                Path(dest.name).unlink(missing_ok=True)
                raise
        _last_output = Path(dest.name)
        _message = '已导出 MP4' if success else '导出失败，请查看日志'


def _refresh():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


def _poll_export():
    global _job, _message
    if not _job:
        return None
    if _job.process.poll() is None:
        count = len(list(_job.folder.glob('*.png')))
        _message = f'渲染阶段图 {count} / 5' if count < 5 else '合成视频中…'
        _refresh()
        return .5
    try:
        _job.collect()
    except Exception as exc:
        _message = f'导出失败 · {exc}'
        traceback.print_exc()
    finally:
        _job.temp.cleanup()
        _job = None
    _refresh()
    return None


class PROLIVE_OT_breakdown(bpy.types.Operator):
    bl_idname = 'prolive.breakdown'
    bl_label = '一键导出制作过程'
    bl_description = '用当前帧的临时场景副本生成五阶段 MP4，保留当前工程'

    def execute(self, context):
        global _job, _message, _last_output
        if _job:
            self.report({'WARNING'}, '已有导出任务')
            return {'CANCELLED'}
        try:
            _job = BreakdownJob(context)
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        _last_output = None
        _message = '正在准备场景…'
        bpy.app.timers.register(_poll_export, first_interval=.5, persistent=True)
        _refresh()
        return {'FINISHED'}


class PROLIVE_OT_cancel(bpy.types.Operator):
    bl_idname = 'prolive.cancel_breakdown'
    bl_label = '取消导出'

    def execute(self, context):
        if _job:
            _job.cancel()
        return {'FINISHED'}


class PROLIVE_PT_breakdown(bpy.types.Panel):
    bl_label = '制作过程 · Breakdown'
    bl_idname = 'PROLIVE_PT_breakdown'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Pro Live'

    def draw(self, context):
        layout, wm = self.layout, context.window_manager
        layout.label(text='线框 → 灰模 → 布光 → 色彩 → 成品')
        if _job:
            layout.operator('prolive.cancel_breakdown', icon='CANCEL')
        else:
            if wm.prolive_captions:
                layout.prop(wm, 'prolive_title')
            row = layout.row(align=True)
            row.prop(wm, 'prolive_captions')
            row.prop(wm, 'prolive_sound')
            layout.prop(wm, 'prolive_size', expand=True)
            layout.prop(wm, 'prolive_folder')
            if not wm.prolive_folder:
                layout.label(text='默认存到工程旁' if bpy.data.filepath else '默认存到用户主目录')
            layout.operator('prolive.breakdown', text='一键导出 MP4 · 10 秒', icon='RENDER_ANIMATION')
        if _message:
            layout.label(text=_message)
        if _last_output:
            layout.label(text=_last_output.name)
            layout.operator('wm.path_open', text='打开输出目录', icon='FILE_FOLDER').filepath = str(_last_output.parent)


_CLASSES = (PROLIVE_OT_control, PROLIVE_PT_view, PROLIVE_OT_breakdown,
            PROLIVE_OT_cancel, PROLIVE_PT_breakdown)


def register():
    wm = bpy.types.WindowManager
    wm.prolive_title = bpy.props.StringProperty(name='片名', default='制作过程')
    wm.prolive_folder = bpy.props.StringProperty(name='目录', subtype='DIR_PATH')
    wm.prolive_size = bpy.props.EnumProperty(name='宽度', items=[
        ('540', '预览 540', '宽 540 像素'), ('1080', '高清 1080', '宽 1080 像素')], default='1080')
    wm.prolive_captions = bpy.props.BoolProperty(name='中文说明', default=True)
    wm.prolive_sound = bpy.props.BoolProperty(name='音效', default=True)
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    global _job
    control('STOP')
    if bpy.app.timers.is_registered(_poll_export):
        bpy.app.timers.unregister(_poll_export)
    if _job:
        _job.cancel()
        _job.process.wait()
        _job.temp.cleanup()
        _job = None
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
    for key in ('title', 'folder', 'size', 'captions', 'sound'):
        delattr(bpy.types.WindowManager, 'prolive_' + key)


if __name__ == '__main__':
    if bpy.app.background and sys.argv[-3:-1] == ['--', '--prolive-breakdown']:
        _worker(Path(sys.argv[-1]))
    else:
        register()
