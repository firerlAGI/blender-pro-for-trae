"""Registered orthographic masks and named points. Based on RobLe3's fit workflows (MIT).
Reads a JSON job, emits measurements only. No scene changes or image resampling.
"""
import argparse
import json
import math
from pathlib import Path

from fit_masks import mask, compare, local_edges

AXES = {'front':'XZ', 'back':'XZ', 'right':'YZ', 'left':'YZ', 'top':'XY'}


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError('expected finite coordinate or tolerance')
    return value


def point(pair, size):
    if not isinstance(pair, list) or len(pair) != 2 or not all(
            0 <= number(x) < n for x, n in zip(pair, size)):
        raise ValueError('point outside frame or malformed')
    return pair


def measure(job, root):
    tol = number(job['tolerance_px'])
    views = job['views']
    if tol < 0 or not views or not isinstance(views, dict):
        raise ValueError('need views and a nonnegative tolerance')
    results, axes, conflicts, repairs = {}, {}, [], []
    for view, spec in views.items():
        if view not in AXES:
            raise ValueError('unknown orthographic view: '+view)
        if spec.get('registered') is not True:
            raise ValueError('register projection and frame before measuring '+view)
        a, b = (mask(root/spec[key]) for key in ('reference','render'))
        item = results[view] = compare(a, b)
        item['box_edge_delta_px'] = [q-p for p,q in zip(a.getbbox(), b.getbbox())]
        if any(abs(x)>tol for x in item['box_edge_delta_px']):
            repairs.append(dict(view=view,check='frame_or_silhouette'))
        item['local_edges'] = local_edges(a, b, tol)
        if item['local_edges']:
            repairs.append(dict(view=view, check='local_silhouette'))
        if job.get('common_pixel_scale') is True:
            l,t,r,d = a.getbbox()
            for axis, length in zip(AXES[view], (r-l,d-t)):
                axes.setdefault(axis,{})[view] = length
        item['landmarks'] = {}
        for name, pair in spec.get('landmarks',{}).items():
            src = point(pair['reference'],a.size)
            if pair.get('render') is None:
                item['landmarks'][name] = dict(status='unverified')
                repairs.append(dict(view=view,check='locate',name=name))
                continue
            dst = point(pair['render'],a.size)
            shift = [s-v for s,v in zip(src,dst)]
            distance = math.hypot(*shift)
            item['landmarks'][name] = dict(distance_px=distance,correction_px=shift,
                                            status='outside' if distance>tol else 'within')
            if distance>tol:
                repairs.append(dict(view=view,check='local_anchor',name=name))
    for axis, lengths in axes.items():
        if max(lengths.values())-min(lengths.values())>tol:
            conflicts.append(dict(axis=axis,reference_lengths_px=lengths))
    order = {'frame_or_silhouette':0, 'local_silhouette':1,'locate':2,'local_anchor':3}
    decision = ('unverified' if conflicts else 'rework' if any(r['check'] != 'locate' for r in repairs)
                else 'unverified' if repairs else 'review')
    return dict(decision=decision, views=results,shared_axes_checked=[a for a,v in axes.items() if len(v)>1],
                reference_conflicts=conflicts,
                next_check='register_references' if conflicts else 'inspect_views',
                checks=sorted(repairs,key=lambda r:order[r['check']]))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('job',type=Path)
    args = p.parse_args()
    print(json.dumps(measure(json.loads(args.job.read_text()),args.job.parent),
                     ensure_ascii=False,indent=2,allow_nan=False))
