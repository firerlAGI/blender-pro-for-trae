"""Convert the pinned, self-contained Kenney glTFs to collection assets in Blender 4.5."""
import bpy
from pathlib import Path
import hashlib, json, math, sys, uuid
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from portable import save_library
SHA = json.loads((HERE/'sources.json').read_text())['commit']
GROUPS = dict(line.split(' ',1) for line in (HERE/'groups.txt').read_text().splitlines())
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def mark(asset, row, preview):
    asset.asset_mark()
    a = asset.asset_data
    a.author = row['author']
    a.license = 'CC0-1.0'
    a.description = row['label']+' · '+row['id']
    a.catalog_id = str(uuid.uuid5(uuid.NAMESPACE_URL, 'blender-pro-cc0/'+row['group']))
    for t in (row['group'],row['author'],'CC0',*row.get('tags',[])):
        a.tags.new(t)
    asset['source_url'] = row['source']
    asset['source_id'] = row['id']
    asset['license'] = 'CC0-1.0'
    with bpy.context.temp_override(id=asset):
        assert 'FINISHED' in bpy.ops.ed.lib_id_load_custom_preview(filepath=str(preview))
    assert asset.preview and min(asset.preview.image_size)>0, asset.name

def convert(root, out, p):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ctx=bpy.context
    key=p['id']
    assert p['license']=='CC0-1.0' and p['author']=='Kenney'
    rows=[]
    for m in p['models']:
        f=root/m['file']
        thumb=root/m['thumb']
        data=f.read_bytes()
        assert data[:4]==b'glTF' and len(data)==int.from_bytes(data[8:12],'little')
        gltf=json.loads(data[20:20+int.from_bytes(data[12:16],'little')])
        for item in gltf.get('buffers',[])+gltf.get('images',[]):
            assert 'uri' not in item or item['uri'].startswith('data:')
        before=set(bpy.data.objects)
        ok=bpy.ops.import_scene.gltf(filepath=str(f),import_pack_images=True,import_select_created_objects=False,disable_bone_shape=True,loglevel=40)
        assert 'FINISHED' in ok
        objects=set(bpy.data.objects)-before
        meshes=[o for o in objects if o.type=='MESH' and len(o.data.polygons)]
        assert meshes, m['id']
        ctx.view_layer.update()
        points=[o.matrix_world@Vector(corner) for o in meshes for corner in o.bound_box]
        lo=[min(v[i] for v in points) for i in range(3)]
        hi=[max(v[i] for v in points) for i in range(3)]
        size=[round(b-a,5) for a,b in zip(lo,hi)]
        assert all(math.isfinite(n) for n in size) and max(size)>0, m['id']
        name=m['id'].split('/')[1]
        c=bpy.data.collections.new(name)
        for o in objects:
            c.objects.link(o)
            for old in list(o.users_collection):
                if old!=c:old.objects.unlink(o)
        c.instance_offset=((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2])
        row=dict(id=m['id'],label=m['name'],group=GROUPS[key],kind='collection',file=key+'.blend',name=c.name,
                 author=p['author'],source=p['url'],sha256=digest(f),preview_sha256=digest(thumb),
                 size=size,meshes=len(meshes),animated=bool(gltf.get('animations')))
        row['tags']=list(dict.fromkeys(v for k,v in keywords if k in name))
        mark(c,row,thumb)
        rows.append(row)
    # The source GLBs often embed the same color atlas hundreds of times.
    shared={}
    for im in list(bpy.data.images):
        if im.source!='FILE':continue
        assert im.packed_file, im.name
        sig=hashlib.sha256(im.packed_file.data).hexdigest()
        dup=(sig,im.colorspace_settings.name,im.alpha_mode)
        if dup in shared:
            im.user_remap(shared[dup])
            bpy.data.images.remove(im)
        else:
            shared[dup]=im
            im.filepath_raw='//textures/'+sig[:16]+('.png' if im.packed_file.data.startswith(b'\x89PNG') else '.jpg')
            im.packed_files[0].filepath=im.filepath_raw
    save_library(out/(key+'.blend'))
    (out/(key+'.json')).write_text(json.dumps(rows,ensure_ascii=False))
    print('PACK',key,len(rows),flush=True)

if __name__=='__main__':
    root,out,*only=sys.argv[sys.argv.index('--')+1:]
    root,out=Path(root).resolve(),Path(out).resolve()
    out.mkdir(parents=True,exist_ok=True)
    import subprocess
    assert not subprocess.check_output(['git','-C',str(root),'status','--porcelain'])
    assert subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD']).decode().strip()==SHA
    keywords=[line.split(' ',1) for line in (HERE/'keywords.txt').read_text().splitlines() if line]
    for p in json.loads((root/'catalog.json').read_text())['packs']:
        if only and p['id'] not in only:continue
        convert(root,out,p)
