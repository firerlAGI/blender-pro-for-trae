"""Build a self-contained four-model viewer. Uses the prior viewer's controls."""
from pathlib import Path
from base64 import b64encode
import json

here = Path(__file__).resolve().parent
dist = here.parents[1] / 'dist'
target = dist / 'tower-04'
views = dict(angle='斜前方', front='正面', side='侧面', white='灰模', top='塔顶', waist='塔腰', base='底座', scene='原场景')
sources = []
reports = []
for folder in ('tower-04', 'tower'):
    for group in ('A','B'):
        source = dist / folder / group
        sources.append({key:'data:image/png;base64,' + b64encode((source.parent/(group+'-original.png') if key=='scene' else source/(key+'.png')).read_bytes()).decode('ascii') for key in views})
        prefix = 'prior-' if folder == 'tower' else ''
        reports.append(json.loads((here/f'{prefix}{group}-checked.json').read_text())['checks'])
labels = ['原版 · 本轮','增强版 0.4.0','原版 · 上轮','增强版 0.3.0']
note = '12 月 18 日两组同时开始。12 月 17 日为上轮。每组各生成一次，均未人工修模。'
data = dict(views=views, sources=sources, note=note, labels=labels, reports=reports)
template = (here / 'compare.html').read_text()
(target/'compare.html').write_text(template.replace('__DATA__', json.dumps(data, ensure_ascii=False).replace('</','<\\/')))
