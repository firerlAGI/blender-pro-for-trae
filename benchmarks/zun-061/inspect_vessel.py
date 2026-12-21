from pathlib import Path
import numpy as np,sys,json
p=Path(__file__).resolve().parent
k=sys.argv[-1]
with np.load(p/(k+'.npz')) as a:
    parts=[n[:-2] for n in a.files if n.endswith('.v')]
    groups=[]
    triangles=bad=loose=0
    checks={}
    for part in parts:
        v=a[part+'.v']
        f=a[part+'.f']
        used=np.unique(f)
        unused=len(v)-len(used)
        loose+=unused
        groups.append(v[used])
        if '羊首' in part or 'Ram' in part or 'Flange' in part or unused:
            c=v[used]
            checks[part]=dict(unused=unused,z_span_mm=np.ptp(c[:,2]),vertices_by_quadrant=np.bincount((c[:,0]>0)*2+(c[:,1]>0),minlength=4).tolist())
        triangles+=len(f)
        for i in range(0,len(f),50000):
            x,y,z=v[f[i:i+50000]].transpose(1,0,2)
            bad+=int((np.linalg.norm(np.cross(y-x,z-x),axis=1)<1e-12).sum())
    v=np.vstack(groups)
    width,depth,h=np.ptp(v,axis=0)
    body=next(n for n in parts if n in ('ZunBody','ZUN_Vessel','四羊方尊_器身'))
    bv=a[body+'.v']
    bh=np.ptp(bv[:,2])
    upper=bv[bv[:,2]>=bv[:,2].max()-.04*bh]
    flattened=[name for name,verts in zip(parts,groups) if np.ptp(verts[:,2])<1.e-6]
    # Trace a downward ray just off the vessel axis to the first triangle of the vessel body.
    center=(bv.min(0)+bv.max(0))/2
    x,y,z=bv[a[body+'.f']].transpose(1,0,2)
    u,w=y-x,z-x
    t=center+[.01,-.02,0]-x
    det=u[:,0]*w[:,1]-u[:,1]*w[:,0]
    with np.errstate(divide='ignore',invalid='ignore'):
        i=(t[:,0]*w[:,1]-t[:,1]*w[:,0])/det
        j=(u[:,0]*t[:,1]-u[:,1]*t[:,0])/det
        hit=(i>=0)&(j>=0)&(i+j<=1)&(abs(det)>1e-12)
    levels=x[hit,2]+i[hit]*u[hit,2]+j[hit]*w[hit,2]
    depth_axial=bv[:,2].max()-max(levels) if len(levels) else None
    r=dict(unused=loose,parts=checks,sha256=str(a['sha']),height_mm=h,body=body,body_mm=bh,cavity_mm=depth_axial,flat_z=flattened,width_mm=width,depth_mm=depth,
        rim_mm=np.ptp(upper[:,0]),rim_y_mm=np.ptp(upper[:,1]),count=len(parts),
        triangles=triangles,degenerate=bad,mm_per_unit=float(a['scale']))
    print(json.dumps(r,indent=2))
    (p/(k+'-measure.json')).write_text(json.dumps(r,indent=2)+'\n')
