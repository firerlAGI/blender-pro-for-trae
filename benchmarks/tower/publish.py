"""Assemble the offline viewer from unmodified render files."""
from pathlib import Path
import json
from base64 import b64encode

here=Path(__file__).resolve().parent
dest=here.parents[1]/'dist/tower'
views=dict(angle='斜前方',front='正面',side='侧面',white='灰模',top='塔顶',waist='塔腰',base='底座',scene='原场景')
sources=[]
for key in ('A','B'):
    images={}
    for name in views:
        p=(dest/(key+'-original.png') if name=='scene' else dest/key/(name+'.png'))
        images[name]='data:image/png;base64,'+b64encode(p.read_bytes()).decode('ascii')
    sources.append(images)
note='使用相同模型，各生成一次。两边都通过 TRAE 会话发送斜杠指令，未追加任何造型要求。'
payload=json.dumps(dict(views=views,sources=sources,note=note),ensure_ascii=False)
(dest/'compare.html').write_text((here/'compare.html').read_text().replace('__DATA__',payload))
