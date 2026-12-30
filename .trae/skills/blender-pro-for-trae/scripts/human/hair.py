# SPDX-License-Identifier: GPL-3.0-or-later
# Modified 2026-12-31 for Blender Pro 0.16 RC1, see NOTICE.md.
"""Scalp-conforming gathered style for HM08. Rendered as editable Blender curves."""
import bpy, numpy as np, math
from mathutils.bvhtree import BVHTree
from finish import material
def gathered(head,style,color,hood=False):
    bpy.context.view_layer.update()
    surf=BVHTree.FromObject(head,bpy.context.evaluated_depsgraph_get())
    origin=np.array([0,.057,.013])
    rng=np.random.default_rng(247)
    count=144
    steps=27
    start=np.linspace(-np.pi,np.pi,count,endpoint=False)
    guide=np.empty((count,steps,3))
    for i,theta in enumerate(start):
        angle=np.interp(abs(theta),[0,.24,.56,.72,.93,1.12,1.31,1.49,1.62,1.70,1.82,1.99,2.17,2.33,2.5,2.81,3.142],
                        [.89,.87,.92,1,.998,1.15,1.17,1.165,1.16,1.21,1.40,1.75,1.91,2.04,2.18,2.32,2.39])
        angle+=.012*math.cos(13*theta)+.009*math.sin(19*theta)
        for j,u in enumerate(np.linspace(0,1,steps)):
            phi=angle+(np.pi-(.2 if style in ('bun','pony') else .004)-angle)*u
            th=theta+.12*math.sin(3.14*u)+.045*math.sin(4*theta+u*4)*math.sin(np.pi*u)
            d=np.array([math.sin(th)*math.sin(phi),-math.cos(phi),math.cos(th)*math.sin(phi)])
            hit=surf.ray_cast(origin,d,.165)[0]
            if hit is None:
                hit=surf.ray_cast(origin,d,1.5)[0]
                if hit is None:raise ValueError('Scalp ray missed')
            if d[2]<-.35:
                limit=.094/(-d[2])
                hit=origin+d*min(limit,np.linalg.norm(np.asarray(hit)-origin))
            radius=np.linalg.norm(np.array(hit)-origin)
            # Keep the combed section on the skull rather than tracing the pinna.
            if abs(d[0])>.3 and d[2]<.14:
                limit=(.071+.003*math.cos(5*d[1]))/abs(d[0])
                radius=min(radius,limit)
            rise=(.007+.0045*math.cos(theta)+.0012*math.cos(theta*18+u*2))*math.sin(u*np.pi)**.55
            if style=='crop':
                peak=np.exp(-((theta+.18)/.78)**2-((u-.22)/.27)**2)
                rise=.37*rise+peak*(.021+.002*math.cos(28*theta))*math.sin(min(1,u*11)*1.57)
            if style=='buzz':rise*=.18
            if style=='coils':
                rise+=.021*max(0,d[2])**.7*(.83+.11*math.cos(theta*15)+.06*math.sin(36*u))*min(1.,12*u)**.7
            if style=='crest':
                rise=.28*rise+.039*math.exp(-((theta-.19)/.69)**2-((u-.18)/.25)**2)*min(1,u*16)
            guide[i,j]=origin+d*(radius+rise+.00045+(.0032*u**3 if style not in ('bun','pony') else 0))
    # Use a smooth inner surface beneath the individual locks.
    inset=-.00054 if style=='buzz' else .0020
    ring=guide-inset*(guide-origin)/np.linalg.norm(guide-origin,axis=2,keepdims=True)
    verts=ring.reshape(-1,3)
    f=[]
    for i in range(count):
        for j in range(steps-1):
            a=i*steps+j;b=(i+1)%count*steps+j
            f.append((a,a+1,b+1,b))
    # Close the small opening at the crown for styles without a knot.
    if style not in ('bun','pony'): f.append(tuple(i*steps+steps-1 for i in range(count)))
    cap=bpy.data.meshes.new('Scalp lining')
    cap.from_pydata(verts.tolist(),[],f);cap.update()
    lining=bpy.data.objects.new('Scalp',cap);lining.parent=head
    bpy.context.collection.objects.link(lining)
    dark,p=material('Walnut',tuple(.53*x for x in color),.49)
    cap.materials.append(dark)
    for poly in cap.polygons:poly.use_smooth=True
    curve=bpy.data.curves.new('Gathered strands','CURVE')
    curve.dimensions='3D'
    curve.bevel_depth=.000245
    curve.bevel_resolution=0
    for k in (.65,1,1.48,2.2):
        m,p=material('Espresso '+str(k),tuple(k*x for x in color),.39)
        p.inputs['Specular IOR Level'].default_value=.15
        curve.materials.append(m)
    bun=bpy.data.objects.new('Chignon',curve)
    bun.parent=head
    bpy.context.collection.objects.link(bun)
    def strand(q,r,color):
        sp=curve.splines.new('POLY')
        sp.points.add(len(q)-1)
        sp.points.foreach_set('co',np.ascontiguousarray(np.c_[q,np.ones(len(q))],dtype='f').ravel())
        sp.points.foreach_set('radius',np.ascontiguousarray(r,dtype='f'))
        sp.material_index=color
    t=np.linspace(0,1,steps)
    if style=='coils':
        from detail16 import curls
        bun.name='Crop'
        p=dark.node_tree.nodes.get('Principled BSDF')
        p.inputs['Specular IOR Level'].default_value=.035
        p.inputs['Roughness'].default_value=.81
        for mat in curve.materials:
            p=mat.node_tree.nodes.get('Principled BSDF')
            p.inputs['Roughness'].default_value=.64
            p.inputs['Specular IOR Level'].default_value=.11
        curls(guide,origin,strand,rng)
        return [lining,bun]
    if style=='buzz':
        bun.name='Crop'
        # Short, tapered bristles with a fade along the temple and nape.
        for _ in range(10200):
            i=int(rng.integers(count))
            u=rng.random();v=rng.random()**1.56*(steps-1);j=int(v)
            lock=(1-u)*guide[i]+u*guide[(i+1)%count]
            a=lock[j]+(v-j)*(lock[j+1]-lock[j])
            d=(a-origin)/np.linalg.norm(a-origin)
            length=(.0015+.004*max(0,d[2]))*rng.uniform(.63,1.2)
            tip=a+length*d+rng.normal(0,.00068,3)
            strand(np.array([a-d*.0025,a,tip]),[1.8,1.65,.22],int(rng.integers(3)))
        return [lining,bun]
    for index in range(1250):
        v=rng.random()*count;i=int(v)
        q=guide[i]*(1-v+i)+guide[(i+1)%count]*(v-i)
        lift=rng.normal(0,.00064)+.00042*np.sin(10*t+v)
        fine=index%17==0
        if fine:lift+=rng.uniform(.001,.004)*np.sin(np.pi*t)
        lift[0]=rng.uniform(-.0015,.0006)
        q=q+lift[:,None]*(q-origin)/np.linalg.norm(q-origin,axis=1,keepdims=True)
        r=np.ones(steps)*rng.uniform(.74,1.21)*(.38 if fine else 1)
        r[0]=.18
        strand(q,r,int(rng.choice(4,p=[.27,.46,.21,.06])))
    if style=='crop':
        bun.name='Crop'
        for j in range(640):
            a=rng.uniform(-.84,.77)
            t=np.linspace(0,1,18)
            u=(a+np.pi)*count/(2*np.pi)
            rows=np.minimum(steps-2,(t*10).astype(int))
            q=guide[int(u),rows].copy()
            delta=guide[int(u),rows+1]-q
            q+=delta*(t*10-rows)[:,None]
            q[:,0]+=.027*np.sin(t*1.9)*(1-abs(a))+.0012*rng.normal()
            q[:,1]-=.009*np.sin(t*5)*(1-abs(a))
            q[:,2]+=(rng.uniform(.004,.013)*np.sin(t*3.14)-.002)*(1-abs(a))
            strand(q,np.linspace(1.8,.05,len(t)),int(rng.integers(0,4)))
        return [lining,bun]
    if style=='braids':
        from detail16 import braids
        braids(head,strand,dark,rng,hood)
        return [lining,bun]
    if style=='crest':
        bun.name='Crop'
        return [lining,bun]
    if style=='pony':
        from wardrobe15 import tail
        tail(head,bun,dark,strand,rng)
        return [lining,bun]
    if style in ('bob','wave'):
        bun.name='Bob'
        fall=[]
        # Soft lob with a side part. A continuous lining stays visible in light mode.
        ts=np.linspace(0,1,31)
        for a in np.linspace(-2.36,2.36,160):
            side=math.sin(a)
            front=max(0,-math.cos(a))
            q=[]
            for t in ts:
                phi=min(1.57,t*3.32)
                r=math.sin(phi)
                sweep=math.sin(t*math.pi)
                x=.087*side*r-.015*(1-r)+.006*side*sweep
                y=.057+.110*math.cos(a)*r+.015*front*r-.011*front*sweep+.007*r*max(0,math.cos(a))
                z=(.118-.008*front)*math.cos(phi)-max(0,t-.473)*(.247-.009*math.cos(a*5)+.015*math.sin(a*3))
                w=max(0,t-.72)/.28
                if style=='wave':
                    falloff=min(1.,t*2.3)
                    sway=.007*math.sin(19*t+2*a)+.004*math.sin(9*a+21*t)
                    x+=side*(.011+sway)*falloff
                    y+=math.cos(a)*(.011+sway)*falloff
                    z+=.010*(1-falloff)+.019*w+.010*math.cos(6*a)*w
                q.append([x*(1-.056*w*w),y-.012*w*w*abs(side),z])
            fall.append(q)
        fall=np.asarray(fall)
        mesh=bpy.data.meshes.new('Lob underlayer')
        mesh.from_pydata(fall.reshape(-1,3).tolist(),[],[(i,i+1,i+32,i+31) for i in range(159*31) if i%31!=30]);mesh.update()
        lob=bpy.data.objects.new('Silk',mesh);lob.parent=head;bpy.context.collection.objects.link(lob)
        mesh.materials.append(dark)
        for p in mesh.polygons:p.use_smooth=True
        for j in range(1230):
            u=rng.uniform(0,158.99);i=int(u);a=-2.36+4.72*u/159
            q=fall[i]*(1-u+i)+fall[i+1]*(u-i)
            lift=.0018+.0009*np.cos(31*a+3*ts)+rng.uniform(-.001,.001)
            q[:,0]+=np.sin(a)*lift+.0024*np.sin(7*ts+3*a)*ts
            q[:,1]+=np.cos(a)*lift+.001*np.sin(8*ts+5*a)
            q[:,2]+=np.cos(np.minimum(1.57,ts*3.32))*lift+rng.normal(0,.004)*ts**4
            strand(q,np.minimum(1.6,(1.01-ts)*14),int(rng.choice(4,p=[.28,.44,.24,.04])))
        return [lining,bun,lob]
    # Looped knot at the occiput.
    t=np.linspace(0,2*np.pi,43)
    for j in range(380):
        theta=rng.uniform(0,2*np.pi)
        h=theta+t*.64
        rad=.024+np.cos(t)*rng.normal(.019,.0022)
        path=np.c_[rad*np.sin(h),.149+.028*np.sin(t),.009+rad*np.cos(h)]
        strand(path,np.full(len(t),1.33),int(rng.integers(0,3)))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,radius=1,location=(0,.148,.009))
    core=bpy.context.object;core.scale=(.038,.024,.038);core.name='Knot';core.parent=head
    core.data.materials.append(dark)
    for p in core.data.polygons:p.use_smooth=True
    return [lining,bun,core]
