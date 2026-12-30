# SPDX-License-Identifier: GPL-3.0-or-later
# Modified 2026-12-30 for Blender Pro 0.15 RC1, see NOTICE.md.
"""Generated Blender materials. No external textures or runtime dependencies."""
import bpy,math,numpy as np
from anatomy import EYES,LIPS
def material(name,color,roughness):
    m=bpy.data.materials.new(name)
    if not m.use_nodes:m.use_nodes=True
    m.diffuse_color=(*color,1)
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=m.diffuse_color
    p.inputs['Roughness'].default_value=roughness
    return m,p
def skin(mesh,v,tone):
    m,p=material('Skin | sienna',(.43,.205,.122),.49)
    p.inputs['Subsurface Weight'].default_value=.12
    p.inputs['Subsurface Scale'].default_value=.0019
    n=m.node_tree.nodes
    link=m.node_tree.links.new
    def new(kind,x,y):
        a=n.new('ShaderNode'+kind)
        a.location=(x,y)
        return a
    attr=mesh.color_attributes.new(name='Complexion',type='FLOAT_COLOR',domain='POINT')
    for i,(x,y,z) in enumerate(v[:-2]*100):
        cheek=math.exp(-((abs(x)-40)/21)**2-((y+27)/19)**2-((z-7)/16)**2)
        eye=math.exp(-((abs(x)-30)/18)**2-(y/11)**2-((z-14)/15)**2)
        tint=math.exp(-(x/13)**2-((y+35)/12)**2-((z-38)/15)**2)
        ear=math.exp(-((abs(x)-73)/12)**2-((y+12)/36)**2-((z+54)/25)**2)
        attr.data[i].color=(.415+.053*cheek-.14*eye+.03*tint,.192-.036*cheek-.078*eye-.038*tint-.04*ear,.113-.012*cheek-.023*eye-.011*tint,1)
    for j,ring in enumerate(LIPS):
        for i in ring:
            darkness=[.9,1,.96,.88,.66,.46,.23,.13][j]
            c=np.array([.38,.116,.089]) if j else np.array([.42,.145,.092])
            attr.data[int(i)].color=(*(darkness*c),1)
    for eye in EYES:
        for ring,color in zip(eye[:5],[(.2,.05,.035),(.38,.10,.07),(.43,.16,.12),(.32,.103,.065),(.3,.113,.075)]):
            for i in ring:attr.data[int(i)].color=(*color,1)
    if tuple(tone)!=(1,1,1):
        values=np.empty((len(attr.data),4),dtype='f')
        attr.data.foreach_get('color',values.ravel())
        values[:,:3]*=tone
        attr.data.foreach_set('color',values.ravel())
        m.diffuse_color=(*(.415*np.array(tone)*[1,.463,.272]),1)
    col=new('VertexColor',-890,555)
    col.layer_name='Complexion'
    tex=new('TexCoord',-1350,50)
    def noise(scale,detail,y):
        a=new('TexNoise',-1100,y)
        a.inputs['Scale'].default_value=scale
        a.inputs['Detail'].default_value=detail
        link(tex.outputs['Object'],a.inputs['Vector'])
        return a.outputs['Fac']
    speck=noise(290,3,330)
    mix=new('MixRGB',-340,425)
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=.22
    link(col.outputs[0],mix.inputs[1]);link(speck,mix.inputs[2])
    link(mix.outputs[0],p.inputs['Base Color'])
    pores=noise(2050,2,-135)
    bump=new('Bump',-345,-155)
    bump.inputs['Strength'].default_value=.32
    bump.inputs['Distance'].default_value=.000048
    link(pores,bump.inputs['Height']);link(bump.outputs['Normal'],p.inputs['Normal'])
    return m
def eye_material():
    return material('Sclera',(.52,.438,.38),.22)[0]
def eyeball(c,side,gaze,white,iris):
    # Build a spherical anterior surface with a corneal dome and a radial iris pattern.
    radius=.01435
    s=88
    rings=tuple(np.linspace(.001,.51,28))+tuple(np.linspace(.55,math.pi-.002,28))
    verts=[]; colors=[]; faces=[]
    rng=np.random.default_rng(91)
    fib=rng.random(s)
    for j,a in enumerate(rings):
        r=math.sin(a)*radius
        t=r/.00582 if a<1.57 else 5
        bulge=.00064*max(0,1-t*t)**2
        for i in range(s):
            phi=2*math.pi*i/s
            verts.append((r*math.cos(phi),-radius*math.cos(a)-bulge,r*math.sin(phi)))
            if t<.405:
                rgb=(.003,.002,.0015)
            elif t<=1:
                fac=(.58+.67*fib[i]+.16*math.sin(phi*17+t*10))*(.28+.72*math.sin((t-.405)*math.pi/.595))
                rgb=tuple(x*fac for x in iris)
            elif t<=1.05:rgb=(.017,.009,.006)
            else:rgb=(.39,.328,.295)
            colors.append((*rgb,1))
            if j:
                k=(j-1)*s+i;l=(j-1)*s+(i+1)%s
                faces.append((k,k+s,l+s,l))
    end=len(verts)-s
    faces.extend([tuple(range(s)),tuple(reversed(range(end,end+s)))])
    mesh=bpy.data.meshes.new('Cornea & iris '+side)
    mesh.from_pydata(verts,[],faces);mesh.update()
    att=mesh.color_attributes.new(name='Iris',type='FLOAT_COLOR',domain='POINT')
    att.data.foreach_set('color',np.array(colors,dtype='f').ravel())
    if not white:
        m,p=material('Amber '+side,(.28,.17,.12),.18)
        p.inputs['Coat Weight'].default_value=.48
        p.inputs['Coat Roughness'].default_value=.10
        node=m.node_tree.nodes.new('ShaderNodeVertexColor');node.layer_name='Iris';node.location=(-310,335)
        m.node_tree.links.new(node.outputs[0],p.inputs['Base Color'])
    else:m=white
    mesh.materials.append(m)
    for poly in mesh.polygons:poly.use_smooth=True
    ob=bpy.data.objects.new('Eye.'+side,mesh)
    bpy.context.collection.objects.link(ob)
    ob.location=c
    ob.location.y-=.00105
    ob.location.z-=.00008
    ob.rotation_euler.z=math.radians(gaze[0])
    ob.rotation_euler.x=-math.radians(gaze[1])
    return ob
