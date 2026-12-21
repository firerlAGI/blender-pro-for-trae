"""Build an offline two-up viewer from the paired bronze trial."""
import base64
import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
out = here.parents[1] / 'dist/zun-061'
events = json.loads((here/'events.json').read_text())
views = dict(angle='对角视图',front='正面',detail='羊首近景',side='右侧',back='背面',left='左侧',top='俯视',base='器底',rim='方口与颈部',white='灰模',shoulder='肩部',foot='腹部与圈足',section='等比例纵剖',original='原场景',draft='过程 · 器身',second='过程 · 初次装配',third='过程 · 复查后')
samples, results, times = [], [], []
for key, label, event in zip('AB', ['官方版 1.0.6', '增强版 0.6.1'], events):
    r = json.loads((here/f'{key}-measure.json').read_text())
    assert event['group'] == key
    assert event['sha256'] == r['sha256'] == hashlib.sha256((out/f'{key}.blend').read_bytes()).hexdigest()
    images = {}
    for name in views:
        ext, mime = ('svg','svg+xml') if name in ('section','lip') else ('png','png')
        img=out/key/f'{name}.{ext}'
        if name in ('draft','second','third'):
            img=here/'stages'/key/(name+'.png')
        blob=base64.b64encode(img.read_bytes()).decode()
        images[name] = f'data:image/{mime};base64,{blob}'
    spin=['data:image/jpeg;base64,'+base64.b64encode((out/key/'spin'/f'{i:02d}.jpg').read_bytes()).decode() for i in range(24)]
    samples.append(dict(label=label,spin=spin, cmd=event['prompt'].split()[0], views=images))
    results.append(r)
    if event['seconds'] is None:
        times.append('无结束记录')
        continue
    m, s = divmod(round(event['seconds']), 60)
    times.append(f'{m} 分 {s:02d} 秒')
table = [['生成用时', *times]]
for title, field, decimals in [
    ('含饰件通高','height_mm',1),('器身高度','body_mm',1),('口沿外跨','rim_mm',1),('轴线附近内腔深度','cavity_mm',1),('整体正面宽度','width_mm',1),('整体前后深度','depth_mm',1)]:
    table.append([title,*[f'{r[field]:,.1f} mm' if r[field] is not None else '未命中' for r in results]])
table.append(['两侧羊首跨度 / 口沿投影宽', *[f'{r["apparent_width_ratio"]:.1f}%' for r in results]])
for title, field in [('几何对象数','count'),('求值后三角面数','triangles'),('未参与构面的顶点','unused'),('零面积三角面','degenerate')]:
    table.append([title,*[f'{r[field]:,}' for r in results]])
views={'angle':views.pop('angle'),'spin':'环看 360°',**views}
data = json.dumps(dict(views=views, samples=samples, table=table), ensure_ascii=False).replace('</', '<\\/')
template = (here/'compare.html').read_text()
(out/'compare.html').write_text(template.replace('__DATA__',data))
