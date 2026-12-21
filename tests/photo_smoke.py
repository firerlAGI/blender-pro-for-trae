"""Blender 4.5 background smoke test. No external packages, network or saved scene."""
from pathlib import Path
import math
import runpy
import tempfile

import bmesh
import bpy
import numpy as np

root = Path(__file__).resolve().parents[1]
api = runpy.run_path(str(root/'.trae/skills/blender-pro-for-trae/scripts/photo_fit.py'))
scene = bpy.context.scene
original = set(scene.objects)
camera = scene.camera
scene.unit_settings.scale_length = .01
scene.cursor.location = (3, 4, 5)


def counts():
    return tuple(len(data) for data in (bpy.data.objects, bpy.data.meshes, bpy.data.collections,
                                        bpy.data.materials, bpy.data.images))


def check_meshes(group):
    for obj in group.objects:
        if obj.type != 'MESH':
            continue
        mesh = bmesh.new()
        mesh.from_mesh(obj.data)
        assert all(e.is_manifold and e.is_contiguous for e in mesh.edges), obj.name
        assert mesh.calc_volume(signed=True) > 0, obj.name
        assert min(f.calc_area() for f in mesh.faces) > 1e-10
        mesh.free()


def write_image(path, alpha=False, blank=False):
    image = bpy.data.images.new('test', 320, 240, alpha=True)
    pixels = np.ones((240, 320, 4), dtype='f')
    if alpha:
        pixels[:, :, 3] = 0
    if not blank:
        for y in range(20, 220):
            radius = round(40 + 30 * math.sin((y-20)*math.pi/200))
            pixels[y, 160-radius:160+radius] = [.06, .24, .66, 1]
    image.pixels.foreach_set(pixels.ravel())
    image.filepath_raw = str(path)
    image.file_format = 'PNG' if alpha else 'JPEG'
    image.save()
    bpy.data.images.remove(image)


with tempfile.TemporaryDirectory() as tmp:
    image = Path(tmp)/'照片 测试.jpg'
    png = Path(tmp)/'透明.png'
    write_image(image)
    write_image(png, alpha=True)
    for path in (image, png):
        report = api['trace'](path, height_cm=30, wall_px=4 if path == png else 0)
        group = bpy.data.collections[report['collection']]
        check_meshes(group)
        body, ref = group.objects
        if path == png:
            assert body['estimated_wall_px'] == 4
            assert not any(len(f.vertices) > 4 and f.center.z > 0 for f in body.data.polygons)
        assert abs(body.dimensions.z - 30) < .001
        assert ref.hide_render and ref.type == 'EMPTY' and ref.data.size[:] == (320, 240)
        assert max(abs(a-b) for a,b in zip(report['frame_px'], (90,20,230,220))) <= 2, report
    parts = [dict(kind='box', name='外壳', box=[60,20,260,220], depth=60, rgb=[42,80,200], bevel=4),
             dict(kind='disc', name='旋钮', box=[190,60,230,100], depth=20, center=-40),
             dict(kind='ellipsoid', name='球', box=[80,60,140,120], depth=60),
             dict(kind='cylinder', name='柱', box=[80,140,140,200], depth=60)]
    before = counts()
    for bad in [dict(kind='unknown'), dict(parts[1], depth=0), dict(parts[1], rgb=[256,0,0]),
                dict(kind='loft', rows=[[0,0,10,10,0],[0,0,10,10,0]])]:
        try:
            api['build'](image, [60,20,260,220], [parts[0], bad])
            assert False, bad
        except ValueError:
            assert counts() == before
    write_image(image, blank=True)
    try:
        api['trace'](image)
        assert False
    except ValueError:
        assert counts() == before
    result = api['build'](None, [60,20,260,220], parts, image_size=(320,240))
    group = bpy.data.collections[result['collection']]
    check_meshes(group)
    assert len(group.objects) == 4
    assert all(max(map(abs, part['delta_px'])) < .02 for part in result['parts'].values()), result
    obj = group.objects[0]
    assert abs(obj.dimensions.z-1) < .0001
    obj.location.x += .025
    bpy.context.view_layer.update()
    assert api['measure'](group.name)[obj.name]['delta_px'] == [5, 0, 5, 0]
    data = bpy.data.cameras.new('单独相机')
    cam = bpy.data.objects.new('单独相机', data)
    scene.collection.objects.link(cam)
    cam.location = (3, -5, 5.5)
    cam.rotation_euler.x = math.pi/2
    data.type, data.ortho_scale = 'ORTHO', 1.6
    bpy.context.view_layer.update()
    target = {obj.name: [60,20,260,220]}
    check = api['project'](cam.name, target, (320,240))
    assert check[obj.name]['delta_px'] == [5,0,5,0], check
    data.type, data.lens = 'PERSP', 50
    bpy.context.view_layer.update()
    check = api['project'](cam.name, target, (320,240))
    assert 130 < check[obj.name]['bounds_px'][0] < 140, check
    assert scene.camera == camera and original.issubset(scene.objects)
    print('PASS photo geometry, scale, opacity, rollback, projection')
