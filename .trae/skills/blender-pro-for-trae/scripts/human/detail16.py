# SPDX-License-Identifier: GPL-3.0-or-later
"""Stable rest coordinates for skin and fibre-based hair options."""
import numpy as np
import math,bpy

def complexion(mesh,mat,points,mode):
    if mode=='classic':return
    # Rest coordinates follow the surface after deformation, unlike Object texture space.
    co=mesh.attributes.new('Dermis rest','FLOAT_VECTOR','POINT')
    co.data.foreach_set('vector',np.asarray(points[:-2]*.1,dtype='f').ravel())
    X,Y,Z=points[:-2].T*100
    local=np.exp(-((abs(X)-31)/26)**2-((Y+21)/16)**2-((Z-17)/24)**2)
    local+=.60*np.exp(-(X/14)**2-((Y+22)/18)**2-((Z-25)/20)**2)
    mask=mesh.attributes.new('Cheek tint','FLOAT','POINT')
    mask.data.foreach_set('value',np.minimum(1,local).astype('f'))
    n=mat.node_tree.nodes;link=mat.node_tree.links.new
    p=n.get('Principled BSDF')
    p.inputs['Subsurface Weight'].default_value=.083
    p.inputs['Specular IOR Level'].default_value=.32
    def node(kind,x,y):
        a=n.new('ShaderNode'+kind);a.location=(x,y)
        return a
    uv=node('Attribute',-1710,-200);uv.attribute_name=co.name
    for a in list(n):
        if a.type=='TEX_NOISE':link(uv.outputs['Vector'],a.inputs['Vector'])
        if a.type=='BUMP':
            a.inputs['Strength'].default_value=.34;a.inputs['Distance'].default_value=.000073
    blotch=node('TexNoise',-1350,-640);blotch.inputs['Scale'].default_value=94
    blotch.inputs['Detail'].default_value=4
    link(uv.outputs['Vector'],blotch.inputs[0])
    rough=node('MapRange',-530,-655)
    rough.inputs[3].default_value=.38;rough.inputs[4].default_value=.78
    link(blotch.outputs[0],rough.inputs[0]);link(rough.outputs[0],p.inputs['Roughness'])
    a=node('Attribute',-1140,990);a.attribute_name=mask.name
    def stain(factor,rgb,amount,x):
        m=node('MixRGB',x,680);m.blend_type='MULTIPLY'
        col=p.inputs['Base Color']
        link(col.links[0].from_socket,m.inputs[1]);m.inputs[2].default_value=(*rgb,1)
        s=node('Math',x,940);s.operation='MULTIPLY';s.inputs[1].default_value=amount
        link(factor,s.inputs[0]);link(s.outputs[0],m.inputs[0])
        link(m.outputs[0],col)
    stain(a.outputs['Fac'],(1.13,.81,.84),.7,65)
    if mode=='freckles':
        dots=node('TexVoronoi',-830,1570)
        dots.inputs['Scale'].default_value=158
        link(uv.outputs['Vector'],dots.inputs['Vector'])
        ramp=node('MapRange',-555,1500)
        ramp.inputs[1].default_value=.055;ramp.inputs[2].default_value=.19
        ramp.inputs[3].default_value=1;ramp.inputs[4].default_value=0
        link(dots.outputs['Distance'],ramp.inputs[0])
        fac=node('Math',-330,1400);fac.operation='MULTIPLY'
        link(a.outputs['Fac'],fac.inputs[0]);link(ramp.outputs[0],fac.inputs[1])
        stain(fac.outputs[0],(.44,.24,.20),.94,338)
    p.location=(635,300);n.get('Material Output').location=(1010,300)

def curls(guide,origin,strand,rng):
    t=np.linspace(0,1,22)
    for i in range(5350):
        u=rng.uniform(0,len(guide));j=int(u)
        v=rng.random()**1.6*(len(guide[0])-1);k=int(v)
        a=(1-u+j)*guide[j]+(u-j)*guide[(j+1)%len(guide)]
        q=(1-v+k)*a[k]+(v-k)*a[k+1]
        d=(q-origin)/np.linalg.norm(q-origin)
        z=np.cross(d,[.01,0,1]);z/=np.linalg.norm(z)
        x=np.cross(d,z)
        phase=t*rng.uniform(7.6,13.5)+rng.random()*6.28
        length=rng.uniform(.007,.015)*(.55+.52*max(0,d[2]))
        r=rng.uniform(.0026,.0047)*(1+.26*t)
        path=q+np.outer(t*length-.0025,d)+np.outer(r*np.sin(phase),x)+np.outer(r*np.cos(phase),z)
        strand(path,4.2-3.8*t**4,int(rng.choice(4,p=[.31,.46,.19,.04])))

def braids(head,strand,dark,rng,hood=False):
    # Two interwoven plaits behind the ears, three separately tapered bundles each.
    t=np.linspace(0,1,92)
    for sign in [-1,1]:
        core=np.c_[sign*(.054+.047*np.sin(1.78*t)),.108+.078*np.sin(t*2.15),.003-.295*t]
        if hood:
            spread=np.clip((t-.095)/.44,0,1)
            spread=spread*spread*(3-2*spread)
            core[:,0]+=sign*.041*spread
            core[:,1]+=.059*spread
        for j in range(3):
            phase=j*math.tau/3+math.tau*4.35*t
            path=core+np.c_[.0125*np.sin(phase),.006*np.sin(2*phase),.002*np.cos(phase)]*(1-.51*t[:,None])
            verts=[]
            for a in np.linspace(0,math.tau,12,endpoint=False):
                verts.extend((path+np.outer(.0088*(1-.47*t),[math.cos(a),math.sin(a),0])).tolist())
            m=bpy.data.meshes.new('Plait core')
            fs=[(i*92+j,i*92+j+1,((i+1)%12)*92+j+1,((i+1)%12)*92+j) for i in range(12) for j in range(91)]
            m.from_pydata(verts,[],fs);m.update();m.materials.append(dark)
            ob=bpy.data.objects.new('Plait',m);ob.parent=head;bpy.context.collection.objects.link(ob)
            for f in m.polygons:f.use_smooth=True
            for k in range(93):
                a=rng.random()*math.tau+t*2
                r=rng.uniform(.0086,.0099)*(1-.47*t)
                q=path+np.c_[r*np.cos(a),r*np.sin(a),np.zeros_like(t)]
                q[:,2]+=rng.uniform(-.017,.002)*t**10
                strand(q,1.68*(1-t**16),int(rng.integers(0,3)))
        bpy.ops.mesh.primitive_torus_add(major_radius=.0105,minor_radius=.0028,location=core[-4])
        band=bpy.context.object;band.name='Braid tie';band.parent=head;band.data.materials.append(dark)

