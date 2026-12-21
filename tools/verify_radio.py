"""Package saved paired Blender trials and a self-contained, group-blind viewer."""
from pathlib import Path
import argparse
import json
import zipfile
import hashlib
from PIL import Image
from radio_report import load_sample

root = Path(__file__).resolve().parents[1]
base = root/'benchmarks/radio-03'
model = 'deepseek-v4.1-flash-1214'


def write_report(samples, out):
    events = {e['trial']:e for e in json.loads((base/'events.json').read_text())}
    prompt = (base/'prompt.txt').read_text().strip()
    expected = hashlib.sha256(prompt.encode()).hexdigest()
    results = json.loads((base/'assessments.json').read_text())
    payload = dict(prompt=prompt, pairs=[],summary=results['summary'])
    out.mkdir(parents=True, exist_ok=True)
    used = set()
    with zipfile.ZipFile(out/'radio-models.zip','w',zipfile.ZIP_DEFLATED) as z:
        z.write(root/'tools/radio_clearance.py','record/radio_clearance.py')
        prefix = 'extension/skills/blender-art-studio/'
        with zipfile.ZipFile(root/'dist/blender-pro-for-trae-0.3.0.vsix') as vsix:
            if vsix.read(prefix+'SKILL.md') != (base/'skill-v3.md').read_bytes():
                raise ValueError('The skill snapshot does not match the VSIX')
            for name in vsix.namelist():
                if name.startswith(prefix) and not name.endswith('/'):
                    z.writestr('record/skill/'+name[len(prefix):],vsix.read(name))
        for p in sorted(base.iterdir()):
            if p.is_file() and p.suffix in ('.json','.md','.txt'):
                content = p.read_text()
                if p.name == 'README.md':
                    content = content.replace('五视角对照与随机隐藏组别（本地 `dist/radio-03/radio.html`）','[五视角对照与随机隐藏组别](../radio.html)')
                    content = content.replace('六个可编辑模型与核验资料（本地 `dist/radio-03/radio-models.zip`） · ','')
                    content = content.replace('![第二轮，左为原版，右为增强组](preview/pair-2.png)',
                                              '[第二轮原版](../V3A2/hero.png) · [第二轮增强组](../V3B3/hero.png)')
                    content = content.replace('(skill-v3.md)','(skill/SKILL.md)')
                elif p.name == 'protocol.md':
                    content = content.replace('../../tools/radio_clearance.py','radio_clearance.py')
                elif p.name == 'skill-v3.md':
                    continue  # already included with its references under record/skill
                z.writestr('record/'+p.name,content)
        for keys in results['pairs']:
            if len(keys)!=2:raise ValueError('A and B required')
            items = []
            for prefix,key,label in zip(('V3A','V3B'),keys,('A　TRAE 原版','B　原版 + Pro')):
                row = events[key]
                folder = samples/key
                assert key.startswith(prefix) and key not in used
                used.add(key)
                assert row['request_sha256']==expected and row['model']==model
                timing = {
                    '时间上限（分）': row['limit_s']//60,
                    '任务用时（秒）': row['seconds'] if row['seconds'] is not None else '超时',
                    '执行代码': row['executions'],
                    '预览调用': row['previews'],
                    '预算内交付': '是' if row['budget_ok'] else '否',
                }
                critique = results['samples'][key]
                if 'artifact' not in row:
                    if row['saved'] or critique.get('scores'):
                        raise ValueError('A missing result cannot be scored')
                    items.append(dict(label=label,key=key,stats=timing,notes=key+' · '+critique['notes']))
                    continue
                replayed = row['artifact']=='replayed.blend'
                filename = row['artifact']
                caption = ' · 回放件' if replayed else ''
                data = load_sample(folder,label+caption,z,key,replayed)
                assert hashlib.sha256((folder/filename).read_bytes()).hexdigest()==row['result_sha256']
                frames = folder/('replayed-review' if replayed else 'review')
                data['crops'] = {}
                for angle in data['images']:
                    with Image.open(frames/(angle+'.png')) as image:
                        l,t,r,b = image.getchannel('A').getbbox()
                        w,h = image.size
                        scale = .88*min(w/(r-l),h/(b-t))
                        data['crops'][angle] = [scale, 50*(1-(l+r)/w), 50*(1-(t+b)/h)]
                qa = json.loads((frames/'metrics.json').read_text())['qa']
                screen = json.loads((folder/'screen.json').read_text())
                if screen['sha256'] != row['result_sha256']:
                    raise ValueError('Assembly screen belongs to a different model')
                z.write(folder/'screen.json',key+'/screen.json')
                gap = screen.get('section',{}).get('median_gap_fraction')
                data['stats'].update({
                    '网格警告数': len(qa['warnings']),
                    '包围盒分离组数（主体外）': len(screen['separated']),
                    '格栅后间距中位数 / 最大尺寸': '未测' if gap is None else f'{gap:.2%}',
                    **timing,
                })
                data.update(notes=key+' · '+critique['notes'],key=key)
                if not critique.get('scores'):
                    items.append(data)
                    continue
                for name,score in zip(('轮廓','比例','功能层次','连接','细节'),critique['scores']):
                    data['stats'][name+'（5 分制）']=score
                data['stats']['造型总分（满分 25）'] = sum(critique['scores'])
                items.append(data)
            fields = dict.fromkeys(k for it in items for k in it['stats'])
            rows = [[k]+[it['stats'].get(k,'—') for it in items] for k in fields]
            payload['pairs'].append(dict(items=items,rows=rows,
                                         missing=any('images' not in it for it in items),
                                         diagnostic=any(not events[k]['saved'] for k in keys),
                                         compliant=all(events[k]['budget_ok'] for k in keys)))
        page = (root/'tools/verify_radio.html').read_text()
        html = page.replace('__DATA__',json.dumps(payload,ensure_ascii=False).replace('<',r'\u003c'))
        (out/'radio.html').write_text(html)
        z.writestr('radio.html',html)


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('samples',type=Path)
    ap.add_argument('out',type=Path)
    args = ap.parse_args()
    write_report(args.samples,args.out)
