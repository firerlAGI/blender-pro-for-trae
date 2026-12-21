"""Read dimensions from evaluated vertices using the annotated part map."""
import hashlib, json, sys
from pathlib import Path
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'.trae/skills/blender-pro-for-trae/scripts'))
from check_facts import compare


def inspect(k, parts):
    boxes = json.loads((here/f'{k}-boxes.json').read_text())
    m = {}
    def record(key,value,why,unit='mm'):
        row = dict(value=round(value,3) if type(value)==float else value,evidence=why)
        if unit: row['unit']=unit
        m[key]=row
    def obj(key):
        return boxes[parts[key]]
    frame=obj('frame')
    front=obj('front')['min'][1]
    rear=obj('back')['max'][1]
    bump=obj('bump')['max'][1]
    glass=[boxes[name] for name in parts['glass']]
    record('length',frame['size'][2],parts['frame']+' 沿机身长轴的极值差')
    record('width',frame['size'][0],parts['frame']+' 横向极值差，排除按键')
    record('depth',rear-front,parts['front']+' 至 '+parts['back']+' 两个外表面，排除 UI 和装饰物')
    record('plateau',bump-rear,parts['bump']+' 的外表面到后盖')
    record('glass',sum(g['max'][1] for g in glass)/len(glass)-bump,'三枚镜头玻璃各自最高点的平均值减去平台表面，排除金属环')
    centers={(round(g['center'][0],1),round(g['center'][2],1)) for g in glass}
    print(k,'rear camera positions (from back)',[(-x,z) for x,z in sorted(centers)])
    record('lenses',len(centers),'按独立镜头玻璃中心去重，排除传感器和闪光灯','个')
    layout=len(centers)==3 and sum(x for x,z in centers)>0 and all(z>0 for x,z in centers) and obj('flash')['center'][0]<0 and obj('flash')['center'][2]>0
    record('layout',layout,'从背面看，画面左边为正 X。按三摄中心的平均横坐标判别整组方位，单个镜头的横坐标 '+str(sorted(x for x,z in centers))+'，闪光灯横坐标 '+str(round(obj('flash')['center'][0],2))+' 毫米。', None)
    record('flash',obj('flash')['size'][0],parts['flash']+' 可见发光面横径，排除外框')
    buttons={tuple(round(n,1) for n in boxes[name]['center']) for name in parts['keys']}
    record('controls',len(buttons),'侧边可辨认的独立控制件位置，合并键帽与边框。'+', '.join(parts['keys']),'个')
    for key in ('island','port'):
        record(key, bool(parts[key] and obj(key)['size'][0]>0),parts[key]+' 与局部复拍相互核对，仅判断有无外观',None)
    digest=hashlib.sha256((here.parents[1]/f'dist/phone-18/{k}.blend').read_bytes()).hexdigest()
    result=dict(subject='iPhone 18 Pro Max',sha256=digest,measurements=m)
    checked=compare(json.loads((here/'reference.json').read_text()),result)
    for suffix,data in [('measured',result),('checked',checked)]:
        (here/f'{k}-{suffix}.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(k,checked['counts'],{key:r['value'] for key,r in m.items()})


for k,parts in json.loads((here/'parts.json').read_text()).items():
    inspect(k,parts)
