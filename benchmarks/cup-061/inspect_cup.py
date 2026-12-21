"""Read archived triangle exports without welding coincident vertices or repairing surfaces."""
import sys,json,math,hashlib
import numpy as np
from pathlib import Path
import fcl,trimesh
here=Path(__file__).resolve().parent
key=sys.argv[1]
src=np.load(here/(key+'.npz'))
assert str(src['sha'])==hashlib.sha256((here.parents[1]/'dist/cup-061'/(key+'.blend')).read_bytes()).hexdigest()
islands=[]
for name in src.files:
    if not name.endswith('.v'):continue
    v=src[name];f=src[name[:-1]+'f']
    edges=[set() for _ in v]
    for a,b,c in f:
        edges[a].update([b,c]);edges[b].update([a,c]);edges[c].update([a,b])
    ids=np.full(len(v),-1)
    for i in range(len(v)):
        if ids[i]>=0:continue
        stack=[i];idx=len(islands)
        while stack:
            j=stack.pop()
            if ids[j]<0:
                ids[j]=idx;stack.extend(edges[j])
        faces=f[ids[f[:,0]]==idx]
        if len(faces):
            used,inv=np.unique(faces.ravel(),return_inverse=True)
            islands.append(trimesh.Trimesh(v[used],inv.reshape((-1,3)),process=False))
for m in islands:print(m.bounds.round(3).tolist(),len(m.faces),m.is_watertight,m.is_winding_consistent,round(m.volume,3))
assert len(islands)==2
body,handle=sorted(islands,key=lambda m:m.bounds[0,0])
def target(mesh,mask=None):
    faces=mesh.faces if mask is None else mesh.faces[mask]
    mod=fcl.BVHModel()
    mod.beginModel(len(faces),len(mesh.vertices))
    mod.addSubModel(np.array(mesh.vertices,dtype=np.float64),np.array(faces,dtype=np.int32))
    mod.endModel()
    return fcl.CollisionObject(mod)
def check(which):
    a=target(body);b=target(handle,which)
    collides=fcl.collide(a,b,fcl.CollisionRequest(),fcl.CollisionResult())>0
    gap=0 if collides else fcl.distance(a,b,fcl.DistanceRequest(),fcl.DistanceResult())
    return dict(intersects=collides,gap_mm=float(gap))
def section(mesh):
    # Offset 0.013 mm avoids the singularities on the rotation axis.
    planes=mesh.triangles.copy()
    hits=[]
    for tri in planes:
        if tri[:,1].min()>=.013 or tri[:,1].max()<.013:continue
        pp=[]
        for j in range(3):
            a,b=tri[j],tri[j-1]
            if (a[1]<.013)!=(b[1]<.013):
                pp.append((a+(b-a)*(.013-a[1])/(b[1]-a[1]))[[0,2]])
        if len(pp)==2:hits.append(pp)
    return np.array(hits)
def cut(lines,axis,val):
    a,b=lines[:,0],lines[:,1]
    hit=(a[:,axis]<val)!=(b[:,axis]<val)
    v,w=a[hit],b[hit]
    return np.sort(v[:,1-axis]+(val-v[:,axis])*(w[:,1-axis]-v[:,1-axis])/(w[:,axis]-v[:,axis]))
lo,hi=body.bounds[:,2];height=hi-lo
S=section(body);T=section(handle)
middle=lo+.5*height
def radii(z):
    r=cut(S,1,z)
    return r[r>0]
center=cut(S,0,.08)
print('center',center,'middle',radii(middle),cut(T,1,middle))
sizes=radii(middle)
base_vertices=body.vertices[body.vertices[:,2]<lo+.003]
rad=np.linalg.norm(base_vertices[:,:2],axis=1)
def capacity(zfill):
    step=(zfill-center[-1])/600
    rs=[radii(center[-1]+(i+.5)*step)[0] for i in range(600)]
    return float(np.pi*np.sum(np.square(rs))*step/1000)
end=handle.triangles_center[:,2]>=middle
reach=cut(T,1,middle)[0]-sizes[-1]
r=dict(sha256=str(src['sha']),height_mm=height,diameter_mm=body.extents[1],width_mm=handle.bounds[1,0]-body.bounds[0,0],wall_mid_mm=sizes[-1]-sizes[0],bottom_center_mm=center[-1]-center[0],stand_radius_mm=[rad.min(),rad.max()],inner_depth_mm=hi-center[-1],capacity_5mm_below_rim_ml=capacity(hi-5),grip_gap_mid_mm=reach,upper=check(end),lower=check(~end),islands=[dict(triangles=len(m.faces),watertight=bool(m.is_watertight),consistent_winding=bool(m.is_winding_consistent),area_zero=int(np.count_nonzero(m.area_faces<1e-10))) for m in [body,handle]])
# Inward-facing body triangles at handle heights, away from the outside foot.
inward=(body.triangles_center[:,2]>10)&(np.sum(body.triangles_center[:,:2]*body.face_normals[:,:2],axis=1)<-1e-4)
inner=target(body,inward)
for name,mask in [('upper',end),('lower',~end)]:
    obj=target(handle,mask)
    hit=fcl.collide(inner,obj,fcl.CollisionRequest(),fcl.CollisionResult())>0
    r[name]['hits_inside']=hit
    r[name]['min_to_inside_mm']=0 if hit else fcl.distance(inner,obj,fcl.DistanceRequest(),fcl.DistanceResult())
print(r['upper'],r['lower'])
(here/(key+'-measure.json')).write_text(json.dumps(r,indent=2,default=float)+'\n')
# Section diagram drawn from the actual triangles.
lines=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 165 142.56" width="1000" height="864">','<g transform="translate(61.5 117.28) scale(1 -1)">']
for i in range(-60,101,10):
    lines.append(f'<path stroke="#d4dee0" stroke-width=".13" d="M{i} -10V110 M-50 {i}H100"/>')
for p,color in [(S,'#166562'),(T,'#b44a26')]:
    path=' '.join('M%.5f %.5fL%.5f %.5f'%tuple(q.ravel()) for q in p)
    lines.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width=".46" stroke-linecap="round"/>')
lines+=['<path stroke="#839aa4" stroke-width=".24" stroke-dasharray="1 1" d="M-55 0H101 M0 -5V109"/>','</g></svg>']
(here.parents[1]/'dist/cup-061'/key/'section.svg').write_text(''.join(lines))
