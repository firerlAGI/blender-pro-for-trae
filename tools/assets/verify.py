"""Reopen every native library in a disposable background session."""
import bpy, json, sys, hashlib
from pathlib import Path
from collections import Counter
assert bpy.app.background and not bpy.data.filepath
root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
summary=Counter()
if (root/'assets.json').exists():
    meta=json.loads((root/'assets.json').read_text())
    def files():
        for name,digest in meta['files'].items():
            p=root/name
            assert p.resolve().parent==root and hashlib.sha256(p.read_bytes()).hexdigest()==digest
            yield p,[r for r in meta['items'] if r['file']==name]
else:
    def files():
        for p in sorted(root.glob('*.blend')):
            yield p,json.loads(p.with_suffix('.json').read_text())
ids=set()
for f,rows in files():
    with bpy.data.libraries.load(str(f),assets_only=True) as (src,dst):
        for kind in ('collection','material','world'):
            assert set(getattr(src,kind+'s'))=={r['name'] for r in rows if r['kind']==kind},f
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    d=bpy.data
    assert not d.libraries and not d.texts,f
    for im in d.images:
        if im.source=='FILE':
            assert im.packed_file and min(im.size)>0 and im.filepath.startswith('//'),(f,im.name,im.filepath)
            summary['packed_images']+=1
    for r in rows:
        assert r['id'] not in ids,r['id']
        ids.add(r['id'])
        a=getattr(d,r['kind']+'s')[r['name']]
        assert a.asset_data and a.asset_data.license=='CC0-1.0' and a['source_id']==r['id'],r['id']
        assert a.preview and min(a.preview.image_size)>0,(r['id'],'preview')
        if r['kind']=='collection':
            assert sum(o.type=='MESH' and bool(o.data.polygons) for o in a.all_objects)==r['meshes'],r['id']
        elif r['kind']=='material':
            assert all(a.node_tree.nodes['Principled BSDF'].inputs[k].is_linked for k in ['Normal','Base Color','Roughness'])
        else:
            assert a.node_tree.nodes['Background'].inputs['Color'].is_linked
        summary[r['kind']]+=1
    summary['files']+=1
    print('CHECK',f.name,len(rows),flush=True)
print('VERIFIED',summary)
assert (summary['collection'],summary['material'],summary['world'])==(4764,46,15)
