from pathlib import Path
import numpy as np,sys,json
p=Path(__file__).resolve().parent
k=sys.argv[-1]
with np.load(p/(k+'.npz')) as a:
    parts=[n[:-2] for n in a.files if n.endswith('.v')]
    groups=[]
    triangles=bad=loose=0
    for part in parts:
        v=a[part+'.v']
        f=a[part+'.f']
        used=np.unique(f)
        unused=len(v)-len(used)
        loose+=unused
        groups.append(v[used])
        triangles+=len(f)
        for i in range(0,len(f),50000):
            x,y,z=v[f[i:i+50000]].transpose(1,0,2)
            bad+=int((np.linalg.norm(np.cross(y-x,z-x),axis=1)<1e-12).sum())
    v=np.vstack(groups)
    width,depth,h=np.ptp(v,axis=0)
    r=dict(unused=loose,sha256=str(a['sha']),height_mm=h,width_mm=width,depth_mm=depth,
           count=len(parts),triangles=triangles,degenerate=bad,mm_per_unit=float(a['scale']))
    print(json.dumps(r,indent=2))
    (p/(k+'-measure.json')).write_text(json.dumps(r,indent=2)+'\n')
