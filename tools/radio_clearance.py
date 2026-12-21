"""Read-only assembly screen. Run in background Blender with -P script -- out.json."""
from pathlib import Path
import hashlib
import itertools
import json
import math
import statistics
import sys

import bpy
from mathutils.bvhtree import BVHTree


def bounds():
    deps = bpy.context.evaluated_depsgraph_get()
    boxes, trees = {}, {}
    for obj in bpy.context.view_layer.objects:
        if obj.type not in {'MESH', 'CURVE', 'SURFACE', 'FONT'} or obj.hide_render or not obj.visible_get():
            continue
        ob = obj.evaluated_get(deps)
        mesh = ob.to_mesh()
        try:
            vertices = [ob.matrix_world @ v.co for v in mesh.vertices]
            if vertices and mesh.polygons:
                boxes[obj.name] = [(min(axis), max(axis)) for axis in zip(*vertices)]
                trees[obj.name] = BVHTree.FromPolygons(vertices, [tuple(p.vertices) for p in mesh.polygons])
        finally:
            ob.to_mesh_clear()
    return boxes, trees


def section(boxes, trees, span, grille, backing):
    """Measure the frontmost visible object and the gap behind horizontal bars."""
    bars_by_name = {name for name in boxes if name.startswith(grille) and name != backing}
    if not bars_by_name:
        raise ValueError('No bars matched the requested prefix')
    (left,right), _, (bottom,top) = boxes[backing]
    x = (left+right)/2
    start = min(b[1][0] for b in boxes.values()) - span
    samples = []
    for i in range(101):
        z = bottom + (top-bottom)*(.2+.006*i)
        hits = []
        for name, tree in trees.items():
            y = start
            for _ in range(16):
                point = tree.ray_cast((x,y,z),(0,1,0))[0]
                if point is None:
                    break
                hits.append((point.y,name))
                y = point.y + span*1e-6
        hits.sort()
        if not hits:
            continue
        row = dict(z=z,first=hits[0][1])
        bars = [y for y,name in hits if name in bars_by_name]
        other = [(y,name) for y,name in hits if name not in bars_by_name]
        if len(bars)==2 and other and row['first'] in bars_by_name:
            row.update(bar_back=bars[1],behind=other[0][1],surface=other[0][0],
                       gap_fraction=(other[0][0]-bars[1])/span)
        samples.append(row)
    gaps = [s['gap_fraction'] for s in samples if 'gap_fraction' in s]
    intersecting = {key: sorted(k for k, tree in trees.items() if k != key and trees[key].overlap(tree))
                    for key in sorted(bars_by_name)}
    return dict(x=x,grille_prefix=grille,backing=backing,samples=samples,bar_intersections=intersecting,
                median_gap_fraction=statistics.median(gaps) if gaps else None)


def lower_bound(box1, box2):
    return math.sqrt(sum(max(0, a-d, c-b)**2 for (a,b),(c,d) in zip(box1,box2)))


def screen(boxes):
    # Two separated boxes prove separation. Overlap cannot prove contact.
    span = max(max(box[i][1] for box in boxes.values()) - min(box[i][0] for box in boxes.values())
               for i in range(3))
    tolerance = span * 1e-5
    remaining = set(boxes)
    groups = []
    while remaining:
        group = {min(remaining)}
        remaining -= group
        todo = list(group)
        while todo:
            item = todo.pop()
            close = {k for k in remaining if lower_bound(boxes[item], boxes[k]) <= tolerance}
            todo.extend(close)
            group |= close
            remaining -= close
        groups.append(sorted(group))
    groups.sort(key=lambda g: (-len(g),g))
    separated = []
    for group in groups[1:]:
        distance, obj, neighbor = min((lower_bound(boxes[a],boxes[b]), a, b)
                                      for a,b in itertools.product(group,set(boxes)-set(group)))
        separated.append(dict(objects=group,nearest_boxes=[obj,neighbor],
                              gap_lower_bound=distance, fraction_of_span=distance/span))
    return dict(span=span,tolerance=tolerance,largest_group=groups[0],separated=separated,boxes=boxes)


if __name__ == '__main__':
    if not bpy.app.background:
        raise RuntimeError('Use a separate background process')
    args = sys.argv[sys.argv.index('--')+1:]
    boxes, trees = bounds()
    result = screen(boxes)
    if len(args)>1:
        result['section'] = section(boxes,trees,result['span'],*args[1:])
    result['sha256'] = hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    with Path(args[0]).open('x') as f:
        json.dump(result,f,indent=2,ensure_ascii=False)
