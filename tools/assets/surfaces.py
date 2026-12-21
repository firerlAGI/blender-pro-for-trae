"""Build packed material and world assets, with actual Cycles previews."""
import sys, json, zipfile
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from models import mark, digest, HERE
from portable import save_library

def packed(path, color=None):
    image=bpy.data.images.load(str(path))
    assert image.size[0]>=1024 and image.size[1]>=512
    if color:image.colorspace_settings.name=color
    image.pack()
    image.filepath_raw='//textures/'+path.name
    image.packed_files[0].filepath=image.filepath_raw
    return image

def environment(key):
    w=bpy.data.worlds.new(key)
    w.use_nodes=True
    tree=w.node_tree
    t=tree.nodes.new('ShaderNodeTexEnvironment')
    t.image=packed(root/(key+'.hdr'))
    t.location=(-630,280)
    tree.links.new(t.outputs[0],tree.nodes['Background'].inputs[0])
    return w

def material(key):
    mat=bpy.data.materials.new(key)
    mat.use_nodes=True
    tree=mat.node_tree
    b=tree.nodes.get('Principled BSDF')
    b.location=(80,240)
    tree.nodes['Material Output'].location=(420,240)
    with zipfile.ZipFile(root/(key+'.zip')) as z:
        for i,(ch,socket) in enumerate([('Color','Base Color'),('Roughness','Roughness'),('NormalGL','Normal'),('Metalness','Metallic'),('Opacity','Alpha')]):
            filename=key+'_1K-JPG_'+ch+'.jpg'
            if filename not in z.namelist():
                assert i>2
                continue
            p=tmp/filename
            p.write_bytes(z.read(filename))
            t=tree.nodes.new('ShaderNodeTexImage')
            t.image=packed(p,'sRGB' if ch=='Color' else 'Non-Color')
            t.location=(-680,480-i*310)
            t.label=ch
            value=t.outputs[0]
            if ch=='NormalGL':
                n=tree.nodes.new('ShaderNodeNormalMap')
                n.location=(-300,-160)
                tree.links.new(value,n.inputs['Color'])
                value=n.outputs[0]
            tree.links.new(value,b.inputs[socket])
    return mat

def studio():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    sc.cycles.samples=4
    sc.cycles.max_bounces=2
    sc.cycles.use_denoising=True
    sc.render.resolution_x=sc.render.resolution_y=192
    sc.render.resolution_percentage=100
    sc.render.film_transparent=True
    sc.render.image_settings.file_format='WEBP'
    sc.render.image_settings.color_mode='RGBA'
    sc.render.image_settings.quality=90
    bpy.ops.object.camera_add(location=(0,-5,1.2))
    sc.camera=bpy.context.object
    sc.camera.rotation_euler=(-sc.camera.location).to_track_quat('-Z','Y').to_euler()
    sc.camera.data.type='ORTHO'
    sc.camera.data.ortho_scale=2.18
    bpy.ops.mesh.primitive_uv_sphere_add(segments=72,ring_count=48)
    ball=bpy.context.object
    bpy.ops.object.shade_smooth()
    return sc,ball

def build(group,keys,worlds):
    sc,ball=studio()
    rows=[]
    if worlds:
        chrome=bpy.data.materials.new('preview')
        chrome.use_nodes=True
        bs=chrome.node_tree.nodes['Principled BSDF']
        bs.inputs['Metallic'].default_value=1
        bs.inputs['Roughness'].default_value=.045
        ball.data.materials.append(chrome)
    else:
        sc.world=environment('studio_small_08')
    for k in keys:
        if worlds:
            asset=sc.world=environment(k)
        else:
            asset=material(k)
            ball.data.materials.clear()
            ball.data.materials.append(asset)
        author='Poly Haven' if worlds else 'ambientCG'
        url=('https://polyhaven.com/a/' if worlds else 'https://ambientcg.com/a/')+k
        row=dict(id=('hdri/' if worlds else 'pbr/')+k,label=names[k],kind='world' if worlds else 'material',
                 group='环境光 HDRI' if worlds else '表面材质 PBR',file=group+'.blend',name=k,author=author,
                 source=url,sha256=digest(root/(k+('.hdr' if worlds else '.zip'))))
        preview=tmp/(k+'.webp')
        sc.render.filepath=str(preview)
        bpy.ops.render.render(write_still=True)
        mark(asset,row,preview)
        rows.append(row)
    sc.render.filepath='//'
    sc.world=None
    for obj in list(bpy.data.objects):bpy.data.objects.remove(obj,do_unlink=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    save_library(out/(group+'.blend'))
    (out/(group+'.json')).write_text(json.dumps(rows,ensure_ascii=False))
    print('PACK',group,len(keys),flush=True)

root,out=[Path(x).resolve() for x in sys.argv[sys.argv.index('--')+1:]]
tmp=root/'maps'
tmp.mkdir(exist_ok=True)
out.mkdir(parents=True,exist_ok=True)
names=dict(line.split(' ',1) for line in (HERE/'surfaces.txt').read_text().splitlines())
materials=[k for k in names if k[0].isupper()]
build('hdri',[k for k in names if k[0].islower()],True)
for i in range(0,len(materials),8):
    build('pbr-'+str(i//8+1),materials[i:i+8],False)
