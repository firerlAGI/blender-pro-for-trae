# Module executed in the builder namespace, all distances in mm.
oled=mat('Lock screen',(.01,.02,.04),0,.16,.14)
tree=oled.node_tree
tex=tree.nodes.new('ShaderNodeTexImage')
tex.image=bpy.data.images.load(str(here/'face.png'),check_existing=False)
tex.image.pack()
bs=tree.nodes['Principled BSDF']
tree.links.new(tex.outputs[0],bs.inputs['Emission Color'])
bs.inputs['Emission Strength'].default_value=1.02
bs.inputs['Specular IOR Level'].default_value=.16
uv=display.data.uv_layers.new()
for l in display.data.loops:
    co=display.data.vertices[l.vertex_index].co
    uv.data[l.index].uv=(co.x/72.86+.5,co.z/158.31+.5)
display.data.materials[0]=oled
pill('Receiver',front(38.99,1.37),26.58,.46,.23,-.003,.072,seam)
pill('Receiver mesh',front(38.99,1.37),26.28,.295,.147,-.005,-.0032,black)
disk('Front lens',front(43.76,7.91),1.71,-.002,-.0011,trim)
iris=mat('Violet AR',(.016,.024,.066),.64,.14,.28)
disk('TrueDepth',front(43.76,7.91),1.21,-.003,-.0021,iris)
group('03   /   Optics')
blue=mat('Cobalt glass',(.007,.021,.05),.59,.14,.36)
pupil=mat('Aperture',(.0006,.001,.002),.35,.25)
sapphire=mat('Sapphire',(.035,.063,.105),0,.10)
# AR-coated outer panes. Preserve the multilayer barrel below each pane.
nt=sapphire.node_tree
tr=nt.nodes.new('ShaderNodeBsdfTransparent')
mix=nt.nodes.new('ShaderNodeMixShader')
mix.inputs[0].default_value=.035
nt.links.new(tr.outputs[0],mix.inputs[1])
nt.links.new(nt.nodes['Principled BSDF'].outputs[0],mix.inputs[2])
nt.links.new(mix.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
led=mat('Diffuser',(.95,.928,.79),.06,.27,.22,.22)
gold=mat('Contacts',(.86,.46,.09),.84,.25)
for i,fr in enumerate(cams,1):
    def tag(s):return 'C%d %s'%(i,s)
    ring(tag('Barrel'),fr,[(8.19,11.526),(8.29,11.73),(8.29,12.79),(8.278,13.01),(8.24,13.14),(8.16,13.26),(8.045,13.35),(7.913,13.416),(7.25,13.416),(7.25,11.526)],alu,160)
    ring(tag('Diamond bevel'),fr,[(7.91,13.417),(7.78,13.45),(7.26,13.45),(7.261,13.418)],polish,160)
    ring(tag('Gasket'),fr,[(7.24,11.527),(7.24,13.45),(7.18,13.49),(7.124,13.49),(7.124,11.527)],seam)
    disk(tag('Bed'),fr,7.119,11.528,11.65,black)
    r=[3.87,4.27,3.42][i-1]
    ring(tag('Mask'),fr,[(7.119,11.651),(7.119,13.41),(6.62,13.41),(6.48,13.37),(r+.25,13.37),(r,13.26),(r,11.651)],trim)
    ring(tag('Edge'),fr,[(6.69,13.413),(6.655,13.417),(6.56,13.412),(6.67,13.41)],dark)
    for k in range(5):
        z=13.22-.145*k
        a=r-.15*k
        ring(tag('Fluting %d'%k),fr,[(a-.001,z),(a-.15,z-.095),(a-.15,z-.143),(a-.001,z-.143)],dark if k%2 else seam)
    q=r-.765
    disk(tag('Core'),fr,q,11.651,12.18,pupil)
    ring(tag('Inner coating'),fr,[(q,12.185),(q,12.31),(q*.85,12.483),(q*.6,12.634),(q*.545,12.69),(q*.545,12.185)],blue)
    disk(tag('Stop'),fr,q*.54,12.19,12.235,ink)
    ring(tag('Optical rim'),fr,[(q*.54,12.236),(q*.53,12.407),(q*.47,12.437),(q*.46,12.236)],iris)
    disk(tag('Aperture'),fr,q*.45,12.236,12.37,pupil,.085)
    disk(tag('Sapphire'),fr,7.113,13.495,13.64,sapphire,.107,160)
for f,name in [(flash,'Flash'),(lidar,'LiDAR')]:
    ring(name+' rim',f,[(3.575,11.528),(3.535,11.578),(3.46,11.578),(3.46,11.528)],polish)
disk('Flash',flash,3.45,11.529,11.578,led,.04)
for i in range(1,11):
    r=i*.295
    ring('Fresnel %02d'%i,flash,[(r,11.579),(r+.03,11.591),(r+.045,11.579)],rear,80)
disk('LiDAR',lidar,3.45,11.528,11.559,seam)
disk('LiDAR window',lidar,3.31,11.56,11.58,dark,.009)
disk('LiDAR aperture',lidar,1.92,11.581,11.587,trim)
disk('Rear mic',mic,.575,11.527,11.538,black)
ring('Mic bevel',mic,[(.63,11.529),(.6,11.55),(.55,11.55),(.55,11.54)],dark)
group('04   /   Side controls')
cutters=[]
for s,t,l,w,name in keys:
    f=side(s,t)
    cutters.append(pill('Tool',f,w+.47,l+.47,w/2+.235,-.72,.36,black))
    pill(name+' well',f,w+.414,l+.414,w/2+.207,-.719,-.163,seam)
    if name=='Camera control':
        pill('Control surround',f,w+.24,l+.24,w/2+.12,-.162,-.057,polish,.075)
        pill(name,f,w,l,w/2,-.056,0,mark,.05)
    else:
        pill(name+' base',f,w+.18,l+.18,w/2+.09,-.162,.013,dark,.055)
        pill(name,f,w,l,w/2,.014,.45,alu,.147)
f=side(-1,125.38)
cutters.append(pill('Tool',f,2.70,19.74,1.35,-.43,.3,black))
pill('SIM well',f,2.688,19.71,1.344,-.429,-.143,seam)
tray=pill('SIM tray',f,2.56,19.60,1.28,-.142,0,alu,.04)
eject=side(-1,116.91)
boolean(tray,disk('Tool',eject,.49,-.22,.1,black,n=48))
disk('Eject pin',eject,.484,-.142,-.093,black,n=48)
shade(tray)
group('05   /   USB-C and audio')
for i,x in enumerate((15.40,17.65,19.91,22.16,24.42,26.67,51.30,53.56,55.81,58.07,60.32,62.58),1):
    f=bottom(x)
    cutters.append(loft('Tool',f,[(z,circ(r,48)) for z,r in [(-1.78,.765),(-.065,.765),(.015,.845),(.2,.845)]],black))
    disk('Port floor %02d'%i,f,.762,-1.779,-1.153,black,n=48)
    ring('Port sleeve',f,[(.764,-1.15),(.764,-.115),(.708,-.164),(.708,-1.15)],seam,48)
for x in (32.06,45.91):
    f=bottom(x)
    cutters.append(disk('Tool',f,.80,-.63,.21,black,n=48))
    disk('Screw socket',f,.798,-.629,-.128,seam,n=48)
    screw=disk('Pentalobe',f,.75,-.127,-.015,polish,.063,64)
    p=[((.324+.069*cos(5*a))*cos(a),(.324+.069*cos(5*a))*sin(a)) for a in [i*pi/40 for i in range(80)]]
    boolean(screw,loft('Tool',f,[(-.16,p),(.1,p)],black))
    shade(screw)
f=bottom(38.99)
cutters.append(loft('Tool',f,[(d,rr(9+2*j,3.14+2*j,1.57+j)) for d,j in ((-6.16,.0),(-.123,.0),(.02,.143),(.26,.143))],black))
pill('USB-C floor',f,8.98,3.125,1.5625,-6.157,-5.92,black)
loft('USB-C liner',f,[(d,rr(9-2*j,3.14-2*j,1.57-j)) for d,j in ((-5.91,.006),(-.13,.006),(-.27,.16),(-5.91,.16))],dark,True)
pill('USB-C tongue',f,6.63,.694,.32,-5.919,-1.12,seam,.14)
for k in range(12):
    for s in [-1,1]:
        fr=list(bottom(38.99+(k-5.5)*.5))
        fr[0]=(fr[0][0],4.375+s*.354,-H/2)
        pill('Contact',fr,.211,.024,.012,-4.63,-1.44,gold)
# Cut independent tool volumes in one pass.
bpy.ops.object.select_all(action='DESELECT')
for o in cutters:o.select_set(True)
bpy.context.view_layer.objects.active=cutters[0]
bpy.ops.object.join()
boolean(shell,bpy.context.view_layer.objects.active)
group('06   /   Antenna and inlay')
for s in [-1,1]:
    for t in (16.12,144.12):
        f=side(s,t)
        poly=[(d-4.375,.015-r) for d,r in profile]+[(8.72-4.375,-3.86),(.092-4.375,-3.86)]
        o=(s*W/2,4.375,H/2-t)
        band=(o,(0,1,0),(s,0,0),(0,0,1))
        loft('Resin band',band,[(-.747,poly),(.747,poly)],ins)
pill('Top antenna',top(38.99),19.52,3.23,1.615,-.18,.009,ins,.09)
# Draw the fruit and leaf as separate closed vector silhouettes, bite on viewer's right.
paths=[[(16.14,6.74),(14.05,7.98,13.16,9.45,13.19,11.13),(13.19,13.21,14.55,14.92,16.32,15.55),(15.88,16.88,14.84,18.46,13.97,19.42),(12.55,20.94,11.29,19.14,8.94,19.14),(6.65,19.14,5.36,20.97,3.91,19.34),(1.52,16.8,0,13.29,0,10.02),(0,6.85,2.3,4.87,4.8,4.87),(6.31,4.87,7.84,5.91,8.62,5.91),(9.72,5.91,11.05,4.75,12.55,4.75),(14.03,4.75,15.36,5.47,16.14,6.74)],[(12.5,0),(12.48,2.64,10.47,4.7,8.06,4.68),(8.17,2.28,9.93,.41,12.5,0)]]
shapes=[]
for path in paths:
    a=Vector(path[0]);pv=[]
    for seg in path[1:]:
        b,c,d=[Vector(seg[j:j+2]) for j in range(0,6,2)]
        for i in range(20):
            t=i/20
            pv.append(a*(1-t)**3+b*3*(1-t)**2*t+c*3*t*t*(1-t)+d*t**3)
        a=d
    shapes.append(pv)
box=[v for p in shapes for v in p]
for i,p in enumerate(shapes):
    coords=[(8.16-x,10.02-20.04*y/max(q.y for q in box)) for x,y in p]
    loft(['Insignia','Leaf'][i],back(39.10,97.51),[(8.75,coords),(8.755,coords)],mark)
