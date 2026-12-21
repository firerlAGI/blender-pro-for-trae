"""Blender 4.5+: blender -b --disable-autoexec model.blend -P review.py -- OUT
Run on a single, static asset in a disposable background process. Never saves the scene.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent / 'vendor'))
import qa_check


def normalized_asset(scene):
    deps = bpy.context.evaluated_depsgraph_get()
    sources = [o for o in bpy.context.view_layer.objects if o.visible_get()
               and not o.hide_render and o.type in {'MESH', 'CURVE', 'SURFACE', 'FONT'}]
    if not sources:
        raise ValueError('No visible geometry in active view layer')
    meshes, corners = [], []
    for obj in sources:
        ob = obj.evaluated_get(deps)
        if ob.type == 'MESH':
            meshes.append(obj.name)
        corners.extend(ob.matrix_world @ Vector(p) for p in ob.bound_box)
    lo, hi = (Vector(func(c[i] for c in corners) for i in range(3)) for func in (min, max))
    span = max(hi-lo)
    if span <= 0:
        raise ValueError('Zero extent')
    return meshes, [o.name for o in sources if o.name not in meshes], span, (lo+hi)/2, hi-lo


def audit(meshes, span):
    if not meshes:
        return {'pass': False, 'skipped': ['no meshes']}
    # Distances normalized to longest side, independent of imported units.
    eps, tol = span * 0.00001, span * 0.0005
    return dict(qa_check.run(objects=meshes, profile='render', uv=False,
                             eps=eps, tol=tol, max_tris=300000), eps=eps, tol=tol)


def neutral(scene, center, span):
    for o in scene.objects:
        if o.type == 'LIGHT':
            o.hide_render = True
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 6
    scene.cycles.use_denoising = True
    scene.cycles.seed = 11
    scene.render.resolution_x, scene.render.resolution_y = 840, 630
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = True
    scene.render.use_compositing = scene.render.use_sequencer = False
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = -1.15
    scene.view_settings.gamma = 1
    scene.world = bpy.data.worlds.new('Review world')
    scene.world.color = (.42, .42, .42)
    mat = bpy.data.materials.new('Clay')
    mat.use_nodes = True
    shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = (.52, .52, .52, 1)
    shader.inputs['Roughness'].default_value = .66
    bpy.context.view_layer.material_override = mat

    def place(data, offset):
        obj = bpy.data.objects.new(data.name, data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(offset) * span
        obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()
        return obj

    for loc, power, radius in [((-1.4,-1.8,2.4),125,1.6), ((1.5,-.8,1),30,1.2),
                               ((.4,1.6,2),100,1.25)]:
        light = bpy.data.lights.new('Studio', 'AREA')
        light.energy, light.size = power * span**2, radius * span
        place(light, loc)
    cam = bpy.data.cameras.new('Review')
    cam.type, cam.ortho_scale = 'ORTHO', 1.32 * span
    cam.clip_start, cam.clip_end = span*.01, span*20
    scene.camera = place(cam, (0,-4,0))
    return mat


def main():
    if not bpy.app.background:
        raise RuntimeError('Use a separate background process')
    p = argparse.ArgumentParser()
    p.add_argument('out', type=Path)
    p.add_argument('--audit-only', action='store_true')
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True, exist_ok=False)
    scene = bpy.context.scene
    meshes, other, span, center, bounds = normalized_asset(scene)
    data = dict(version=bpy.app.version_string, size=list(bounds), mesh_count=len(meshes),
                excluded_from_mesh_audit=other, qa=audit(meshes, span),
                sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest())
    if not args.audit_only:
        mat = neutral(scene, center, span)
        # One scale per asset and a shared projected bounding-box fit across all five shots.
        views = {'hero': (0.56,-1,.37), 'front': (0,-1,0), 'side': (1,0,0),
                 'back': (0,1,0), 'silhouette': (0,-1,0)}
        camera = scene.camera
        def aim(v):
            camera.location = center + Vector(v).normalized()*span*4
            camera.rotation_euler = (-Vector(v)).to_track_quat('-Z','Y').to_euler()
        scales = []
        for v in views.values():
            aim(v)
            rot = camera.rotation_euler.to_matrix().transposed()
            scales.extend(sum(abs(rot[i][j])*bounds[j] for j in range(3))*a
                          for i,a in [(0,1),(1,4/3)])
        camera.data.ortho_scale = data['ortho_scale'] = max(scales)*1.08
        for key,v in views.items():
            aim(v)
            if key == 'silhouette':
                nodes = mat.node_tree.nodes
                black = nodes.new('ShaderNodeEmission')
                black.inputs['Color'].default_value = (0,0,0,1)
                out = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
                mat.node_tree.links.new(black.outputs[0],out.inputs['Surface'])
                scene.cycles.samples = 2
            scene.render.filepath = str((args.out/(key+'.png')).resolve())
            bpy.ops.render.render(write_still=True)
    (args.out/'metrics.json').write_text(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
