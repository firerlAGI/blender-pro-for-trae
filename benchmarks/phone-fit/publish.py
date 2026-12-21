from pathlib import Path
from base64 import b64encode
import json
here=Path(__file__).resolve().parent
out=here.parents[1]/'dist/phone-fit'
views=dict(rear='背面',front='正面',angle='斜后方',camera='相机',volume='左侧',side='右侧',port='底部',screen='屏幕',white='灰模')
models={}
for k,label,short in [('A','原版 1.0.6','原版'),('B','增强版 0.4.0','0.4.0'),('Trial','通用版 0.6.0','0.6.0'),('Study','独立精模 · 参照','独立精模')]:
    if not (here/(k+'-report.json')).is_file():continue
    src=here.parent/'phone-18' if k in ('A','B') else here
    info=json.loads((src/'frames.json').read_text())[k]
    frame=json.loads((src/'parts.json').read_text())[k]['frame']
    center=json.loads((src/(k+'-boxes.json')).read_text())[frame]['center']
    images={v:'data:image/png;base64,'+b64encode((out.parent/src.name/k/(v+'.png')).read_bytes()).decode('ascii') for v in views}
    models[k]=dict(label=label,short=short,cx=center[0],cz=center[2],height=info['height']*info['mm_per_unit'],view=images,report=json.loads((here/(k+'-report.json')).read_text()))
data=json.dumps(dict(models=models,views=views),ensure_ascii=False).replace('</','<\\/')
(out/'compare.html').write_text((here/'compare.html').read_text().replace('__JSON__',data))
