"""Independent exterior measurements in the fixed drawing frame. Read only."""
import bpy,bmesh,math,json
from pathlib import Path
from mathutils import Vector
def audit():
    sc=bpy.context.scene
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    boxes={};points={};faults={}
    for src in sc.objects:
        if src.type!='MESH' or src.hide_render:continue
        o=src.evaluated_get(graph)
        bm=bmesh.new();bm.from_mesh(o.data)
        defects=[sum(not e.is_manifold for e in bm.edges),sum(e.calc_length()<1e-10 for e in bm.edges),sum(f.calc_area()<1e-18 for f in bm.faces),int(bm.calc_volume(signed=True)<=0)]
        if any(defects):faults[src.name]=defects
        bm.free()
        coords=[tuple((o.matrix_world@v.co)*(1000*sc.unit_settings.scale_length)) for v in o.data.vertices]
        if not coords or not all(math.isfinite(c) for v in coords for c in v):raise ValueError(src.name)
        boxes[src.name]=[(min(axis),max(axis)) for axis in zip(*coords)]
        if src.name=='Chassis':points=coords
    def lo(k,i):return boxes[k][i][0]
    def hi(k,i):return boxes[k][i][1]
    def mid(k,i):return (lo(k,i)+hi(k,i))/2
    def span(k,i):return hi(k,i)-lo(k,i)
    body='Chassis'
    left=lo(body,0);right=hi(body,0);top=hi(body,2)
    def rear_x(k):return right-mid(k,0)
    def down(k):return top-mid(k,2)
    result=[]
    def check(label,a,b,t=.03):
        result.append(dict(name=label,measured=round(a,5),target=b,tolerance=t,ok=abs(a-b)<=t))
    check('机身高',span(body,2),163.43)
    check('机身宽',span(body,0),77.98)
    check('机身厚',hi('Back glass',1)-lo('OLED',1),8.75)
    check('平台高出后盖',hi(body,1)-hi('Back glass',1),2.78)
    for i,(x,y) in enumerate([(14.37,14.37),(14.37,33.61),(32.49,23.99)],1):
        k='C%d Barrel'%i; label='镜头%d '%i
        check(label+'背视横坐标',rear_x(k),x)
        check(label+'纵坐标',down(k),y)
        check(label+'筒径',span(k,0),16.58)
        check(label+'镜片高出平台',hi('C%d Sapphire'%i,1)-hi(body,1),2.11)
    for k,x,y,w in [('Flash',64.16,13.82,6.90),('LiDAR',64.16,34.16,6.90),('Rear mic',64.16,23.99,1.15)]:
        check(k+' 背视横坐标',rear_x(k),x);check(k+' 纵坐标',down(k),y);check(k+' 直径',span(k,0),w)
    for k,t,w,l,s in [('Action',34.28,2.66,6.9,-1),('Volume +',48.43,2.66,11.2,-1),('Volume -',62.63,2.66,11.2,-1),('Side',55.53,2.66,17.70,1),('Camera control',111.82,3.03,17.10,1)]:
        check(k+' 纵坐标',down(k),t);check(k+' 宽',span(k,1),w);check(k+' 长',span(k,2),l)
        check(k+' 外凸',hi(k,0)-right if s==1 else left-lo(k,0),0 if k=='Camera control' else .45)
    check('显示宽',span('OLED',0),72.86)
    check('显示高',span('OLED',2),158.31)
    check('灵动岛宽',span('Dynamic Island',0),15.68)
    check('灵动岛高',span('Dynamic Island',2),6.07)
    check('灵动岛纵坐标',down('Dynamic Island'),7.91)
    check('SIM 中点',down('SIM tray'),125.38)
    check('标志中点',top-(hi('Leaf',2)+lo('Insignia',2))/2,97.51)
    check('标志宽',span('Insignia',0),16.32)
    check('标志高',hi('Leaf',2)-lo('Insignia',2),20.04)
    # Read actual milled sections of the enclosure, rather than counting dark inserts.
    base=lo(body,2)
    for j,x in enumerate([15.4,17.65,19.91,22.16,24.42,26.67,51.30,53.56,55.81,58.07,60.32,62.58],1):
        pts=[a-left for a,b,z in points if abs(z-base-1.78)<.012 and abs(a-left-x)<.98]
        check('底孔%d 横坐标'%j,(max(pts)+min(pts))/2 if pts else -1,x)
        check('底孔%d 孔径'%j,max(pts)-min(pts) if pts else 0,1.53)
    port=[(a-left,b) for a,b,z in points if abs(z-base-6.16)<.01 and abs(a-left-38.99)<4.6]
    for i,(n,expected) in enumerate([('宽',9),('高',3.14)]):
        vals=[v[i] for v in port] or [0]
        check('USB-C '+n,max(vals)-min(vals),expected)
    return dict(subject='iPhone 18 Pro Max',units='mm',meshes=len(boxes),faults=faults,checks=result)
report=audit()
failed=[r for r in report['checks'] if not r['ok']]
print('PHONE_FIT',len(report['checks'])-len(failed),'/',len(report['checks']),'meshes',report['meshes'],'failed',failed,'mesh faults',report['faults'])
if failed or report['faults']:raise ValueError('Inspect the measured failures before saving')
