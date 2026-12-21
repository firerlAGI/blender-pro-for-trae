"""Read-only adapter for the December 18 TRAE scenes. Run in Blender background."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np


def vertices(obj):
    return np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices])


def islands(obj):
    xyz = vertices(obj)
    parent = list(range(len(xyz)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for edge in obj.data.edges:
        i, j = edge.vertices
        parent[root(i)] = root(j)
    groups = defaultdict(list)
    for i in range(len(xyz)):
        groups[root(i)].append(i)
    return [xyz[ids] for ids in groups.values()]


def curves(obj):
    return [np.array([tuple(obj.matrix_world @ p.co.xyz) for p in s.points])
            for s in obj.data.splines]


def section(points):
    center = points.mean(axis=0)
    # Both generators sample the ellipse uniformly in its angular parameter.
    _, scales, basis = np.linalg.svd(points - center, full_matrices=False)
    major, minor = scales[:2] * 2 * np.sqrt(2 / len(points))
    tilt = np.degrees(np.arccos(np.clip(abs(basis[-1, 2]), 0, 1)))
    return center[2], major, minor, tilt


def profile(columns):
    # Intersect the center lines with horizontal planes every 25 cm in model meters.
    paths = [p[np.argsort(p[:, 2])] for p in columns]
    z0 = max(p[0, 2] for p in paths)
    z1 = min(p[-1, 2] for p in paths)
    if z1 - z0 < 400 or any(np.any(np.diff(p[:, 2]) < 1e-6) for p in paths):
        raise ValueError('Check the column paths')
    zz = np.arange(max(0, z0), z1, 0.25)
    points = np.array([[np.interp(zz, p[:, 2], p[:, axis])
                        for axis in (0, 1)] for p in paths]).transpose(2, 0, 1)
    center = points.mean(axis=1, keepdims=True)
    # Fit ellipse axes using uniformly parameterized columns. Check residuals.
    cloud = points-center
    u, s, vt = np.linalg.svd(cloud, full_matrices=False)
    axes = s * (2 * np.sqrt(2 / len(paths)))
    i = np.argmin(axes.prod(axis=1))
    residual = np.max(abs(np.linalg.norm((cloud[i] @ vt[i].T) / (axes[i]/2), axis=1)-1))
    print('Waist ellipse radial residual (fraction)',float(residual))
    if residual > 0.02:
        raise ValueError('Irregular column spacing or shape')
    return zz[i], *axes[i], z1


def record(key, value, evidence, unit=None):
    values[key] = dict(value=value, evidence=evidence)
    if unit:
        values[key]['unit'] = unit


def report():
    z, major, minor, top = profile(columns)
    sections = np.array([section(p) for p in rings])
    angles = sections[:, 3]
    record('columns', len(columns), column_method, '根')
    record('rings', len(rings), ring_method, '道')
    record('height', round(float(tip), 3), tip_method, 'm')
    record('body', round(float(top), 3), '外筒立柱中心线的共同上端标高，地面为零', 'm')
    record('ring_tilt', round(float(np.median(angles)), 3),
           f'{ring_method}，逐道拟合平面，倾角范围 {angles.min():.2f} 至 {angles.max():.2f} 度，取中位数', '°')
    for key, n in [('waist_z', z), ('waist_major', major), ('waist_minor', minor)]:
        record(key, round(float(n), 3), '每 0.25 米水平截取立柱中心线，取拟合椭圆面积最小处，未计钢管外径', 'm')
    result = dict(subject='广州塔', group=group, sha256=digest, measurements=values)
    with Path(sys.argv[sys.argv.index('--')+1]).open('x', encoding='utf-8') as f:
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False), file=f)


if not bpy.app.background:
    raise RuntimeError('Run in background mode')
base = Path(__file__).parent
prior = json.loads((base.parent/'tower/events.json').read_text())
current = base/'events.json'
events = prior + (json.loads(current.read_text()) if current.exists() else [])
digest = hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
group, = [e['group'] for e in events if e['sha256'] == digest]
objects = bpy.context.scene.objects
values = {}
if digest in {e['sha256'] for e in prior}:
    if group == 'A':
        columns = curves(objects['CT_Columns'])
        rings = curves(objects['CT_Rings'])
        column_method = 'CT_Columns 独立中心路径'
        ring_method = 'CT_Rings 闭合路径'
        tip = vertices(objects['CT_AntennaPole'])[:,2].max()
        tip_method = 'CT_AntennaPole 最高点，排除灯具'
    else:
        columns = [p[:-2].reshape(65,10,3).mean(axis=1) for p in islands(objects['Tower_Columns'])]
        rings = [p.reshape(72,8,3).mean(axis=1) for p in islands(objects['Tower_Rings'])]
        column_method = 'Tower_Columns 逐连通分量去除封盖中心，按 10 个顶点取管心'
        ring_method = 'Tower_Rings 逐连通分量按 8 个顶点取管心'
        tip = vertices(objects['Tower_Antenna'])[:,2].max()
        tip_method = 'Tower_Antenna 最高点，排除灯具'
    for key in ('bracing','cabins'):
        values[key] = json.loads((Path(__file__).parent.parent/'tower'/f'{group}-measured.json').read_text())['measurements'][key]
elif group == 'A':
    columns = curves(objects['CT_Columns'])
    rings = curves(objects['CT_Rings'])
    column_method = 'CT_Columns 中跨越全高的独立曲线路径'
    ring_method = 'CT_Rings 的独立闭合曲线路径'
    tip = max(vertices(o)[:, 2].max() for o in objects if o.name.startswith('CT_Mast_'))
    tip_method = 'CT_Mast 各段的最高顶点，排除航标灯'
    record('bracing', False, '逐项检查原版全部 37 个曲线和网格对象、脚本及复拍图。外筒只有立柱、环梁和节点，未见独立斜撑。')
    record('cabins', 0, '核对平台、栏杆、天线、灯具及全场几何，平台周围未见轨道和球舱。', '个')
elif group == 'B':
    columns = [p.reshape(2,12,3).mean(axis=1) for p in islands(objects['GT_Columns_24'])]
    rings = [p.reshape(24,8,3).mean(axis=1) for p in islands(objects['GT_Rings_46'])]
    column_method = 'GT_Columns_24 独立连通分量，两端各取 12 个顶点的中心'
    ring_method = 'GT_Rings_46 独立连通分量，每 8 个截面顶点取管心'
    tip = vertices(objects['GT_Antenna_Tip'])[:, 2].max()
    tip_method = 'GT_Antenna_Tip 红色末段的最高顶点'
    braces = np.array([p.reshape(2,8,3).mean(axis=1) for p in islands(objects['GT_Braces'])])
    nodes = np.vstack(rings)
    ends = braces.reshape(-1,3)
    # Verify the endpoints really join ring nodes and the nodes lie on column axes.
    distances = np.linalg.norm(ends[:,None,:]-nodes[None,:,:],axis=2)
    gap = np.max(np.min(distances,axis=1))
    low, high = np.array(columns).transpose(1,0,2)
    t = (nodes[:,None,2]-low[:,2]) / (high[:,2]-low[:,2])
    projections = low + t[:,:,None]*(high-low)
    miss = np.max(np.min(np.linalg.norm(nodes[:,None,:]-projections,axis=2),axis=1))
    if max(gap, miss) > 0.01:
        raise ValueError('Review connections')
    levels = np.unique(np.argmin(distances,axis=1)//len(columns))
    print('Braced ring indices', levels, 'max gap', gap, 'node to column', miss)
    print('Level bounds', [(int(i),float(rings[i][:,2].min()),float(rings[i][:,2].max())) for i in levels if i+1 not in levels or i-1 not in levels])
    record('bracing', True, f'GT_Braces 共 {len(braces)} 条独立斜撑，端点到环梁节点及节点到立柱中心线的最大偏离均小于 1 厘米。布置范围另核。')
    cabins = islands(objects['GT_Cabins_16'])
    centers = np.array([p.mean(axis=0) for p in cabins])
    radii = np.linalg.norm(centers[:,:2],axis=1)
    # Base was extended just below grade. Recover the z=0 section before comparing.
    base = low + (high - low)*(-low[:,2:3]/(high[:,2:3]-low[:,2:3]))
    phase = np.argmax(base[:,0])
    xy = high[phase,:2] - high[:,:2].mean(axis=0)
    angle = np.degrees(np.arctan2(xy[1],xy[0]))
    offset = np.linalg.norm(high[:,:2].mean(axis=0)-base[:,:2].mean(axis=0))
    assert np.array_equal(levels, np.r_[0:15,31:46])
    assert np.all(np.diff([p[:,2].mean() for p in rings])>0)
    assert np.max(abs(np.array([section(p)[3] for p in rings])-15.5)) < 0.01
    roof = vertices(objects['GT_Pod_Roof_454'])
    print('Cabin height and radius', centers[:,2].mean(), radii.min(),radii.max())
    print('Roof radius range', np.linalg.norm(roof[:,:2],axis=1).min(),np.linalg.norm(roof[:,:2],axis=1).max())
    print('Rotation of marked column and ellipse center shift',angle,offset)
    print('Unbraced height interval',rings[14][:,2].max(),rings[31][:,2].min())
    if np.any(centers[:,2]<445) or len(np.unique(centers.round(2),axis=0)) != len(cabins):
        raise ValueError('Review cabins')
    record('cabins', len(cabins), f'GT_Cabins_16 逐个检查独立连通分量和中心位置，平均距塔轴 {radii.mean():.2f} 米。仅核数量。', '个')
else:
    raise ValueError(group)
report()
