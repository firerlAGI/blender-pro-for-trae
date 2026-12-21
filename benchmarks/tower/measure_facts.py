"""Read-only adapter for the two archived TRAE scenes. Run in Blender background."""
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


if not bpy.app.background:
    raise RuntimeError('Run in background mode')
events = json.loads(Path(__file__).with_name('events.json').read_text())
digest = hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
matches = [e['group'] for e in events if e['sha256'] == digest]
if matches not in (['A'], ['B']):
    raise ValueError('Only the two reviewed scene hashes are supported')
group = matches[0]
objects = bpy.context.scene.objects
values = {}


def record(key, value, evidence, unit=None):
    values[key] = dict(value=value, evidence=evidence)
    if unit:
        values[key]['unit'] = unit


if group == 'A':
    pole = objects['CT_AntennaPole']
    rings = curves(objects['CT_Rings'])
    columns = curves(objects['CT_Columns'])
    diagonals = [p for p in curves(objects['CT_Braces'])
                 if np.ptp(p[:, 2]) > 1 and np.linalg.norm(p[-1, :2]-p[0, :2]) > 0.1]
    cabins = {tuple(o.matrix_world.translation) for o in objects
              if o.name.startswith('CT_TramCapsule_') and o.type == 'MESH'
              and 450 <= o.matrix_world.translation.z <= 460}
    record('bracing', bool(diagonals), f'CT_Braces 共 {len(diagonals)} 条斜向路径，腰部复拍可见交叉连接')
    record('cabins', len(cabins), 'CT_TramTrack 旁独立球舱网格的位置去重，塔顶复拍可见', '个')
    method = 'CT_Rings 闭合曲线的世界坐标控制点'
    column_method = 'CT_Columns 独立曲线路径'
else:
    pole = objects['Tower_Antenna']
    columns = islands(objects['Tower_Columns'])
    # The archived B mesh stores eight vertices around each of 72 path samples.
    rings = [p.reshape(72, 8, 3).mean(axis=1) for p in islands(objects['Tower_Rings'])]
    method = 'Tower_Rings 连通分量按每 8 个顶点取管心'
    column_method = 'Tower_Columns 独立连通分量'
    # Manual observations specific to this hash. No inference from missing names.
    record('bracing', False, '人工核对 B 的 13 个网格、生成脚本和腰部复拍，外筒只有立柱和环梁')
    record('cabins', 0, '人工核对 B 的 13 个网格、生成脚本和塔顶复拍，平台外围无球舱', '个')

sections = np.array([section(p) for p in rings])
z, major, minor, tilt = sections.T
if abs(z.min()) > 0.001 or any(np.ptp(p[:, 2]) < 400 for p in columns):
    raise ValueError('Unexpected base datum or column layout')
waist = np.argmin(major * minor)
record('columns', len(columns), column_method + '，逐根确认跨越 400 米以上', '根')
record('rings', len(rings), method + '，逐环计数', '道')
record('height', round(float(vertices(pole)[:, 2].max()), 3), pole.name + ' 最高点，地面为零，排除灯具', 'm')
record('body', round(float(z.max()), 3), method + '，最上层环梁中心标高近似主体顶部', 'm')
record('ring_tilt', round(float(np.median(tilt)), 3),
       f'{method}，逐环拟合平面，倾角范围 {tilt.min():.3f} 至 {tilt.max():.3f} 度，取中位数', '°')
for key, data in [('waist_z', z), ('waist_major', major), ('waist_minor', minor)]:
    record(key, round(float(data[waist]), 3), method + '，取面积最小的环梁中心线椭圆，离散估计', 'm')
report = dict(subject='广州塔', group=group, sha256=digest, measurements=values)
with Path(sys.argv[sys.argv.index('--')+1]).open('x', encoding='utf-8') as f:
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), file=f)
