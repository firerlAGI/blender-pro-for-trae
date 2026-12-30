"""Isolated Blender 4.5+ process. Snapshots a single optional mesh assembly, never saves the input."""
import json
from pathlib import Path
import runpy
import sys
import tempfile

import bpy
from mathutils import Vector

R = runpy.run_path(str(Path(__file__).with_name('film_render.py')))
D, F, require, record = R['D'], R['F'], R['require'], R['record']


def source(plan, exclude):
    """Map the model's two-unit stage to the unmodified asset's native coordinates."""
    deps = bpy.context.evaluated_depsgraph_get()
    meshes = [o.evaluated_get(deps) for o in bpy.context.view_layer.objects
              if o.type == 'MESH' and not o.hide_render and o.name not in exclude]
    require(meshes, '素材缺少可渲染的网格')
    points = [o.matrix_world @ Vector(p) for o in meshes for p in o.bound_box]
    lo = Vector(map(min, zip(*points)))
    hi = Vector(map(max, zip(*points)))
    unit = (hi-lo).z/2
    require(0.001 <= unit <= 100, '主体高度超出范围，调整源文件的单位')
    plan['actors']['hero'].update(meshes=sorted(o.name for o in meshes), pivot=list((hi+lo)*.5))

    def scale(v):
        v[:] = [round(x*unit, 10) for x in v]

    for actor in plan['actors'].values():
        if 'size' in actor:
            scale(actor['size'])
    for shot in plan['shots']:
        for _, eye, aim, _ in shot['camera']:
            scale(eye)
            scale(aim)
        for keys in shot['moves'].values():
            for pose in keys:
                scale(pose[1])
    return unit


def inspect_asset(root):
    """Neutral reference stills of the two sides, using the same pivot as the final takes."""
    job = D['read'](root/'job.json')
    plan = dict(actors={'hero': dict(shape='asset')}, shots=[])
    unit = source(plan, job['exclude'])
    hero = plan['actors']['hero']
    origin = Vector(hero['pivot'])
    deps = bpy.context.evaluated_depsgraph_get()
    sources = {n:bpy.context.scene.objects[n].evaluated_get(deps) for n in hero['meshes']}
    extents, centers = [], {}
    for name, obj in sources.items():
        corners = [(obj.matrix_world @ Vector(v) - origin)/unit for v in obj.bound_box]
        centers[name] = [round(c, 4) for c in sum(corners, Vector())/8]
        extents.extend(corners)
    size = [round(max(a)-min(a), 4) for a in zip(*extents)]
    scene = bpy.data.scenes.new('Asset views')
    D['_actors'](scene, plan, sources)
    D['_studio'](scene)
    cam = bpy.data.objects.new('Catalog', bpy.data.cameras.new('Catalog'))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = max(size[0], size[2])*unit*1.15
    cam.data.clip_start, cam.data.clip_end = .0001, 10000
    scene.collection.objects.link(cam)
    scene.camera = cam
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
    studio(scene, unit)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples, scene.cycles.max_bounces = 2, 3
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = 320
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    with tempfile.TemporaryDirectory(dir=str(root)) as tmp:
        for sign, name in [(-1,'view-minus-y.png'),(1,'view-plus-y.png')]:
            if R['valid_png'](root/name, [320,320]):
                continue
            cam.location = (0,sign*(size[1]+3)*unit,0)
            cam.rotation_euler = D['_look'](cam.location,[0,0,0]).to_euler()
            path = Path(tmp)/name
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            require(R['valid_png'](path,[320,320]), '素材检查图缺失')
            R['publish'](path,root/name)
    record(root/'asset-info.json',dict(size=size,centers=centers))


def studio(scene, unit):
    # Deep blue cyclorama in camera space. Ambient fill and softbox reflections are independent.
    world = scene.world
    world.use_nodes = True
    tree = world.node_tree
    new, link = tree.nodes.new, tree.links.new
    output = next(n for n in tree.nodes if n.type == 'OUTPUT_WORLD')
    coords = new('ShaderNodeTexCoord')
    dist = new('ShaderNodeVectorMath')
    dist.operation = 'DISTANCE'
    dist.inputs[1].default_value = (.52, .38, 0)
    link(coords.outputs['Window'], dist.inputs[0])
    ramp = new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (.036, .067, .117, 1)
    ramp.color_ramp.elements[1].color = (.0015, .003, .009, 1)
    ramp.color_ramp.elements[1].position = .64
    link(dist.outputs['Value'], ramp.inputs[0])
    bg = new('ShaderNodeBackground')
    link(ramp.outputs[0], bg.inputs['Color'])
    fill = new('ShaderNodeBackground')
    fill.inputs['Color'].default_value = (.085, .11, .17, 1)
    mix = new('ShaderNodeMixShader')
    link(new('ShaderNodeLightPath').outputs['Is Camera Ray'], mix.inputs[0])
    link(fill.outputs[0], mix.inputs[1])
    link(bg.outputs[0], mix.inputs[2])
    link(mix.outputs[0], output.inputs['Surface'])
    for obj in scene.objects:
        if obj.type == 'LIGHT':
            obj.data.energy *= .43
        if obj.type == 'MESH' and obj.parent and obj.parent.get('director_actor') and obj.scale[:] != (1.,1.,1.):
            # Apply the proxy dimensions before beveling so edges have constant width.
            from mathutils import Matrix
            obj.data.transform(Matrix.Diagonal((*obj.scale, 1)))
            obj.scale = (1, 1, 1)
            if len(obj.data.polygons) < 100:
                bevel = obj.modifiers.new('Rounded edges', 'BEVEL')
                bevel.width = min(unit*.025, min(obj.dimensions)*.085)
                bevel.segments = 4
                bevel.harden_normals = True
                obj.modifiers.new('Panel highlights', 'WEIGHTED_NORMAL')
    for i, (loc, energy, width, height, tint) in enumerate([
            ((-3.7,-3.4,4), 260, 3.6, 5.0, (1,.92,.84)),
            ((3.4,-2.2,1.4), 145, .85, 5, (.61,.8,1)),
            ((.8,2.6,3.3), 310, 3.4, .9, (.52,.77,1))]):
        light = bpy.data.lights.new('Softbox '+str(i), 'AREA')
        light.shape, light.size, light.size_y = 'RECTANGLE', unit*width, unit*height
        light.energy, light.color = energy*unit*unit, tint
        obj = bpy.data.objects.new(light.name, light)
        scene.collection.objects.link(obj)
        obj.location = Vector(loc)*unit
        obj.rotation_euler = D['_look'](loc, (0,0,0)).to_euler()


def lettering(scene, plan, font_path):
    """Pack anti-aliased caption plates, after Cycles denoising. Never embed a system font."""
    import blf
    import imbuf
    shots = [s for s in plan['shots'] if s['side'] != 'none' and (s['title'] or s['sub'])]
    if not shots:
        return
    font = 0
    if font_path or not all((s['title']+s['sub']).isascii() for s in shots):
        candidates = [font_path] if font_path else [
            '/System/Library/Fonts/STHeiti Medium.ttc', 'C:/Windows/Fonts/msyh.ttc',
            '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
            '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc']
        font = next((blf.load(p) for p in candidates if Path(p).is_file()), -1)
        require(font >= 0, '非英文字幕请在 render 指定能显示片中文字的 --font 本地字体路径')
    width, height = plan['size']
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    source_node = new('CompositorNodeRLayers')
    source_node.location = (-300,0)
    for n, shot in enumerate(shots):
        buf = imbuf.new((width, height))
        center = shot['side'] == 'center'
        with blf.bind_imbuf(font, buf):
            for i, string in enumerate([shot['title'], shot['sub']]):
                if not string:
                    continue
                size = height*(.048 if i else .103)
                blf.size(font, size)
                max_width = width*(.83 if center else .35)
                blf.size(font, max(1, size*min(1, max_width/max(1,blf.dimensions(font,string)[0]))))
                w, _ = blf.dimensions(font, string)
                left = (width-w)/2 if center else width*(.59 if shot['side']=='right' else .06)
                y = height*((.155 if center else .516) - (.085 if i else 0))
                for ox, oy in [(0,-1),(1,0),(-1,0),(0,1)]:
                    blf.position(font, round(left)+ox, round(y)+oy, 0)
                    blf.color(font,.002,.006,.014,.34)
                    blf.draw_buffer(font,string)
                blf.position(font, round(left), round(y), 0)
                blf.color(font, *([.78,.88,1.,1.] if i else [1.,1.,1.,1.]))
                blf.draw_buffer(font,string)
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp)/(shot['id']+'.png'))
            imbuf.write(buf, filepath=path)
            image = bpy.data.images.load(path)
            image.pack()
            image.filepath = '//titles/'+shot['id']+'.png'
        plate = new('CompositorNodeImage')
        plate.image, plate.label = image, shot['title']
        plate.location = (n*245,-430)
        gain = new('CompositorNodeExposure')
        gain.inputs['Exposure'].default_value = 1.35
        gain.location = (n*245,-215)
        link(plate.outputs[0],gain.inputs[0])
        mix = new('CompositorNodeAlphaOver')
        mix.label = shot['id']
        mix.location = (n*245,0)
        link(source_node.outputs[0],mix.inputs[1])
        link(gain.outputs[0],mix.inputs[2])
        source_node = mix
        fade = min(round(.3*plan['fps']), (shot['end']-shot['start'])//4)
        for f, v in [(shot['start']-1,0.),(shot['start']+fade,1.),(shot['end'],1.),(shot['end']+1,0.)]:
            mix.inputs[0].default_value = v
            mix.inputs[0].keyframe_insert('default_value',frame=f)
    output = new('CompositorNodeComposite')
    output.location = (len(shots)*245,0)
    link(source_node.outputs[0],output.inputs[0])


def make(root, font):
    out, frames = root/'output', root/'output/frames'
    step, data = F['state'](root)
    require(step == 'render', '缺少镜头')
    plan = F['plan'](data)
    require(D['read'](out/'source.json') == R['identity'](root, plan), '输入发生改变')
    unit = source(plan, data['job']['exclude']) if data['job']['asset'] else 1
    scene = D['build'](plan)
    bpy.context.window.scene = scene
    for old in list(bpy.data.scenes):
        if old != scene:
            bpy.data.scenes.remove(old)
    bpy.context.view_layer.update()
    studio(scene, unit)
    lettering(scene, plan, font)
    scene.render.use_persistent_data = True
    scene.cycles.samples = 3
    scene.cycles.max_bounces = 4
    scene.render.filepath = '//new-render/f'
    scene.frame_set(1)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.region_3d.view_perspective = 'CAMERA'
                area.spaces.active.overlay.show_overlays = False
                area.spaces.active.shading.color_type = 'MATERIAL'
    for name, obj in [('director',plan), ('stories',plan['stories']), ('choice',D['choose'](plan['stories'])),
                      ('cues',D['cues'](plan)), ('changes',D['changes'](plan))]:
        record(out/(name+'.json'), obj)
    bpy.data.texts.new('director.json').write(json.dumps(plan, indent=2, ensure_ascii=False))
    with tempfile.TemporaryDirectory(dir=str(out)) as scratch:
        tmp = Path(scratch)
        if not (out/'film.blend').exists():
            path = tmp/'film.blend'
            bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=False, copy=True)
            R['publish'](path, out/'film.blend')
        # Render cut boundaries first. A stopped or killed worker never publishes a partial PNG.
        priority = D['frames'](plan,'key')+D['frames'](plan,'board')
        full = D['frames'](plan,'full')
        points = {}
        for f in dict.fromkeys(priority+full):
            shot = next(s for s in plan['shots'] if s['start'] <= f <= s['end'])
            points[f] = D['_sample'](scene, shot, f)
            dest = frames/f'f{f:06d}.png'
            if R['valid_png'](dest, plan['size']):
                continue
            if dest.exists() or dest.is_symlink():
                require(dest.is_file() and not dest.is_symlink(), f'非法帧路径 {dest.name}')
                # A damaged checkpoint is never silently replaced or passed to the encoder.
                damaged = Path(tempfile.mkdtemp(prefix='damaged-', dir=str(out)))
                dest.rename(damaged/dest.name)
            path = tmp/dest.name
            scene.render.filepath = str(path)
            ok = bpy.ops.render.render(write_still=True, scene=scene.name)
            require('FINISHED' in ok and R['valid_png'](path, plan['size']), f'第 {f} 帧写入失败')
            R['publish'](path, dest)
    samples = [points[k] for k in full]
    record(frames/'framing.json', samples)
    if not (frames/'index.html').exists():
        with tempfile.TemporaryDirectory(dir=str(out)) as scratch:
            D['_review_page'](Path(scratch), plan, full, 'full', samples)
            R['publish'](Path(scratch)/'index.html', frames/'index.html')
    print('FILM FRAMES', len(samples), flush=True)


if __name__ == '__main__':
    folder, font_name, *mode = sys.argv[sys.argv.index('--')+1:]
    if mode == ['inspect']:
        inspect_asset(Path(folder))
    else:
        with R['lock'](Path(folder)/'output/blender.lock') as acquired:
            require(acquired, '已有 Blender 在处理此片')
            make(Path(folder), font_name)
