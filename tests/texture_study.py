"""Same square spiral and wood, different physical representation. Blender 4.5."""
import sys, runpy
from pathlib import Path
import bpy
import numpy as np

root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
assert bpy.app.background and not bpy.data.filepath and not out.exists()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.001
scripts=root/'.trae/skills/blender-pro-for-trae/scripts'
index=root/'dist/BlenderPro-CC0/assets.json'
api=runpy.run_path(str(scripts/'assets.py'))
wood=bpy.data.materials[api['insert'](index,'pbr/Wood049')['name']]
# Strip local library references on the sample copies without touching the pack.
for node in wood.node_tree.nodes:
    if node.type=='TEX_IMAGE':
        source=node.image
        image=source.copy()
        image.filepath_raw='//textures/'+source.name
        assert image.packed_file
        image.packed_files[0].filepath=image.filepath_raw
        node.image=image
# Build a two-turn squared spiral in millimetres, with a round bevel on its shoulders.
path=[(0,-30),(-30,-30),(-30,30),(30,30),(30,-15),(-15,-15),(-15,15),(15,15),(15,0),(0,0)]
def profile(x,y):
    dist=np.full_like(x,np.inf)
    for (a,b),(c,d) in zip(path,path[1:]):
        t=np.clip(((x-a)*(c-a)+(y-b)*(d-b))/((c-a)**2+(d-b)**2),0,1)
        dist=np.minimum(dist,np.hypot(x-a-t*(c-a),y-b-t*(d-b)))
    z=np.clip((4.3-dist)/2.4,0,1)
    return z*z*(3-2*z)

res=512
axis=(np.arange(res)+.5)*80/res-40
height=profile(*np.meshgrid(axis,axis))
mask=bpy.data.images.new('Spiral',width=res,height=res,alpha=False)
mask.colorspace_settings.name='Non-Color'
mask.pixels.foreach_set(np.stack([height,height,height,np.ones_like(height)],axis=-1).astype('f').ravel())
mask.pack()
def surface(i):
    mat=wood.copy()
    mat.name=['Wood ink','Wood bump','Wood relief'][i]
    nodes=mat.node_tree.nodes
    bs=nodes['Principled BSDF']
    connect=mat.node_tree.links.new
    if i<2:
        tex=nodes.new('ShaderNodeTexImage')
        tex.image=mask
        tex.location=(-690,820)
        tex.extension='EXTEND'
        if i==0:
            mix=nodes.new('ShaderNodeMixRGB')
            mix.location=(-220,670)
            mix.inputs[2].default_value=(.015,.049,.056,1)
            connect(tex.outputs[0],mix.inputs[0])
            connect(bs.inputs['Base Color'].links[0].from_socket,mix.inputs[1])
            connect(mix.outputs[0],bs.inputs['Base Color'])
        else:
            bump=nodes.new('ShaderNodeBump')
            bump.location=(-170,780)
            bump.inputs['Distance'].default_value=2.4
            connect(tex.outputs[0],bump.inputs['Height'])
            connect(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
            connect(bump.outputs[0],bs.inputs['Normal'])
    return mat

for i,name in enumerate(['01 Ink','02 Bump','03 Relief']):
    n=241 if i==2 else 2
    side=np.linspace(-40,40,n)
    x,y=np.meshgrid(side,side)
    z=profile(x,y)*2.4 if i==2 else np.zeros_like(x)
    verts=np.column_stack([x.ravel(),y.ravel(),z.ravel()]).tolist()
    faces=[(j,j+1,j+1+n,j+n) for j in range(n*(n-1)) if (j+1)%n]
    rim=[*range(n), *range(2*n-1,n*n,n), *range(n*n-2,n*(n-1)-1,-1), *range(n*(n-2),0,-n)]
    base=len(verts)
    verts.extend([(verts[k][0],verts[k][1],-7) for k in rim])
    for a,k in enumerate(rim):
        b=(a+1)%len(rim)
        faces.append((k,base+a,base+b,rim[b]))
    faces.append(tuple(reversed(range(base,len(verts)))))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    assert not mesh.validate()
    uv=mesh.uv_layers.new()
    for poly in mesh.polygons:
        top=poly.index<(n-1)**2
        poly.use_smooth=top
        for loop in poly.loop_indices:
            a,b,c=verts[mesh.loops[loop].vertex_index]
            if not top and poly.index<len(faces)-1:
                if abs(poly.normal.x)>.5:a+=np.sign(a)*(-c)
                else:b+=np.sign(b)*(-c)
            uv.uv[loop].vector=((a+40)/80,(b+40)/80)
    obj=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    obj.location.x=(i-1)*89
    mesh.materials.append(surface(i))
    assert abs(max(v.co.z for v in mesh.vertices)-(2.4 if i==2 else 0))<1e-5
    if i==0:
        audit=runpy.run_path(str(scripts/'texture_review.py'))['uv_stats']
        assert audit(obj)['stretch_max']==1
        obj.scale.x=3
        bpy.context.view_layer.update()
        assert audit(obj)['stretch_max']==3
        obj.scale.x=1
        uv.uv[0].vector=uv.uv[1].vector
        assert audit(obj)['collapsed_or_invalid_uv']>0
        uv.uv[0].vector=(0,0)
        bpy.context.view_layer.update()
        assert audit(obj)['stretch_max']==1
    if i==2:
        # Includes very narrow triangles from tessellating the flat underside.
        stats=audit(obj)
        assert 2 < stats['stretch_max'] < 2.5, stats
wood.use_fake_user=False
bpy.ops.outliner.orphans_purge(do_recursive=True)
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type=='VIEW_3D':
                space.region_3d.view_distance=380
                space.clip_end=5000
bpy.context.view_layer.update()
sys.path.insert(0,str(root/'tools/assets'))
from portable import save_library
save_library(out)
