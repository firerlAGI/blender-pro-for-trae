"""Silhouette checks and Blender character review. audit_scene is read-only.

Use explicit primary meshes (Z up). Distances are fractions of the selected
body height, never of the frame or accessories. A pass only covers these probes.
"""
from bisect import bisect_left, bisect_right
import hashlib
import json
import math


def _number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError('Expected finite number')
    return value


def validate(plan):
    objects = plan['objects']
    if (not isinstance(objects, list) or not 1 <= len(objects) <= 64 or
            any(not isinstance(n, str) or not n.strip() for n in objects)
            or len(set(objects)) != len(objects)):
        raise ValueError('Select unique body objects')
    if plan['facing'] not in ('-Y', '+Y', '-X', '+X'):
        raise ValueError('Expected horizontal facing axis')
    excluded = plan.get('exclude', {})
    if (not isinstance(excluded, dict) or len(excluded) > 256 or
            any(not isinstance(k, str) or not k.strip() or k in objects
                or not isinstance(v, str) or not v.strip() for k,v in excluded.items())):
        raise ValueError('Provide exact non-character names and reasons for exclusions')
    rules = plan['checks']
    if not isinstance(rules, list) or not 1 <= len(rules) <= 32:
        raise ValueError('Expected 1 to 32 silhouette checks')
    ids, levels = set(), set()
    for r in rules:
        key = r['name']
        if not isinstance(key, str) or not key.strip() or key in ids:
            raise ValueError('Missing or duplicate check name')
        ids.add(key)
        if r['metric'] not in ('width', 'depth', 'forward', 'rear'):
            raise ValueError('Unknown measurement')
        z = r['at']
        if not isinstance(z, list) or len(z) not in (1, 3) or not all(0 < _number(v) < 1 for v in z):
            raise ValueError('Supply one or three heights between bottom 0 and top 1')
        if len(z) == 3 and not z[0] < z[1] < z[2]:
            raise ValueError('Order heights from low to high')
        if len(z) == 1 and r['metric'] not in ('width','depth'):
            raise ValueError('Edges require three heights to cancel translations')
        levels.update(z)
        if 'min' not in r and 'max' not in r:
            raise ValueError('Specify lower and/or upper bound')
        if any(_number(r[k]) < 0 and len(z) == 1 for k in ('min','max') if k in r):
            raise ValueError('Negative span')
        if r.get('min', -math.inf) > r.get('max', math.inf):
            raise ValueError('Reversed bounds')
    return sorted(levels)


def _sections(parts, plan, levels):
    # Intersect triangles rather than sampling nearby vertices. Ignore loose points.
    import numpy as np
    facing = plan['facing']
    side = 1 if facing[1] == 'Y' else 0
    sign = 1 if facing[0] == '+' else -1
    arrays, bottom, top = [], math.inf, -math.inf
    digest = hashlib.sha256()
    for name in sorted(plan['objects']):
        v, f = parts[name]
        v, f = np.asarray(v, dtype=np.float64), np.asarray(f)
        if (v.ndim != 2 or v.shape[1] != 3 or not np.isfinite(v).all() or
                f.ndim != 2 or f.shape[1] != 3 or f.dtype.kind not in 'iu'
                or not f.size or f.min() < 0 or f.max() >= len(v)):
            raise ValueError('Invalid triangles in ' + name)
        used = np.unique(f)
        bottom = min(bottom, float(v[used, 2].min()))
        top = max(top, float(v[used, 2].max()))
        digest.update(name.encode())
        digest.update(np.ascontiguousarray(v))
        digest.update(np.ascontiguousarray(f, dtype=np.int64))
        arrays.append((v, f))
    height = top - bottom
    if not math.isfinite(height) or height <= 0:
        raise ValueError('Body needs positive height')
    lo = np.full((len(levels), 2), np.inf)
    hi = -lo
    heights = [bottom + h * height for h in levels]
    for v, f in arrays:
        for i in range(0, len(f), 65536):
            t = v[f[i:i+65536]]
            low, high = t[:,:,2].min(1), t[:,:,2].max(1)
            for j in range(bisect_left(heights, low.min()), bisect_right(heights, high.max())):
                z = heights[j]
                tris = t[(low <= z) & (high >= z)]
                if not len(tris):
                    continue
                a = tris.reshape(-1,3)
                b = tris[:,[1,2,0]].reshape(-1,3)
                # Edges on a cut plane contribute endpoints. Never divide by zero.
                on = a[a[:,2] == z,:2]
                cross = ((a[:,2] < z) & (b[:,2] > z)) | ((b[:,2] < z) & (a[:,2] > z))
                a, b = a[cross], b[cross]
                k = (z-a[:,2:3]) / (b[:,2:3]-a[:,2:3])
                xy = np.vstack([on, a[:,:2] + k*(b[:,:2]-a[:,:2])])
                lo[j] = np.minimum(lo[j], xy.min(0))
                hi[j] = np.maximum(hi[j], xy.max(0))
    out = {}
    for level, low, high in zip(levels, lo, hi):
        if not np.isfinite(low).all() or not np.isfinite(high).all():
            continue
        if (high <= low).any():  # A flat card or isolated tip cannot verify two views.
            continue
        span = (high-low)/height
        edges = [sign*float(x[side])/height for x in (low, high)]
        out[level] = dict(width=float(span[1-side]), depth=float(span[side]),
                          forward=max(edges), rear=-min(edges))
    return out, digest.hexdigest()


def inspect(parts, plan, previous=None):
    """Check a frozen reference plan. Three heights measure signed deviation from a chord."""
    levels = validate(plan)
    token = hashlib.sha256(json.dumps(plan, sort_keys=True, allow_nan=False).encode()).hexdigest()
    if previous is not None and previous['plan_id'] != token:
        raise ValueError('Reference or bounds changed. Restore the first plan.')
    rows, missing = {}, []
    if any(n not in parts for n in plan['objects']):
        missing.append('body_mesh')
        samples, mesh_id = {}, None
    else:
        samples, mesh_id = _sections(parts, plan, levels)
    coverage = set()
    failed = []
    for r in plan['checks']:
        key, z, metric = r['name'], r['at'], r['metric']
        row = rows[key] = dict(metric=metric, at=z, status='unverified')
        if (not isinstance(r.get('source'), str) or not r['source'].strip()
                or not all(h in samples for h in z)):
            missing.append(key)
            continue
        values = [samples[h][metric] for h in z]
        value = values[0]
        if len(z) == 3:
            fraction = (z[1]-z[0])/(z[2]-z[0])
            value = values[1] - (values[0] + fraction*(values[2]-values[0]))
            coverage.add('front' if metric == 'width' else 'side')
        target = max(r.get('min', -math.inf), min(r.get('max', math.inf), value))
        row.update(value=value, correction=target-value, status='within')
        if abs(target-value) > 1e-8:
            row['status'] = 'outside'
            failed.append(key)
        if previous is not None:
            old = previous['checks'][key]
            if 'value' in old:
                row['delta'] = value - old['value']
                if row['status'] == 'outside':
                    row['unchanged'] = abs(row['delta']) < 1e-6
                    row['regressed'] = old['status'] == 'within' or abs(target-value) > abs(old['correction'])+1e-8
    missing += sorted({'front','side'} - coverage)
    decision = 'rework' if failed else 'unverified' if missing else 'review'
    return dict(decision=decision, failed=failed, missing=missing, checks=rows,
                plan_id=token, mesh_id=mesh_id)


# Authoring stores the actual criteria in the scene, separate from generated reports.
# A session copy survives runpy reloads and catches accidental property cleanup.
_KEY = '_blender_pro_character_baseline_v1'
_TYPES = {'MESH', 'CURVE', 'SURFACE', 'FONT', 'META'}


def _baseline(plan, *, bind=False, required=False):
    import bpy
    validate(plan)
    scene = bpy.context.scene
    encoded = json.dumps(plan, sort_keys=True, allow_nan=False, ensure_ascii=False)
    if len(encoded.encode()) > 65535:
        raise ValueError('Character criteria exceed 64 KiB')
    session = bpy.app.driver_namespace
    key = (_KEY, scene.session_uid)
    stored = scene.get(_KEY)
    if key in session and stored != session[key]:
        raise RuntimeError('Character baseline missing or altered. Restore the original scene.')
    if stored is not None and stored != encoded:
        raise RuntimeError('Character baseline changed. Reuse the first plan and repair the geometry.')
    if required and stored is None:
        raise RuntimeError('No character baseline. Inspect before review.')
    if bind:
        if stored is None:
            scene[_KEY] = encoded
        session[key] = encoded


def lock_plan(plan):
    """Call before building in an authorized scene. Repeated calls must agree."""
    _baseline(plan, bind=True)


def _islands(faces, size):
    """Group triangles sharing vertices, including disconnected parts in joined meshes."""
    import numpy as np
    parent = np.arange(size)
    # Hook larger roots to smaller roots and compress paths in parallel.
    while True:
        ids = parent[faces]
        least = ids.min(axis=1)
        different = (ids != least[:,None]).any(axis=1)
        if not different.any():
            break
        np.minimum.at(parent, ids[different], least[different,None])
        while True:
            compressed = parent[parent]
            if np.array_equal(compressed, parent):
                break
            parent = compressed
    labels = parent[faces[:,0]]
    if labels.max() == labels.min():
        yield faces
        return
    order = labels.argsort(kind='stable')
    for group in np.split(order, np.flatnonzero(np.diff(labels[order]))+1):
        yield faces[group]


def _connections(parts, root):
    """Reachability through real surface contact, never just overlapping bounds."""
    from mathutils.bvhtree import BVHTree
    import numpy as np
    pieces = []
    for name in sorted(parts):
        v, f = parts[name]
        for index, group in enumerate(_islands(f,len(v))):
            if len(pieces) >= 512:
                raise ValueError('Too many disconnected mesh islands for contact review')
            used, local = np.unique(group.reshape(-1), return_inverse=True)
            pts = v[used]
            pieces.append((name, index, pts, local.reshape(-1,3), pts.min(0), pts.max(0)))
    origin = max((i for i,p in enumerate(pieces) if p[0]==root),
                 key=lambda i: len(pieces[i][3]))
    # A numeric allowance for coincident faces, measured against the root only.
    eps = float(np.max(pieces[origin][5]-pieces[origin][4])) * 1e-6
    trees = {}
    def tree(i):
        if i not in trees:
            _, _, v, f, *_ = pieces[i]
            trees[i] = BVHTree.FromPolygons(v.tolist(), f.tolist(), all_triangles=True)
        return trees[i]
    def touches(i,j):
        a,b = pieces[i],pieces[j]
        if (np.maximum(a[4],b[4]) > np.minimum(a[5],b[5])+eps).any():
            return False
        if tree(i).overlap(tree(j)):
            return True
        # Tangencies, especially coplanar faces, can have no crossing triangles.
        for src,dst in ((i,j),(j,i)):
            points = pieces[src][2]
            lo,hi = pieces[dst][4:]
            candidates = points[((points>=lo-eps)&(points<=hi+eps)).all(1)]
            for point in candidates:
                hit = tree(dst).find_nearest(point,eps)
                if hit[0] is not None:
                    return True
        return False
    unseen = set(range(len(pieces))) - {origin}
    todo = [origin]
    while todo and unseen:
        i = todo.pop()
        for j in tuple(unseen):
            if touches(i,j):
                unseen.remove(j)
                todo.append(j)
    return dict(islands=len(pieces), root=root, tolerance=eps,
                detached=sorted({pieces[i][0] for i in unseen}),
                disconnected=[dict(object=pieces[i][0],island=pieces[i][1]) for i in sorted(unseen)])


def audit_scene(plan, previous=None):
    """Read only. Check visible mesh islands, including geometry outside body probes."""
    import bpy
    import numpy as np
    _baseline(plan)
    deps = bpy.context.evaluated_depsgraph_get()
    parts, unavailable = {}, []
    digest = hashlib.sha256()
    total = 0
    for obj in sorted(bpy.context.view_layer.objects, key=lambda ob: ob.name):
        name = obj.name
        if obj.hide_render or name in plan.get('exclude',{}):
            continue
        if obj.is_instancer or obj.type in {'VOLUME','POINTCLOUD','CURVES'}:
            unavailable.append(name)
            continue
        if obj.type not in _TYPES:
            continue
        if not obj.visible_get():
            unavailable.append(name)
            continue
        ev = obj.evaluated_get(deps)
        mesh = ev.to_mesh()
        try:
            mesh.calc_loop_triangles()
            total += len(mesh.loop_triangles)
            if total > 2000000 or len(parts) >= 512:
                raise ValueError('Character exceeds review size limit')
            if not mesh.loop_triangles:
                unavailable.append(name)
                continue
            v = np.empty(len(mesh.vertices)*3, dtype=np.float32)
            f = np.empty(len(mesh.loop_triangles)*3, dtype=np.int32)
            mesh.vertices.foreach_get('co',v)
            mesh.loop_triangles.foreach_get('vertices',f)
            matrix = np.asarray(ev.matrix_world, dtype=np.float64)
            v = np.einsum('ij,kj->ik', v.reshape(-1,3), matrix[:3,:3]) + matrix[:3,3]
            if not np.isfinite(v).all():
                raise ValueError('Non-finite coordinates in '+name)
            parts[name] = (v, f.reshape(-1,3))
            digest.update(json.dumps([name,len(v),len(f)]).encode())
            digest.update(v)
            digest.update(f)
        finally:
            ev.to_mesh_clear()
    report = inspect(parts,plan,previous)
    report['geometry_id'] = digest.hexdigest()
    report['missing'].extend('geometry/'+name for name in unavailable)
    if report['mesh_id'] is not None:
        contacts = _connections(parts, plan['objects'][0])
        report['contacts'] = contacts
        report['failed'].extend('detached/'+name for name in contacts['detached'])
    report['decision'] = 'rework' if report['failed'] else 'unverified' if report['missing'] else 'review'
    return report


def inspect_scene(plan, previous=None):
    """Authoring check. Bind the initial plan even if the first shape fails."""
    lock_plan(plan)
    return audit_scene(plan, previous)


def require_scene(plan, reviewed, evidence):
    """Stop before detailing or saving unless the reviewed geometry is still current."""
    _baseline(plan, required=True)
    report = audit_scene(plan, reviewed)
    if report['decision'] != 'review':
        raise RuntimeError(json.dumps(report, ensure_ascii=False, allow_nan=False))
    if (reviewed['decision'] != 'review' or report['mesh_id'] != reviewed['mesh_id']
            or report['geometry_id'] != reviewed.get('geometry_id')):
        raise RuntimeError('Geometry changed since review. Capture new views.')
    for name in ('front','side','three_quarter'):
        item = evidence.get(name, {})
        if (item.get('match') is not True or not isinstance(item.get('observation'), str)
                or not item['observation'].strip()):
            raise RuntimeError('Unconfirmed visual comparison: ' + name)
    return report


def save_reviewed(filepath, plan, reviewed, evidence):
    """Validate and save a new, authorized .blend copy without any intervening edits."""
    from pathlib import Path
    import bpy
    path = Path(filepath)
    if not path.is_absolute() or path.suffix.lower() != '.blend' or not path.parent.is_dir():
        raise ValueError('Supply an absolute .blend path in an existing directory')
    if path.exists() or path.is_symlink():
        raise FileExistsError(str(path))
    report = require_scene(plan, reviewed, evidence)
    if 'FINISHED' not in bpy.ops.wm.save_as_mainfile(filepath=str(path), copy=True, check_existing=True):
        raise RuntimeError('Blender did not save the reviewed copy')
    return report
