"""Read-only Blender metrology for per-task drawing dimensions. No model presets."""
import math
import runpy
from pathlib import Path


def measurements(subject, probes, points):
    """Project actual vertices. Each probe specifies signed axis, part and optional datum."""
    values = {}
    for p in probes:
        key, unit = p['id'], p['unit']
        scale = {'mm':1000, 'cm':100, 'm':1}[unit]
        if not key or key in values:
            raise ValueError('Missing or duplicate probe')
        axis = tuple(float(a) for a in p['axis'])
        length = math.hypot(*axis)
        if len(axis)!=3 or not math.isfinite(length) or not length:
            raise ValueError('Expected a nonzero direction')
        def read(spec):
            name, feature = spec
            data = points(name)
            if not data:
                return None
            q = [sum(x*v for x,v in zip(pt,axis))/length for pt in data]
            if not all(math.isfinite(x) for x in q):
                raise ValueError('Nonfinite geometry')
            lo, hi = min(q), max(q)
            return {'low':lo,'high':hi,'mid':(lo+hi)/2,'span':hi-lo}[feature]
        a = read(p['part'])
        b = read(p['datum']) if 'datum' in p else 0
        if a is None or b is None:
            values[key] = {}
            continue
        values[key] = dict(value=(a-b)*scale,unit=unit,
            evidence=f"evaluated mesh {p['part']} minus {p.get('datum','world origin')} on {axis}")
    return dict(subject=subject,measurements=values)


def layout_coverage(layout, probes, checks):
    """Report missing translations. Only direct, independently sourced anchors count."""
    if not layout:
        return {'status':'未核','reason':'未声明基准件、定位对象和方向，间距不能验证整体位置'}
    frame = layout['frame']
    parts = list(dict.fromkeys(layout['parts']))
    axes = layout['axes']
    if not frame or not parts or frame in parts or not axes:
        raise ValueError('Need a separate reference mesh, moving parts and directions')
    def direction(v):
        a = tuple(float(n) for n in v)
        length = math.hypot(*a)
        if len(a)!=3 or not math.isfinite(length) or not length:
            raise ValueError('Invalid layout direction')
        return tuple(n/length for n in a)
    rows = []
    for vec in axes:
        axis = direction(vec)
        for part in parts:
            hits = []
            for p in probes:
                ref = p.get('datum')
                if not ref or 'span' in (ref[1],p['part'][1]):
                    continue
                if {p['part'][0],ref[0]}!={frame,part}:
                    continue
                if abs(sum(x*y for x,y in zip(axis,direction(p['axis'])))) < 1-1e-8:
                    continue
                hits.append(checks[p['id']]['status'])
            state = '偏差' if '偏差' in hits else ('符合' if '符合' in hits else '未核')
            rows.append(dict(part=part,axis=list(axis),status=state))
    states = {r['status'] for r in rows}
    status = '偏差' if '偏差' in states else ('未核' if '未核' in states else '符合')
    return dict(status=status,frame=frame,checks=rows)


def review(profile, probes, points):
    compare = runpy.run_path(str(Path(__file__).with_name('check_facts.py')))['compare']
    probes = list(probes)
    sample = measurements(profile['subject'],probes,points)
    # Preserve measured values but keep uncertain targets out of the verified count.
    clean = []
    for original in profile['checks']:
        row = dict(original)
        if row.get('basis') not in ('dimension','measurement'):
            row['conflict'] = row.get('conflict') or '缺少同型号的直接标注或独立实测依据'
        clean.append(row)
    report = compare(dict(profile,checks=clean),sample)
    report['layout'] = layout_coverage(profile.get('layout'),probes,report['checks'])
    return report


def inspect_scene(profile, probes):
    import bpy
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    scene = bpy.context.scene
    cache = {}
    def points(name):
        if name not in cache:
            src = scene.objects.get(name)
            if not src or src.type!='MESH' or src.hide_render:
                return None
            obj = src.evaluated_get(graph)
            cache[name] = [tuple((obj.matrix_world@v.co)*scene.unit_settings.scale_length)
                           for v in obj.data.vertices]
        return cache[name]
    report = review(profile,probes,points)
    print('位置复核', report['layout'])
    return report
