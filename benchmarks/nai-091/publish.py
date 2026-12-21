"""Build an offline two-up viewer from the paired character trial."""
import base64
import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
out = here.parents[1] / 'dist/nai-091'
events = json.loads((here/'events.json').read_text())
views = dict(angle='斜前方',front='正面',detail='面部近景',side='右侧',back='背面',left='左侧',top='俯视',base='仰视',upper='斜俯视',white='灰模',rear='斜后方',foot='腹部与双脚')
samples, results, times = [], [], []
for key, label, event in zip('AB', ['增强版 0.6.1', '增强版 0.9.1'], events):
    source=out if key=='B' else out.parent/'nai-061'
    bench=here if key=='B' else here.parent/'nai-061'
    r=json.loads((bench/'B-measure.json').read_text())
    assert event['group'] == key
    assert event['sha256'] == r['sha256'] == hashlib.sha256((source/'B.blend').read_bytes()).hexdigest()
    images = {}
    for name in views:
        ext, mime = ('svg','svg+xml') if name in ('section','lip') else ('png','png')
        img=source/'B'/f'{name}.{ext}'
        blob=base64.b64encode(img.read_bytes()).decode()
        images[name] = f'data:image/{mime};base64,{blob}'
    samples.append(dict(label=label,cmd=event['prompt'].split()[0], views=images))
    results.append(r)
    if event['seconds'] is None:
        times.append('无结束记录')
        continue
    m, s = divmod(round(event['seconds']), 60)
    times.append(f'{m} 分 {s:02d} 秒')
table = []
for title,field in [('宽高比','width_mm'),('前后深度与高度之比','depth_mm')]:
    table.append([title,*[f"{r[field]/r['height_mm']:.2f}" for r in results]])
for title, field in [('几何对象数','count'),('求值后三角面数','triangles'),('未参与构面的顶点','unused'),('零面积三角面','degenerate')]:
    table.append([title,*[f'{r[field]:,}' for r in results]])
data = json.dumps(dict(views=views, samples=samples, table=table), ensure_ascii=False).replace('</', '<\\/')
template = (here/'compare.html').read_text()
(out/'compare.html').write_text(template.replace('__DATA__',data))