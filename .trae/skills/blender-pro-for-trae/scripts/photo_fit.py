# SPDX-License-Identifier: GPL-3.0-or-later
"""Build editable meshes from photo-space landmarks identified by the TRAE vision model."""
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector


def _numbers(values, count):
    values = tuple(map(float, values))
    if len(values) != count or not all(math.isfinite(v) for v in values):
        raise ValueError('请检查坐标和尺寸')
    return values


def _geometry(part):
    # Coordinates here are in image pixels, with world Z pointing up.
    kind = part.get('kind')
    if kind not in ('loft', 'disc', 'cylinder', 'box', 'ellipsoid'):
        raise ValueError('未知部件类型 ' + str(kind))
    if not part.get('name') or not isinstance(part['name'], str):
        raise ValueError('请为部件命名')
    if kind == 'loft':
        rows = [_numbers(row, 5) for row in part.get('rows', [])]
        if not 2 <= len(rows) <= 256 or any(a[0] >= b[0] for a, b in zip(rows, rows[1:])):
            raise ValueError('截面须从上到下排列，高度不能重复')
        verts, faces, n = [], [], 64
        sections = list(reversed(rows))
        wall, = _numbers([part.get('wall_px', 0)], 1)
        if wall:
            floor = rows[-1][0] - wall
            if wall < 0 or floor <= rows[0][0]:
                raise ValueError('壁厚必须为正且小于器物高度')
            # Return down the inside, interpolating a flat floor one wall above the base.
            for previous, current in zip(rows, rows[1:]):
                y, left, right, depth, center = previous
                if min(right-left, depth) <= 2*wall:
                    raise ValueError('壁厚超过截面半径')
                sections.append((y, left+wall, right-wall, depth-2*wall, center))
                if current[0] >= floor:
                    t = (floor-y)/(current[0]-y)
                    _, left, right, depth, center = [a+t*(b-a) for a,b in zip(previous, current)]
                    if min(right-left, depth) <= 2*wall:
                        raise ValueError('底部截面过小')
                    sections.append((floor, left+wall, right-wall, depth-2*wall, center))
                    break
        for y, left, right, depth, center in sections:
            if left >= right or depth <= 0:
                raise ValueError('截面宽度和厚度必须大于零')
            start = len(verts)
            for i in range(n):
                angle = math.tau * i / n
                verts.append(((left+right + (right-left)*math.cos(angle))/2,
                              center + depth*math.sin(angle)/2, -y))
                if start:
                    a, b = start + i, start + (i+1) % n
                    faces.append((a-n, b-n, b, a))
        faces += [tuple(reversed(range(n))), tuple(range(start, start+n))]
        return verts, faces
    if 'box' not in part or 'depth' not in part:
        raise ValueError('请填入部件外框与厚度')
    left, top, right, bottom = _numbers(part['box'], 4)
    depth, center = _numbers((part['depth'], part.get('center', 0)), 2)
    w, h = right-left, bottom-top
    if min(w, h, depth) <= 0:
        raise ValueError('部件宽、高和厚度必须大于零')
    bm = bmesh.new()
    try:
        if kind == 'box':
            bmesh.ops.create_cube(bm, size=2)
        elif kind == 'ellipsoid':
            bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=1)
        elif kind in ('disc', 'cylinder'):
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=64,
                                  radius1=1, radius2=1, depth=2)
            if kind == 'disc':
                bm.transform(Matrix.Rotation(math.pi/2, 4, 'X'))
        bm.verts.index_update()
        verts = [(left+w*(1+v.co.x)/2, center+depth*v.co.y/2,
                  -bottom+h*(1+v.co.z)/2) for v in bm.verts]
        return verts, [tuple(v.index for v in f.verts) for f in bm.faces]
    finally:
        bm.free()


def measure(name):
    """Reproject evaluated meshes to the original front-view pixel coordinate system."""
    group = bpy.data.collections[name]
    origin = Vector(group['origin'])
    scale = group['units_per_px']
    x0, y0 = group['anchor_px']
    graph = bpy.context.evaluated_depsgraph_get()
    report = {}
    for obj in group.objects:
        if obj.type != 'MESH':
            continue
        evaluated = obj.evaluated_get(graph)
        points = [(evaluated.matrix_world @ v.co - origin) / scale for v in evaluated.data.vertices]
        if not points:
            report[obj.name] = None
            continue
        actual = [x0+min(p.x for p in points), y0-max(p.z for p in points),
                  x0+max(p.x for p in points), y0-min(p.z for p in points)]
        report[obj.name] = {'bounds_px': [round(v, 2) for v in actual]}
        if 'target_px' in obj:
            report[obj.name]['delta_px'] = [round(v-t, 2) for v, t in zip(actual, obj['target_px'])]
    return report


def _load(path):
    file = Path(path).resolve(strict=True)
    if file.suffix.lower() not in ('.jpg', '.jpeg', '.png', '.webp') or not file.is_file():
        raise ValueError('请选择 JPG、PNG 或 WebP 照片')
    return bpy.data.images.load(str(file), check_existing=False)


def build(path, frame, parts, height_cm=0, reference=True, image_size=None):
    """frame and boxes are [left, top, right, bottom], origin at the upper left."""
    scene = bpy.context.scene
    if bpy.context.mode != 'OBJECT':
        raise ValueError('请切换到物体模式')
    x1, top, x2, bottom = _numbers(frame, 4)
    if not 0 < len(parts) <= 128 or not 0 <= height_cm <= 100000 or x2 <= x1 or bottom <= top:
        raise ValueError('请检查主体范围、部件数和高度')
    if path:
        image = _load(path)
    else:
        width, height = _numbers(image_size, 2)
        image = None
    group = None
    meshes, materials = [], []
    try:
        if image:
            width, height = image.size
        if x1 < 0 or top < 0 or x2 > width or bottom > height:
            raise ValueError(f'主体框超出原图 {width}×{height}，请换算到原图像素')
        scale = (height_cm / (100 * scene.unit_settings.scale_length) if height_cm else 1) / (bottom-top)
        x0 = (x1+x2)/2
        origin = scene.cursor.location.copy()
        group = bpy.data.collections.new('照片建模 · ' + (Path(path).stem if path else '附件'))
        scene.collection.children.link(group)
        group['origin'], group['anchor_px'], group['units_per_px'] = list(origin), [x0, bottom], scale
        group['height_cm'] = height_cm
        group['depth_source'] = '单图估算'
        for part in parts:
            vertices, faces = _geometry(part)
            bounds = [min(x for x,y,z in vertices), -max(z for x,y,z in vertices),
                      max(x for x,y,z in vertices), -min(z for x,y,z in vertices)]
            cx, cz = (bounds[0]+bounds[2])/2, -(bounds[1]+bounds[3])/2
            cy = (min(y for x,y,z in vertices)+max(y for x,y,z in vertices))/2
            mesh = bpy.data.meshes.new(part['name'])
            meshes.append(mesh)
            mesh.from_pydata([((x-cx)*scale, (y-cy)*scale, (z-cz)*scale) for x,y,z in vertices], [], faces)
            mesh.update()
            obj = bpy.data.objects.new(part['name'], mesh)
            group.objects.link(obj)
            obj.location = origin + Vector((cx-x0, cy, cz+bottom))*scale
            if part.get('wall_px'):
                obj['estimated_wall_px'] = float(part['wall_px'])
            obj['target_px'] = _numbers(part.get('box', bounds), 4)
            if part['kind'] != 'box':
                for f in mesh.polygons:
                    f.use_smooth = len(f.vertices) <= 4
            if part.get('bevel', 0):
                bevel, = _numbers([part['bevel']], 1)
                if bevel <= 0:
                    raise ValueError('圆角必须为正值')
                mod = obj.modifiers.new('边缘圆角', 'BEVEL')
                mod.width, mod.segments = bevel*scale, 4
            if 'rgb' in part:
                rgb = _numbers(part['rgb'], 3)
                if min(rgb) < 0 or max(rgb) > 255:
                    raise ValueError('颜色须在 0 到 255 之间')
                mat = bpy.data.materials.new(part['name'])
                materials.append(mat)
                mat.diffuse_color = [((v/255+.055)/1.055)**2.4 if v > 10 else v/3294.6 for v in rgb]+[1]
                mesh.materials.append(mat)
        if reference and image:
            ref = bpy.data.objects.new('参考图 · 正视叠加', None)
            group.objects.link(ref)
            ref.empty_display_type = 'IMAGE'
            ref.data = image
            ref.empty_display_size = max(width, height)*scale
            ref.location = origin + Vector((width/2-x0, 0, bottom-height/2))*scale
            ref.rotation_euler.x = math.pi/2
            ref.empty_image_depth = 'FRONT'
            ref.show_empty_image_only_axis_aligned = True
            ref.show_empty_image_perspective = False
            ref.use_empty_image_alpha = True
            ref.color[3] = .35
            ref.hide_render = True
        bpy.context.view_layer.update()
        return {'collection': group.name, 'image_px': [width, height], 'parts': measure(group.name),
                'scale': '按输入高度' if height_cm else '相对比例', 'depth': '估算'}
    except Exception:
        if group:
            for obj in list(group.objects):
                bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.collections.remove(group)
        for mesh in meshes:
            bpy.data.meshes.remove(mesh)
        for mat in materials:
            bpy.data.materials.remove(mat)
        raise
    finally:
        if image and not image.users:
            bpy.data.images.remove(image)


def _profile(image, tolerance):
    """Read left/right edges of one upright, near-symmetric, solid silhouette."""
    import numpy as np
    width, height = image.size
    if min(width, height) < 24 or width*height > 25_000_000:
        raise ValueError('轮廓识别要求短边至少 24 像素，总像素不超过 2500 万')
    pixels = np.empty(width*height*4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    # Blender stores rows bottom-up. Limit the working mask to about two megapixels.
    step = max(1, math.ceil(max(width, height)/1600))
    sample = pixels.reshape(height, width, 4)[::-1][::step, ::step]
    if sample[:, :, 3].min() < .5:
        mask = sample[:, :, 3] >= .5
    else:
        rgb = np.sqrt(np.maximum(sample[:, :, :3], 0))
        border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
        background = np.median(border, axis=0)
        noise = np.percentile(np.max(abs(border-background), axis=1), 95)
        limit = max(.035, min(.12, noise*2)) if tolerance is None else tolerance
        mask = np.max(np.abs(rgb - background), axis=2) > limit
    if max(edge.mean() for edge in [mask[0], mask[-1], mask[:, 0], mask[:, -1]]) > .05:
        raise ValueError('背景复杂或主体触边，请按照片分件建模')
    # Suppress isolated specks without assuming a white or transparent background.
    padded = np.pad(mask, 1)
    mask = sum(padded[i:i+mask.shape[0], j:j+mask.shape[1]].astype('u1')
               for i in range(3) for j in range(3)) >= 5
    ys = np.flatnonzero(mask.sum(axis=1) >= 3)
    if len(ys) < 12 or np.diff(ys).max() > 2:
        raise ValueError('未找到连续主体，请按照片分件建模')
    left = mask[ys].argmax(axis=1)
    right = mask.shape[1] - mask[ys, ::-1].argmax(axis=1)
    centers = (left+right)/2
    axis = np.median(centers)
    widths = right-left
    if (np.percentile(abs(centers-axis), 95) > .035*widths.max()
            or mask[ys].sum() < .8*widths.sum()):
        raise ValueError('轮廓偏斜、遮挡或存在明显孔洞，请按照片分件建模')
    # Remove single-row noise. Keep samples at high curvature instead of uniform decimation.
    widths = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(widths, 1, mode='edge'), 3), axis=1)
    radius = min(12, len(ys)//90)
    if radius:
        kernel = np.exp(-np.linspace(-2, 2, 2*radius+1)**2 / 2)
        widths = np.convolve(np.pad(widths, radius, mode='edge'), kernel/kernel.sum(), mode='valid')
    rows = ys.astype(float) + .5
    rows[0], rows[-1] = ys[0], ys[-1]+1
    keep = {0, len(ys)-1, int(widths.argmax())}
    while len(keep) < 128:
        ids = sorted(keep)
        error = abs(widths - np.interp(rows, rows[ids], widths[ids]))
        if error.max() <= .75:
            break
        keep.add(int(error.argmax()))
    profile = [[float(rows[i]*step), float((axis-widths[i]/2)*step), float((axis+widths[i]/2)*step),
                float(widths[i]*step), 0] for i in sorted(keep)]
    frame = [min(r[1] for r in profile), profile[0][0], max(r[2] for r in profile), profile[-1][0]]
    return frame, profile, step


def trace(path, height_cm=0, tolerance=None, rgb=None, wall_px=0):
    """Infer a circular cross section only for a single front-facing turned body."""
    if tolerance is not None and not 0 < tolerance < 1:
        raise ValueError('背景阈值须在 0 与 1 之间')
    image = _load(path)
    try:
        frame, rows, step = _profile(image, tolerance)
    finally:
        bpy.data.images.remove(image)
    part = dict(name='回转主体', kind='loft', rows=rows, wall_px=wall_px)
    if rgb is not None:
        part['rgb'] = rgb
    result = build(path, frame, [part], height_cm)
    result.update(profile_samples=len(rows), sample_step_px=step, frame_px=frame, depth='假设水平截面为圆，壁厚为估算' if wall_px else '假设水平截面为圆，内部实心')
    return result


def project(camera, targets, image_size):
    """Compare independent image boxes against actual mesh projections from a matched camera."""
    width, height = _numbers(image_size, 2)
    if min(width, height) <= 0:
        raise ValueError('画幅无效')
    graph = bpy.context.evaluated_depsgraph_get()
    cam = bpy.context.scene.objects[camera].evaluated_get(graph)
    if cam.type != 'CAMERA' or cam.data.type not in {'PERSP', 'ORTHO'}:
        raise ValueError('请指定已匹配的透视或正交相机')
    matrix = cam.calc_matrix_camera(graph, x=int(width), y=int(height)) @ cam.matrix_world.normalized().inverted()
    report = {}
    for name, target in targets.items():
        obj = bpy.context.scene.objects[name].evaluated_get(graph)
        if obj.type != 'MESH' or not obj.data.vertices:
            raise ValueError('需要非空网格 ' + name)
        transform = matrix @ obj.matrix_world
        left, top, right, bottom = math.inf, math.inf, -math.inf, -math.inf
        for vertex in obj.data.vertices:
            x, y, z, w = transform @ vertex.co.to_4d()
            if w <= 0 or abs(z) > w:
                raise ValueError('网格超出相机前后裁剪范围 ' + name)
            u, v = (1+x/w)*width/2, (1-y/w)*height/2
            left, top, right, bottom = min(left,u), min(top,v), max(right,u), max(bottom,v)
        actual = [left, top, right, bottom]
        report[name] = {'bounds_px': [round(v, 2) for v in actual],
                        'delta_px': [round(v-t, 2) for v,t in zip(actual, _numbers(target, 4))]}
    return report
