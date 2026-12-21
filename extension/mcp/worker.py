"""Fixed background operations. No user-specified Python or Blender operators."""
import json
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import TOOLS, SCRIPTS
sys.path.insert(0, str(TOOLS))
from check_assembly import export_meshes


def build(parts, target):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.length_unit = 'MILLIMETERS'
    scene.unit_settings.scale_length = 0.001
    for part in parts:
        mesh = bpy.data.meshes.new(part['name'])
        bm = bmesh.new()
        try:
            x, y, z = part['size_mm']
            bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((x, y, z, 1)))
            if part['radius_mm']:
                bmesh.ops.bevel(bm, geom=list(bm.edges), offset=part['radius_mm'],
                                segments=part['segments'], affect='EDGES', profile=0.5)
            bm.normal_update()
            if not all(e.is_manifold for e in bm.edges):
                raise ValueError('Non-manifold bevel')
            bm.to_mesh(mesh)
        finally:
            bm.free()
        obj = bpy.data.objects.new(part['name'], mesh)
        if obj.name != part['name']:
            raise ValueError('Blender changed object name')
        obj.location = part['center_mm']
        scene.collection.objects.link(obj)
    if 'FINISHED' not in bpy.ops.wm.save_as_mainfile(filepath=str(target), check_existing=True):
        raise RuntimeError('Save failed')


if __name__ == '__main__':
    if not bpy.app.background:
        raise RuntimeError('Background mode required')
    job = Path(sys.argv[sys.argv.index('--')+1])
    spec = json.loads(job.read_text(encoding='utf-8'))
    if spec['action'] == 'build':
        build(spec['parts'], job.with_name('model.blend'))
    elif spec['action'] == 'character':
        import runpy
        guard = runpy.run_path(str(SCRIPTS / 'character_guard.py'))
        report = guard['audit_scene'](spec['plan'], spec['previous'])
        job.with_name('character.json').write_text(json.dumps(report, allow_nan=False), encoding='utf-8')
    elif spec['action'] == 'measure':
        export_meshes(job.with_name('mesh.npz'), selection=spec['objects'],
                      max_parts=spec['max_parts'], max_triangles=2000000)
        settings = bpy.context.scene.unit_settings
        job.with_name('units.json').write_text(json.dumps({
            'system': settings.system,
            'meters_per_unit': settings.scale_length if settings.system != 'NONE' else None,
        }))
    else:
        raise ValueError('Unknown job')
