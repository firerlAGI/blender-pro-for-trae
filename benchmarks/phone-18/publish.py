"""Embed the two sets of renders and measurements in an offline comparison."""
from pathlib import Path
from base64 import b64encode
import json
here = Path(__file__).resolve().parent
target = here.parents[1] / 'dist/phone-18'
views = dict(angle='背面斜视', rear='背面', front='正面', camera='镜头', screen='屏幕顶部',
             port='底部接口', volume='音量键', side='电源键', white='灰模', scene='原场景')
sources = []
reports = []
for group in ('A', 'B'):
    source = target/group
    images = {}
    for key in views:
        path = target/(group+'-original.png') if key=='scene' else source/(key+'.png')
        images[key] = 'data:image/png;base64,' + b64encode(path.read_bytes()).decode('ascii')
    sources.append(images)
    reports.append(json.loads((here/f'{group}-checked.json').read_text())['checks'])
note = '两组仅发送「做一个 iPhone 18 Pro Max」。均使用相同模型，各生成一次，未人工修模。'
data = dict(views=views, sources=sources, note=note, labels=['原版','增强版 0.4.0'], reports=reports)
template = (here/'compare.html').read_text()
(target/'compare.html').write_text(template.replace('__DATA__', json.dumps(data, ensure_ascii=False).replace('</','<\\/')))
