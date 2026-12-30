# SPDX-License-Identifier: GPL-3.0-or-later
"""Cut sleeves and trouser legs before binding. All units in metres."""
import bpy,bmesh,numpy as np,math
from mathutils.bvhtree import BVHTree
from mathutils import Vector

def cuff(y,h):
    return .269+min(.095,max(-.062,.82*(h-.335)+.20*(y-.043)))

def pattern(ob,bm,top,kind,pants):
    if top and kind in ('tee','polo'):
        for sign in [-1,1]:
            # Align the cut with the biceps, limiting its extension into the torso.
            for v in bm.verts:v.co.x-=sign*(cuff(v.co.y,v.co.z+.6550345)-.269)
            bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                plane_co=(.269*sign,.043,.335-.6550345),plane_no=(sign,0,0),
                dist=.000001,clear_outer=True)
            for v in bm.verts:v.co.x+=sign*(cuff(v.co.y,v.co.z+.6550345)-.269)
    elif not top and pants=='shorts':
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
            plane_co=(0,0,-.252-.6550345),plane_no=(0,0,-1),dist=.000001,clear_outer=True)
    bm.normal_update()
    if top and kind=='puffer':
        bmesh.ops.subdivide_edges(bm,edges=list(bm.edges),cuts=2,use_grid_fill=True)
        bm.normal_update()
    for v in bm.verts:
        x,y,z=v.co;h=z+.6550345;a=abs(x);d=0
        if top and kind in ('puffer','hoodie','polo','tee'):
            t=min(1,max(0,(.51-h)*17))*min(1,max(0,(.425-a)*16))
            if kind=='puffer':
                # Baffle lines continue along the arms.
                u=(h-.069-.58*max(0,a-.175))/.074
                d=(.012+.019*abs(math.sin(math.pi*u))**.65)*t
                d+=.003*math.cos(x*73+y*38)*t
            elif kind=='hoodie':d=(.018+.005*math.cos(x*64+6*h))*t
            else:d=.007*t
            # Ease goes to zero between sleeve and torso.
            gap=((a-.18)/.093)**2+((h-.343)/.092)**2+((y-.103)/.112)**2
            d*=min(1,max(0,(gap-.79)*.85))
        if not top and pants!='fitted':
            lo=min(1,max(0,(-h+.12)*3))
            d=(.020 if pants=='shorts' else .024)*lo
            if pants=='straight':
                d*=.66+.48*min(1,max(0,(-h-.4)*5))
                d+=.003*math.sin(56*h+15*y)*lo
            d*=min(1,max(0,(a-.048)/.056))
            d*=min(1,max(0,(h+.746)*16))
        if d:v.co+=d*v.normal
    ob['Cut']=kind if top else pants

def color(ob,mats,kind):
    ma=ob.data.materials[0]
    nodes=ma.node_tree.nodes;link=ma.node_tree.links.new
    data=ob.data.attributes.new(name='Trims',type='FLOAT',domain='POINT')
    for v in ob.data.vertices:
        x,y,z=v.co;h=z+.6550345
        sleeve=(cuff(y,h)-abs(x))*.77
        edge=min(sleeve-.019,.50-h) if kind in ('polo','tee') else min(.51-h,.409-abs(x))
        data.data[v.index].value=min(edge,h-.088)
    a=nodes.new('ShaderNodeAttribute');a.attribute_name=data.name
    a.location=(-750,790)
    mapper=nodes.new('ShaderNodeMapRange');mapper.location=(-510,790)
    mapper.inputs[1].default_value=-.012;mapper.inputs[2].default_value=.012
    link(a.outputs['Fac'],mapper.inputs[0])
    ramp=nodes.new('ShaderNodeValToRGB');ramp.location=(-285,790)
    ramp.color_ramp.interpolation='CONSTANT'
    ramp.color_ramp.elements[0].color=mats[2].diffuse_color
    ramp.color_ramp.elements[1].position=.50
    ramp.color_ramp.elements[1].color=mats[0].diffuse_color
    if kind in ('polo','tee'):ramp.color_ramp.elements.new(.36).color=mats[4].diffuse_color
    link(mapper.outputs[0],ramp.inputs[0])
    link(ramp.outputs[0],nodes.get('Principled BSDF').inputs['Base Color'])

def sew(top,mats,kind,line):
    color(top,mats,kind)
    top['Garment']=kind
    bpy.context.view_layer.update()
    tree=BVHTree.FromObject(top,bpy.context.evaluated_depsgraph_get())
    def front(x,h,off=.005):
        hit=tree.ray_cast((x,-.52,h-.6550345),(0,1,0),.95)[0]
        if hit is None:raise ValueError('Detail outside front panel')
        return (x,hit.y-off,hit.z)
    def sheet(name,rows,mat,closed=False):
        n=len(rows[0]);vs=sum(rows,[])
        faces=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(rows)-1) for j in range(n if closed else n-1)]
        me=bpy.data.meshes.new(name);me.from_pydata(vs,[],faces);me.update()
        ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
        me.materials.append(mats[mat])
        for f in me.polygons:f.use_smooth=True
        m=ob.modifiers.new('Finishing','SUBSURF');m.levels=1;m.render_levels=2
        m=ob.modifiers.new('Facing','SOLIDIFY');m.thickness=.003;m.offset=0
        return ob
    if kind in ('puffer','hoodie'):
        # Cloth rolls away from the neck. Dropped hood extends down the back.
        rows=[]
        hood=kind=='hoodie'
        for u in np.linspace(0,1,20):
            ring=[]
            for a in np.linspace(-math.pi,math.pi,80,endpoint=False):
                rear=(1-math.cos(a))/2
                dr=math.sin(u*math.pi)
                r=.068+(.042 if hood else .034)*dr+.008*u
                x=math.sin(a)*r*(1+.24*rear*hood)
                y=.07-math.cos(a)*(r+.012+.075*rear*hood*dr)
                z=.488+.076*u+.014*dr-.026*math.cos(a)
                if hood:z-=.145*dr*rear**3+.041*(1-rear)**6
                ring.append((x,y,z-.6550345))
            rows.append(ring)
        sheet('Draped hood' if hood else 'Insulated collar',rows,0,True)
        line('Collar binding',[rows[-1]+rows[-1][:1]],mats[2],.0034)
    if kind=='puffer':
        for radius,idx,offset in [(.007,2,.004),(.0015,4,.011)]:
            line('Centre zip',[[front(0,h,offset) for h in np.linspace(.065,.517,170)]],mats[idx],radius)
        for sign in (-1,1):
            line('Slash pocket',[[front(sign*(.068+.06*t),.115+.089*t) for t in np.linspace(0,1,41)]],mats[2],.0045)
    if kind=='hoodie':
        rows=[]
        for t in np.linspace(0,1,17):
            width=.125-.053*max(0,t-.25)/.75
            rows.append([front(x,.102+.132*t,.006+.003*math.sin(math.pi*t)) for x in np.linspace(-width,width,31)])
        sheet('Kangaroo pouch',rows,0)
        for side in [0,-1]:
            line('Bound entry',[[v[side] for v in rows[4:]]],mats[2],.0033)
        for sign in [-1,1]:
            path=[front(sign*(.032+.007*math.sin(t*5)),.465-(.146+.012*sign)*t,.01) for t in np.linspace(0,1,55)]
            line('Hood cord',[path],mats[4],.0022)
            line('Aglet',[path[-5:]],mats[2],.0032)
    if kind=='polo':
        for sign in [-1,1]:
            rows=[]
            for t in np.linspace(0,1,12):
                rows.append([front(sign*x,.508-.08*t,.008+.007*t) for x in np.linspace(.009+.049*t,.086-.026*t,15)])
            sheet('Folded collar',rows,2)
        line('Button stand',[[front(0,h) for h in np.linspace(.371,.50,38)]],mats[2],.008)
        for h in [.392,.43,.468]:
            line('Pearl button',[[front(x,h,.013) for x in (-.001,.001)]],mats[4],.0044)

