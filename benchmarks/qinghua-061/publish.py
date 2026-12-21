"""Build an offline two-up viewer from the paired porcelain trial."""
import base64
import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
out = here.parents[1] / 'dist/qinghua-061'
events = json.loads((here/'events.json').read_text())
views = dict(angle='斜视', front='正面', side='侧面', back='背面', detail='纹样近景',
             rim='口沿', top='俯视', base='器底', white='灰模', section='剖面', lip='口沿剖面', original='原场景')
samples, results, times = [], [], []
for key, label, event in zip('AB', ['官方版 1.0.6', '增强版 0.6.1'], events):
    r = json.loads((here/f'{key}-measure.json').read_text())
    assert event['group'] == key
    assert event['sha256'] == r['sha256'] == hashlib.sha256((out/f'{key}.blend').read_bytes()).hexdigest()
    images = {}
    for name in views:
        ext, mime = ('svg','svg+xml') if name in ('section','lip') else ('png','png')
        blob = base64.b64encode((out/key/f'{name}.{ext}').read_bytes()).decode()
        images[name] = f'data:image/{mime};base64,{blob}'
    samples.append(dict(label=label, cmd=event['prompt'].split()[0], views=images))
    results.append(r)
    m, s = divmod(round(event['seconds']), 60)
    times.append(f'{m} 分 {s:02d} 秒')
table = [['生成用时', *times]]
for title, field, decimals in [
    ('器高', 'height_mm', 1), ('最大宽度', 'width_mm', 1), ('半高处壁厚','middle_wall_mm',2)]:
    if all(field in r for r in results):
        table.append([title, *[f'{r[field]:.{decimals}f} mm' for r in results]])
for title, field in [('主体三角面数','body_triangles'), ('主体边界边数','boundary_edges'),
                     ('主体退化三角面数','zero_area')]:
    table.append([title, *[f'{r[field]:,}' for r in results]])
table.append(['纵剖轮廓交叉点', *[str(len(r['crossings_xz_mm'])) for r in results]])
data = json.dumps(dict(views=views, samples=samples, table=table), ensure_ascii=False).replace('</', '<\\/')
template = (here/'compare.html').read_text()
for marker, fn in [('__EARLY__','earlier'), ('__LATE__','later')]:
    blob = base64.b64encode((out/'process'/f'{fn}.png').read_bytes()).decode()
    template = template.replace(marker, 'data:image/png;base64,' + blob)
(out/'compare.html').write_text(template.replace('__DATA__',data))
