"""Package a local Blender library and searchable, fully offline web catalog."""
import base64, hashlib, json, sys, shutil, uuid, zipfile
from pathlib import Path

here=Path(__file__).resolve().parent
root,out=[Path(x).resolve() for x in sys.argv[1:]]
built=root/'built'
out.mkdir(exist_ok=True,parents=True)
lock=json.loads((here/'sources.json').read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def encode(data):return json.dumps(data,ensure_ascii=False,separators=(',',':'))

packs=json.loads((root/'kenney/catalog.json').read_text())['packs']
thumbs={m['id']:root/'kenney'/m['thumb'] for p in packs for m in p['models']}
rows=[]
files={}
for key in [p['id'] for p in packs]+['pbr-'+str(i) for i in range(1,7)]+['hdri']:
    batch=json.loads((built/(key+'.json')).read_text())
    f=key+'.blend'
    shutil.copyfile(built/f,out/f)
    files[f]=digest(out/f)
    for row in batch:
        assert row['file']==f
        if row['kind']!='collection':
            assert row['sha256']==lock['surfaces'][row['name']]['sha256']
        rows.append(row)
assert len(set(r['id'] for r in rows))==len(rows)==4825
groups=sorted(set(r['group'] for r in rows))
cats=['VERSION 1','']+[f"{uuid.uuid5(uuid.NAMESPACE_URL,'blender-pro-cc0/'+g)}:{g}:{g}" for g in groups]
(out/'blender_assets.cats.txt').write_text('\n'.join(cats)+'\n')
meta=dict(format='blender-pro-cc0-1',license='CC0-1.0',kenney_commit=lock['commit'],files=files,items=rows)
(out/'assets.json').write_text(encode(meta))
featured='furniture-kit/loungechair nature-kit/tree-oak car-kit/firetruck city-kit-suburban/building-type-a food-kit/burger-cheese-double pbr/Wood049 factory-kit/robot-arm-a train-kit/train-diesel-a hdri/venice_sunset nature-kit/tent-detailedopen furniture-kit/kitchencoffeemachine pbr/Metal034 nature-kit/canoe food-kit/cup-coffee pbr/Marble012 furniture-kit/chairdesk'.split()
byid={r['id']:r for r in rows}
gallery=[]
for r in [byid[k] for k in featured]+[r for r in rows if r['id'] not in featured]:
    t=thumbs.get(r['id'],root/'maps'/(r['name']+'.webp'))
    if 'preview_sha256' in r:assert digest(t)==r['preview_sha256']
    assert r['source'].startswith(('https://kenney.nl/','https://ambientcg.com/','https://polyhaven.com/')),r['source']
    gallery.append({**{k:r[k] for k in ['id','label','group','source','author','file','kind']},'tags':r.get('tags',[]),
                    'animated':r.get('animated',False),'size':r.get('size'),'thumb':base64.b64encode(t.read_bytes()).decode()})
(out/'index.html').write_text((here/'catalog.html').read_text().replace('/*ROWS*/',encode(gallery).replace('<','\\u003c')))
shutil.copyfile(root/'kenney/LICENSE',out/'Kenney-CC0.txt')
shutil.copyfile(here/'USAGE.md',out/'README.md')
shutil.copyfile(here/'sources.json',out/'sources.json')
names=[*files,'index.html','assets.json','blender_assets.cats.txt','README.md','Kenney-CC0.txt','sources.json']
(out/'SHA256SUMS').write_text(''.join(f'{digest(out/n)}  {n}\n' for n in sorted(names)))
with zipfile.ZipFile(out.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:
    for n in sorted(names+['SHA256SUMS']):z.write(out/n,out.name+'/'+n)
print(out,len(rows),len(groups),digest(out.with_suffix('.zip')))
