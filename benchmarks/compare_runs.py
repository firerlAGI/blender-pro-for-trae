"""Local overview and portable bundle with the six models and three comparison pages."""
import hashlib, json, zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
dist=root/'dist'
folder=dist/'retest-04'
folder.mkdir(exist_ok=True)
cards=[]
links=[]
for slug,title,view in [('square','广州花城广场','angle'),('phone-18','iPhone 18 Pro Max','rear'),('tower-04','广州塔','angle')]:
    events=json.loads((root/'benchmarks'/slug/'events.json').read_text())
    assert [e['group'] for e in events]==['A','B']
    assert len({e['model'] for e in events})==1
    assert [e['prompt'] for e in events]==[f'/{name} 做一个'+(' ' if slug=='phone-18' else '')+title for name in ['blender','blender-art-studio']]
    assert all(e['objects_start']==0 and e['objects_end']>0 for e in events)
    assert all(any(c['tool']=='Skill' for c in e['calls']) for e in events)
    times=[]
    for e in events:
        k=e['group']
        p=dist/slug/f'{k}.blend'
        rep=json.loads((root/'benchmarks'/slug/f'{k}-checked.json').read_text())
        assert hashlib.sha256(p.read_bytes()).hexdigest()==rep['sha256']==e['sha256']
        times.append(f"{e['seconds']/60:.1f} 分钟")
        links.append(p)
    thumb=dist/slug/f'pair-{view}.png'
    links.extend([thumb,dist/slug/'compare.html'])
    cards.append(f'''<article><a href="../{slug}/compare.html"><img src="../{slug}/{thumb.name}" alt="{title}，原版在左，增强版在右"><h2>{title}　↗</h2></a>
    <p>原版 {times[0]}　·　增强版 {times[1]}</p>
    <a href="../{slug}/A.blend" download>原版模型</a>　<a href="../{slug}/B.blend" download>增强版模型</a></article>''')
path=folder/'index.html'
path.write_text('''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>三组实物建模复测</title>
<style>*{box-sizing:border-box}body{font:16px/1.55 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;margin:5vw;color:#183137;background:#f6f7f6}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,310px),1fr));gap:20px}article{background:white;border-radius:15px;padding:16px;box-shadow:0 3px 14px #1233}h1{font-size:clamp(26px,4vw,42px);margin:10px 0}h2{font-size:21px;margin:16px 0 4px}p{color:#455c64;margin:5px 0 20px}a{color:#06485e;text-underline-offset:4px}article>a:first-child{text-decoration:none;display:block}img{width:100%;display:block;aspect-ratio:1/1;object-fit:contain;background:#eef3f6;border-radius:10px}a:hover{color:#027c77}</style>
<header>TRAE CN　/　BLENDER　·　2026.12.18</header><h1>原版与 0.4.0 实物建模复测</h1>
<p>每组并行生成一次。左为原版，右为增强版。点击图片可同步缩放、随机盲看和查看实测数据。</p><main>'''+''.join(cards)+'''</main><p style="margin-top:24px">使用同一模型、独立空场景和相同的简短提示。仅更换斜杠调用。耗时包括预览和重试，单次结果不代表稳定表现。</p></html>''')
links.append(path)
with zipfile.ZipFile(folder/'models-and-views.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
    for p in links:z.write(p,p.relative_to(dist))
print(len(links),'files OK')
