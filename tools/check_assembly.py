"""Read-only Blender mesh export followed by isolated python-fcl distance checks."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np


def export_meshes(target, *, selection=None, max_parts=None, max_triangles=None):
    import bpy
    if not bpy.app.background:
        raise RuntimeError('Background Blender only')
    graph = bpy.context.evaluated_depsgraph_get()
    arrays = {}
    names = []
    triangles = 0
    for obj in bpy.context.view_layer.objects:
        if selection is not None and obj.name not in selection:
            continue
        if obj.type not in {'MESH', 'CURVE', 'SURFACE', 'FONT'} or obj.hide_render or not obj.visible_get():
            continue
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            if not mesh.loop_triangles:
                continue
            triangles += len(mesh.loop_triangles)
            if max_parts and len(names) >= max_parts:
                raise ValueError(f'More than {max_parts} objects. Select a smaller assembly.')
            if max_triangles and triangles > max_triangles:
                raise ValueError('Triangle limit exceeded. Select fewer objects.')
            i = len(names)
            arrays[f'v{i}'] = np.array([evaluated.matrix_world @ v.co for v in mesh.vertices], dtype='f8')
            arrays[f't{i}'] = np.array([t.vertices[:] for t in mesh.loop_triangles], dtype='i4')
            names.append(obj.name)
        finally:
            evaluated.to_mesh_clear()
    if selection is not None and set(selection) != set(names):
        raise ValueError(f'Missing or non-visible geometry: {sorted(set(selection)-set(names))}')
    if not names:
        raise ValueError('No visible geometry with triangles')
    np.savez(target, names=np.array(names), **arrays)


def inspect(parts, tolerance):
    import fcl
    if len(parts) < 2:
        raise ValueError('Requires at least two separate objects')
    boxes, objects = {}, {}
    for key, (vertices, faces) in parts.items():
        if not np.isfinite(vertices).all():
            raise ValueError(f'Non-finite coordinates in {key}')
        boxes[key] = vertices.min(axis=0), vertices.max(axis=0)
        model = fcl.BVHModel()
        model.beginModel(len(faces),len(vertices))
        model.addSubModel(vertices,faces)
        model.endModel()
        objects[key] = fcl.CollisionObject(model)
    span = float(np.ptp(np.vstack(list(boxes.values())),axis=0).max())
    if span <= 0 or not 0 <= tolerance < 1:
        raise ValueError('Invalid extent or tolerance')
    distances, graph = {}, {k:set() for k in boxes}
    pairs = []
    for i, (a, (lo, hi)) in enumerate(boxes.items()):
        for b, (left, right) in list(boxes.items())[i+1:]:
            bound = np.linalg.norm(np.maximum(np.maximum(lo-right,left-hi),0))
            pairs.append((bound,a,b))
    def distance(a,b):
        d = fcl.distance(objects[a],objects[b],fcl.DistanceRequest(),fcl.DistanceResult())
        if not np.isfinite(d):
            raise ValueError('Invalid distance')
        if d < 0:
            if not fcl.collide(objects[a],objects[b],fcl.CollisionRequest(),fcl.CollisionResult()):
                raise ValueError(f'Unconfirmed overlap {a}, {b}')
            d = 0.0
        return d

    pairs.sort()
    for bound,a,b in pairs:
        # Skip only when neither a new nearest neighbor nor a contact is possible.
        if bound > max(span*tolerance, distances.get(a,(np.inf,))[0], distances.get(b,(np.inf,))[0]):
            continue
        d = distance(a,b)
        for x,y in ((a,b),(b,a)):
            if x not in distances or distances[x][0] > d:
                distances[x] = (d,y)
            if d <= span*tolerance:
                graph[x].add(y)
    groups = []
    remaining = set(graph)
    while remaining:
        todo = [min(remaining)]
        component = set()
        while todo:
            key = todo.pop()
            if key not in component:
                component.add(key)
                todo.extend(graph[key]-component)
        groups.append(sorted(component))
        remaining -= component
    groups.sort(key=lambda g:(-len(g),g))
    gaps = []
    for group in groups[1:]:
        best = np.inf
        for bound,a,b in pairs:
            if bound > best:
                break
            if (a in group and b in groups[0]) or (b in group and a in groups[0]):
                d = distance(a,b)
                if d < best:
                    best = d
                    match = [a,b] if a in group else [b,a]
        gaps.append(dict(pair=match,gap=best,fraction=best/span))
    nearest = {k:dict(other=v,gap=d,fraction=d/span) for k,(d,v) in sorted(distances.items())}
    return dict(python_fcl=fcl.__version__,span=span,relative_tolerance=tolerance,groups=groups,
                gaps_to_largest=gaps,isolated=[k for k in sorted(graph) if not graph[k]],nearest=nearest)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--blender',required=True)
    p.add_argument('--tolerance',type=float,default=0.0005)
    p.add_argument('models',nargs='+',type=Path)
    args = p.parse_args()
    results = []
    with tempfile.TemporaryDirectory() as folder:
        for model in args.models:
            cache = Path(folder)/'mesh.npz'
            subprocess.run([args.blender,'-b','--factory-startup','--disable-autoexec',str(model.resolve()),
                            '--python-exit-code','1','-P',str(Path(__file__).resolve()),'--',str(cache)],
                           check=True,stdout=sys.stderr)
            with np.load(cache,allow_pickle=False) as data:
                meshes = {name:(data[f'v{i}'],data[f't{i}']) for i,name in enumerate(data['names'].tolist())}
            cache.unlink()
            row = inspect(meshes,args.tolerance)
            results.append(dict(sample=model.parent.name,sha256=hashlib.sha256(model.read_bytes()).hexdigest(),**row))
    print(json.dumps(results,ensure_ascii=False,indent=2,allow_nan=False))


if __name__ == '__main__':
    if '--' in sys.argv and 'bpy' in sys.modules:
        export_meshes(sys.argv[sys.argv.index('--')+1])
    else:
        main()
