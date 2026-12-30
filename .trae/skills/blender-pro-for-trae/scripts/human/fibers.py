import bpy, math,numpy as np
from mathutils.bvhtree import BVHTree
from anatomy import EYES
from finish import material
def groom(head,position,raise_brow):
    bpy.context.view_layer.update()
    bvh=BVHTree.FromObject(head,bpy.context.evaluated_depsgraph_get())
    mat=material('Umber | strands',(.039,.017,.010),.53)[0]
    rng=np.random.default_rng(562)
    drawings=[]
    for name in ('Eyebrows','Eyelashes'):
        curve=bpy.data.curves.new(name,'CURVE')
        curve.dimensions='3D'
        curve.resolution_u=2
        curve.bevel_depth=.00007
        curve.bevel_resolution=1
        curve.materials.append(mat)
        ob=bpy.data.objects.new(name,curve);bpy.context.collection.objects.link(ob)
        ob.parent=head
        drawings.append(ob)
    def strand(curve,poly,thick):
        s=curve.data.splines.new('POLY')
        s.points.add(len(poly)-1)
        for p,pt,t in zip(s.points,poly,np.linspace(0,1,len(poly))):
            p.co=(*pt,1)
            p.radius=thick*(1-.96*t**2)
    for sign,eye in zip((1,-1),EYES):
        for _ in range(480):
            u=rng.uniform(0,1)
            a=.010+.040*u+rng.normal(0,.00125)
            z=.012+.0042*math.sin(u*math.pi*.9)-.004*u**4+.004*raise_brow
            z+=rng.normal(0,.00185)*(.6+.48*math.sin(u*math.pi)-.25*u)
            dx=rng.uniform(.0024,.0064)*(.38+.79*u)
            dz=rng.uniform(.0017,.0052)*(1-u*1.6)-.0014*u**3
            poly=[]
            for t in np.linspace(0,1,6):
                px=(a+dx*t)*sign
                pz=z+t*dz+.0006*math.sin(math.pi*t)
                pt=bvh.ray_cast((px,-.09,pz),(0,1,0),.14)[0]
                if pt is None:break
                poly.append((px,pt.y+.00013-.00056*math.sin(t*2.25)-.00009*t,pz))
            if len(poly)==6:strand(drawings[0],poly,rng.uniform(.69,1.24))
        for upper in (True,False):
            chain=[24,25,26,27,0,1,2,3,4,5,6] if upper else list(range(19,9,-1))
            arc=position[eye[3][chain]]
            for u in rng.random(105 if upper else 45):
                t=u*(len(arc)-1)
                j=int(t)
                root=arc[j]+(t-j)*(arc[j+1]-arc[j])
                ln=rng.uniform(.0036,.0067)*(.56+.65*u) if upper else rng.uniform(.0015,.0032)
                sgn=1 if upper else -1
                dx=sign*((u-.27)*.98+rng.normal(0,.085))
                path=[root+np.array([dx*k,-.86*k+.40*k*k+.047,sgn*(.03*k+.59*k*k-.026)])*ln for k in np.linspace(0,1,7)]
                strand(drawings[1],path,rng.uniform(.75,1.18) if upper else .65)
    return drawings
