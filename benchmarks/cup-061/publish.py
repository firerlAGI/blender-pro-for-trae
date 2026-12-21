"""Build an offline two-up viewer from the paired cup trial."""
import base64
import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
out = here.parents[1] / 'dist/cup-061'
events = json.loads((here/'events.json').read_text())
views = dict(angle='斜视', front='正面', top='俯视', back='背面', base='杯底',
             rim='杯沿', joint='把手近景', white='灰模', section='剖面')
samples, results, times = [], [], []
for key, label, event in zip('AB', ['官方版 1.0.6', '增强版 0.6.1'], events):
    r = json.loads((here/f'{key}-measure.json').read_text())
    assert event['group'] == key
    assert event['sha256'] == r['sha256'] == hashlib.sha256((out/f'{key}.blend').read_bytes()).hexdigest()
    images = {}
    for name in views:
        ext, mime = ('svg','svg+xml') if name == 'section' else ('png','png')
        blob = base64.b64encode((out/key/f'{name}.{ext}').read_bytes()).decode()
        images[name] = f'data:image/{mime};base64,{blob}'
    samples.append(dict(label=label, cmd=event['prompt'].split()[0], views=images))
    results.append(r)
    m, s = divmod(round(event['seconds']), 60)
    times.append(f'{m} 分 {s:02d} 秒')
table = [['生成用时', *times]]
for title, field, decimals in [
    ('杯高', 'height_mm', 1), ('最大外径', 'diameter_mm', 1),
    ('含把手总宽', 'width_mm', 1), ('中段壁厚', 'wall_mid_mm', 2),
    ('杯底中心厚度', 'bottom_center_mm', 1), ('把手中段净空', 'grip_gap_mid_mm', 2)]:
    table.append([title, *[f'{r[field]:.{decimals}f} mm' for r in results]])
table.append(['底部支撑', *[('圈足' if r['stand_radius_mm'][0] else '平底') + f" Ø{r['stand_radius_mm'][1]*2:.1f} mm" for r in results]])
table.append(['容量估算（留 5 mm）', *[f"约 {r['capacity_5mm_below_rim_ml']:.0f} mL" for r in results]])
data = json.dumps(dict(views=views, samples=samples, table=table), ensure_ascii=False).replace('</', '<\\/')
(out/'compare.html').write_text((here/'compare.html').read_text().replace('__DATA__',data))
