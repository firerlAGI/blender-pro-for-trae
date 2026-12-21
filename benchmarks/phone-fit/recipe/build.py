"""Independent exterior study. Millimetres during modelling, metres on disk."""
import bpy, bmesh, math, sys, json
from math import pi,sin,cos,sqrt
from mathutils import Vector
from pathlib import Path
here=Path(__file__).resolve().parent
sc=bpy.context.scene
if len(sc.objects) or len(bpy.data.objects):
    raise RuntimeError("Use an isolated empty Blender file. No objects changed.")
if bpy.app.version[:2] < (4,5):
    raise RuntimeError("Requires Blender 4.5 or later.")
if not (here/'face.png').is_file():
    raise RuntimeError("Supply your own screen texture as face.png in the recipe directory")
finish=globals().get("finish","glacier")
palette={
    "glacier":((.365,.564,.733),(.471,.659,.802)),
    "silver":((.68,.706,.74),(.794,.81,.84)),
    "burgundy":((.19,.038,.055),(.267,.079,.091)),
    "black":((.043,.051,.065),(.078,.086,.105)),
}
frame_tint,glass_tint=palette[finish]
sc.unit_settings.scale_length=1
sc.unit_settings.system='METRIC'
sc.unit_settings.length_unit='MILLIMETERS'
H=163.43
W=77.98
def group(name):
    global col
    col=bpy.data.collections.new(name)
    sc.collection.children.link(col)
def mat(name,color,metal=0,rough=.3,coat=0,emit=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    c=(*color,1)
    m.diffuse_color=c
    bs=m.node_tree.nodes['Principled BSDF'].inputs
    for key,v in [('Base Color',c),('Roughness',rough),('Metallic',metal),('Coat Weight',coat),('Coat Roughness',.13),('Emission Color',c),('Emission Strength',emit)]:
        bs[key].default_value=v
    return m
alu=mat(finish+' • satin aluminium',frame_tint,.78,.33,.16)
rear=mat('Frosted ceramic • '+finish,glass_tint,.15,.39,.19)
polish=mat('Bright cut',(.633,.78,.926),.91,.18,.32)
mark=mat('Polished insignia',tuple(.63*c for c in frame_tint),.86,.19,.35)
seam=mat('Gasket',(.011,.018,.029),.18,.48)
ins=mat('Antenna • resin',tuple(.56*c for c in frame_tint),.06,.52)
dark=mat('Graphite',(.025,.036,.05),.75,.26)
black=mat('Baffle',(.002,.0027,.004),.03,.7)
trim=mat('Black ceramic',(.003,.004,.007),.18,.14,.22)
ink=mat('Inactive OLED',(.001,.0014,.0024),0,.32)
# XY of a drawing = horizontal and vertical from centre. Local N is the depth axis.
def back(x,t):return (W/2-x,0,H/2-t),(1,0,0),(0,0,1),(0,1,0)
def front(x,t):return (x-W/2,0,H/2-t),(1,0,0),(0,0,1),(0,1,0)
def side(s,t):return (s*W/2,4.375,H/2-t),(0,1,0),(0,0,1),(s,0,0)
def bottom(x):return (x-W/2,4.375,-H/2),(1,0,0),(0,1,0),(0,0,-1)
def top(x):return (x-W/2,4.375,H/2),(1,0,0),(0,1,0),(0,0,1)
def rr(w,h,r,n=15):
    r=min(w/2,h/2,r)
    p=[]
    for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for j in range(n+1):
            a=(i+j/n)*pi/2
            q=(sx*(w/2-r)+r*cos(a),sy*(h/2-r)+r*sin(a))
            if not p or math.dist(q,p[-1])>1e-6:p.append(q)
    if math.dist(p[0],p[-1])<1e-6:p.pop()
    return p
# Symmetric continuous corners, using the dimensioned 19.43/13.90/8.46/3.80 stations.
def curve(w,h,span,offset=0):
    anchors=[(0,19.43),(.04,13.90),(.92,8.46),(3.8,3.8),(8.46,.92),(13.90,.04),(19.43,0)]
    pts=[]
    a=[(0,24.96)]+anchors+[(24.96,0)]
    for i in range(1,7):
        for j in range(9+(i==6)):
            t=j/9
            v=[];d=[]
            for k in range(2):
                b,c,e,f=[p[k] for p in a[i-1:i+3]]
                m=(e-b)*.5;l=(f-c)*.5
                if i==1 and k==0:m=0
                if i==6 and k==1:l=0
                if i==1 and k==0:l=.09
                if i==2 and k==0:m=.09
                if i==5 and k==1:l=-.09
                if i==6 and k==1:m=-.09
                u=3*(e-c)-2*m-l;z=2*(c-e)+m+l
                v.append((c+t*(m+t*(u+t*z)))*span/19.43)
                d.append(m+t*(2*u+t*3*z))
            n=math.hypot(*d)
            pts.append((w/2-v[0]+offset*d[1]/n,h/2-v[1]-offset*d[0]/n))
    return pts+[(-x,y) for x,y in pts[::-1]]+[(-x,-y) for x,y in pts]+[(x,-y) for x,y in pts[::-1]]
def circ(r,n=112):return [(r*cos(2*pi*i/n),r*sin(2*pi*i/n)) for i in range(n)]
def mesh(name,vs,faces,m):
    me=bpy.data.meshes.new(name)
    me.from_pydata(vs,[],faces)
    me.update()
    ob=bpy.data.objects.new(name,me);col.objects.link(ob)
    me.materials.append(m)
    return ob
def shade(ob):
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    for f in bm.faces:f.smooth=True
    for e in bm.edges:e.smooth=e.is_manifold and e.calc_face_angle(0)<.54
    bm.to_mesh(ob.data);bm.free()
    ob.data.update()
def loft(name,frame,layers,m,loop=False):
    o,u,v,n=map(Vector,frame)
    vs=[];fs=[]
    count=len(layers[0][1])
    for i,(d,p) in enumerate(layers):
        assert len(p)==count,(name,count,len(p))
        vs.extend(o+u*x+v*y+n*d for x,y in p)
    for i in range(len(layers)-int(not loop)):
        a=i*count;b=(a+count)%len(vs)
        for j in range(count):
            k=(j+1)%count
            fs.append((a+j,a+k,b+k,b+j))
    if not loop:fs.extend([tuple(reversed(range(count))),tuple(range(len(vs)-count,len(vs)))])
    ob=mesh(name,vs,fs,m)
    shade(ob)
    return ob
def disk(name,fr,r,d0,d1,m,b=.0,n=112):
    seq=[(r,d0),(r,d1)] if not b else [(r,d0),(r,d1-b),(r-.293*b,d1-.293*b),(r-b,d1)]
    return loft(name,fr,[(d,circ(t,n)) for t,d in seq],m)
def ring(name,fr,p,m,n=112):
    return loft(name,fr,[(d,circ(r,n)) for r,d in p],m,True)
def pill(name,fr,w,h,r,d0,d1,m,b=0):
    p=[(0,d0),(0,d1)] if not b else [(0,d0),(0,d1-b)]+[(b*(1-cos(i*pi/10)),d1-b+b*sin(i*pi/10)) for i in range(1,6)]
    return loft(name,fr,[(d,rr(w-2*t,h-2*t,r-t)) for t,d in p],m)
def boolean(ob,cut,op='DIFFERENCE'):
    mod=ob.modifiers.new('Mill','BOOLEAN')
    mod.operation=op;mod.solver='EXACT';mod.object=cut
    bpy.context.view_layer.objects.active=ob
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cut,do_unlink=True)
    assert len(ob.data.vertices)>10,ob.name
group('01   /   Unibody')
mid=front(W/2,H/2)
profile=[(.085,1.20),(.135,.91),(.22,.685),(.36,.5),(.55,.34),(.84,.205),(1.16,.12),(1.39,.095),(1.92,.043),(2.875,.01),(4.375,0),(5.815,.01),(6.64,.06),(7.235,.17),(7.72,.35),(8.12,.61),(8.385,.97),(8.55,1.39),(8.642,1.85),(8.70,2.35),(8.738,3.1),(8.75,3.79)]
shell=loft('Chassis',mid,[(d,curve(W,H,19.43,r)) for d,r in profile],alu)
# Section through perimeter of camera plateau. Y = 23.99 mm from crown.
pad=back(W/2,23.99)
ramp=[(8.03,.75),(8.755,1.355),(8.78,1.905),(8.84,2.415),(8.965,2.958),(9.17,3.468),(9.471,3.935),(9.67,4.16),(9.90,4.379),(10.175,4.586),(10.45,4.75),(10.74,4.88),(10.98,4.965),(11.23,5.028),(11.48,5.071),(11.53,5.13)]
platform=loft('Sculpted plateau',pad,[(d,curve(W,47.98,19.31,t)) for d,t in ramp],alu)
boolean(shell,platform,'UNION')
glassframe=back(38.99,104.2)
def panel(name,t,d0,d1,m):
    return loft(name,glassframe,[(d,curve(W,118.88,19.43,j)) for d,j in ((d0,t),(d1-min(.045,(d1-d0)*.7),t),(d1-.012,t+.012),(d1,t+.045))],m)
boolean(shell,panel('Pocket',3.796,8.53,9.01,black))
panel('Rear seal',3.801,8.531,8.704,seam)
panel('Back glass',3.895,8.705,8.75,rear)
cams=[back(14.37,14.37),back(14.37,33.61),back(32.49,23.99)]
flash=back(64.16,13.82)
lidar=back(64.16,34.16)
mic=back(64.16,23.99)
keys=[(-1,34.28,6.90,2.66,'Action'),(-1,48.43,11.2,2.66,'Volume +'),(-1,62.63,11.2,2.66,'Volume -'),(1,55.53,17.70,2.66,'Side'),(1,111.82,17.10,3.03,'Camera control')]
group('02   /   Display')
loft('Cover glass',mid,[(d,curve(W,H,19.43,j)) for d,j in ((.084,1.20),(.065,1.26),(.025,1.50),(.009,1.78),(.002,2.12),(.0012,2.56))],trim)
display=loft('OLED',mid,[(d,curve(W,H,19.43,2.56)) for d in (.001,0.0)],ink)
pill('Dynamic Island',front(38.99,7.91),15.68,6.07,3.035,-.001,.0005,black)
exec((here/'detail.py').read_text(encoding='utf-8'))
shade(shell)
# Give each part a local pivot, convert the world into metres.
for ob in list(sc.objects):
    c=sum((Vector(v) for v in ob.bound_box),Vector())/8
    for v in ob.data.vertices:v.co=(v.co-c)*.001
    ob.location=(c-Vector((0,4.375,0)))*.001
    ob.data.update()
exec((here/'studio.py').read_text(encoding='utf-8'))
exec((here/'audit.py').read_text(encoding='utf-8'))

sc['phone_fit_model']='iPhone 18 Pro Max'
sc['phone_fit_finish']=finish
sc['phone_fit_drawing']='https://developer-mdn.apple.com/download/files/accessories/dimensional-drawings/iphone-18-pro-max.pdf#page=2'
for area in getattr(bpy.context.screen,'areas',[]):
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.clip_start=.00015
        space.region_3d.view_distance=.273
        space.region_3d.view_location=(0,0,0)
        space.region_3d.view_rotation=sc.camera.rotation_euler.to_quaternion()
        space.shading.color_type='MATERIAL'
        space.overlay.show_overlays=False
for ob in col.objects: ob.hide_set(True)
bpy.context.view_layer.objects.active=shell
bpy.context.view_layer.update()
