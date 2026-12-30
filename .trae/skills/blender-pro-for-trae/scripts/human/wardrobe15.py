# SPDX-License-Identifier: GPL-3.0-or-later
import math,bpy,numpy as np
from mathutils.bvhtree import BVHTree
from finish import material

def spectacles(body,line):
    # Fit at brow depth, with temples extending to the ear.
    bpy.context.view_layer.update()
    surface=BVHTree.FromObject(body,bpy.context.evaluated_depsgraph_get())
    def front(x,z):
        q=surface.ray_cast((x,-.15,z),(0,1,0),.22)[0]
        return q.y if q else -.018
    y=min(front(.033,.022),front(.010,.004),-.02)-.006
    metal,p=material('Brushed bronze',(.13,.078,.042),.25)
    p.inputs['Metallic'].default_value=.81
    paths=[]
    for sign in [-1,1]:
        paths.append([(sign*(.033+.024*math.cos(t)),y,.021*math.sin(t)-.002) for t in np.linspace(0,math.tau,73)])
        paths.append([(sign*x,v,z) for x,v,z in [(.056,y,.002),(.062,y,.002),(.067,y+.012,.003),(.074,.052,.007),(.073,.075,.002),(.072,.086,-.012)]])
    paths.append([(.010*t,min(y,front(.010*t,.005)-.002),.004+.003*(1-t*t)) for t in np.linspace(-1,1,29)])
    line('Round frames',paths,metal,.00127).parent=body

def panels(top,kind,mats,line):
    # Additional colour fields in garment rest space, independent of body colour.
    mesh=top.data
    mat=mesh.materials[0]
    n=mat.node_tree.nodes
    link=mat.node_tree.links.new
    a=mesh.attributes.new(name='Weave bands',type='FLOAT',domain='POINT')
    for v in mesh.vertices:
        x,y,z=v.co
        h=z+.6550345
        a.data[v.index].value=h-.042*abs(x)
    attr=n.new('ShaderNodeAttribute');attr.attribute_name=a.name
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='CONSTANT'
    ramp.color_ramp.elements[0].color=mats[2].diffuse_color
    bands={'sailor':[(.098,0),(.458,0),(.50,2)]+[(.15+i*.051+d,k) for i in range(6) for d,k in [(0,2),(.019,0)]],
           'collegiate':[(.092,3),(.101,0),(.26,2),(.277,4),(.292,2),(.364,4),(.379,2),(.396,0),(.49,2)],
           'utility':[(.094,0),(.415,2),(.431,0),(.49,2)]}[kind]
    for pos,idx in sorted(bands):ramp.color_ramp.elements.new(pos).color=mats[idx].diffuse_color
    link(attr.outputs['Fac'],ramp.inputs[0])
    link(ramp.outputs[0],n.get('Principled BSDF').inputs['Base Color'])
    if kind!='utility':return
    bpy.context.view_layer.update()
    tree=BVHTree.FromObject(top,bpy.context.evaluated_depsgraph_get())
    def pt(x,h,off):
        hit=tree.ray_cast((x,-.4,h-.6550345),(0,1,0),.8)[0]
        if hit is None:raise ValueError('Patch pocket outside garment')
        return (x,hit.y-off,hit.z)
    for sign in [-1,1]:
        for flap in (False,True):
            v=[];fs=[]
            for j in range(11):
                for i in range(13):
                    t=i/12
                    h=.353+j*.0026-.009*(1-abs(2*t-1)) if flap else .275+.0098*j+.01*abs(t*2-1)**4*(1-j/10)
                    v.append(pt(sign*(.031+t*.079),h,.009 if flap else .005))
                    if i*j:
                        a=len(v)-1
                        f=(a-14,a-13,a,a-1);fs.append(f if sign==1 else f[::-1])
            mesh=bpy.data.meshes.new('Pocket panel')
            mesh.from_pydata(v,[],fs);mesh.update()
            ob=bpy.data.objects.new('Flap' if flap else 'Pocket',mesh)
            bpy.context.collection.objects.link(ob);mesh.materials.append(mats[2 if flap else 0])
            for f in mesh.polygons:f.use_smooth=True
            solid=ob.modifiers.new('Hem','SOLIDIFY');solid.thickness=.002
        line('Topstitch',[[pt(sign*x,h,.0075) for x,h in [(.032,.36),(.032,.286),(.07,.275),(.109,.286),(.109,.36)]]],mats[3],.0011)
    line('Placket',[[pt(0,h,.004) for h in np.linspace(.068,.512,150)]],mats[2],.0065)
    for h in np.linspace(.112,.462,6):
        line('Stud',[[pt(x,h,.011) for x in [-.001,.001]]],mats[3],.0043)

def tail(head,curve,dark,strand,rng):
    # Compact tied ponytail with a continuous low-detail core.
    ts=np.linspace(0,1,42)
    def lock(a,d):
        r=(.009+.019*np.sin(ts*np.pi)**.72)*(1-.83*ts**5)
        return np.c_[.035*ts**2+d*r*np.cos(a+ts*2),.147+.075*(1-np.exp(-8*ts))-.022*ts**3+d*r*np.sin(a+ts*2),.011+.044*np.sin(4.6*ts)*(1-ts)-.206*ts**1.52]
    mesh=bpy.data.meshes.new('Tail core')
    faces=[(i*42+j,((i+1)%28)*42+j,((i+1)%28)*42+j+1,i*42+j+1) for i in range(28) for j in range(41)]
    mesh.from_pydata(np.vstack([lock(a,.88) for a in np.linspace(0,math.tau,28,endpoint=False)]).tolist(),[],faces);mesh.update()
    ob=bpy.data.objects.new('Ponytail',mesh);ob.parent=head;bpy.context.collection.objects.link(ob);mesh.materials.append(dark)
    for f in mesh.polygons:f.use_smooth=True
    for i in range(600):
        q=lock(rng.random()*math.tau,rng.uniform(.85,1.13))
        q[:,2]+=rng.normal(0,.008)*ts**4
        strand(q,1.4*(1-ts**6),int(rng.integers(0,3)))
    bpy.ops.mesh.primitive_torus_add(major_radius=.012,minor_radius=.0038,location=(0,.162,.014),rotation=(1.2,0,0))
    tie=bpy.context.object;tie.name='Hair band';tie.parent=head;tie.data.materials.append(dark)
