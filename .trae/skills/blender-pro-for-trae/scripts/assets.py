"""Read a trusted local CC0 pack. No downloads, registration or file saves."""
import hashlib
import json
import math
from pathlib import Path


def catalog(index):
    path = Path(index).resolve(strict=True)
    if path.name != 'assets.json' or path.stat().st_size > 16 * 1024**2:
        raise ValueError('请选择素材包的 assets.json')
    data = json.loads(path.read_text(encoding='utf-8'))
    if data.get('format') != 'blender-pro-cc0-1' or data.get('license') != 'CC0-1.0':
        raise ValueError('不支持的素材清单')
    return path.parent, data


def search(index, query, limit=12):
    """Return matching records without loading Blender or any model."""
    _, data = catalog(index)
    terms = query.casefold().split()
    matches = []
    for row in data['items']:
        if row['id'].casefold() == query.strip().casefold():
            return [row]
        text = ' '.join([row['id'], row['label'], row['group'], *row.get('tags', [])]).casefold()
        if all(term in text for term in terms):
            matches.append(row)
    return matches[:max(0, min(limit, 100))]


def insert(index, asset_id, location=None, scale=1.0):
    """Create a collection instance, or append an unassigned material/world."""
    root, data = catalog(index)
    row = next((r for r in data['items'] if r['id'] == asset_id), None)
    if not row:
        raise ValueError('未知素材 ID')
    kind, filename = row['kind'], row['file']
    if kind not in ('collection', 'material', 'world') or Path(filename).name != filename:
        raise ValueError('非法素材记录')
    source = (root / filename).resolve(strict=True)
    if source.parent != root or source.suffix != '.blend':
        raise ValueError('素材路径超出目录')
    if hashlib.sha256(source.read_bytes()).hexdigest() != data['files'][filename]:
        raise ValueError('素材文件校验失败，请重新解压')
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError('缩放值必须为正数')
    if location is not None and (len(location) != 3 or not all(map(math.isfinite, location))):
        raise ValueError('位置需要三个有限坐标')
    import bpy
    field = kind + 's'
    with bpy.data.libraries.load(str(source), link=False, assets_only=True) as (src, dst):
        if row['name'] not in getattr(src, field):
            raise ValueError('清单与素材库不匹配')
        setattr(dst, field, [row['name']])
    block = getattr(dst, field)[0]
    if block is None:
        raise RuntimeError('Blender 未加载素材')
    result = dict(id=asset_id, kind=kind, name=block.name, source=row['source'])
    if kind == 'collection':
        scene = bpy.context.scene
        obj = bpy.data.objects.new(row['name'], None)
        obj.instance_type = 'COLLECTION'
        obj.instance_collection = block
        obj.location = scene.cursor.location if location is None else location
        obj.scale = (scale,) * 3
        scene.collection.objects.link(obj)
        bpy.context.view_layer.update()
        result.update(object=obj.name, location=list(obj.location), size=[v*scale for v in row['size']])
    else:
        block.use_fake_user = True
        result.update(assigned=False)
    return result
